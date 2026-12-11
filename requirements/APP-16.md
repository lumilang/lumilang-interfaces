# APP-16 — The Android app installs a store app on a tap and lends it no network

## need

A new Python app should reach a phone without a new APK. The bytes are downloaded code, so they are checked and
stored as on a board, and they do not reach the home network or the internet unasked; a phone cannot ask yet.

## accepts

- the APK's set composes plugin-manager, which installs a listed app on one tap into the phone's storage, from where it has a tile, opens and can be removed, and offers no firmware set to follow (`android/native/android_selftest.c`)
- the install is the boards' (`panel_plug_install.c` into PluginFS), so a sha256 other than the store's, a body longer or shorter than declared, a cut download, a kind other than python, a capability the phone does not announce, an id that is not a plain name or an app larger than the storage leaves no entry (`android/test/test_plugin_store.py`)
- a download the app dies in leaves no entry and no room taken at the next start; no downloaded app is a file under its own name (`test_plugin_store.py`)
- an app that asks for `python-net` is neither listed nor installed, and the network is lent only to bytes the APK carries under that id, so a download whose bytes carry a grant its entry hides gets none (`test_plugin_store.py`, `android_selftest.c`)
- a phone asks nobody for the network (PLG-150 is the boards'): an app the APK carries has it at every open (`test_plugin_store.py`)
- a bundle is lent joined, as on a board, with no libcrypto to open and zlib under Android's name; a removed app stays removed until an APK carries another version of it, a removal an older APK recorded included (`test_plugin_store.py`)
