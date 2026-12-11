# WEB-34 — Detect my board is driven by the fleet API's ranked candidates: the page sends the probe each step the API returns and posts what it measures, and never ranks

## need

Which configuration to try next is decided in one place, the API, from everything the probe measured. The page carries steps to the probe and records back, and keeps the person in control: no candidate board's pins are driven until the person agrees to try that board.

## accepts

- after the probe is flashed and the identify session is open, the page asks `POST /v1/setups/{id}/candidates` with `stay: true` and does the answer's `step`
- a step's console lines go to the probe one at a time (each until its record, an `err` or a timeout), then the lines and a `{"t":"sent"}` line are posted; any line but `i2cscan` waits for the press of a button named for its step, on a card with no API text (DEC-134)
- a `confirm` step's line goes to the board (WEB-39 names the button) and the board-settings test (HW-73) decides: kept ends the loop, reverted is posted as an attempt and the loop goes on, until a candidate is kept or the person stops; with note `epaper_untested` the page says the probe cannot test e-paper
- an answer with no candidate shows one card, never an install or the service's text: `none` / `not_found` offers list, probe again, import; `not_recognised` fills the page's sentences from the `finding` (SRV-72), offers one optional field and Get help, never the list, and while `ai: pending` reads the session (uncounted) until no AI call runs, then asks once more
- a service check the browser refused (offline, CORS, Local Network Access) says what the person can allow, with a button that checks again; the API unreachable (a dropped request is sent again twice first) or `setup-rate-limited`: the page says so, counts it, offers to ask again and only the builtin boards; no candidate is invented
- a lamp or draw step shows its question (lamp: localised) with a button per option, or with none a text box capped at the console line and Send (Enter too), and "I don't know"; the answer goes to the probe as `@seq answer`; a probe step with the probe gone is said, with the probe offered
- the pins a consent drives sit in a closed "Which pins?" disclosure on every consent card (test_page_cannot.js); the disclosure and the probe's own RGB question say that boot-strap pins may be among them (English and German)
- the page never ranks: a fake API's order is found unchanged on screen and on the probe; every probe line and step sent is posted to the session (sharing off: nothing stored, said so)
- `tools/test_page_fp.js` drives the loop against a fake API: a scan step, a lamp step answered on the page, a confirm step reverted on the glass, the next kept, the posted bodies checked; `tools/e2e_identify.js` drives it against the fleet API with a QEMU probe
- the candidate card and Not this show within 100 ms of the candidates answer, a measurement step running beside them; Not this stops it, posts no sent line and posts the candidate cancelled (test_page_buttonsnow.js, real timers)
- the install, here, for an imported configuration and for a chosen board (WEB-24), is offered only after the probe passed on a whole record with hello answered (DEC-130); an `untested` or missing step, a probe step the probe is gone for or an unanswered lamp test shows why and only: probe again, next candidate, list, stop
- an end-to-end test in CI (`tools/e2e_identify.py --host`, on pull requests touching `probe/`, `tools/fpflow.js`, the fingerprint package or the API vendor) makes the host probe the page's serial port, the page assembling the record, against an in-process lumilang-fleet-api at its main
- that test runs the ESP32 classic and GT911 profiles and DEV session 35984978's recorded console, and every golden profile when `probe/`, `tools/fpflow.js` or the golden records changed; a failure names the repository whose main broke it, and its sha
- in that test the stored record carries every pin and I2C pair the probe printed, less those an API scan read silent; every answer is a probe step, an owner question (SRV-65), a not-found, a not-recognised or a candidate, its card shown; nothing is refused, no MAC is sent, and decay is recorded only outside the US
- after each publish (main and nightly) the published page runs the test against DEV (`--host all --dev URL --page URL`) and DEV session 35984978's recorded console (`--replay --dev --page URL`): hello answered, identify accepted, scan run, then a candidate declined or a not-found; a request DEV drops is sent again twice, one still unreachable fails
- every console line type the page, the board-fingerprint package or the fleet API reads has a firmware that prints it (`tools/linecheck.py check`, CI); a type only removed firmware printed has no reader

## note

Design: `research/setup-sessions-2026-10/DESIGN.md` §1 and §3. The API orders the steps (lumilang-fleet-api `step`, board-fingerprint rail/3); the probe executes them (HW-79, HW-80, HW-84, HW-85, HW-86).
