# FMT-13 — A document names a store version by item, version number and content hash, and the toolchain resolves it before anything is checked or sent

## need

The owner asked on 2026-10-13 for store components to be referenced by URL and version. A design built from
another author's component should say which one, exactly, and keep working when the store changes or is away. The
panel cannot resolve it (DEV-6: it renders with no server present), so the reference is resolved where lumilangcheck
runs and the document sent is the document written out. Design: research/lumilang-bundles-2026-10/DESIGN.md §A.

## accepts

- a `use` entry may name `store:<item uuid>@<version number>#<content sha256>`; one missing the version or the hash, or naming a hash the fetched version does not have, is refused `lib-version`, naming the entry
- `lumilanglib fetch` fetches every store reference a document reaches, a referenced library's own included (at most 32), from an allowed store over https (SEC-21), and writes each into a cache named by its sha256; `--offline` reads the cache alone and names what is missing (`lib-missing`)
- `lumilanglib resolve` and lumilangcheck resolve a store reference from the cache with `--lib` and never open a connection; the lock records the `store:` pin
- a store version whose document is a library artefact exports what it exports; one whose document is a scene exports its components and its root as the component `screen`
- the resolution carries each referenced version's licence and attribution, so a publisher can copy them into the new version's attribution (CLD-19)
- a pasted link `https://<store>/v1/items/<item>/versions/<seq>#<sha256>` is turned into the `store:` form; a document never keeps a URL
- a newer store version is never taken by itself; the pin changes only by an edit, after which lumilangcheck runs again
- `test_storefetch.mjs` (lumilang-tools) covers each line above against a fake store

## note

The resolver is lumilang-tools' `packages/lumilangcheck/storefetch.js` (the one network step) and `lumilanglib.js`
(`parseStoreRef`, `storeLib`, pure). Themes and store assets are not referenced this way yet (DESIGN.md §A.2).
