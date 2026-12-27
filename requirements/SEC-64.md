# SEC-64 — A panel connected to Home Assistant is paired with the account's AI through it, without a code

## need

A person has connected the panel to Home Assistant, and Home Assistant to their LumiLang account. Asking them to
pair the same panel again, with a code typed into a chat, repeats what they have already proven. Home Assistant can
vouch that the panel and the account belong to the same person. It must not be able to hand a panel to an AI, or to
an account, that the person did not choose on the panel.

The fast pairing concept:

1. Offer. Home Assistant tells a connected panel, over their paired link, that it is signed in to an account. The
   panel's AI page then offers "Connect through Home Assistant" beside the code.
2. Request. A hold on the panel starts it. The panel makes its key (SEC-45) and sends Home Assistant the hash of
   its public key and a fresh nonce.
3. Ticket. Home Assistant, over its signed-in account connection, asks the service for a ticket bound to the
   account, the panel and that hash: single use, valid for two minutes. It hands the ticket to the panel.
4. Redeem. The panel redeems the ticket itself, over TLS to the address built into its firmware, with its signing
   request and proof of the key. It gets what code pairing gives: its certificate, the service's key, the term.
5. Confirm. The panel names the account the service answered with; a hold accepts it.

The agent then finds the panel in the account. No code is shown or typed.

## accepts

- with Home Assistant connected and signed in, two holds on the panel pair it, in under 10 seconds apart from the person's time, with no code (end-to-end test)
- only a hold on the panel starts it: no message from Home Assistant, the service or an agent starts, confirms or renews a pairing (a test per route)
- the panel's private key never leaves the panel, and Home Assistant never receives the certificate's key, the service's replies or an agent's credential (capture of all traffic on both links)
- the service address and the authorities that prove it come from the firmware, never from Home Assistant (test with a ticket message that names another server)
- proposed: a ticket works once, within 2 minutes, for the panel id and key hash it was made for, and only the service can make one (test per refusal)
- the panel shows the account before the final hold, so a Home Assistant that vouches for a stranger's account is seen; refused or left, nothing is kept (host test)
- the pairing is the same as one made by code: the same term and renewal (SEC-43), limits on what the AI may do (SEC-44), off switch (SEC-47), limits on the server (SEC-42) and first claim (SEC-11) (the same tests run over both routes)
- the AI reaches nothing of Home Assistant through it: no screen, value, entity or action of the person's home (test)
- proposed: removing the panel from Home Assistant, or signing Home Assistant out, ends a pairing made this way (test)
- without Home Assistant, or without an account there, pairing by code works as before (SEC-41)

## note

Owner request 2026-12-27: a connected panel should not need a second pairing; Home Assistant facilitates the trust
and the panel can ask for it through Home Assistant. It is a second route beside SEC-41, which keeps the code.

Decided 2026-12-27 (owner): anyone standing at the panel can pair it by holding "Allow"; being at the glass is the
consent, and that holds for this route's holds too. A pairing made this way still goes to the account Home Assistant
is signed in to, not to one chosen by the person at the panel.

Lines marked "proposed", and the concept's two holds and ticket, are recommendations awaiting a decision. Open:
whether an agent's screen may show on a panel that also shows a Home Assistant screen; this entry needs that it may.
