# CAP-15 — A GPU host draws LumiLang's sunk polygons and 3D scenes where and in the order the CPU draws them

## need

A proof of concept lets a GPU host (WebGL in the wasm renderer, behind two macros no firmware build sets) draw LumiLang's
polygons and a 3D scene's solids, which saves a third or more of a frame's instructions. A host that draws them in a
pass of its own puts what the CPU draws between them in the wrong place, draws round line caps square and answers a
press from geometry it never projected. The host may antialias differently; it may not misplace, misorder or mis-answer.

## accepts

- on small documents, no pixel away from an edge differs by more than 32 levels between the host's picture and the CPU's where a later CPU draw (a ring, a label, a box, flow dots) meets a polygon or a hosted solid (`tools/webgl-poc/test_faults.py`)
- a scene line is capped round at every width from 1 to 12 px: at most 1 % of a line-only scene's drawn pixels differ from the CPU's by over 64 levels under MSAA (`tools/webgl-poc/test_faults.py`)
- a press on a hosted 3D scene reaches the item whose colour the host drew at that point, on a 14 px grid at one turn (`tools/webgl-poc/test_faults.py`)
- no tracked file outside the proof of concept's own sets either macro, so a firmware or CI build leaves `lumilang.c` as main's (`tools/webgl-poc/sink_macros_check.py`; the preprocessed bytes for esp32c3-4mb and esp32s3-4mb matched main's once, at this entry's landing)

## note

2026-12-02: the owner ruled that GL renderers may render differently; edge and antialiasing differences are accepted, so no accept line bounds them.
