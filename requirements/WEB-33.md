# WEB-33 — The install page lists boards only from the fleet API and takes a board's setup line from it, one request, and says so when the API is down

## need

The board list and every setup line come from the fleet API, so no list or line is one download away and the page never holds a copy to rank or scrape. When the API cannot be reached the person is told, each time; no board's configuration is built into the panel firmware, so nothing can be installed until it answers.

## accepts

- the list is drawn at once from the index this browser kept from the last answer, before any request returns, then revalidated with one `GET /v1/boards?fields=index` (the browser's If-None-Match; an unchanged ETag redraws nothing)
- search (every word must match name, maker, id, chip, controller, `WxH` or inches) and the Chip, Size, Shape and Touch filters run in the browser with no request per keystroke
- the board search shows no count of boards, neither first nor after a filter or a keystroke, and an empty result says so in English and German; the list shows six boards, a detected or verified one first, and the rest behind one "More boards" disclosure (test_page_calm.js)
- the owner page (`install.html`) shows no count of boards either, not even on its unsupported disclosure (`tools/test_install_page.js`)
- the built page carries no setup line and no list of boards (a test reads the built page and finds no `setup` line and no board card)
- a chosen board's line is one `POST /v1/boards/{id}/setup`; an experimental board with status `ready` is installable through it, and a card with status `unsupported` shows its `reason.text` and cannot be chosen
- the API unreachable or failing: the page says so in words and counts the failures it has seen (never silent), offers a retry, and lists no board, not even the kept index; no board is ranked
- `tools/test_install_page.js` drives all three against a fake API shaped as `lumilang-fleet-api/contract/boards.md`

## note

Owner decision 2026-10-13: the list has no offline fallback. Owner decision 2026-10-17: the panel image has no compiled-in board either, so without the API the page offers none. Supersedes the line-carrying clause of WEB-29.

Gap (2026-10-13): 23 of the 268 boards the service lists have no image here (19 ESP32 and 1 ESP32-C3 without a stated flash size, which need a generic esp32 and esp32c3 image the page does not publish yet; 3 ESP32-S2, for which there is no build). The page lists them as unsupported and says so. The e2e on DEV with a QEMU probe is not yet run.
