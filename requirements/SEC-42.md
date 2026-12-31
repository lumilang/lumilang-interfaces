# SEC-42 — Pairing codes and the public pairing server are rate limited, and no attacker can use up the limits of others

## need

The pairing server is public. Accounts cost nothing, so an attacker can have many accounts and many panels, and can try codes or open connections from many addresses. A guessed code would hand over a stranger's panel, and a flood would stop paired panels from working or slow the website that shares the entry.

## accepts

- wrong codes are limited per account, per network address and in total, and a limit reached by one account or address does not lock out another (test with 10,000 guesses from 1,000 accounts)
- proposed: wrong codes: 5 per account in 10 minutes, and for codes typed on the website 20 per IPv4 address, per IPv6 /64 and per /48; an AI app's servers are shared, so they count per account only; 600 a minute in total (test)
- connections are limited per address, per address block, per panel and in total (test)
- proposed: places are kept for panels already paired (test)
- proposed: a paired panel still connects in under 2 seconds while one address holds 1,000 connections (test)
- proposed: per connection: login within 10 seconds, at most 2,048 B a message, 20 messages a second and 64 KB a minute from the panel; a connection over a limit ends itself only (test)
- proposed: per account at most 5 panels and 10 pairings a day (test)
- proposed: while the limits are reached, the website on the same public entry still answers within 1 second (10 minute test)
- proposed: every answer to a wrong, used or expired code uses the same words and the same delay (test)

## note

Decided 2026-12-26: pairing codes have a rate limit. Decided 2026-12-27: every device and every account is hostile, and needing an account is no barrier. Numbers marked "proposed" are recommendations awaiting a decision.
