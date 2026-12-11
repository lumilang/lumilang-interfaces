# CLD-80 — A chat gives an anonymous session a claim address, and a person redeems it in Home Assistant to take the pad over

## need

Decided 2026-10-09: the anonymous sign-in and the claim mechanisms that exist only because of it are temporary and are to be removed. Until then, a chat without an account hands the person an address, and the person redeems it in Home Assistant.

## accepts

- an anonymous session's answer carries a claim address, and a session on a temporary link does not
- redeeming the address in Home Assistant works once and only for an administrator
- a redeemed or expired address is refused
- removing the lever leaves claiming into an account untouched (CLD-74)

## note

Provisional: ends when the account sign-in (SRV-24) is live and registering is the default path. Design: docs/architecture/mcp-ha-bridge.md.
