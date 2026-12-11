# UI-3 — System gestures the panel always provides

## need

`TOUCH.md` rule 18 exists because there is no window chrome: an app that draws
no way out needs a power cycle, and three of four LumiLang apps provide none, so
the panel provides the escape itself: swipe in from the left or right edge for
back, up from the bottom for home, down from the top for device settings
(Android's vocabulary).

The deciding word is **always**: it is compiled into the panel, not a plugin
(which can fail its `init()` and take the only escape with it); nothing
subscribes to it; no widget can capture the stroke, since recognition runs
before LVGL routes the pointer. The focused app is offered `sys.back` but
never gets the last word: a quick second back skips the offer, so no app can
trap someone.

This does not relax rule 18: an edge swipe is invisible, so the drawn control
remains the way out.

## accepts

- back, home and settings work in every composed image, including one with no plugin set in it at all, without any plugin declaring or doing anything
- a document that claims the back or home swipe (UI-53) receives it instead; the pull-down to settings is never claimable, and the settings sheet always offers home
- recognition is a pure function of a sequence of points, geometry and density, with no LVGL in it, and is tested on a host with no board and no emulator
- a press inside a gesture strip reaches the app underneath; only a drag inward past a stated threshold is taken
- when a stroke is taken, the widget under the finger is told the press was lost rather than being sent a click
- the focused app may consume back, and a second back gesture within a stated window reaches the runtime whatever the app said; a swipe the document claimed is not a back gesture
- back with nothing to go back to says so on the glass rather than doing nothing (DEV-9)
- the gesture in progress is shown continuously, and shows before it commits whether letting go will act
- the gesture handle and the "already home" pill are one constant document in the layer `sys_gesture`: a pointer sample patches its state, one that changes nothing patches nothing, and a commit or a cancel fades it out (`panel/main/panel_gesture.c`, `plugin/host/scenarios/strip-claims.yml`)
- the `sys.` verb namespace is the runtime's: a plugin document that emits one is refused, and a plugin that handles one declares it
- no plugin identifier appears in any of it, and the plugin contract does not grow an entry point

## note

`panel/main/gesture.c` decides (no LVGL), `panel_gesture.c` wires and draws,
`ui_settings.c` is the sheet. `panel/test/test_gesture.c` (69 checks, a
millisecond with `cc`) survived a mutation sweep of eleven single-line
changes, each caught; two first survived as dead code and were deleted. Three
LVGL 9.4 facts checked in source: `lv_indev_set_read_cb` wraps the read before
routing, so a wrapper sees every point first; `lv_layer_top()` survives any
`lv_screen_load()`; `lv_indev_wait_release()` withdraws a stroke and sends
`LV_EVENT_PRESS_LOST`. No third plugin kind and no event bus: they answered
how a plugin gets input and publishes an event, which stopped being a question
once gestures became core. That answers PLG-2 better than a narrow capability:
the privilege was deleted, not bounded.
