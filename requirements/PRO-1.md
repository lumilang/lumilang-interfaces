# PRO-1 — A panel and a server of different ages go on working together, and each knows what the other speaks

## need

Panels update themselves, and a home updates when a person gets to it. So a new panel meets an old server and, for a while, an old
panel a new one. Released firmware cannot be changed: one server must serve several generations of it. Neither side may lose its pairing
or its screen because the other was updated first, and where something is missing the person hears which part needs an update.

## accepts

- a panel's `up/announce` keeps `"v":1` and may name `"home":[oldest,newest]`, the range of the contract `home-panel` it speaks; a panel
  that names none, or something that is no range, speaks 1 (`vectors/announce.json`, run by every server)
- a server ignores a field it does not know, and offers a panel it shares no number with (same vectors)
- abilities inside a number are named (`caps`, DEV-18), so a server sends them only to a panel that has them
- `contracts/contracts.json` names every number, and what each release speaks; a number, a release or a frozen message taken back fails
  (`tools/contracts.py check`)
- a change is tried with the last release of the other side before it is merged (lumilang-homeassistant `scripts/versions_e2e.py`)
- what a part says about its version never switches a protection off
- when two parts share no number, the last screen stays, and the update that solves it still works (OTA-24)

## note

`contracts/README.md` is the rule for people who change one of the sides. Nothing speaks a second number yet. Not built: a panel that
keeps its firmware while its home is too old for the next one.
