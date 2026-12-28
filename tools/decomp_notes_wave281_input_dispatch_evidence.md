# Wave 281 — bounded input/message dispatch evidence

Status: BOUNDED_NOT_COMPLETE. This is address-based static evidence, not a
complete input/message reconstruction or a compiled behavioural proof.

## Evidence

- `0x00bfa000` iterates the two-entry callback table at `0x02346d18`, using the
  count at `0x0252a420`; the indirect call is at `0x00bfa029` and argument
  cleanup at `0x00bfa02e`.
- The window procedure contains message-range comparisons and a raw pointer
  table at `0x00bfa190` with targets `0x00bfa0fd`, `0x00bfa07f`, `0x00bfa0a5`,
  and `0x00bfa17a`.
- Callback `0x00c10cd0` uses raw target table `0x00c10d68` and byte table
  `0x00c10d78`; callback `0x00c1eff0` uses raw target table `0x00c1f110` after
  subtracting `0x201` from a stack dword.
- The project checker reports `queue empty` / `0 functions`. No naming proposal
  was created or accepted.

## Boundaries

Raw jump-table bytes do not establish exact Win32 message IDs, wParam/lParam
roles, key meanings, or source-level symbol identities. The full input/message
flow remains open. No original Windows release comparison or behavioural test
has been performed, so the compiled-proof task also remains open.

Machine-readable artifact: `decomp/wave281_input_dispatch_evidence.json`.
