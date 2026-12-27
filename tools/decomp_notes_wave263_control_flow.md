# Wave 263 — control-flow resolution on Saints Row 2

Date: 2026-12-27. zword remains an independent cross-check; OpenRow2 seeds and `llm_work.py check` are unchanged.

## Known starts

- Imported the 9,221 unique OpenRow2 seed entries as address-only zword definitions to avoid duplicate-name refusals.
- zword defined **8,691 executable starts** and refused **530 addresses outside executable segments**.
- Ghidra's function list also contains **9,221** functions and adds no addresses outside the seeds, so there were no extra Ghidra starts to import.

## Indirect instructions found

Using `search-insns --source linear --index off` on the i386 binary:

- **397** `call reg`
- **3,425** `call mem`
- **53** `jmp reg`
- **716** `jmp mem`

The ELF import table resolved **529** absolute memory-jump slots to import names. The absolute call slots were not ELF imports: **1,758** call sites used slots absent from the import map, and **1,667** calls used register/offset operands.

## Jump tables resolved

- Found **186** indexed jump jobs; **185** had a usable containing-function extent and all **185** tables were readable.
- Validated **4,902** candidate case targets with `instructions-at`.
- The first high-concurrency validation produced transient SSH/parse false negatives. Rechecking the **440** unique failed addresses with lower concurrency found **440/440 valid**.
- After global deduplication, **1,806 unique valid case targets** were defined with `define-function`: **1,806 defined, 0 refused, 47 conflicts**.
- Sweep after jump-table definitions: **10,504 candidates**, **756,947 decoded instructions**, **2,780,763 decoded bytes**, and **1,445,846 unexplored bytes**.

A mixed pointer array at `0x440807C` was tested separately. Defining its 19 entries caused instruction-overlap warnings, so those definitions were removed with `remove-function-definition`.

## Final sweep after revert

- **10,503 candidates**
- **756,946 decoded instructions**
- **2,780,757 decoded bytes**
- **1,445,852 unexplored bytes**
- **19,958 unexplored ranges**
- Warnings remain: `control flow has unresolved successors` and `indirect calls have unresolved targets`.

Compared with the pre-jump-table sweep, unreached executable bytes fell from **1,580,324** to **1,445,852** (about **134 KB** recovered), and decoded instructions rose from **721,284** to **756,946**.

## Remaining blockers

- **214 unique absolute call slots** are in BSS and are initialized at runtime. Ghidra decompilation of `udev_HandleInputDeviceEvent` shows calls through `DAT_04411560`, `DAT_04411564`, and `DAT_04411568`, not static function targets.
- Only one absolute call slot was file-backed: `0x4410A00` contains `0x4156420`, which was already defined.
- Register/offset indirect calls and jumps need runtime object/vtable data flow. The tested i386 `value-origin reg:ebx` query returned `not_found`.
- Therefore the remaining sweep warnings are expected until those runtime pointer tables can be resolved.

No OpenRow2 names, seeds, or proposal rows were changed.

Artifact: `decomp/wave263_control_flow.json`.
