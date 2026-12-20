# DEV-22 — The panel never leaks memory: free memory returns to the same level after any amount of use

## need

The owner asked on 2026-10-03, alongside the no-crash rule, for a no-leak requirement.  A panel runs for months between restarts. A
leak of a few bytes per document, per state message or per minute of the OTA
watch ends in a refusal or a crash weeks later, on a device nobody is watching,
and internal RAM is the scarcest resource on the board (the living room left
about 5 KB of headroom on the glass build of 2026-10-02). So free memory after
any amount of normal use must come back to where it was.

## accepts

- **Steady state is flat.** Repeating any operation (showing, replacing and clearing a document; state messages and patches; opening and closing settings, sheets and plugins; drags; OTA manifest fetches including their error paths; MQTT reconnects) returns free internal heap and the largest free block to the same band
- the band is within allocator noise that is stated, measured over at least 100 repetitions on the host or QEMU, and over 24 h on glass
- **Every path frees what it took**, the error paths included: a refused document hands back every byte (CAP-6), and so does a failed fetch, a dropped connection or an aborted transfer.
- **Checked by tools, not by reading:** host builds of the renderer, the parser and the plugin logic run under LeakSanitizer in CI, and a leak is a failure, not a warning.
- **Visible in the field:** up/health's `heap_int` and `heap_min` let a leak be seen as a downward trend; a fleet or glass record over 24 h shows none.

## note

Status today (2026-10-03): `lumilang-engine/host/test/test_luminode.py` runs the parser under
ASan with LeakSanitizer and a counting allocator (CAP-6); the OTA watch was
measured leak-free over 60+ fetches including error paths (#1501's audit,
QEMU). Not yet covered: a repeated-operation leak test for the renderer's whole
show/replace/clear cycle and for settings and plugins; LeakSanitizer on the
renderer host tests; a 24 h glass record.
