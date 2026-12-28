# Wave 285 — bounded callback-1 numeric `0x201` state proof

## Result

Callback `0x00c1eff0` was reconstructed for numeric message `0x201`, record index `0`,
helper mode `1`, and global QPC-disable byte `0x252a404=0`. The compiled Windows i386
model matched original main-PE Unicorn emulation in all four cases. Exact input rows,
final last/state dwords, target/helper visitation, critical-section stub counts, zero
QPC/internal calls, sentinel EIP, and final ESP all matched.

This is a bounded QPC-disabled proof, not a reconstruction of the QPC-enabled path or
other callback messages.

## Input and dispatch evidence

- Observed caller: `0x00bfa000`; caller identity is not established by this proof.
- Callback: `0x00c1eff0`.
- The callback subtracts `0x201` and accepts an unsigned index through `9`.
- Raw dwords at `0x00c1f110` select index `0` (numeric message `0x201`) to target
  `0x00c1f01b`.
- The numeric value matches `WM_MOUSEMOVE`, but authoritative Win32 names and caller
  identity are not established.

The target pushes mode `1`, selects record index `0`, calls helper `0x00c194d0`, cleans
one argument, calls `LeaveCriticalSection` through IAT slot `0x00db80d0`, and returns.
The callback entered the critical section through IAT slot `0x00db80cc`.

## State transition

For record index `0`:

- `last` is dword `0x0234f46c`.
- Packed state dword `0x0234f470` contains `flag_a`, `flag_b`, `threshold`, and `guard`
  in bytes 0 through 3 respectively.

If `guard == mode == 1`, the helper returns without state writes. Otherwise, with
global byte `0x252a404=0`, it sets `flag_a=1`, computes signed delta `(0 - last)`, and
compares it with `400` (`0x190`). The `jge` branch skips the threshold write when delta
is at least `400`; otherwise it sets `threshold=1`. It then writes `last=0` and
`guard=1`, preserving `flag_b` and any threshold not set by the comparison.

Neither the target nor helper reads `wParam` or `lParam`. Final `EAX` is excluded because
the target does not explicitly define a return value and real API internals are outside
the proof.

## Differential method

The harness parses the PE header's actual image base (`0x00400000`) and maps all six
sections (`.text`, `.rdata`, `.data`, `.tls`, `.rsrc`, `.reloc`) at their preferred
virtual addresses. Critical-section and QPC IAT slots are redirected to single-`ret`
stubs on a separate executable page. A return sentinel stops each emulation, and final
ESP is checked as entry ESP plus four because the callback returns with a plain `ret`.

Every original case ended at `EIP=0x30000000` with `ESP=0x10018004`, one enter stub,
one leave stub, zero QPC stubs, and zero internal-helper calls. Original instruction
counts are 40, 60, 59, and 59 respectively. The compiled C model runs the same four
cases under Wine on glifftop.

Cases cover a matching-guard no-op, delta `-100` setting threshold, delta `400`
preserving threshold, and nonmatching `guard=2` with delta `401` preserving threshold
and `flag_b`.

## Reproduction

On glifftop, with the scratch Unicorn environment and existing PE:

```sh
i686-w64-mingw32-gcc -std=c99 -Wall -Wextra -Werror \
  /home/gliffy/.cache/zword-wave275/wave285_callback1_movemove_model.c \
  -o /home/gliffy/.cache/zword-wave275/wave285_callback1_movemove_model.exe

/home/gliffy/.cache/zword-wave275/audit-venv/bin/python \
  /home/gliffy/.cache/zword-wave275/wave285_callback1_movemove_diff.py \
  --pe /home/gliffy/.cache/zword-crosscheck-full/main-pe-full-disk.exe \
  --model-exe /home/gliffy/.cache/zword-wave275/wave285_callback1_movemove_model.exe \
  --output /home/gliffy/.cache/zword-wave275/wave285_callback1_movemove_diff.json
```

The complete machine-readable result is in `decomp/wave285_callback1_movemove_proof.json`.
The pre-implementation evidence gate is in `decomp/wave285_callback1_movemove_gate.json`.
No executable, PE, `bin/`, `vendor/`, OpenRow2 name, seed, or Ghidra project is committed.
