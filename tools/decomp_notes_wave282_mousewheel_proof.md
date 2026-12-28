# Wave 282: bounded WM_MOUSEWHEEL compiled proof

## Result

The callback-1 `WM_MOUSEWHEEL` path was reconstructed, compiled as a Windows i386
executable, and behaviourally compared with the original main PE under Unicorn.
All eight cases matched the accumulator, exact input rows, target-path flag,
critical-section stub counts, sentinel EIP, and final ESP. Each saved case also
records the original instruction count and mapped PE sections. This is a bounded
proof for message `0x020a`, not a reconstruction of the other callback message
paths.

## Input and dispatch evidence

- Caller: `0x00bfa000`; callback: `0x00c1eff0`.
- The caller pushes `lParam`, `wParam`, and `message` in that order before the
  indirect call. At callback entry the stack arguments are therefore `message`,
  `wParam`, and `lParam` at `esp+4`, `esp+8`, and `esp+0xc`.
- The callback subtracts `0x201` from `message` and accepts values through
  `0x20a`. Index 9 selects the target at `0x00c1f0ee`, so the bounded message is
  `WM_MOUSEWHEEL` (`0x020a`).
- The target reads `wParam` at `ebp+0xc`, shifts it right by 16, sign-extends
  the resulting low 16 bits, and adds the result to the dword at `0x0234f460`.
- `lParam` is not used by this bounded target.
- The entry and exit critical-section calls use IAT slots `0x00db80cc` and
  `0x00db80d0`; `objdump -p` identifies them as `EnterCriticalSection` and
  `LeaveCriticalSection`.

Microsoft's Win32 documentation defines `WM_MOUSEWHEEL` as `0x020a` and describes
the high-order word of `wParam` as the wheel rotation distance:
https://learn.microsoft.com/en-us/windows/win32/inputdev/wm-mousewheel

## Differential method

The harness parses the PE header's actual image base (`0x00400000`) and maps all
six sections (`.text`, `.rdata`, `.data`, `.tls`, `.rsrc`, `.reloc`) at their
preferred virtual addresses. The two critical-section IAT slots are redirected
to single-`ret` stubs on a separate executable page. A return sentinel stops
each emulation, and the final ESP is checked as entry ESP plus four because the
callback uses a plain `ret`; the caller separately cleans its three arguments.
The compiled C model runs the same eight cases under Wine on glifftop.

The proof does not claim full register/memory equivalence or exact control-flow
traces outside this instrumented path. The original trace is bounded to 24
instructions with one target visit and one enter/leave stub per case.

Cases cover zero delta, ignored low `wParam` bits, positive deltas, the maximum
positive 16-bit delta, negative deltas, and 32-bit accumulator wraparound.

## Reproduction

On glifftop, with the scratch Unicorn environment and existing PE:

```sh
/home/gliffy/.cache/zword-wave275/audit-venv/bin/python \
  /home/gliffy/.cache/zword-wave275/wave282_mousewheel_diff.py \
  --pe /home/gliffy/.cache/zword-crosscheck-full/main-pe-full-disk.exe \
  --model-exe /home/gliffy/.cache/zword-wave275/wave282_mousewheel_model.exe
```

The model is compiled with:

```sh
i686-w64-mingw32-gcc -std=c99 -Wall -Wextra -Werror \
  wave282_mousewheel_model.c -o wave282_mousewheel_model.exe
```

The complete machine-readable result is in
`decomp/wave282_mousewheel_proof.json`. No executable, PE, `bin/`, `vendor/`, or
Ghidra project is committed.
