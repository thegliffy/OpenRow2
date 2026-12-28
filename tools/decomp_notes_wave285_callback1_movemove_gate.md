# Wave 285 — evidence gate for callback-1 numeric `0x201`

Status: **EVIDENCE_GATE_COMPLETED**. The compiled proof and machine-readable result are in `decomp/wave285_callback1_movemove_proof.json` and `tools/decomp_notes_wave285_callback1_movemove_proof.md`. No names or seeds were changed.

## Selected bound

Callback `0x00c1eff0` subtracts `0x201` and accepts an unsigned index through `9`. Raw
dwords at `0x00c1f110` select index `0` (numeric message `0x201`) to target `0x00c1f01b`.
The observed caller is `0x00bfa000`. The numeric value matches `WM_MOUSEMOVE`, but this
gate does not establish authoritative Win32 names or caller identity.

The target pushes helper mode `1`, selects record index `0` with `esi=0`, calls helper
`0x00c194d0`, cleans one argument, calls `LeaveCriticalSection` through IAT slot
`0x00db80d0`, and returns. The callback entered the critical section through IAT slot
`0x00db80cc` before dispatch.

## Bounded helper state transition

The proof is limited to global byte `0x252a404=0`, which skips
`QueryPerformanceCounter` (IAT `0x00db8114`) and direct internal call `0x00cb2720`.

For record index `0`, the relevant state is:

- `last`: dword `0x0234f46c`.
- Packed state dword `0x0234f470`: byte 0 `flag_a`, byte 1 `flag_b`, byte 2
  `threshold`, byte 3 `guard`.

If `guard == mode == 1`, the helper returns without state writes. Otherwise, with
`global=0`, it sets `flag_a=1`, subtracts `last` from zero, and signed-compares the
delta with `400` (`0x190`). The `jge` branch skips the threshold write when delta is
at least `400`; otherwise it sets `threshold=1`. It then writes `last=0` and
`guard=1`, preserving `flag_b` and any threshold not set by the comparison. Neither the target nor helper reads `wParam` or `lParam`.

Final `EAX` is excluded because the target does not explicitly define a return value
and real API internals are outside the proof.

## Completion gate

Build a strict i386 C model with `i686-w64-mingw32-gcc -std=c99 -Wall -Wextra -Werror`
and run it under Wine on glifftop. Emulate the original PE in Unicorn with controlled
critical-section/QPC stubs and a return sentinel.

Cover four cases: matching-guard no-op; `last=100` with delta `-100` setting
`threshold`; `last=-400` with delta `400` preserving `threshold`; and nonmatching
`guard=2`, `last=-401` with delta `401` preserving `threshold` and `flag_b`. Require exact
input rows and row count, final last/state dwords, target/helper visitation, one
enter/leave stub pair, zero QPC/internal calls, sentinel EIP, and final ESP equal to
entry ESP plus `4`. Any mismatch fails the harness.

QPC-enabled paths, other messages, real API internals, caller identity, and
authoritative names remain excluded. No binaries, OpenRow2 names, seeds, `bin/`,
`vendor/`, or Ghidra project changes are included.
