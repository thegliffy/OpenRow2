# Wave 286 — evidence gate for internal timing division `0x00cb2720`

Status: **EVIDENCE_GATE_COMPLETED**. The compiled proof and machine-readable result are in `decomp/wave286_timing_division_proof.json` and `tools/decomp_notes_wave286_timing_division_proof.md`. No names or seeds were changed.

## Selected bound

Internal helper `0x00cb2720` is called by the QPC-enabled timing path at
`0x00c19544` and `0x00c195b1`. It implements signed 64-bit division with a stdcall
`ret 0x10`.

The four stack dwords are numerator low/high followed by divisor low/high. The quotient
is returned in `EDX:EAX` (high/low), and final ESP is entry ESP plus 20 bytes: four for
the return address and 16 for arguments.

## Bounded arithmetic

The helper counts negative inputs, negates 64-bit magnitudes as needed, and divides
unsigned magnitudes. With divisor high dword zero it uses high-first 32-bit `div`
instructions. With a nonzero divisor high dword it shifts numerator and divisor right
until the divisor fits 32 bits, divides, then multiplies the estimate by the original
divisor and decrements the estimate if the product exceeds the numerator. A negative
quotient is restored when exactly one input was negative.

This gate covers nonzero divisors only. Zero divisors, division overflow, INT64_MIN
edge cases, and 64-bit-divisor cases whose quotient does not fit 32 bits are excluded.

## Completion gate

Build a strict i386 C model with `i686-w64-mingw32-gcc -std=c99 -Wall -Wextra -Werror`
and run it under Wine on glifftop. Emulate the original helper in Unicorn with a return
sentinel and four argument dwords on the stack.

Cover six cases: positive/positive, negative/positive, positive/negative,
negative/negative, a 64-bit numerator with a 32-bit divisor, and a 64-bit divisor path
with quotient `1`. Require exact input rows and row count, quotient high/low dwords,
Python expected signed truncation-toward-zero results, sentinel EIP, and final ESP equal
to entry ESP plus `20`. Any mismatch fails the harness.

No camera mathematics or other game subsystem is claimed. No binaries, OpenRow2 names,
seeds, `bin/`, `vendor/`, or Ghidra project changes are included.
