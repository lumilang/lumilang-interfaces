# SEC-30 — Text from outside stays text in screen JSON and in the flashing page's HTML

## need

A TV, a store, a network and the board service name things as they like. A name may hold quotes,
backslashes, braces or bytes that are not UTF-8, and a fixed buffer may cut it inside a character.
Written into screen JSON or into HTML as it came, it changes what the document says, or the parser
refuses the document and the screen is not drawn.

## accepts

- what `lumilang_json_escape()` writes between quotes is taken by `luminode_parse()` for every string of one or two bytes and for cut, overlong, surrogate and out-of-range sequences, at every room from one byte up (`panel/test/test_luminode.c`)
- a track whose title holds a quote, a backslash and a byte that is not UTF-8 gets a state that parses and shows that title (`plugin/plugins/sonos-remote/test_sonos_remote.c`)
- a published set whose title holds those and a brace is listed with that title as letters, and a set whose id is not a plain name is left out (`plugin/plugins/plugin-manager/test_plugin_manager.c`)
- an example title holding a brace is drawn as letters and is not read as a value (`plugin/plugins/example-browser/test_example_browser.c`)
- no HTML the flashing page builds holds a value of the board service or a network name with a quote or angle bracket as it came, and a link the service gives is followed only when it is https (`tools/test_page_escape.js`)
