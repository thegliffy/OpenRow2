# Wave 284 — evidence gate for callback-1 numeric `0x202`

Status: **EVIDENCE_GATE_COMPLETED**. The compiled proof and machine-readable result are in `decomp/wave284_callback1_state_proof.json` and `tools/decomp_notes_wave284_callback1_state_proof.md`. No names or seeds were changed.

## Selected bound

Callback `0x00c1eff0` subtracts `0x201` from the message and accepts an unsigned index through `9`. Raw dwords at `0x00c1f110` select index `1` (numeric message `0x202`) to target `0x00c1f037`.

The observed caller is `0x00bfa000`. The numeric value matches `WM_LBUTTONDOWN`, but this gate does not establish authoritative Win32 names or caller identity.

## Target state transition

At `0x00c1f037`, the target compares byte `0x0234f473` with zero:

- Zero guard: jump to `0x00c1f0fd` and take the common `LeaveCriticalSection` return path. The guard and flag `0x0234f471` remain unchanged.
- Nonzero guard: set flag `0x0234f471` to `1`, set guard `0x0234f473` to `0`, then call `LeaveCriticalSection` through IAT slot `0x00db80d0`.

The callback enters the critical section through IAT slot `0x00db80cc` before dispatch. The selected target does not read `wParam` or `lParam`.

## Completion gate

Build a strict i386 C model with `i686-w64-mingw32-gcc -std=c99 -Wall -Wextra -Werror` and run it under Wine on glifftop. Emulate the original PE in Unicorn with both critical-section IAT slots redirected to controlled stubs and a return sentinel.

Cover four cases: guard `0`/flag `0`, guard `0`/flag `1`, guard `1`/flag `0`, and guard `1`/flag `1`, with arbitrary `wParam`/`lParam`. Require exact input rows and row count, final guard/flag bytes, enter/leave stub counts, selected-target visitation, sentinel EIP, and final ESP equal to entry ESP plus `4`. Any mismatch fails the harness.

Other messages, dispatch-default, real critical-section internals, caller identity, and authoritative message names remain excluded. No binaries, OpenRow2 names, seeds, `bin/`, `vendor/`, or Ghidra project changes are included.
