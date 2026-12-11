# FMT-24 — Every key lumilangcheck accepts on a node kind is one the renderer reads there, measured on the renderer

## need

A key the schema allows on a kind whose renderer never reads it there is accepted, drawn as nothing and named
by no one: a box's `align`, a spacer's `width`, a group polygon's `background-color`. Which keys each kind
reads, on the node, in a class it names and in its size-class patch, is one table measured on the renderer
itself by drawing each key on each kind and seeing whether the drawing moves or what a finger meets there
(a key read only when pressed: `hit`, `zone`, `hit-items`, `drag`, `touch-action`); lumilangcheck refuses every key
outside it, the engine's not-read report is generated from it, and a key read only as time passes (a
transition, a keyboard limit) is listed inert with its reason.

## accepts

- `python3 tools/kindkeys.py check` fails when the committed table differs from what the renderer draws, when lumilangcheck accepts a key that changes nothing and is not listed inert, when it refuses a drawn key not listed refused with its reason, when an inert key is never fetched, and on an entry no longer true
- `python3 tools/kindkeys.py selftest` shows each of those gates failing on its mutant
- a key read only when pressed counts as read: the probe presses a grid over the screen, drags and holds, and a key that changes what takes a press, what claims it, what the document reports or the tree it leaves is read there
- `node packages/lumilangcheck/test_kind_keys.mjs` (lumilang-tools) shows a key no kind reads refused on the node, in a size-class patch and in a class no node naming it reads it from, with the kinds that read it in the fix, and a read or inert key accepted
- `python3 tools/lumilanggen.py --check` holds KNOWN_KINDS to the schema's branches less the keys the table finds unread, and `python3 lumilang/test_lumilang.py` holds the renderer to it
- every committed document passes lumilangcheck under the rule
