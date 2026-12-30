# Waves 296–303 — input-consumer integration boundary investigation

## Fresh static evidence

A direct glifftop `objdump` of the existing main PE confirmed the window
procedure at `0x00bfa000`:

- reads the callback count at `0x0252a420`;
- uses `0x02346d18` as the callback pointer table and advances by four bytes;
- pushes three arguments and performs `call *%ecx` at `0x00bfa029`;
- cleans the three arguments with `add $0xc,%esp` at `0x00bfa02e`.

The registration paths at `0x00c10e80` and `0x00c1f140` write callback-0 and
callback-1 pointers into that same table and increment the count. The saved
Waves 277–281 notes describe the same two-entry registry and separate keyboard
and mouse/timing state layouts.

## Callback-1 closeout — fresh 2026-12-28 evidence

The corrected callback-1 reference, reusable C module, declarative fixtures,
and compiled model were rerun on glifftop. The focused Python tests passed
11/11, and the persistent differential reported `all_match: true` for 34 cases.
The original-PE `0x202` test command also exited 0 after ESP initialization.

The fresh proof is preserved at
`decomp/wave296_callback1_persistent_proof.json`; its SHA-256 is
`92390610e21be7a3a92e027f52c6476acaafab6dddf009809acdbb327cbf0f78`.
The fixture SHA-256 is
`2d3bb6f810a0db7fba66bb6f9e487e9a069ad2534728d97a56fa26e582ca3abf`.
Both hashes matched the glifftop scratch copies.

`python3 tools/run_regression.py` then reported 12/12 differential suites,
11/11 local checks, and `failed: 0`. CTest reported 3/3 input tests passing.

## Smallest coherent boundary

The actual consumer is the window-message dispatcher at `0x00bfa000`, not a
new standalone input API. The reusable keyboard module remains behind that
callback-0 boundary, preserving its global guard, counters, and record
arrays. Mouse/timing callback-1 state and its critical-section behavior are
now reconstructed only within the bounded Wave 296 differential scope.

The reusable adapter in `src/input/input_dispatch.[ch]` owns a bounded
zero/one/two-entry registry and forwards the three message arguments in table
order. It does not infer source-level C++ types, authoritative Win32 names,
caller identity beyond the observed window procedure, complete array bounds,
or the trailing dispatcher path.

A fresh composed original-dispatcher differential now runs each sequence in
one persistent Unicorn instance and compares every event's inputs, callback
results, and complete combined state against the compiled model. The Wave 297
run on glifftop covered nine sequences and 120 cases with `all_match: true` and
zero mismatches. The proof is preserved at
`decomp/wave296_callback1_dispatch_proof.json` with SHA-256
`8315dd3b379fda3ed9b5074c01590edce4a713df33578d36d4a408d8e0dc37d6`; its
fixture SHA-256 is
`a00b45591e3d5fc8a5c569245d71d7391cf0c15eba33efc6931aef8008a19c8d`.
The bounded composed adapter is therefore verified, but no downstream-consumer
test has been run, so full integrated-subsystem readiness remains **not ready**.
The earlier Raven verdict (`proc_a3ae16af0562`, `HOLD`,
`integration_readiness: not_ready`) still applies to that broader claim.

## Review status and follow-up

Read-only static scans found no hardcoded secrets, shell injection, eval/exec,
unsafe deserialization, or SQL-formatting findings. The first independent
read-only review rejected the change for zero-divisor undefined behavior and
stale README claims. Those issues were corrected: C and Python now return an
explicit invalid result with unchanged state and zero stub calls for a zero
divisor magnitude, and the adapter rejects over-count, invalid-callback, and
duplicate-entry configurations. The root README now reports 12 suites and
336/336 cases and states that the changes are uncommitted.

The final regression run after these fixes reported 12/12 differential suites,
11/11 local checks, and `failed: 0`; the structural regression tests passed 13/13.
The second independent read-only review identified a guarded-helper contract
ambiguity and the generated-header location. The README now limits the
invalid-result contract to unguarded records, guarded no-op behavior has a
dedicated test, and the generated header was removed from `tools/`; local
generation now writes it to scratch and the model emits 34 rows. The composed
Wave 297 suite was added to the same runner with fresh source copies, header
generation, strict compilation, and a spec-driven 120-case differential.

Independent review `deleg_3373598f` found clean-remote dependency omissions,
unchecked unused callback-order slots, and missing C callback bounds checks.
Those findings were addressed by copying all persistent harness/fixture
dependencies, initializing both expected order slots, validating generator
callback lists, and rejecting malformed counts/values in the C driver. Focused
composed tests now pass 3/3, generator validation tests pass 3/3, a newly
created clean remote scratch run passed 120/120, and malformed C inputs exited
safely with status 2.

The independent reviews identified validation bypasses in
`--output-spec`, acceptance of boolean callbacks, permissive hexadecimal row
parsing, missing non-spec input comparisons, and stale regression documentation.
Those issues were addressed by validating the complete spec before any output,
rejecting booleans and non-hex forms, comparing inputs in both harness modes,
and updating the README. Focused dispatch-generator tests pass 9/9, shared parser
tests pass 10/10, composed tests pass 5/5, and the final full regression passed
12/12 suites with 11/11 local checks and `failed: 0`. A later independent pass
verdict is not claimed here. No repository commit, push, PR, merge, or deployment
was performed as part of that earlier review.

## Wave 298 consumer proof and boot bound — fresh 2026-12-28 evidence

The post-dispatcher consumer harness and declarative spec were run on glifftop
against the original PE and a strict MinGW/Wine C model. The fresh result was
`cases: 21`, `all_match: true`, `mismatches: 0`; every case checked all 20
numeric fields, two flag bytes, the return sentinel, and the balanced final
stack pointer. The proof is `decomp/wave298_window_consumer_proof.json` with
SHA-256 `bfb86c7bdfc703bf358bef0cef954810fe6d2c9418a1621a322299ba6cd6c6b4`;
the fixture SHA-256 is
`68e5efdfd80243ecd41f71ad02e85c4c65b183865b77d74504b38695687498de`.
Local and glifftop hashes matched after the final full regression.

The exact disassembly was used to correct two branch readings before the final
run: message `0x6` sends low-word `wParam` values 1 and 2 through the focus
path, while message `0x112` returns zero only for `wParam == 0xf140` and uses
the default fallback otherwise. The model and tests cover both guards.

The consumer proof starts at the real dispatcher entry `0x00bfa000` with
callback count zero. It verifies the bounded post-dispatcher consumer path,
not a full keyboard/mouse-plus-consumer integration. The full subsystem
readiness verdict remains **HOLD/not_ready** until a caller-evidenced composed
input path exists.

A separate 20-second Wine launch of the original PE on glifftop exited 5 with
an unhandled `c0000005` exception. The text log is preserved as
`decomp/wave298_boot_attempt.log` with SHA-256
`d13856df5c89b2af361e42998ef1569f7428f8227b0658fa38d0c301b562a005`.
This is a failed boot bound, not a live gameplay baseline.

The final complete regression reported 12/12 suites, 11/11 local checks, CTest
3/3, and `failed: 0`. The shared PE parser now requires a complete PE32 optional
header, aligned raw/RVA mappings, and image-base-plus-RVA bounds; every
original-PE harness read uses the SHA-256-verified reader. No authoritative names,
seeds, camera/timing scope, original PE, or compiled executables were changed.

## Boundaries

No authoritative names, seeds, camera/timing scope, original PE, or compiled
executables were changed. Original-PE analysis and fresh differentials remain
on glifftop; only text sources, harnesses, proof JSON, notes, and README updates
are published locally.
