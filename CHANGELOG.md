# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.2.0] - 2026-12-13

### Fixed

- Price-offer detection no longer mistakes quantities for offers:
  a message like “2个图标包多少钱” (how much for 2 icon packs?) was
  previously read as a 2-yuan offer and pushed into negotiation.
  Numbers now count as offers only with a currency unit (“8块”,
  “15元”), in “X块Y” shorthand (“7块5”), or as a bare number that is
  not followed by a quantity unit (个/份/件/页/张/套/次/天…). Asking
  “多少钱” also no longer triggers bargaining by itself.

### Added

- Regression tests for quantity/price questions and for bare-number
  offers after a quantity (16 tests total).
- GitHub Actions CI (`.github/workflows/tests.yml`) running the test
  suite on Python 3.11 and 3.13 for every push and pull request.
- `CHANGELOG.md` and `CONTRIBUTING.md`.

## [0.1.0] - 2026-12-13

### Added

- Initial open-source release: dependency-free Python rule engine for
  micro-sellers — FAQ auto-replies, floor-price negotiation with a
  round limit and human escalation, simulated payment delivery, and
  a daily seller report.
- Webhook server with Standard Webhooks signature verification,
  event deduplication, `/healthz`, and a token-guarded `/report`.
- Mock mode (no API key needed), example product catalog, demo
  script, and 13 unit tests.
