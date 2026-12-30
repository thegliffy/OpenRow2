# Remaining OpenRow2 research priorities (2026-12-29)

The composed input work and the standalone diagnostic are bounded input/window
message reconstruction. They do not establish gameplay input consumption,
action mapping, a player controller, a live gameplay baseline, or the main game
loop. No total game-completion percentage is assigned.

## Priority 1 — gameplay input reader

Investigate ownership, readers, reset behavior, and relationships for the known
anchors: keyboard down/up records at `0x02348a80`/`0x02348980`, down/up counters
at `0x0252a574`/`0x0252a57c`, mouse storage at `0x0234f470`, callback table at
`0x02346d18`, and callback count at `0x0252a420`. Classify functions as producer,
consumer, reset, query, mapper, or controller before selecting new work.

## Priority 2 — frame execution model

Establish evidence for input processing, simulation updates, rendering, timing,
streaming, audio, and thread scheduling. Do not assume the window procedure is
the central gameplay update loop.

## Priority 3 — standalone input demonstration

`openrow-input-lab` is delivered as a deterministic native diagnostic using the
reconstructed core and a small host adapter. It runs without the original game
image, but remains limited to verified window-message/input-record behavior.

## Deferred candidates

Keep helper `0x00bf9f50`, camera precision work, and general ELF naming parked
unless they directly unblock gameplay input consumption, the frame model, or a
required standalone demonstration. Maintain a deferred dependency register
rather than expanding unrelated middleware investigations.

## Verification baseline

Fresh full regression on 2026-12-29: 20 local checks passed; 16/16 remote
differential suites passed; native CTest 5/5; six native mutations killed;
`openrow-input-lab` replay passed with eight events.
