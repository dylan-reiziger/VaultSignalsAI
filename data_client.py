from __future__ import annotations

from collections.abc import Callable
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
import json
import logging
import math
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit, urlunsplit
from urllib.request import Request, urlopen


BINANCE_API_HOST = "api.binance.com"
BINANCE_FALLBACK_HOST = "data-api.binance.vision"
DEFAULT_TIMEOUT_SECONDS = 8
DEFAULT_MAX_ATTEMPTS = 3
MAX_RETRY_DELAY_SECONDS = 30

LOGGER = logging.getLogger("vaultsignals.data")


class BinanceDataClient:
    def __init__(
        self,
        timeout: float = DEFAULT_TIMEOUT_SECONDS,
        max_attempts: int = DEFAULT_MAX_ATTEMPTS,
        sleep: Callable[[float], None] = time.sleep,
        opener: Callable[..., object] = urlopen,
    ) -> None:
        self.timeout = timeout
        self.max_attempts = max_attempts
        self.sleep = sleep
        self.opener = opener

    def fetch_json(self, url: str) -> object:
        parsed_url = urlsplit(url)
        hosts = [parsed_url.netloc]
        if parsed_url.hostname == BINANCE_API_HOST:
            hosts.append(BINANCE_FALLBACK_HOST)

        last_error: Exception | None = None
        for host in hosts:
            request_url = urlunsplit((parsed_url.scheme, host, parsed_url.path, parsed_url.query, ""))
            for attempt in range(self.max_attempts):
                request = Request(request_url, headers={"User-Agent": "VaultSignalsAI/1.0"})
                try:
                    with self.opener(request, timeout=self.timeout) as response:
                        payload = json.loads(response.read().decode("utf-8"))
                        if not isinstance(payload, (dict, list)) or not payload:
                            raise ValueError("The market-data service returned an empty or invalid response.")
                        if host in {BINANCE_API_HOST, BINANCE_FALLBACK_HOST}:
                            weight = response.headers.get("X-MBX-USED-WEIGHT-1M", "unknown")
                            LOGGER.info("Binance response host=%s weight_1m=%s", host, weight)
                        return payload
                except HTTPError as exc:
                    last_error = exc
                    LOGGER.warning("HTTP error from %s: status=%s", host, exc.code)
                    if exc.code == 451:
                        break
                    if exc.code not in {418, 429} and not 500 <= exc.code < 600:
                        break
                    if attempt + 1 < self.max_attempts:
                        self.sleep(self._retry_delay(attempt, exc.headers.get("Retry-After")))
                except (URLError, TimeoutError, OSError, json.JSONDecodeError, ValueError) as exc:
                    last_error = exc
                    LOGGER.warning("Request failed for %s: %s", host, type(exc).__name__)
                    if attempt + 1 < self.max_attempts:
                        self.sleep(self._retry_delay(attempt, None))

        if last_error is None:
            raise RuntimeError("The market-data request failed without a response.")
        raise RuntimeError(f"Market data unavailable: {self._safe_error(last_error)}") from last_error

    @staticmethod
    def _retry_delay(attempt: int, retry_after: str | None) -> float:
        if retry_after:
            try:
                delay = float(retry_after)
            except ValueError:
                try:
                    retry_time = parsedate_to_datetime(retry_after)
                    if retry_time.tzinfo is None:
                        retry_time = retry_time.replace(tzinfo=timezone.utc)
                    delay = (retry_time - datetime.now(timezone.utc)).total_seconds()
                except (TypeError, ValueError, OverflowError):
                    delay = 2**attempt
        else:
            delay = 2**attempt
        return max(0.0, min(delay, MAX_RETRY_DELAY_SECONDS))

    @staticmethod
    def _safe_error(error: Exception) -> str:
        if isinstance(error, HTTPError):
            return f"HTTP {error.code}"
        if isinstance(error, URLError):
            return "connection error"
        if isinstance(error, (TimeoutError,)):
            return "request timed out"
        if isinstance(error, json.JSONDecodeError):
            return "invalid JSON response"
        if isinstance(error, ValueError):
            return "invalid response"
        return "request failed"


