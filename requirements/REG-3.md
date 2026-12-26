# REG-3 — A requirement id is allocated once across every open branch

## need

A requirement id is a name, and about a dozen branches write the register at
once. Every one chose its next id the same way, by reading `main` and taking
the next number, the one place the ids it will collide with are not. Three
collisions happened: UI-19 and HW-16 were each allocated by two branches
(HW-16 an add/add conflict, the renumber chasing markers and citations after
review), and HW-18 by two open pull requests, found on this check's first run.

The failure is silent from inside a branch: `reqtrace check` is green on both
sides, since on each alone the id is used once. The cost is everything before
the loud conflict: two entries reviewed under one name and documents citing a
number that will mean something else. So an id is allocated once, and the
check reads what every open branch adds, not what it contains.

## accepts

- a branch that adds a requirement id `main` already defines fails a test, naming the id and where it is taken
- a branch that adds a requirement id another open pull request also adds fails a test, naming that pull request
- an id added only as `requirements/<id>.md`, with no edit to the register, fails the same test
- the check reads what each branch ADDS against its own merge base rather than what it contains, so an id present on `main` and on the branch both is still caught, and merging `main` in clears it
- a branch whose open pull request merges into another branch is read against that branch, as GitHub reads every other pull request, so an id the base already holds is not its allocation; an id it adds itself that another open pull request adds still fails; with no pull request yet it is read against `main`
- an id another open pull request adds that the history it shares with this branch already holds (a stack whose base moved on by a merge or a commit) is one allocation, not a collision; with that head's objects absent it still collides
- a collision between two other open pull requests is reported and does not fail this branch
- being unable to enumerate the open pull requests exits 2 and never 0, so `I could not ask` cannot be read as `no collision`; a register whose repository is missing, archived or renamed counts as unable, and the message names it
- a public repository's run, a fork's pull request included, needs no secret: a register whose repository is not public is named and held to the floor in `ids.json`, and an id whose prefix has no floor there counts as unable; with the reading token, or for a public register, a 404 still counts as unable
- the check is shown able to fail before a pass from it counts: `reqidcheck selftest` breaks the allocation each of those ways and confirms each break is caught
- `reqidcheck selftest` passes on a depth-1 clone with no commit of its own: the one control that needs HEAD's parent prints that it was skipped and why, and every other control runs; on a clone with that parent it runs as before
- every LumiLang repository that keeps its own register is among those the check reads, and one that is left out fails a test that names it: NOT HELD, the list is kept by hand
- no two registers hold one id with two meanings: NOT HELD, WEB-109, WEB-110 and WEB-113 to WEB-119 stand in the website's register and in the firmware's
- each floor in `ids.json` is the highest id in use: NOT HELD, it is raised by hand, and stays lower while an open pull request holds a lower id
- the check runs in CI on every pull request

## note

Why "adds": HW-16 was on `main` and on the branch, so an id-set comparison
sees nothing; `tools/reqidcheck.py` reads each branch's diff against its own
merge base, which also makes merging `main` the honest fix. Exit 2, not 0,
when it cannot ask: a collision it cannot see is the one it exists for. It
refuses when it cannot tell whose branch this is: on 2026-09-05 a detached
worktree left `GITHUB_HEAD_REF` empty and `HEAD` as the branch name, its own
pull request stayed in the list, and display-fleet#246 failed on UI-22, the id
it had added. The branch is now named from `GITHUB_HEAD_REF`, `CI_HEAD_REF`,
then the checked-out branch, and the check exits 2 if none answers. Another
branch's collision is printed, not failed, or people would switch the check
off. It does not allocate ids: that needs a lock across a dozen branches.
