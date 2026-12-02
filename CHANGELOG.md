# Changelog

## Phase 1

- Corrected relative volume to compare recent completed hourly volume with its preceding rolling baseline.
- Excluded the developing hourly candle from scenario calculations.
- Added Binance fallback-host handling, bounded retries, and exponential backoff for transient failures and rate limits.
- Clarified the illustrative scenario-band assumptions and chart candle refresh interval.

## Phase 2

- Moved the desktop interface into `ui.py` and centralized model, retry, and refresh settings in `config.py`.
- Added offline exchange/symbol caching, stale/offline status, rotating logs, and pause-aware background polling.
- Added live independent scenario verification, DST-aware candle labels, and persistent scenario outcome metrics.
- Added Windows pull-request CI for lint, tests, archive smoke checks, and SHA-256 verification; documented source, privacy, support, and signing boundaries.
