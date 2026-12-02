# VaultSignalsAI public-release TODO

Use this checklist to keep the downloadable app educational, transparent, and ready for a responsible public release. Do not mark a regulatory item complete without qualified, current advice for the intended market.

## Product and data

- [x] Add the final owned VaultSignalsAI logo to `assets/VaultSignalsAI-logo.png`.
- [x] Record Binance's official API documentation and Terms links, refresh intervals, and limitations in `DATA-SOURCES.md`; no redistribution licence is asserted.
- [ ] Confirm rights for redistribution/commercial use and record the provider-specific terms for any user-configured sentiment connector.
- [x] Review the app copy for profit claims, guarantees, and trading instructions; keep the educational notice and risk warnings in `LEGAL-NOTICE.txt`.

## UK compliance and customer protection

- [ ] Obtain independent, current legal and compliance advice before any UK public release.
- [ ] Confirm whether the product, subscriptions, audience, and cryptoasset financial promotions need approval or authorisation.
- [x] Publish the current educational risk notice, data-source disclosures, privacy notice, and support route in `LEGAL-NOTICE.txt`, `DATA-SOURCES.md`, `PRIVACY-NOTICE.md`, and `SUPPORT.md`.
- [ ] Obtain legal review of consumer terms and any additional requirements before public release.

## Build, test, and publishing

- [ ] Test the extracted Windows package on a separate clean Windows desktop and record the release version; CI performs a fresh-runner package smoke check only.
- [ ] Sign the executable and installer with an organisation-controlled code-signing certificate.
- [x] Publish a support route and build ZIP checksums in CI.
- [ ] Confirm private security reporting and publish an update policy before public release.
