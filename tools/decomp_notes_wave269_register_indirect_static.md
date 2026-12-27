# Wave 269 — classify unobserved register-indirect calls

## Result

The 417 register-indirect instructions that were not dynamically observed all map to existing Ghidra functions across 184 function groups. Static disassembly review classifies **417 of 417** call sites by the source of the called register:

- **321** vtable/object-memory function pointers
- **41** absolute global pointers
- **34** argument/callback pointers
- **12** stack locals
- **2** indexed object-memory pointers
- **1** previous-call return value
- **1** immediate value
- **1** address computation
- **4** other register/arithmetic setups
- **0** unresolved

No new OpenRow2 function entries or names are proposed.

## Method

The first classifier used a linear backward scan and incorrectly selected writers from unrelated basic blocks, including an epilogue `pop %ebx` in `DirectInputDeviceImp::EnumObjects`. The revised classifier stops backward searches at `ret`/`jmp` boundaries and distinguishes vtable, stack, argument, absolute, indexed, immediate, address, and other setups.

The remaining 19 cross-boundary cases were reviewed manually against objdump and the control-flow graph. All 19 were resolved:

- `DirectInputDeviceImp::EnumObjects` and `DirectInputKeyboardDeviceImp::EnumObjects`: callback arguments loaded from function parameters.
- `eON_EnumSystemLocalesA`: callback argument loaded from the first parameter.
- `direct3dsurface9imp_040ac920`, `FUN_04206dde`, and `google_breakpad::LinuxPtraceDumper::GetThreadInfoByIndex`: object/vtable function pointers.
- `InitializeTLS` and `AddTLSSlot`: indexed object-memory function pointers.
- `xaudio2_full_DllGetClassObject`: target register is the previous direct call's return value.
- `openGlDebugFunctions_040d0cc0` at `0x40d1438`: the predecessor at `0x40d163b` loads global `0x451e0c0` into `eax`, so this is an absolute global pointer rather than a stack local.

## Evidence

Scratch evidence files:

- `openrow2-register-indirect-static-classification-reviewed.json`
- `openrow2-crossboundary-functions-disassembly.txt`
- `openrow2-opengl-crossblock-disassembly.txt`
- `openrow2-enumobjects-disassembly.txt`
- `classify_indirect_static.py`

## OpenRow2 authority

No OpenRow2 names or seeds were changed. The assert queue remains `0 functions`; `llm_work.py check` remains authoritative. Large binary analysis remains on glifftop.
