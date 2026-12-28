# Wave 272 — ELF VPFS and loader evidence

## Result

Exact ELF string references identify the VPFS setup and Windows loader API wrappers:

- `0x400bcf0`: top-level VPFS setup, with `VPFS_Setup() failed!` and `VPFS_OpenExec() failed!` references.
- `0x4048720` and `0x40491e0`: near-duplicate VPFS archive setup routines. They read a `0x20`-byte header, check magic `0x53465056` (`VPFS`), consume header fields, read archive blocks, and handle additional `%d.vpfs` files.
- `0x4018d60`: constructs/references `VPFS_registry.vpfsdb`.
- `0x4048510`: case-insensitive VPFS path normalization.
- `0x404bc90`: registry backup/cleanup using `.backup`, `unlink`, and `rename`.
- `0x403d5d0`: registry processing with a `0x10`-byte record stride, `qsort`, and string comparisons.

The rodata record at `0x43318d4` pairs:

- `0x41531d0` with `GetModuleHandleA`
- `0x4152080` with `LoadLibraryExA`
- `0x4151a30` with `eON_LoadLibraryExA()`

The wrappers call the library lookup helper at `0x4152fd0`; `0x4152080` returns with stdcall `ret 0xc`.

## VPFS archive

`saintsrow2.vpfs` is `0x1689558` bytes. Its header starts with `VPFS` and contains fields:

- `+0x04 = 1`
- `+0x08 = 0x01688fea`
- `+0x0c = 0x520`
- `+0x10 = 0x3eb`
- `+0x14 = 0x2e`
- `+0x18 = 0xa`
- `+0x1c = 0`

The first embedded image starts at VPFS offset `0x20`; its PE signature is at `0x110`, with `e_lfanew = 0xf0`. Outside 16-byte regions at relative offsets `0x00`, `0xa0`, `0x140`, `0x1e0`, and `0x280`, it matches the recovered `binkw32.dll` header. The transformation for those regions remains unresolved.

## Limits

Exact semantics of several header fields remain unmapped. No plain `VPFSDB` or `VPFS_registry.vpfsdb` marker occurs in the archive. zword's partial index is not proof of absence.

Documentation only; no OpenRow2 names or seeds changed.
