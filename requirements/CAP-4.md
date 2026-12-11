# CAP-4 — lumilangcheck refuses a document the device's own parser would refuse

## need

lumilangcheck reported "accepted - safe to send to this device" for a document
the device then refused outright, "nested deeper than LUMINODE_MAX_DEPTH" (a
twelve-marker classical clock face, `research/neon-watchface.md` section 2e,
whose concentric arcs nest past the bound). `LUMINODE_MAX_DEPTH` (32 JSON levels,
`luminode.h:124`) was checked nowhere in lumilangcheck.js. That is worse than a
missing check: lumilangcheck made a positive claim of safety about a document
that cannot render, the disagreement SPEC.md section 8 exists to prevent.

`luminode_parse`'s `conv()` counts one level per value it converts (object,
array, string, number, bool or null) and refuses past the bound; keys cost
nothing. So going from a node to its child costs exactly two levels (the
`children` array, then the child object), the top-level `root` sits at depth
2, and a `layers[].root` at depth 4. A flat "15 nodes" bound
(display-fleet#271) is wrong for one of the two.

## accepts

- lumilangcheck reads LUMINODE_MAX_DEPTH from lumilang/include/luminode.h itself - the one place the device's own limit is defined - rather than keeping a second, independently-maintained number
- a document whose JSON nesting exceeds that bound is refused, naming both the document's actual depth and the device's limit, not a generic failure
- the depth is checked against the real JSON structure `conv()` walks (every value, keys excluded), not a hand-derived per-node multiplier, so a layer's root, a `classes` conditional chain and an `each` template's extra nesting count as on the device
- a test fails if the bound lumilangcheck enforces and luminode.h's actual LUMINODE_MAX_DEPTH disagree, the same one-source-of-truth shape MEA-1's template/checker field list already uses
- that test proves json_depth()'s arithmetic against the real luminode_parse(), compiled fresh from lumilang/engine/luminode.c (the same two-implementation shape lumilang_theme_probe.c already uses for UI-11), at exactly the boundary - not only against a hand-derived formula that could be wrong from the start and self-consistent anyway

## note

Landed 2026-09-10, closing display-fleet#372 and #271 (exact duplicates); host
tier only, since `lumilangcheck.js` and `luminode.h` are plain logic.
display-fleet#267 (lumilangcheck not run over every document) is out of scope.
`lumilang/engine/luminode_depth_probe.c` (a `main()` around `luminode_parse()`,
unreferenced by `PANEL_SRCS`) landed after review: the first drift test
cross-checked lumilangcheck's reader against a second regex and a hand-derived "N
nodes = M levels" formula, and was proven on a real tinylab to pass even with
an off-by-one planted in `json_depth()`, because the formula had been
recalibrated against `json_depth()`'s own output. The probe is built from the
unmodified `luminode.c` and run against a document whose depth is exact by
construction (`_nest()`, as `panel/test/test_luminode.c`'s `limits()`); it caught
a planted off-by-one at both the list-recursion and leaf-value paths, then was
reverted.
