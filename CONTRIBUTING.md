# Contributing

Thanks for helping out! Please read this one rule before you start.

## Code that talks to Eldom belongs in `pyeldom`

This repo only connects [`pyeldom`](https://github.com/qbaware/pyeldom) to Home Assistant. **Everything that knows how the Eldom APIs work goes into `pyeldom`, without exceptions.** PRs that add it here won't be merged, even if they work.

| Goes into `pyeldom` | Goes into this repo |
|---|---|
| HTTP requests, URLs, headers and payloads | Entities, sensors, switches and buttons |
| Login, tokens, encryption and checksums | The config flow and the coordinator |
| Parsing replies, and the models for them | Mapping `pyeldom` values to Home Assistant states |
| Workarounds for how the API behaves | Showing `pyeldom` errors to the user |

Don't subclass or patch `pyeldom` clients here either.

### What if `pyeldom` doesn't support what I need?

That's the usual case for new devices and features:

1. Open a PR in [`pyeldom`](https://github.com/qbaware/pyeldom) that adds it, including a bump of its `VERSION` file.
2. Open a PR here that uses it, and link the two. You can open it right away, but its checks fail until the new `pyeldom` version is released.
3. Once it's released, set the new version in `requirements` in [`manifest.json`](custom_components/eldom/manifest.json).

To try both together before that, install your `pyeldom` branch in your Home Assistant environment with `pip install git+https://github.com/<you>/pyeldom@<branch>`.

## Tests

[`tests/test_no_client_code.py`](tests/test_no_client_code.py) checks the rule above. The other tests run a real Home Assistant instance with the real `pyeldom`, and fake only the replies of the Eldom servers, in [`tests/fake_eldom.py`](tests/fake_eldom.py). That's the only place in this repo that should know about the API.

See [Development](README.md#development) for how to run them. Please add tests for what you change, and say in your PR whether you tried it on a real device.

## Releases

Merging a change to `version` in `manifest.json` releases it, so bump the version if your PR should reach users.
