# CAP-5 — A document's JSON text is parsed and then dismissed; nothing keeps it after the render

## need

Internal RAM is the scarce account, and a document held as text is
held twice: once as the string and once as the parsed tree the
renderer builds from it. Peak RAM during a render may be higher;
what stays resident afterwards may not include the text.

## accepts

- the renderer keeps only its parsed tree; a state change reaches the screen through `lumilang_patch_state()` with no document text (`panel/test/test_lumilang_dev3.c`)
- the panel's own screens and linked plugins write a view straight into the parser (`plug_doc_writef()`, CAP-6), and a module's view is parsed where it lies in its memory (`cap_wasm_call_bytes()`); no buffer holds a view's text in `panel/main/ui_settings.c`, `plugin/plugins/plugin-manager/`, `plugin/plugins/launcher/` or the wasm plugins
- the parsed tree keeps text only where it is text: a vocabulary word is its id, a length in mm or % and a `#rrggbb` colour are numbers in the node, and each distinct string is pooled once, NUL-terminated; a widget's id, note or verb points at that copy rather than a second one (`panel/test/test_luminode.c`)
- names whose hashes collide are still pooled once, so a class looked up by its pooled address is found (`panel/test/test_luminode.c`'s `colliding_names_pool_once()`)
- lumilang-remote keeps no copy of a server document once it has rendered; a reopened app asks the broker for its retained copy (`plugin/plugins/lumilang-remote/test_lumilang_remote.c`)
- a document's strings fill the pool up to `LUMINODE_MAX_POOL`, its last block taking the room left; a refusal there logs the bytes held, the bytes asked and the limit (`panel/test/test_luminode.c`'s `the_pool_fills_to_its_limit()`)
- a text parsed whole takes a first pool block only as long as the text, so a short state's parse holds no whole 256 B chunk (`panel/test/test_luminode.c`'s `a_whole_text_bounds_its_pool()`)

## note

`gap` because cap_wasm still copies a module's non-view texts
(`cap_wasm_call_text()`, samsung-tv-wasm's report) into `app->text`; a
view no longer takes that path.
`panel/main/sim_control.c`'s `s_doc`/`s_state_json` are emulator-only
(PANEL_SIM) and are not in a shipped image. Small plugin state
strings stay: they are state, not a document.
