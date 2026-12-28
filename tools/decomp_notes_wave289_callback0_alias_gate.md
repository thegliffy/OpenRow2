# Wave 289 — evidence gate for callback-0 numeric `0x104`/`0x105` aliases

Status: **EVIDENCE_GATE_COMPLETED**. The compiled proof and machine-readable result are in `decomp/wave289_callback0_alias_proof.json` and `tools/decomp_notes_wave289_callback0_alias_proof.md`. No names or seeds were changed.

## Selected bound

Callback `0x00c10cd0` dispatches numeric messages `0x104` and `0x105` through its existing 255-entry byte table at `0x00c10d78`. The index is `message - 7`; entry `253` contains byte `1` and selects jump-table dword `1` at `0x00c10d6c`, target `0x00c10d0d`. Entry `254` contains byte `2` and selects dword `2`, target `0x00c10d2f`. These are the same down/up targets as `0x100`/`0x101`.

The raw jump table at `0x00c10d68` contains dwords `0x00c10d61`, `0x00c10d0d`, `0x00c10d2f`, and `0x00c10d2d`. The harness asserts these dwords and the byte entries for `0x100`, `0x101`, `0x104`, and `0x105`, plus the excluded default entries for `0x00c`, `0x00d`, `0x010`, and `0x011`.

Dispatch-default messages, other messages, caller identity, real key-state API internals, and authoritative names are excluded.

## Bounded state transitions

The down path derives `key = ((lParam >> 16) & 0xff) + (0x80 if ((lParam >> 16) & 0x100) else 0)`. Derived key `0x1d` calls the controlled key-state stub through IAT `0x00db82d0`; a negative result returns without a helper call. Otherwise the helper writes `key & 0xff` and byte `1`, updates down counter `0x0252a574`, and wraps `31 -> 0`. Down records use base `0x02348a80` and stride `8`.

The up path updates up counter `0x0252a57c` and records at `0x02348980` with stride `8`, without helper or key-state calls. The selected initial record dword/byte is zeroed in each case so early-return behavior is deterministic.

## Completion gate

Build a strict i386 C model with `i686-w64-mingw32-gcc -std=c99 -Wall -Wextra -Werror` and run it under Wine on glifftop. Emulate the original PE in Unicorn with a controlled stdcall key-state stub and a return sentinel. Require raw dispatch assertions, exact input rows, final counter/record dword/record byte, exact target/helper/key-state counts, sentinel EIP, and final ESP equal to entry ESP plus `4`. Any mismatch fails the harness.

Twelve cases cover both aliases, negative key-state early return, ordinary and adjusted keys, counter wrap, zero/extended keys, and up-path updates. A deterministic 50-case random probe returned zero mismatches.

No OpenRow2 names, seeds, binaries, `bin/`, `vendor/`, or Ghidra project changes are included.
