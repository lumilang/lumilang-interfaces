# DEV-16 — mqtt-link dials the broker and identity provisioned into keep, so an image need carry no device credential

## need

A broker password compiled into an image is in every copy of it and in
every build log that echoed it (DEV-13's own revisit). mqtt-link reads
its broker URI, device id, secret and the certificate name it verifies
from `keep` at start (and, once SRV-9's certificate is built, the device certificate and a spare root pin), so a device is provisioned once and the image
stays the same for everybody. The compile defines remain the fallback
DEV-13's CI image uses until boards are provisioned.

## accepts

- with `uri` and `id` (and optionally the secret `pass` and `cn`) in mqtt-link's keep, mqtt-link dials that URI as that id and verifies the broker certificate against `cn`, ignoring the build's defines (`test_mqtt_link_keep.c`); only an image built with `MQTT_LINK_BUILD_WINS` (a lab image) dials its build's broker and id over keep (`test_mqtt_link_labwins.c`)
- a provisioned `uri` without an `id` starts no client and the settings sheet says it is not provisioned (`test_mqtt_link_halfkept.c`); so does any keep read failure other than not-found, and an `mqtts://` broker on an image that carries no `MQTT_LINK_CA`
- the Android app takes uri, id and cn from a `displayfleet://provision?...` link and the secret from a masked field or an intent extra, never the link (a link carrying `pass` is refused; nothing mqtt-link prints carries it: `test_mqtt_link_keep.c`)
- it asks only after a person confirms broker host, port and id on screen, stores them in app-private storage with the secret as a keep secret, and restarts; nothing is compiled into a library (a main build seeds one provisioning from an asset, CI-29)
- keep also takes `cert`, the device certificate, and `root`, a spare root pin; `pass` becomes optional; the limits of every key are stated in `mqtt_link_keep.h` and checked against SRV-9's certificate size (`test_mqtt_link_keep.c`)

## note

2026-09-27, API-28 emulator in a lab: the link raised the confirm
dialog; CONNECT wrote `files/keep/mqtt-link/{uri,id,cn,!pass}` as
0600 files of the app's uid, and the app restarted. Issue #931.