def validate_ticker(data: object) -> dict[str, float]:
    if not isinstance(data, dict):
        raise ValueError("Ticker response must be an object.")
    fields = ("lastPrice", "priceChangePercent", "quoteVolume", "highPrice", "lowPrice")
    values = {field: _finite_number(data.get(field), field) for field in fields}
    if values["lastPrice"] <= 0 or values["quoteVolume"] < 0:
        raise ValueError("Ticker response contains invalid price or volume.")
    if values["highPrice"] < values["lowPrice"]:
        raise ValueError("Ticker response contains an invalid price range.")
    return values


def validate_depth(data: object) -> dict[str, list[list[str]]]:
    if not isinstance(data, dict):
        raise ValueError("Order-book response must be an object.")
    result: dict[str, list[list[str]]] = {}
    for side in ("asks", "bids"):
        entries = data.get(side)
        if not isinstance(entries, list):
            raise ValueError(f"Order-book response is missing {side}.")
        for entry in entries:
            if not isinstance(entry, list) or len(entry) < 2:
                raise ValueError("Order-book response contains an invalid level.")
            _finite_number(entry[0], "price")
            _finite_number(entry[1], "amount")
        result[side] = entries
    if not result["asks"] or not result["bids"]:
        raise ValueError("The selected market returned an empty order book.")
    return result


def validate_klines(data: object) -> list[dict[str, float]]:
    if not isinstance(data, list) or not data:
        raise ValueError("The selected market returned no candle data.")
    candles: list[dict[str, float]] = []
    previous_open_time = -1.0
    for row in data:
        if not isinstance(row, list) or len(row) < 7:
            raise ValueError("Candle response contains an incomplete row.")
        candle = {
            "time": _finite_number(row[0], "open time") / 1000,
            "open": _finite_number(row[1], "open"),
            "high": _finite_number(row[2], "high"),
            "low": _finite_number(row[3], "low"),
            "close": _finite_number(row[4], "close"),
            "volume": _finite_number(row[5], "volume"),
            "close_time": _finite_number(row[6], "close time") / 1000,
        }
        if candle["time"] <= previous_open_time:
            raise ValueError("Candle response is not ordered by open time.")
        if candle["close_time"] < candle["time"]:
            raise ValueError("Candle response has an invalid close time.")
        if candle["volume"] < 0 or candle["low"] > candle["high"]:
            raise ValueError("Candle response contains invalid price or volume.")
        candles.append(candle)
        previous_open_time = candle["time"]
    return candles


def validate_markets(data: object) -> list[dict[str, str]]:
    if not isinstance(data, dict) or not isinstance(data.get("symbols"), list):
        raise ValueError("Exchange information is missing its symbol list.")
    markets = []
    for item in data["symbols"]:
        if not isinstance(item, dict):
            continue
        if (
            item.get("status") == "TRADING"
            and item.get("isSpotTradingAllowed", True)
            and item.get("quoteAsset") in {"USDT", "USDC", "EUR"}
            and all(isinstance(item.get(key), str) and item[key] for key in ("symbol", "baseAsset", "quoteAsset"))
        ):
            markets.append(
                {"symbol": item["symbol"], "base": item["baseAsset"], "quote": item["quoteAsset"]}
            )
    if not markets:
        raise ValueError("No supported spot markets were returned.")
    return markets


def validate_market_tickers(data: object) -> dict[str, dict[str, float]]:
    if not isinstance(data, list) or not data:
        raise ValueError("The exchange returned no market ticker data.")
    result: dict[str, dict[str, float]] = {}
    for row in data:
        if not isinstance(row, dict) or not isinstance(row.get("symbol"), str):
            continue
        try:
            ticker = validate_ticker(row)
        except ValueError:
            continue
        result[row["symbol"]] = {
            "price": ticker["lastPrice"],
            "change": ticker["priceChangePercent"],
            "quote_volume": ticker["quoteVolume"],
        }
    if not result:
        raise ValueError("The exchange returned no valid market ticker rows.")
    return result


def _finite_number(value: object, field: str) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"Response field {field} is not numeric.") from exc
    if not math.isfinite(number):
        raise ValueError(f"Response field {field} is not finite.")
    return number
