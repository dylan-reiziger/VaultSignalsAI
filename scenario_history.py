from __future__ import annotations

from collections.abc import Mapping, Sequence
from datetime import datetime
import logging
import math
from pathlib import Path
from typing import Any

from config import SCENARIO_HORIZON_HOURS, SCENARIO_OUTCOME_WINDOW_SECONDS
from scenario import completed_candles
from settings_store import load_json_cache, save_json_cache


LOGGER = logging.getLogger("vaultsignals.scenario")


class ScenarioJournal:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.records = self._load_records()
        self.recorded_keys = {(record["symbol"], record["source_candle_time"]) for record in self.records}

    def record(self, symbol: str, scenario: Mapping[str, Any]) -> bool:
        source_candle_time = float(scenario["source_candle_time"])
        key = (symbol, source_candle_time)
        if key in self.recorded_keys:
            return False

        as_of = scenario["as_of"]
        if not isinstance(as_of, datetime):
            raise ValueError("scenario as_of must be a datetime")
        returns = [float(value) for value in scenario["returns"]]
        self.records.append(
            {
                "symbol": symbol,
                "source_candle_time": source_candle_time,
                "recorded_at": as_of.isoformat(),
                "target_time": as_of.timestamp() + SCENARIO_HORIZON_HOURS * 3600,
                "reference_price": float(scenario["reference_price"]),
                "predicted_midpoint": float(scenario["midpoint"]),
                "predicted_lower": float(scenario["lower"]),
                "predicted_upper": float(scenario["upper"]),
                "inputs": {
                    "returns": returns,
                    "drift": float(scenario["drift"]),
                    "volatility": float(scenario["volatility"]),
                    "relative_volume": float(scenario["relative_volume"]),
                    "sentiment_score": float(scenario["sentiment_score"]),
                },
                "actual_price": None,
                "band_hit": None,
                "midpoint_error_percent": None,
                "evaluated_at": None,
            }
        )
        self.recorded_keys.add(key)
        self._save_records()
        return True

    def resolve_due(
        self,
        symbol: str,
        candles: Sequence[Mapping[str, float]],
        as_of: datetime | None = None,
    ) -> int:
        current_time = as_of or datetime.now().astimezone()
        closed = completed_candles(candles, current_time)
        evaluated = 0
        for record in self.records:
            if record["symbol"] != symbol or record["actual_price"] is not None:
                continue
            target_time = float(record["target_time"])
            if target_time > current_time.timestamp():
                continue
            outcome = next(
                (candle for candle in closed if float(candle["close_time"]) >= target_time),
                None,
            )
            if outcome is None or float(outcome["close_time"]) - target_time > SCENARIO_OUTCOME_WINDOW_SECONDS:
                continue

            actual_price = float(outcome["close"])
            if actual_price <= 0:
                LOGGER.warning("Skipping invalid outcome close for %s.", symbol)
                continue
            predicted_midpoint = float(record["predicted_midpoint"])
            record["actual_price"] = actual_price
            record["band_hit"] = float(record["predicted_lower"]) <= actual_price <= float(record["predicted_upper"])
            record["midpoint_error_percent"] = abs(predicted_midpoint - actual_price) / actual_price * 100
            record["evaluated_at"] = current_time.isoformat()
            evaluated += 1

        if evaluated:
            self._save_records()
        return evaluated

    def summary(self) -> dict[str, float | int | None]:
        evaluated = [record for record in self.records if record["actual_price"] is not None]
        if not evaluated:
            return {"evaluated": 0, "hit_rate_percent": None, "average_error_percent": None}
        hits = sum(bool(record["band_hit"]) for record in evaluated)
        average_error = sum(float(record["midpoint_error_percent"]) for record in evaluated) / len(evaluated)
        return {
            "evaluated": len(evaluated),
            "hit_rate_percent": hits / len(evaluated) * 100,
            "average_error_percent": average_error,
        }

    def _load_records(self) -> list[dict[str, Any]]:
        payload = load_json_cache(self.path)
        if payload is None:
            return []
        if not isinstance(payload, list):
            LOGGER.warning("Ignoring invalid scenario history data.")
            return []
        valid_records = []
        for item in payload:
            if (
                not isinstance(item, dict)
                or not isinstance(item.get("symbol"), str)
                or not isinstance(item.get("source_candle_time"), (int, float))
                or not math.isfinite(float(item["source_candle_time"]))
                or not isinstance(item.get("target_time"), (int, float))
                or not math.isfinite(float(item["target_time"]))
                or not isinstance(item.get("actual_price"), (int, float, type(None)))
                or not all(
                    key in item
                    for key in (
                        "predicted_midpoint",
                        "predicted_lower",
                        "predicted_upper",
                        "midpoint_error_percent",
                        "band_hit",
                    )
                )
                or not all(
                    isinstance(item.get(key), (int, float)) and math.isfinite(float(item[key]))
                    for key in ("predicted_midpoint", "predicted_lower", "predicted_upper")
                )
                or (
                    item.get("midpoint_error_percent") is not None
                    and (
                        not isinstance(item["midpoint_error_percent"], (int, float))
                        or not math.isfinite(float(item["midpoint_error_percent"]))
                    )
                )
                or (item.get("band_hit") is not None and not isinstance(item["band_hit"], bool))
                or (
                    item.get("actual_price") is not None
                    and (not math.isfinite(float(item["actual_price"])) or float(item["actual_price"]) <= 0)
                )
            ):
                LOGGER.warning("Skipping a malformed scenario history record.")
                continue
            valid_records.append(item)
        return valid_records

    def _save_records(self) -> None:
        save_json_cache(self.path, self.records)
