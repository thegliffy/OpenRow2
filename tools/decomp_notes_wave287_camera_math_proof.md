# Wave 287 — bounded clamped camera factor `0x008a9020`

Status: **PROOF_COMPLETED**. The machine-readable result is `decomp/wave287_camera_math_proof.json`. No OpenRow2 names or seeds were changed.

## Bound and controlled callee

The proof covers routine `0x008a9020` through `ret` at `0x008a9087`. ESI points to a camera-config struct and global `0x025292f8` supplies the camera struct pointer. The call to `0xbdd2a0` is replaced only in the emulated image by `mov eax,imm32`, providing a controlled signed 32-bit result without changing ESP. Callee internals and its recursive path are excluded.

## Reconstructed arithmetic

The routine divides the controlled integer by the double constant `1000.0` at `0x00e5c0d8`, adds float `[ESI+0x18]`, and stores the rounded float back to `[ESI+0x18]`. It then computes and stores a clamped factor to `[ESI+0x1c]` using camera fields `[camera+0x40]`, `[camera+0x3c]`, and `[camera+0x38]`.

The model uses x87 `long double` intermediates and float stores at the same rounding points:

```text
x = float32((long double)stub / 1000.0L + (long double)field18)
diff = (long double)x - (long double)camera40
ratio = clamp((long double)diff / (long double)camera3c, 0.0L, 1.0L)
factor = float32(ratio * (long double)camera38)
```

## Verification

The strict-i386 model was built on glifftop with:

```text
i686-w64-mingw32-gcc -std=c99 -Wall -Wextra -Werror -mfpmath=387
```

The differential harness emulates the original PE in Unicorn with the controlled call-site patch and a return sentinel. Ten cases cover clamp-high, interior, zero-difference, clamp-low, small positive interior, near-zero negative difference, divisor 1, negative multiplier, negative stub, and ratio exactly 1. The harness requires exact input rows, field18/field1c float bits, Python expected float32 results, sentinel EIP, final ESP equal to entry ESP plus 4, and final ECX equal to the field18 float bits.

The first run failed as expected because the compiled model was missing. After building the model, the fresh run returned:

```json
{"all_match": true, "cases": 10}
```

Zero/non-finite divisors and inputs, other camera routines, authoritative names, and x87 stack contents beyond the compared final memory/registers are excluded. No binaries, OpenRow2 names, seeds, `bin/`, `vendor/`, or Ghidra project changes are included.
