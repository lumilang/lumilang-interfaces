# requirements.yml — fields and vocabulary

The register file keeps a short header and points here. Reference for writing an entry; `requirements/CLAUDE.md` says how to write one that ages well.

The shape of the software, stated as constraints.

This file is the source of truth. Code carries `@req <ID>` markers pointing
back here, so every constraint can be traced into the tree and — the point
of the exercise — a retired constraint can be traced to everything it put
there. `tools/reqtrace.py` enforces the link in both directions.

A requirement is well-formed when someone who has never seen the code could
rebuild that part from `need` + `accepts` alone.

`title` carries a narrower, cheaper bar of its own: an agent skimming only
titles, with neither `need` nor `accepts` open, should be able to tell what
constraint this is. Reword for that, don't grow the title to reach it — a
title that doubles in length to spell itself out has traded a reading-time
cost for a scanning-time one, not paid one down.

Status vocabulary — the only values `status` may take:

  done      built, and traced to code that satisfies every `accepts` line
  next      accepted and scheduled, not started; no traced code is the
            expected state, not a defect
  open      the constraint is real but the answer is not decided yet; there
            may be partial code, but there is nothing to finish until the
            question is settled
  gap       the answer is decided and partly built: code exists and is
            annotated, and at least one `accepts` line is knowingly not met
  parked    deliberately out of scope for the proof of concept, kept on the
            record so it is deferred rather than forgotten
  obsolete  no longer true. Keeps `superseded_by` (list allowed) and its
            markers: markers that still resolve to an obsolete requirement
            are the removal backlog, and `reqtrace impact <ID>` is how it
            is read. Reserved for a requirement that had real, meaningful
            standing time - shipped, traced, used for a while, then later
            replaced (UI-31/UI-32's own history). A design corrected
            within the same pass that wrote it, before any second caller
            or real usage accrued, is not superseded - revise that same
            id's `need`/`accepts` in place instead.

Only `done` and `gap` must trace to code; `reqtrace check` enforces that,
and reports obsolete requirements that are still shaping the tree.

`glass` — optional; evidence that a physical board ran the traced code:
the board, the image version as its boot banner printed it, the date, what
was seen, and where the console capture lives. It is evidence, not a
status — `done` stays the claim about the code. `panel/main/panel_display.c`
compiles in no lab, so a `done` traced there with no `glass:` line is done
by reading; `reqtrace check` lists those without failing. Until a board has
run it, `next` with an accept line naming the boot log is the honest status.

`hypothesis` — optional; the mechanism of a hardware fault, written before
the fault has been observed on the tier that can see it. `need` says what
and `accepts` says how it is judged, first, as always; the causal story
goes here — and not in `need` — until a boot log or capture has shown it,
and then it moves into `need` (or is deleted) beside the `glass:` line that
showed it. A polished mechanism in `need` reads as settled; a hypothesis
reads as one. `reqtrace check` lists open hypotheses, and marks a `done`
entry that still carries one.

`kind` — the only values it may take:

  constraint  a decision about the shape of the software, and the argument
              for it. Most entries are these.
  capability  something the software must be able to do.
  budget      a stated number a thing may not exceed, with the measurement
              it came from. A budget with no measured figure is a wish.

`provisional` — optional, and most requirements will not have one. It marks
a requirement that is built, traced and satisfied today on an assumption
that expires: the decision inside it is right while this is a proof of
concept, and has to be made again when it is not.

This is not what `parked` says. `parked` is a status, and a status is a
claim about whether the constraint is being built at all — out of scope,
kept on the record so it is deferred rather than forgotten. These are the
opposite case. The constraint is in scope, met and shipping, and there is
nothing to defer; what has a shelf life is one argument inside it. No
honest status can carry that, because `done` is the truth about the code.

  phase    the stage whose arrival makes the revisit due, from the same
           ladder `meta.stage` names: `proof of concept` or `production`.
  when     a condition that can make it due sooner. Some assumptions expire
           with the project's phase and some expire the day there is a
           second node in the cluster, and a field that modelled only phases
           would push the second kind back into prose — which is where every
           one of these was found.
  release  what this does to a release at that phase, and the only two
           values are `blocks` and `reconsider`. Not everything provisional
           stops a product going out: PLG-27 trading rollback away on a
           4 MB board is a decision somebody has to re-affirm, and DEV-12's
           deliberately plaintext transport arriving on a stranger's wall is
           a different order of thing. Which one it is, is a judgement, so
           whoever writes the entry makes it — there is no default, because
           a default is the tool deciding it instead.
  overrides  the requirement ids this decision knowingly contradicts.
           DEV-12 said "an override of the fleet's own rule, taken
           knowingly" and did not say which rule, which is precisely what
           made the override uncheckable — a reader had to know the register
           well enough to guess. Naming ids makes the relation readable from
           both ends: forwards in `show`, and backwards in `impact`, which
           already reads an obsolete requirement's markers the same way.
           `reqtrace check` refuses an id that does not resolve, exactly as
           it refuses an unresolvable `@req`.
  revisit  what is re-examined when it fires. Without it the entry is a
           flag, and a flag is the thing that gets skipped.

`revisit` and `release` are required and at least one of `phase` and `when`
must be there; `reqtrace check` enforces all three, because an entry that
could never come due is worse than none — it reads as handled and does
nothing. The precedent is `obsolete`, which keeps its markers so that what
still resolves to it is the removal backlog: a field earns its keep when it
generates a work list. `reqtrace revisit` reads the whole list;
`reqtrace release-check <phase>` reads the half of it that a release has to
clear, and exits non-zero when something does.

`projects` — which of the `projects:` in requirements.yml a requirement binds. This tree is
several codebases, not one, and until this field existed there was no way to
ask which constraints a given project was actually under: a new project
silently inherited everything or nothing depending on who was reading.

It replaces the old `graph` field, which was a half-built version of the
same idea - `reqtrace graphs` already called it "the project graph" and
already surfaced the edges "where the projects couple" - but was
single-valued and named after concerns rather than codebases, so a format
three projects speak had to pick one of them, and `graph: parked` ended up
being a status wearing a grouping's clothes.

Every requirement must name at least one project, and `projects: all` is
written out rather than left to fall out of an empty field: binding every
project is a strong claim and should be visible as one. `reqtrace check`
enforces that the field exists and that every name in it resolves here;
`reqtrace project <name>` prints one project's whole constraint set,
including the `all` ones and the requirements it depends on from outside.

`text` — the file an entry's argument lives in: `need`, `accepts` and
`note`, as markdown, at `requirements/<ID>.md` beside the register file
that holds the entry (REG-1). This file carries what a reader needs to
know an entry exists and roughly what it is - the metadata and the title,
held to their own bar above; the argument, the contract and the history
are opened when the entry is the work, and `reqtrace show <ID>` renders
them inline. Write a new entry's `need:`, `accepts:` and `note:` here,
inline, as before, and run `python3 tools/reqsplit.py apply`: it moves
them into the file, links it, and refuses unless the result reads back
identically. A `need`, `accepts` or `note` left inline beside a `text:`
link is reported by `reqtrace check`, and the file wins until `reqsplit`
moves it.

`include` — a list of child register files, relative to requirements.yml, so a
project's requirements can sit beside its code. A child file is this file
without `meta`, `projects` and `drivers`: a `requirements:` list, its own
`include:` if it needs one, and `text:` paths relative to itself. Every
command reads the whole tree as one register; `reqtrace check` refuses a
cycle and a path that does not resolve. PLG-14 stays in this file:
plugin/plugc.py reads its `costs:` map textually rather than through the
loader.

`lessons/` — incident records: what happened, and which requirements it
produced or changed. A requirement's `need` is the argument for a
constraint a stranger could check against its `accepts`; a lesson is the
history that made somebody write it, and the two had been sharing one
field because the register was the only place with gravity. A lesson names
its requirements in its header (`lessons/TEMPLATE.md` is the shape),
`reqtrace check` resolves them, and `reqtrace show <ID>` lists the lessons
naming an entry. Distinct from `~/research/decisions.md`, which is outside
the repository.
