# CAP-6 — A document that arrives in pieces is parsed in pieces; no copy of its text exists

## need

A document from a server arrives as esp-mqtt pieces, and one that a plugin
writes arrives a line at a time. Reassembling either into one buffer before
parsing holds the whole text next to the tree it becomes: 38.6 KB of text
for a 8.4 KB heatpump tree. The parser takes the pieces as they come and
keeps nothing of them, and the tree is built where it will live, in fixed
chunks never copied, so the peak is the tree plus a parser's working state
rather than the text plus the tree, or the tree twice.

## accepts

- `luminode_stream_new()`/`luminode_stream_feed()`/`luminode_stream_finish()` build from pieces of any size the document `luminode_parse()` builds from the whole text, and refuse what it refuses: pieces of 1..64 and 1024 bytes over every corpus document and every JSONTestSuite file (`panel/test/test_luminode.c`'s `piece_invariant()`)
- a string ending in an escaped backslash parses whatever the cut (CVE-2026-29975), within a CPU-time budget (`cve_2026_29975_split()`)
- no hand-picked cap bounds a document: its tree is bounded by the format alone (65,534 values, 64 KiB of pool, the 16-bit handle and offset) and by memory - a chunk that would leave less than `LUMINODE_HEAP_RESERVE` free where it goes is refused while the bytes arrive, and everything built so far is freed (`memory()`)
- on a board with PSRAM a document takes no internal RAM: its tree, reader and what the renderer builds from it (shapes, expressions, scopes, looks, images, icons) are allocated in PSRAM by `luminode_mem()`, which keeps `LUMINODE_HEAP_RESERVE` free there and refuses rather than spill inside; without PSRAM it is internal RAM as before (`test_luminode.c`'s `in_psram()`)
- on glass, `lab-board` builds a 53,411-byte document the internal-RAM parse refused at byte 38,506
- `LUMINODE_HEAP_RESERVE` is a measured figure, not a chosen one: `mbedtls_ssl_setup()`'s 23,384 B of internal DRAM (DEV-14, `research/mbedtls-psram-flag-and-dynbuf.md`), the dip the manifest watch's TLS handshake takes every minute
- a refusal frees everything the document took (parser, chunks, pool blocks, dedup table, reader) for every cause (grammar, SEC-7, a format limit, the memory reserve, a gap or a session lost mid-message) and on whichever piece it breaks: the heap returns exactly to where it was (`panel/test/test_luminode.c`, `test_lumilang_remote.c`) and the document already up stays up
- the text's length is not a limit, because it is never held: more than 64 KiB of text whose tree fits parses, streamed (`long_text()`) and from MQTT (`test_lumilang_remote.c`'s `big_document()`)
- nodes and pool are fixed chunks, never moved; finishing trims the last of each in place and copies nothing
- lumilang-remote feeds `dn/lumilang/doc` pieces straight into the parser through capability `mqtt` 1.1's `cap_mqtt_subscribe_pieces()`, and hands the renderer the tree (`plug_view_parsed()`, `lumilang_render_doc()`); a document that breaks the grammar or a limit is refused on the piece that broke it, a gap drops it (`plugin/plugins/lumilang-remote/test_lumilang_remote.c`, `plugin/plugins/mqtt-link/test_mqtt_link.c`, `panel/test/test_lumilang_dev3.c`)
- a local producer (the settings sheet, plugin-manager, the launcher) writes its document through a small fixed buffer into the parser (`plug_doc_writef()`), and a wasm plugin's view is parsed where it lies in the module's memory (`cap_wasm_call_bytes()`); the whole text never exists (`test_launcher.c`'s `writer()`, `wasm_conformance.c`'s lifecycle check)
- a state and a patch arrive the same way: lumilang-remote reads each from its `cap_mqtt_subscribe_pieces()` pieces and a patch is merged into the state as trees (`luminode_merge()` through `plug_doc_merge()`): patches not yet taken fold into one and the renderer takes the merged tree; no text of either is held, and neither has a cap
- a merge is built through the parser, so it meets the same limits and reserve and frees all it took when refused (`test_luminode.c`'s `merging()` and `merge_gives_back()`, `test_lumilang_remote.c`'s `state_without_cap()` and `state_refusals_free_everything()`)
- what `luminode_write()` writes parses back to the same document for every corpus and JSONTestSuite file (`round_trip()`); a state read in pieces and patched as trees draws the same pixels as its merged text, rendered and patched in place (`plugin/host/render/test_state_tree.py`)
- the docs' renderer reads a document the same way: `host_render.c` streams `--doc` in the device's 640-byte piece through the same reader, the wasm module counts its heap with lvglcmp's allocator (`cmp_heap.c`) and the page shows peak and retained bytes; an OS scenario's `document_room` holds LumiLang's own blocks, counted apart there, within a board's room
- `tools/wasmsim/wasmsim.py ram` holds both within 15% of lvglcmp's `ram_doc_live` and `ram_doc_peak` for heatpump and clock-face
