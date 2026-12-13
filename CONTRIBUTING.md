# Contributing

Thanks for your interest. This is a small, single-maintainer project;
issues and pull requests are welcome.

## Running the tests

Requires Python 3.9+. There are no third-party dependencies.

```bash
python3 -m unittest discover -s tests   # run the test suite
python3 demo.py                         # three-scene simulated conversation
```

Please make sure the full test suite passes before opening a pull
request. CI runs the same suite on Python 3.9 and 3.12.

## Issues

When reporting a bug, include:

- the exact buyer message that triggered it (with any real phone
  numbers or names removed),
- what the agent replied, and what you expected instead,
- your Python version.

Feature requests are welcome too — please describe the seller
workflow you have in mind, not just the implementation.

## Pull requests

- Keep changes focused: one fix or feature per pull request.
- Add or update tests for behavior changes, especially around price
  parsing and the negotiation state machine.
- Keep the project dependency-free (standard library only) unless
  there is a strong reason otherwise.
- Update `CHANGELOG.md` under an “Unreleased” heading if your change
  is user-visible.

## Ground rules

- **Never commit real secrets or buyer data.** No API keys, webhook
  secrets, tokens, real phone numbers, chat logs, or real product
  floor prices — in code, tests, issues, or pull requests. Use the
  placeholders in `.env.example` and fictional numbers such as
  `+15550001111` in examples.
- The shipped catalog is example data; do not replace it with a real
  shop's products or prices.
