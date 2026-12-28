# Wave 284 — bounded callback-1 numeric `0x202` state proof

## Result

Callback `0x00c1eff0` was reconstructed for numeric message `0x202`, compiled as a
Windows i386 executable, and behaviourally compared with the original main PE under
Unicorn. All four cases matched the exact input rows, expected and compiled guard/flag
bytes, selected-target visitation, critical-section stub counts, sentinel EIP, and final
ESP. Each case also records the original instruction count and mapped PE sections.

This is a bounded proof for numeric message `0x202`, not a reconstruction of the other
callback message paths.

## Input and dispatch evidence

- Observed caller: `0x00bfa000`; caller identity is not established by this proof.
- Callback: `0x00c1eff0`.
- The callback subtracts `0x201` from `message` and accepts an unsigned index through `9`.
- Raw dwords at `0x00c1f110` select index `1` (numeric message `0x202`) to target
  `0x00c1f037`.
- The numeric value matches `WM_LBUTTONDOWN`, but this proof does not establish
  authoritative Win32 names or caller identity.

## State transition

At `0x00c1f037`, the target compares guard byte `0x0234f473` with zero:

- Zero guard: the guard and flag `0x0234f471` remain unchanged, and the common
  `LeaveCriticalSection` return path is taken.
- Nonzero guard: flag `0x0234f471` is set to `1`, guard `0x0234f473` is set to `0`,
  and `LeaveCriticalSection` is called through IAT slot `0x00db80d0`.

The callback enters the critical section through IAT slot `0x00db80cc` before dispatch.
The selected target does not read `wParam` or `lParam`.

## Differential method

The harness parses the PE header's actual image base (`0x00400000`) and maps all six
sections (`.text`, `.rdata`, `.data`, `.tls`, `.rsrc`, `.reloc`) at their preferred
virtual addresses. The two critical-section IAT slots are redirected to single-`ret`
stubs on a separate executable page. A return sentinel stops each emulation, and the
final ESP is checked as entry ESP plus four because the callback returns with a plain
`ret`; the caller separately cleans its three arguments.

Every original case ended at `EIP=0x30000000` with `ESP=0x10018004`, one enter stub,
one leave stub, and the selected target visited. The compiled C model runs the same
four cases under Wine on glifftop.

Cases cover zero guard with flag `0` and `1`, and nonzero guard with flag `0` and `1`,
using arbitrary `wParam`/`lParam` values. Original instruction counts are 22, 22, 24,
and 24 respectively.

## Reproduction

On glifftop, with the scratch Unicorn environment and existing PE:

```sh
i686-w64-mingw32-gcc -std=c99 -Wall -Wextra -Werror \
  /home/gliffy/.cache/zword-wave275/wave284_callback1_state_model.c \
  -o /home/gliffy/.cache/zword-wave275/wave284_callback1_state_model.exe

/home/gliffy/.cache/zword-wave275/audit-venv/bin/python \
  /home/gliffy/.cache/zword-wave275/wave284_callback1_state_diff.py \
  --pe /home/gliffy/.cache/zword-crosscheck-full/main-pe-full-disk.exe \
  --model-exe /home/gliffy/.cache/zword-wave275/wave284_callback1_state_model.exe \
  --output /home/gliffy/.cache/zword-wave275/wave284_callback1_state_diff.json
```

The complete machine-readable result is in `decomp/wave284_callback1_state_proof.json`.
The pre-implementation evidence gate is in `decomp/wave284_callback1_state_gate.json`.
No executable, PE, `bin/`, `vendor/`, OpenRow2 name, seed, or Ghidra project is committed.
