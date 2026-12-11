# FMT-32 — The kindkeys check passes at or below a named count of disagreements, and that count only falls

## need

Cells of the kind-key table disagree with the renderer today: transition keys listed inert that the renderer
never fetches, a colour key in a class on three kinds that the table lists as read and the renderer does not
draw, a polygon's drag in a size-class patch that the renderer draws and the table lacks. Fixing them is work
in the lumilang-tools table. Until then the check must still fail on a new disagreement, so it holds the count
at a ratchet that is set to the count measured when it was introduced and is only ever lowered.

## accepts

- `python3 tools/kindkeys.py check` exits 1 when its disagreements number more than RATCHET in tools/kindkeys.py, exits 0 at or below it, and prints the count and the ratchet
- `python3 tools/kindkeys.py selftest` shows the ratchet failing on a count one above it and passing at it, beside the mutants of FMT-24
- the ratchet equals the count measured on the head that set it, and a commit that fixes cells lowers it to the new count
