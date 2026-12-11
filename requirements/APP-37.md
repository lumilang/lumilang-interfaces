# APP-37 — The Android app's settings open over the panel on Back, as a local document the panel draws

## need

The app's settings were grey Android pages and a box of checkboxes over the panel, in English only, apart from the
screen a person bought the app for. They belong on the panel itself, drawn by the same engine with its touch rules,
in the phone's language, so that one habit (Back) reaches every setting the app owns.

## accepts

- Back opens the launcher over the app's screen and Back closes it; with it closed every touch reaches the panel unchanged (`android/test/emulator_launcher.py`)
- the launcher is `android/app/assets/launcher.lumi.json`, loaded as a local document into the layer `sys_settings`; its pages are Home, Screens, Drawing, Running, Updates and About, and a Close row sits at the top of each
- every setting the native controls and the Screens page offered is a row of it and works from there; only Android's own pickers (live wallpaper, screen saver, battery exemption), the install confirmation and the widget settings activity stay native (`emulator_launcher.py` changes one setting per page)
- its rows emit `sys.phone.<key>`, which reach the app through one hook in `panel/main/main.c` under `PANEL_HOST_VERBS`, defined only by `android/mkapk.py`; CI's size report shows 0 B on every firmware image
- a `sys.phone.` verb from a server document is dropped and counted as every other `sys.` verb is, and reaches no hook (`android/native/android_selftest.c`)
- its words are the app's string resources in English and German, sent as the document's state; a key either language lacks fails a test (`android/test/test_launcher.py`)
- rows are 8 mm, targets 2 mm apart, Stop 3 mm from the rest at the far end of its page and outlined in `danger`; lumilangcheck passes it at 411x731, 411x914 and 914x411 (`test_launcher.py`)
- the app's activities are MainActivity, PipActivity and WidgetConfig: the Screens activity is gone (`android/test/test_manifest.py`)

## note

The panel's own pull-down Settings sheet uses the same layer, so opening one replaces the other; the sheet has no row
that opens the launcher (decided for this version). A panel that did not boot cannot draw the launcher, so its
failure line stays a native text. Debug buttons (the SSDP search) left the app with the native box.
