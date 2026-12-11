# SRV-22 — A signed-in app can approve a device-code request, so linking Home Assistant needs no browser

## need

Home Assistant has no browser of its own to sign in with. The device
authorization grant (RFC 8628) lets it show a code, and the signed-in app
approves it, so linking costs no browser and no provider call.

## accepts

- a device-grant request approved in a browser (`/device`, with a web session) or by the app (`POST /v1/device/lookup`, `/approve`, `/deny`) yields tokens to the poller with no call to the provider mock (API test)
- an unknown or expired user code and a code already approved or denied are refused with the reason (API test)
- app approval needs the app client (`df-app`); a bearer of any other client is refused (API test)
- the approval response and screen name the requesting client, and approving is a POST (API test)
- a device code lives 10 minutes and is polled at no faster than 5 s (API test)

## note

Built in lumilang-fleet-api #9 (2026-10-05); wire contract: its `contract/oauth.md`. Design: ~/research/login-three-surfaces-2026-10-05.md §4.

Deferred: lean dev stage; the app-approval route was removed in lumilang-fleet-api #14; browser approval is SRV-12's. The wrong-code limit moved to SEC-17.
