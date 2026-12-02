# VaultSignalsAI

VaultSignalsAI is a Windows desktop learning tool for exploring public crypto-market data. It shows live market movement, one-hour candles, volume, a transparent observed-volatility scenario, and optional public sentiment input.

## What it does

- Displays public exchange market data, order-book snapshots, candles, volume, and recent price movement.
- Labels the current market reading from observable inputs. Indicator strength is not a probability of a future move.
- Draws a 12-hour scenario midpoint with upper and lower volatility bands from recent candle returns, realised volatility, relative volume, and an optional public sentiment source.
- Includes a timestamped scenario report and a **Learn & risk** page that explains the educational product boundaries.
- Records scenario inputs and later completed-candle outcomes for the **Scenario accuracy** page; results are descriptive observations, not proof of future performance.
- Lets each local profile star preferred markets and limit high-impact volatility alerts to those selected markets.

## Important boundaries

VaultSignalsAI is for education and general market research. It does not provide personal investment advice, a recommendation to buy, sell, or hold an asset, or a promise of profit. Cryptoassets are high risk and users can lose all of the money they invest.

Automatic trading is not implemented. Any future trading automation would need to be a separate, opt-in module starting in paper-trading mode, with spend limits, a kill switch, OS-keychain storage, withdrawal permission disabled, and qualified legal advice before release.

Read [LEGAL-NOTICE.txt](LEGAL-NOTICE.txt) and [PRIVACY-NOTICE.md](PRIVACY-NOTICE.md) before distributing the application.

## Account and notification preferences

The **Account** page stores a display name, default market, starred preferred markets, alert scope, and optional Discord username/user ID plus a local tier note in the VaultSignalsAI settings file on the user's device. Turning on **Alert only on my selected markets** means only starred markets can produce local high-impact alerts. The user must explicitly opt in before their local preference says they want future Discord market updates.

This beta does not connect to Discord, authenticate a Discord account, validate a subscription tier, upload personal data, or send Discord notifications. Do not treat the locally entered Discord reference or tier note as a verified identity or entitlement. A production Discord integration needs a separately hosted service with Discord OAuth, a bot, server-authoritative tier checks, consent and notification controls, secure data storage, retention/deletion handling, and an accurate privacy notice.

## Run from source

Requirements: Windows, Python 3.13 or later, and the standard-library Tkinter package.

```powershell
.\.venv\Scripts\python.exe .\vaultsignals_desktop.py
```

## Build a Windows download

The repository contains a reproducible Windows packaging script. It includes the public release notice, privacy and source disclosures, support route, and business review guide in the build output.

```powershell
.\scripts\build-release.ps1 -Version "v0.1.0"
```

Upload the complete `release/VaultSignalsAI-windows-x64.zip` archive and its `release/VaultSignalsAI-windows-x64.zip.sha256` checksum, not only the executable. Users should extract the archive and run `VaultSignalsAI.exe`. The bottom-right footer shows the version bundled into the running application. Before public distribution, compare the ZIP's SHA-256 value with the `.sha256` file, test the extracted archive on a separate Windows device, and sign the executable and installer with a code-signing certificate.

Pull-request CI runs tests, lint, formatting checks, a Windows package build, archive extraction, and checksum verification. The CI package is unsigned. See [RELEASE-GUIDE.md](RELEASE-GUIDE.md) for the signing and separate-device test plan.

## GitHub downloads and business review

This repository includes a GitHub Actions workflow at [.github/workflows/windows-release.yml](.github/workflows/windows-release.yml).

1. Create a **private GitHub repository** for the business review and push this project to it.
2. Give the business holder repository access so they can review the source, TODO list, and release materials.
3. In GitHub **Actions**, run **Build Windows download** to create a downloadable review artifact.
4. After internal approval, create a version tag such as `v0.1.0` and push it. The workflow creates a GitHub Release containing the Windows ZIP.

See [BUSINESS-REVIEW.md](BUSINESS-REVIEW.md) for the reviewer steps and [TODO.md](TODO.md) for the outstanding release work.

