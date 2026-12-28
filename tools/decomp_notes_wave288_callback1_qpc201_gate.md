# Wave 288 — evidence gate for callback-1 numeric `0x201` QPC-enabled path

Status: **EVIDENCE_GATE_COMPLETED**. The compiled proof and machine-readable result are in `decomp/wave288_callback1_qpc201_proof.json` and `tools/decomp_notes_wave288_callback1_qpc201_proof.md`. No names or seeds were changed.

## Selected bound

Callback `0x00c1eff0` dispatches numeric message `0x201` to target `0x00c1f01b`. The target pushes helper mode `1`, clears ESI for record index `0`, calls helper `0x00c194d0`, cleans the mode argument, calls `LeaveCriticalSection`, and returns. The helper's alternate rets are at `0x00c195ca` and `0x00c195d5`/`0x00c195da`; the callback final ret is at `0x00c1f036`.

This proof is limited to global byte `0x252a404=1`, which enables the QPC path. The original internal division helper `0x00cb2720` is emulated. QPC, baseline, and divisor values are controlled per case; real API internals, other messages, helper mode 0, caller identity, and authoritative names are excluded.

## Bounded helper state transition

The helper compares mode with the record guard at `0x0234f473+ESI*8`. If `guard == mode`, it returns without state writes. Otherwise, the QPC-enabled path reads a controlled 64-bit QPC result through IAT `0x00db8114`, subtracts the controlled baseline at `0x02346508`/`0x0234650c`, and divides by the controlled divisor at `0x023464f8`/`0x023464fc` using the original internal helper at `0x00c19544` and `0x00c195b1`.

For quotient low `q`, the helper computes `delta = signed32(q - initial_last)`. If `delta < 400`, it writes `threshold=1`; otherwise it preserves the initial threshold. The QPC-enabled final path writes `last=q`, `flag_a=1`, preserves `flag_b`, and writes `guard=mode` (`1`). Guard `1` is a no-op with zero QPC/internal calls and the initial last masked to 32 bits; other guards take two QPC and two internal-division calls.

The proof covers nonzero divisors and signed-32-bit quotients only. Zero divisors, INT64_MIN, division overflow, and larger quotients are excluded.

## Completion gate

Build a strict i386 C model with `i686-w64-mingw32-gcc -std=c99 -Wall -Wextra -Werror` and run it under Wine on glifftop. Emulate the original PE in Unicorn with controlled critical-section/QPC stubs, controlled baseline/divisor globals, the original internal division helper, and a return sentinel. Require exact input rows, rejection of any nonempty malformed output row, row count, final last/state, target/helper visitation, helper ESI=0, one enter/leave pair, expected QPC/internal counts, sentinel EIP, and final ESP equal to entry ESP plus `4`. Any mismatch fails the harness.

Twelve cases cover the matching-guard no-op (including negative initial-last), delta 399/400 boundaries, negative numerator/divisor, 64-bit numerator/divisor paths, wrapped signed subtraction, and guard/flag/threshold preservation. A deterministic 50-case random probe also returned zero mismatches.

No OpenRow2 names, seeds, binaries, `bin/`, `vendor/`, or Ghidra project changes are included.
