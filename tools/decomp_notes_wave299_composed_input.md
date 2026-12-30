# Wave 299 composed input boundary

Fresh evidence: 2026-12-29 on glifftop.

## Scope

The composed adapter starts at the original dispatcher entry `0x00bfa000` and
uses the existing callback table `0x02346d18`, callback count `0x0252a420`,
keyboard/callback-1 modules, and bounded window-consumer module. It covers valid
callback counts 0–2, table order, persistent keyboard/callback-1/consumer state,
and the observed post-dispatcher consumer path. It does not change authoritative
names, seeds, camera scope, timing scope, the original PE, or any compiled
executable.

The fixture contains 33 sequences and 144 events: the existing 120 dispatcher
events, 21 consumer cases, and three targeted keyboard/mouse-plus-consumer cases.
Each event receives a fresh controlled-stub address while the emulator and canonical
state remain alive for the whole sequence. The shared `GetAsyncKeyState` import is
controlled from the current event; opaque helpers `0x00bf9f50` and `0x00bf9f20`
remain stubs, not reconstructed internals.

## Fresh differential

`decomp/wave299_composed_input_proof.json` has SHA-256
`025c44f5bb4ff9509e563fc677be6b9f409d7c9baa73bae03dbd04209d1fbce4`.
The fixture `tools/wave299_composed_input_cases.json` has SHA-256
`c0d72329c58bc6928925f0b1acb8e2d92976dd2f8ebc10d8ade957627225560d`.
The fresh glifftop run reported 144 cases, `all_match: true`, and zero mismatches.
Every row compared 43 numeric fields and 583 bytes of combined persistent state;
the original harness also required the return sentinel and balanced final stack
pointer. The local and glifftop proof hashes matched after the final regression.

The reusable C library has four passing CTest targets, including
`composed_input_unit`. The complete `python3 tools/run_regression.py` run reported
13/13 remote suites, 12/12 local checks, and `failed: 0`.

## Integration assessment

The composed callback implementation is ready for the bounded integration domain
covered by this differential: valid callback tables, the existing keyboard and
callback-1 state machines, and the bounded consumer path. It is not evidence of a
complete game-input subsystem, real Windows API internals, opaque helper internals,
caller identity, or live gameplay. Those remain outside this wave's proof.

## Boot bound

A fresh 20-second Wine launch of the original PE on glifftop exited 5 with an
unhandled `c0000005` exception. No live boot or gameplay baseline is established.
The text log is `decomp/wave299_boot_attempt.log` with SHA-256
`d13856df5c89b2af361e42998ef1569f7428f8227b0658fa38d0c301b562a005`; the structured
bound is `decomp/wave299_boot_bound.json`.

## Independent review

A fresh read-only one-shot review using the default Coyote profile returned
`passed: true` with empty `security_concerns` and `logic_errors`. Its
non-blocking suggestions were to make the invalid-dispatch consumer contract
explicit, remove unused Python imports/constants, consider narrowing the consumer
flag domain, and document the consumer call-cap versus count asymmetry. No
behavioural change was made for those suggestions; the proven scope is unchanged.

## Publication boundary

Only text sources, fixtures, proof JSON, notes, logs, and README updates are
published locally. Generated headers and compiled executables remain in scratch on
glifftop. No `*.exe`, `bin/`, `vendor/`, Ghidra project, seed file, or names batch
file is included in this change.

## Wave 300 integration update (2026-12-29)

The reusable composed path now executes the reconstructed `0x00bf9f20` wrapper
through a host-supplied `PostMessageW` adapter. The original Wave 299 harness no
longer patches that helper to `ret`; it installs a controlled `PostMessageW`
stub and records the helper global, stub result, four argument slots, and call
count as seven appended numeric fields. The original 43 fields and 583-byte
combined persistent state are unchanged. The fresh differential retained all
33 sequences and 144 events and reported `all_match: true`, zero mismatches.
Wave 298 likewise retains its original 20 fields with seven appended helper
fields and passes all 21 cases. Native CTest coverage is now 5/5. These results
still do not establish gameplay input consumption, real Windows API behavior,
helper `0x00bf9f50` internals, caller identity, or a live game baseline.
