# SRV-20 — The account service is the authorization server for the app and Home Assistant, and every token it mints carries our user id

## need

A person signs in once and the app, Home Assistant and the MCP act for
that one account. The account service is the authorization server for the
app (code with PKCE) and for Home Assistant (device code); the MCP's
clients meet AuthKit as their authorization server, because users install
the MCP on their own machines and sign in through the standard MCP OAuth
flow (the owner, 2026-10-05). Whatever issues a token, what our services see
and store is our user id, so the provider stays replaceable (SRV-16).

## accepts

- discovery documents and a JWKS are served; the app and Home Assistant flows each end with an access token whose `iss` is ours and `sub` is a uuid from `users`; a test searches every token and stored record of those flows for the provider's subject and finds none (API test)
- an access token's `aud` is this API, and a token for another audience is refused (API test)
- refresh tokens rotate: replaying the last spent refresh token revokes its whole grant (API test)
- the app is a public client using code with PKCE S256 and the redirect `displayfleet:/oauth/callback` (or the loopback form `http://127.0.0.1|localhost|[::1]:<port>/oauth/callback`, RFC 8252 7.3), and Home Assistant a public client using the device grant with no redirect and no secret; any other redirect URI is refused (API test)
- the suite passes unchanged against OIDC mocks shaped like WorkOS and like Keycloak, so a provider swap is configuration

## note

Design: ~/research/login-three-surfaces-2026-10-05.md. Corrected 2026-10-05 (the owner): the MCP keeps AuthKit as its
authorization server; the MCP is covered by SRV-24. Lifetimes: SRV-21.

Library (lumilang-fleet-api #8): the authorization server is a thin layer of
our own on `jose`, chosen over `oidc-provider` by reading both. No
experiment compared them.

Lean dev stage (lumilang-fleet-api #14, 2026-10-05): one audience, no resource indicators and no ID token; ~/research/auth-lean-2026-10-05.md.
