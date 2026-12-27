# Wave 265 — external library call identification

Date: 2026-12-27. OpenRow2 seeds and `llm_work.py check` remain authoritative; no names or seeds were changed.

## Result

All **215 unique absolute call slots** are identified:

- **150** GLdispatch pointers map to named OpenGL API stubs in `libGLdispatch.so.0.0.0`.
- **21** pointers map to exact `libudev.so.1.7.12` functions.
- **43** slots are null or uninitialized.
- **1** slot is game code: `0x4410A00 -> 0x4156420`, already named `FUN_04156420` in the OpenRow2 seeds.

## GLdispatch method

The runtime pointers land in the library's custom executable `wtext` section. Ghidra imported the library and found 188 functions, but did not auto-analyze `wtext`. I parsed the `.data.rel.ro` table of `{API name, index}` pairs and mapped each runtime pointer using `wtext` base `0x19000` and a `0x20`-byte stub stride. All 150 pointers resolved to API names, including `glBindVertexArray`, `glGenVertexArrays`, `glTexStorage2D`, `glDrawElementsInstancedARB`, and `glRenderbufferStorageMultisampleEXT`.

The complete slot-to-API mapping is in `decomp/wave265_external_calls.json`.

## Conclusion

The remaining zword indirect-call warnings are external OpenGL and libudev calls, not unresolved Saints Row 2 control flow. No new OpenRow2 function candidates were found and no names were changed.
