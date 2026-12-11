# UI-4 — The safe area, and what an app may claim back from it

## need

UI-3 reserves a strip along each edge. `TOUCH.md` rule 2 forbids overlapping
touch surfaces, but **a strip is a motion filter, not a touch surface**: a
press inside reaches the app, and only a drag inward past a threshold is
claimed. That leaves a control whose whole interaction is a drag, which dies
when grabbed inside a strip.

The renderer used to inset every root by the strip width, with `"bleed": true`
to opt out; 39 documents set it, so it protected nothing, and the owner
decided on 2026-09-20 to remove it.

A drag-only node placed at an edge on purpose may claim its rectangle back
with `"touch-action": "none"` or as a `drag` node (UI-57), on every edge but
the top, which carries settings, how a person leaves a broken app. Back and
home are claimable (display-fleet#887). `lumilang/uicheck.py` reports draggable
nodes only, or the check would be switched off.

## accepts

- no document root is inset for the system gesture strips; `bleed` does
  not exist as a schema property
- a node may claim a strip back with `"touch-action": "none"` or `drag`, and
  the runtime honours the claim on the left, right and bottom edges only
  (`panel/test/test_gesture.c`)
- a claim on the top edge is refused by the checker rather than silently
  ignored
- the tree dump carries the strip width and each node's claim, so the
  check is a pure function of a dump
- the checker reports a draggable node in a strip and says nothing about
  a tappable one
- a stated reason on a node turns the finding into advice, as rule 17
  requires

## note

Built as `check_gesture_strips` in `lumilang/uicheck.py`, with
`lumilang/test_trees/gesture_strips.json` (failing) and `gesture_safe.json`
(passing) fixtures. The passing one holds a button against the rim and asserts
no finding, which stops the check drifting into "no target near an edge". The
checker depends on the strip width the dump carries (`panel.safe`) and each
node's `touch-action`, not on the inset, so the 2026-09-20 removal left it
unchanged. `lumilang_safe_inset()` and `lumilang_set_safe_inset()` stay, reading the
raw width: the provisioning screen pads itself on purpose. Removed 2026-09-20
(`~/research/decisions.md`): the default root inset, the `bleed` property, and
the key from the 39 documents that set it. Knowingly unmet: the automatic
inset was looked at on the composed bench set only, and is moot.
