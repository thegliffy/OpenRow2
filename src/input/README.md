# Reusable input-state module

`input_state.h`, `input_state.c`, and `keyboard.c` are reusable reconstruction
code, separate from the Wave 291 experimental driver in
`tools/wave291_callback0_persistent_model.c`. The driver is compiled against
this module rather than maintaining a second behavioural implementation.
`input_state.c` owns canonical serialization and the shared little-endian
`input_state_put32` writer used for both counters and records. The callback entry guard is honored:
`guard == 0` returns without dispatch, API calls, helper calls, or state writes.

The bounded keyboard paths cover messages `0x100`, `0x101`, `0x104`, and `0x105`.
State serialization used by the differential is:

1. down counter (4 bytes, little endian)
2. up counter (4 bytes, little endian)
3. guard (1 byte)
4. 32 down records (256 bytes)
5. 32 up records (256 bytes)
6. unrelated sentinel bytes (16 bytes)

Each 8-byte record is written as a 32-bit key value at offset 0 and a one-byte
flag at offset 4. Bytes 5–7 are preserved. Counters use the old value as the
record index and wrap from 31 to 0. The supported counter domain is 0–31;
out-of-range counters and complete source-level array bounds are not proven.

## Callback-1 reconstruction

`callback1.h` and `callback1.c` provide the reusable callback-1 state, event,
result, processing, and serialization API. Its canonical state is a 24-byte
record area, a 4-byte scalar, and 16 unrelated bytes (44 bytes total). On an
unguarded record, a QPC-enabled helper with a zero divisor magnitude returns
`result.invalid = 1`, leaves state unchanged, and reports no QPC or
critical-section stub calls. Guarded records retain their guard no-op behavior;
zero-divisor events are outside the bounded differential domain. The Wave 296 JSON
fixture in `tools/wave296_callback1_persistent_cases.json` is the shared source
for the Python differential and generated C model table. The experimental
driver remains in `tools/wave296_callback1_persistent_model.c`.

## Bounded dispatcher adapter

`input_dispatch.h` and `input_dispatch.c` model only the observed two-entry
callback loop at `0x00bfa000`: counts 0–2, table-order preservation, and
forwarding of the three message arguments through the existing keyboard and
callback-1 modules. Counts above two, invalid callback values, and duplicate
entries are rejected through `result.invalid`. The table and count constants
are recorded as `0x02346d18` and `0x0252a420`. The trailing window-procedure
path and downstream consumer are covered separately by the bounded consumer
module and the composed adapter below; full subsystem integration is not claimed.

Build the reusable library and run its tests independently:

```sh
cmake -S src/input -B <scratch-build-dir>
cmake --build <scratch-build-dir>
ctest --test-dir <scratch-build-dir> --output-on-failure
```

Generated headers and executables used for verification are written to scratch;
no generated header is committed to the repository.

## Bounded window consumer

`window_consumer.h` and `window_consumer.c` model the observed post-dispatcher
path at `0x00bfa000` with callback count zero. The reusable adapter remains a
separate module; the consumer model alone does not claim full keyboard/mouse-plus-
consumer integration. Controlled stubs cover `ImmIsUIMessageW`,
`DefWindowProcA`, `SetFocus`, `GetAsyncKeyState`, the extra thunk, and the
opaque helpers at `0x00bf9f50` and `0x00bf9f20`. The 21-case spec covers IME
early return, default fallback, special flags, focus/helper ordering, async
sign handling, and explicit return values. Every case also checks the return
sentinel and balanced final stack pointer.

## Composed keyboard/mouse-plus-consumer adapter

`composed_input.h` and `composed_input.c` compose the existing dispatcher and
window-consumer modules while preserving keyboard, callback-1, and consumer
state across each sequence. The Wave 299 fixture contains 33 sequences and 144
events: the original 120 dispatcher events, 21 consumer cases, and three targeted
keyboard/mouse-plus-consumer cases. Each event uses a fresh controlled-stub
address, and the original and compiled models both check the return sentinel,
balanced stack pointer, 43 numeric fields, and 583 bytes of combined state.
The fresh glifftop result is `all_match: true`, `cases: 144`, `mismatches: 0`;
see `decomp/wave299_composed_input_proof.json` with SHA-256
`025c44f5bb4ff9509e563fc677be6b9f409d7c9baa73bae03dbd04209d1fbce4`.
Generated headers and executables remain in scratch; no generated header or
binary is committed.

## Fresh verification

On 2026-12-28, glifftop reported `all_match: true` for 34 callback-1 persistent
cases, 120 composed dispatcher cases across nine sequences, and 21 window
consumer cases. On 2026-12-29, Wave 299 reported 144/144 matching composed
cases across 33 sequences. The full `python3 tools/run_regression.py` run
reported 13/13 differential suites, 12/12 local checks, and `failed: 0`;
CTest reported 4/4 input tests passing. The published proofs are
`decomp/wave296_callback1_persistent_proof.json` with SHA-256
`92390610e21be7a3a92e027f52c6476acaafab6dddf009809acdbb327cbf0f78`,
`decomp/wave296_callback1_dispatch_proof.json` with SHA-256
`8315dd3b379fda3ed9b5074c01590edce4a713df33578d36d4a408d8e0dc37d6`,
`decomp/wave298_window_consumer_proof.json` with SHA-256
`bfb86c7bdfc703bf358bef0cef954810fe6d2c9418a1621a322299ba6cd6c6b4`, and
`decomp/wave299_composed_input_proof.json` with SHA-256
`025c44f5bb4ff9509e563fc677be6b9f409d7c9baa73bae03dbd04209d1fbce4`.
A fresh 20-second Wine launch attempt exited 5 with an unhandled `c0000005`
exception; no live boot or gameplay baseline is claimed. The boot bound and log
hash are recorded in `decomp/wave299_boot_bound.json` and
`decomp/wave299_boot_attempt.log`.
