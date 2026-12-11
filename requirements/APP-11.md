# APP-11 — The Android app's panel keeps running when the app is not on screen, and lets the phone sleep until it has work

## need

A phone used as a panel is switched to another app or its screen goes off. Android then freezes or kills a
process that only has an activity, so the panel stops answering the broker and its Python timers stop. The
owner decided (2026-11-29) that the app keeps running in the background. A partial wake lock held all that
time keeps the phone from sleeping: Android vitals calls more than 2 hours of non-exempt partial wake lock in
24 hours excessive, and from 1 March 2026 Play may demote an app with too many such sessions. So the owner
decided (2026-12-05) that the hidden panel lets the phone sleep and wakes it only for work: a broker message,
a due every() timer, the link's keep-alive, a surface coming back or Stop.

## accepts

- a foreground service of type `connectedDevice` keeps the process, and the one pump thread outlives the activity and its surface, with no wake lock held between wakes (`dumpsys power` lists no `displayfleet:` lock, emulator run)
- a waker (a message read, the alarm, a network change) takes `displayfleet:wake`; the pump takes `displayfleet:work`, lets `wake` go, works until a second passes with no wake and the link and an APK fetch are idle, and lets `work` go in a finally block; both time out after 30 s (`emulator_idle.py`)
- hidden, the earliest due every() or ping sets one inexact `setAndAllowWhileIdle` alarm on `ELAPSED_REALTIME_WAKEUP`, never a fixed rate (`dumpsys alarm`, emulator run)
- hidden in forced Doze for 60 minutes with a document that has no timer, the app holds its locks under 72 s, is woken by under 20 alarms, and a broker message reaches the document and is answered (x86_64 API-34 emulator, `emulator_idle.py`)
- the same with every(60000): locks under 72 s, at most 76 alarms, no emit before it is due (`emulator_idle.py`)
- with no surface the pump sleeps until a deadline, a message, input, a surface, Stop or a second; resting, past every deadline until a wake or its due; no delay is overslept and an early wake is kept (`host_selftest.c`)
- a phone's mqtt-link declares a 480 s keep-alive; its client pings every 240 s on CLOCK_BOOTTIME, drops a link whose ping is unanswered for min(15 s, keep-alive/2) (`android_selftest.c`) and logs each drop with its cause and age
- a change of the default network (Wi-Fi, mobile data) reconnects the link at once, logged as `network change` (emulator run)
- with no surface nothing is rasterised or blitted, and what changed is drawn when one returns (`android_selftest.c`)
- a persistent notification and the launcher's Running page (APP-37) offer Stop, which ends the process, so the broker publishes the last will (emulator run)
- the notification permission is asked on Android 13 and later, and the panel runs when it is denied (emulator run)
- the battery-optimisation exemption is asked only when the person taps its row in the launcher (emulator run)
- starting after a reboot is off until turned on, then boots at the stored geometry without opening the app (ScreenTest; the start after a reboot is not yet observed)
- a killed process is restarted without the app being opened, and announces again (emulator run)
- a restart the panel asks for (Settings > Restart, a Display option's Apply, `RESTART` from the server) ends the process and brings it back with its document, in sight through the activity and out of sight through the service (`android/test/test_restart.py`, `emulator_restart.py`)

## note

`connectedDevice`: the app is a device driven over the network; `dataSync` is time-limited. A foreground service
keeps network and honoured wake locks in Doze, so no exemption is asked for. No Wi-Fi lock: on API 34 it works only
with the screen on. Inexact `setAndAllowWhileIdle` as the alarms guidance asks for work due in idle; such alarms
come about once a minute at most, later in Doze. Two locks, so the pump never drops one a waker took. every()'s due
comes from `cap_python_due()` (PLG-182). Keep-alive 480 s: mosquitto allows any value for MQTT 3.1.1 and RFC 5382
REQ-5 keeps idle TCP 2 h 4 min, but real NATs are unmeasured; a phone day's reconnect log decides (steps in
`android/README.md`). Reopen when a phone loses the link or misses an every() by more than its Doze allowance.
