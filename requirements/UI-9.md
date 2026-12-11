# UI-9 — Determinism comes from the tick, and motion is declared and classed

## need

The old §9 forbade motion outright so that a screenshot could be a test oracle. That was the wrong lever: it forbade a 180 ms press highlight along with everything else, and still could not say at which moment a screenshot was taken. The oracle needs a renderer that can be halted at a tick, not one that never moves. So the host harness owns LVGL's clock and renders at exactly the tick asked for; every state-dependent binding is part of the input; and motion is declared in two classes. A `transition` is finite (a property, a duration, ending settled) and is rendered. A `motion` is ambient and continuous, declared by kind so a device can say which it draws; none is drawn yet, and a document naming one renders still and is counted. Randomness comes from the renderer's seeded generator. The checker's default is the settled picture.

## accepts

- `render --tick N` produces the picture at tick N, and the same inputs at the same tick produce the same pixels
- `transition` is rendered and ends settled within its stated duration; `motion` is accepted, counted, and drawn still until a kind exists
- the renderer's only randomness is a seeded generator the harness sets
- no spec rule forbids a display effect on its own account

## note

`apply_motion()`, `lumilang_set_seed()` and `lumilang_rand()` in
`lumilang/engine/lumilang.c`; `--tick` and `--seed` in
`plugin/host/render/host_render.c` and `plugin/host/harness.py`, which
print `@@TICK`. `SPEC.md` §9. No ambient kind is implemented; the slot
and the clock control are what this requirement buys.
