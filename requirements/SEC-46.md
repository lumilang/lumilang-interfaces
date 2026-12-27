# SEC-46 — The panel's own AI pages cannot be drawn over or imitated by an AI screen, and the person's presses on them come first

## need

An AI screen can draw anything, including a copy of the panel's own pages. If it can draw over the panel's mark or imitate its Allow, Keep or Remove page, the person cannot tell who is asking. If the person's Remove waits behind the AI's messages, a flooding AI can delay it or have it lost.

## accepts

- proposed: an AI screen is laid out only below a band the panel draws itself and never gets the band's pixels (host test: a document drawing where the band is)
- proposed: the panel's own pages take the whole screen with the panel's own frame and no AI mark, and the AI screen is removed, not covered, while one is up (screenshot test)
- an AI screen cannot imitate the panel's own pages or hide the way to them, and the person's Remove or Off is never lost or delayed behind the service's messages (host test with a hostile document)
- proposed: presses on the band and on the panel's pages are handled before any message from the service; the service's messages wait in a bounded queue that is emptied when access ends (host test: Remove during 1,000 frames a second takes effect within 1 second)
- proposed: a panel page takes only a press that starts at least 1 second after the page appeared; Allow and Keep need a 1 second hold (host test: finger already down)
- proposed: a page the AI asked for appears only after 5 seconds without a touch (host test)
- a tap sent from afar never reaches these pages (test)

## note

From the review of an earlier panel build, 2026-12-27: an AI document could draw over the AI mark and the Remove path, and Remove was queued behind the AI's commands. Decided 2026-12-27: only a press on the glass confirms.
