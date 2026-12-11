# SEC-7 — A document parser refuses what RFC 8259 refuses, and text that is not valid UTF-8

## need

A lumilang document or state arrives from a server, a plugin or a person, and the panel draws what it parses. A document that is not JSON must be refused rather than half drawn, and one that is must cost time in proportion to its length. Text is held to more than RFC 8259 asks: LVGL's UTF-8 decoder reads past a truncated sequence, a NUL splits a span's length from its C string, and an id or verb may become part of an MQTT topic. A string that is not valid UTF-8, holds a NUL, or escapes an unpaired surrogate is refused at parse.

## accepts

- `luminode_parse()` refuses every `n_` file of nst/JSONTestSuite (pinned in `panel/test/deps/jsontestsuite.json`) and accepts every `y_` file except those whose root is not an object or array, those holding `\u0000` and those naming a member twice; an `i_` file it accepts is a number (`panel/test/test_luminode.py`)
- a string or member name is refused for a raw byte below 0x20, a raw or escaped NUL, an invalid escape, an unpaired surrogate escape, or a UTF-8 sequence that is truncated, overlong, a surrogate or above U+10FFFF - one case each in `panel/test/test_luminode.c`'s `strictness()`
- a member name said twice in one object, compared decoded (`"ty\u0070e"` is a second `type`), is refused (`LUMINODE_E_DUPLICATE`), document or state, and counted (`lumilang_guard().duplicate_keys`); lumilangcheck refuses the same (`duplicate-key`), so the panel never draws a document other than the one checked (`duplicates()`, `panel/test/test_lumilang_guard.py`)
- a patch is merged into a state by what a member name decodes to, so `"ty\u0070e"` replaces `type` and the merge writes a document the parser takes; a name that decodes to 64 bytes or more, in the patch or in the state, is refused (`LUMINODE_E_TOO_BIG`) and never matched on its spelling (`escaped_names_merge()`, `panel/test/test_luminode.c`)
- a trailing comma, an empty element, a missing separator, a form feed between tokens, a malformed number and a second root value are refused, one case each
- a refusal names the 1-based line and byte column that broke it, the same whole or in pieces: `luminode_parse_at()`/`luminode_stream_finish_at()` (`positions()`, `piece_invariant()`), the renderer's log line and `lumilang_report_t.err_line`/`err_col` (`panel/test/test_lumilang_dev3.c`), the application's render result, and lumilang-remote's `refused` report (`plugin/plugins/lumilang-remote/test_lumilang_remote.c`)
- a number literal longer than `LUMINODE_MAX_NUMBER` (128) characters is refused as over a limit (`LUMINODE_E_TOO_BIG`), and one of exactly 128 is accepted (`limits()`)
- a 32K-deep document, 6,000 members, 64 KB of `[1,1,...]` and a 65,000-byte string each parse inside a fixed CPU-time budget (`adversarial()`)
- `lumilang/fuzz/malformed.py` writes one regress case per malformed class (bad, cut and overlong UTF-8, lone escapes, a BOM, NaN, numbers, JSON, expressions, repeats, `each` and states past their limits), each refused or drawn without a sanitizer report on every board by `test_regress.py`; its `--check` fails a case that drifts or no longer exists
- the luminode fuzz target feeds each input again in pieces its own bytes cut, and aborts unless they parse to the whole parse's document or are refused with its error (`panel/test/fuzz_luminode.c`)
