# Wave 264 — runtime resolution of remaining indirect call slots

Date: 2026-12-27. OpenRow2 seeds and `llm_work.py check` remain authoritative; no names or seeds were changed.

## Method

On glifftop, I ran the i386 binary under Xvfb and gdb with scratch-only `LD_LIBRARY_PATH` symlinks. To get past an environment-specific eON failure, I forced the return value of `eON_SystemInfo::queryCPUForInfo` at `0x400B875` to 1. I then broke at `udev_InitializeLibrary` (`0x401E070`), finished it, dumped `0x4410A00..0x45254B4`, and captured the process mappings.

## Result

All **215 unique absolute call slots** are accounted for at runtime:

- **150** pointers are internal functions in `libGLdispatch.so.0.0.0`.
- **21** pointers are exact `libudev.so.1.7.12` functions, including `udev_new`, `udev_unref`, `udev_device_get_subsystem`, `udev_enumerate_scan_devices`, and `udev_monitor_receive_device`.
- **43** slots are null or uninitialized.
- **1** slot is game code: `0x4410A00 -> 0x4156420`, already named `FUN_04156420` in the OpenRow2 seeds.

The GLdispatch pointers are external library functions, but their internal addresses are not all present in the exported dynamic symbol table. They still are not Saints Row 2 functions.

## Conclusion

The remaining zword warnings about indirect calls are external library calls, not unresolved game control flow. The runtime pass found no new OpenRow2 function candidates and changed no names.

Artifact: `decomp/wave264_runtime_control_flow.json`.
