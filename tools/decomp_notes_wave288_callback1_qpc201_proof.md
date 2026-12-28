# Wave 288 — bounded callback-1 numeric `0x201` QPC-enabled proof

Status: **PROOF_COMPLETED**. The machine-readable result is `decomp/wave288_callback1_qpc201_proof.json`. No OpenRow2 names or seeds were changed.

## Bound and controlled calls

The proof covers callback `0x00c1eff0`, numeric message `0x201`, target `0x00c1f01b`, helper `0x00c194d0`, record index `0`, helper mode `1`, and global QPC-disable byte `0x252a404=1`. The target pushes mode `1`, clears ESI, calls the helper, cleans the argument, calls `LeaveCriticalSection`, and returns. Helper alternate rets are at `0x00c195ca` and `0x00c195d5`/`0x00c195da`; the callback final ret is at `0x00c1f036`.

QPC is called through IAT `0x00db8114` with a pointer to a local 64-bit result. The controlled stub dereferences that pointer, writes the case's QPC value, returns EAX=`1`, and uses `ret 4`. Baseline low/high dwords are `0x02346508`/`0x0234650c`; divisor low/high dwords are `0x023464f8`/`0x023464fc`. The original internal division helper `0x00cb2720` is emulated at call sites `0x00c19544` and `0x00c195b1`. Real API internals, other messages, helper mode 0, caller identity, and authoritative names are excluded.

## Reconstructed arithmetic and state

For guard != `1`, the model computes `numerator = signed64(QPC - baseline)` with explicit unsigned wrapping in C and `quotient = trunc_toward_zero(numerator / divisor)` using magnitude-based signed division. It then computes `delta = signed32(quotient_low - initial_last)`. If `delta < 400`, threshold becomes `1`; otherwise the initial threshold is preserved. Final `last` is `quotient_low`, `flag_a=1`, `flag_b` is preserved, and `guard=1`. Guard `1` is a no-op with zero QPC/internal calls and the initial last masked to 32 bits; other guards take two QPC and two internal-division calls.

The proof covers nonzero divisors and signed-32-bit quotients only. Zero divisors, INT64_MIN, division overflow, and larger quotients are excluded.

## Verification

The strict-i386 model was built on glifftop with:

```text
i686-w64-mingw32-gcc -std=c99 -Wall -Wextra -Werror
```

The differential harness emulates the original PE in Unicorn with controlled critical-section/QPC stubs, controlled baseline/divisor globals, the original internal division helper, and a return sentinel. Twelve cases cover the matching-guard no-op (including negative initial-last), delta 399/400 boundaries, negative numerator/divisor, 64-bit numerator/divisor paths, wrapped signed subtraction, and guard/flag/threshold preservation. The harness requires exact input rows, rejection of any nonempty malformed output row, row count, final last/state, target/helper visitation, helper ESI=0, one enter/leave pair, expected QPC/internal counts, sentinel EIP, and final ESP equal to entry ESP plus `4`.

A deterministic 50-case random probe returned zero mismatches. The fresh compiled/original/expected differential returned:

```json
{"all_match": true, "cases": 12}
```

No binaries, OpenRow2 names, seeds, `bin/`, `vendor/`, or Ghidra project changes are included.
