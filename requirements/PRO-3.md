# PRO-3 — No silently dropped frames

## need

A server that cannot tell whether its screen arrived has no way to
recover. Frames queue; a full queue is reported, never discarded quietly.

## accepts

- a burst of frames sent back-to-back all take effect
- an overflow produces an error frame

## note

`ui-client/` was deleted on 2026-09-04 and this entry's only marker went
with it. There are no frames in panel to drop or to queue: nothing sends
it a screen or a state update at runtime, so there is no burst to take
effect and no overflow to report.

The only queue in `panel/main/` is `panel_mqtt_log.c`'s outbound log-line
queue, which is the debug sink and not this. `ctrl_channel.c` handles one
fed line at a time and answers each on the same channel.
