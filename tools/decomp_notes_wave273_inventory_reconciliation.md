# Wave 273 — inventory reconciliation

Status: COMPLETE for the Linux live inventory. Documentation only; no OpenRow2
names, seeds, or recovery sources were changed.

## Live scoreboard

`/home/gliffy/.hermes/bin/mcp-use openrow2 scoreboard` returned
`named=5197, unnamed=4024, total=9221`.
The independent CSV classification uses the exact rule in `mcp/server.py`:
names starting `FUN_` or `thunk_` are auto-named. It reproduces
5197 named and 4024 auto-named rows.

## Inputs and reproducibility

Run `python3 tools/wave273_inventory.py` from the repository root. The builder
refreshes `decomp/wave273_live_functions.json` through the resident MCP server,
then writes `decomp/wave273_inventory.csv` and
`decomp/wave273_inventory_summary.json`. Input SHA-256 values and all counts
are recorded in the summary JSON.

The seed CSV contains 9244 data rows but only 9221 unique
entries: 23 additional alias rows. C++ names may
contain unquoted commas, so the builder uses `csv.reader` and rejoins fields
after the entry field. Aliases are preserved in `seed_aliases`; the live name
remains `current_name`.

## Recovery verification

- 132 distinct manifest source paths resolve to recovered files;
  unresolved=0, orphaned files=0, collisions=0.
- 776/776 manifest rows have
  their function token in the resolved recovered file.
- Per-file row counts match `n_funcs_in_file` except: 0 files.
- Live recovery links: 97 address-linked, 514 unique-name-linked,
  15 ambiguous-name entries; 8595 entries have no verified link.

These are manifest/member checks, not proof that every game function was recovered.

## Open items

178 live names are absent from the seed CSV (including alternate naming
conventions and recovery placeholders). Their ownership is not adjudicated in
this documentation wave. No main-PE baseline is claimed; that remains wave 275.