## Logo and release checklist

Place the original owned PNG logo at `assets/VaultSignalsAI-logo.png`. VaultSignalsAI then shows it in the loading screen and application window. Add `assets/VaultSignalsAI-logo.ico` too when it is available so the Windows executable uses the same icon after rebuilding.

The app's **Release checklist** mirrors [TODO.md](TODO.md) and stores the checklist ticks locally. It is an operational tracker, not evidence of legal or FCA compliance.

## Optional public sentiment connector

In **Settings**, an optional HTTPS connector may provide a JSON object with a numeric `score` from `-100` to `100`, plus optional `source` and `updated_at` fields. Use a licensed public-data or social-listening provider. If it is blank, the scenario uses candles and volume only.

## Reliability, data, and local history

Market requests run in background workers with request timeouts, bounded exponential backoff, and a fallback Binance host. The UI shows when market data is stale and the time of its last successful update. Exchange information and the normalized symbol list are cached locally so the market directory can start offline. Market polling pauses while the window is minimized or another app page is open.

The optional [Scenario accuracy](#scenario-accuracy) page compares each locally recorded 12-hour scenario with a later completed hourly close. It reports inclusive band coverage ("hit rate") and average absolute midpoint error. Only available observations are included; the values depend on locally stored scenarios and fetched follow-up candles.

See [DATA-SOURCES.md](DATA-SOURCES.md) for provider documentation, terms, refresh intervals, and limitations; [PRIVACY-NOTICE.md](PRIVACY-NOTICE.md) for local storage and network behavior; and [SUPPORT.md](SUPPORT.md) for the support route.

## Live calculation test

After installing [requirements-test.txt](requirements-test.txt), run the unit tests and the opt-in live reference check:

```powershell
python -m unittest discover -s tests -v
python scripts/check_live_scenarios.py --symbols BTCUSDT ETHUSDT
```

The live check compares completed-candle returns, volatility, midpoint, and bands with an independent calculation and exits nonzero when values exceed the configured numerical tolerance.

## UK public release and FCA status

The application is not FCA approved or FCA authorised merely because it has a disclaimer, downloadable package, or educational content. Do not make that claim unless the relevant status has been independently verified and applies to the product and promotion.

Before making a download, subscription, website, or marketing material available in the UK, obtain qualified, current legal and compliance advice. Confirm whether the product, audience, pricing, marketing, and cryptoasset financial promotions are regulated, then implement the required approval, authorisation, risk warnings, privacy, consumer-protection, and record-keeping processes. This is not legal advice.

## Market data and scenario method

The ticker's relative-volume value compares the mean volume of the latest 24 completed one-hour candles with the mean volume of the preceding 24 completed one-hour candles. Values above `1.0x` mean the recent period's average volume is higher than that baseline; values below `1.0x` mean it is lower. The current, unfinished one-hour candle is excluded from relative-volume and scenario calculations. Chart candles refresh every 60 seconds; the ticker refreshes at the configured 1–5 second interval, so a chart candle can be up to 60 seconds behind the displayed price.

The 12-hour scenario extends recent average hourly returns in a straight line, capped at 0.4% per hour. Its range uses recent realised hourly volatility multiplied by the square root of elapsed hours and an illustrative 1.15 factor. The range is an illustrative model output, not a confidence interval. These assumptions do not establish likely future prices or outcomes.

Binance kline open timestamps are UTC Unix times. The chart and candle detail convert those instants to the Windows local timezone (including daylight-saving changes); candle details show the local timezone and UTC offset. Scenario history records one scenario per symbol and latest completed source candle, avoiding duplicates from the faster ticker refresh.

Binance public market data is requested from `api.binance.com`, with `data-api.binance.vision` as a fallback. Requests use bounded retries with exponential backoff for rate limits and transient errors. These public endpoints are subject to Binance's current terms and API documentation; the application does not assert a separate data licence or redistribution right. Check those terms before redistributing data or relying on it commercially.

## Tests

Run the focused market-data and scenario tests with:

```powershell
python -m unittest discover -s tests -v
```
