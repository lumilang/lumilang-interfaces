# DEV-40 — A panel's session name and every topic it uses are its ident id, never the account it logs in as

## need

Panels kept registering and publishing under the shared account (`disp/admin/...`, client id `admin`): the namespace was the credential's username until a probe round proved a grant, so every boot began there, a panel that restarted before the round stayed there, and the retained topics of the account kept reporting panels that had moved. The owner asked for the panel's own id on 2026-10-12, 2026-10-16, 2026-10-17 and 2026-10-19. One call names the panel for every client and topic builder, nothing stands in for it when it is missing, and the account is only a login.

## accepts

- `cap_ident_mqtt_id(username, out)` is the one call that names a panel on the broker, for mqtt-link, the log sink and its receivers, `RESTART` and `CHAIN`, and (through the id mqtt-link keeps in `keep`) the loader; it answers the ident id, `ESP_ERR_NOT_FOUND` before the key exists, and `ESP_ERR_NOT_ALLOWED` with no name left when the id equals the account's (`test_cap_ident.c`)
- mqtt-link's client id, will, subscriptions and publishes are all `disp/<ident>/`, the account only the login; a panel without a key builds no client and its sheet says it waits for its identity; the double broker counts any client id, will, subscription or publish outside `disp/<ident>/` as a stray, and a whole boot has none (`test_mqtt_link_namespace.c`)
- the log sink dials as `<ident>-log` and names topics and receivers from the same call: with no key it waits, retries every five seconds and logs once; with an id equal to the account it logs `MQTT-ID-GUARD` once and publishes nothing; with no identity capability it says so once (QEMU boot of the real image)
- a QEMU boot of the real panel image against a recording broker shows every topic it publishes or subscribes to, mqtt-link and lumilang-remote included, starting `disp/<ident>/` and none `disp/<account>/` (`panel/test/qemu_mqtt_id.py`; glass unverified)
- `python3 tools/mqtt_id_check.py check` fails on firmware or tool source that builds `disp/<literal>` or takes a topic, client id or device name from the account (`PANEL_MQTT_USER`, `MQTT_LINK_ID`, `MQTT_USERNAME`), runs in CI `logic` and the pre-push gate, and fails on a planted violation (`tools/test_mqtt_id_check.py`)
- `tools/clear_account_topics.py` empties, retained, only topics under an account's `disp/<account>/` and refuses a prefix that is a panel's ident id or not an account (`tools/test_clear_account_topics.py`)

## note

2026-10-19: replaces DEV-35's probe and grant and DEV-39's in-session move, which fell back to the username. On the development broker `admin` writes every topic (DEV-39's ACL rule stays), so no broker change is needed; another account's panel needs `labctl ident bind <ident> <account>` before its topics reach the broker. A panel whose key is not made yet (the first boot of its life, before link and clock) dials nothing. An older image keeps its old topics until it updates. The announce keeps `account` beside `id` for Home Assistant, which keys a device on the announce `id` and has no reader of `disp/admin/`.
