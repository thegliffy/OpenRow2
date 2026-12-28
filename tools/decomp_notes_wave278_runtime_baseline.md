# Wave 278 — deterministic bounded main-PE runtime baseline

Status: PASS for the bounded verifier. This is static evidence from the recovered
main PE and mapped dump, not a repeatable live trace, a complete function census,
or a behavioural comparison.

## Command

Run on glifftop:

```sh
python3 /home/gliffy/.cache/zword-wave275/wave278_runtime_baseline.py
```

The command exited `0`; its JSON output was copied to scratch and parsed with
`python3 -m json.tool`. The repository checker remains authoritative and its
12 tests pass. No OpenRow2 names or seeds were changed.

## Verified facts

- Disk PE SHA-256: `a30f44419b81284b049120648730528da18ca10fe57e39c910c2061856cf69b0`.
- Runtime dump SHA-256: `963781dced3df2a860eea2603648c2fdf1d373ee9144e8e213f4bda16d7e5e98`.
- Disk size: `12,136,448` bytes (`0xb93000`); dump size: `51,744,768` bytes
  (`0x3159000`).
- PE32/i386, image base `0x00400000`, entry RVA `0x0089e22e`, preferred entry
  VA `0x00c9e22e`.
- Runtime dump offset is `runtime_VA - 0x00400000`; disk raw offsets are not
  interchangeable with runtime offsets for virtual-only `.data` bytes.
- The callback count at `0x0252a420` is `2`; the table at `0x02346d18` contains
  `0x00c10cd0` and `0x00c1eff0`.

## Boundaries

The verifier asserts exact hashes, PE fields, section-table fields, entry bytes,
callback count, and callback pointers. It does not establish exact source-level
symbol identity, original Windows release equivalence, complete input semantics,
or a compiled subsystem. The execution-model, type-recovery, input-flow, and
compiled/behavioural phases remain open.

Machine-readable artifact: `decomp/wave278_runtime_baseline.json`.
Verifier: `tools/wave278_runtime_baseline.py`.
