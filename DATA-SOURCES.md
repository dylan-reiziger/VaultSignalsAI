# Data sources and limits

## Binance Spot public API

VaultSignalsAI reads public spot-market data from the Binance REST API:

- [Binance Spot API documentation](https://developers.binance.com/docs/binance-spot-api-docs)
- [Binance Terms](https://www.binance.com/en/terms)
- [Ticker, order book, exchange information, and kline endpoint reference](https://developers.binance.com/docs/binance-spot-api-docs/rest-api/general-endpoints)

The app uses 24-hour ticker data for the current market view and market list, order-book snapshots, exchange symbol information, and one-hour klines. Default refresh intervals are configured in [config.py](config.py): ticker 1 second (user-selectable 1, 2, or 5 seconds), order book 2 seconds, candles 60 seconds, and broad market evaluation 45 seconds. Exchange information is cached locally and refreshed when the app starts. Requests are paused while the market workspace is hidden or the window is minimized. Binance response weight headers are recorded in the local rotating log when provided.

The app links Binance's documentation and terms for transparency; this is not a legal determination that the data has a particular licence or that redistribution is permitted. Check the current terms and obtain any required rights before redistribution or commercial use. Public endpoints may be rate limited, unavailable, incomplete, or changed by the provider. A secondary public Binance data host is used after primary-host failures.

## Optional sentiment connector

No sentiment provider is bundled or configured by default. A user may enter an HTTPS JSON endpoint in Settings. The app expects a numeric score and does not verify the provider, its licence, terms, privacy practices, accuracy, or refresh limits. Review the selected provider's terms and privacy disclosures before configuring it. The URL is stored in local settings; avoid embedding credentials in it.
