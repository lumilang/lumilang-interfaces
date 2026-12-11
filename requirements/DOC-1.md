# DOC-1 — A committed document is corrected in the same change that makes it wrong

## need

DOCS.md's "Stay current, not just small" section already states the rule in
prose: when a fact changes, the document that owns it is updated in the
same PR, not left for whoever next notices the disagreement. That doctrine
had no register entry, so nothing could cite it the way an `@req` marker
cites code — the same gap a rule for tools closed for a tool's own claims against
its documented behaviour, applied here to the documents describing the
system itself (`CLAUDE.md`, `DOCS.md`, `ENVIRONMENTS.md`, a project
`CLAUDE.md`, `panel/PARTITIONS.md`) rather than a tool's
runtime behaviour.

`reqtrace` counts a DOC-1 marker in a `.md` file's HTML comment (#436),
but none is placed and no script enforces this, unlike the rule for tools (traced to
real files) or REG-1/2/3 (each backed by an enforcing script). This entry
is cited in prose, not traced; `reqtrace check` passing says nothing about
whether it holds.

## accepts

- a change that makes a committed, reader- or agent-facing document (not a
  `~/research/` working note) state something no longer true corrects that
  document in the same PR as the change, per DOCS.md's "Stay current"
  section
- a new architecture-level fact with no existing owning document (a new
  capability, plugin kind, board tier) gets documented in the document
  whose domain it falls under, or a new one only if none exists
- related: a tool's own claims matching its behaviour, DOCS.md
  (the doctrine this entry gives a register hook to)
