# PWR-3 — The sleep mode, interval and report count are retained settings that the panel's own row and Home Assistant edit by the newest change

## need

The owner configures sleep mode and update frequency, and the battery report interval, from Home Assistant or at the panel. Both places write the same settings, and a panel asleep misses messages, so the settings are retained, applied at the next wake and acknowledged. Without a retained setting the panel must behave as an unchanged mains panel.

## accepts

- the defaults are sleep `off`, interval 900 s, report every 4 check-ins, update check every 3600 s, change-only true, low 20 %, critical 8 %; with no retained message they apply (host test)
- the message `dn/config/power` is parsed with out-of-range values clamped (the update check to 300-86400 s) and unknown keys and a malformed message ignored whole (host test)
- each key carries an origin and a counter as PRO-7 states, and the newest change wins per key, so a gesture at the panel beats an automation (host test)
- the key `wake_off` lists names of declared wake sources to leave unarmed; an unknown name is ignored and the newest change wins per key as above (PWR-9; host test)
- a setting is kept in NVS, applied at the next wake and acknowledged by `cfg_rev` in `up/power` (host test)
- a first boot, a boot after an update and a power-on stay awake 10 minutes before the stored setting applies (host test)
- the settings sheet of an e-paper panel offers sleep (off, deep) and the check-in interval (5 min, 15 min, 1 hour, 4 hours), stores a pick stamped `p` and applies it at once; an interval Home Assistant set that the sheet does not list marks none (host test of the stamped store; the sheet itself is a real build only)

## note

2026-10-16: the stamp rule is PRO-7's, restated for the power keys without sharing code with the renderer. The panel's settings row and `hold` are slice 7 of the concept, built 2026-10-17; nothing has been seen on glass.
