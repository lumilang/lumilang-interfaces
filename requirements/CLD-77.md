# CLD-77 — The cloud and Home Assistant talk by calls over a secure connection that Home Assistant opens, and the cloud stores and logs nothing Home Assistant tells it

## need

Decided 2026-10-09: the cloud holds the scratchpad but stores nothing that Home Assistant tells it (bindings, values, names, answers): it keeps it in memory for one call only, never persisted and never logged. Home Assistant and the cloud talk by calls over an outbound, authenticated, secure WebSocket that Home Assistant opens; there is no message broker. When Home Assistant is offline a call fails at once.

## accepts

- a test with a fake Home Assistant that answers with a marker entity, name and value runs every call the assistant can make; the marker is found in no table, no log line and no file afterwards
- the scratchpad, which starts as the design Home Assistant uploaded, is the only place the cloud keeps anything from Home Assistant
- a connection without valid authentication is refused
- a message over the size limit is refused and the connection is closed
- with Home Assistant offline a call answers within a second and says so
- no message broker is involved (a review of the deployment)

## note

Design: docs/architecture/mcp-ha-bridge.md.
