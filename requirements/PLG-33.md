# PLG-33 — The plugin API is versioned, and a break announces itself

## need

Making the API pleasant (PLG-32) means changing it repeatedly, affordable only if a change is visible rather than surprising. Stability is deliberately not required yet: this is a prototype and freedom to break the API is worth more than compatibility. What is required from now on is that a break announces itself. A capability already carries a semantic version, a plugin declares a range and the composer enforces it. Missing is the contract itself: `plug.h` is the surface every plugin builds against, and `plugin.json` carries only `"plugin": 1`, a format marker with no policy. No rule states what a break is (a changed meaning under an unchanged signature is invisible to tooling), and an author cannot read what changed between versions.

Once plugins come from a server, the rule becomes a gate: it refuses a plugin built against an API version it cannot honour, so counting starts now.

## accepts

- the plugin contract carries a version, and the composer checks it the way it already checks capability ranges
- adding a capability, a function or an optional field is a minor bump, and a plugin built against an older minor still composes
- removing, renaming or changing the meaning of anything is a major bump, and what broke is recorded where an author will read it
- a major bump during the prototype is expected and cheap; the requirement is that it is counted, not that it is avoided

## note

The server half is stated here rather than in a server requirement
because the field it will read has to exist and be true long before there
is a server to read it. Nothing in this requirement builds one.
