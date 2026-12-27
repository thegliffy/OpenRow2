# Wave 266 — resolver jump and Ghidra/seed verification

Date: 2026-12-27. OpenRow2 seeds and `llm_work.py check` remain authoritative; no names or seeds were changed.

## Resolver jump

The last unique unresolved absolute jump slot, `0x44082DC`, contains runtime pointer `0xF7FD8180` in `ld-linux.so.2`. With library base `0xF7FC5000`, this is offset `0x13180`.

Ghidra identified an exact function there and decompilation showed it calls `_dl_fixup` at `0x10FC0`. The raw instruction sequence matches glibc's `sysdeps/i386/dl-trampoline.S` `_dl_runtime_resolve` trampoline exactly, including the `_dl_fixup` call and `ret $12`. The slot therefore resolves to **`_dl_runtime_resolve`**.

## Ghidra/seed verification

Ghidra contains **9,221 functions**, exactly matching the **9,221 unique OpenRow2 seed entries** with zero address differences. I synced the canonical seed CSV into the Ghidra project and reapplied auto-named function names. There remain 180 name mismatches, mostly non-auto-named or template-related names; addresses are fully aligned.

## Conclusion

All unique absolute indirect call and jump slots are now classified. Register-indirect instructions remain a separate dynamic-tracing task. No OpenRow2 names or seeds were changed.
