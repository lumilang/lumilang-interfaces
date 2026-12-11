# SRV-27 — The account service forwards a granted control from the preview page to the person's linked Home Assistant, and the granted state back, and keeps neither

## need

The owner raised, 2026-10-07, that a connection to Home Assistant through the account
could let a widget control devices the person accepted. Home Assistant
opens no port; the account service and the relay are the only path.
They must carry a control, not decide it, and must not become a copy
of the home.

## accepts

- the page sends a grant id, a verb, a value, a stamp and the browser's signature; the service checks that the web session owns the grant and forwards it unchanged to the Home Assistant instance the grant names, over that instance's outbound relay connection
- only state for the grant's placeholders comes back, streamed to the page while it is open
- nothing carried is stored or logged beyond grant id, verb name, result and time; a test searches the database and the logs after a run for every value, state and entity id it carried and finds none
- an anonymous scratchpad, a share link and an app or MCP token reach no control route (a test per credential)
- controls are limited per account and per grant (CLD-58); a version taken down (CLD-61) is refused before forwarding
- with the relay or Home Assistant unreachable the page says which, and stays interactive locally

## note

The relay does not exist yet (2026-10-07): the lab broker takes
passwords on `disp/<id>/` topics, SRV-12's relay token, JWKS check and
revocation are open, and SRV-19's domain is not chosen. Cheap
experiment first: the same path on the lab broker with HA's demo
covers. Design: ~/research/preview-and-ha-consent-2026-10-07.md.
