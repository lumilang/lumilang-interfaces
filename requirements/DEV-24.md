# DEV-24 — Running out of memory is handled gracefully, and the panel is guaranteed to restore itself

## need

The owner asked on 2026-10-03 for graceful out-of-memory handling and
guaranteed restoration, with an out-of-memory event fatal in development.
DEV-21 says running out of memory must never crash the panel; this says what
it does instead. Free internal RAM is small and moves with what the panel is
doing: the OTA watch's TLS handshake takes about 30 KB once a minute, a second
`show` was refused on the glass build of 2026-10-02, and LVGL's pool, the
parser and mbedTLS all draw on it. Running short is normal here, and the panel
must stay usable and recover on its own.

## accepts

- **Every allocation is checked.** No result of malloc/calloc/realloc, an LVGL
  allocation or a library allocator is used before it is tested; a failed one
  takes the documented refusal path of its caller.
- **The operation is refused, not half done.** A document, state message,
  sheet, plugin start or transfer that cannot get its memory is refused as a
  whole: what it already took is freed (CAP-6), and what was on the glass stays
  (DEV-9). Nothing is left half built.
- **The refusal is said, once, with the numbers.** The sender gets a reason it
  can act on (for a document: `up/lumilang/report` with what was needed and what
  was free), the log says which allocation failed and by how much, and a
  person on the glass sees a stated reason where something was expected,
  never a blank.
- **Reclaim before refusing.** What can be rebuilt is given up first: icons the pool
  holds (UI-71), caches, idle plugin state. Only then is the operation refused.
- **The essentials keep a reserve.** Wi-Fi, the MQTT session, the control channel and the OTA push path keep the internal RAM they need (today `LUMINODE_HEAP_RESERVE`, 23,384 B, kept free by the parser and every build allocation), so a short panel can still be reached, told to show less, and updated
- **Restoration is guaranteed.** After an out-of-memory event the panel returns to a known good state, every time, within a stated time: the screen that worked before is back (DEV-9) and touch, Wi-Fi, the MQTT session, the control channel and the OTA push path are up
- free memory returns to its level before the event (DEV-22), so nothing taken by the failed operation stays held
- the restoring path needs no memory it does not already hold: what it allocates is reserved in advance, or it rebuilds from what is still held (the retained tree)
- if restoring in place is impossible, the last resort is a deliberate, controlled restart that comes back with the same screen and state (persisted first) and reports why; it is a recovery (DEV-21), at most once per event, never in a loop
- **It recovers by itself.** When memory comes back, the next attempt succeeds
  with no restart; a refused operation is not retried in a loop (back off, or
  wait for the sender).
- **Fatal in development, graceful in release.** A development build stops on an unexpected out-of-memory, an allocation that fails after our own accounting said it fits (the pool's room, the reserve), with a backtrace and the largest allocation sites reported on up/log after the reboot, because that is a bug in the accounting
- not fatal in any build: an expected refusal (a load the heap's headroom or the pool's room refuses) and transient pressure in a library that handles its own failure (mbedTLS during an OTA fetch), which are logged with the numbers and counted; release builds always take the graceful path
- fault injection runs with the fatal switch off, so the graceful paths stay tested, and CI builds the release configuration too
- **Tested by injecting failures:** host tests fail the Nth allocation for every
  N along the parse, build and patch paths (and the other paths named above) and
  check that each ends in a refusal, with no leak (DEV-22), no crash (DEV-21),
  the previous screen intact and every service restored, restoring included.

## note

2026-10-03, esp32s3 on clean main: a 53 KB document parsed above the reserve,
and the build's unchecked mallocs left `heap_int` at 3,339 B; both MQTT
sessions stopped, nothing gave the memory back, and only a power cycle
recovered it. Status today: documents the pool or internal RAM would not hold
are refused at the allocation that would cut into the headroom (`luminode_mem()`, CAP-1) or before building where the pool lacks a load's room (`pool_room()`), the previous screen
stays (DEV-9). One allocation
refused anywhere refuses the whole build (F110); `test_lumilang_oom.py` fails
every allocation along parse and build in turn and each refuses the document,
keeps the previous screen and holds no byte. Open: a supervisor outside the
document path; the development-only fatal switch (`LV_ASSERT_MALLOC` halts in
every build); fault injection across the patch path; retry back-off; the
restoring path's memory and a controlled restart.

