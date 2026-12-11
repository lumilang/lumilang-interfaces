# PLG-92 — A control's `on.change` reaches the plugin with its value, not only its verb

## need

A slider's `on.change` told the plugin that it moved (`event("dim.set")`) and not where to, so the plugin had to hold the number itself or the renderer had to know what a slider drives. The owner's direction on the blinds surface this came out of: it should go through the plugin, which defines the slit geometry and animation at runtime. A plugin that composes a control and the thing it drives needs the control's value in the same call that tells it the control changed; then the plugin's document decides which sibling moves, how and how it animates.

The seventh entry point, `event_value(verb, from, value)`, is optional and NULL for every plugin but lumilang-remote. The renderer reads the value the one way each kind exposes it (arc, bar, slider) and hands it to a second callback, so a host build with no plugin runtime points it nowhere.

## accepts

- `plug.h` declares `PLUG_API_ENTRY_POINTS 7` and `test_boundaries.py` holds the struct to that number, with the reason in the test's own comment
- `lumilang_node_value()` reads a slider's, an arc's and a bar's value and refuses a label's (host tier, `panel/test/test_lumilang_action.c`)
- firing a slider's `on.change` calls the value callback with the verb, the node id and the slider's own value, and a `sys.` verb never reaches `plug_dispatch_value()` (host tier)
- the value is a `double` and the entry point is `event_value(verb, from, value)`: a drag's 22.5 reaches the plugin as written, `from` the state key it wrote (UI-57)
- one gesture is one report: a checked tap, a control's change, a drag's release and a `set`'s emit each call the value callback alone, never the verb callback too, so lumilang-remote and the browser panel publish one `lumilang/emit` per gesture; a plugin without `event_value` gets the verb through `event` (host tier, `panel/test/test_lumilang_action.c`, `tools/websim/test_panel.js`)
- every existing plugin builds unchanged (their initializers leave `event_value` NULL)
