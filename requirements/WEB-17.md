# WEB-17 — A browser is a panel - the firmware's renderer, announced, sent documents and tapped as glass is

## need

Someone without a board, or with an old tablet, should get a panel
that a server cannot tell from glass: it announces, is sent documents,
reports and emits over the same topics. render.wasm already draws what
the panel draws (WEB-7) and runs a live session with touch (WEB-10);
what is missing is the panel half around it, and a check that this
half says what the firmware says. A virtual panel that drifts from the
firmware's protocol would pass its own tests while a server built
against it breaks on glass. Decision: lumilang-business
research/virtual-panel.md.

## accepts

- `tools/websim/panel.js` drives render.wasm through `tools/websim/wasi.js` by import, and parses no LumiLang document itself (`wasicheck.py check` stays green)
- given an injected transport, it publishes a DEV-18 announce whose `display` block is the chosen size or the viewport, plus `virtual: true`, a field glass never sends, so it is never read as board evidence
- `tools/websim/test_panel.js`, run in CI, sends watch-launcher over the fake transport and sees the render report, then taps each button and sees the same `emit` verb `lumilang/examples/watch-launcher/test_tap.mjs` expects
- it hands the transport the same last-will status a board registers, and `test_panel.js` sees that status published when the fake transport drops
- lumilang-ha relays a browser panel through HA's websocket API, and these names are a contract every release keeps: `lumilang/virtual/connect {panel_id}` (events `{leaf, payload, retain}` for the id's `dn/`, retained first; `{end: "replaced"}` to an older holder)
- `lumilang/virtual/publish {panel_id, leaf, payload, retain}` accepts only `up/` leaves of an id it holds and refuses an announce without `virtual: true`; `lumilang/virtual/mirror {panel_id}` is a configured panel's `dn/`, read-only
- its e2e test sees a scripted client on an id *Add a panel* issued showing its room (display-fleet-ha#30, #37), and HA's page `/lumilang?panel=<id>`, the link *Add a panel → Virtual panel* gives, makes the browser that opens it panel `<id>`, a path every release keeps
- it announces the build's `theme` cap and hands `dn/lumilang/theme` to the renderer as `lumilang_remote.c` hands it to the core; what the renderer did goes up retained on `up/lumilang/theme`
- a theme that is not JSON or that the renderer exits on is refused, a cleared retain puts the panel's own theme back, and a new instance boots on the last theme taken (`test_panel.js`)
- pointer events faster than frames reach the renderer as the board's touch reaches LVGL (a press and release are latched, a move reads as the latest point): `touch()` replaces a queued move with the newer one and never drops a press or release, so a drag is where the finger is at lift and nothing replays after it
- `test_panel.js` sees a relative drag fed three moves a frame hold, at lift and after it, the value one move a frame to the latest of them gives
- it draws in its display's colour format: `display.color` `mono` or `bwr` (an e-paper board) is the renderer's `--color epd`, the board's own frame (UI-96, UI-97), `grey` is `l8`, anything else RGB565, announced as `color_name()` in `ctrl_channel.c` does; a grey the document draws reaches it as ink or paper
- `test_panel.js` sees an e-paper display announce `mono`, draw only black and white, and stay white paper under a server's dark theme, reporting it ignored
- a card of a browser panel that goes (a Home Assistant page change) leaves its renderer, relay subscription and last frame parked for five minutes; the next card of that panel at that size takes them over with no fetch, compile, boot or second subscription; a hidden tab, an ended panel or a reconnect drops it (lumilang-ha `navigation.test.ts`)

## note

Built: tools/websim/panel.js, held by test_panel.js in os-e2e on
node's V8 over a fake transport (announce, built report, eight
watch-launcher emits, a refused document put back, the board's will).
The document's `id` comes from host_render.c's `@@LUMILANG` line, read as
plug_doc_name reads it, so panel.js parses no document. Announce
`model` is "wasm32". Relay: display-fleet-ha #30 and #37 (only ids HA
issued). The page and a dashboard card: display-fleet-ha #43. A card's panel is parked across a page change by lumilang-ha's lumilang.js; measured in headless Chromium on a stand-in relay, not yet on a live HA.
