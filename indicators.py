from __future__ import annotations

from collections.abc import Mapping, Sequence
import math

from config import RELATIVE_VOLUME_PERIOD_HOURS


def relative_volume(
    candles: Sequence[Mapping[str, float]],
    period: int = RELATIVE_VOLUME_PERIOD_HOURS,
) -> float | None:
    """Compare the latest period's mean volume with the preceding period."""
    if period < 1:
        raise ValueError("period must be positive")
    if len(candles) < period * 2:
        return None

    volumes = [float(candle["volume"]) for candle in candles[-period * 2 :]]
    if any(not math.isfinite(volume) or volume < 0 for volume in volumes):
        raise ValueError("candle volumes must be finite and non-negative")

    baseline = sum(volumes[:period]) / period
    if baseline == 0:
        return None
    recent = sum(volumes[period:]) / period
    return recent / baseline
