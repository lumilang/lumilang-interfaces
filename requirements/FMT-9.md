# FMT-9 — A firmware publishes a versioned theme contract, and the panel is held to the one it publishes

## need

FMT-8 moves the token vocabulary out of the format; something must then say
which tokens a firmware draws, of which type, with which default, and which a
server may set on `dn/lumilang/theme` (UI-61), in a form lumilangcheck, the LSP, the
host renderer, Home Assistant and the firmware's tests all read, versioned like
globals.json (UI-89) (#1440).

## accepts

- lumilang-tools `theme-contract.json`: `name`, `version`, `changelog`, `contracts.theme` (topic, payload, keys, rules), `aliases`, and per token `type`, `kind`, `default`/`default_px`, `text`, `settable`, `firmware`, `since`, `stability`; its shape is `theme-contract.schema.json`, contract.schema.json's envelope (lumilang-tools `test_theme_contract.mjs`)
- `python3 lumilang/theme_contract.py check` holds the panel to it: theme.json's tokens, the reference theme's derived defaults, the font faces and ladder, the tokens the renderer paints itself, every `lumilang_token("...")` literal in panel/ and plugin/ (an allowlist that only shrinks), manifest.example.json and SPEC's generated table
- a token is added, never repurposed or removed, within `"lumilang": 1`; a rename keeps the old name in `aliases`
- the panel names the contract it implements in `up/lumilang/theme`, `"contract": {"name", "version"}`, from lumilang_theme.h's LUMILANG_THEME_CONTRACT, which `theme_contract.py` holds to the file (`plugin/host/render/test_theme_live.py`)
- lumilang-ha's HA theme mapping is held to the contract it vendors (display-fleet-ha #117)

## note

The first check found `lumilang_token("surface")` in ui_wifi.c and
panel_gesture.c: no token, so it drew `fg`, the colour of the text on it. Both
are `surface-2` now and the allowlist is empty.
