# PLG-96 — A picture costs the wire and the panel's memory about its own pixels, and an unchanged one almost nothing again

## need

The owner challenged on 2026-09-29 that this is efficient enough, and asked that pictures end up in PSRAM where available. A picture sent inline in the
document costs more than its pixels on the wire, is sent again with every new
document, is held more than once in RAM while it arrives and after, and is
checked against internal RAM even where PSRAM would hold it, so larger
pictures are refused. PLG-95's link, meant for cameras, entity pictures and
album art, is not built on the panel yet.

## accepts

- every figure below is for a picture of at least 4 KB raw (icons are built-ins), measured on the host renderer with the PSRAM model and, once a board with confirmed PSRAM is online, on its glass under MEA-1; PLG-95's revalidation is keyed on the picture, not the node a new document rebuilds
- on its first delivery a picture costs at most its raw pixels x 1.05 + 1 KB on the panel's network link, framing included
- while a picture's bytes are unchanged, a new document, an editor save, a state change or a reconnect costs it at most 1 KB on the wire and no second copy in RAM, as long as the picture stays on the glass; a test counts the bytes over ten document replacements and a reconnect
- a picture no longer on the glass may be kept for a later return only within a bounded cache (a named limit that the memory budget counts); beyond it, returning costs a first delivery again
- receiving, checking and drawing a picture takes at most its raw size + 32 KB of RAM at the peak, and holds one copy while drawn
- a picture that fits in free PSRAM with its reserve is not refused for lack of internal RAM
- on a board with PSRAM, a picture's bytes (its pixels and any copy of them) live in PSRAM: internal RAM rises by at most 1 KB per picture held (a named constant), measured with and without the picture on the Kitchen page
- on the host renderer with the PSRAM model, a full-screen RGB565 picture draws at 480x320 and 800x480, and a page of six 1x1 tile pictures draws on both; on glass once a board's PSRAM is confirmed on hardware
