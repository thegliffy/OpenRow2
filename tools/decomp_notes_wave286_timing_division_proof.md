# Wave 286 — bounded internal signed 64-bit timing division `0x00cb2720`

## Result

Internal helper `0x00cb2720` was reconstructed for six nonzero signed 64-bit
numerator/divisor cases. A strict i386 C model matched original main-PE Unicorn
emulation in all six cases. Exact input rows and row count, quotient high/low dwords,
Python expected signed truncation-toward-zero results, sentinel EIP `0x30000000`, and
final ESP `0x10018014` all matched.

This is a bounded game-timing arithmetic proof, not a reconstruction of camera
mathematics or of zero-divisor/overflow behavior.

## Calling convention and arithmetic

The helper receives four stack dwords: numerator low/high followed by divisor low/high.
It returns the quotient in `EDX:EAX` (high/low) and cleans 16 argument bytes with
`stdcall ret 0x10`. With the return sentinel and arguments on the stack, final ESP is
entry ESP plus 20 bytes: `0x10018014`.

The helper counts negative inputs, negates 64-bit magnitudes as needed, and divides
unsigned magnitudes. With divisor high dword zero it uses high-first 32-bit `div`
instructions. With a nonzero divisor high dword it shifts numerator and divisor right
until the divisor fits 32 bits, divides, then multiplies the estimate by the original
divisor and decrements the estimate if the product exceeds the numerator. A negative
quotient is restored when exactly one input was negative.

The compiled model uses an overflow-safe magnitude calculation and unsigned quotient
negation. It does not claim zero divisors, division overflow, INT64_MIN edge cases, or
64-bit-divisor cases whose quotient does not fit 32 bits.

## Differential cases

1. `1000 / 10 = 100` — 27 original instructions.
2. `-1000 / 10 = -100` — 37 original instructions.
3. `1000 / -10 = -100` — 37 original instructions.
4. `-1000 / -10 = 100` — 41 original instructions.
5. `4294967296 / 16 = 268435456` — 64-bit numerator, 27 original instructions.
6. `4294967296 / 4294967296 = 1` — 64-bit-divisor path, 43 original instructions.

The proof was built test-first: the initial run failed because the compiled model was
missing; each added case first failed on row count or behavioral mismatch. After the
six cases passed, the hardcoded model was refactored into magnitude-based signed
division and the full six-case differential was rerun successfully.

## Reproduction

On glifftop, with the scratch Unicorn environment and existing PE:

```sh
i686-w64-mingw32-gcc -std=c99 -Wall -Wextra -Werror \
  /home/gliffy/.cache/zword-wave286/wave286_timing_division_model.c \
  -o /home/gliffy/.cache/zword-wave286/wave286_timing_division_model.exe

/home/gliffy/.cache/zword-wave275/audit-venv/bin/python \
  /home/gliffy/.cache/zword-wave286/wave286_timing_division_diff.py \
  --pe /home/gliffy/.cache/zword-crosscheck-full/main-pe-full-disk.exe \
  --model-exe /home/gliffy/.cache/zword-wave286/wave286_timing_division_model.exe \
  --output /home/gliffy/.cache/zword-wave286/wave286_timing_division_diff.json
```

The complete machine-readable result is in `decomp/wave286_timing_division_proof.json`.
The pre-implementation evidence gate is in `decomp/wave286_timing_division_gate.json`.
No executable, PE, `bin/`, `vendor/`, OpenRow2 name, seed, or Ghidra project is committed.
