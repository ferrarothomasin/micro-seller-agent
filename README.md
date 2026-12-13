# Micro-Seller Message Agent

[![tests](https://github.com/ferrarothomasin/micro-seller-agent/actions/workflows/tests.yml/badge.svg)](https://github.com/ferrarothomasin/micro-seller-agent/actions/workflows/tests.yml)

A small, dependency-free Python agent that helps micro-sellers answer buyer
messages over iMessage / RCS / SMS (via the [Linq](https://docs.linqapp.com)
Partner API): it replies to common questions, negotiates within a floor
price you set, escalates to you when bargaining goes too far, sends delivery
instructions after payment, and compiles a daily seller report.

> 中文简介：面向小卖家的消息 agent。自动回答买家咨询、在你设定的底线价
> 之内议价、议价超限转人工并附摘要、付款后自动发交付说明、每天生成
> 卖家日报。纯 Python 标准库，零依赖；不接真实渠道时全程本地模拟。

## Features

- **FAQ auto-replies** — buyers asking about a product or how to download /
  receive it get the price and delivery instructions automatically; an
  unmatched message gets the full catalog.
- **Floor-price negotiation** — each product has a list price and a floor
  price. Offers at or above the floor are accepted (capped at list price);
  offers below it get one counter at the floor. After a configurable number
  of rounds (default 2) the conversation is **escalated to the seller** with
  a summary instead of haggling forever. The agent never agrees below floor.
- **Simulated payment delivery** — a buyer saying they have paid receives
  the product's delivery instructions (see *Status and limitations*).
- **Daily seller report** — inquiry count, distinct buyers, agreed deals,
  paid deliveries, and the list of escalations waiting for the seller.
- **Webhook server** — standard-library `http.server`, no dependencies.
  Verifies Standard Webhooks signatures (HMAC-SHA256, 5-minute replay
  window) when a secret is configured, and deduplicates events by
  `event_id` (delivery is at-least-once).
- **Mock mode** — without an API key, outbound messages are printed instead
  of sent, so the whole flow can be tried locally.

## Quick start

Requires Python 3.9+. No third-party packages.

```bash
python3 demo.py                          # three-scene simulated conversation
python3 -m unittest discover -s tests    # run the test suite
python3 server.py                        # webhook server on :8787 (mock mode)
curl localhost:8787/healthz              # liveness check
curl localhost:8787/report               # daily seller report (local only by default)
```

To use your own products, edit `catalog.py`: each entry has a title,
matching keywords, list price, floor price, kind, and the delivery text
sent after payment. The shipped catalog is example data only.

## Configuration

All configuration is via environment variables; see `.env.example`.

| Variable | Required | Purpose |
| --- | --- | --- |
| `LINQ_API_KEY` | For real sending | Linq Partner API key. Unset = mock mode (print only). |
| `LINQ_WEBHOOK_SECRET` | Recommended | `whsec_…` secret; when set, webhook signatures are enforced. |
| `LINQ_FROM_NUMBER` | Optional | E.164 sending number; unset lets Linq choose. |
| `SELLER_PHONE` | Optional | E.164 number that receives escalation summaries. Unset = printed to stdout. |
| `REPORT_TOKEN` | For remote report access | Token required in the `X-Report-Token` header for `GET /report`. |
| `PORT` | Optional | Webhook server port (default `8787`). |

For live use, deploy `server.py` behind a public HTTPS URL and register a
webhook subscription for `message.received` events pointing at
`https://<your-domain>/webhook`.

## Security notes

- **The daily report contains buyer phone numbers.** `GET /report` is
  therefore restricted: if `REPORT_TOKEN` is set, remote requests must send
  a matching `X-Report-Token` header; if it is not set, only localhost
  requests are allowed. Always set `REPORT_TOKEN` before exposing the
  server publicly, and serve it over HTTPS.
- Set `LINQ_WEBHOOK_SECRET` in production so unsigned or replayed webhook
  deliveries are rejected. Without it, signature verification is skipped
  (intended for local debugging only).
- Never commit real keys or phone numbers; `.env` is git-ignored and
  `.env.example` contains placeholders only.

## Project layout

- `catalog.py` — example product catalog and negotiation settings
- `engine.py` — channel-independent rule engine (FAQ, negotiation state
  machine, escalation summaries, daily report)
- `linq_client.py` — Linq Partner API sending client (mock mode without a key)
- `server.py` — webhook server: signature verification, event dedupe,
  `/healthz`, token-guarded `/report`
- `demo.py` — local three-scene demo
- `tests/test_engine.py` — unit tests for catalog, engine, webhook
  handling, and report authorization

## Status and limitations

This is an early-stage, single-maintainer project. Honest limitations:

- **Payment is simulated.** Delivery is triggered by the buyer saying they
  paid; there is no real payment integration or verified payment callback
  yet. Do not rely on it to release goods of value.
- **In-memory storage.** Conversations, events, and the dedupe set live in
  process memory and are lost on restart. A production deployment should
  back them with a database.
- **Keyword matching, not an LLM.** Product matching and intent detection
  are simple keyword/price heuristics aimed at short buyer messages in
  Chinese; expect misses on unusual phrasing.
- **Single seller, single catalog.** No multi-tenancy, no admin UI;
  configuration is code (`catalog.py`) plus environment variables.

## Development

The test suite runs in CI on Python 3.11 and 3.13 for every push and
pull request (see the badge above). To contribute, see
[CONTRIBUTING.md](CONTRIBUTING.md); notable changes are recorded in
[CHANGELOG.md](CHANGELOG.md).

## License

MIT — see [LICENSE](LICENSE).
