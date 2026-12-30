# OpenRow2

Decompilation of the **Saints Row 2** PC executable — continuation of the original [KairiFey/OpenRow2](https://github.com/KairiFey/OpenRow2) hub (which was a README-only placeholder; this repo is where the work happens).

**Working binary:** the Steam **Linux** build's engine binary, `saintsrow2.i386` (32-bit ELF, stripped, 9,221 functions). It turned out to be better terrain than the Windows `SR2.exe`: the binary leaks its own structure through assert strings, and its data archives parse cleanly.

## What the binary revealed

- The engine is **eON** — Volition's cross-platform engine (`Exit_eON`, `eON_FileSystem::*`, dev paths like `/home/peterm/Development/Projects/eon2-sr2/...` baked into asserts).
- The PC port is not native: it's a full **Win32 emulation layer** (gdi32, registry, threads, winsock, XAudio2-on-OpenAL) with a **D3D9-on-OpenGL shim** whose vtables follow the documented D3D9 method order — plus a HLSL→GLSL translator (`D3DBytecodeToGLSLText`).
- **VPFS is a writable overlay filesystem** with its own on-disk database (`vpfsdb`), not an archive: `VPFS_Open`, `VPFS_ArchiveRead`, `VPFS_FindInVirtualFilesystem`, `VPFS_CreateFolder`, `WriteDatabase`.
- **zstream** (Volition's own name, from debug strings) is a zlib 1.2.3.4 wrapper. VPFS does not call it. The archive directory and the file bodies are AES blocks (`decomp/vpfs_zstream_note.txt`).
- All 18 VPP package indexes parse (53,969 asset names) via a Python port of gibbed's reader. Entry bytes start after the aligned extension pool.

### Recent analysis waves

- **Wave 271:** zword cross-check of the recovered PE images, including CRT entry points, the CRT-called `WinMain`/`main` candidate, both window procedures, and related input callbacks. See [`decomp/wave271_pe_zword_crosscheck.json`](decomp/wave271_pe_zword_crosscheck.json) and [`tools/decomp_notes_wave271_pe_zword_crosscheck.md`](tools/decomp_notes_wave271_pe_zword_crosscheck.md).
- **Wave 272:** exact ELF string/disassembly evidence for VPFS setup, registry handling, and `GetModuleHandleA`/`LoadLibraryExA` wrappers, plus the VPFS header layout and unresolved 16-byte regions. See [`decomp/wave272_vpfs_loader_evidence.json`](decomp/wave272_vpfs_loader_evidence.json) and [`tools/decomp_notes_wave272_vpfs_loader_evidence.md`](tools/decomp_notes_wave272_vpfs_loader_evidence.md).
- **Wave 273:** reproducible Linux live-inventory reconciliation: 9,221 unique entries, 5,197 named / 4,024 auto-named, 9,244 seed rows with 23 alias rows preserved, and 776/776 recovery-manifest member checks across 132 recovered files. See [`decomp/wave273_inventory_summary.json`](decomp/wave273_inventory_summary.json) and [`tools/decomp_notes_wave273_inventory_reconciliation.md`](tools/decomp_notes_wave273_inventory_reconciliation.md).
- **Wave 274:** analysis boundaries for the Linux ELF, recovered main PE, middleware images, and shared loader evidence. See [`ARCHITECTURE.md`](ARCHITECTURE.md).
- **Wave 275:** bounded independent main-PE baseline: 18,182 discovered candidate starts, 37 named import-thunk rows, and 48 decompilation results with 18,134 pending. Partial discovery is explicit; this is not a verified game-function census. See [`decomp/wave275_main_pe_baseline.json`](decomp/wave275_main_pe_baseline.json) and [`tools/decomp_notes_wave275_main_pe_baseline.md`](tools/decomp_notes_wave275_main_pe_baseline.md).
- **Wave 276:** corrected bounded entry graph and mapped-dump callback baseline; the CRT call site and registration ownership are explicitly distinguished from unproven routine boundaries. See [`decomp/wave276_entry_graph.json`](decomp/wave276_entry_graph.json) and [`tools/decomp_notes_wave276_entry_graph.md`](tools/decomp_notes_wave276_entry_graph.md).
- **Wave 277:** bounded raw-byte callback registration and message/input dispatch map, including exact import slots and jump-table targets; input semantics and a compiled reconstruction remain open. See [`decomp/wave277_callback_flow.json`](decomp/wave277_callback_flow.json) and [`tools/decomp_notes_wave277_callback_flow.md`](tools/decomp_notes_wave277_callback_flow.md).
- **Wave 282:** bounded callback-1 `WM_MOUSEWHEEL` reconstruction with verified caller stack roles, message ID, dispatch target, and critical-section boundaries. A compiled i386 C model matched original main-PE Unicorn emulation in 8/8 cases; other message paths and critical-section internals remain excluded. See [`decomp/wave282_mousewheel_proof.json`](decomp/wave282_mousewheel_proof.json) and [`tools/decomp_notes_wave282_mousewheel_proof.md`](tools/decomp_notes_wave282_mousewheel_proof.md).
- **Wave 283:** bounded callback-0 numeric `0x100`/`0x101` reconstruction with key derivation, helper/direct record paths, counter wrap, and a controlled stdcall key-state stub. A compiled i386 C model matched original main-PE Unicorn emulation in 11/11 cases; dispatch-default, `0x104`/`0x105`, caller identity, and real API internals remain excluded. See [`decomp/wave283_callback0_proof.json`](decomp/wave283_callback0_proof.json) and [`tools/decomp_notes_wave283_callback0_proof.md`](tools/decomp_notes_wave283_callback0_proof.md).
- **Wave 284:** bounded callback-1 numeric `0x202` state reconstruction covering zero/nonzero guard and flag combinations, with controlled critical-section stubs. A compiled i386 C model matched original main-PE Unicorn emulation in 4/4 cases; other messages, caller identity, authoritative names, and real critical-section internals remain excluded. See [`decomp/wave284_callback1_state_proof.json`](decomp/wave284_callback1_state_proof.json) and [`tools/decomp_notes_wave284_callback1_state_proof.md`](tools/decomp_notes_wave284_callback1_state_proof.md).
- **Wave 285:** bounded callback-1 numeric `0x201` QPC-disabled timing-helper reconstruction with matching-guard no-op, last reset, threshold comparison, and flag preservation. A compiled i386 C model matched original main-PE Unicorn emulation in 4/4 cases; QPC-enabled paths, other messages, caller identity, authoritative names, real API internals, and final EAX remain excluded. See [`decomp/wave285_callback1_movemove_proof.json`](decomp/wave285_callback1_movemove_proof.json) and [`tools/decomp_notes_wave285_callback1_movemove_proof.md`](tools/decomp_notes_wave285_callback1_movemove_proof.md).
- **Wave 286:** bounded internal signed 64-bit timing-division reconstruction for helper `0x00cb2720`, covering sign combinations, a 64-bit numerator, and a 64-bit-divisor path. A compiled i386 C model matched original main-PE Unicorn emulation in 6/6 cases; zero divisors, overflow, INT64_MIN, wider 64-bit-divisor quotients, and camera mathematics remain excluded. See [`decomp/wave286_timing_division_proof.json`](decomp/wave286_timing_division_proof.json) and [`tools/decomp_notes_wave286_timing_division_proof.md`](tools/decomp_notes_wave286_timing_division_proof.md).
- **Wave 287:** bounded camera-factor reconstruction for routine `0x008a9020` through final ret `0x008a90b0` with a controlled callee result, covering all branch paths, signed zero, negative divisors, large signed stubs, and precision-sensitive rows. A compiled strict-i386 C model and Python oracle matched original main-PE Unicorn emulation in 22/22 cases using its observed float32 x87 arithmetic path; callee internals, non-finite cases, hardware 80-bit x87 claims, other camera routines, and authoritative names remain excluded. See [`decomp/wave287_camera_math_proof.json`](decomp/wave287_camera_math_proof.json) and [`tools/decomp_notes_wave287_camera_math_proof.md`](tools/decomp_notes_wave287_camera_math_proof.md).
- **Wave 288:** bounded callback-1 numeric `0x201` QPC-enabled timing-helper reconstruction with controlled QPC/baseline/divisor values and the original internal division helper, covering matching-guard no-op (including negative initial-last), delta 399/400 boundaries, signed quotients, negative divisors, guard/flag preservation, 64-bit numerator/divisor paths, and wrapped signed subtraction. A compiled i386 C model matched original main-PE Unicorn emulation in 12/12 cases; a deterministic 50-case random probe had zero mismatches. Other messages, real API internals, caller identity, and authoritative names remain excluded. See [`decomp/wave288_callback1_qpc201_proof.json`](decomp/wave288_callback1_qpc201_proof.json) and [`tools/decomp_notes_wave288_callback1_qpc201_proof.md`](tools/decomp_notes_wave288_callback1_qpc201_proof.md).
- **Wave 289:** bounded callback-0 numeric `0x104`/`0x105` alias reconstruction with independently asserted raw jump/byte tables, covering down/up aliases, negative key-state early return, key derivation, counter wrap, zero/extended keys, and up-path updates. A compiled i386 C model matched original main-PE Unicorn emulation in 12/12 cases; a deterministic 50-case random probe had zero mismatches. Dispatch-default messages, other messages, caller identity, real key-state API internals, and authoritative names remain excluded. See [`decomp/wave289_callback0_alias_proof.json`](decomp/wave289_callback0_alias_proof.json) and [`tools/decomp_notes_wave289_callback0_alias_proof.md`](tools/decomp_notes_wave289_callback0_alias_proof.md).
- **Wave 290:** documentation-only camera precision-scope revalidation and naming-park decision. Fresh wave 287 differential passed 22/22 and the deterministic precision probe passed 50 cases with zero mismatches; hardware 80-bit x87 behavior remains excluded. Naming remains parked for 4,024 unnamed functions pending assert/source/runtime evidence and project-checker acceptance. See [`decomp/wave290_camera_naming_scope.json`](decomp/wave290_camera_naming_scope.json) and [`tools/decomp_notes_wave290_camera_naming_scope.md`](tools/decomp_notes_wave290_camera_naming_scope.md).
- **eON initialization diagnosis (saved artifacts, 2026-12-29):** read-only glifftop analysis of the saved CPU-topology failure and `binkw32` mapping correlation. The target `0x03580000` correlates with `.rdata` at RVA `0x20000`; no fresh live mapping or VirtualAlloc/DLL-override probe was performed. The 12-test repository regression passed. See [`decomp/eon_initialization_verification.json`](decomp/eon_initialization_verification.json), [`decomp/eon_initialization_binkw32_proof.json`](decomp/eon_initialization_binkw32_proof.json), and [`tools/decomp_notes_eon_initialization_diagnosis.md`](tools/decomp_notes_eon_initialization_diagnosis.md).

- **Waves 291, 296, 297, 298, 299, 300, 301, and 302:** persistent-state callback-0, callback-1, composed-dispatcher, post-dispatcher window-consumer, composed keyboard/mouse-plus-consumer, bounded PostMessageW helper, keyboard down-record consumer, and deterministic long composed-input proofs with reusable `src/input` modules, shared JSON fixtures, and one-command regression automation. Fresh full regression is 16/16 suites green; Wave 302 has two sequences and 2,048/2,048 matching events with zero mismatches. The standalone `openrow-input-lab` replay also passes eight deterministic events without the original game image. See [`decomp/wave302_long_sequence_proof.json`](decomp/wave302_long_sequence_proof.json), [`decomp/wave301_keyboard_consumer_proof.json`](decomp/wave301_keyboard_consumer_proof.json), [`decomp/mutation_coverage.json`](decomp/mutation_coverage.json), and `tools/decomp_notes_remaining_research_priorities.md`.

These waves change no OpenRow2 names or seeds, and the checker queue remains empty. Their compiled executables and original PE remain on glifftop; only text sources and evidence are published locally.

### Wave 291–299 dashboard (2026-12-29)

- Linux ELF named functions: **5,197 / 9,221** (unchanged)
- Main PE candidate starts: **18,182** (unchanged; not a validated function census)
- Compiled differential models: **16** (eight legacy suites plus the newer persistent, dispatch, window, composed, helper, keyboard-consumer, and long-replay drivers)
- Fresh differential cases: **2,538 / 2,538** (79 legacy + 82 callback-0 persistent + 34 callback-1 persistent + 120 composed + 21 window consumer + 144 composed input + 3 helper + 7 keyboard consumer + 2,048 long replay)
- Shared PE/test infrastructure and regression runner: **implemented; full run green (16/16 suites, 20/20 local checks, CTest 5/5, six mutations killed)**
- Integrated reconstructed input subsystem: **bounded composed keyboard/mouse dispatcher and consumer plus the standalone input lab; gameplay input consumption, action mapping, and the main game loop remain outside the proven domain**
- Repeatable live gameplay baseline: **not established; a fresh 20-second Wine launch attempt on glifftop exited 5 with an unhandled `c0000005` exception, so no boot/gameplay claim is made**
- Independent review: **see the final Wave 299 verification notes for the fresh read-only verdict**
- Input-consumer boundary: **bounded two-callback adapter, zero-callback consumer path, and composed keyboard/mouse-plus-consumer path covered by fresh original-PE differentials; opaque helper internals and full subsystem behavior remain excluded** — see `tools/decomp_notes_wave296_integration_boundary.md` and `tools/decomp_notes_wave299_composed_input.md`

## Scoreboard

**5,197 / 9,221 functions carry a project name (56.4%).** A name is kept when that function references a matching assert signature, a single source file, or a D3D9 vtable slot locked by those signatures. Module prefixes name the file, not the function. Message-style strings do not replace a signature name. Convention `thunk_*` names (graph-unique wrapper pairing, wave 248) are real names but count as auto-named by scoreboard design.

### Current status (parked at wave 253, 2026-10-27)

**PARKED by decision:** descriptive (analyst-chosen) naming was proposed at the wave-251
decision point and declined — every name on the board stays traceable to body/source/
assert/runtime/game-table evidence. All mechanical lanes are closed: vendor joins (zlib ×2,
libpng, tinyxml, gcc/libstdc++, pinned GLEW), source-graph closure (converged wave 236),
bipartite call-set matching (wave 241), dispatch/name-tables (waves 226–229), import
lookup (wave 229), wrapper pairing (waves 248–250, 21 `thunk_*` names), RTTI/`_Z` (wave
238), CrashReporter cross-binary (wave 243). ~4,024 unnamed functions remain — game/eon2
code over dynamic libc with no remaining name source. Infrastructure ready for any future
evidence: MCP server (`set_return_type`, `bulk_reseed`, persisted `DomainFile.save`), gdb
probe harness (`tools/gdb_probe247.py`), full-DB body corpus (`agent/w233_bodies.jsonl`),
197 wave notes in `tools/`.

**Wave 252 close (this parking spot):** the wave-205 backlog (GetCapture /
SetMessageExtraInfo / InSendMessage / GetMessagePos, accelerator trio,
DialogBoxParamW, Ellipse, mixer/waveOut) is CLOSED — 10 game-name-table
permutation renames applied through MCP (board-neutral: every contested slot's
checker name displaced onto the displaced name's own pool slot, chain closed,
4 descriptive variants retired in favor of canonical names); seeds updated
1:1; board unchanged 5,197 / 9,221 (`tools/decomp_notes_wave252_w205_backlog_close.md`).

| Wave | Method | Applied | New functions |
|---|---|---|---|
| 260 | documented-API signature application: 484 board entries (name-table lane), return types applied via DTM (int/uint/void/void*/etc) + documented prototype comments, 484/484 ok, zero failures | 0 (board held 5,197) |
| 259 | full body recovery: all 132 recovered files carry real decompile bodies (776/776 + 40 attached, zero gaps); GLEW era-fit git-date audit | 0 (board held 5,197) |
| 258 | body recovery: 8 hot TUs with real Ghidra bodies (238/238 named + 95 attached); GLEW patch-diff docs (no single upstream fits; <=1.3.1-gen + patch); gdb skipped (held-pool names all blocked by name-use) | 0 (board held 5,197) |
| 257 | runtime probe: 27/60 named anchors executed live across 6 TUs, zero contradictions, 21/40 attached helpers ran (callers unnamed) | 0 (board held 5,197) |
| 256 | recovered tree completed: all 132 TUs / 776 members, 40 attached helpers, 344/344 MCP comments (816/816 total) | 0 (board held 5,197) |
| 255 | source-recovery skeletons: 20 TUs (>=10 members), 447 members + 25 attached helpers, 472/472 MCP comments | 0 (board held 5,197) |
| 254 | Source recovery tier started for named shim districts: source-path assert strings (2,052 string-ref rows) mapped 172 named shim fns across 51 recovered source files (machine map `agent/w254_source_files.csv`); original tree root recovered from baked paths (`/home/peterm/Development/Projects/eon2-sr2/eon2/src/...`); no renames (`tools/decomp_notes_wave254_source_recovery_shim.md`) | 0 | 0 |
| 253 | Shared-helper tier (README Open) closed via unique body lock: 0416e8e0 canonicalized to eON_LoadCursorA and 0416ef60 to eON_LoadCursorFromFileA per game name table (bodies confirm ANSI direct paths; W variants separate); GetLongPathNameA pool row adjudicated (target body IS RemapImportDllName, checker names correct); clipboard/heap/global/setforced/sample-function clusters verified consistent; hand-read tier EXHAUSTED (`tools/decomp_notes_wave253_shared_helpers_closed.md`) | 2 (renames) | 0 |
| 252 | Wave-205 backlog close: game-name-table permutation closed via MCP body-lock adjudication — GetMessagePos/GetQueueStatus/mixerGetLineInfoA/mixerGetLineControlsA/GetCapture/SetCapture/GetForegroundWindow/SetForegroundWindow/IsWindowEnabled/IsWindowVisible each landed on their own pool slot; 4 descriptive checker variants retired in favor of canonical names; seeds updated 1:1; board-neutral permutation (`tools/decomp_notes_wave252_w205_backlog_close.md`) | 10 (renames) | 0 |
| 251 | Deep-cluster reconnaissance: clusters confirmed game code over dynamic libc (no joinable static libs); no new static-library sources in binary (FreeType/freetype dynamic, pcre/ogg noise); libsupc++ canonical shape match dry (zero corpus bodies match `__cxa_throw` shape); free canonical ABI names have no evidenced targets — DRY; descriptive-naming policy decision queued (`tools/decomp_notes_wave251_deep_clusters_dry.md`) | 0 | 0 |
| 250 | Wrapper-pairing relaxed-tier sweep (header self-call bug fixed; 30 unique-unique + 48 multi-wrapper surfaced, all hand-read): 2 applied (`thunk_VPFS_SetCurrentDirectory`, `thunk_OpenGLDebugMessageCallback`), 14 newly read all held (loops/predicates/state), multi-wrapper callees structurally unnameable — LANE EXHAUSTED at 21 applied total (`tools/decomp_notes_wave250_wrapper_final.md`) | 2 | 0 |
| 249 | Wrapper-pairing lane continued: 7 strict pure forwarders named (`thunk_eON_CopyFileA`, `thunk_eON_WaitMessage`, `thunk_eON_GetDoubleClickTime`, `thunk_modf`, `thunk_fmod`, `thunk_log`, `thunk_tzset` — x87 shims included); 9 newly read, held; lane exhausted for strict forwarders (`tools/decomp_notes_wave249_wrapper_batch2.md`) | 7 | 0 |
| 248 | Hand-read batch via new graph-unique wrapper pairing (unnamed body calls exactly one named fn, callee called by exactly one unnamed body corpus-wide, hand-read): 12 `thunk_*` names applied (SDL/al/GL forwarders + eON_/VPFS_/LockBox/RetainVolumeData wrappers — board-neutral by scoreboard design); seed-repair applied `0410f860 -> vector<bool>::_M_insert_aux` (wave-221 row, lost to bulk_reseed `<`-skip) — board 5196->5197; 12 held (`tools/decomp_notes_wave248_wrapper_pairing.md`) | 12 (+1 repair) | 1 |
| 247 | Targeted gdb live probe on top render anchors: `041a5dd0` fired exactly once at startup from GLEW init master `04021050` (DetermineMaxSamplesForFormat) → named `glewContextInit` (matches generated mega-function in GLEW 1.5.2 source, ~390 extension-resolver call sites); `0419cb30` checker name `_glewInit_GL_EXT_direct_state_access` confirmed by structure (215≈214; no runtime hit = extension absent, correct); game GLEW is patched (assert strings absent from all upstream tags); off-board rename — GLEW TU outside 9,221 denominator (`tools/decomp_notes_wave247_gdb_probe_render_anchors.md`) | 1 | 0 |
| 246 | Behavioral-lane closure from wave-225 runtime evidence: `041340d0 -> fs_DeleteFileW` — true DeleteFileW entry (WideCharToMultiByte chain, VPFS_IsFile/VPFS_Delete, Win32-exact SetLastError(2)/(5)); verified on disk (`tools/decomp_notes_wave246_deletefilew_rename.md`) | 1 | 0 |
| 245 | Architecture consolidation: `ARCHITECTURE.md` — subsystem call-volume map refreshed via `tools/subsystem_map.py`, runtime-verified asset/save pipeline, naming-infrastructure state; all claims trace to wave notes | 0 | 0 |
| 244 | Type application via `set_return_type` MCP tool; CRITICAL PyGhidra persistence fix (`DomainFile.save`) — rebuild had wiped ~2,950 RAM-only renames; `bulk_reseed` restored board to exact 5,195 (verified on disk), 20 zlib entries carry applied return types + verbatim pinned-tag prototypes (`tools/decomp_notes_wave244_types_and_persistence_fix.md`) | 0 | 0 |
| 240 | FINAL CLOSURE: scoreboard/live/seeds all consistent (5,195); vtable 0 proposals, PLT 18 anchors, queue 0; all naming lanes closed or converged; run total +189 (`tools/decomp_notes_wave240_final_closure.md`) | 0 | 0 |
| 236 | Closure iteration #2 — FIXED POINT: 3 gated hits, all rejected (checked=malloc_base body contradiction, png_write_chunk stub unprovable); closure lane CONVERGED; board unchanged 5195 (`tools/decomp_notes_wave236_closure_converged.md`) | 0 | 0 |
| 235 | Closure iter #1 (PNG_FUNCTION macro defs parsed; REV direction fixed): 7 gated hits hand-read; +5 (handle_as_unknown, calloc, malloc_base, free_default, fixed_error — each body-verified vs pinned-tag source verbatim or dead-code-equivalent; cross-checks: free_default<->wave234 png_free, malloc_base 14-caller consensus); 2 gate-hits resolved as allocators; board 5190->5195 (`tools/decomp_notes_wave235_closure_iter1.md`) | 5 | 0 |
| 234 | Source-graph closure FWD (pinned tags, all 3 clones; named-anchor→unique unused-name source callee == anchor body's unique FUN_ callee; all hits hand-read vs pinned source, constants verified from pinned headers): +11 applied (sig_cmp stack-built signature, app_warn/app_error flag-bit pair, muldiv, fixed, free, free_buffer_list, write_chunk_data, reset_filter_heuristics, set_interlace_handling, chunk_unknown_handling); 2 rejected on body read (png_flush, set_gamma_fixed=translate_gamma_flags shape); board 5179->5190 (`tools/decomp_notes_wave234_graph_closure.md`) | 11 | 0 |
| 233 | Vendor join extended DB-wide (all 4,041 unnamed decompiled; libpng pinned-tag + zlib v1.2.3.4 + gcc 4.3.4; literals+value-normalized-constants, unique-owner, exact-subset): 7 distinctive pairs hand-read, all rejected (bit-map init, GF-mul, stat-check, two-to-one twins); string_refs FUN_ rows on source-unique literals: 0; joins across all three clones confirmed EXHAUSTED; board unchanged 5179 (`tools/decomp_notes_wave233_join_dry.md`) | 0 | 0 |
| 232 | Held-pool adjudication across waves 226-228 name-table holds (149 slots): re-run whole-inventory uniqueness vs CURRENT ledger (name unused in every spelling incl. eON_ prefix, target unnamed, unique name->target) -> 44 legal, 43 land on already-parked (checker authority, left); 40 of the 87 raw-unique are data-table misparses (LANG_*/GL_*/D3D*/U_* enum lookup tables, ICU 52 — left); DllGetClassObject trio resolved: 2 named by other tiers, last slot named dsound_DllGetClassObject from its OWN log literal 'dsound_DllGetClassObject() - creating DirectSound object'; board 5178->5179 | 1 | 1 |
| 231 | Build-tag direct join at libpng-1.6.16-signed (pinned by the binary's own split literal): feature-subset join (literals+constants+named-callee calls, unique source owner, >=2 features), hand-read every hit; 042c6020->png_default_write_data (verbatim), 042a9e50->png_chunk_report (control flow via pinned-tag enum constants); 2 hits rejected (two-to-one mapping, extra fork call); board 5176->5178 (`tools/decomp_notes_wave231_buildtag_libpng.md`). | 2 | 2 |
| 230 | Hand-read tier batch #1: both-tag (v1.6.0+v1.6.40) source-closure re-run on libpng — source call-graph closure with byte-identical-across-both-tags candidates; 042c5210->png_get_channels applied (REV-unique edge from ledger anchor png_image_read_background, body verified line-by-line); 2nd closure hit png_icc_tag_name rejected on body read (error-severity ladder, not the char-quoter); feature joins (literals+constants) 0 hits confirming dry; board 5175->5176 (`tools/decomp_notes_wave230_handread_batch1.md`). | 1 | 1 |
| 229 | Import-lookup lane: whole-file {name_ptr, fn_ptr} data-pair scan (no z-field requirement) catching the import-lookup form the wave-228 dispatch scan excluded; cross-lane validation 2,151 named-target pairs at 100% agreement, zero conflicts; 51 unique unused names applied on unique unnamed slots with body checks (none contradicted; content bodies corroborate: DirectSoundCreate->eON_DirectSoundCreate8, XInputGetState->EnsureGamepadConnected, SysAllocString family allocators, SHILCreateFromPath->eON_WideCharToMultiByte); dsound/xinput/ole32-oleaut32/sysarr/ws2_32/shell32/imagehlp families; board 5125->5175 (`tools/decomp_notes_wave229_import_lookup_lane.md`). | 50 | 50 |
| 228 | Dispatch-lane extended whole-file: whole-file scan for {name_ptr, fn_ptr, 0} stride-12 entries (2,237 found; wave-227 scope was a subset); 47 applied — user32 (DeferWindowPos, Escape, keybd_event, mouse_event, wsprintf/wvsprintf A/W), winmm (aux*, mci*, midiOut*, mmio*), ws2_32 (InetPton/Ntop A/W, canonical spelling chosen over aliases), shell32 (ILFree, Shell_NotifyIconA/W, SHGetFolderPathAndSubDirW), ole32/oleaut32/rpcrt4/imagehlp singletons, D3DPERF_*, XInput*, SelectClipRgn, CreateDirectoryExA/W; 106 held (44 names checker-parked elsewhere, rest multi-implementation names per DLL); 1,918/1,918 cross-lane exact matches zero conflicts; lane exhausted; board 5078->5125 (`tools/decomp_notes_wave228_dispatch_lane.md`, `decomp/wave228_full_dispatch_inventory.json`). | 47 | 47 |
| 227 | Full Win32-emulation name-table harvest: whole-file scan for the game's own {name_ptr, fn_ptr, 0} export-table entries (820 across ~28 runs); 100% cross-lane agreement, zero conflicts; 71 entries renamed to eON_<name> on 65 unique slots (six ANSI macro alias pairs) after body-semantics checks incl. intra-table cross-references; families: _l* file API, lstr*, console I/O, FLS, heap, locale/collation, process/system, interlocked; board 5000->5078 cumulative (`tools/decomp_notes_wave227_name_table_harvest.md`, `decomp/wave227_win32_name_tables.json`). | 65 | 65 |
| 226 | kernel32-emulation name-table lane: game's own {name_ptr, fn_ptr, 0} dispatch table (vaddr 0x0432f0a4, 37 entries, multiple parallel copies); 100% agreement with checker names on all overlaps + 2 runtime corroborations (wave 225); 12 body-verified renames applied (FindFirstFileA/W, FindNextFileA/W, GetFileAttributesW, SetFileAttributesW, RemoveDirectoryA, FlushFileBuffers, SetFileInformationByHandle, LockFile, UnlockFile, GetLogicalDrives); 9 name-pool entries held (names already parked by checker lane); GetLogicalDrives returns 0xc bitmask (`tools/decomp_notes_wave226_name_table_lane.md`, `decomp/wave226_kernel32_name_table.json`). | 12 | 12 |

…and 186 earlier waves in [`tools/SCOREBOARD.md`](tools/SCOREBOARD.md).

10 + 721 + 2 + 103 + 15 + 53 + 49 = 953. Wave 5's file originally had 32 extra rows aimed at functions wave 4 had already named (`GetLight` over `StateBlock_GetTextureStageState`, `glCheckFramebufferStatus` over `GetFramebufferHash`, and similar). Those rows did not apply and have been removed. The scoreboard counts the live Ghidra project after all waves were applied and re-dumped; `seeds/functions.csv` and `seeds/string_refs.csv` are that dump. Wave 9's 119 proposal rows collapse to 53 unique functions (keyboard/mouse/gamepad runs share slots on the same interface); the 11 two-anchor `iaudioclient` proposals were held below the ≥3-anchor trust floor. Wave 10's 102 rows are the unique remainder after wave 9 (conflicting class prefixes resolved to the base class — shared implementations); the aligner now enforces ≥3 anchors, so the two-anchor MMDevice/MMEndpoint/IAudioCapture/IAudioRender runs stay held.

64 functions reference more than one `Class::Method` (`seeds/ambiguous_signatures.tsv`). The usual extra is an inlined helper such as `Direct3DDevice9Imp::MultithreadedGuard_Enter`. The published name is the signature whose method matches; split the Ghidra body before treating that name as the whole function. Split check batches 1–9 are done (`seeds/splitcheck_batch*.tsv`, classified in `seeds/split_classified.tsv`): 54 candidate boundaries were false refs (data reads, not flow) and 15 were jump-table entries — `seeds/split_confirmed.tsv` has no confirmed real entry yet, so no body has been split.

## Tooling

- `tools/volition_hash.py` — Volition rot-left-6 string hash (ported from gibbed's StringHelpers); wordlist → hash→string seeds.
- `tools/vpp.py` — VPP package parser (Python port of gibbed's `PackageFile`). Index layout verified against `common.vpp_pc`. Data offsets are relative to the first byte after the aligned extension pool.
- `tools/hash_scan.py` — scan binaries for seed-hash dwords.
- `tools/DumpStringRefs.java` — map every embedded string to its referencing function (the naming anchors).
- `tools/DumpFunctions.java` / `tools/Stats.java` — function maps and scoreboard.
- `tools/ApplyNames.java` / `tools/ApplyComments.java` — batch-apply evidence-based names and source attributions to the Ghidra project.
- `tools/DecompileList.java` — batch-decompile function lists.
- `tools/names_batch*.tsv` — rename batches. `ApplyNames` matches the function's current name, so re-apply in order. `names_batch7.tsv` qualifies 249 short names to `Class::Method`.
- `seeds/` — verified seeds (53,969), string refs (16,692), function map, PLT call edges (14,318), and `ambiguous_signatures.tsv` (64 functions that reference more than one signature).
- `tools/win_rdata_paths.py` — list `__FILE__` markers in the Windows exe. `.text` is encrypted (byte entropy 8.0), so a path is a file offset plus its two neighboring strings, not a range of owned strings.
- `seeds/win_rdata_paths.csv` — 71 markers from `SR2_pc.exe`. `.\geom\color_pool.cpp` sits between `Color_Entry` and `.rig_pc`. The next path is not the end of that file's strings.
- `seeds/win_rdata_sourcepaths.txt` — the same 71 paths, one per line.
- `seeds/rejected/win_string_module_map.csv` — do not use. It treated the span until the next path as that `.cpp`. `color_pool.cpp` was given 2,194 strings, including melee finisher names and weapon anim names.
- `mcp/` — PyGhidra MCP server (`server.py`, FastMCP, port 8191, Docker on moneta at `/dock/openrow2`): the resident single-writer gateway that owns the live Ghidra project — `decompile`, `rename`, `set_comment`, `list_functions`, `list_strings`, `callers`, `scoreboard`. Waves 27+ apply through it; its `scoreboard` is the live authority. See [`mcp/README.md`](mcp/README.md) for the local project mount and container setup.
- `decomp/` — raw decompilation output (evidence for applied names).
- `vendor/` — reference RE tooling, cloned not committed: [gibbed/Gibbed.SaintsRow2](https://github.com/gibbed/Gibbed.SaintsRow2) (zlib-style license) and the [saintsrowmods2](https://github.com/saintsrowmods2/SaintsRow2Tools) fork (PegTool, StringHashTool, save editor).

## Pipeline

1. Ghidra headless import + auto-analysis (done — project on disk, not committed).
2. `DumpStringRefs` → `DumpFunctions` → regenerate maps.
3. Extractor rules (assert-signature / message-style / vtable alignment) → `names_batchN.tsv` → `ApplyNames`.
4. A later pass may add a class qualifier. It must not replace a signature-derived name with a shorter string found in the same function.
5. Re-apply `names_batch7.tsv` on the local Ghidra project. `seeds/functions.csv` already contains those qualified names.

## Local model

`AGENTS.md` is the work loop. `python3 tools/llm_work.py next` prints one unnamed function and the strings it references. `check` allows a name only when that function alone has one assert message of the form `Class::Method` plus the text around it. `accept` appends a passing row to `tools/names_batch_llm.tsv` (`current<TAB>proposed`) for `ApplyNames` after batches 2–7. `ask` sends the packet to a local OpenAI-compatible server (`OPENROW_LLM_URL`, default `http://127.0.0.1:18280/v1`) and stops at the checker.

`python3 tools/test_llm_work.py` runs the checker tests with synthetic fixtures, so they do not depend on the live naming queue.

`python3 tools/run_regression.py` runs the local checks and all sixteen fresh glifftop differential suites; add `--only 291`, `--only 296`, `--only 297`, `--only 298`, `--only 299`, `--only 300`, `--only 301`, or `--only 302` for one suite only. The local hardening checks include the deterministic long replay, native mutation runner, and standalone `openrow-input-lab` replay. See `tools/decomp_notes_wave302_long_sequence.md`, `tools/decomp_notes_mutation_coverage.md`, and `tools/decomp_notes_input_lab.md`.

## Next

Wave 223: no renames — all three open leads closed with evidence. `done.tsv` audit: 13 rows pass the checker's rules but every one is already named live. The anim-hash lead re-derived from the seed CSV resolves to a 14-hit data table (`eb147447` = `ro04_01_SWRD2_67.anim_pc`) inside the huge named GLEW functions — not function boundaries. Engine single-owner `Class::Method` string scan: 0 candidates. Assert queue 0, vtable align 0 proposals, both vendor joins dry. Only the hand-read tier remains (AES wrappers would be names invented from call mix; rule says they stay unnamed). See `tools/decomp_notes_wave223_lead_closures.md`.

Wave 215 applied (4,959): matcher upgraded to per-function parsed source sets with body-string verification before apply — the libpng lane was NOT dry after all (column-parsing bug in earlier joins). 22 names. See `tools/decomp_notes_wave215_perfunction_source_match.md`.

Wave 216: full-ledger audit of every named function — ledger↔DB consistent, 1,500/1,674 string-tier names body-confirmed, 0 contradictions. See `tools/decomp_notes_wave216_full_audit.md`.

Wave 217 applied (4,970): all ten Wave-215 holds closed by direct body match against vendor source, plus `png_convert_to_rfc1123_buffer` and one correction (042a6070 is the deprecated rfc1123 wrapper, not png_set_tIME — the real png_set_tIME is 042bc2c0). See `tools/decomp_notes_wave217_pngset_family.md`.

Wave 213 applied (4,937): v1.6.40-only string matches, compression-setter pairs split on pngstruct.h field order, image pair on the channels computation; libpng district now dry for both matcher eras. See `tools/decomp_notes_wave213_v1640_stragglers.md`.

Wave 212 applied (4,929): png_crc_error + png_default_read_data body-matched vs v1.6.0; write-side io twins confirmed not linked. See `tools/decomp_notes_wave212_crc_error_and_default_read.md`.

Wave 211 applied (4,927): png.c/pngerror.c helper bodies line-by-line — png_reset_crc, png_calculate_crc, png_read_data, png_format_number. See `tools/decomp_notes_wave211_helper_bodies.md`.

Wave 210 applied (4,923): pngwriter side + simple-API reader sweep vs v1.6.0 — png_write_IHDR/tRNS/bKGD/tEXt/zTXt/iTXt/sRGB/sPLT/sBIT/oFFs/pHYs/tIME/compress paths, png_read_info/end/buffer/sig, png_combine_row, png_set_longjmp_fn; 33 names, seed-uniqueness gated. See `tools/decomp_notes_wave210_pngwriter_side.md`.

Older wave notes: [`tools/SCOREBOARD.md`](tools/SCOREBOARD.md) and `tools/decomp_notes_wave*.md`.


The assert-signature naming queue is empty (`python3 tools/llm_work.py queue` prints `0 functions`). A new name still has to be a `Class::Method` that one function alone takes from an assert. The checker is the authority. Do not hand-edit `tools/names_batch*.tsv`, and do not invent a name from a call mix.

Closed, do not restart:

- Ambiguous splits. The 64 functions in `seeds/ambiguous_signatures.tsv` were checked. `seeds/split_confirmed.tsv` has no real boundary. A split needs a call or a data reference from outside the function. A jump inside the same function does not count.
- Windows `.rdata` paths. All 71 paths in `seeds/win_rdata_sourcepaths.txt` are absent from the Linux binary, filenames included (`decomp/win_rdata_match_note.txt`, `seeds/win_rdata_matches.tsv`). Leave `seeds/rejected/win_string_module_map.csv` unused.
- String-reference catalog of unnamed `FUN_` bodies: `decomp/largest_fun_strings_note.txt` through `note94.txt` (937 functions).
- D3D9 and COM slots that already have an anchor. Do not name an unanchored slot to fill a gap.
- XAudio2 voice/engine surface: ExecuteOperation opcodes 0-10, voice/source vtable locks, Imp ctor, CancelOperations, GetAudioGraphMutex (waves 23-31). Remaining helpers are STL tree/vector bodies.
- Largest no-string `FUN_` bodies (`decomp/largest_fun_calls_note.txt`): ADC/MUL data tables — not names.
- GLSL producers: `decomp/shader_glsl_note.txt`. `FUN_04052100` and `FUN_0405ac10` stay unnamed (IdentifyInstruction assert is the callee).
- COT COM object tracker: Cot::{Create,AddRef,Release,Destroy,ReportLeaks} (wave 31).
- eON COM bootstrap + unique eON_* C district + module_hex assert upgrades (wave 32).
- VPFS invalid-handle wrappers + CoSetProxyBlanket; shared eON_FileSystem/Varyings and remaining module_hex leftovers confirmed leave-alone (wave 33).
- Win32 C-API district + DeterminePrimitiveType (wave 34).
- Sockets eON_* leftovers + Query Issue (wave 35).
- Sockets/VirtualProtect/clipboard wave (wave 36).
- VPFS_OpenExec + sync Create* A/W (wave 37).
- thread/window/fileinfo + WaitableTimer (wave 38).
- versioninfo + fs/vpfs pointer/attrs (wave 39).
- ToUnicode/ToAscii + GetUserObjectInformation + fs_unlink (wave 40).
- Shared-cluster verdicts + SetRenderState + OGLC/LinkedProgramData (wave 41).
- d3d9device→Imp + libpng unique APIs (wave 42).
- Harder D3D + png body-lock + COM Imp ctors (wave 43).
- Imp ctors + png_image_write + inline device Imp (wave 44).
- Bulk inline d3d9device→Imp + Set*ShaderConstant* + ShowCursor helpers (wave 45).
- Same-method d3d9device wrappers LEAVE + cursor C-API district + leave-alones (wave 46).
- user32 leftovers + cursor internals + ProcessKeyUp (wave 47).
- user32/GDI leftovers + clipboard/OpenURL/screensaver + GetAdapterIdentifier (wave 48).
- Heap_Create/Validate + RegCreateKeyEx + OpenGLDebugWriter/Window/Gamepad/DSC crumbs (wave 49).
- Registry Ex leftovers + thin wrappers + Stdout debug writer (wave 50).
- OpenGL thread/error + shader_pch savers + FreeLibrary (wave 51).

Closed, continued:

- VPFS decrypt and extract. `tools/vpfs_extract.py` follows the AES path (`decomp/vpfs_aes_plain.txt`) and writes `decomp/vpfs_dir_records.tsv`. The 15 files check out as PE32 or the VC80 manifest (`decomp/vpfs_extract_check.txt`). `language_setup.exe` is UPX. Extracted files stay out of the tree. The `tools/vpfs_*.py` probes other than `vpfs_extract.py` still search for zlib or import `Crypto`. Do not extend them.
- Call catalog of unnamed `FUN_` bodies: `decomp/largest_fun_calls_note.txt` through `note625.txt` (6,248 functions). Note 625 holds the last 8. An instruction mix is not a `Class::Method` name.
- Breakpad `{anonymous}` writers: `decomp/breakpad_writers_note.txt`. One `FUN_` entry stays unnamed: `0400939e`, the assert-only stub for the inlined constructor.
- Subsystem map: `decomp/subsystem_map_note.txt`. Buckets are library-call prefixes from `tools/subsystem_map.py`, not names.
- VPFS extracted files: `decomp/vpfs_files_note.txt`. The 15 files stay in `/tmp` and out of the tree.

Open:

- Assert queue empty; message/C-API harvest drained (waves 32–61). Remaining unique-string `FUN_` are leave-alones (breakpad/assert/unimplemented/STL/Present logger).
- Shared helpers: cursor workers; clipboard SDL→HGLOBAL sync; GetLongPathNameA log; SetForcedOpenGLDisplay pair; DrawPrimitive pipeline helper; VirtualFreeEx twin; GetSampleFunction_OpenGLCore shared log.
- Leave-alone closed: 8 same-method `d3d9device_*` wrappers; capture-devices stub; Present/params logger; FileSystem/Varyings/GetDlgItem; module_hex; ambiguous splits; breakpad stub.

The extracted `sr2_pc.exe` contains the 71 Windows paths. That does not add a Linux assert the checker can name. Leave `seeds/rejected/win_string_module_map.csv` unused.

## License

MIT — covers this project's own contributions (tooling, analysis, naming data). No game binaries or assets are committed; you need your own legal copy of Saints Row 2. Nothing was copied from the original KairiFey/OpenRow2 repo (it carries no license).
