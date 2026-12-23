# SEC-35 — What reaches a home through the cloud controls nothing until a signed-in person approves it inside Home Assistant, and no permission to control is kept

## need

A screen, a tap or a command can reach a home from the lumilang.ai site, a connected assistant, the cloud relay or the studio. A stolen login, a break-in at the cloud or a misled model then stands at the front door. Nothing in the cloud can be the one that decides, so the decision is made in Home Assistant by someone signed in there. A permission that is kept outlives the reason it was given and is found again by whoever breaks in later, so none is kept. What a person does on a panel with a screen of their own home does not come through the cloud and needs no approval (HA-103).

## accepts

- without a running approval an attempt to control that came through the cloud calls no service, whichever way it came: site, assistant, relay or studio (a test per way)
- a blocked attempt is shown at once where the person acts, as "blocked until approved in Home Assistant", and is dropped; approving afterwards runs nothing that was blocked before (test)
- an approval is given only inside Home Assistant by a signed-in person; no message from the cloud gives, widens or extends one (a test sends each message the cloud can send)
- an approval holds for one link and one panel; the same link on another panel and another link on the same panel stay blocked (test)
- an approval ends 1 hour after the last message of its link; a heartbeat, a reconnect and a refused attempt do not count as one (test with a moved clock)
- an approval ends at once on reject, on revoke, at the end of the link and at a restart of Home Assistant (a test for each)
- no permission to control is written down on either side, in Home Assistant, a panel or the cloud, a backup included; a grant's id in the cloud (HA-53) permits nothing; a search of the stored files after an approval and after a confirmation (HA-103) finds none, and after a restart nothing is allowed (test)
- someone holding another person's cloud login, or the whole cloud, gains no control of a home: a test plays a hostile hub that knows every id and credential the cloud keeps, and with no approval running no service is called
- control reaches a panel from the cloud only through that panel's own Home Assistant: no broker login of a public service may write a panel's control line (a check of the broker's rights in CI)
- what opens the home asks for its own confirmation under a running approval too, and only a finger at the panel answers it, never a touch sent from outside (HA-103, test)

## note

Decided 2026-12-23. Not built on that day. An approval lets what comes over that link act on that panel: taps on a screen it shows, and control lines such as a remote touch. A link for designing a screen (HA-80) has no tool that acts, approval or not (SEC-19). HA-41 and HA-53 say what two of the ways add to this. Permission to read is not permission to control and may be kept; so may the list of senders a panel listens to (SEC-8). Open: whether showing a screen without controls needs the approval, and whether a message that only reads counts for the hour. Known limit: while an approval runs, a cloud that is broken into can pose as that link on that panel, except for what opens the home; signed senders (SEC-8, HA-41) close that.
