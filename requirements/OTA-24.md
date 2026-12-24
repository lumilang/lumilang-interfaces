# OTA-24 — A panel's server can offer it a store's signed update, and the panel installs it from the server's own address

## need

A Home Assistant user upgrades the integration and expects the panels it manages to follow, from the same place,
without the panel reaching the internet for it. The panel already trusts signatures, not addresses (OTA-2): a store's
`firmware.json` is signed and names its images by url relative to itself. So the server serves that manifest and the
images it names byte for byte from one directory on its own HTTP, and tells the panel where; the panel runs the check it
runs for a person, with every gate unchanged. A panel its server manages takes updates from that server only, so its
version follows what the user installed there; a panel no server manages keeps the store's hourly check. First installs
stay on the flashing page, which detects the board best.

## accepts

- the server publishes the absolute http or https url of the manifest, under 240 bytes, to `disp/<id>/dn/update`, not
  retained
- the server says it manages a panel with a retained `dn/update` that is not a url (`managed`), published when it adopts
  the panel, and clears it (an empty retained message) when the panel is removed; the panel tells word from offer by the
  payload, since a broker delivers a retained message live without its retain flag; it learns the word from its broker
  session, keeps it in RAM only, and while it holds it makes no store check, unattended or by a person (who is told updates come from
  the panel's server); after the word is cleared, or at a boot whose broker session has not delivered it, the store's
  hourly check (OTA-3) runs again
- the panel checks that url once, as a person's check: the manifest's signature, chip, partition table, application,
  key row, version, build floor, the image's signature, probation, rollback and the three-tries refusal are those of
  OTA-2, OTA-3, OTA-4, OTA-17 and OTA-21, and nothing about the offer is stored: the followed channel is unchanged
- an image that embeds no key takes no offer, since only the signature says the bytes are ours; a chain-load board
  refuses it at the loader's origin check (OTA-13)
- the panel answers each step on `disp/<id>/up/update`, not retained, as `<percent> <state>`, the state being the words
  its own update screen says ("checking", "downloading", "installed - restarting") or why it stopped
- an offered image is confirmed like any update (OTA-4, OTA-20) and its answer does not count as the followed origin's
- the server offers a panel only a manifest whose chip matches the `model` of the panel's announce, serves only the
  files of its bundle and only under a random token minted for that panel's install, expiring within 15 minutes
- `up/health` carries `"probation":true` while the running image has not confirmed itself
- the server reads the result from the panel: success is `up/health` `version` equal to the offered version without
  `probation`; failure is a stopping state on `up/update`, or `up/health` `rolled_back` naming the offered version
- the server's bundle is a store channel's manifest and images as published, each file pinned by SHA-256; a bundle that
  does not match its pins is not offered

## note

2026-12-24: the owner decided that the Home Assistant integration ships the panel firmware and offers it through Home
Assistant, that first flashing stays on the lumilang.ai flasher, and that a panel Home Assistant manages takes updates
only from it. The word is held in RAM, not NVS, so a panel whose server is gone for good (uninstalled, broker moved)
returns to the store at its next boot instead of never updating again; the firmware does not name Home Assistant. Plain http is allowed for an offer because a
signed image checks the manifest and image signatures and the build floor, which TLS would not add to; signed images
are built with CONFIG_ESP_HTTPS_OTA_ALLOW_HTTP for this, and the store's own addresses stay https-only.
