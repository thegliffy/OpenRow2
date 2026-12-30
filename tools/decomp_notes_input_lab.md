# Standalone OpenRow2 input lab (2026-12-29)

Build target: `openrow-input-lab` in `src/input/CMakeLists.txt`.

Run:

```
cmake -S src/input -B <scratch-build> -DBUILD_TESTING=ON
cmake --build <scratch-build> --target openrow-input-lab
<scratch-build>/openrow-input-lab
```

The program uses a small host event adapter and the actual reconstructed
`composed_input` implementation. It does not load or require the original game
image. The deterministic replay contains eight events and prints the event log,
record counts, mouse scalar, focus, callback count, and `status=ok`.

Fresh test result: `tools/test_input_lab.py` passes. Observed summary:
`events_replayed=8`, `down_records=4`, `up_records=1`, `mouse_scalar=11`,
`focus=1`, `callbacks=2`.

This is a window-message/input-record diagnostic only. It does not claim
 gameplay input consumption, logical action mapping, player control, or a live
gameplay demonstration. Host adaptations are confined to the event adapter;
reconstructed core behavior remains in `src/input`.
