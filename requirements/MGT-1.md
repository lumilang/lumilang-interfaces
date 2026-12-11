# MGT-1 — Most of the fleet's state is already on the wire

## need

The better first question than "what channel" is what existing traffic answers.  OTA-3 has every panel fetch a manifest once a
minute with a network, so the poll is a heartbeat, and PLG-5 puts the plugin set identifier in the version string.

The poll is a GET against static hosting compared on the device, so the access log shows that an address asked, not which version. A panel naming itself and its version in the request
it already makes turns that log into an inventory: no new port, no inbound connection. It should be exhausted before anything is built.

It is a log, not a console (MGT-5 decides who reads it), and an offline panel
looks like one never there: no poll is silence, not a fault. And a device
telling us its version is a small disclosure; the disclosure rule applies, at the moment it
starts.

## accepts

- a panel identifies itself and the version it is running in the request it already makes, opening no additional connection
- last seen, running version and plugin set are answerable from what a panel already sends, with nothing holding a connection open
- a panel that has not polled is reported as silent, never as faulty
- what a panel discloses about itself is stated to its owner when it starts doing it
