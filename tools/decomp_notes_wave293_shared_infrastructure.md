# Wave 293 — shared PE/test infrastructure

## Result

All eight legacy differential harnesses (Waves 282–289) now use
`tools/pe_differential_common.py` for PE layout/mapping, file-backed virtual reads,
Wine execution, and strict hexadecimal row parsing. The Wave 291 persistent
harness already used the same module. The regression runner copies the shared
module for every suite, including legacy suites.

The shared module provides:

- `align_page`, `pe_layout`, `read_virtual`, and `map_pe` for PE32 layout and
  section mapping;
- `read_verified_pe` and `verify_pe_sha256` for hash-pinned, single-buffer PE reads;
- `run_wine` with `WINEDEBUG=-all` and a bounded timeout;
- `parse_hex_rows` with strict field-count, numeric, and optional state-byte
  validation.

`tools/run_regression.py` provides the one-command local/remote regression path.
Its structural tests now include a check that every suite copies the shared
helper module. The persistent compile command includes `keyboard.c` and
`input_state.c` in addition to the generated model driver.

## Fresh verification

> Historical snapshot: the JSON below records the earlier nine-suite run. The
> current runner reports 12 suites and 11 local checks; see the root README.

On 2026-12-28, `python3 tools/run_regression.py` completed with:

```json
{"failed": 0, "local_checks": 6, "passed": 9, "suites": 9}
```

The nine suites comprise 79 legacy cases plus 82 persistent cases, for
**161/161 differential cases**. Local checks include 12/12 naming tests, 3/3
shared-helper tests, 3/3 runner structural tests, the empty naming queue, and
the independent CMake configure/build. Full output:
`/home/gliffy/.omh/runtime/tool_outputs/out-08a91e91b9313022.log`.

No OpenRow2 names or seeds were changed. Original PE and compiled executables
remain on glifftop; generated headers and executables remain in scratch.

## Remaining scope

This consolidates the existing bounded harnesses; it does not add new message
paths, caller identity, source-level types, authoritative names, camera/timing
expansion, or a complete input subsystem. Raven's no-tool, evidence-bounded
infrastructure review (`proc_ce8ef60d0b7e`) returned `PASS`, with the remaining
risks that a shared-helper or runner defect would affect all eight legacy
suites. No scope beyond the supplied evidence was verified.
