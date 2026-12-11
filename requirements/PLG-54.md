# PLG-54 — cap_https has a real, portable implementation off ESP-IDF

## need

`plugin/caps/cap_https/cap_https.c` is the only `https` implementation and is
ESP-IDF-only (`esp_http_client`, `esp_crt_bundle`, `esp_tls`). The host
harness and the Android build (PLG-30) get `fake_cap_https.c`, a scripted
double with no network, so `plugin-manager` composes on Android and every real
fetch returns `CAP_HTTPS_ERR_NO_CONNECTION` (display-fleet#447). `cap_ssdp`
was closed by compiling its POSIX source unchanged; `cap_https.c` cannot be,
so this needs a second, portable implementation of the same contract
(`cap_https.h`).

The tiers differ. On a Linux host `libcurl` is the mature substitute and the
standing preference over a hand-rolled client. On Android the NDK exposes no
platform TLS, so a TLS library would vendor a second stack (against SEC-2);
Android's audited `java.net.HttpsURLConnection` is reached through a JNI
bridge and background thread like PLG-30's `cap_ssdp`.

SEC-2's stance is the bar for both: a compiled-in root bundle, not a pinned
fingerprint; skipping validation would be weaker than what ships.

## accepts

- `plugin/host/real/real_cap_https.c` implements `cap_https_get()` and
  `cap_https_post()` against libcurl, matching `cap_https.h`'s contract:
  the same buffer-overflow refusal (`ESP_ERR_INVALID_SIZE`, nothing written
  to a caller's buffer) and the same distinguishable failure codes the
  fake and the ESP-IDF implementation both use, validating the peer
  certificate against curl's trust store by default (no
  `CURLOPT_SSL_VERIFYPEER`/`VERIFYHOST` disabled anywhere).
- `plugin/host/harness.py` gains `--https=real|fake` (default `fake`,
  mirroring `--wasm`) so an existing host suite's meaning does not change
  underfoot; `--https=real` swaps `real_cap_https.c` in for
  `fake_cap_https.c` in `compose()`.
- Verified with a real HTTPS round trip against real, live endpoints from a
  tinylab: a successful fetch with the peer's certificate actually
  validated, a POST whose body a real server echoed back, and fetches
  against a self-signed and an expired certificate both refused rather
  than accepted. `research/cap-https-verification.md` has the commands and
  the results.
- `android/native/android_cap_https.c` implements the same contract over a
  JNI bridge to a small Java helper (`HttpsBridge.java`) that performs the
  request with `HttpsURLConnection` and the platform's default trust
  manager, dispatched off whatever thread calls it the same way
  `android_cap_ssdp.c` dispatches `cap_ssdp_search()` — attaching to the
  JVM from a background pthread when the caller is not already on a Java
  thread.
- `android/mkapk.py` swaps `android_cap_https.c` in for `fake_cap_https.c` for an actual ABI build (`build_so`), as `REAL_SSDP`/`ANDROID_SSDP` do; `--selftest` keeps the fake, as it runs under `-DPANEL_NO_JNI=1` on this machine's `cc` with no JVM, and JNI-shaped code there would link a symbol the one provable tier cannot exercise
- Android's JNI bridge runs on the x86_64 emulator, a TLS request through the system trust store included (`android/test/emulator_python.py`, APP-9); the ARM builds compile and link in CI, and no ARM device has run it
- `android/mkapk.py`'s default `--app` set gains `plugin-manager` only if
  the above is enough evidence to call the store working on Android; left
  alone, with the reasoning recorded, if it is not.

## note

The host-tier round trip and buffer-refusal accepts lines above used to rest
on the manual, uncommitted smoke test `research/cap-https-verification.md`
records. `plugin/test/test_cap_https_wire.c` (own header has the mechanism
and the plain-HTTP rationale) replaces that one-off with committed,
automated evidence for the same three accepts lines, now re-run on every
`plugin/test/host_tests.sh`; the certificate-trust half of the evidence
above is untouched.

`android/mkapk.py`'s default `--app` set leaves `plugin-manager` out: no
fetch from a real store server has run on Android.
