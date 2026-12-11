# WEB-18 — The virtual panel ships as one artefact per firmware build, and names what it bundles

## need

The virtual panel reaches Home Assistant inside the lumilang
integration, which fetches it pinned; it is a copy of this tree's
renderer, fonts and third-party code leaving the repository. Unless one
build makes it, versioned with the firmware, a browser can show a
different renderer from the glass beside it, and a bundled file whose
licence nobody listed ships unnoticed.

## accepts

- main's CI publishes `virtual-panel-<fw>.tgz`: render.wasm, wasi.js, panel.js, `bundle.json` (fw, commit, sha256 and raw and gzip bytes per file) and `LICENSES`
- `fw` in `bundle.json` equals the firmware version the same commit builds, and the pages job refuses to publish when it differs from the `firmware.json` it publishes
- `LICENSES` names every bundled third-party part (LVGL, lwjson, wasi-libc, Figtree, Young Serif, Phosphor) with its licence, and a CI test fails when a file in the tarball maps to no line
- the tarball's size is a record in `benchmarks/` (MEA-1)
- main's pages job serves it on GitHub Pages, fetched with no token, at `<store origin>virtual-panel/<fw>/virtual-panel.tgz` (the dev origin `panel/main/store_url.h` compiles in), and `<store origin>virtual-panel/index.json` maps every fw published there to that file's sha256 and bytes
- a published version is immutable until pruned: every publish carries forward from gh-pages byte for byte the 20 most recently published `virtual-panel/<fw>/`, any fw a published `firmware.json` names and every fw `tools/websim/pins.json` pins, removes the rest, and lists what stays in `index.json` oldest first
- lumilang-ha's `VIRTUAL_FW` is pinned, and its CI fails unless `index.json` lists it with `"pinned": true`, so a pin that would rotate away is refused when it is bumped; a publish reads the index and the new tarball back from Pages and checks its sha256

## note

Built: `mkwebsim.py --bundle`, uploaded by os-e2e as `virtual-panel`,
published by the pages job beside the dev store. `fw` is plugc's
version of the workflow's PANEL_SET, which at e935df0 gave
0.1.2+7a3103d1.e935df0, the esp32s3 image's own. render.wasm also
links Montserrat and compiler-rt, so LICENSES names them; cJSON is
gc'd out. Not yet seen from main's CI. Size:
benchmarks/virtual-panel-size.yml. Not a GitHub Release: the repo is
private and has none, so a fetch would need a stored token.
Production goes on the production store origin beside the customer
firmware (planned).
