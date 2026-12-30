# OpenRow2 Wine c0000005 diagnosis

Date: 2026-12-29. Host: glifftop. Investigation: read-only Coyote default-profile
one-shot; no original PE, Wine prefix, repository binary, or deployed artifact
was changed.

## Observed evidence

- Original PE: `/home/gliffy/.cache/zword-crosscheck-full/main-pe-full-disk.exe`.
  SHA-256: `a30f44419b81284b049120648730528da18ca10fe57e39c910c2061856cf69b0`.
- Fresh original launch: Wine 10.0, 20-second timeout, exit 5, unhandled
  `c0000005` at `0x7bd6561b`. The SEH trace records a write (`info[0]=1`) to
  address zero (`info[1]=0`) and the TLS directory address in `rsi`.
- The on-disk TLS directory at file offset `0xa66928` contains
  `AddressOfIndex = 0`. Wine's TLS-slot initialization writes through this
  pointer during process initialization, before import resolution and before
  the game entry point.
- Diagnostic log: `/home/gliffy/.cache/zword-wave299-composed/coyote-wine-seh.log`.
  SHA-256: `45a27fb0f36b43147e70410331f03d127f13a6f28779b2e3591fafbc52d557b6`.

## Falsification probe

Coyote patched only a temporary copy's TLS index pointer to a writable in-image
address. The copy no longer produced the NULL write fault, but then failed on
missing `binkw32.dll` and `DfEngine.dll` imports with status `c0000135`, exit 53.
Diagnostic log: `/home/gliffy/.cache/zword-wave299-composed/coyote-wine-tlsfix.log`.
SHA-256: `85a8da9cbb5bbda00bc70220e6055fc75bc0aeb98f41f2133411c400cc0a0f23`.
The temporary copy was removed.

## Conclusion and bounds

The supported root-cause hypothesis is the NULL TLS `AddressOfIndex` in the
reconstructed PE, causing Wine's process-initialization write to address zero.
The next gate is the missing import libraries. This is not a live boot or
 gameplay baseline. No fix was applied to the original PE or prefix. Safe next
steps are to repair the reconstruction's TLS index pointer and stage the two
import libraries under their expected names, then rerun the bounded launch and
record the resulting exit signature.
