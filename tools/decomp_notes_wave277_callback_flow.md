# Wave 277 — bounded callback/message-flow evidence

Documentation/evidence only. No OpenRow2 names, seeds, binaries, `bin/`, `vendor/`, or
Ghidra project changed. This is not a compiled or behaviourally compared subsystem.

## Sources and address mapping

The recovered main PE is `/home/gliffy/.cache/zword-crosscheck-full/main-pe-full-disk.exe`
(SHA-256 `a30f44419b81284b049120648730528da18ca10fe57e39c910c2061856cf69b0`).
The mapped dump is `dump-main-pe-full.bin` (SHA-256
`963781dced3df2a860eea2603648c2fdf1d373ee9144e8e213f4bda16d7e5e98`).
Image base is `0x00400000`.

For a preferred virtual address `A`, the import RVA is `A - 0x00400000`. Thus
objdump's import RVA `0x009b82d0` corresponds to preferred IAT slot `0x00db82d0`.
Runtime dump offset is `runtime_VA - 0x00400000`.

## Runtime callback table

Direct mapped-dump verification (`wave276-mapped-verification.txt`) gives count `2`
at `0x0252a420` and table base `0x02346d18`:

- index 0: `0x00c10cd0` (RVA `0x00810cd0`)
- index 1: `0x00c1eff0` (RVA `0x0081eff0`)

## Registration paths

1. **Callback `0x00c10cd0`, helper `0x00c10e80`.** If byte `0x0252a54e` is zero,
   the helper calls `0x00c10eb0`. It then reads the count at `0x0252a420`, writes
   `0x00c10cd0` to `0x02346d18(count*4)`, increments/stores the count, and sets
   `0x0252a54e` to 1.
2. **Callback `0x00c1eff0`, helper `0x00c1f140`.** It pushes critical-section
   object `0x0234f9e0` and calls preferred IAT slot `0x00db80d4`, which the import
   table identifies as `InitializeCriticalSection` (RVA `0x009b80d4`). It then
   writes `0x00c1eff0` into the same table/count and sets `0x0252a5d5` to 1.

Both registration paths are present in the raw disassembly. The second path was
not traced in the earlier wave 276 pass; wave 277 now supplies that missing evidence.

## Dispatch paths

### Callback `0x00c10cd0`

The entry checks byte `0x0252a54e` and returns immediately when it is zero. The
nonzero path reads stack dwords, derives a byte, subtracts 7 from another stack
value, requires an unsigned value at most `0xfe`, indexes the byte table at
`0x00c10d78`, and jumps through the dword table at `0x00c10d68`.

Raw table bytes at `0x00c10d68` decode to four targets:

`0x00c10d61`, `0x00c10d0d`, `0x00c10d2f`, `0x00c10d2d`.

Verified calls include a conditional `GetAsyncKeyState` through preferred slot
`0x00db82d0` (import RVA `0x009b82d0`) at `0x00c10d17` with argument `0xa5`, and
an internal call to `0x00c10b10` at `0x00c10d25`. Exact message numbers, key
 meanings, and stack-field roles remain unresolved.

### Callback `0x00c1eff0`

The entry calls `EnterCriticalSection` through preferred slot `0x00db80cc`
(import RVA `0x009b80cc`) with `0x0234f9e0`. It reads a stack dword at `0x8(%ebp)`,
subtracts `0x201`, requires an unsigned value at most 9, and jumps through the
raw dword table at `0x00c1f110`.

The ten targets are:

`0x00c1f01b`, `0x00c1f037`, `0x00c1f0fd`, `0x00c1f062`, `0x00c1f081`,
`0x00c1f0fd`, `0x00c1f0a8`, `0x00c1f0c7`, `0x00c1f0fd`, `0x00c1f0ee`.

Verified internal calls to `0x00c194d0` occur at `0x00c1f01f`, `0x00c1f069`, and
`0x00c1f0af`; `LeaveCriticalSection` is called through `0x00db80d0`. One target
sign-extends the high 16 bits of the stack dword at `0xc(%ebp)` and adds it to
dword `0x0234f460`. Exact Win32 message IDs and state meanings are not assigned.

## Internal callees and other imports

`0x00c10b10` branches on `dl`, reads a stack byte, writes 8-byte-stride records at
`0x02348a80` or `0x02348980`, and updates counters `0x00252a574`/`0x0252a57c`.
`0x00c194d0` uses `esi`-indexed 8-byte records at `0x0234f473`, calls through
`0x00db8114` when global `0x252a404` is nonzero, and calls `0x00cb2720`.
These bodies support state-record/timing helper observations, not source-level
input semantics.

Additional verified import slots in the inspected bodies include `ClientToScreen`,
`SetCursorPos`, `LoadCursorW`, `SetCursor`, `GetCursorPos`, `GetWindowRect`,
`GetClientRect`, `ClipCursor`, and `QueryPerformanceCounter`. Their exact preferred
addresses and RVAs are listed in `decomp/wave277_callback_flow.json`.

## Boundaries

This is bounded static evidence only. It does not provide a repeatable runtime
trace, original Windows build comparison, complete type recovery, or behavioural
test. Jump-table data was decoded from raw bytes rather than objdump's linear
disassembly of data. The callbacks are in the recovered main PE, but this pass
does not classify every internal helper as game-owned versus middleware.

Machine-readable evidence: `decomp/wave277_callback_flow.json`.
Raw evidence is retained in scratch as `wave277-callback1.txt`,
`wave277-callback2.txt`, `wave277-callee1.txt`, `wave277-callee2.txt`,
`wave277-imports.txt`, and `wave277-tables.txt`.
