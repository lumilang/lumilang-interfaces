# PRO-7 — A change to a shared key carries its origin and a stamp, and applying one is silent

## need

The owner asked on 2026-10-02 for one generic rule for round trips, maybe a counter; in development the screen mirrors the editor and the reverse, with no feedback. And: the most recent gesture
wins; one person uses several devices. The audit (`research/round-trips.md`) found five
case rules (page echo, local-value reconciliation, override message, nonce, pending).
`research/state-sync.md` replaces them with one.

## accepts

- a message that changes a key the document lists in top-level `shared` (at most four) carries an origin `o` and a stamp `n`: `up/lumilang/emit` as `o`, `n` (only when `from` names that key); `dn/lumilang/patch` and `dn/lumilang/state` as the reserved keys `~o`, `~n`, which are no state key, and a state names each shared key's own stamp in `~s`
- a receiver keeps the newest `(n, o)` per shared key and drops a message naming one that is not newer, whole; a stamp is a uint16 compared modulo 2^16; a tie goes to the later gesture time where both carry one, then to the fixed order editor, panel, mcp, ha
- a party's clock after applying is `max(own, received) + 1`; applying a remote change sends nothing, and a party ignores its own `(o, n)`; a shared key gives way to a newer admitted stamp, not to a server value merely changing, and a new document starts the records over
- a panel announces `state_stamp`; Home Assistant stamps only for a panel that does, and keeps the page nonce for one that does not
- a key the document does not list as shared behaves as before
- one person on several devices is one session: the editor's live preview moves to another panel on the page the first showed, on the same counter, and the one it leaves gets its own screen back
- the development mirror is opt-in, publishes view state only while a retained flag asks for it, and its publisher is absent from published firmware; only the stamp rule and a neutral hook ship

## note

Design in `research/state-sync.md`; tracking issue #1478. Built: display-fleet-ha #142
(stamps, silent apply, the page without a nonce, the preview handoff), lumilang-tools #51
(`shared`), the firmware rule (`panel/test/test_lumilang_stamp.c`, `test_lumilang_remote.c` hold
accepts 1-3 and 5 on the host; the image boots in QEMU announcing `state_stamp`).
Unverified on glass. Not met: the mirror; the websim panel announces no `state_stamp`.
