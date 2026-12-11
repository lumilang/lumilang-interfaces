# SEC-28 — The renderer never uses memory a screen change has released

## need

A panel draws documents and states from sources it does not control, and its screen changes at any moment: a
plugin answers a tap with another document, a page leaves, a sheet closes under a keypad. A use of memory the
renderer has released restarts the panel or corrupts what it draws and does. So no such change may leave the
renderer holding what it released, whichever way the change comes.

## accepts

- the host's event callback runs only while the renderer holds no pointer into a screen, so it may load, patch or close from inside it; it has run when the input call returns and gets each event's `from`, `text` and `local` as raised (`panel/test/test_lumilang_lifetime.py`, ASan and UBSan)
- an event a clock of the renderer raises reaches the host after that clock's work: a fling's once its last frame is applied, a script's on the next LVGL pass; at most 64 events wait, more than one input raises, and one past them is dropped and logged
- a page that leaves takes only what its own records hold, whatever pictures and looks changed or were made while it showed; a picture and a link by turns keep no memory (same test)
- a `set` or a drag that cuts the pressed record, and a sheet closed or built again under a keypad edit or keypad focus, end the press or the edit and read nothing of it (same test)
- a sheet's `shapes` group or 3D scene that draws after a patch or its own `set` shows the state then up; neither keeps a pointer to a state (same test)
- a wrapping list whose gap is negative past an item's size, a turning line with no points, a template writing a chosen text over itself and a fetched picture beside inline ones draw with no sanitizer report (same test)
- a tap on a screen whose script handler redraws it reaches the handler every time and the panel answers after each (`python3 panel/test/qemu_python.py --redraw`, QEMU esp32s3)
