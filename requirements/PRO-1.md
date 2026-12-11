# PRO-1 — Versioned handshake and capability manifest

## need

Deployed firmware cannot be changed, so one server must drive several
firmware generations. The device announces protocol version, panel
geometry, verbs and limits; the server composes for what it is told.

## accepts

- the first message from the device carries a protocol version
- the server can determine the panel size without prior knowledge
- the manifest names the verbs the device accepts and its limits — frame size, subject count, free widget pool

## note

`ui-client/` was deleted on 2026-09-04 and this entry's only marker — the
`send_hello()` that opened the reference client's session — went with it.

Panel sends no first message. It reads a manifest rather than announcing
one: `panel_ota.c` fetches the published manifest hourly and
installs any image whose version differs (OTA-3). Nothing in `panel/main/`
carries a protocol version, announces the panel's geometry, or lists the
verbs it accepts and their limits.

The composition runs the other way round today, and that is the finding
rather than an omission: a set is composed for a known target before the
image exists (`plugin/plugc.py`), and the panel takes the image. Driving
several firmware generations from one server — the `need` above — is the
problem this arrangement has not had to solve yet, because there is no
server. `projects.server` still says `code: none yet`.
