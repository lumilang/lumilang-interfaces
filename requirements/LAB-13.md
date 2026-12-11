# LAB-13 — Everything shipped can be driven and observed, on every tier including a real board, and a test asks where a widget is rather than working it out

## need

Tests have worked out where a widget is by arithmetic (a row height, an
offset), and the panel moved on: a scroll view's rows could not be tapped. The
producer lays out and reports; a test that computes a coordinate makes itself
a second producer that does no layout. Every step that presses something
should name the widget and let the producer say where it landed.

Worse, the control channel and the tree dump are welded to the emulated panel
(the board-backend selector), so no hardware image carries them: the tier
whose answer is the only one about the product has nothing to ask, and boards
are about to be driven remotely. A widget not yet realised in a virtualised
list must still be nameable, with "brought into view", "cannot be" and "no
such item" three different answers.

## accepts

- every shipped component (each of the panel's screens, each plugin's home view, each capability's device half) names the route by which it is driven and observed or carries a dated, issue-tracked exemption, and a component that names neither fails the check the way an undeclared include fails the boundary check
- the same documented vocabulary and the same @@-prefixed replies are answered by the host harness, by the emulator and by a real board, and a verb present on one tier and absent on another is named by a check rather than discovered by a test waiting for a reply that is never coming
- a board running the image the fleet runs can be driven and observed remotely over an authenticated link, and the panel's own screens and every composed plugin are reachable that way - a hardware image with no channel in it fails this line rather than passing by being out of scope
- the channel is composed into an image rather than configured on, so an image built without it carries no parser, no client, no broker address and no credential and can be shown to; and one that has the parser and no transport answers a command fed to it with a refusal and never with silence
- no step computes where a widget is: a step that presses a widget names it and the producer reports where it landed, and a step giving a raw coordinate that resolves onto a named target in that step's own dump is refused
- a widget that exists in the model and is not realised can still be named: asking for it brings it into view and reports where it landed
- one that cannot be brought into view is refused naming the container, its item count and the index asked for, a different answer from the one a name that does not exist gets
- a command carries a tag and every reply it produced carries the same tag, so a reply that arrives after its deadline is discarded rather than attributed to whatever was asked next
- a transport gets only the replies to its own commands, and no task printing while a verb runs can wedge the panel: a transport is called inside a printf only on its own task in its own handler, and other tasks' lines are handed over outside every stdio lock
- a reply of any length crosses the broker whole: every line arrives in order, or the answer ends with an @@ERR line counting the lines lost; no client-library limit (esp-mqtt's 30 s outbox expiry, its one queued message per idle second) drops a line without saying so
- SCROLL and SCROLLTO find a node by its id through lumilang.h (lumilang_node_reveal); ctrl_channel.c calls no lv_obj function
- the tree dump is compiled in only when its build asks (PANEL_TREE_DUMP; unset: on in a lab, off elsewhere, so CI's images carry none); an image without it answers TREE with a refusal naming the switch (test_plugc_tree_dump.py)

## note

hypothesis: on glass, mqtt-link's replies drain about one line per broker round trip (display-fleet#3342).

Built: the dump contract and both producers, SCROLLTO and scroll_to,
composable verbs in `cap_control`, DEV-12's wire. Unbuilt (the first four,
sixth and seventh accepts lines): no drive-route declaration or check, no
hardware build carries the channel (zero symbols in the shipping image), the
tiers' vocabularies are never compared, unrealised items read as absent,
replies carry no tag. Decided: the parser is core; the UART reader and the
document-pushing verbs (12,288 of 13,353 bytes) stay behind the emulator flag,
since a panel already gets documents from the server; the transport is a
plugin, TLS with a pinned private CA. A proof-of-concept decision, revisited
at production: the footprint, and whether a stranger's panel should be
drivable at all. Decided 2026-11-13: a release image carries no tree dump; 2026-11-27: a lab build does (last accepts line).
