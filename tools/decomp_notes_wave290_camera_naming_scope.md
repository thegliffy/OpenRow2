# Wave 290 — camera precision-scope revalidation and naming-park decision

Status: **SCOPE_REVALIDATED; NAMING_PARKED**. This is a documentation-only scope decision; no OpenRow2 names or seeds were changed.

## Camera scope revalidation

The existing wave 287 proof covers camera routine `0x008a9020` through final ret `0x008a90b0`, including alternate rets `0x008a9087` and `0x008a90a3` as recorded in the merged proof. Its arithmetic claim is limited to the observed float32 rounding at each x87 step. Hardware 80-bit x87 behavior is explicitly excluded; no hardware-exact claim is made.

On 2026-12-28, the current repository's text harness and model were copied to `/home/gliffy/.cache/zword-wave290` on glifftop and rebuilt with:

```text
i686-w64-mingw32-gcc -std=c99 -Wall -Wextra -Werror -mfpmath=387 -fno-fast-math
```

Fresh results:

```json
{"all_match": true, "cases": 22}
{'cases': 50, 'mismatches': 0, 'details': []}
```

The first result is the compiled/original differential; the second is the deterministic random precision probe. The existing `decomp/wave287_camera_math_proof.json` remains the published behavioral proof. No emulator switch, hardware 80-bit x87 claim, or additional camera routine reconstruction is justified by the current evidence.

## Naming decision

Naming remains **parked**. There are 4,024 unnamed functions, but this work provides no new assert strings, source evidence, runtime cross-references, or project-checker acceptance that would justify renaming any of them. No OpenRow2 names or seeds were changed, and the project checker queue remains `0`.

Future naming proposals still require exact assert/source strings or runtime cross-references plus acceptance from the project checker on the actual proposal rows.

No OpenRow2 names, seeds, binaries, `bin/`, `vendor/`, or Ghidra project changes are included.
