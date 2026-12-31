# SEC-71 — On a panel without Home Assistant, a person at the glass allows an AI's design once, or that AI's designs for 1, 3 or 7 days

## need

An AI that a panel is paired with may be misled, and its account may be taken over. So pairing alone shows nothing: the person at the panel
decides. Asking for every version wears a person down who works on a design with their AI, so they may also allow that AI for a time.

What that means, plainly: during a time-based approval, someone who has taken over the account or the AI connection can put designs on this
panel, without anybody at the panel being asked. They can show false or alarming words, and read the taps on them and what is typed there. They reach no setting, no
firmware and nothing on the home network, and the approval ends by itself. A design shown once can likewise get other
words from its AI while it stays on the glass.

## accepts

- the panel's own page names the AI and the design and offers Show (this one, the default), Always show for 1, 3 or 7 days, and Not now; no answer means no, and a changed version of a design shown once asks again (host test)
- only a physical press on the panel answers; the account page, the AI, the server, a script and a tap sent from afar cannot give, change or extend an approval (a test per route)
- an approval counts for one AI connection and one panel; another AI of the same account is asked about (host test)
- an approval's end is fixed at the press, never later than the access then ends (SEC-43); renewing the access, a restart, a power cut or a clock set back never lengthens it, and while the panel's clock is not set none counts (host test for each)
- a new sign-in of the AI, a new pairing or a change of account ends it (host test for each); after any end a design shown under it changes and sends nothing more, and End now removes it (host test)
- while it runs the panel's Settings say which AI may show designs and until when, with End now; the account page can end it, and only that, at once at the service and at the panel as soon as it is connected (host test, page test)
- a design shown either way can be undone on the panel, back to the one before (host test); proposed: to the home screen on a board without the memory to hold two designs
- proposed: Off (SEC-47) ends an approval, and after Undo or Not now no design of an AI is shown for 60 seconds, longer each time; after three in a row the panel asks no more until its AI page is opened (host test)
- a design of an AI is drawn without scripts and without loading anything, whatever its values say: no setting, firmware or request into the home network (surface test over every kind of the format)

## note

Decided 2026-12-31. Applies to panels without Home Assistant. In a home with Home Assistant nothing changes: SEC-35's approval is given there and is
kept nowhere. The time-based approval is written down on the panel, which SEC-35 forbids for permission to control; it controls nothing, it only shows.
