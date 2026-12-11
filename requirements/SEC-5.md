# SEC-5 — A protocol or a driver is a dependency, not something we write again

## need

This tree keeps meeting well-specified, widely implemented things (an MQTT client, a display driver, a TLS stack, a JSON parser), and writing one always looks cheaper than adopting one. That weighs the happy path against the whole thing, omitting every case the specification has and ours does not: reconnect backoff, the QoS 2 exchange, a panel answering its ID register differently on a second silicon revision. The deciding argument is who finds the defects: a dependency has other users on hardware we do not own, while a local reimplementation has one user, so we find every defect, on a board, usually late.

There is a security half (SEC-6): a dependency has a name and a version, so somebody can tell us it has a CVE. This does not prohibit writing code, only implementing somebody else's specification by default; where a dependency will not fit, record the decision.

## accepts

- a component implementing a published protocol or a commodity device interface names the dependency it uses, or records why no available dependency was taken
- the record of a rejected dependency names what was evaluated and what about it did not fit, so the decision can be revisited when the constraint that forced it changes
- vendoring a dependency's source is still adopting it, and is subject to SEC-6 exactly as a fetched one is
