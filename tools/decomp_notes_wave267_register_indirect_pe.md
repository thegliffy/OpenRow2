# Wave 267 — register-indirect runtime classification

## Result

The runtime trace classified the 94 unique targets as 84 ELF game-code targets, 9 anonymous Windows PE targets, and 1 shared-library target. The nine anonymous targets are now assigned to concrete PE images and `.text` RVAs. None exactly matches an exported function RVA, so their internal function identities remain unresolved.

The earlier hypothesis that early targets around `0x40096a0..0x400a530` were PLT import stubs is rejected. The last PLT stub is `0x4009090`; all 29 early targets in the scanned range exactly match Ghidra function entries named `FUN_040....`.

The shared-library target `0xf6a56250` in `libGLX.so.0.0.0` is `glXGetCurrentDisplay` at library offset `0x4250` (symbol size 60).

## PE image identities

| Base | Identity | Evidence |
|---|---|---|
| `0x400000` | Main Windows PE executable | Import table names DSOUND, WSOCK32, KERNEL32, USER32, ADVAPI32, SHELL32, ole32, binkw32, DfEngine, X3DAudio1_4, XINPUT1_3, d3dx9_39, IMM32, d3d9, DINPUT8 |
| `0x3560000` | `binkw32.dll` | Export directory DLL name |
| `0x35a0000` | `DfEngine.dll` | Export directory DLL name |
| `0x3650000` | `X3DAudio1_4.dll` | Export directory DLL name |
| `0x3660000` | `MSVCRT.dll` | Export directory DLL name |
| `0x36a0000` | `d3dx9_39.dll` | Export directory DLL name; found by a full low-memory MZ scan |
| `0x3a70000` | `XactEngine3_2.dll` | Export directory DLL name |

## Anonymous target mapping

| Target | Image | RVA | Exact export | Nearest lower export | Nearest upper export |
|---|---|---|---|---|---|
| `0xbf9f70` | Main PE executable | `0x7f9f70` | none | n/a | n/a |
| `0xbfa000` | Main PE executable | `0x7fa000` | none | n/a | n/a |
| `0xc9e22e` | Main PE executable | `0x89e22e` | none | n/a | n/a |
| `0x35624f0` | `binkw32.dll` | `0x24f0` | none | `_BinkDoFrameAsyncWait@8` at `0x12c0` (+`0x1230`) | `_BinkBufferSetDirectDraw@8` at `0xa8e0` (−`0x83f0`) |
| `0x35fe5ee` | `DfEngine.dll` | `0x5e5ee` | none | `CreateDFEngine` at `0xc560` (+`0x5208e`) | none |
| `0x3653138` | `X3DAudio1_4.dll` | `0x3138` | none | `X3DAudioCalculate` at `0x2ae0` (+`0x658`) | none |
| `0x36617fd` | `MSVCRT.dll` | `0x17fd` | none | `iswctype` at `0x17c8` (+`0x35`) | `calloc` at `0x18f9` (−`0xfc`) |
| `0x3a07a41` | `d3dx9_39.dll` | `0x367a41` | none | `D3DXComputeIMTFromPerTexelSignal` at `0x2c51f0` (+`0xa2851`) | none |
| `0x3aa2965` | `XactEngine3_2.dll` | `0x32965` | none | `DllRegisterServer` at `0x321c0` (+`0x7a5`) | none |

## SIGABRT root cause

The final abort is an ALSA initialization failure in the scratch runtime environment, not an unresolved indirect-call target.

- `AlsaOutput::AlsaOutput` at `0x041014f0` calls `snd_pcm_open` and calls `sub_400a810` when its result is zero.
- `sub_400a810` at `0x400a810` calls `sub_402cd10`, `sub_402cfd0`, then `abort`.
- The final backtrace contains `AlsaOutput::AlsaOutput`, `XAudio2Imp::XAudio2Imp`, `xaudio2_full_DllGetClassObject`, and `eON_CoCreateInstance`.

Zword evidence: `openrow2-audio-init-zword.txt` and `openrow2-audio-fatal-helper-zword.txt` in the Hermes scratch directory.

## Remaining blockers

- 417 of 450 register-indirect instruction addresses were not observed by the runtime trace.
- No anonymous PE target exactly matches an exported function RVA; internal `.text` function identities remain unresolved.
- The active compatibility loader/prefix for the Windows PE images is not established.
- The 1,813 zword-only starts outside OpenRow2 seeds still require classification.
- Existing zword sweep warnings remain unchanged.

## OpenRow2 authority

No OpenRow2 names or seeds were changed. The assert queue remains `0 functions`; `llm_work.py check` remains authoritative.
