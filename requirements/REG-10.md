# REG-10 — A `need`/`accepts` entry states an observable product property, not the internal mechanism or narrated history that delivers it

## need

`requirements/UI-48.md` (137 lines, on the still-open `box-clip-fill` branch) drifted from a requirement into an implementation narrative: its `accepts` lines name internal function calls (`lv_draw_sw_mask_radius_init()`, `line_fill_polygon()`) and an exact LVGL object flag, and its `need` narrates a stroke-clip bug fixed mid-PR. The owner's verdict was that it read as the full target architecture, no longer a requirement.

This is REG-9's bias one level down: `need` and `accepts` earn their place as what a later reader checks without opening the diff, and `CLAUDE.md`'s bar, that someone who has never seen the code could rebuild that part from them, cuts the other way once the text assumes the code. A named function or flag is what a rename invalidates silently, and nothing re-checks a register entry against a rename as `reqtrace check` does an `@req` marker. Mechanism, rejected options and bug stories stay out of the register.

## accepts

- a `need`/`accepts` entry describes a durable, observable property of the product — real behavior, a measured number, an input/output relationship, a UI-visible property — checkable by a later reader with no diff and no implementation file open
- a `need`/`accepts` line does not cite a specific function, variable, or flag identifier as the subject of what it requires (e.g. "calls `lv_draw_sw_mask_radius_init()`", "sets `LV_OBJ_FLAG_USER_3`") — citing an identifier *as an example of the anti-pattern* (as this entry does) is not the same claim and stays fine
- `need` does not narrate the history of a bug found and fixed mid-change — what broke, what was tried, what fixed it goes in the PR description or a linked `~/research/` report, cited by a `need`/`accepts` line rather than restated inline
- UI-48 (`requirements/UI-48.md` on display-fleet#808) is the citable instance of the anti-pattern: four named identifiers and a narrated stroke-clip fix, left untouched by this entry
- a corrected shape states the observable property ("a `line` child's fill and stroke are both clipped to its parent box's radius, antialiased, when `clip: true`"), with the mechanism in code comments at the call sites and design reasoning in a linked `~/research/` report

## note

Not mechanically checkable in full, the same honesty FMT-3's note states
for its own judgment call: whether a given noun is "the mechanism" or "the
observable property" is a reading, not a grep, though a `need`/`accepts`
block containing a `lv_`/`esp_`-prefixed call or an `LV_OBJ_FLAG_*` token is
a cheap grep-able smell worth a reviewer's second look. This rides on the
same review discipline REG-9 already names for its own comparable
judgment call — `/code-review`/`/simplify` and their findings comment, and
`.claude/skills/behaviour-review/` for how work itself gets structured —
rather than inventing a second, weaker mechanism alongside those.
