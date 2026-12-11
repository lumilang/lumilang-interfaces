# REG-9 — A second instance of the same specific problem is the point to ask whether it is one shape, not two decisions

## need

`CLAUDE.md`'s "Less is more" says no abstraction ahead of its second caller;
the second occurrence is the right threshold for requirements too, and
2026-09-16 proved it both ways. seven agent-tooling entries gave `prgate.py --wait` a
requirement, then the `pr-wait` skill a second whose accepts admitted it added
no check beyond the first one's, then a third of the same shape: one recurring claim
(a tool built to improve agentic efficiency is actually used) written three
times. The second entry admitting it added nothing was the signal to ask; the
question came at the seventh.

The same session had the opposite failure, which is why this is a bias, not a
rule: three agent-tooling entries look like the same "does a mitigation still work"
shape and are not; each needs different evidence, and collapsing them would
have been premature abstraction the other way.

## accepts

- when a second requirement, tool, or documented decision is about to be
  written for a problem a previous one already named, the question asked
  before writing it is explicit: is this the same claim appearing twice, or
  a claim that only looks the same — not asked silently, not skipped because
  the first instance felt like a one-off
- a "yes, same claim" answer is spent as one shared requirement (or tool, or doc section) referenced from every site it applies to: the agent-tooling restructuring is the first case, one floor requirement with an `@req` marker at every tool that exists only to satisfy it, the many-markers-one-id shape HW-4 already uses
- a "no, different claim" answer stays separate, and stays separate on the
  record — those three entries are not folded together by this
  requirement's own restructuring, and the reasoning for keeping them apart
  is written down at the point they are kept apart, not left to be
  re-litigated by the next reader who assumes this requirement means
  "always collapse"
- this is not mechanically checkable: whether two things are the same shape is a judgment, not a grep; it rides on the project's existing review discipline (the `/code-review` and `/simplify` passes with their findings comment, and `.claude/skills/behaviour-review/` for how work itself is structured), not a second, weaker mechanism

## note

Not a mandate to generalise on first occurrence, which is the "abstraction
ahead of its second caller" mistake. A true one-off gets a one-off fix. This
fires only once a second instance of a specific problem is on the table, and
even then the answer is sometimes "keep these separate", as those three entries show.
