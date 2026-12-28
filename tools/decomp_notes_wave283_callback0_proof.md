# Wave 283: bounded callback-0 keyboard-path compiled proof

## Result

Callback 0 at `0x00c10cd0` was reconstructed for numeric messages `0x100` and
`0x101`, compiled as a Windows i386 executable, and behaviourally compared with
the original main PE under Unicorn. All eleven cases matched the selected
counter, record dword, record byte, helper count, key-state count, target flag,
return sentinel, and final stack pointer.

This is a bounded proof, not a reconstruction of every callback message or of
the caller.

## Input and dispatch evidence

- Callback entry: `0x00c10cd0`.
- At callback entry, the bounded stack arguments are `message`, `wParam`, and
  `lParam` at `esp+4`, `esp+8`, and `esp+0xc`.
- The callback reads `lParam`, derives a key from its high word, and conditionally
  adds `0x80` when bit `0x100` of `lParam >> 16` is set.
- It then uses the message to select a 255-entry byte dispatch table. The bounded
  targets are `0x00c10d0d` for `0x100` and `0x00c10d2f` for `0x101`.
- The numeric values match `WM_KEYDOWN` and `WM_KEYUP`, but this proof does not
  establish caller identity or authoritative Win32 message names.

## Key-down path (`0x100`)

- Derived key `0x1d` calls through IAT slot `0x00db82d0`.
- The stub models `GetAsyncKeyState` as `mov ax, imm16 ; ret 4`, preserving the
  i386 stdcall stack cleanup required by this call site.
- A negative `ax` returns through the default path without calling the helper.
- Other derived keys go directly to the helper path.
- The helper at `0x00c10b10` writes the low key byte as a dword and writes byte
  `1`, updates the counter at `0x0252a574`, and wraps `31` to `0`.
- Records use base `0x02348a80` and stride `8`.

## Key-up path (`0x101`)

- The direct target at `0x00c10d2f` updates counter `0x0252a57c` and records at
  `0x02348980` with stride `8`.
- It does not call the helper or the key-state API, including when the derived
  key is `0x1d` or the stub would be negative.
- Counter wrap is `31 -> 0`.

## Differential method

The original PE is mapped section-by-section at preferred virtual addresses.
The key-state IAT slot is redirected to a controlled stdcall stub on a separate
executable page. A return sentinel stops each emulation; the harness also
asserts that the final stack pointer is balanced. The compiled C model runs the
same eleven cases under Wine on glifftop.

Cases cover ordinary key-down updates, the negative key-state early return,
keys with and without the conditional `0x80` adjustment, counter wrap, zero key,
and direct key-up updates without helper/API calls.

## Reproduction

On glifftop, with the scratch Unicorn environment and existing PE:

```sh
cd /home/gliffy/.cache/zword-wave275
/home/gliffy/.cache/zword-wave275/audit-venv/bin/python \
  wave283_callback0_diff.py \
  --pe /home/gliffy/.cache/zword-crosscheck-full/main-pe-full-disk.exe \
  --model-exe /home/gliffy/.cache/zword-wave275/wave283_callback0_model.exe \
  --output /home/gliffy/.cache/zword-wave275/wave283_callback0_diff.json
```

Compile the model with:

```sh
i686-w64-mingw32-gcc -std=c99 -Wall -Wextra -Werror \
  wave283_callback0_model.c -o wave283_callback0_model.exe
```

The complete machine-readable result is in
`decomp/wave283_callback0_proof.json`. No executable, PE, `bin/`, `vendor/`, or
Ghidra project is committed.
