# SEC-43 — AI access to a panel lasts a fixed time the panel counts, and only a hold on the panel extends it

## need

Access given to an AI should end by itself unless the person at the panel wants it to go on. Access that renews itself through use, a server or a website button outlives the reason it was given, and a broken-in server or account could keep it forever. Most boards keep no time without power, and their clock can be set back over the network.

## accepts

- access lasts 7 days from the confirm on the panel; afterwards the panel acts on nothing for it, whatever a server says (host test, server that keeps sending)
- nothing but physical input on the panel moves the end: not use, publishing, reconnecting, a restart, an update, a server message, an AI tool or a website action (a test sends each and compares the end)
- proposed: the panel counts the 7 days in powered-on time, stored at most once an hour as a figure that only goes down, so a clock set back or lost never lengthens access (host test: clock set back a year)
- proposed: in the last day the panel offers 7 more days by a 1 second hold, at most once a day; "Let it end" silences it; the panel's AI page offers the same hold at any time (host test)
- proposed: the panel shows who has access and until when (screenshot test)
- proposed: Remove on the panel ends access at once, also offline: the panel stores a signed removal notice first, erases the pairing and removes the AI's screens, and sends the notice when next online (host test offline, then online)
- proposed: removal on the website ends access at once on the server; a connected panel is told and shows that access ended (test)
- a restart or power cut keeps a live pairing and its end (host test)
- a factory reset erases the pairing (host test)

## note

Decided 2026-12-19: trust for 7 days. Decided 2026-12-26: renewal only by accepting it on the panel; nothing extends by itself. Open: whether the Allow page also offers "until I remove it". Switching AI off without ending the access is SEC-47.
