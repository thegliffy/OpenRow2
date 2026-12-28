# Wave 271 — zword PE cross-check

## Result

zword independently recognized all seven recovered PE images and named their image entry points:

- Main EXE: `WinMainCRTStartup` at preferred address `0x00c9e22e`.
- `binkw32.dll`, `DfEngine.dll`, `X3DAudio1_4.dll`, `MSVCRT.dll`, `d3dx9_39.dll`, and `XactEngine3_2.dll`: `_DllMainCRTStartup` at their respective preferred entry addresses.

The main EXE CodeView record identifies the original PDB as `SR2_pc_final.pdb` under `g:\Projects\SaintsRow\sr2\main\code\SR2___Win32_Final\`.

## Application routine

The CRT startup calls `0x00520ba0` with `hInstance = 0x00400000` and the remaining WinMain arguments. Its zword pseudocode initializes COM, system parameters, the current directory, folders, worker threads, and then enters a `Sleep`/message loop. This is the CRT-called `WinMain`/`main` candidate. zword's named-function index is partial, so its `WinMain`/`main` lookup returned no matches; that is not evidence that the routine is absent.

## Window procedures and callbacks

With `--assume-entry`, zword decompiled:

- `0x00bf9f70`: handles `0x10d`/`0x10e`/`0x10f` and calls `ImmGetContext`/`ImmGetCompositionStringW`, confirming the `SaintsRow2PCIMEClass` IME window procedure.
- `0x00bfa000`: handles keyboard/input messages, calls `DefWindowProcA`, `SetFocus`, and `XINPUT1_3_ordinal_5`, and dispatches through the callback table at `0x2346d18`.
- `0x00c10cd0`: keyboard/input event callback using `GetAsyncKeyState` and a jump table.
- `0x00c1eff0`: critical-section-protected input/message callback.

## Scope

Documentation only. No OpenRow2 names or seeds were changed.
