# PLG-55 — tcp and wol are real capabilities off the ESP32 too

## need

`plugin/host/fakes/fake_cap_tcp.c` and `fake_cap_wol.c` are scripted models:
no socket opens on the host tier or Android POC. That suits a call sequence
but not a real connect, timeout or DNS lookup. `cap_ssdp` crossed this line
for Android (PLG-30) and `cap_wasm` for the host tier (PLG-38), real beside
their fakes, chosen explicitly, never silently. `tcp` and `wol` close the same
gap for the two capabilities the sonos-remote and samsung-tv plugins lean on
hardest.

`tcp` is a narrow POSIX-shaped contract
(`plugin/caps/cap_tcp/include/cap_tcp.h`: `up`, `resolve`, `connect`, `probe`,
`close`). Only the link check is ESP-IDF (`esp_netif_find_if()`); off the
device the kernel has a stack up, so it reduces to "does any non-loopback
interface hold a routable address", answerable with `getifaddrs(3)`, present
on bionic since API 24. `wol` (`plugin/caps/cap_wol/cap_wol.c`) needs no new
file: it is pure POSIX plus `cap_tcp_up()`, and a real `tcp` under it is all
that keeps it from running unchanged off the device.

## accepts

- `plugin/host/real/real_cap_tcp.c` exists, mirrors
  `plugin/caps/cap_tcp/include/cap_tcp.h`'s contract exactly, and is not
  reachable by default: `harness.py test --net=real` opts a host run into it
  the same way `--wasm=real` opts into WAMR, and `harness.py test` /
  `harness.py contract` with no flag behave exactly as before (no existing
  suite changes meaning by this option's addition).
- `plugin/caps/cap_wol/cap_wol.c` compiles and links unchanged into a
  `--net=real` host build, alongside `real_cap_tcp.c`, when a composed set
  reaches for `wol`.
- `android/mkapk.py` composes with `net="real"` by default: a set that
  reaches for `tcp` and/or `wol` gets the real capabilities, the same way it
  already gets real `ssdp` (PLG-30). Proof is capped at composition and
  `--selftest`, the same limit every Android claim in this tree carries — no
  device or emulator exists in this cluster.
- `android/README.md` and `android/mkapk.py`'s own header say which
  capabilities are real now and which are still doubles, accurately.

## note

Not touched: `harness.py contract` (the cross-tier agreement check). It calls
fake-only helpers (`fake_tcp_set_up()`) on both sides of its `#ifdef
CAP_CONTRACT_HOST` split, so it is written against the fake and a `--net`
there would not compile; `cmd_test`/`cmd_os`'s `--net` is a different,
per-plugin-set choice. Verified in a tinylab grown to a full lab: a contract
build produced `contract__fake__fake_cap_tcp.o` and no `cap_tcp.o`, and `nm`
shows `cap_tcp_connect` defined inside the fake, unlike `cap_control`,
`cap_store` and `cap_time` (`@double-uses-real`). `cap_ssdp` is also still the
fake on the plain host tier (only `mkapk.py` swaps it), the harness's
deliberate choice (`fake_cap_ssdp.c`'s header), which this entry does not
change.
