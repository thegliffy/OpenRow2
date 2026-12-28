# Wave 275 — independent main-PE baseline (bounded)

Documentation/evidence only. No game binary, `bin/`, `vendor/`, or Ghidra project is
committed; no OpenRow2 names or seeds changed.

## Image identity

Recovered disk-layout main PE: `main-pe-full-disk.exe`, PE32 i386, image base
`0x00400000`, SHA-256
`a30f44419b81284b049120648730528da18ca10fe57e39c910c2061856cf69b0`.
The analysis ran on glifftop. Sections are `.text`, `.rdata`, `.data`, `.tls`,
`.rsrc`, and `.reloc`.

## Baseline measured by zword

- Durable sweep `56f35598df33d3c103f947f7087f4c7770587da403cad0c11899298d396cda1b`
  discovered **18,182 candidate starts**, all in `.text` (`0x00401010` through
  `0x00db30c0`).
- Confidence: 17,782 speculative, 399 inferred, 1 image-entry row.
- After two bounded slices (16 + 32 candidates), **48 rows have results**: 11
  complete and 37 partial; **18,134 remain pending**.
- Discovery remains partial: 6,094,242 decoded bytes, 10,114,398 scanned bytes,
  and 4,088,914 unexplored bytes. Partial indexes do not prove absence.
- The named-only preview contains **37 rows**, all import thunks from eight DLLs;
  these are imported API identities, not verified game-owned functions.
- The PE import table has 17 DLL names and approximately 273 parsed import rows;
  no export-table markers were found by the objdump marker check.
- A separate bounded export produced 32 pseudocode rows (11 complete, 21 partial;
  counted by parsing records rather than newline count) with sweep ID
  `66087ce995f82e40b224bf6beb0c91f72772a108c297532baaf60d7003acddaa`.

## What this baseline answers

The recovered main PE currently has **18,182 discovered candidate starts**, not a
verified total of game functions. **37 original-name rows are already identifiable
in the partial zword index, all import thunks**. No verified game-owned function
census is claimed yet: the remaining candidates need classification against CRT,
import thunks, middleware, and game code, and the unexplored ranges must be
covered before a complete count is stated.

Known role evidence from waves 270/271 remains separate: CRT startup at
`0x00c9e22e` (inferred role), application-entry candidate `0x00520ba0`, and
Windows-dispatched procedures `0x00bf9f70` / `0x00bfa000`, plus callbacks
`0x00c10cd0` / `0x00c1eff0`.

## Artifacts

- `decomp/wave275_main_pe_baseline.json`
- `decomp/wave275_main_pe_candidates.csv` (18,182 rows)
- `decomp/wave275_main_pe_bounded_export.tsv` (32 parsed records)

Candidate CSV SHA-256:
`8d70cb56dbc7056f35302dbbc5e40820bd821bba473eb9cdd1fbee8b991ca028`.
Bounded export SHA-256:
`63f7631cc2f7d202ac2300a8b86341239884269e8c9a254b8bde48c63fd786ca`.
