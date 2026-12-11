# FMT-8 — LumiLang names theme tokens; it defines no palette, the firmware's theme contract says which tokens exist

## need

The owner decided on 2026-10-02 that a firmware, not LumiLang, defines what a theme can do, since the design language may not suit everyone. SPEC section 5 fixed twenty colour tokens and
eight font roles in the format, so another firmware, or another look, could
not change the vocabulary without changing the language (#1440).

## accepts

- SPEC section 5 says a colour is a theme token or `#rrggbb` and a font a font token, both of the target firmware's theme contract, and names no palette of its own; the design language is `lumilang/THEME.md`, a guide (`lumilang/theme_contract.py check` holds SPEC's token table to the contract)
- lumilangcheck checks every colour and font name against a contract it is given, the panel's by default, and says which type a misused name is or the nearest token (lumilang-tools `test_theme_contract.mjs`)
- every published document checks and renders as before: the panel's contract v1 is exactly the names the format had, and `"lumilang": 1` stays
- open: a document declares the tokens it uses with a default (`"tokens": {"brand": "#c9743a"}`), drawn where the firmware lacks the token, as `globals` declares globals; today an unknown name draws `fg`

## note

The schema's colour and font enums stay, as the panel's contract's names: the
firmware's word table (FMT-4, `tools/lumilanggen.py`) is generated from them, so
dropping them would change the firmware.
