# SRV-86 — The fleet API records every panel confirmation report, an install source and a key press included, and tells a first setup's code from a later change's key

## need

A panel's report says a configuration was kept on its glass, by which input and from which source. The service refused source `install` (a probe handover or a USB flash) and input `button` (a key that keeps a later change, HW-144) with a 400, so the page told the panel the report was refused, the panel dropped it and counted it, and the database never held that confirmation. Later the panel's own sources `touch`, `derived` and `display` were refused the same way (400 `setup-request-invalid`, the page relays the panel's `source` as it is). The record should say: this screen works with this setup line, the person kept it, by this means, and a code typed on the first setup stays distinguishable from a key pressed on a later change.

## accepts

- `screen/1` takes source `install` and input `button` beside the existing ones; every other value is still refused (400), and 32 real report bodies (8 sources by touch, keys, digits, button, from `confirm_report_json`) are all stored
- a stored report holds the input in `setups.tests.input` and the confirmed setup line as its content-addressed configuration (`setups.configs.id`, sha256 of the normalised line); migration 0041 widens the two checks only, so earlier rows stay readable and unchanged
- a `button` test never counts as passed for promotion (`promotionRows`): a key press is no evidence that the configuration works on glass
- a test fails if `install` or `button` is refused again, and the migration is applied over rows written before it
- `contract/setups.md` names the two values

- `screen/1` also takes the sources `touch`, `derived` and `display`, which the panel firmware names: `touch` and `display` are stored as change `setting`, `derived` as `initial`; migration 0046 widens the source check only
- `python3 tools/linecheck.py check` fails when a source the panel passes to a settings trial (`panel_settings_propose`, `panel_settings_try`, `panel_orient_confirm`, `trial_start`) is not in the API's source list, and its selftest shows it can

## note

Which input a later change reports, and whether the page shows later trials, is the panel's (HW-144). A screen/1 report from serial, mqtt, page, probe or install is stored with change `initial`, so a later change over serial or mqtt is told from the first setup by its input alone.
