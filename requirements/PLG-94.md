# PLG-94 — lumilang-remote renders a server's LumiLang document full-screen over the broker, patches its state and sends its emits back

## need

The panel is a rendering client for a server
application (#889): the server publishes a document and state, the
panel shows it full-screen, both update at runtime, and every emit
and claimed swipe goes back. Retained doc and state mean a panel that
boots while the server is down still gets its screen; patches are
live deltas. A document the renderer refuses must not stay the
plugin's current one, or every later patch retries it.

## accepts

- `dn/lumilang/doc` (retained) replaces the document, `dn/lumilang/state` (retained) replaces the state, `dn/lumilang/patch` merges top-level keys with `null` removing; each is bounded by CAP-6 (the tree format limits and `LUMINODE_HEAP_RESERVE`), never by its text length, and refused whole
- every emit, claimed swipes included, is published to `up/lumilang/emit` as `{doc, v[, value][, dropped]}`; offline emits are dropped and counted, never queued
- an emit carrying the longest document id, verb, field, stamp and drop count is published whole and never written past its buffer (`test_lumilang_remote_emit.c`, under ASan)
- a document id reaches `up/lumilang/emit` and `up/lumilang/report` as JSON-safe text (a quote, backslash or control byte becomes a dot), and a document whose id is 40 bytes or more is refused as `{"what":"doc","why":"id_too_long"}` with the document on the glass kept, never named by a cut of its id (`test_lumilang_remote_emit.c`)
- `up/lumilang/report` (retained) carries the renderer's counts for each new document, or a refusal naming what and why; a refused render also names the error (`"err"`) and carries the renderer's counts (nodes, and line/col of a parse error); a refused document reverts to the last good one
- before any document, and after the retained one is cleared, a placeholder names the panel and its link; every render carries `sys_link`
- a document published live (not the broker's retained replay on a subscribe or reconnect) whose bytes differ from the last seen brings Remote screen to the front when the panel is on its home app or has not been touched for `PLUG_FRONT_QUIET_MS` (60 s)
- the first retained document after a boot also takes the front under that rule, so a restart or a wake that fetches the document draws it instead of leaving the launcher in front; a later replay (reconnect) never does (`test_lumilang_remote_front.c`)
- an app in use (touched within that, or the settings sheet or a modal up) is never displaced, and `up/lumilang/report` says `{"t":"held","id":<doc>,"shown":false,"why":"app <id> in use"}`; a state, a patch and a replay never move the front, and the held document is what opens by hand (`plugin/plugins/lumilang-remote/test_lumilang_remote_front.c`)
- the application reports each render's outcome to the runtime (`plug_set_render_result`), and `plug.c` still names no renderer
- tools/lumilang_remote_server.py publishes a document and state, prints emits and flips state on a tap; the lumilang-deploy skill's `lumilang_deploy.py` checks a document against each named or live board and puts it on all of them at once, one result line per board once its own `built` report arrives
