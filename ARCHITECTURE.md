# OpenRow2 — consolidated architecture map

Navigation document for the decompilation of the game's Linux i386 binary.
Every claim here traces to a wave note (`tools/decomp_notes_*.md`, 190+ files);
nothing here is guesswork — speculative statements carry a `(open)` marker.

## Big picture
One statically-linked i386 executable shipping its own C++ runtime (gcc 4.3.4
libstdc++, 62 raw `_Z` strings outside the analyzed string space — wave 238),
three vendor clones pinned at source tags (zlib `v1.2.3.4` — TWO full copies,
region A `0x04006f00–0x04012000` and region B `0x04525f00–0x04527200`, waves
231/233/244; libpng `libpng-1.6.16-signed`, 187 named functions; tinyxml), an
emulated Win32 layer (`eON_*`, 2,335 names — the binary was built on Windows
and routes "kernel32" calls through internal dispatch tables), XAudio2 (72
names) plus a DirectInput class family (`DirectInput{Gamepad,Keyboard,Mouse}
DeviceImp`, 88 names), an OpenAL SOFT-fork audio path, Double Fusion ad
middleware (live: `ads/dftm.dat`, `ads/dfts.dat`, `ads/engine_log.html` — wave
225), and a separate `bin/CrashReporter.i386` sharing NO code with the game
(toolchain divergence — wave 243).

## Asset & save pipeline (runtime-verified, waves 224–225)
- **VPFS archives** + `fs_*` dispatch wrappers (game's own VFS; 106+ parked
  pool entries confirmed as wrappers — wave 232/239).
- **Registry**: `EonRegistry.xml` under `~/.local/share/volition/saintsrow2`,
  with `vpfsdb` backup rotation observed live.
- **Saves**: `*.bbsave` — filename tail encodes wall-clock save time
  (`…092038` = 09:20:38); full write path demonstrated live on Xvfb via the
  pause-menu SAVE GAME.
- **File APIs**: `eON_DeleteFileW` does NOT match its Win32 name's semantics
  (runtime-observed mismatch, wave 225 — `(open)` naming pending).
- Game boots on `DISPLAY=:77` with llvmpipe software GL; runtime input is
  XTEST-only (no `_NET_ACTIVE_WINDOW`).

## Subsystems by call volume (PLT-signature map, refreshed wave 245)
| subsystem | callers | notes |
|---|---|---|
| alloc | 1,006 | game allocator layer over malloc/new |
| memory | 630 | |
| string | 414 | |
| threads | 381 | pthreads incl. cancel + named semaphores |
| render | 271 | top anchor `0x041a5dd0` (390 GL calls), `0x0419cb30` (214) |
| audio | 69 | OpenAL + SOFT extensions (`alBufferSubDataSOFT`) |
| fileio | 65 | stdio; `fopen64`-era |
| filesystem | 58 | raw fd + dirent |
| network | 40 | BSD sockets + gethostby* |
| inflate | 11 | both zlib copies' entry points (wave 244 applied return
  types + verbatim pinned-tag prototypes as entry comments) |

## Analysis boundaries (waves 270–277)
- **Linux ELF (`saintsrow2.i386`)**: the live naming board contains 9,221 scored
  functions. Wave 273 records the reproducible live inventory and seed-alias
  reconciliation; its scoreboard is 5,197 named / 4,024 auto-named.
- **Recovered main PE**: a separate image with preferred base `0x00400000`.
  Wave 270/271 evidence identifies the CRT entry at preferred address
  `0x00c9e22e`, the application-entry candidate at `0x00520ba0`, and the two
  Windows-dispatched window procedures. Wave 276 corrects the bounded entry graph:
  the CRT call site at `0x00c9e1c0` is not labeled as an edge from the entry stub,
  and the registration block is attributed only to the `0x00520ba0` disassembly
  range. Wave 277 adds raw-byte callback registration/dispatch evidence and exact
  import slots; exact input/message semantics remain unresolved. Wave 275 records
  a bounded partial baseline: 18,182 candidate starts, 37 named import-thunk rows,
  and 48 decompilation results; it is not a complete game-function census.
- **Middleware images**: `binkw32.dll`, `DfEngine.dll`, `X3DAudio1_4.dll`,
  `MSVCRT.dll`, `d3dx9_39.dll`, and `XactEngine3_2.dll` are separate PE images.
  Their entry-point identities do not contribute functions to the Linux board.
- **Shared loader evidence**: VPFS/registry/Win32-loader findings from wave 272
  remain compatibility-layer evidence, not a main-PE function inventory. The
  original Windows release has not yet been compared for build equivalence.

## Naming infrastructure & state
- **Board**: 5,197 / 9,221 named (56.4%) — verified against the resident MCP
  scoreboard and reproduced by `tools/wave273_inventory.py`.
- **Canonical ledger**: `seeds/functions.csv` (`entry,name`, CRLF) — survived
  the wave-244 persistence incident and drove the full recovery.
- **Gateway**: single-writer PyGhidra MCP server (moneta, `[REDACTED]`);
  persistence ONLY via `DomainFile.save(monitor)` — PyGhidra never auto-flushes
  and `Project.save()` is a no-op on non-versioned files (wave 244 incident:
  a container rebuild wiped ~2,950 RAM-only renames; `bulk_reseed` restored the
  board exactly).
- **Checker lanes**: queue 0, vtable align 0 proposals, PLT 18 anchors.
- **Mechanical naming exhausted**: dispatch/name-table (226–229), vendor source
  matching (230–233), source-graph closure (234–236, converged), feature joins
  and mangled lanes (237–239), bipartite call-set matching (241),
  cross-binary (243) — all dry. Remaining mass is per-function hand-read.

## Reconstructed input architecture (waves 298–301)

The verified composed path is:

```
Windows messages
        |
        v
Window procedure
        |
        v
Callback dispatcher
        |             |
        v             v
Keyboard records     Mouse records
        |             |
        +------+------+
               |
               v
Bounded window-message consumer
```

This is window-message processing after callback dispatch, not evidence of the
 game's gameplay input reader. The separate research frontier remains:

```
Input records -> gameplay consumer -> action mapper -> player controller
             -> movement and gameplay
```

Wave 301 verifies only a bounded keyboard down-record consumer at `0x00c11710`
against the original PE. It does not establish gameplay action mapping, a player
controller, live gameplay, or complete queue ownership/reset semantics. Helper
`0x00bf9f20` is integrated with a controlled `PostMessageW` adapter; helper
`0x00bf9f50` remains opaque.
