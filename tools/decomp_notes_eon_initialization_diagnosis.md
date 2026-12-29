# eON initialization diagnosis — saved artifacts

Date: 2026-12-29
Host: glifftop
Scope: read-only diagnosis and documentation; no original PE, Wine prefix, repository names, seeds, or game binaries were changed.

## Observed failure

The saved native trace records `openat(AT_FDCWD, "/sys/devices/system/cpu/cpu3/topology/core_id", ...) = -1 ENOENT`, followed by `eON_SystemInfo::init() - failed querying cpu count`, `ERROR - eON failed to initialise!`, and exit status 255. This is saved evidence, not a fresh execution in this update.

## Saved mapping correlation

The saved `binkw32` dump correlates target `0x03580000` with dump base `0x3560000` plus RVA `0x20000`, placing it at the start of `.rdata` (virtual size 5,849 bytes). The compared `.rdata` prefix/section data matches over 5,849 bytes. The full reconstructed memory layout is not equal (2,719 differences), so this is not whole-image equivalence and not proof of the live mapper.

The saved Wine fault is a different address: `eip=0x18002060` writing `0x03582004`, rather than `0x03580000`.

## Regression

`PYTHONDONTWRITEBYTECODE=1 python3 tools/test_llm_work.py` completed with exit code 0: `Ran 12 tests in 0.001s; OK`. The repository was clean on `main...origin/main` at the recorded run.

## Limits

- No fresh `info proc mappings` or original-process execution was captured.
- No VirtualAlloc/DLL-override probe was performed.
- The saved dump identifies `binkw32` `.rdata` at `0x03580000`, not the routine that allocated the region.
- Partial zword output and stripped ELF indexes do not prove absence or control flow.
- The standalone CPU harness was not used as proof of an original-binary fix.

## Published evidence

- `decomp/eon_initialization_verification.json`
- `decomp/eon_initialization_binkw32_proof.json`
- `decomp/eon_initialization_regression.log`

Only text evidence is included. No `*.exe`, `bin/`, `vendor/`, Ghidra project, authoritative name, or seed is committed.
