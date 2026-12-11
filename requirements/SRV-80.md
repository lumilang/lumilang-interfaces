# SRV-80 — The setup service orders the stripe picture and the four full-screen colours, and works out the colour flags to flip from the four colours the person named

## need

One colour question per fill leaves the server to decide what is wrong from what the person saw, including a colour mix none of
the old patterns described.

## accepts

- after the lamp is settled, a candidate that is not e-paper is drawn stripes, blue, white, red, green, corner and corners, in that order, each once; bars is not ordered
- from the answers for the staged map: bgr, invert and swap_bytes differences and a dead channel give eleven distinct four-colour rows; the rows with the best score (grey matching white or black, other and unknown scoring 0) are candidates and a flag flips only if every candidate has it; a best score below 3 is a failed colour test
- a failed colour test, or a best row that is a dead channel, is not passed on: the step is `none` with `failed` "colour", never `confirm` or `untested`, and the trace keeps a `colour` row (answers, drawn words, flags and the swap each bus applied, score, outcome)
- the flags reach the rule table as colour.swapped, colour.inverted and image.garbled; a dead channel, an all-black set and a set that places nothing flip nothing
- tests in lumilang-fleet-api cover the eleven rows, grey, a partial set, an unplaceable set and the order

## note

Table and matching are in the colour-test design of 2026-10-16; the page applies the same table (WEB-78).
