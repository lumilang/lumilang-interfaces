# WEB-19 — Embedded in the web app, the install page registers the board at flash time; standalone it works as before

## accepts

- loaded standalone, the page behaves as WEB-16 says and makes no request to the fleet API (a test counts requests)
- embedded (an iframe with `allow="serial"`), it posts `df:flashed {board, chip, id}` to its parent and writes a `df:provision {wifi, keep}` reply through WEB-16's serial door; it accepts messages only from the origin fixed at build time
- one install flow in the web app ends with the board registered, online on the relay and listed, with nothing typed but the Wi-Fi password, in desktop Chrome and Edge
- the device token appears in no URL, log line, localStorage, or message to any other origin
- Skip account on the same page gives WEB-16's local-only install
- signed in, the embedded page registers a USB-installed board through the serial-door `ident` verbs and a call to the fleet API's `/v1/enroll/usb`, with presence proved by the cable and no code typed (page test against a fake API)
