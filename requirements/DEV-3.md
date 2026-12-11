# DEV-3 — Named state, bound to widgets

## need

Values change far more often than layout, so they travel as a separate
cheap message that updates every widget bound to that name.

## accepts

- a state update is under 32 bytes on the wire
- updating a subject redraws only the widgets bound to it
- the first state change after a build already passes over the records that read no key it moved, as every later one does, and a record reads again only when a key it reads shares one of 30 key buckets with a moved key: a patch of `note` passes over all twelve labels on other keys (`plugin/host/render/test_server_keys.py`)
- the same document with an identical state builds nothing, so a republish or a page re-sending state every frame does not drop a press in flight; a different state still reaches the glass, a changed bound `emit` the verb a tap reports (`panel/test/test_lumilang_repeat.c`)
- a state change that moves no structure patches the screen on the glass and never rebuilds it: a value beside an `each` whose rows read only their item, that list's own array (its rows realised again where it stands), and a class pick that sets a text colour no class the node always has sets (`plugin/host/render/test_narrow_repaint.py`, `panel/test/test_lumilang_dev3.c`)
- `lumilang_patch_state()` applies a state to the screen on the glass with no document text: the renderer patches against the parsed tree it retained, or rebuilds from that tree when the change is structural (`panel/test/test_lumilang_dev3.c`)
- the same document text again with a state it cannot patch rebuilds from that retained tree too, its text not parsed a second time beside it, and a tree handed over parsed is freed first (`panel/test/test_lumilang_dev3.c`)
- a value that no longer holds inside a subtree its `hidden` builds alone (a bound verb that moved) rebuilds that subtree, not the screen; a button's or arc's bound text whose key leaves the state is hidden in place and shown when it returns, building nothing (`panel/test/test_lumilang_dev3.c`)
- a document loaded in a layer over the screen leaves the screen's patch recording alone, so its next value still patches in place (`panel/test/test_lumilang_dev3.c`)
- a document up in a layer takes a new state as the screen's does (`lumilang_layer_patch()`, records-only build): only the records that read a moved key read again and nothing is loaded again (the FPS graph, `plugin/host/scenarios/fps-overlay-toggle.yml` on records)
- a sheet's state change only a build can take builds that sheet again from its retained tree, its text not parsed a second time
- a layer's state patch names only the keys that move: every key it does not name keeps its value, and a key given null reads as absent (`panel/test/test_lumilang_dev3.c`)

## note

`ui-client/` was deleted on 2026-09-04 and this entry's only marker went with it. Re-anchored to `bound()` in `lumilang/engine/lumilang.c`: a node written `"{name}"` reads the named value out of the state document, so values change without the layout being rewritten. That binding half is real. The status is `gap` rather than `done` because both accepts lines are about the message and there is no message: state arrives as a whole JSON document from the in-process plugin on every `lumilang_render()` call (`render()` in `panel/main/main.c`), so nothing of any size travels a wire, and no per-subject path redraws only the widgets bound to one name; `lumilang_render()` recognises what did not change. `lumilang_patch_state()` is the state-only entry for a caller that no longer holds its document text. Both lines close together, once something outside the device sends state; an incremental update is not worth building for a caller already holding the whole document.

