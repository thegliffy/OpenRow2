# Wave 262 — zword capability survey on Saints Row 2

Date: 2026-12-27. PRs #1 and #2 were merged; no open PRs remained before this survey.

## What zword can do on the i386 Saints Row 2 binary

- `preview-function-inventory` works and discovers **8,681 partial function candidates**, with 524 named functions and 1,085 names. Discovery is incomplete: **1,580,360 executable bytes** are unreached.
- `sweep-prepare` creates a durable sweep: `27e716e2f3589984afe1e2df168f450280820a6c2bc692c74879f0f8e29b6118`. It decoded **2,646,249 bytes / 721,278 instructions** and left **8,681 candidates pending**.
- `sweep-run --max-candidates 8` processes a bounded slice: 8 partial candidates, 8,673 still pending.
- `functions` pages the durable sweep with a maximum page size of **128**.
- `instructions-at` decodes i386 instructions when given the binary ID. For example, `0x40091e0` decodes 32 instructions.
- `search-const` recovers references in two forms:
  - Absolute immediate: string `0x42d62a8` is referenced at `0x400b937` in function `0x400b800`.
  - PIC-relative displacement: `0xfff947ac` is referenced at `0x40091ef` in function `0x40091e0` as `lea eax,[ebx-6B854h]`.
- `sweep-ranges` pages unreached executable ranges. The first range starts with ELF header bytes (`7f45`), not hidden function code.

## Inventory comparison with OpenRow2 seeds

- All **8,681** discovered addresses are already present in `seeds/functions.csv`.
- **0** discovered addresses are outside the seeds.
- **540** seed rows were not discovered by the sweep; all 540 already have descriptive names, and **0** are `FUN_` names.
- Therefore the sweep does not currently provide new unnamed candidates for OpenRow2 naming.

## Limitations

- `strings-xrefs` reports `unsupported_architecture` for this i386 image.
- `value-origin reg:ebx` returns `not_found` for the tested i386 function.
- `analyze`, `decompile-id`, and `xref-build` are documented for x86-64 or AArch64, not this i386 image.
- PIC-relative strings may appear at duplicate unreferenced addresses; searching the absolute address can return zero hits even when the function references a displacement.
- The durable sweep remains partial because of unresolved control flow and indirect calls.

## Next options

1. Resume the durable sweep with bounded `sweep-run` calls or a time-budgeted `--all` run if fuller decompilation coverage is wanted.
2. Use `instructions-at` plus `search-const` on displacement constants for PIC-relative string xrefs.
3. Use Ghidra for assert-block decompilation where zword's function-indexed references are incomplete.
4. Do not create naming proposals from the sweep inventory without new checker-approved evidence; the current inventory adds no addresses outside the seeds.

Artifact: `decomp/wave262_zword_capabilities.json`.
