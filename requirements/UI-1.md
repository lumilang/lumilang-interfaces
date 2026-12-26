# UI-1 — Anything a finger touches follows the design guide

## need

Every plugin draws its own screen, so usability is decided by whoever wrote the newest plugin, and a panel where each app sizes buttons its own way is a collection of demos that share a boot. `lumilang/TOUCH.md` is the standard and this requirement makes it binding. It covers what a finger imposes: a minimum touch area, one for every panel size, no overlapping touch areas and room between two, layout containers transparent to input, feedback fast enough that a tap is not repeated, destructive actions kept away from ordinary ones. The numbers let something other than a reviewer check them; `lumilangcheck.js` validates documents in CI.

Going under a floor is allowed when stated, so a checker can tell an exemption from an oversight (a 320x240 panel is a real trade). Documents nobody touches are exempt. Plugins written before it are expected to fail; that backlog is why the guide matters.

## accepts

- every touch area is at least 6.5 mm on its short side on every panel, measured where a press lands and not on the drawing (UI-64), or carries a stated reason why it is not (`lumilang/uicheck.py`); something destructive never does (a reviewer)
- two touch areas do not overlap and lie at least 0.2 mm apart, except a tap area drawn on purpose over a drag (`lumilang/uicheck.py`)
- a press that no touch area holds is nobody's; a gap between two drawn keys may lie inside their touch areas, and then the nearer key takes it (UI-64)
- a container with no action of its own does not take a tap aimed at what contains it
- what cannot be undone asks first, offers an undo, or has a touch area of at least 9 mm with 3 mm to the next; it never stands beside the screen's most used control (a reviewer checks this: the format cannot mark such a control)
- a UI change is rendered and looked at on more than one panel size before it is accepted
- every document in the tree is rendered in CI at every panel in `lumilang/TOUCH.md` section 13, the 480x480 square panel included, and a row CI does not render stops the simulator publish (`tools/websim/mkwebsim.py`)
- a tap produces a visible change within 100 ms, whatever the work behind it takes
- the guide's rules are stated as numbers, so a checker can be written against them rather than a reviewer relied on
- each row of `lumilang/TOUCH.md` section 13 that names a board file states that board's density within 2 %, a round panel's stated size counted as its diameter; `tools/test_boards.py` fails otherwise

## note

Decided on 2026-12-26: 6.5 mm and 0.2 mm, one rule for every panel size instead of one per size class. Not every example meets it yet.
A home-screen widget's dense steps (DEV-66) are 3.5 mm on purpose. An arc ring's thickness is not measured by `uicheck`.
