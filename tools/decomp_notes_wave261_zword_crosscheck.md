# Wave 261 — full zword cross-check of recovered named districts

Date: 2026-12-27. Lane: source recovery / independent decompiler cross-check for already-named functions; no rename lane.

## Target and tool

- Binary on glifftop: `/mnt/Games/SteamLibrary/steamapps/common/Saints Row 2/saintsrow2.i386`
- SHA-256: `ba6ec97afa437cf179a872b3cd8b98416a9ee063cd9abf490fe58950107f9c3b`
- Format: ELF32 i386, stripped, 4,264,848 bytes.
- zword 0.2.6 (commit `9c99967111a8`) installed on glifftop at `/home/gliffy/.cache/zword-install/zword`.
- Release archive SHA-256 verified: `4191ebc6cee2c2a2ac8c2f4d3767d8c11aab565e17c660b9229c763c77bc406f`.

## Method

Built a manifest of all 776 rows in `agent/w254_source_files.csv`, resolving each entry through `seeds/functions.csv` or its seed-spelling address suffix. Ran `zword decompile <binary> 0x<entry> --text` for every row and `zword find-string` for the first evidence string of each available signature (455 lookups total). The explicit `0x` prefix is required: bare hex is treated as a name by this CLI.

Cross-checked every result against `seeds/functions.csv` and `seeds/string_refs.csv`. Zword output is evidence only; OpenRow2's checker and seeds remain authoritative.

## Results

- 776/776 current names match `seeds/functions.csv`.
- 909 exact evidence rows exist in `seeds/string_refs.csv` across the 776 targets.
- 776/776 zword decompilations returned text; zero JSON errors and zero decompile failures.
- 321/776 zword `find-string` results contained a reference to the expected function.
- 13 functions have seed evidence but no zword reference match. These are partial-index misses, not contradictions: the seed rows contain the evidence and zword's i386 reference index is unsupported.
- Five original evidence strings for `042d36f0` exceeded zword's 256-byte filter limit. Retried with the shortened query `google_breakpad::FindElfSectionByName`; it returned two strings at `0x439dfc0` and `0x439e200`, still without an expected-function reference in the partial index.

Functions with seed evidence but no zword reference match:

- `042c7690` — `minidump_descriptor_042c7690`
- `042c7bd0` — `minidump_descriptor_042c7bd0`
- `040091e0` — `google_breakpad::LineReader::PopLine`
- `040092ee` — `google_breakpad::ProcCpuInfoReader::GetValueAndLen`
- `0400931a` — `minidump_file_writer-inl_0400931a`
- `04009346` — `minidump_file_writer-inl_04009346`
- `04009372` — `minidump_file_writer-inl_04009372`
- `0400963c` — `minidump_file_writer-inl_0400963c`
- `04009668` — `minidump_file_writer-inl_04009668`
- `042d36f0` — `elfutils-inl_042d36f0`
- `04017fd0` — `readSymbolicLink`
- `041c9360` — `TiXmlDeclaration::Parse`
- `041c90c0` — `TiXmlText::Parse`

## Limitations

- `zword strings-xrefs` reports `unsupported_architecture` for this i386 image; its reference index covers x86-64, AArch64 and RISC-V only.
- `find-string` and function indexes are partial on the stripped binary. Zero references are not proof of absence.
- Zword pseudocode contains inferred/unresolved calls and is not a naming authority.
- The 256-byte `find-string` filter limit requires shortened queries for oversized evidence strings.

## Disposition

No names changed. No entries in `tools/names_batch*.tsv` were edited. The assert queue remains empty and the board remains **5,197 / 9,221**. This wave completes the independent cross-check for the full recovered named-member set.

Artifact: `decomp/wave261_zword_crosscheck.json`.

## Follow-up — recovered files, Ghidra misses, and naming gate

- Verified all 776 manifest rows against the recovered tree: 132 unique source files, all present; zero missing files and zero missing member rows.
- Ran Ghidra MCP `decompile` on all 13 zword misses. All 13 returned text, and every one contained its exact seed evidence. There were 20 exact evidence matches in total; the misses were zword partial-index limitations, not contradictions.
- Ran `python3 tools/llm_work.py check agent/proposals/wave261_miss_naming.tsv`. All 13 proposals were rejected: four already had signature names, seven lacked one unshared assert signature, and two were ambiguous multi-signature bodies. No rows were accepted and no name batch was edited.
- `python3 tools/llm_work.py queue` still returns `0 functions`. No names changed; the board remains **5,197 / 9,221**.

Follow-up artifact: `decomp/wave261_zword_miss_followup.json`.
