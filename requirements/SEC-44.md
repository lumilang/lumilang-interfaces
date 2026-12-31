# SEC-44 — A paired AI shows screens and reads taps on them, and nothing else on the panel or in the home

## need

A paired AI can be misled, and its account can be taken over. It must not reach the panel's settings, its network, other screens or the home's devices. What the panel sends back to the AI may come from a hostile panel and must not steer the AI. Device control goes through Home Assistant, where the home's own rules decide (SEC-35).

## accepts

- a paired AI can show, change and clear its own screens and read taps and values from its own controls; every other request is refused (surface test over every tool)
- a paired AI reaches no settings, Wi-Fi, network or Bluetooth tool, log, script, other screen or home device, and cannot extend access (test of each)
- device control by an AI goes only through Home Assistant's own link for an AI, never through this pairing (surface test)
- a paired AI's design is drawn only after a person confirmed that design; a changed version asks again, no answer means no, nobody can allow later designs in advance, and no AI tool, script or tap sent from afar confirms one (host test, and a test per route)
- proposed: the place is the panel's own glass, never the website: a page of the panel names the AI and the design, and only a physical press answers (host test)
- proposed: for 10 seconds after a design was shown, Undo on the panel removes it at once, and its controls send nothing until then (host test)
- proposed: a design that carries a script, or that has the panel load anything from the network, is refused (host test)
- proposed: what a panel sends up is typed and limited to the controls the AI drew, with names of a fixed character set and length, and is marked to the AI as untrusted data (test: a panel sending invented controls, long names and instructions in values)
- camera pictures never reach the AI (test)
- proposed: each further tool is switched on separately on the panel, and only after it is judged against the rule that published images carry no debug capability (review)

## note

Decided 2026-12-23: camera pictures never reach the AI. Decided 2026-12-25: network tools are approved once on the panel. Decided 2026-12-27: without Home Assistant, pairing only shows screens and reads taps; all device control goes through Home Assistant. Proposed: no tools in the first steps. Decided 2026-12-31: a design is never approved unattended; the place awaits a decision.
