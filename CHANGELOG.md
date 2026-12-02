# Changelog

## Phase 1

- Corrected relative volume to compare recent completed hourly volume with its preceding rolling baseline.
- Excluded the developing hourly candle from scenario calculations.
- Added Binance fallback-host handling, bounded retries, and exponential backoff for transient failures and rate limits.
- Clarified the illustrative scenario-band assumptions and chart candle refresh interval.
