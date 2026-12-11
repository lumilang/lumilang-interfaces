# DEV-66 — A home-screen widget lets a finger set a slider, an arc or a pad with dense taps

## need

A person moves a brightness bar, a blind's position, a thermostat's arc or an X/Y pad from a phone's home screen.
A widget takes a tap and never a drag, so a document that draws such a control left the person nothing to press.
The owner decided on 2026-12-03 that a dense row of tap steps replaces the one drag, for slider tracks in still
surfaces, and that the Android app lays them, so the document stays a plain slider, arc or drag node. A step is half
the 7 mm touch minimum of TOUCH.md, which is below that minimum on purpose: the finger's choice among steps is
the control, and the first and last position are always reachable.

## accepts

- the app lays one tap area per position along each value surface the engine reports (a slider, an arc, a box with a drag on x, y, both or an angle), 3.5 mm apart (`android/test/test_widget_picture.py`)
- a surface has floor(length / 3.5 mm) + 1 positions from 0 % to 100 %, the first and last each with an area, the end areas half a pitch wide: 17 on a 59 mm slider (`test_widget_picture.py`)
- at 2x pixels the same millimetres give the same count in twice the pixels (`test_widget_sharp.py`)
- a tap sets the value at its position through the engine's own press: a slider's or a pad's at the pixel, an angle drag's by a press that moves along the ring and back (`test_widget_picture.py`)
- the first area reads 0 and the last 100 on a slider, a reversed slider the other way round, a vertical one from its bottom (`test_widget_picture.py`)
- a step larger than the pitch sets it, so no two areas mean the same value; a part that wraps has none twice at the seam; a relative drag gets none (`test_widget_picture.py`)
- an x and a y part make a grid of both, all four edges included (`test_widget_picture.py`)
- one widget holds 64 areas shared by all its surfaces: past that every pitch grows by the same factor down to the ends, and the app logs it (`test_widget_picture.py`)
- the areas are made again only when a row's box, pad, press or value part moved, not for the redraw of a clock or an unrelated key (`android_widget.c`)

