# Wave 287 — evidence gate for bounded camera math `0x008a9020`

Status: **EVIDENCE_GATE_COMPLETED**. The compiled proof and machine-readable result are in `decomp/wave287_camera_math_proof.json` and `tools/decomp_notes_wave287_camera_math_proof.md`. No names or seeds were changed.

## Selected bound

Routine `0x008a9020` has alternate rets at `0x008a9087` and `0x008a90a3`, with final ret at `0x008a90b0`. It uses ESI as a camera-config struct pointer and loads the camera struct pointer from global `0x025292f8`. Its first callee, `0xbdd2a0`, is replaced only in the emulated image by `mov eax,imm32`, supplying a controlled signed 32-bit result without changing ESP. Callee internals and its recursive path are excluded.

## Bounded arithmetic and precision

The routine divides the controlled integer by the double constant `1000.0` at `0x00e5c0d8`, adds float `[ESI+0x18]`, and stores the rounded float back to `[ESI+0x18]`. It then selects a factor from camera fields `[camera+0x40]`, `[camera+0x3c]`, and `[camera+0x38]` and stores the result to `[ESI+0x1c]` on the appropriate return path.

The differential targets Unicorn's observed float32 rounding at each x87 arithmetic step; hardware 80-bit extended-precision behavior is not claimed. The reconstructed model is:

```text
quotient = float32(stub / 1000.0)  # int32 stub exact in binary64 before rounding
x = float32(quotient + field18)
diff = float32(x - camera40)
if camera3c < 0:
    factor = camera38
elif diff < 0:
    factor = float32((0.0 / camera3c) * camera38)  # signed zero
elif camera3c < diff:
    factor = camera38
else:
    factor = float32((diff / camera3c) * camera38)
```

Twenty-two cases cover clamp-high, interior, zero/negative differences including signed zero, negative divisors/multipliers/stubs, ratio exactly 1, the independent-review regression rows `999/-1` and `1001/-1`, large signed stubs, and precision-sensitive random rows. Zero/non-finite divisors, inputs, or intermediates, other camera routines, authoritative names, and x87 stack contents beyond the compared final memory/registers are excluded.

## Completion gate

Build a strict i386 C model with `i686-w64-mingw32-gcc -std=c99 -Wall -Wextra -Werror -mfpmath=387 -fno-fast-math` and run it under Wine on glifftop. Volatile float stores force the observed rounding points. Emulate the original routine in Unicorn with the controlled call-site patch and a return sentinel. Require exact input rows, field18/field1c float bits, Python expected float32 results, sentinel EIP, final ESP equal to entry ESP plus 4, and final ECX equal to the field18 float bits. Any mismatch fails the harness.

No OpenRow2 names, seeds, binaries, `bin/`, `vendor/`, or Ghidra project changes are included.
