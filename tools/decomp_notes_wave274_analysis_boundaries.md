# Wave 274 — analysis boundaries

Documentation only; no names, seeds, or recovery sources changed.

## Verified boundaries

- Linux ELF `saintsrow2.i386`: 9,221 live scored functions; wave 273 records the
  inventory and reproduces the MCP scoreboard of 5,197 named / 4,024 auto-named.
- Recovered main PE: preferred base `0x00400000`; runtime targets are mapped by
  RVA. Wave 270/271 identify CRT entry `0x00c9e22e`, application candidate
  `0x00520ba0`, and window procedures `0x00bf9f70` / `0x00bfa000`.
- Middleware PE images remain separate from the Linux naming board. Their
  entry-point identities are recorded in wave 270, not counted as game functions.
- Shared VPFS/registry/loader evidence remains compatibility-layer analysis from
  wave 272; unresolved VPFS header fields and transformations are not promoted
  to game inventory facts.

## Still open

- Main-PE game-function inventory and baseline (wave 275).
- Comparison with the original Windows release for build equivalence.
- Execution graph, runtime baseline, structures, and compiled reconstruction proof.

See `ARCHITECTURE.md` and `decomp/wave273_inventory_summary.json` for the recorded
counts and evidence links.
