# MGT-2 — Management must be separable from updating

## need

Management is not optional and not something we grant; what is constrained is
what it may become load-bearing for. A panel sits behind NAT, so visibility
beyond MGT-1 needs a service we run.

It collides with OTA-3: updates come from static hosting with signed images
and depend on nothing we operate, which keeps a release without the project possible.
OTA-4 makes a device recoverable exactly as long as the next image can reach
it, so a service gating updates would turn its outage into an unfixable fleet.

Actions split. Removing a plugin or changing a set needs no channel (publish a
composition down PLG-1's path); forgetting a network is per-device state a
shared image cannot carry, so it needs a channel or a person. A channel
inherits cap_control, composed into a set (NET-4, PLG-13), so a panel whose
owner did not ask has neither verbs nor code.

## accepts

- if every service we run stops, panels keep checking for and installing updates
- no update decision depends on a service holding device state
- an action expressible as a composition and a publish is done that way, not as a command
- management of a device is available to whoever owns it, and is never granted, negotiated or switched on
- a management action carries NET-2's scope, refusal and audit unchanged, rather than a second consent model
- which actions cannot be expressed as a composition is written down rather than discovered one action at a time
