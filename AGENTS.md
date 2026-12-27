# Instructions for AI agents

This repo is a Home Assistant integration for Eldom devices. It connects the [`pyeldom`](https://github.com/qbaware/pyeldom) library to Home Assistant.

## Never add Eldom API client code to this repo

This is the most important rule here. It applies even if `pyeldom` lacks what you need, if it's only a small or temporary workaround, or if existing code or an issue suggests otherwise.

Don't add any of these to `custom_components/eldom`:

- HTTP requests, Eldom URLs, headers or payloads
- Login, tokens, encryption or checksums
- Parsing of API replies, or models for them
- Subclasses, patches or copies of `pyeldom` clients
- Imports of `pyeldom` internals, such as `ioteldom.crc` or `ioteldom.crypto`

If `pyeldom` lacks something, stop and tell the user that it needs a PR in `qbaware/pyeldom` first. Offer to make that change there. Then use the new `pyeldom` version here by updating `requirements` in `custom_components/eldom/manifest.json`.

`tests/test_no_client_code.py` enforces this. If it fails, move the code to `pyeldom`. Never weaken, skip or work around that test.

## Working on this repo

- Read [CONTRIBUTING.md](CONTRIBUTING.md) for what goes where.
- Run `pytest` before you finish. The [README](README.md#development) explains the setup.
- Tests use the real `pyeldom` and fake only the Eldom servers, in `tests/fake_eldom.py`. Don't mock `pyeldom` itself.
- Merging a change to `version` in `manifest.json` releases it to users. Point that out if you change it.
- Say clearly what you didn't test on a real device.
