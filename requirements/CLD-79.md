# CLD-79 — The temporary pre-authenticated link is an interim workaround that a proper account sign-in replaces without changing anything else

## need

The temporary link, whose address alone authenticates, is a workaround for now. A proper account sign-in (SRV-24) replaces it later, so the design keeps authentication swappable.

## accepts

- an assistant connects with the link's address alone and needs no account
- an unknown, expired and revoked link answer alike
- the tools, the messages to Home Assistant and Home Assistant never see the credential, and the link's secret appears in no log line
- the same test suite passes with a second, test-only authentication in place of the link (the swap changes one place)
- a link ends 1 hour after its last use, or after it was made when never used, and at the latest 2 hours after it was made; use never moves the 2 hours (test with a moved clock)

## note

2026-12-23: the target is 60 minutes without use and 2 hours in total. Not built yet: the service still ends an unused link after 10 minutes and an idle one after 30. Provisional: expires when the account sign-in lands (SRV-24). Design: docs/architecture/mcp-ha-bridge.md. Not a login: it builds no account features.
