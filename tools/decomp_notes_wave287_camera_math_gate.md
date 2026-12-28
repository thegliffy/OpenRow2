# Wave 287 — evidence gate for bounded camera math `0x008a9020`

Status: **EVIDENCE_GATE_COMPLETED**. The compiled proof and machine-readable result are in `decomp/wave287_camera_math_proof.json` and `tools/decomp_notes_wave287_camera_math_proof.md`. No names or seeds were changed.

## Selected bound

Routine `0x008a9020` ends at `0x008a9087` with `ret`. It uses ESI as a camera-config struct pointer and loads the camera struct pointer from global `0x025292f8`. Its first callee, `0xbdd2a0`, is replaced only in the emulated image by `mov eax,imm32`, supplying a controlled signed 32-bit result without changing ESP. Callee internals and its recursive path are excluded.

## Bounded arithmetic

The routine converts the controlled integer to x87 floating point, divides by the double constant `1000.0` at `0x00e5c0d8`, adds float `[ESI+0x18]`, and stores the rounded float back to `[ESI+0x18]`. It then forms a bounded factor from camera fields `[camera+0x40]`, `[camera+0x3c]`, and `[camera+0x38]` and stores the result to `[ESI+0x1c]`.

The observed behavior is:

```text
x = float32((long double)stub / 1000.0L + (long double)field18)
diff = (long double)x - (long double)camera40
ratio = diff / (long double)camera3c
ratio = clamp(ratio, 0.0L, 1.0L)
factor = float32(ratio * (long double)camera38)
```

Ten cases cover clamp-high, interior, zero-difference, clamp-low, small positive interior, near-zero negative difference, divisor 1, negative multiplier, negative stub, and ratio exactly 1. Zero/non-finite divisors and inputs, other camera routines, authoritative names, and x87 stack contents beyond the compared final memory/registers are excluded.

## Completion gate

Build a strict i386 C model with `i686-w64-mingw32-gcc -std=c99 -Wall -Wextra -Werror -mfpmath=387` and run it under Wine on glifftop. Emulate the original routine in Unicorn with the controlled call-site patch and a return sentinel. Require exact input rows, field18/field1c float bits, Python expected float32 results, sentinel EIP, final ESP equal to entry ESP plus 4, and final ECX equal to the field18 float bits. Any mismatch fails the harness.

No OpenRow2 names, seeds, binaries, `bin/`, `vendor/`, or Ghidra project changes are included.
