# Wave 287 — bounded camera factor `0x008a9020`

Status: **PROOF_COMPLETED**. The machine-readable result is `decomp/wave287_camera_math_proof.json`. No OpenRow2 names or seeds were changed.

## Bound and controlled callee

The proof covers routine `0x008a9020` through final ret `0x008a90b0`, including alternate rets at `0x008a9087` and `0x008a90a3`. ESI points to a camera-config struct and global `0x025292f8` supplies the camera struct pointer. The call to `0xbdd2a0` is replaced only in the emulated image by `mov eax,imm32`, providing a controlled signed 32-bit result without changing ESP. Callee internals and its recursive path are excluded.

## Reconstructed arithmetic and precision

The routine divides the controlled integer by the double constant `1000.0` at `0x00e5c0d8`, adds float `[ESI+0x18]`, and stores the rounded float back to `[ESI+0x18]`. It then selects and stores a factor to `[ESI+0x1c]` using camera fields `[camera+0x40]`, `[camera+0x3c]`, and `[camera+0x38]`.

The differential targets Unicorn's observed float32 rounding at each x87 arithmetic step; hardware 80-bit extended-precision behavior is not claimed. The model and Python oracle use these rounding points:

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

## Verification

The strict-i386 model was built on glifftop with:

```text
i686-w64-mingw32-gcc -std=c99 -Wall -Wextra -Werror -mfpmath=387 -fno-fast-math
```

Volatile float stores force the observed rounding points. The differential harness emulates the original PE in Unicorn with the controlled call-site patch and a return sentinel. Twenty-two cases cover clamp-high, interior, zero/negative differences including signed zero, negative divisors/multipliers/stubs, ratio exactly 1, the independent-review regression rows `999/-1` and `1001/-1`, large signed stubs, and precision-sensitive random rows. The harness requires exact input rows, field18/field1c float bits, Python expected float32 results, sentinel EIP, final ESP equal to entry ESP plus 4, and final ECX equal to the field18 float bits.

An additional deterministic 50-case random probe of the reconstructed float32-step model returned zero mismatches. The fresh compiled/original/expected differential returned:

```json
{"all_match": true, "cases": 22}
```

Zero/non-finite divisors, inputs, or intermediates, other camera routines, authoritative names, hardware 80-bit x87 claims, and x87 stack contents beyond the compared final memory/registers are excluded. No binaries, OpenRow2 names, seeds, `bin/`, `vendor/`, or Ghidra project changes are included.
