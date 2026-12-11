# SEC-11 — A panel joins an account only by registering its public key, first claim wins, after a proof that the claimant saw the glass

## need

Claiming a panel must bind its public key to one account, and only someone at the panel may start it. Knowing the key, which is on the glass and in a radio advertisement, must be useless: binding needs a fresh signature by that key over a server nonce, and the panel signs only for a claimant that holds the one-time nonce shown on its glass (the QR). Every panel has a display, e-paper included, so the QR is always the proof. No confirmation tap is required on top. Four routes reach the same bind: the QR claim, the code typed from the glass over the internet (the device-authorization shape of RFC 8628), the pop typed in Home Assistant over the LAN (SEC-15) and the USB cable. A panel that has no network time is never offered a claim.

## accepts

- `keys/challenge` returns a server nonce valid 120 s and bound to the session; `keys/register` refuses a request with no nonce, an expired or reused nonce, a signature that does not verify under the submitted key, and a bare public key (API test)
- the first account to register a key binds it, the same account again succeeds without a second row, another account gets 409; a released or revoked key is refused forever, even after its account is deleted (API tests, `UNIQUE(pk_fingerprint)` with tombstones)
- `enroll/cert` issues a leaf only for a registered key and refuses an unregistered one (API test)
- the glass-code path (8 Crockford base32 characters, single use, 5 wrong tries burn it) ends in the same bind, and a code is never accepted over the BLE route (API test)
- the USB path (serial-door `ident` verbs, WEB-19) reaches the same registered state as the glass path (API test)
- approve needs a sign-in younger than 15 minutes, which is CLD-4's step-up rule (a provider re-login on the web, the app's biometric check in the app), and refuses a GET; the approval screen carries board, chip, firmware and first-seen time (API test, fixture)
- a claimed panel receives no `dn/` publish before the owner assigns a document, and per-account, per-IP and pending-claim limits on `keys/challenge` and `keys/register` refuse with the reason (API and limit tests)
- a panel with a display refuses a claim request that does not present the QR's one-time `pop`, which dies with the window, and with the right `pop` the claim signs with no further input and no confirmation step (host test with a fake phone)
- with no valid network time the panel makes no key and shows no cloud-account entry, claim screen or QR, and starts neither the BLE window nor enrolment (host test, fake clock)
- a signed claim with no certificate after 15 minutes returns the panel to unclaimed (host test, fake clock)
- after a claim the panel shows the account hint for 10 minutes, and the owner of any account that already holds a row for the same chip id is notified (host test, API test); `Not mine` on the glass sends a signed release, resets the local key and tombstones the row (host test with the API fixture)
- `owner_hint` is one letter of the display name plus stars and never an email (API test)
- a QEMU screenshot shows the QR on the panel's glass, and the code on the internet path
- step-up age is proven by the provider's `auth_time`; a provider token without `auth_time`, or one older than the age, is refused with `reauth_required` (fail closed)
- an app bearer cannot approve a publish or a deletion

## note

Decided 2026-10-04: easy onboarding comes first, especially for panels with no touch, so the Allow tap on the glass is not mandatory (concept T14); do not reintroduce a confirmation step. Every panel has a display and the presence proof is always the QR nonce. The cost is stated: whoever sees the glass inside the window can claim, limited by the window, first-claim-wins, the visible hint, the owner's notice, `Not mine` and burned keys. Numbers are a product decision (concept T6, T16): code 10 minutes and 5 tries, 15-minute step-up (CLD-4), nonce 120 s, 15 minutes to a certificate. Open: whether the claim screen appears on its own on a panel with no Home Assistant broker (T13). Untestable: that the viewer is the owner. The BLE half is SEC-14; the app half APP-6. Amended 2026-10-05 (~/research/auth-database-distribution-2026-10-05.md section 2.1): `auth_time` is no longer recorded (lumilang-fleet-api#14); the claim API restores it.

