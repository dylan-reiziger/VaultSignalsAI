# Privacy notice

VaultSignalsAI is a local Windows desktop application. It does not create an online account, send profile details to the app publisher, run analytics, or provide an automatic trading function.

## Data stored on this device

Under `%LOCALAPPDATA%\VaultSignalsAI` (or the user's home directory when `LOCALAPPDATA` is unavailable), the app stores:

- Settings such as display name, default market, favourites, alert preferences, the optional sentiment URL, and optional Discord contact, tier-note, and notification-preference fields.
- A cached copy of Binance exchange information and the normalized market-symbol list for offline startup.
- Recorded scenario inputs and their later candle outcomes, used by the local Scenario accuracy page.
- A rotating diagnostic log containing request host, response weight/status, and operational errors. Request query strings are not written to this log.

These files remain on the device unless the user chooses to share them. Close the app before removing its `VaultSignalsAI` data folder to clear the app's local settings, cache, history, and logs. Removing it also resets preferences and the saved market list.

## Network requests

Market requests go to Binance's public API hosts and include the selected market symbol; network providers can observe the device IP address and request metadata. If a user configures a sentiment connector, the app sends requests to that HTTPS endpoint. The connector provider's privacy practices and terms are outside the app's control. The configured URL is stored locally, so do not include credentials in it.

For general support, use the route in [SUPPORT.md](SUPPORT.md). Do not include passwords, API keys, account details, or other sensitive information in a public report. This notice describes the app's current behavior and is not legal advice.
