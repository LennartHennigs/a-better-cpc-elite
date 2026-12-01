# Memory needs: what the features cost and where a new one could go

Written 2026-11-30. The room that is left in every tail, flight image and overlay is **measured** by `tools/image_map.py` into `docs/_image_map.md`: read the numbers there (they change with every build) and use this file for the *needs* and the rules. Numbers marked "estimate" are plans, not measurements.

## Where code can live

| Build | Place | What it means |
|---|---|---|
| 64K | tail of `COMMONXX` (`&9D9E-&9FFD`) | the only free code space at flight time. With missions it holds one flight image of at most 608 bytes, chosen at each launch: **a feature that every launch needs must fit in the room of every image** (the smallest rooms are C and T with 0 and the packs 6 and 5 with 21 and 33). Without missions (English original or enhanced, German, French) the tail is free zeros, no images |
| 64K | end of `LARGEAXX` (`&1714-&1A3F`), docked only | the mission stub, the sell-all key and one docked overlay (C and P have 3 and 8 bytes left) |
| 64K | `&1FD2-&1FF0` (`unusedViewBorderFill`, 31 bytes, holds `dustPlotPixel` and `mxPodHook`) | 10 bytes left, always resident |
| 64K | resident code | full: every byte is in the default build and the save key (104 bytes at `EquipShip`) must not move |
| 128K | bank 2 permanent block `&A473-&A57F` | resident always, docked and in flight: 8 bytes left (explosion cloud) |
| 128K | bank 2 flight-only `&A600-&BFFF` | holds the hull fill tables and module; `&BB05-&BFFF` is free in flight but overwritten by every dock and launch, so it needs an install-on-demand copy like `fillFetch` |
| 128K | bank 6 (`&4000-&7FFF` through far calls) | modules with their own stack and pixel plot: about 2.3 KB of code space (hull fill, spawn rules); the data banks 4 to 6 have about 27 KB free for data only |
| 128K | bank 7 (`common2x.asm`, `&C000-&FFFF`) | 44 bytes before `&FFFF`, hidden in configuration C0 and C6 |
| 128K | overlay on `bankInit` (256 byte slot) | laser sights, music hook, spawn stubs: 6 to 14 bytes left (`docs/_memory_map_128k.md`) |
| 128K | glue (`commonxx.asm` up to `&9C80`) | 0 free; `glueFreeA/B/C` (about 156, 31 and 37 bytes) are free with `DIRECT_DRAW` |

Rules that decide where something may go: code at flight time only in the places above; nothing in the zero runs of the parked block `&0040-&1A3F` (their content depends on how the game was started); `&9FFE-&9FFF` never; a bank 7 label that moves drags every `equ` line and the trainer row (`gen_equs.py`, `sync_equs.py`, `cheat128.py --write`); the 64K default build must stay byte for byte the original, so every addition sits behind a flag (`check_src.sh` allows the slots).

## What costs memory today

Measured on 2026-11-30 (the generated map has the live figures):

| Feature | Build | Bytes | Where |
|---|---|---|---|
| Vector table, launch code, kill count | 64K missions | 150 in every image | tail |
| Spawn variance | 64K missions | 125 (62 in packs 3, 4 and 7), 0 in C and T | tail, every image |
| Hull data of a ship pack or the Constrictor | 64K missions | about 250 to 360 | its own image |
| Laser sights | 64K enhanced | 108 (128 block without missions) | tail, or the shared head of every flight image with missions (since 2026-12-01) |
| Ring explosion (`todoDrawExplosions`) | 64K and 128K | 100 and 102 | resident code |
| Direct drawing (`direct_draw.asm`) | 128K | 1139 | bank 2, `&A000-&A472` |
| Hull fill module | 128K | 952 of a 960 byte slot | bank 6 image, copied to bank 2 `&B800` in flight |
| Particle explosion cloud (`explode.asm`) | 128K | 261 | bank 2, `&A473-&A577` |
| Spawn rules (`spawnmod.asm`) | 128K | 576 of 576 | bank 6, staged by `bankInit` |

## What a planned feature would need

| Feature | Build | Need | Fit today |
|---|---|---|---|
| Particle explosions | 64K | about 250 bytes (the 128K module is 261, the plot into the linear bitmap is a little simpler); the ring routine (100 bytes, resident) can go, and its place can hold the three small hooks (about 90 bytes), which leaves about 170 for the cloud itself | English original (608) and enhanced (454): yes. German original (280): yes; German enhanced (174): barely; French: no (193 and 26). Missions and expanded: only the images 0 (299), P (194) and R (178) have 170; S, the packs and C and T do not, and the cloud must exist in every image |
| Station z margin for docking (no empty frame before the tunnel; done on the 128K build) | 64K | 13 bytes (`TryScoopGood`; the 64K routine has the same shape, not looked at) | not looked at |
| Ship scanner (buy item) | 128K | 300 to 350 (estimate: bank 6 module plus a hook in the `bankInit` overlay) | bank 6 has room; the overlay slot has 6 to 14 bytes |
| Clouds at the vertices of the ship (phase 2) | 128K | about 100 to 150 more (estimate) | the permanent block has 8 bytes: it needs the cloud moved to flight-only space with its own staging block |
| The 11 original BBC ships | 128K | about 300 resident (23 byte headers and table entries) plus about 1.5 KB of vertices and 0.9 KB of fill records in banks (estimate, `docs/_todo_notes.md`) | the data fits in banks 4 to 6; the resident part needs the `bankInit` boot code (about 330 bytes) moved to the bitmap area |

## Ways to make room

- 64K: replace the ring explosion (100 bytes); a flight image can be loaded in pieces only if the launch code learns to; the packs carry 250 to 360 bytes of hull data that could be shared between packs (hulls that appear in two packs).
- 128K: move the hull fill's edge clip (254 bytes) out of the permanent block into flight-only space; compute the column and mask tables instead of storing them (about 0.75 KB, the cost per span is not measured); move the dashboard stash into bank 6.
- Any build: look at `docs/_image_map.md` first, then size the feature against the **smallest** room of the places it has to live in.
