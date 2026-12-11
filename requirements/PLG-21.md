# PLG-21 — A plugin is developed on a host, and the harness says what it cannot see

## need

Every plugin change costs a configure, a cross compile, a link and a QEMU boot
(121 s cold, about 47 s per image, measured 2026-09-01), so plugins are
written without being run. Yet the contract is five function pointers and the
capability surface 23 plain-C functions, so a plugin's logic and document can
run on the machine it is written on.

The danger is a harness that diverges from the device and stays green: a fake
capability wider than the real one, or a host LVGL configured unlike the
target's. So derive everything from the firmware's own source (composer,
runtime, renderer, the target's `CONFIG_LV_*` block), write down the bugs that
stay invisible, and make fidelity a program that fails; the first doubles got
four refusals wrong. The emulator keeps what only it can do: link, fit, boot.

## accepts

- a plugin's logic is compiled and run on a host in under a second, against the real plugin runtime and the real generated set table, with capabilities replaced by fakes
- the same plugin objects render their view through the real lumilang.c and a real LVGL, headless, producing a PNG and the same widget-tree dump the emulator emits, at any panel geometry named on the command line
- the host LVGL configuration is derived from a target sdkconfig rather than written by hand, and drift between the two fails a check
- each capability's double implements exactly the `exposes` list in its capability.json, and test_boundaries.py fails one that does not, in either direction
- a double refuses where the real capability refuses, with the same value, at the same boundary - and that is demonstrated by running one set of contract cases against both, not asserted
- a double that models a capability rather than reusing it names the implementation it copied and lists the refusals it reproduces, and one that does neither fails test_boundaries.py
- a capability that is pure logic is reused rather than modelled, so there is nothing to keep in step
- a test can say what a capability returns before it is called, assert what the plugin sent, and inject the failures nobody writes a happy path for
- time does not pass unless a test says so, and a task the plugin starts runs only when a test pumps it, so a plugin waiting on a fetch is a state a test can stand in rather than a hang
- a plugin's own archive size is measured without a build, and agrees with the archive a real build produces to within section alignment
- the closure a plugin adds to an image is cached against its capability closure, so an edit that does not change the manifest costs no links
- the harness's own documentation states the classes of bug it cannot catch, in the harness, next to the code
- both producers of a widget-tree dump emit the same fields from the same function, including whether a node is a touch target and what verb it emits, and the panel it was laid out for

## note

Built 2026-09-01: Tier 1 builds in 0.16 s and runs in 2 ms warm; tier 2 links
in 2.0 s and runs 9 ms per geometry after a one-off 6.4 s LVGL build; `plugc
size` matches a real build's archives to within 7 bytes. Found in the first
hour: the calculator readout admitted nine digits for some numbers and eight
for others, and the `round` size class is declared but no display activates
it. 35 contract cases run on the host and 25 on the device (10 compiled out
and counted), zero failures; two of seven capabilities are not modelled. Not
claimed: the host is 64-bit (the 32-bit check lives in `plugc size`), there is
no scheduler or memory pressure (PLG-15), and the linker differs. A double
records what a plugin passed, not what went on the wire, so cap_https's
Content-Length: 0 bug was invisible to it.

