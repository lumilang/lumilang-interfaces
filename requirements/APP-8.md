# APP-8 — The Home Assistant integration, the web app and the mobile apps are translatable, and their translations are tested

## need

A person who does not read English cannot set up or use the product.
Translations made by hand drift from the English, and machine ones go
unchecked unless a test catches broken placeholders, lost product names
and text that no longer fits.

## accepts

- every user-visible string is in a catalogue under a stable key, written in ICU MessageFormat; numbers, dates and units go through the locale formatter; a lint over UI code with a baseline that may only shrink finds no new hardcoded text (CI in lumilang-ha, the web app, lumilang-fleet-api)
- HA backend text uses HA's `strings.json`/`translations/`; the app's one catalogue serves web, Android and iOS; API errors carry a stable `code` and params and the client renders the text (each repo's tests)
- languages are `en` (source), `de` and the pseudo-locale `en-XA`, which is used only in tests and dev; a missing key falls back to English, never to the key (CLD-60)
- a dev-only `translate` script fills missing and stale keys with Claude, given key, English, the key's context note, `i18n/glossary.json` (terms kept untranslated, fixed translations; same content in each repo) and style notes; it writes the source sha and `review: machine` per entry, never overwrites a `reviewed` entry whose source is unchanged, and validates output before writing
- nothing at runtime or in CI calls a model, and no shipped artifact contains the script (search of build output)
- deterministic CI tests, no network, in each repo: key parity (extra key fails, missing warns), ICU and placeholder parity with an `other` branch, glossary terms unchanged, stale entries reported, a switch to `de` smoke test, and the app's and HA editor's main screens rendered in `en-XA` by Playwright showing no raw key, no untranslated English and no clipped text

## note

The owner agreed on 2026-10-06. Model `claude-sonnet-5-5`, `de` informal "du", sentence case.
