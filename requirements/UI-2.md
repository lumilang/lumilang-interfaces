# UI-2 — A screen can be tested by touching it

## need

UI-1 makes `lumilang/TOUCH.md` binding, but nothing enforces a line of it. Its
four checks (minimum height, overlap, gap, clickable container) were filed
under `lumilangcheck.js`, which runs before layout, so they were never written.

The unit is the tree dump: what laid the screen out reports it, and the checks
are pure functions of that report, testable against hand-typed JSON in
milliseconds. The check that earns it models a contact as a disc at the
panel's density: a keypad can pass the 7 mm floor on every key and still
misfire, because the floor is a property of the target and the misfire of the
gap. Unknown: the hit model needs a conformance run against a real renderer;
the 8 mm contact and misfire grade are chosen; and the backlog is real (three
LumiLang apps offer no way out). Required checks stay narrow, with a per-node
escape stated in a diff.

## accepts

- a screen's touch behaviour is checked from a tree dump alone, with no renderer, emulator or board in the loop
- every check is a pure function of a dump, and has a hand-written fixture that stops failing if the check is removed
- a contact is a disc of a stated diameter at the panel's own density; a target that a contact aimed at its centre can resolve to a *different* target fails
- a clickable container with no action of its own, sitting in front of a target, fails — and is named as the cause rather than the victim
- an app screen with no visible way out fails unless its manifest states which of TOUCH.md rule 18's exemptions it is claiming
- a dump that does not carry the fields these checks need fails, rather than passing for want of anything to check
- an exemption is a stated reason on the node it excuses, and is still reported when it passes
- a screen that is correct produces no findings at all
- the required checks run on every push over every plugin's screens, without being invoked by hand
- the hit model's agreement with LVGL is measured against a real renderer rather than assumed

## note

Built as `lumilang/uicheck.py` with `lumilang/test_uicheck.py` over
`lumilang/test_trees/`; the fixtures run in CI. UI-3 gave the emulator the three
fields no producer emitted (clickable, verb, panel block), so it is the first
producer these checks can read. Pointing them at a real screen found four
defects no fixture had: the launcher's tiles were 28 px (4.3 mm); the settings
sheet's background was clickable and swallowed presses; `check_exit` saw
`sys.close` as `sys`; and merged layers graded an app against the sheet above
it (the last two were checker bugs). Four criteria are knowingly unmet,
waiting on a producer: the checks run per push over fixtures, not per plugin
over its own screens (needs a harness that boots each set), and no conformance
run yet shows `resolve()` agrees with LVGL's hit search, now buildable since
`@@FEV` reports the verb a tap produced. A verb-sequence assertion belongs
with the plugin.
