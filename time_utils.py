from datetime import datetime, timezone, tzinfo


def candle_open_local_time(timestamp: float, local_timezone: tzinfo | None = None) -> datetime:
    """Convert Binance's UTC Unix candle-open timestamp to local display time."""
    utc_time = datetime.fromtimestamp(timestamp, timezone.utc)
    return utc_time.astimezone(local_timezone)
