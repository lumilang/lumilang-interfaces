# SEC-21 — A store reference and a bundle are trusted only through the hashes a document or an index pins, from allowed https hosts with bounded reads and every offset checked

## need

Designs arrive from the store, share links, assistants and other people (the hardening brief's threat model). A
store reference makes the toolchain fetch, and a bundle makes the panel read lengths and offsets from bytes it was
sent. Hardening finding F5 showed what a fetch an author can point anywhere becomes (an image `src` aimed at a
metadata address); neither path may add another such primitive, and neither may read past what it was given.

## accepts

- the toolchain fetches a store reference only from a host on its allow-list, by https, with no credentials in the authority and no redirect followed; anything else is refused `lib-store` naming the host
- every read from a store is capped at the store's own limits (1 MiB of JSON, 256 KiB a file, 200 files) before it is held, and refused over them
- a fetched version is used only when its file list hashes to the pinned sha256 and its document to the file list's entry; nothing that failed a check is cached
- the bundle reader refuses, before using it, a header length or offset that disagrees with the bytes, an index entry out of bounds, misaligned, unordered or with an unknown codec, and a trailer that is not the sha256 of the index
- it also refuses a stored entry that is not its sha256 before any of its bytes reach the decoder, a decoded entry of another length, and a bundle over the caller's limits; all sums are taken in 64 bits
- the reader's verdict equals the Python reader's on every bundle of `test_lumibundle.py`'s mutation corpus, under ASan and UBSan, and a planted removal of one bounds check fails it
- `test_lumibundle.py` shows the decoder is not called for a deflated entry with one stored byte changed, and that an index whose decoded length disagrees with the stream is refused

## note

Gap: the planted removal of a bounds check is run by hand (the PR that built the reader records it), not by the
test itself. Who signs a bundle, and whether a panel requires a signature, is an owner decision (DESIGN.md §D.2); the format
carries the block.
