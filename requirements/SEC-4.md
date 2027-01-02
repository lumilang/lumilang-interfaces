# SEC-4 — An application is a device the panel knows, or it approves nothing

## need

SEC-3 says an agent acts only under a grant somebody gave; it does not say how
the panel knows that somebody owns it. An approval from an application is
worth what the panel's belief about that application is worth, so an
unenrolled application approves nothing.

This tree has answered the bootstrapping question twice the same way: a
Samsung remote pins the television's certificate on the connection that earned
the pairing token (the one written in C did; it is removed), and the WebSocket
capability pins a peer by fingerprint. Both rely on the pin after a moment of proof. Here the proof is physical
presence at the panel, which nobody remote can claim and NET-3 already leans
on. So enrolment is something a person does at the glass and never completable
from the network alone. It is per panel and application: enrolling a phone on
the kitchen display says nothing about the bedroom one.

## accepts

- an application that is not enrolled on a panel cannot grant anything on that panel, and the panel refuses without consulting the network
- enrolment requires an action at the panel itself and cannot be completed from the network alone
- the panel keeps what identifies an enrolled application as a secret, and never prints it
- enrolment is per panel and per application; enrolling on one panel grants nothing on another
- an enrolment can be revoked at the panel, and a revoked application's existing grants stop working immediately rather than at their expiry
- a panel shows which applications are enrolled, at the panel

## note

Deliberately does not name a mechanism. A code on the glass typed into
the application, a QR the application reads, a button held at the panel -
all satisfy the shape above, and which is right depends on what the panel
can display and what the application can see. What is not negotiable is
that the proof is presence, because everything above this rests on it.

Recorded while it is fresh: the direct path - an application talking to a
panel without going through the server at all - is **deferred**, not
rejected. It is the better experience on a local network and it needs its
own answer to the same question, since a panel and a phone on one Wi-Fi
still have to establish who they are to each other. Until then the server
is in the path and the trust relationship is what this requirement
establishes.
