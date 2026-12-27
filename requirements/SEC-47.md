# SEC-47 — AI on a panel can be switched off on the panel at any time, and only a press on its glass switches it on again

## need

A person may want the AI off their panel now, without ending the pairing and without trusting a server, an app or a timer to keep it off. A switch that something remote can turn back on is not a switch. While it is off the AI must not work on that panel, even though the access has days left.

## accepts

- the off switch is on the panel's own AI page, at most two presses from any AI screen, and in the panel's settings; Off is a single press (host test)
- Off at once removes the AI screen, discards queued service messages and closes the AI link; no AI frame is drawn afterwards (host test during 1,000 frames a second, within 1 second)
- Off stays off across a restart, a power loss and a firmware update; if the setting cannot be read, the panel acts as off (host test for each)
- no server message, renewal, new pairing, replay, timer or remote tap switches it on; only a press on the glass that starts at least 1 second after the page appeared (a test per route)
- Off keeps the pairing; its end keeps counting down, and the pairing ends at that end as usual; Remove is a separate action (host test: off for 8 days)
- while off, the panel opens no AI link; it sends one signed off notice, when next online if offline, and receives nothing (test at the server's log)
- the AI app's tools and the website say the panel is switched off on the panel; the website has no On button (test)
- proposed: on panels connected to Home Assistant the same switch removes and refuses screens an AI made, which Home Assistant marks as such, while Home Assistant's own screens keep working (Home Assistant test)

## note

Decided 2026-12-27: the person can stop AI on the panel at any time; it does not switch itself back on, and it does not work while off even though access is still valid. Open: the Home Assistant line, or a switch in Home Assistant instead. Relies on Home Assistant marking AI screens honestly; Home Assistant already controls the panel.
