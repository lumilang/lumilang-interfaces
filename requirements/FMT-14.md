# FMT-14 — One read-only bundle per deploy holds the resolved document, its states, bindings and pictures, found by name and read in place

## need

The owner decided on 2026-10-13 that whole bundles ship, packed by a compositor like FrogFS for LVGL. Today a
document travels as JSON with its pictures inline in base64, held twice on the panel (the text in the parsed tree,
then the decoded copy). A bundle packs the store's files (CLD-69) for one device class, each entry hashed and
compressed where measurement says, and is read where it lies, a mapped flash partition or a PSRAM block. Design and
measurements: research/lumilang-bundles-2026-10/DESIGN.md §B.

## accepts

- the format is version 1 of research/lumilang-bundles-2026-10/DESIGN.md §B.2: a header, an index sorted by name strictly, names, 4-aligned data, an optional signature block and a trailer that is the sha256 of the header, index and names
- each index entry carries the sha256 of its bytes as stored, compressed or not, and a deflated entry is raw deflate (RFC 1951, no zlib header or adler32)
- `tools/lumilangpack` packs a resolved document, its states and bindings into a bundle at the store's paths, lifts every inline picture into `assets/<sha256>` with `src` `sha256:<hex>`, stores identical bytes once, refuses a document with `use`, a duplicate or invalid name, an unknown role and a bundle over its class's budget, each by name; `lumilangpack unpack` gives the files back
- the codec is chosen per entry: deflate for a document or state over 256 B on the `psram` class, for a picture only when it at least halves it, nothing deflated on the `internal` class
- `lumilang/engine/lumibundle.c` opens a bundle without allocating, finds an entry in O(log n), hands an uncompressed entry out in place and decodes a compressed one into a caller's buffer only after its stored bytes matched their sha256; its decoder is lent by the port (ROM tinfl on ESP-IDF)
- `panel/test/test_lumibundle.py` holds the C reader to `tools/lumilangpack/lumibundle.py` on every bundle of its corpus, truncations and byte flips included, under ASan and UBSan, and round-trips every corpus document and every store app through raw deflate
- `research/lumilang-bundles-2026-10/bench` measures size and load time against today's path on QEMU esp32s3 with PSRAM (MEA-1)

## note

A panel loading a bundle is DEV-36; a store install producing one is CLD-82; integrity is SEC-21. The digest over the
stored bytes refuses a change at rest before the decompressor sees it; only the store's whole-file sha256 (or a
signature) vouches for the writer, and a wrong decode of the right length passes. It replaces zlib's adler32.

The format changed with no version bump (2026-11-27), yet the published store has served Flappy in the old,
zlib-wrapped form (read 2026-11-30). An installed copy stays, tile and all, but after the firmware update a tap does
nothing; the log says `the script entry is refused: corrupt`. The user recovers in the plugin manager with Remove,
then Install, once the store has republished; nothing offers this. Older firmware cannot open the new form until it
updates. An app stored unpacked is unaffected.
