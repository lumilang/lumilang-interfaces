# UI-6 — The way out of an app belongs to the system, and an app never draws it

## need

Rule 18 made every app draw its own way home, and the fleet grew three "home"
buttons in three corners; an app that forgot needed a power cycle. Gestures
(UI-3) serve those who know the strips exist; this is the drawn form for those
who do not.

So the way out is the system's, on every screen. A document must not emit
`home`, `exit` or `quit`; `back` and `close` stay the app's. The device
setting `nav` has three modes: `touch-action` draws nothing; `buttons` draws
an opaque bar of back, home and settings and insets every document by its
height; `edge` draws one pill (a tap goes home, a hold expands it) with no
inset. A round panel refuses `buttons`. The chrome is a LumiLang document on the
top layer, graded by its own rules; an app target whose centre it takes is an
error. Home is not suppressible.

## accepts

- a document that emits home, exit or quit fails uicheck, and no shipped app document does
- `nav` is a stored device setting with gesture, buttons and edge, switchable from the settings sheet, defaulting to gesture
- in buttons mode every document root is inset by the bar's height, and the dump reports mode and inset
- in edge mode nothing is inset, and an app target under the pill is a finding — an error when its centre is covered
- buttons mode on a round panel becomes edge, and says so
- the chrome's own targets pass the checker: 6.5 mm, 0.2 mm apart
- no runtime API suppresses home

## note

Enforcement: `check_exit`, `check_reachable` and `check_covered_by_chrome` in
`lumilang/uicheck.py`; design in `TOUCH.md` rules 18 and 22, format in `SPEC.md`
section 12. The calculator, Sonos and TV remote lost their home buttons. Known
finding: the calculator fits only in gesture mode at 320x240, with
bottom-centre keys under the pill in edge mode; it is a document to redraw.
2026-09-07, host tier: cycling nav mode from the settings sheet changed the
inset the next screen would use but left the app on the glass un-inset
(`harness.py os --rotate` shows it), since nothing re-rendered it. Fixed as
UI-18's rotation gap was: `dispatch_verb()` in `ui_settings.c` calls
`plug_refresh(NULL)` once after any verb that changed something the app reads
live, so a future live setting inherits it.
