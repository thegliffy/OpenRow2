# Waves 291–292 — persistent-state callback-0 differential proof

## Result

Fresh glifftop execution on 2026-12-28 produced `all_match: true` for **82/82
cases across six persistent-state sequences**. The proof is
`decomp/wave291_callback0_persistent_proof.json`; its case-spec SHA-256 is
`91286a4a06234dbbd772f74d240ebecce8b38c4887ae339ba955b8d2611189bc`.
The main PE SHA-256 remains
`a30f44419b81284b049120648730528da18ca10fe57e39c910c2061856cf69b0`.

> Historical snapshot: this paragraph records the earlier nine-suite run. The
> current runner reports 12 suites and 11 local checks; see the root README.

The one-command regression runner also completed fresh on glifftop with **9/9
suites and 161/161 differential cases**: the eight legacy Waves 282–289 suites
remain **79/79**, and the persistent suite is **82/82**. Local naming checks
remain **12/12 passing**, with `0 functions` in the checker queue.

## What changed

- Added reusable reconstruction code in `src/input/input_state.h`,
  `src/input/input_state.c`, and `src/input/keyboard.c`; the experimental driver
  uses this module rather than maintaining a separate behavioral implementation.
- `input_state.c` owns canonical serialization and the shared little-endian dword
  writer. The independent CMake library builds `libopenrow2_input.a` with strict
  GNU warnings.
- Added `tools/wave291_callback0_persistent_cases.json` as the shared fixture
  source. `tools/wave291_generate_model_cases.py` generates the C table in
  scratch, so the Python harness and compiled driver consume the same cases.
- Added `tools/pe_differential_common.py` for shared PE layout, file-backed
  reads, aligned section mapping, Wine execution, SHA-256 checks, and strict
  model-row parsing. The Wave 291 harness now uses this module.
- Added `tools/run_regression.py` for local checks plus fresh strict compilation
  and differential execution on glifftop.

## Persistent-state coverage

| Sequence | Events | Coverage |
|---|---:|---|
| `suppressed_preservation` | 3 | Previously populated `0xA5` records; suppressed key down preserves state; normal down and up transitions share persistent state |
| `counter_wrap` | 1 | Initial counters 31; down record 31 is written and the counter wraps to 0 |
| `repeated_and_wrap` | 6 | Repeated down/up events, suppressed repeated event, distinct `0x3C` records, and down/up wraparound from 30 through 31 to 0 |
| `aliases_and_unrelated` | 4 | `0x100`/`0x104` and `0x101`/`0x105` aliases with distinct `0x7E` records and unrelated bytes |
| `guard_patterns_and_aliases` | 4 | `guard == 0` entry return, distinct down/up record patterns, extended keys, suppressed aliases, and a 16-byte unrelated pattern |
| `full_interleaved_counter_cycle` | 64 | Interleaved down/up aliases through complete counter cycles, with changing key bits and controlled negative results |

After every event, the harness compares the complete canonical state: both
counters, guard, all 32 down records, all 32 up records, and 16 unrelated bytes.
It also compares target visitation, controlled key-state calls, helper calls,
return sentinel, and final ESP. Record writes are a dword at offset 0 and a byte
at offset 4; bytes 5–7 and unrelated state must remain unchanged.

The PE entry at `0x00c10cd0` tests the guard at `0x0252a54e`; zero jumps to the
return path before dispatch. The reference oracle and compiled module therefore
return without target visitation, API/helper calls, or state writes when the
guard is zero. Nonzero guard values continue through the bounded dispatch paths.

## Harness findings fixed during development

- Each emulated event uses a fresh controlled-stub address and updates the IAT
  slot while preserving game state between events. This avoids reusing one
  rewritten stub page; an independent root-cause proof for the earlier cached
  translation mismatch is not claimed.
- The controlled key-state call is counted for key `0x1d` on both normal and
  suppressed down paths; only the suppressed path returns early.
- Nonempty malformed model-output rows are rejected instead of silently skipped.
- The first Wave 292 guard=0 differential exposed a missing model/oracle entry
  gate; after adding it, the complete 82-case suite passed.

## Fresh reproduction

From `/home/gliffy/OpenRow2`, run:

```sh
python3 tools/run_regression.py
# Or only the persistent suite:
python3 tools/run_regression.py --only 291
```

The runner copies text sources to the existing glifftop scratch directories,
regenerates the Wave 291 C fixture header, compiles with
`-std=c99 -Wall -Wextra -Werror`, and runs every original-PE differential.
Generated headers and executables stay in scratch and are not committed.

Observed output: `{"all_match": true, "cases": 82}` for Wave 291 and
`{"failed": 0, "local_checks": 6, "passed": 9, "suites": 9}` for the full run.

## Boundaries and unverified scope

This proves only the bounded callback-0 numeric messages and controlled stubs.
It does not establish dispatch-default messages, other message paths, caller
identity, real key-state API internals, complete array bounds or source-level
type declarations, authoritative names, live gameplay execution, camera/timing
expansion, or a complete integrated input subsystem. Counters outside 0–31 are
excluded. The reusable module is a starting point for later keyboard/mouse
integration, not the Wave 310 standalone demonstration.

## Independent audits

Raven read-only investigations were assigned for the final persistent-state
implementation, shared infrastructure, and Waves 296–303 integration boundaries.
Their verdicts are not claimed in this note until the background results are
observed; saved proof output is not independent review evidence.
