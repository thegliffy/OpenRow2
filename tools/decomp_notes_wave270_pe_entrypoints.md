# Wave 270 — anonymous PE targets resolved

## Result

All nine anonymous executable targets from wave 267 are now identified:

| Runtime target | Image | RVA | Identity |
|---|---|---:|---|
| `0x00bf9f70` | main PE executable | `0x007f9f70` | `SaintsRow2PCIMEClass` window procedure |
| `0x00bfa000` | main PE executable | `0x007fa000` | `SR2` main window procedure |
| `0x00c9e22e` | main PE executable | `0x0089e22e` | EXE entry point / CRT startup stub |
| `0x035624f0` | `binkw32.dll` | `0x000024f0` | DLL entry point |
| `0x035fe5ee` | `DfEngine.dll` | `0x0005e5ee` | DLL entry point |
| `0x03653138` | `X3DAudio1_4.dll` | `0x00003138` | DLL entry point |
| `0x036617fd` | `MSVCRT.dll` | `0x000017fd` | DLL entry point |
| `0x03a07a41` | `d3dx9_39.dll` | `0x00367a41` | DLL entry point |
| `0x03aa2965` | `XactEngine3_2.dll` | `0x00032965` | DLL entry point |

## Evidence

- The runtime dumps were taken before the ALSA abort at `0x400a810`.
- The main EXE was fully mapped through `0x3559000`; its full image is `0x3159000` bytes.
- Each memory dump was converted to a disk-layout PE file using the section table, then `objdump -x` reported the entry-point RVA.
- For the main EXE, `RegisterClassExA` and `CreateWindowExA` show the two window procedures directly:
  - class `SR2`, window procedure `0x00bfa000`, visible window title `Saints Row 2`;
  - class `SaintsRow2PCIMEClass`, window procedure `0x00bf9f70`, 1x1 untitled helper window.
- The EXE entry point at `0x00c9e22e` is a CRT stub: it calls `0x00cb4ad9` and jumps to `0x00c9e04e`.

## Scope

Documentation only. No OpenRow2 names or seeds were changed.
