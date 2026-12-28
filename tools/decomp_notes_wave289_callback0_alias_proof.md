# Wave 289 — bounded callback-0 numeric `0x104`/`0x105` alias proof

Status: **PROOF_COMPLETED**. The machine-readable result is `decomp/wave289_callback0_alias_proof.json`. No OpenRow2 names or seeds were changed.

## Dispatch evidence

Callback `0x00c10cd0` uses byte table `0x00c10d78` with index `message - 7`. Entry `253` for message `0x104` contains byte `1`, selecting jump-table dword `1` at `0x00c10d6c`, target `0x00c10d0d`. Entry `254` for message `0x105` contains byte `2`, selecting target `0x00c10d2f`. These are the same down/up paths as `0x100`/`0x101`.

The raw jump table at `0x00c10d68` contains `0x00c10d61`, `0x00c10d0d`, `0x00c10d2f`, and `0x00c10d2d`. The harness independently asserts these dwords and the byte entries for `0x100`, `0x101`, `0x104`, and `0x105`, plus excluded default entries for `0x00c`, `0x00d`, `0x010`, and `0x011`.

Dispatch-default messages, other messages, caller identity, real key-state API internals, and authoritative names are excluded.

## Reconstructed paths

The down path derives `key = ((lParam >> 16) & 0xff) + (0x80 if ((lParam >> 16) & 0x100) else 0)`. Derived key `0x1d` calls the controlled key-state stub through IAT `0x00db82d0`; a negative result returns without a helper call. Otherwise helper `0x00c10b10` writes `key & 0xff` and byte `1`, updates down counter `0x0252a574`, and wraps `31 -> 0`. Down records use base `0x02348a80` and stride `8`.

The up path updates up counter `0x0252a57c` and records at `0x02348980` with stride `8`, without helper or key-state calls. The selected initial record dword/byte is zeroed in each case so early-return behavior is deterministic.

## Verification

The strict-i386 model was built on glifftop with:

```text
i686-w64-mingw32-gcc -std=c99 -Wall -Wextra -Werror
```

The differential harness maps the original PE in Unicorn, redirects the key-state IAT slot to a controlled stdcall stub, and stops at a return sentinel. Twelve cases cover both aliases, negative key-state early return, ordinary and adjusted keys, counter wrap, zero/extended keys, and up-path updates. The harness requires raw dispatch assertions, exact input rows, final counter/record dword/record byte, exact target/helper/key-state counts, sentinel EIP, and final ESP equal to entry ESP plus `4`.

A deterministic 50-case random probe returned zero mismatches. The fresh compiled/original/expected differential returned:

```json
{"all_match": true, "cases": 12}
```

No binaries, OpenRow2 names, seeds, `bin/`, `vendor/`, or Ghidra project changes are included.
