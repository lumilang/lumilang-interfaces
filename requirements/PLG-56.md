# PLG-56 — cap_keep survives a reboot off the ESP32: Linux host and Android

## need

`plugin/host/fakes/fake_cap_keep.c` is in-memory and starts empty on every process. That is the right double for a plugin's own call sequence and cannot answer the one thing `keep` exists for (`cap_keep.h`'s first paragraph): a pairing token surviving a reboot. `cap_ssdp` crossed this line for Android (PLG-30), `cap_wasm` for the host tier (PLG-38), `cap_tcp` and `cap_wol` for both (PLG-55); `keep` closes the same gap for the host tier, the tier this cluster can prove something on. The device file (`plugin/caps/cap_keep/cap_keep.c`) is `nvs.h` throughout. What is portable is its contract: six functions, a namespace per plugin id, a one-byte marker separating a secret from an ordinary value, a byte quota counted across a namespace. That maps onto a real file per key under a real directory as directly as onto NVS: one small file per `(plugin, key)`, a `!` prefix on a secret's filename standing in for the marker, `stat()` for used-bytes accounting.

## accepts

- `plugin/host/real/real_cap_keep.c` exists, implements
  `plugin/caps/cap_keep/include/cap_keep.h`'s contract exactly (the same
  refusals, the same quota, the same secret/plain separation), and is not
  reachable by default: `harness.py test --keep=real` opts a host run into
  it the same way `--net=real` and `--wasm=real` do; `harness.py test`
  with no flag behaves exactly as before.
- A value written by one process is read back, unchanged, by a second
  process pointed at the same `$CAP_KEEP_DIR` — the actual claim this
  entry makes, and the one `fake_cap_keep.c` cannot.
- Unset, `$CAP_KEEP_DIR` gets a fresh `mkdtemp(3)` sandbox per process
  rather than a hand-picked default, so a test run is isolated by default
  the way every other tier here is.
- On Android the APK links the same file (`mkapk.py`, `keep="real"`),
  rooted at `Context.getFilesDir()/keep` by `nativeBoot()`: a key written
  before the app is force-stopped is read back after it restarts.

## note

Verified directly: a standalone build of `real_cap_keep.c` against a real directory in a lab pod wrote a plain value and read it back; wrote a secret, and the plain read refused it with `ESP_ERR_NOT_ALLOWED` while the secret read returned it; a second plugin's namespace did not see the first's keys; the quota refused; `cap_keep_erase()` worked. Then a second process pointed at the same directory read the secret the first wrote: `<dir>/samsung-tv/!token` was on disk with the right bytes, checked with `cat`. That is the property `fake_cap_keep.c` cannot have and the reason this entry exists. Not touched: `harness.py contract`; `cap_contract.c` has no test cases naming `cap_keep`, so a `--keep` flag would change nothing there.

