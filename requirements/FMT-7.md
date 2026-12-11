# FMT-7 — A node's `when` can name a display class, so pure scenery is hidden on a 1-bit panel and the checker and the renderer both honour it

## need

The owner asked on 2026-09-30 for pure scenery to be hidden on 1-bit e-paper, where it dithers to noise. A document cannot say that today. SPEC section 5 makes the display
class - `colour`, `grey`, `mono`, `palette` - a property of the panel, and
`when` (section 4) patches only by size class: `round`, `compact`,
`regular`, `wide`, `portrait`, `landscape`. The renderer snaps every role
and collapses a gradient on `mono`, and says so, but it cannot hide a
node: a sky of four bands or a field of stars reaches a 1-bit panel as
noise. The rule is prose in the ingredient list and in no checker. The
outcome: a document-level switch a card can carry and a wrapper can prove.

## accepts

- a `when` patch may name a display class beside a size class; one node may carry both, and patches apply in the order listed, later wins, as today
- a panel declares its display class in its manifest as it declares its size class, and lumilangcheck against that manifest applies the class's patch before counting nodes and bytes (CAP-1)
- the renderer and its browser twin apply the patch: a scenery node hidden under `mono` draws nothing on a 1-bit panel, and a render for a `mono` board shows the same frame as the document with the node removed
- the tree dump for a `mono` board omits the hidden node, so uicheck and the scene flow grade what the panel would draw
- a document naming a class the device lacks renders still and is reported, as SPEC section 9 says for a kind
- the addition carries FMT-3's marker until a second, independently motivated caller beside the scene cookbook (UI-86) is named here

## note

The alternative - a manifest-side rule that a card declares what it hides
and a wrapper proves it - keeps the format still but leaves the rule
outside every document not written from a card. `grey` and `palette`
patches follow from the same key at no extra cost; whether `mono` should
also imply no animation is a product decision. Evidence:
`research/scene-cookbooks/report.md`.
