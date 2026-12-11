# SRV-30 — A person may add a maker, model and shop link under CC0 and a test-pattern photo used only for verification, stripped of metadata and deleted once verified

## need

People know things the fingerprint cannot: who made the board, what it is
called and where to buy it, and a photo of the test pattern lets a
maintainer check that the settings really work. All of it is untrusted, and
a photo can carry the place it was taken and the phone's serial. Text may be
published, under CC0; the photo is evidence for a maintainer and nothing
more, so it must not outlive its check.

## accepts

- the contribution is offered only after confirmation, is optional, and is refused without the tick-box version and an accepted tick box; the text is released under CC0 1.0 (a dedication, no named licensee), and the tick box says the photo is used only for verification and deleted afterwards
- a photo is limited by type (JPEG, PNG, WebP), size and dimensions, re-encoded, and stored without any metadata; a test uploads a JPEG with GPS and a device serial and finds neither in the stored bytes
- photos live in the platform's object storage, are shown only to maintainers on a private listener, and are deleted when verified (approved or rejected), after 30 days unreviewed, by the session key and with the session's deletion; only a verified flag and its outcome remain, and a test shows a verified contribution has no photo bytes left
- a photo is never published or kept with a library sample
- no contribution text is public until a maintainer approves it; a shop link is plain text until approved, https only, and an optional domain allowlist applies
- maker and model are stored normalised, raw only when non-empty and capped; contributions are rate limited

## note

The tick-box wording is marked [lawyer] in probe/FINGERPRINT.md §5.7.
