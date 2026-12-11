# WEB-40 — Detect my board measures the decay in every session but one whose client the fleet API places in the US

## need

The decay measurement may read on US 7631176 B2 until counsel has reviewed record v4 against it; the pin
race and the static measurements may run everywhere. The page orders the probe's sections, so it has to know,
per session and before it collects them, whether this client may run the decay. The service learns it from
where the request comes from and keeps nothing about where anybody is. Only a client placed in the US loses
the decay; one the service cannot place keeps it.

## accepts

- `GET /v1/health` answers `decay: false` only when the DB-IP IP to Country Lite database places the client's address in the US or its territories (US, PR, GU, VI, AS, MP, UM); an address placed elsewhere, an address the database does not place, a failed lookup and a service without a readable database answer `decay: true` (lumilang-fleet-api test/region.test.ts)
- only the boolean leaves the lookup: the service stores neither the address nor the country, and no log line carries either
- the page sends `fingerprint decay` only after health said `decay: true`; otherwise it sends `fingerprint race`, the record carries `race` and no `decay`, and the flow goes on to the identify session (tools/test_page_fp.js: a client placed outside the US or not at all, a US one, and a health with no decay flag)
- a record without `decay` is read as decay absent, not as a mismatch: a golden record with its decay removed is accepted with no warning and no candidate's decay term counts (lumilang-fleet-api test/region.test.ts)
- DEV reads a DB-IP Lite country file fetched each month into a volume, never committed or baked into the image, and the fleet API's README and contract credit it as CC BY 4.0 asks: IP Geolocation by DB-IP, linking https://db-ip.com

## note

Decided 2026-10-14 (display-fleet#2195): the decay stays out of the US until counsel has reviewed record v4
against US 7631176 B2. Changed 2026-10-15: the decay runs unless the client is placed in the US, so an unknown
country (no database, an unplaced address, a failed lookup, a VPN exit the database cannot tell) runs it, and the
source is DB-IP Lite (CC BY 4.0, monthly) in place of MaxMind GeoLite2. A VPN or proxy counts as the country of
its exit. The probe image still carries the decay code, so the gate narrows the US question without removing it;
that is for counsel too.
