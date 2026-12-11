# DEV-62 — The Android app offers home-screen widgets, pictures of a LumiLang screen whose buttons and toggles work

## need

A person glances at a phone's home screen and flips a light there without opening an app. The Android app shows
its panel only while it is in front. A home-screen widget must show a LumiLang screen at its own size, with the
buttons and toggles working, without moving anything on the panel the app runs, and moving where the screen moves
if Android allows it. A tap there may switch a real thing, so it must never act on a control other than the one the
person saw. Each widget shows what was chosen for it and keeps its own place in it, and so does a live wallpaper that
shows a chosen screen instead of the running panel.

## accepts

- a new widget asks what to show, the app panel's screen or a bundled example, laid out at its size in 160 dpi pixels (DEV-33) once per home-screen orientation, so rotating keeps a picture with tap areas
- the picture, at 1x (and at 2x on a dense phone, APP-29), equals the host renderer's of the same document, state, size and dpi, ambient random motion aside (`android/test/test_widget_picture.py`, CI's android job)
- each button and toggle has a tap area over the engine box, a value surface a row (DEV-66), text fields and scrolling none; a pad stops where the engine gives the press elsewhere (`test_widget_picture.py`)
- no point of a tap area presses another control than the panel would there, shaped controls (`hit`, polygon) included (`widget_break_taps.py`, CI)
- picture and areas are laid at the size they were drawn for and never stretched to the room the launcher really gives, so an area never reaches past its control as drawn (emulator run with a misreported size)
- motion that moves within 0.5 s, repeats exactly within 30 frames of 100 ms and fits the bitmap budget plays in the widget, other motion and an old picture show still (`ScreenTest`); a still widget holds no flipper, and a visible surface whose picture did not change does no conversion, copy or paint and allocates nothing per frame (emulator runs)
- a tap acts only while the renderer holds what its picture showed: document, state, theme, size, each shown row's id, text, verbs, box and checked, and each key the screen wrote that reads otherwise than the state, never pixels, so motion refuses no tap; else nothing is pressed or sent and the widget says so (`test_widget_picture.py`, `widget_break_taps.py`)
- a tap is dropped and said while the phone is locked (checked in both processes) or when its turn has not come 3 s after it arrived; it goes before every redraw waiting, taps in order, and a redraw broadcast replaces one queued for its screen (`widget_break_backlog.sh`, emulator)
- a tap goes through the engine's touch path, so a local action changes the picture; on the panel's screen its verb reaches the server as a tap on the panel does, only while the panel still shows that document
- each widget and the chosen-screen wallpaper keeps its own live screen, also of the same document, drawn as by a renderer of its own; a removed widget's screen does not pass to the next one (`test_widget_picture.py`)
- a second live wallpaper shows the screen chosen in its settings, the panel's or an example; a tap on a button or toggle there acts as on a widget
- what a screen's taps did by themselves (a page turned, an example's switch) is there again after Android ended the process; what the server was told shows as the server says
- a tap the panel cannot pass on (no panel, broker unreachable, another document) is said on the tapped widget alone, whose picture returns to the panel's state; a bundled example sends nothing, keeps what was tapped
- after the phone restarts, the panel's widget says its picture is old and offers no tap areas until the panel has written again
- widgets draw in a process of their own, so no widget changes the app's panel, and a screen the panel loads as its own (lock, Wi-Fi setup) is never shown on a widget
- the panel's widgets are redrawn when its document, state or theme moves, at most once a second and not while the screen is off, sent only when the picture, areas or what they act on changed, within Android's widget bitmap budget

## note

Tap areas are exact from Android 12.
A process of its own, so that no widget touches the app's panel, whose screen, theme and pointer are process-wide.
In it one renderer keeps a context per surface, as WEB-23 does for wasm (`android_widget_context.c`).
A bundled example's verbs go nowhere, as the panel's demo sends none (PLG-106). A click on a RemoteViews carries no position and its picture may be older
than the renderer: hence the check.
