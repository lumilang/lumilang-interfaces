# NET-6 — A plugin or the dev Python session reads the panel's own IPv4 address, subnet mask and gateway from one capability that sends nothing

## need

Finding devices on the panel's own network (display-fleet#3325) starts from where the panel stands: its address, its subnet and its gateway. The stack already knows them, but only a plugin holding esp_netif.h could read them, and that header can also reconfigure the interface. A plugin or a dev Python script needs them through a capability that reads and never sends, so knowing where the panel stands asks for no reach onto the network.

## accepts

- a script in the dev session reads the address, subnet mask, gateway and interface name as strings; with no address it gets None (test_cap_python_dev.py, case network)
- the answer is read again on every call, from the interface the stack routes through
- the capability's reach is `none` in plugc's REACH table: it opens no socket, brings no link up and sends no packet
