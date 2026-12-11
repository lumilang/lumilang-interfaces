# DEV-47 — Home Assistant reads and sets a panel's backlight level over up/brightness and dn/brightness, and the announce says whether the panel dims

## need

Home Assistant shows a panel's brightness as a light's and sets it from a dashboard. The panel owns the level and the sheet can move it, so the broker carries a notice, never an order that comes back, and a panel that cannot dim must not claim it can.

## accepts

- the announce's `brightness` is true only where the panel dims (host test, both ways)
- `disp/<id>/dn/brightness` takes a whole number from 1 to 100 and applies it as the sheet does; anything else, a retained message and any message on a panel that cannot dim change nothing (host test)
- `disp/<id>/up/brightness` carries the level retained at QoS 1 on connect and as soon as the sheet, a touch or HA changes it; a panel that cannot dim publishes none, and the panel never echoes a level it was just given back as a command (host test)
- capability `control` 1.12 reads and sets the level (-1: cannot dim) and the present watcher also runs when the level changes, so mqtt-link publishes at once (host test)

## note

Home Assistant's side (a light entity over these two topics) is lumilang-ha's, not built here. 2026-10-20: the requirement register names no earlier brightness topic; display-fleet#1976 proposed these two and was reviewed to be reworked.
