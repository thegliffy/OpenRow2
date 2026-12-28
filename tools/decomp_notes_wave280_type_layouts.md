# Wave 280 — bounded callback data-layout recovery

Status: BOUNDED_LAYOUT. This records raw memory-layout observations, not
recovered C++ types, field names, or source-level struct declarations.

## Verified snapshot facts

- Callback count at `0x0252a420` is `2`; table at `0x02346d18` contains
  `0x00c10cd0` and `0x00c1eff0` as 32-bit pointers.
- Callback `0x00c10cd0` uses 8-byte-stride record arrays based at
  `0x02348a80` or `0x02348980`, with byte accesses at offsets 0 and 1 and a
  dword access at offset 4 in the inspected helper paths. Counters at
  `0x0252a574` and `0x0252a57c` are zero in the saved runtime dump.
- Callback `0x00c1eff0` uses an 8-byte-stride record array based at
  `0x0234f470`; inspected helper instructions access byte fields at offsets
  0, 1, and 2 and a dword field at offset 4. Associated scalar state at
  `0x0234f458`, `0x0234f45c`, and `0x0234f460` remains a raw layout observation.
- The saved dump has zeroed bytes at the sampled record regions and zero aux
  counters at `0x0234897c` and `0x02349800`. This snapshot alone does not prove
  all runtime states or complete array bounds.

## Boundaries

No OpenRow2 names or seeds were changed. Exact message IDs, key meanings,
stack-field roles, C++ field names, signedness, and complete type declarations
remain unresolved. No compiled subsystem or behavioural comparison is claimed.
The full input/message-flow and compiled-proof tasks remain open.

Machine-readable artifact: `decomp/wave280_type_layouts.json`.
Evidence sources: waves 278 and 279 plus the saved callback disassemblies.
