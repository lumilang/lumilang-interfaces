# PLG-98 — The panel is handed only a frame it can draw, a source that cannot give one is refused with a named reason, and the last good frame stays

## need

A panel draws an LVGL binary (`lumilang_image.inc`: magic 0x19; RGB565,
RGB565A8, A8, I1, I2 or I4; each side at most 2x the display), and a baseline
JPEG only where its build has a fast decoder and it asks for one (PLG-95's
`fmt=jpeg`), so a camera's JPEG, PNG or WebP is converted before the wire.
PLG-95 and PLG-96 govern the wire and the panel's refusals; nothing governs
the source side, where Home Assistant hands over whatever a camera claims.

Measured 2026-09-30 through `camera_feed.py` on Home Assistant 2026.9.4 (MEA-1
premise: x86_64, 16 cores, Pillow 12.3.0, Python 3.14): all 24 accepted
sources gave one bounded RGB565 frame in 16-246 ms. But a 121 MP PNG took
3,021 ms and was accepted; a 400 MP PNG raised an uncaught
`DecompressionBombError` and a bare 500; truncated and garbage sources
answered 503 with no reason; a dead source's last frame is served with 200 and
the same ETag, nothing saying it is old.

## accepts

- every frame handed to a panel is the format it asked for (PLG-95): one LVGL binary of at most the asked box x 2 + 12 bytes in an encoding the panel's header check accepts, or a baseline JPEG of at most the asked box re-encoded by the server; a test feeds PLG-99's matrix (each format, orientation, size from 1x1 to 400 MP) and checks every 200 body, and a source's own JPEG, PNG or WebP is never passed through
- a source over a named byte limit, or decoding to more than a named pixel count, is refused before decode, and no source holds Home Assistant's loop or executor for more than 1 s of decode
- the limits are recorded with the memory the worst accepted source adds, measured under MEA-1
- a refusal is one of a closed list of reasons (too large, too many pixels, not an image, unsupported format, truncated, source unreachable, source timed out, stream not ready, stream stills unavailable) and reaches the person as text: in the editor's tile and inspector, in the integration's diagnostics and, for a missing library or address, as a repair issue
- a status of 500 or 503 with no reason is never the answer
- a source that fails after a good frame keeps the last good frame on the glass and in the slot, and a frame older than a named limit (60 s by default) is drawn with a stale marker or its placeholder and never as live; the ETag of a stale frame does not change (today unlimited and silent)
- a stream-only camera that is not warm answers the first request with the reason `stream not ready` and a `Retry-After`, and its frame is on the glass within 15 s of the bind (today one 503 then 200 in 68 ms); where the library is missing, the answer is the named reason, not a 503 forever
- every format outside the decoded list is refused as `unsupported format` and never sent to the panel undecoded, and each format inside it is listed in the integration's documentation with the figure it was measured at
- the plugin's frame and its refusals respect PLG-96's memory rules without restating them: a frame that would not fit the target board's picture limit is not sent, and the panel reports the bytes and the reason (PLG-95)
- proved on: host (a table-driven conversion test in lumilang-ha/tests over PLG-99's matrix; panel refusals: a fake-LVGL test until 2026-11-15 (records port: display-fleet#4178)); e2e fake Home Assistant (lumilang-ha/harness, reasons read back in the editor); lab Home Assistant plus the QEMU panel (`espsim shot` draws a good frame, keeps it through a failing source, marks it stale); glass: none yet
