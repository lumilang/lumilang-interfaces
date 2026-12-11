# MGT-7 — A device can be configured and run with no account anywhere

## need

Most of this exists and works, so the entry says only that the accountless
path is a supported mode, not an accident. WEB-2, WEB-3, PROV-1 and the
console's `setup` and `wifi` take a board from unflashed to running and
nothing signs in.

The real edge is composing a plugin set offline, which needs a toolchain
(PLG-8; plugin-labs' job, not answered here). An accountless user can
configure, run and update a device running someone else's image. An account
buys management, not function (MGT-6), so support has a boundary, and this tests that a device without an account keeps every function.

There must be one system, not two: the offline path writes the same
configuration to the same place as the managed one. And whether the transition
is one-way must be answered: joining and leaving are both real, and leaving is the way to run without the project.

## accepts

- a device can be taken from unflashed to running, on a network, with a configuration, with no account existing anywhere
- the offline path writes the same configuration to the same place as the managed path, so a device is configured one way and not two
- an accountless device keeps updating from static hosting and keeps the plugins it has
- what an account adds is management rather than function, and what an offline device therefore cannot be given is stated, including that it cannot be helped remotely
- a device configured offline joins an account through the install page (WEB-19) with no reflash, keeping its Wi-Fi and, when nobody else holds it, its id; one released from an account (SRV-9) is told so on its glass and returns to local-only through the same page
- the offline path is never made worse in order to make an account attractive

## note

Answered 2026-09-27: joining and leaving are both possible and both go
through the same keep keys (DEV-16), so the managed and offline paths stay
one system. Leaving revokes the token first; the board keeps its last
screen until it is pointed at a local broker.
