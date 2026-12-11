# SRV-19 — The relay's public domain is one configured value, and every fact that names it is derived from that value

## need

The cloud relay is the main broker, served with TLS and client certificates, and it needs a public name that is not chosen yet. Every place that names it, in a panel's `keep`, a certificate, a URL or a QR, must come from one source, so that choosing the name is one change and `reqtrace impact` lists what to update.

## accepts

- one config source holds the relay domain; no other committed file hard-codes a relay hostname (repository scan test, which fails on a planted hostname in a fixture)
- the relay hostname in a panel's `keep` and firmware config is generated from it (host test)
- the broker's and the issuer's certificate names, and the root or spare pin that names the relay, are generated from it (config-generation test, as SEC-12's)
- the fleet-API and web-approval URLs, and the server hint in the QR and BLE claim payload, are generated from it (host test)
- the MCP and Funnel hostname relationship is stated in the same source and checked against it (host test)
- with no domain configured, a production build refuses and a lab build names the lab broker (build test)

## note

Domain not chosen yet. The relay is the main broker (decided 2026-10-04, concept T2); the domain, the operator country (#1225, SRV-17) and the numbers of T6 stay open. `reqtrace impact SRV-19` lists every requirement to revisit once the name exists.

Operator CH, hosting Europe (provider and country open). The EU representative (DSA, GDPR) and whether the relay is a paid feature are open.
