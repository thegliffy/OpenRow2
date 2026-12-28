# Wave 279 — bounded main-PE callback execution model

Status: BOUNDED_STATIC_MODEL. This is an instruction-level model, not a live
trace, a complete execution graph, or a compiled behavioural proof.

## Model

1. The window procedure at `0x00bfa000` reads the callback count at
   `0x0252a420`, iterates the pointer table at `0x02346d18`, and calls each
   pointer with three pushed arguments. It then advances to the separate
   window-message path.
2. Callback `0x00c10cd0` first checks its guard byte, derives a dispatch byte,
   adjusts a stack value, and uses the raw byte/dword tables at
   `0x00c10d78`/`0x00c10d68`. Its helper `0x00c10b10` writes 8-byte-stride
   records at `0x02348a80` or `0x02348980` and updates counters at
   `0x0252a574`/`0x0252a57c`.
3. Callback `0x00c1eff0` enters a critical section, dispatches through the
   ten-entry table at `0x00c1f110`, calls helper `0x00c194d0` on selected
   paths, and leaves the critical section. The helper uses an 8-byte-stride
   record array based at `0x0234f470`.

## Boundaries

These are raw memory-layout observations, not recovered C++ types or
source-level struct declarations. Exact Win32 message IDs, key meanings,
stack-field roles, and state-record semantics remain unresolved. No OpenRow2
names or seeds were changed.

Machine-readable artifact: `decomp/wave279_execution_model.json`.
Sources: wave 278 runtime baseline, wave 277 callback evidence, and the saved
window/callback disassemblies in scratch.
