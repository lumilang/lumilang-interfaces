# SEC-41 — A panel pairs with an account's AI only through a code the panel shows and a hold on its own glass

## need

A person wants the AI they already use to put screens on their own panel, without typing on the panel and without a server of their own. Whoever pairs a panel can show anything on it, and every account and every device may be hostile. Someone who overhears a code, or talks a person into entering a stranger's code, must not get a panel the person did not mean to give. The person standing at the panel is the only one who can say yes.

## accepts

- a panel is paired only with a code that the panel shows on its own pairing page and that a person enters in an AI app or on the website; the code goes from the panel to the person, never back (test)
- the same code works in an AI app and on the website, and a panel added in one is usable from the other without a second code (test)
- only physical input on the panel (touch, knob or button) confirms a pairing; a tap sent from afar, a broker message, a script or any server answer does not (a test per injection route)
- proposed: the confirm is a 1 second hold on Allow, and Refuse has the focus first on panels without touch (host test)
- the code has 10 digits, valid 10 minutes: the first 4 name the panel's pairing page and come from the server, the other 6 are drawn by the panel and reach the server only through the person; three wrong tries end the page; while the page is closed no code exists (test)
- the Allow page names the account by its display name and shows four check digits, which the AI app or the website shows too; both come out different for another account that typed the same code; the panel gets no e-mail address (test)
- proposed: the pairing page closes after 15 minutes without input (host test)
- proposed: a pairing is committed on both sides only when each has the other's signed confirmation; a restart in between leaves the panel either paired or unpaired, never half (host test with a restart at each step)
- a panel connected to Home Assistant does not pair this way; its pairing page points to connecting the AI in Home Assistant (host test)

## note

Decided 2026-12-26/27: pairing by a code the panel shows, the same code on the website, a rate limit (SEC-42), only a press on the glass confirms, every device and account presumed hostile. Settled 2026-12-31: the ten-digit code, the account's display name and the four check digits. Lines marked "proposed" are recommendations awaiting a decision. Replaces the unmerged certificate-and-CPace draft of 2026-12-26; the `mcp-panel/` contract changes to match before anything is built. SEC-11's rule against a confirm step covers claiming a panel as its owner; this pairing grants an outside AI access, so it keeps the hold.
