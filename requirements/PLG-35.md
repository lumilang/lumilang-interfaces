# PLG-35 — A plugin can ask what time it is, and is told whether the answer is real

## need

No plugin could ask what time it was, and the clock plugin would otherwise
start its own SNTP client with a second opinion about whether the time was
real.

**The answer is a state, not a number.** A board that never reached a time
server reports 1970 with full confidence, and `tm_year < 120` had been written
three times. Three states, since "not synced" wants opposite reactions:
nothing has asked (a composition fault), asked and no answer (no route out, or
still booting), answered.

**One clock, published.** The capability forwards to the panel's existing SNTP
client and timezone rule, registered at boot as cap_store does. **Both tiers
answer with the same code**: the panel records what the client reports through
`sync_cb`. **When the request goes out is part of the requirement:** SNTP
started only from the Wi-Fi association callback, so a board with another
link, and the emulator, never asked.

## accepts

- a plugin asks for the time by naming a capability and version, and an image composed without it does not build the plugin
- the capability answers one of three states - nobody asked, asked and waiting, answered - rather than a number a caller has to judge
- no call returns an untrustworthy instant: the number form refuses and the text form writes an empty string, so a consumer draws `--:--` because it was told to
- the panel's own screens read the same answer, and the tree contains exactly one test for whether a clock is plausible
- the capability holds no clock of its own; it forwards to the one the application registers, and answers safely when nothing registered
- the time request is made independently of which kind of link the board has, and on the bench as well as on a board
- the host tier answers through the same code the device runs, and the platform double delivers the sync callback rather than accepting it and dropping it

## note

`done` on the strength of a booted emulator, not a host render: the host has a
real clock and shows a plausible time whether or not any of this works, while
the guest's clock is genuinely unset. Not here: a monotonic clock (elapsed
time is `esp_timer_get_time()`, which does not step when SNTP answers), and a
configurable timezone (a `#define` in `panel/main/panel_time.c`; a separate
change).
