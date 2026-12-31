# PLG-95 — An image from Home Assistant reaches a panel by a rotating link revalidated by ETag, in the size and format the panel asks for, as often as panel, network and server bear, sized against free memory before a byte is kept, and a refused one gives every byte back

## need

A camera, an entity picture and album art are pictures Home Assistant
holds behind its own credentials, so the server fetches and converts them;
the question is how the bytes travel. The owner decided on 2026-09-27 that a
camera gets short-lived URLs refreshed regularly over MQTT, and that an image
is fetched again only when it changed (cache headers, ETag). One mechanism
serves every image from Home Assistant, so a still picture costs a 304 and
nothing else. On 2026-12-24 the owner decided that the panel asks for the size
it draws and the format it decodes, and that the server answers exactly that:
a guessed size wastes bytes on the wire and memory on the panel, and only a
panel knows its box and its decoder. On 2026-12-25 the owner decided that a
picture refreshes as fast as the panel and the server support, not on fixed
timers: the panel asks for the next frame once the last is drawn, and the
server slows it only for its source's cost or its load. Built-in icons are
UI-63's glyphs.

## accepts

- the panel opens a connection for an image only through cap_https, to a link the rendered document or state binds, and fetches no other URL; it sends the slot's last ETag (a slot is the image node, not the URL) in `If-None-Match`, and a 304 is neither decoded nor redrawn
- a body streams into the image buffer with the LVGL loop running between pieces, sized from `Content-Length` against a limit derived from free memory (internal RAM above `LUMINODE_HEAP_RESERVE`, PSRAM with its own reserve where the board has it) before a byte is kept; over it the image is refused and `up/lumilang/report` names the bytes and the reason
- a tap during a fetch is delivered (QEMU `espsim click`)
- where a second frame does not fit, the next is fetched into the one on the glass and redrawn once whole, and a node deleted during that fetch frees its frame when the fetch ends, never before (asserted under ASan against a fake LVGL until 2026-11-15 (records port: display-fleet#4178))
- a frame whose header disagrees with its length, or that names no slot on the glass, is refused and freed (ASan and LeakSanitizer); the last frame or the placeholder stays
- a frame is lent to one fetch at a time; a fetch's result is read before the next starts, and one not read when the app leaves gives its frame back (`panel/test/test_lumilang_picture_source.py`, `plugin/plugins/lumilang-remote/test_lumilang_remote.c`)
- a frame written over in part by a fetch that fails is dropped to the placeholder and asked for again whole (`plugin/plugins/lumilang-remote/test_lumilang_remote.c`)
- lumilang-ha serves a bound camera, entity picture or media art from a view on Home Assistant's own web server, https whenever Home Assistant offers it
- the panel appends `w=<W>&h=<H>&fmt=<raw|jpeg>` to the link it fetches (`&` after a `?` already there): W and H the image box it draws, in panel pixels after layout and rotation (the fit, contain or cover, is the binding's and travels in no query), each 1 to 2048 and at most 1,048,576 pixels together; `fmt=jpeg` only where its build has a fast JPEG decoder (HW-185's codec, chosen by capability, never by chip name), `raw` otherwise; a new box is a new request (lumilang-firmware host test, QEMU proof of the query)
- the server answers that box and format: `raw` is one LVGL RGB565 image, `jpeg` a baseline 4:2:0 JPEG at quality 75, each inside W x H (contain) or exactly W x H (cover); a request without `w` and `h` gets the box the binding names, or the glass, as `raw`; a bad `w`, `h` or `fmt` is 400 with a one-line reason, and more sizes than a link may hold is 429 (lumilang-ha tests/test_camera_feed.py)
- a panel that gets a refusal or a frame of another size keeps its last frame or the placeholder, and draws a smaller frame centred in the box; it never writes past the frame it was given
- panels that ask for the same picture at the same size and fit share one fetch, made only while a link that asks for it lives and only when someone asks, never sooner than four times the last fetch took after it started, nor than a `pace` the binding names to slow it, and a source that fails rests 2 s, doubling to 60 s; nothing is fetched for a picture nobody asks for (lumilang-ha tests/test_camera_feed.py)
- a request whose `If-None-Match` names the newest frame waits up to 1 s for the next one, then gets a 304 whose `Retry-After` (whole seconds, 0 while a fetch runs) says when the next can start; a 503 and a 429 carry `Retry-After` too; no fixed interval paces a picture (lumilang-ha tests/test_camera_feed.py)
- the panel asks for a slot's next frame once the last is drawn, with one fetch in flight and no fixed interval; it starts no fetch whose largest frame for the box fits neither in free memory nor in the frame on the glass; it waits as a `Retry-After` on any answer says, doubles its wait (0.5 s to 60 s) after a failure or an answer that brings no new frame and names none, and waits 60 s after a refused size or a frame that did not fit (lumilang-firmware host test)
- each answer a strong ETag that is the SHA-256 of its bytes, `Cache-Control` `no-cache`, 304 with no body on a matching `If-None-Match`, 410 for an expired link and 404 for an unknown one
- a link exists only while a document binds its image, and a part the document hides is asked for none until it shows (`panel/test/test_lumilang_dev3.c`); an image that names an `age` is asked for at its own size also while its own `hidden` hides it; it rotates through the retained state, and a load that does not hold the newest frame gets it at once while the next snapshot starts behind it once due
- `age` on an image names a state key, local to the panel and scoped as a drag's `set` key is, that the engine writes: whole seconds since the picture's source last brought a frame or an unchanged answer, -1 before the first, counting on while the server is unreachable, the source is taken away or loading is paused, and -1 again when the link changes during a pause; no event reports it, a server value for the same key does not replace it, and two images naming one key leave the age of the one answered last, and an image on a layer the host puts over the screen writes none (lumilang-engine `host/test/test_lumilang_picture_age.py`)
- an image with an `age` that hides (by that age or anything else) goes on loading at its own size and is not drawn (one in a box, page or layer not shown yet is not loaded), so a frame brings it back and a failing fetch does not; `pause` on an image, a flag or an expression, stops its loading while it is true and keeps the last picture as long as the link stays the same (one that shows no picture while its `age` is 0 or more, as after a build of the screen, asks for one); a link that changes during a pause, renewed or another, or that has not answered when the pause begins, shows the placeholder until the pause ends and a new picture has loaded, and takes no other image's turn; an image that names neither is fetched as before and costs no timer (lumilang-engine `host/test/test_lumilang_picture_age.py`)
- tools/lumilang_remote_server.py --camera serves frames the same way and QEMU draws one (`espsim shot`); a frame over the limit on esp32c3 is refused, reported and freed
- benchmarks/ records on dlc35010r 200 against 304 bytes and time, heap during a TLS fetch, publish-to-draw latency, whether a tap is lost during a fetch, and the share of 304s on a still camera (MEA-1)

## note

The content-hash path over `dn/lumilang/img/<sha256>` (#981) was dropped
on 2026-09-27; mqtt-link's leaf length and subscription count could not
carry it, and one mechanism for every image from Home Assistant is less
to hold. A `sha256:` src draws its placeholder.
