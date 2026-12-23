# CAP-15 — A GPU host draws a whole LumiLang frame from one ordered list, where and in the order the CPU draws it

## need

A phone or a browser has a graphics chip, and a frame of a rich screen costs the processor more than a refresh allows at
the display's real size. A host can take every draw of a frame as one ordered list (behind a macro no firmware build
sets) and let the chip draw it. What the list cannot hold stays the processor's and keeps its place in the order, so a new
paint kind is slower, never wrong. The host may antialias differently; it may not misplace, misorder, drop or mis-answer.

## accepts

- over the engine's examples the list's picture is the CPU's but for edge blending, at rest, while it moves and under a finger; a planted fault (square corners, flat fills 1 px off, red and blue swapped) fails (`lumilang/frame_list/test/frame_list_compare.py`, `test_frame_list.py`)
- WebGL2 and OpenGL ES draw the same list with the same shaders, and both pass (`lumilang/frame_list/test/test_frame_list.py`)
- a draw the list cannot hold is the CPU's piece at its place in the order; a piece that moves leaves nothing behind (`lumilang/frame_list/test/test_frame_list_layers.py`, `moving_piece`)
- a frame that lost draws says so, and a lost context throws, so the host draws that frame by the CPU and goes on from the same state (`lumilang/frame_list/test/test_frame_list.py`)
- no chip's build sets the macro or lists its sources; the engine refuses it without 32-bit colour; the fragment shader discards no fragment (`lumilang/frame_list/test/test_frame_list_macro.py`)

## note

2026-12-02: the owner ruled that GL renderers may render differently; edge and antialiasing differences are accepted.
2026-12-22: the list replaces the polygon and 3D scene sinks. No figure from a real graphics chip is recorded yet.
