# CLD-3 — A Home Assistant user proves their instance and gets an account

## need

Many of our users live in Home Assistant, and want to prove "this is
my instance" and land in an account, not make a second identity. Home
Assistant is not an OpenID Connect provider (its login is
IndieAuth-style), so Keycloak cannot federate to it directly. The
outcome is fixed here; the way is open.

## accepts

- a person running lumilang-ha signs in to the web app by proving control of their Home Assistant instance, and gets an account (new, or the one that instance is already linked to)
- a person cannot sign in as, or link, an instance they do not control (a test with an instance under another party's control is refused)
- it works for an instance with no inbound port and no public address (HA-19), so the proof cannot need us to reach the instance
- we keep from it only an instance identifier and a display name: no Home Assistant token, password or entity data (a test searches the stored account row)

## note

Open decision, the mechanism: through HA's own authorization endpoint
via the person's browser, through a challenge lumilang-ha signs,
or a custom Keycloak provider. Not chosen here.

Related, opposite direction: SRV-12 links a Home
Assistant to an account that is already signed in; this signs in.

Open: which mechanism, and does Keycloak need a custom provider for
it?
