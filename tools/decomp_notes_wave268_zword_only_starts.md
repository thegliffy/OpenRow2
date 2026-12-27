# Wave 268 — classify zword-only starts

## Result

The latest zword sweep had 1,813 addresses outside the OpenRow2 seeds. Comparison against the canonical seeds and the saved 9,221-function Ghidra inventory found:

- **1,797** are basic blocks inside existing Ghidra function bodies.
- **0** exactly match a new Ghidra function entry.
- **16** lie after the Ghidra extent of `ShaderData_DispatchOpcodeHandler` and before the next seeded function.
- **0** are present in the canonical seeds.
- **0 new OpenRow2 functions** are required.

## The 16 remaining addresses

`ShaderData_DispatchOpcodeHandler` at `0x4050820` decompiles to an indirect jump through table `0x42ea200`, indexed by `(eax & 0xf000000) >> 0x18`. Its Ghidra extent ends at `0x4050840`; the next seeded function is `ShaderData_ClearCompileState` at `0x4050a40`.

The 16 zword-only addresses exactly match all 16 entries read from table `0x42ea200`:

`0x4050860`, `0x4050900`, `0x4050918`, `0x4050930`, `0x4050948`, `0x4050960`, `0x4050978`, `0x4050990`, `0x40509a8`, `0x40509c0`, `0x40509d8`, `0x40509f0`, `0x4050a08`, `0x4050a20`, `0x40508e8`, `0x4050848`.

There are no missing table entries and no table entries outside the 16-address set. These are jump-table case targets, not additional OpenRow2 functions.

## Evidence

Scratch evidence files:

- `openrow2-zword-outside-seeds-classification.json`
- `openrow2-shader-dispatch-zword.txt`
- `openrow2-shader-jump-table-bytes.json`
- `openrow2-shader-jump-table-targets.json`

## OpenRow2 authority

No OpenRow2 names or seeds were changed. The assert queue remains `0 functions`; `llm_work.py check` remains authoritative.
