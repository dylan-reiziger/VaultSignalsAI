from __future__ import annotations

from collections.abc import Mapping, Sequence
from datetime import datetime
import math
from typing import TypedDict

from config import (
    SCENARIO_BAND_MULTIPLIER,
    SCENARIO_DRIFT_LOOKBACK_RETURNS,
    SCENARIO_HORIZON_HOURS,
    SCENARIO_LOOKBACK_CANDLES,
    SCENARIO_MAX_HOURLY_DRIFT,
    SCENARIO_MIN_CANDLES,
    SCENARIO_MIN_VOLATILITY,
    SCENARIO_SENTIMENT_ADJUSTMENT,
    SCENARIO_VOLUME_ADJUSTMENT,
    SCENARIO_VOLUME_LOOKBACK_CANDLES,
)


class ScenarioPoint(TypedDict):
    hour: int
    midpoint: float
    lower: float
    upper: float


class Scenario(TypedDict):
    as_of: datetime
    reference_price: float
    points: list[ScenarioPoint]
    midpoint: float
    lower: float
    upper: float
    volatility: float
    returns: list[float]
    drift: float
    relative_volume: float
    sentiment_score: float
    source_candle_time: float


def completed_candles(
    candles: Sequence[Mapping[str, float]],
    as_of: datetime | None = None,
) -> list[Mapping[str, float]]:
    """Keep candles whose Binance close time has passed."""
    timestamp = (as_of or datetime.now().astimezone()).timestamp()
    return [candle for candle in candles if float(candle["close_time"]) < timestamp]


def calculate_scenario(
    candles: Sequence[Mapping[str, float]],
    latest_price: float | None = None,
    sentiment_score: float | None = None,
    as_of: datetime | None = None,
) -> Scenario | None:
    current_time = as_of or datetime.now().astimezone()
    closed = completed_candles(candles, current_time)
    if len(closed) < SCENARIO_MIN_CANDLES:
        return None

    sample = closed[-min(SCENARIO_LOOKBACK_CANDLES, len(closed)) :]
    closes = [float(candle["close"]) for candle in sample]
    returns = [current / previous - 1 for previous, current in zip(closes, closes[1:]) if previous > 0]
    if len(returns) < SCENARIO_DRIFT_LOOKBACK_RETURNS:
        return None

    recent_returns = returns[-SCENARIO_DRIFT_LOOKBACK_RETURNS:]
    drift = sum(recent_returns) / len(recent_returns)
    mean_return = sum(returns) / len(returns)
    volatility = math.sqrt(sum((value - mean_return) ** 2 for value in returns) / len(returns))
    volatility = max(volatility, SCENARIO_MIN_VOLATILITY)

    volume_period = SCENARIO_VOLUME_LOOKBACK_CANDLES
    recent_volumes = [float(candle["volume"]) for candle in sample[-volume_period:]]
    earlier_volumes = [float(candle["volume"]) for candle in sample[:-volume_period]]
    recent_volume = sum(recent_volumes) / len(recent_volumes)
    earlier_volume = sum(earlier_volumes) / len(earlier_volumes)
    relative_volume = recent_volume / earlier_volume if earlier_volume > 0 else 1.0
    volume_adjustment = max(-1.0, min(relative_volume - 1.0, 1.0)) * SCENARIO_VOLUME_ADJUSTMENT
    sentiment_adjustment = (sentiment_score or 0.0) / 100 * SCENARIO_SENTIMENT_ADJUSTMENT
    hourly_drift = max(
        -SCENARIO_MAX_HOURLY_DRIFT,
        min(drift + volume_adjustment + sentiment_adjustment, SCENARIO_MAX_HOURLY_DRIFT),
    )
    reference_price = latest_price or closes[-1]
    if not math.isfinite(reference_price) or reference_price <= 0:
        raise ValueError("reference price must be finite and positive")

    points: list[ScenarioPoint] = [
        {"hour": 0, "midpoint": reference_price, "lower": reference_price, "upper": reference_price}
    ]
    for hour in range(1, SCENARIO_HORIZON_HOURS + 1):
        midpoint = reference_price * (1 + hourly_drift * hour)
        spread = reference_price * volatility * math.sqrt(hour) * SCENARIO_BAND_MULTIPLIER
        points.append(
            {
                "hour": hour,
                "midpoint": midpoint,
                "lower": max(0.0, midpoint - spread),
                "upper": midpoint + spread,
            }
        )

    final_point = points[-1]
    return {
        "as_of": current_time,
        "reference_price": reference_price,
        "points": points,
        "midpoint": final_point["midpoint"],
        "lower": final_point["lower"],
        "upper": final_point["upper"],
        "volatility": volatility,
        "returns": returns,
        "drift": hourly_drift,
        "relative_volume": relative_volume,
        "sentiment_score": sentiment_score or 0.0,
        "source_candle_time": float(closed[-1]["time"]),
    }
