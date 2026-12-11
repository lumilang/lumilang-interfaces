# UI-1 — Anything a finger touches follows the design guide

## need

Every plugin draws its own screen, so usability is decided by whoever wrote the newest plugin, and a panel where each app sizes buttons its own way is a collection of demos that share a boot. `lumilang/TOUCH.md` is the standard and this requirement makes it binding. It covers what a finger imposes: a minimum target size that moves with the size class, no overlapping touch surfaces, layout containers transparent to input, feedback fast enough that a tap is not repeated, destructive actions kept away from ordinary ones. The numbers let something other than a reviewer check them; `lumilangcheck.js` validates documents in CI.

Going under a floor is allowed when stated, so a checker can tell an exemption from an oversight (a 320x240 panel is a real trade). Documents nobody touches are exempt. Plugins written before it are expected to fail; that backlog is why the guide matters.

## accepts

- every interactive node meets the minimum target size for the panel's size class, or carries a stated reason it does not
- no two interactive nodes overlap, and a container with no action of its own does not take a tap aimed at what contains it
- a UI change is rendered and looked at on more than one panel size before it is accepted
- every document in the tree is rendered in CI at every panel in `lumilang/TOUCH.md` section 13, the 480x480 square panel included, and a row CI does not render stops the simulator publish (`tools/websim/mkwebsim.py`)
- a tap produces a visible change within 100 ms, whatever the work behind it takes
- the guide's rules are stated as numbers, so a checker can be written against them rather than a reviewer relied on
- each row of `lumilang/TOUCH.md` section 13 that names a board file states that board's density within 2 %, a round panel's stated size counted as its diameter; `tools/test_boards.py` fails otherwise
