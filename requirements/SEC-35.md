# SEC-35 — What reaches a home through the cloud controls nothing until a person there approves it, inside Home Assistant where the home has one, and no permission to control is kept

## need

A screen, a tap or a command can reach a home from the lumilang.ai site, a connected assistant, the cloud relay or the studio. A stolen login, a break-in at the cloud or a misled model then stands at the front door. Nothing in the cloud can be the one that decides, so the decision is made in the home: in Home Assistant by someone signed in there, where the home has one. A permission that is kept outlives the reason it was given and is found again by whoever breaks in later, so none is kept. What a person does on a panel with a screen of their own home does not come through the cloud and needs no approval (HA-103).

## accepts

- without a running approval an attempt to control that came through the cloud calls no service, whichever way it came: site, assistant, relay or studio (a test per way)
- sending or showing a screen on a panel from the site, an assistant or the studio needs the approval as a command does, controls on it or not; default of 2026-12-23, may change (test)
- a blocked attempt is shown at once where the person acts, as "blocked until approved in Home Assistant", and is dropped; approving afterwards runs nothing that was blocked before (test)
- in a home with Home Assistant an approval is given only inside it, by a signed-in person; no message from the cloud gives, widens or extends one (a test sends each message the cloud can send)
- an approval holds for one link and one panel; the same link on another panel and another link on the same panel stay blocked (test)
- an approval ends 1 hour after the last command its link had carried out; reading, a heartbeat, a reconnect and a refused attempt do not extend it; that reading does not is a default of 2026-12-23 and may change (test with a moved clock)
- an approval ends at once on reject, on revoke, at the end of the link and at a restart of Home Assistant (a test for each)
- no permission to control is written down on either side, in Home Assistant, a panel or the cloud, a backup included; a grant's id in the cloud (HA-53) permits nothing; a search of the stored files after an approval and after a confirmation (HA-103) finds none, and after a restart nothing is allowed (test)
- someone holding another person's cloud login, or the whole cloud, gains no control of a home: a test plays a hostile hub that knows every id and credential the cloud keeps, and with no approval running no service is called
- no broker login of a public service may write a panel's control line (a check of the broker's rights in CI); a panel that Home Assistant set up is controlled from the cloud only through that Home Assistant (test)
- a panel without Home Assistant takes nothing from the cloud that controls it or the home; it shows an AI's screens and reports taps on them only after its person said yes on its own glass (SEC-41, SEC-44, test), for one design or for a time (SEC-71)
- what opens the home asks for its own confirmation under a running approval too, and only a finger on the glass answers it, never a touch sent from afar or an answer from outside the home (HA-103, test)

## note

Decided 2026-12-23. Not built on that day. An approval lets what comes over that link act on that panel: taps on a screen it shows, and control lines such as a remote touch. A link for designing a screen (HA-80) has no tool that acts, approval or not (SEC-19). HA-41 and HA-53 say what two of the ways add to this. Permission to read is not permission to control and may be kept; so may the list of senders a panel listens to (SEC-8). Decided 2026-12-27: on a panel without Home Assistant the person says yes on the panel's glass, for screens and taps only (SEC-41, SEC-44); device control goes through Home Assistant. Known limit: while an approval runs, a cloud that is broken into can pose as that link on that panel, except for what opens the home; signed senders (SEC-8, HA-41) close that.
