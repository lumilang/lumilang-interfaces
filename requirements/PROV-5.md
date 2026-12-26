# PROV-5 — A person connects a panel to an MQTT server of their own by hand, and Home Assistant offers it for adding

## need

Some people run an MQTT server already and want a panel on it. They manage its logins themselves, and Home Assistant is
connected to it by its own MQTT integration.

## accepts

- step 1, the login: the person creates a login on their server and enters address and login on the panel, which then signs in there; no record, pairing, install link or update gives a panel such an address (host test)
- step 2, adding: the panel shows up in Home Assistant by itself, and pressing Add makes it an entry; an announce alone adds nothing (Home Assistant test)
- the integration talks to the built-in server and, where Home Assistant's MQTT integration is set up, to that one, and to each panel over the one it was added from (Home Assistant test)
- a message on one of the two servers never appears on the other (Home Assistant test that publishes on each and listens on both)
