# PROV-4 — A person adds a panel to Home Assistant with the six digits it shows, in seven steps

## need

A person with a new panel and a Home Assistant should have both together in a few minutes, without knowing an address, a
broker or a password, and also where several Home Assistants share the network. The Android app is a panel here.

## accepts

- step 1, looking: a panel on Wi-Fi with no server looks for every Home Assistant on its network by itself; an address can be typed in a submenu instead (host test)
- step 2, offering: it offers itself to each one found, without a choice on the panel, and each shows it as a new panel (host test; Home Assistant test with two servers)
- step 3, the code: the panel shows six digits, the same for all of them (host test)
- step 4, choosing: in the Home Assistant that should own it the person picks the panel and types the digits; nothing adds it without them (Home Assistant test)
- step 5, checking: both sides check the digits (SEC-36); then the panel is an entry in that Home Assistant and holds its own login for the built-in server, and the pin of its certificate where that is self-signed (SEC-37); on wrong digits nothing is added or kept on either side (host test and Home Assistant test)
- step 6, the others: the other Home Assistants stop showing it within a minute, with nobody acting there (Home Assistant test with two servers)
- step 7, finding it again: a panel that found its Home Assistant finds it by discovery after its address changed; one that was given a typed address dials that address (host test; lab run)
- the seven steps run end to end with the internet blocked, up to the first screen and a tap that reaches Home Assistant (lab run)

## note

How a server is announced and found is PROV-2, the check of the digits SEC-36, plain HTTP and HTTPS SEC-37. A panel holds one
WebSocket connection to the Home Assistant that owns it; while it offers itself it holds one to each it was offered to.
