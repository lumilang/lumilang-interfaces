# SEC-2 — Memory safety where the bytes come from outside

## need

Every memory bug this project shipped is a pointer outliving its target, or a
buffer appended to with an idiom that can pass its capacity. No tool found
either. The bench is set not to (`CONFIG_COMPILER_STACK_CHECK_MODE_NONE`,
`CONFIG_HEAP_POISONING_DISABLED`), so the renderer's use-after-free survived
while the heap was quiet; with freed blocks overwritten it fails on the first
render, for few percent CPU.

Structurally, `lumilang.c` hands LVGL three pointers into the parsed document
that outlive the call, safe only by an unchecked whole-program argument
(`s_doc_owned`); a generation-checked index makes staleness detectable.

View builders append with `n += snprintf(buf + n, MAX - n, ...)`, so `n` can
pass `MAX` and the next call is unbounded. The guard `n < MAX - 256` assumes a
256-byte row but `launcher.c`'s rows measure 264 to 270; a coincidence of
three constants holds the buffer. Doing it first makes PLG-17's answer
defensible.

## accepts

- the bench build enables stack checking and comprehensive heap poisoning, and a use-after-free in the renderer aborts on the first render rather than surviving a quiet heap
- no widget holds a pointer into a parsed document; a reference from a replaced render is detected and refused rather than followed
- no buffer is appended to with an idiom whose running length can pass the buffer's own capacity
- every parser that reads bytes originating outside the device has a host fuzz target, built with the sanitizers and run in CI
- each task's stack high-water mark is asserted during the emulator run, so the next overflow is a failed assertion and not a reboot

## note

Measured on 2026-09-01. lumilang.c is 528 lines and reaches 49 distinct
LVGL functions across 85 call sites. The network capabilities are thin
by comparison - cap_tls.c has no fixed buffers and one pointer operation
in 70 lines, cap_https.c one and two in 108 - because cap_https_get
takes the buffer from its caller and refuses a body that does not fit,
which is a design property rather than a language one. The four
consumers downstream of those capabilities (net_agent.c, net_scan.c,
net_scan_scope.c, plugin_manager.c) come to about 1,800 lines carrying
74 raw pointer and format operations, and that is where every recorded
bug in this area has been.
