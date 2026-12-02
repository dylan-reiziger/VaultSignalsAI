from __future__ import annotations

import argparse
from datetime import datetime, timezone
import math
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from config import (  # noqa: E402
    API_TIMEOUT_SECONDS,
    SCENARIO_BAND_MULTIPLIER,
    SCENARIO_DRIFT_LOOKBACK_RETURNS,
    SCENARIO_HORIZON_HOURS,
    SCENARIO_LOOKBACK_CANDLES,
    SCENARIO_MAX_HOURLY_DRIFT,
    SCENARIO_MIN_CANDLES,
    SCENARIO_MIN_VOLATILITY,
    SCENARIO_VOLUME_ADJUSTMENT,
    SCENARIO_VOLUME_LOOKBACK_CANDLES,
)
from data_client import BinanceDataClient, validate_klines, validate_ticker  # noqa: E402
from scenario import calculate_scenario  # noqa: E402


VALUE_RELATIVE_TOLERANCE = 1e-10
RETURN_ABSOLUTE_TOLERANCE = 1e-12


def independent_reference(rows: list[list[object]], reference_price: float, now: datetime) -> dict[str, object]:
    completed = [row for row in rows if float(row[6]) / 1000 < now.timestamp()]
    if len(completed) < SCENARIO_MIN_CANDLES:
        raise ValueError(f"Only {len(completed)} completed candles were returned.")
    sample = completed[-SCENARIO_LOOKBACK_CANDLES:]
    closes = [float(row[4]) for row in sample]
    returns = [right / left - 1 for left, right in zip(closes, closes[1:]) if left > 0]
    if len(returns) < SCENARIO_DRIFT_LOOKBACK_RETURNS:
        raise ValueError("Not enough completed returns to calculate the reference scenario.")

    drift = sum(returns[-SCENARIO_DRIFT_LOOKBACK_RETURNS:]) / SCENARIO_DRIFT_LOOKBACK_RETURNS
    mean_return = sum(returns) / len(returns)
    volatility = math.sqrt(sum((value - mean_return) ** 2 for value in returns) / len(returns))
    volatility = max(volatility, SCENARIO_MIN_VOLATILITY)
    recent_volumes = [float(row[5]) for row in sample[-SCENARIO_VOLUME_LOOKBACK_CANDLES:]]
    previous_volumes = [float(row[5]) for row in sample[:-SCENARIO_VOLUME_LOOKBACK_CANDLES]]
    recent_mean = sum(recent_volumes) / len(recent_volumes)
    previous_mean = sum(previous_volumes) / len(previous_volumes)
    relative_volume = recent_mean / previous_mean if previous_mean else 1.0
    volume_adjustment = max(-1.0, min(relative_volume - 1.0, 1.0)) * SCENARIO_VOLUME_ADJUSTMENT
    drift = max(
        -SCENARIO_MAX_HOURLY_DRIFT,
        min(drift + volume_adjustment, SCENARIO_MAX_HOURLY_DRIFT),
    )
    midpoint = reference_price * (1 + drift * SCENARIO_HORIZON_HOURS)
    spread = reference_price * volatility * math.sqrt(SCENARIO_HORIZON_HOURS) * SCENARIO_BAND_MULTIPLIER
    return {
        "returns": returns,
        "volatility": volatility,
        "midpoint": midpoint,
        "lower": max(0.0, midpoint - spread),
        "upper": midpoint + spread,
        "relative_volume": relative_volume,
    }


def assert_close(symbol: str, field: str, actual: float, expected: float) -> None:
    if not math.isclose(actual, expected, rel_tol=VALUE_RELATIVE_TOLERANCE, abs_tol=1e-9):
        raise AssertionError(f"{symbol} {field} differs: app={actual!r}, reference={expected!r}")


def check_symbol(client: BinanceDataClient, symbol: str) -> None:
    ticker = validate_ticker(client.fetch_json(f"https://api.binance.com/api/v3/ticker/24hr?symbol={symbol}"))
    raw_klines = client.fetch_json(f"https://api.binance.com/api/v3/klines?symbol={symbol}&interval=1h&limit=100")
    if not isinstance(raw_klines, list):
        raise ValueError(f"{symbol} returned a non-list kline payload.")
    parsed_klines = validate_klines(raw_klines)
    as_of = datetime.now(timezone.utc)
    app_values = calculate_scenario(parsed_klines, ticker["lastPrice"], as_of=as_of)
    if app_values is None:
        raise ValueError(f"{symbol} did not have enough completed candles.")
    expected = independent_reference(raw_klines, ticker["lastPrice"], as_of)

    app_returns = app_values["returns"]
    reference_returns = expected["returns"]
    if len(app_returns) != len(reference_returns):
        raise AssertionError(f"{symbol} app/reference return counts differ.")
    for index, (actual, reference) in enumerate(zip(app_returns, reference_returns)):
        if not math.isclose(actual, reference, rel_tol=0.0, abs_tol=RETURN_ABSOLUTE_TOLERANCE):
            raise AssertionError(f"{symbol} return {index} differs: app={actual!r}, reference={reference!r}")

    for field in ("volatility", "midpoint", "lower", "upper", "relative_volume"):
        assert_close(symbol, field, float(app_values[field]), float(expected[field]))
    print(
        f"{symbol}: PASS ({len(app_returns)} returns; "
        f"volatility={app_values['volatility']:.8f}; midpoint={app_values['midpoint']:.8f}; "
        f"lower={app_values['lower']:.8f}; upper={app_values['upper']:.8f})"
    )


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Compare the app's live Binance scenario calculations with an independent reference."
    )
    parser.add_argument("--symbols", nargs="+", default=["BTCUSDT", "ETHUSDT"])
    args = parser.parse_args()
    client = BinanceDataClient(timeout=API_TIMEOUT_SECONDS)
    try:
        for symbol in args.symbols:
            check_symbol(client, symbol.upper())
    except (AssertionError, RuntimeError, ValueError, OSError) as exc:
        print(f"Live scenario check failed: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
