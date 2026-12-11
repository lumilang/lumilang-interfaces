# DEV-23 — Memory is only read and written where it belongs: no out-of-bounds access, use after free or unchecked outside index

## need

The owner asked on 2026-10-03 for a requirement on memory leaks and pointer safety. The firmware is C, and on an ESP32 a bad pointer often does not fault:
it reads someone else's memory and carries on, which is worse than a crash. The
same day `names_needed()` was found walking packed coordinate data as if it
were nodes, indexing the string pool's chunk table out of bounds in 7 of the 48
example documents, and sizing a 10 KB arena from a coordinate (#1495). Nothing
had noticed. Every access must be to memory the code owns, in bounds, while it
is alive.

## accepts

- **No out-of-bounds access, no use after free, no double free, no
  uninitialised read, no unaligned access on targets that fault on it**, in our
  code. A handle or index from outside (a node index, a pool offset, a length
  in a message) is checked before it is used.
- **Borrowed pointers have a stated lifetime.** A pointer into a document, a
  pool or another module's buffer is only kept while its owner guarantees it
  (for example, widgets are deleted before the tree they point into); where
  that holds is written at the declaration.
- **Checked by tools in CI:** host builds of the parser, the renderer's logic
  and the plugin logic run under AddressSanitizer and UBSan, the parsers of
  network input are fuzzed under them, and a finding fails the build.
- **New code follows the pattern the old code was fixed into:** walks over the
  node array go through the tree's own stepping (`luminode_first`/`luminode_next`/
  `luminode_step`), never `h++` over slots.

## note

Status today (2026-10-03): `luminode.c` and the template expander are fuzzed under
ASan/UBSan (`panel/test/fuzz_luminode.py`, `fuzz_templates.py`), and
`test_luminode.py` runs under them. Not yet covered: the renderer's host tests
(`test_lumilang_*`) are built without ASan/UBSan; the theme message, OTA manifest,
control verbs and plugin packages are not fuzzed. #1495 fixed the one known
out-of-bounds read.
