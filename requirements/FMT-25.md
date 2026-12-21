# FMT-25 — Language words are kebab-case everywhere, and paint written on a node draws as its style does

## need

Models write paint (colour, font, border, radius) on the node, as in CSS, in kebab-case (`background-color`), and the
guide's opposite rule ("paint goes in `style`") cost the most logged errors of any rule. The language has one spelling,
kebab-case, in documents, on the wire and in the engine's word table. The checker reads paint written on a node as that
node's `style`. Not every sender runs the checker (a plugin's or script's `view()`, a publish straight to the broker, an
assistant's screen tool), so the panel draws such paint itself: a screen that looks right in a renderer is not dark on the panel.

## accepts

- every word the language defines (`background-color`, `text-align`, `margin-left`, `scale-mode`, `surface-2`, `on-accent`, `space-between`, `to-right`, `ease-in-out` ...) has one spelling, kebab-case, in the schema, the engine's word table and every document
- state keys, parameters, class and component names, ids and free text are not touched
- `lumilangcheck` reads a snake_case word as its kebab-case word with one info note, and `--fix` writes it in kebab-case; an enum value only under a key the schema gives that enum, and a key that also takes free text is never rewritten
- `lumilangcheck` accepts a style key no node kind takes as a property (`background-color`, `color`, `border-radius`, `font` ...) written on a node, or in a size-class patch of it, and moves it into the node's `style` (its `style.when`) before every check
- a key a kind takes itself (`width`, `gap`, `padding`, `text-align`, `tint` on an image, `from` on a scale) stays where it is; `from` and `to` on an arc are paint
- a key written on the node and in its `style`, or in both spellings, or spelt camelCase, is refused naming the exact word to write
- a `style` object is still read; `lumilangcheck --fix` writes each `style` onto its nodes, and `--emit` moves paint into `style` and changes nothing else, refusing snake_case
- the examples drawn with paint on the node (by `--fix`, then `--emit`) are pixel-identical to the originals on three boards
- a document sent as written, with paint on a node or in a size-class patch of it, draws the pixels of what `--emit` prints of it, and the panel counts none of the paint its node's kind reads as unread
- a paint key its node's kind never reads (a label's `stroke-width`, a box's `scale-width`), on the node or in a size-class patch of it, is counted in `ignored_props` by every build that counts unread node keys (host and browser; a chip image counts none)
