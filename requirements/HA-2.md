# HA-2 — A scroll or carousel position survives a new document, a growing list and an edit

## need

On 2026-09-29 the owner asked that scroll state be retained when the user adds items to the bottom of a list or to a carousel. A panel that jumps back to the top, or to another card, when an item arrives loses the user's place; in the editor every add becomes a scroll hunt. Measured 2026-09-29: a board keeps a container's scroll offset across a new document only by node id and in pixels, so a container with no id is always reset, and an item or card inserted before the one in view shifts the view by one. The browser's virtual panel loses every scroll position on a new document, because it recreates the display.

## accepts

- on a panel, on the virtual panel and in the editor, after a new document, a growing `each` list or an editor add, move or remove, every scrollable container and carousel shows the same item at the same offset, when items are added after it and when inserted before it wherever the item has an id or a key
- a fixture set covers a vertical list, a virtualised `each`, a paged `each`, a horizontal carousel with child snap and HA's paged screens with page dots, with inserts at each end and before the item in view
- the item in view is kept by key: the node id, else the item's key from state, else its position in the tree (the index path from the root, qualified by node type), as React falls back from a key to an index
- the position fallback holds only for adds after the item, which is why a missing id is warned about
- a scrollable container, carousel or `each` without an `id` is a lumilangcheck warning, never a refusal
- a list scrolled to its very end stays on the item it showed when one is added after it
- in a layer too: a state patch that inserts an item before the one leading a scrolled `each` leaves that item leading at its offset (`panel/test/test_lumilang_dev3.c`)
- a layer loaded again over the one up, or built again by a patch, keeps its views, and one closed first starts at its top (`panel/test/test_lumilang_dev3.c`)
- a pick of the theme, light or dark or the rotation leaves the settings sheet where it was scrolled, and a pick on the Display options page leaves that page where it was (`plugin/host/scenarios/settings-theme.yml`)
- on a board the key costs no per-node RAM: heap before and after on the busiest example is unchanged within 64 B

## note

Accepts progress 2026-10-02: the panel and the virtual panel keep a view by the item in view, through one lumilang.c (display-fleet#1195: `panel/test/test_scroll_keep.mjs` on render.wasm covers a list, a virtualised and a paged `each`, a snapping carousel and HA's paged screen, inserts at each end and before the item, a list at its end); a container or `each` without an id is a lumilangcheck warning (lumilang-tools#24); in the editor a removal keeps the screen in view (lumilang-ha `app.test.tsx`) and an add keeps a scrolled scroll or carousel page where it was on every board (display-fleet-ha#143, `frontend/perf/scrollers.mjs`). Missing: a test that moves a tile within a scrolled page in the editor.

