# REG-8 — A register entry is a constraint, and a `next` entry carrying code is the sign one is not

## need

A requirement states a durable property; a defect record says one thing was
once broken. The second has homes (an issue for a live defect, `lessons/` for
the incident); the register is not one, since an entry memorialising a fixed
bug can be neither satisfied nor falsified and reads as handled while doing
nothing. Writing an entry is the move that makes a finding count, so something
must ask the question then.

Whether an entry states a property or an incident is a reading no check can
take. One half can be mechanised: `next` means scheduled, not started, so no
traced code is the expected state. An entry at `next` whose id appears in an
`@req` marker makes two claims and one is false: the status is stale, or the
markers sit on code that exists for another reason and the entry records that
work instead of constraining future work.

## accepts

- `reqtrace check` reports every `next` entry whose id appears in an `@req` marker, naming the entry and each file, because `next` states that no traced code is expected and a marker says otherwise
- the report names both resolutions - the status is stale, or the markers trace work this entry records rather than constrains - so it is a question with next moves rather than a flag somebody learns to scroll past
- it reports rather than fails, on REG-3's own argument about a check people switch off: a `next` entry acquiring its first marker mid-branch is ordinary, and failing on it would make the signal cost more than it returns
- the check is shown able to fail before a pass from it counts: a fixture register with a `next` entry and a marker for its id is caught, and the same entry at `gap` is not
- an entry that records a defect rather than stating a property does not enter the register at all; a defect still live is an issue and the incident behind it is a `lessons/` file - **not met, and not checkable**: this one is a reading. What is gated is the mechanical half above, and nothing gates the rest

## note

Three of 237 entries were defect records when this was written (2026-09-11).
Two were reduced to the property underneath: LAB-16, which recorded one verb
rename, and PLG-61, an investigation's conclusion whose accepts mostly said
"already true, not re-proven here". The third is why the gate is the one it
is: a tooling entry sat at `next` while ten files carried its marker, every marker
on code written to close a defect the entry recorded. That entry is kept, by
decision on 2026-09-11, because what made it worth keeping is a doctrine, and
a doctrine belongs in the register rather than in `CLAUDE.md`, which points
here. The rule is not "fewer entries": an entry says what must be true, and a
record of what was once false goes elsewhere.
