# SRV-9 — A board is registered to one account under the id derived from its own key and a certificate for that key

## need

Remote access means a board belongs to someone, and only to them. The
fleet API derives the id from the key the board made itself (SEC-10), refuses a second key under an enrolled id, and issues a certificate for the key; the relay (the fleet broker's public listener with
our auth plugin) admits that certificate on that board's topics and
nowhere else, only while the registry lists it (SEC-12). The id is the same before and after a claim, so Home Assistant's entities survive it.

## accepts

- claiming a board (SEC-11) returns the board's 32-hex id, a leaf certificate (CN the id, a serial, a P-256 key, key usage digitalSignature, extended key usage clientAuth, no SAN, no account in the subject, valid at most 90 days), the relay URI and the topic root `acct/<acct>/`
- a second key under an enrolled id gets `id_taken` (409), final until factory reset (API test, profile test)
- the relay admits a client whose certificate chains to the device issuing CA, whose serial the registry lists as active with a matching `gen`, and whose client id equals the CN; its holder publishes only under `acct/<acct>/disp/<id>/up/` and subscribes only under `.../dn/`
- a host test with two boards' certificates refuses each on the other's topics, and refuses an expired, wrongly chained or revoked certificate at CONNECT
- Release or Revoke bumps `gen`; the relay disconnects that board within 60 s and refuses the old certificate afterwards
- a registered board renews its certificate by a signed HTTPS call (SEC-13); mqtt-link's keep holds `cert` and no `pass`; the broker is not involved in renewal
- mqtt-link reads an optional keep `root` and prefixes its topics with it; with no `root` it uses `disp/<id>/` exactly as today (`test_mqtt_link_keep.c`)
- renewal never calls the identity provider, so board certificates never count as the provider's active users and a provider outage never disconnects a board
- each board's state (claimed, registered, released, revoked) is readable from the API, and every transition is in an audit log naming who and when

## note

Lifecycle and where each state lives: docs/architecture/web-app-and-stack.md section 3. Token shape and relay follow the IdP/relay decision (lumilang-business research/idp-relay-pairing-esphome-ai.md, A); ES256 keeps the CONNECT small. Folds SRV-13. 2026-10-04, amended (research/cloud-onboarding-concept-2026-10-04.md, sections 3 and 4.3): the ES256 bearer JWT is replaced by a certificate over a device-made key, because the JWT (about 290 B) does not fit `keep`'s 96 B limit, is replayable until `exp`, and its refresh over the board's own `dn/` hands a leaked token its successor. People-clients keep short JWTs (SRV-12). The change is gated on experiment E1, the client-certificate handshake cost on esp32c3; if it fails, the earlier text returns with the token bound to the device key (`cnf`) and refreshed by a signed request, not over `dn/`. The production relay is a separate deployment from the lab broker (concept T2).

