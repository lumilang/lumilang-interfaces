# PLG-58 — cap_https can deliver a response incrementally, without a caller-sized buffer

## need

`cap_https_get()` and `post()` refuse a response that does not fit the
caller's buffer rather than truncating it, but a generous buffer is still a
guess about a third party: PLG-19's regression was a real TV's reply growing
past a buffer sized to one earlier measurement (display-fleet#456). PLG-57
states the general case. A bigger buffer only moves the bet; the fix is a mode
that needs none.

All three transports (PLG-54) already move bytes incrementally; what is
missing is a `cap_https.h` entry point that hands the chunks to the caller. It
is additive and transport-only, knowing nothing about JSON or XML (the owner
corrected a draft that coupled it to JSON); the whole-buffer calls are
untouched. Android's bridge reads one piece per JNI
call, so it streams too.

## accepts

- `cap_https.h` gains `cap_https_sink_t` (a callback: bytes, length,
  a caller context; returns `false` to stop the transfer once the caller
  has everything it needs) and `cap_https_get_stream()`/
  `cap_https_post_stream()`, using it in place of a caller buffer - same
  URL/method/header/body arguments and the same distinguishable failure
  codes `cap_https_why()` already reports for the whole-buffer calls.
  `cap_https_get`/`cap_https_post` are unchanged in signature and
  behaviour.
- ESP-IDF (`plugin/caps/cap_https/cap_https.c`) and host/libcurl
  (`plugin/host/real/real_cap_https.c`) deliver the response as it
  actually arrives off the transport - a fixed, small internal buffer per
  read, not the response's own size - verified by a real fetch of a
  response larger than any single read chunk, checking the sink saw more
  than one call.
- Android (`android/native/android_cap_https.c`) delivers a body larger than
  one piece as it arrives, so the sink sees more than one call and no body size
  is bounded (`android/test/emulator_python.py`, a 128 KB download; a streamed
  upload is not yet observed).
- A sink that returns `false` mid-transfer stops the request and reports
  `ESP_OK` (the caller asked to stop; that is not a transport failure),
  on every tier.
- `plugin/host/fakes/fake_cap_https.c` gains the same entry points,
  delivering a programmed body through the sink in caller-chosen chunk
  sizes, so a plugin's own host tests can exercise a multi-chunk delivery
  without a real socket.
- `test/test_boundaries.py` treats the new entry points the same as the
  existing two: declared in `cap_https.h`, nothing new to declare.
- `cap_https_get_stream_meta()` sends one `If-None-Match` and reports the
  status, `ETag` and `Content-Length` before the first piece; a body under
  a status other than 2xx never reaches the sink, so a 304 costs the caller
  no bytes, on ESP-IDF, host/libcurl and the fake (camera frames, PLG-95).
- The whole-buffer calls never answer `ESP_OK` with part of a body: one with a byte past `cap - 1`, its length declared or not, is `ESP_ERR_INVALID_SIZE`; one whose declared length or last chunk never came is `ESP_FAIL`; `why` names the bytes received
- That holds on host/libcurl against a loopback responder (no length, chunked, early close, oversize) and on ESP-IDF's body read (`whole_body.c`) against esp_http_client's read sequences, a mutant of each check caught

## note

The host/libcurl transport has committed evidence:
`plugin/test/test_cap_https_stream_wire.c` (in `host_tests.sh`) compiles the
real transport against a loopback responder serving 65,536 bytes, larger than
the biggest fixed buffer any caller uses (14,336), asserts the sink is called
more than once with every byte matching, that a sink stopping early gets
`ESP_OK`, and that the whole-buffer call refuses the same body. Of the ESP-IDF
transport only its body read (`whole_body.c`) is host-tested, against the read sequences
`esp_http_client.c` (IDF v6.1) produces; the rest cannot be host-compiled, needs a networked lab, and is not yet seen on QEMU or glass (display-fleet#558). Marked `done` on
the host evidence plus the by-inspection case that `esp_http_client_read()`
has the same call-per-chunk shape. Android's pieces are seen
on an x86_64 emulator, which CI does not run. Reopen when #558 lands.
