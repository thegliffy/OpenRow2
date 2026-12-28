# Wave 276 — bounded main-PE entry graph (corrected)

Documentation/evidence only. No binaries, `bin/`, `vendor/`, Ghidra project, OpenRow2
names, or seeds are committed.

## Sources and mapping

- Disk PE: `/home/gliffy/.cache/zword-crosscheck-full/main-pe-full-disk.exe`
  SHA-256 `a30f44419b81284b049120648730528da18ca10fe57e39c910c2061856cf69b0`,
  size `0xb93000`.
- Runtime mapped dump: `/home/gliffy/.cache/zword-crosscheck-full/dump-main-pe-full.bin`
  SHA-256 `963781dced3df2a860eea2603648c2fdf1d373ee9144e8e213f4bda16d7e5e98`,
  mapping base `0x00400000`, size `0x3159000`.
- PE image base is `0x00400000`; entry RVA is `0x0089e22e`, giving preferred
  entry address `0x00c9e22e`.
- Runtime dump offset is `runtime_VA - 0x00400000`. Disk PE raw offsets are not
  interchangeable with runtime offsets for virtual-only `.data` bytes.

## Verified control flow

1. The entry stub at `0x00c9e22e` calls `0x00cb4ad9` and jumps to `0x00c9e04e`
   at `0x00c9e233`.
2. A CRT disassembly range contains a direct call at `0x00c9e1c0` to
   `0x00520ba0`, with arguments including `0x00400000` pushed immediately before
   the call. The containing routine is not proven, and this call site is **not**
   labeled as an edge from the entry stub at `0x00c9e22e`. Exact `WinMain`/`main`
   symbol identity remains unconfirmed.
3. The application disassembly range beginning at `0x00520ba0` contains a
   registration block at `0x0520ff4`–`0x00521063`: it loads `0x00c10cd0` into
   `esi`, writes through table base `0x02346d18` indexed by the count at
   `0x0252a420`, and increments the count. Exact function extent is not
   independently proven.
4. The main window procedure at `0x00bfa000` contains an indirect call loop:
   it loads a pointer from the table at `0x02346d18`, pushes arguments, executes
   `call *%ecx` at `0x00bfa029`, and uses the dword at `0x0252a420` as its bound.
5. Direct bytes from the mapped dump verify count `2` at `0x0252a420` and table
   entries `0x00c10cd0` at `0x02346d18` and `0x00c1eff0` at `0x02346d1c`.
   Their RVAs are `0x00810cd0` and `0x0081eff0`.

The second callback's registration instruction sequence was not traced in this
bounded pass; only its runtime table pointer is verified.

## Window procedures

The earlier runtime registration evidence for `0x00bf9f70` and `0x00bfa000`
remains the identity basis. This pass adds disassembly evidence only: the main
procedure has stdcall-shaped `ret 0x10` paths and indirect dispatch; the IME
procedure has message comparisons and helper calls. Exact source-level symbol
names remain unconfirmed.

## Boundaries

This is not a complete execution graph, a proof of routine boundaries, or a
repeatable runtime baseline. It does not establish the original Windows build
equivalence, recover data types, reconstruct input flow, or produce a compiled/
behaviourally compared subsystem.

Machine-readable evidence: `decomp/wave276_entry_graph.json`.
Deterministic mapped-dump verification: scratch `wave276-mapped-verification.txt`.
