# Wave 261 — zword cross-check of recovered named districts

Date: 2026-12-27. Lane: source recovery / independent decompiler cross-check for already-named functions; no rename lane.

## Target and tool

- Binary on glifftop: `/mnt/Games/SteamLibrary/steamapps/common/Saints Row 2/saintsrow2.i386`
- SHA-256: `ba6ec97afa437cf179a872b3cd8b98416a9ee063cd9abf490fe58950107f9c3b`
- Format: ELF32 i386, stripped, 4,264,848 bytes.
- zword 0.2.6 (commit `9c99967111a8`) installed on glifftop at `/home/gliffy/.cache/zword-install/zword`.
- Release archive SHA-256 verified: `4191ebc6cee2c2a2ac8c2f4d3767d8c11aab565e17c660b9229c763c77bc406f`.

## Method

Selected 24 already-named members from `agent/w254_source_files.csv` in two batches of 12, each with one unique assert signature. Ran exact `zword find-string` and `zword decompile <binary> 0x<entry> --text` on glifftop. The explicit `0x` prefix is required: bare hex is treated as a name by this CLI.

Cross-checked every result against `seeds/functions.csv` and `seeds/string_refs.csv`. Zword output is evidence only; OpenRow2's checker and seeds remain authoritative.

## Results

- 24/24 current names match `seeds/functions.csv`.
- 41 exact evidence rows exist in `seeds/string_refs.csv` across the 24 targets.
- 24/24 zword decompilations returned text.
- 22/24 zword `find-string` results contained a reference to the expected function. The other two found strings in read-only data with no code references in zword's partial index; this is not a contradiction because the seed rows contain the evidence and zword's i386 reference index is unsupported.

| Entry | Current name | zword string address(es) | zword strings | expected-function reference | exact seed rows | decompile bytes |
|---|---|---|---:|---|---:|---:|
| 040091e0 | google_breakpad::LineReader::PopLine | 0x439ca80, 0x439cd60, 0x439d320 | 3 | no | 2 | 623 |
| 040092ee | google_breakpad::ProcCpuInfoReader::GetValueAndLen | 0x439d380 | 1 | no | 2 | 623 |
| 0400f000 | eON_Cursor::CursorData::FillInFromFile | 0x42d6900 | 1 | yes | 1 | 7627 |
| 0400f690 | eON_FileSystem::winToPosixPath | 0x42d6b00 | 1 | yes | 1 | 415 |
| 04010020 | GamepadMapping::InitializeFromMappingString | 0x42da000 | 1 | yes | 1 | 10936 |
| 04015720 | eON_CursorLinux::CreateFromARGBData | 0x42dc400 | 1 | yes | 3 | 9303 |
| 04015140 | eON_CursorLinux::CreateFromBitPlanes | 0x42dc4c0 | 1 | yes | 3 | 6401 |
| 04015370 | eON_CursorLinux::CreateFromHIcon | 0x42dc480 | 1 | yes | 3 | 13006 |
| 04015ba0 | eON_CursorLinux::LoadCursorImageFromOpenFile | 0x42dc540 | 1 | yes | 8 | 43168 |
| 04015a50 | eON_CursorLinux::SetStandardCursor | 0x42dc3c0 | 1 | yes | 1 | 621 |
| 0401a1a0 | eON_FileSystem::windowsRegistryPathMacPlist | 0x42dcc00 | 1 | yes | 1 | 383 |
| 0401bb90 | LinuxDevice::UpdateControlValues | 0x42dd880 | 1 | yes | 1 | 10181 |
| 0401a1e0 | LinuxDevice::UpdateForceFeedback | 0x42dd900 | 1 | yes | 1 | 8561 |
| 0401b730 | eON_GamepadLinux::ControlValueUpdate | 0x42dd8c0 | 1 | yes | 1 | 10494 |
| 040201a0 | OpenGLWrapperLinux::ChangeWindow | 0x42e07c0 | 1 | yes | 1 | 4378 |
| 0401f930 | OpenGLWrapperLinux::EnableDebugOutput | 0x42e0900 | 1 | yes | 1 | 4618 |
| 0401fb60 | OpenGLWrapperLinux::MakeCurrent | 0x42e0800 | 1 | yes | 1 | 2274 |
| 040237f0 | OpenGLWrapperLinux::Open | 0x42e0300 | 1 | yes | 1 | 6265 |
| 0401f850 | OpenGLWrapperLinux::ReleaseContext | 0x42e0840 | 1 | yes | 1 | 2222 |
| 0402df70 | eON_MapOfBits::ClearRange | 0x42e21c0 | 1 | yes | 2 | 2196 |
| 0402de50 | eON_MapOfBits::SetRange | 0x42e2180 | 1 | yes | 2 | 2208 |
| 04030280 | eON_TrackingManager::GetIndent | 0x42e2a20 | 1 | yes | 1 | 1773 |
| 040312e0 | AES::KeyExpansion | 0x42e2b80 | 1 | yes | 1 | 4695 |
| 0405b220 | eON_ShaderData::GenerateGLSLDeclarations | 0x42eb5e0 | 1 | yes | 1 | 42740 |

## Limitations

- `zword strings-xrefs` reports `unsupported_architecture` for this i386 image; its reference index covers x86-64, AArch64 and RISC-V only.
- `find-string` and function indexes are partial on the stripped binary. Zero references are not proof of absence.
- Zword pseudocode contains inferred/unresolved calls and is not a naming authority.

## Disposition

No names changed. No entries in `tools/names_batch*.tsv` were edited. The assert queue remains empty and the board remains **5,197 / 9,221**. This wave only adds an independent cross-check artifact for the recovered-source lane.

Artifact: `decomp/wave261_zword_crosscheck.json`.
