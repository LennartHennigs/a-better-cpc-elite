# Memory map: the 128K build (branch `elite128`)

The 128K layout (RAM banks, the `&4000` screen window, the resident glue and what is free). The 64K game's map is in `_memory_map.md`; overview of the build: `_128k_version.md`; details and findings: `src/elite128/README.md`. Free-byte figures are measured from `work/elite128/c128.sym` (`tools/check_src128.sh` writes it).

## Gate Array and banking

- The 128K build (`src/elite128`, branch `elite128`) uses these banks: 6 = fill module and records at `&4000` (config `&C6`), 4 = `LARGEAXX` copy and mission overlays, 5 = `INDICATO` and the mission flight images (copied back by `bankLargeaxx`, `mxBankOverlay`, `mxBankFlight` at `&9C80`), 7 = the code block at `&C000`; its `README.md` has the findings. The interrupt (myVBL) runs on its own stack and can only call code in banks 0 and 2, or in bank 7 while a draw configuration (C1/C3) shows it.

- The CRTC/Gate Array fetch video only from the base 64K (banks 0-3). The RAM banking register (`&7Fxx`, `11xxxyyy`) changes what the CPU sees, never what is displayed, so the extra banks 4-7 cannot be shown.
  Source: [CPCWiki Gate Array](https://www.cpcwiki.eu/index.php/Gate_Array) ("The Video RAM is always located in the first 64K").
- Configs used by the double buffer: C0 = banks 0,1,2,3; C1 = 0,1,2,7; C3 = 0,3,2,7; C4-C7 = bank 4-7 at `&4000` with banks 0, 2 and 3 as in C0 (far calls: C6 for the fill module, C4/C5 for the bank copies, C7 at boot). C1/C3 show bank 7 at `&C000`, so code kept there stays visible while the CPU draws at `&4000` (bank 1 or 3);
  R12 `&1C` displays `&4000` (bank 1), `&3C` displays `&C000` (bank 3). C0 hides bank 7: code running there must be elsewhere, and interrupts are off.
- The port is write-only: the draw configuration is kept in `curCfg` (C1 or C3, `dbShown` is the one the CRTC shows); the transient far-call configurations are not recorded anywhere, so an interrupt that remaps must work out the configuration from the interrupted PC and SP (`src/elite128/CLAUDE.md`). Needs 128K; a 464/664 shows "128K CPC REQUIRED".
- The CPCWiki pages return 403 to `curl` and WebFetch; read them with Claude in Chrome (`get_page_text`).

## Layout (branch `elite128`; first measured 2026-11-12, glue and music rows updated 2026-11-21)

CPU view in flight (config C1 or C3; the flip alternates them). Free = bytes not used by anything built today. The zero runs of the parked block (`&0040-&1A3F` in flight, `&A600-&BFFF` docked) are not free: no run is written by flight, docking or launch (34 runs, 3100 bytes, 2026-11-21), but the firmware's disk code reads at least one docked run (`&B819`, 22 bytes) as state, so a marker there breaks the save (`tools/tests/test_parked_save128.py`).

| CPU address | RAM bank | What | Used | Free |
|---|---|---|---|---|
| `&0000-&003F` | 0 | vectors (`&0038` IM 1 -> `&2815`) | all | 0 |
| `&0040-&1A3F` | 0 | flight and on the title: the firmware's parked upper RAM (6.5 KB, mostly zero; `loadIndicator` swaps it with `&A600-&BFFF`, `loadLARGEAXX` restores it at docking); docked: `LARGEAXX` `&0840-&1A3F` (4608 B incl. the mission stub) | all | 0 (the parked zeros are not safe to reuse) |
| `&1A40-&3F5F` | 0 | `COMMONXX` core: variables, ISR (`&2815`), disc fill, indicators, trade code, player state `&38CB-&3A..` | all | about 18 B of pinned dead bytes (`loc_293F` 8, `unusedGet*` 10; the file names of the music are in use again since the title music) |
| `&3F60-&7FFF` (window) | 1 or 3 (C1/C3), 4/5/6 (far calls) | screen page A or B (8 scan line blocks of 2 KB: 1536 B pixels + 512 B gap); the gap holds the font and the old COMMON2X tables and code | all | 0 (the only free gap runs are the font, filled at run time) |
| `&8000-&805F` | 2 | `hullQ` (8 entries x 8) and `hullStack` (32) | all | 0 |
| `&8060-&9C6B` | 2 | stock `COMMONXX` code from the old `&7D5E-&9FFF` plus the filled-hull glue (`hullDraw`, queue, `bankInit` boot code `&98AC`, title selection) and the disc trampolines (`CAS_*` run the firmware on `discStack`, `&A400-&A4FF` in the unused first bitmap lines, because the game stack is in bank 7 and the upper ROM hides it) | all | **0** (glue ends `&9C80`, measured 2026-11-21; the mission bank table is fixed at `&9C80`). `bankInit` (`&98A3-`) is dead after `Init_`: its first 248 bytes are overwritten by the overlay of `lasersights128.asm` (laser sights, `musicState` and `musicHook` of the title music, the three spawn stubs; 231 of 248 bytes used, 17 free; the slot in the data stage holds 256): new resident code goes there or into a far-call module |
| `&9C80-&9D8D` | 2 | mission bank routines (`mxBankTable` `&9C80/&9C83`), flip stubs (`dbFlipTail`, `dbIsr`, `dbCopy`), `hullFindType` | all | **13** (pad before `&9D9E`) |
| `&9D9E-&9FFF` | 2 | flight tail: the mission image in use (default 143 B, C 593, T 585, S 337, R 261, P 245), slot 608 B, must end at `&9FFE` | 608 for the largest | **15** with the largest image, 465 with the default one |
| `&A000-&BFFF` | 2 | **bitmap build** (`DIRECT_DRAW` off): off-screen bitmap (128 lines x 64 B), wiped every frame; `&9FFE-&9FFF` and the bytes below `&A000` take the interrupt's push | all | 0 |
| `&A000-&A5FF` | 2 | **`DIRECT_DRAW`**, permanent (COMMONXX is loaded there; nothing swaps it): `&A000-&A472` `direct_draw.asm` (the line clip at `&A19B`, the fill's edge clip `ddClipEdge` at `&A375`), `&A473-&A577` `explode.asm` (particle explosions, `PARTICLE_EXPLOSION`; its variables sit in the fill's variable page at `&A640-&A644`), **`&A578-&A57F` `hullFillKeepIY` (8 B, no free byte left)**, `&A580-&A5FF` docked disc stack (`discStackTop &A600`; catalogue, save and load use less than the 128 bytes) | all | **0** |
| `&A600-&BFFF` | 2 | **`DIRECT_DRAW`**, flight only (docking, launch and the dashboard stash `&AE00-&BDFF` overwrite it): `&A600` fill variables (`+0x1C-+0x3B`: vertex numbers, clamp counter, true points, the edge pieces of `ddClipEdge`), `&A700-&B6FF` fill tables, `&B700` record buffer, `&B800-&BB97` hull fill module (952 B, slot `&3C0`) (`fillFetch` reinstalls them), then about 1.1 KB free until `&BFFF` that must be re-installable too | all | about 1,250 flight-only |
| glue, `DIRECT_DRAW` | 0/2 | the old copy loop (176 B), `ClearBitmap` body (31 B) and `drawViewportFrame` body (37 B) are free: `glueFreeA` (holds `dbPend` and the latch code and `laserSfx`, 71 B since 2026-12-02: about 85 B left), `glueFreeB` (24 B taken by `spawnRockOrCargo`, `SPAWN_CARGO`, 2026-12-04: 7 left), `glueFreeC` (`ramHit`, `RAM_DAMAGE`: 36 of 37 B used, 2026-12-04) | all | **about 160** |
| `&C000-&FFFF` | 7 | code block (15,870 B of the stock `&3F60-&7D5D` plus title tables), `MainStackNStrings` `&F39B` (game stack grows down into the block's tail) | 16,383 | **1** (the slot `&DF02-&EF01` is the flight-only 4 KB that the title music overlays: loaded at boot, `NOTMUSIC.BIN` puts the flight code back at the title exit) |

Banks not visible at once (mapped over the window by `out (c),c`, never while the stack is in them):

| Bank | Content | Used | Free |
|---|---|---|---|
| 4 (`&4000-&7FFF`) | `&4000-&48FF` four docked mission overlays (4 x `&240`, largest C 561 B), `&4900-&5AFF` copy of `LARGEAXX` (4608 B, copied to `&0840` at every docking) | 6,912 B | **9,472 B** (`&5B00-&7FFF`) |
| 5 | `&4000-&4FFF` seven special cargo overlays (J-O and Q, slots of `&200`, slot = letter - `J`; loaded in front of INDICATO by the same file), `&5000-&5FFF` `INDICATO` (dashboard graphics, 4096 B), `&6000-&7EDF` 13 flight images (default, packs 1-7, C P T S R: 13 x `&260`), loaded from the one file `INDICATO.BIN` | 15,840 B | **544 B** (`&4000-&4FFF` 4,096, `&7EE0-&7FFF` 288) |
| 6 | `&4000-&45DB` fill module + flip code (1,489 B built, copy length `&600`), `&4600-&4833` spawn module and table (`spawnmod.asm`, copied by `bankInit` from `STAGE+0x3000`), variables `&4F00`, tables `&5000-&5F00` (built by `fillInit`), `&6000-&6534` hull records (1,333 B) | about 5,700 B | **about 8,600 B** (`&45DC-&45FF`, `&4834-&4EFF` 1,740 incl. up to 47 B to the copy limit, `&6535-&7FFF` 6,859) |
| 1 / 3 | the two screens (the CRTC shows one, the CPU draws the other) | 32 KB | 0 |

Totals: 128 KB; **about 27.5 KB free**, all of it in banks 4-6 (data only: code that runs must sit in bank 7, the resident part of bank 2, or be a far-call module like the fill). Code space is the scarce kind: **0 + 13 + 15 resident bytes, 6 (up to 14) in the overlay on `bankInit`, and 1 byte in bank 7**, plus about 2.3 KB of module code space in bank 6 (reachable only through `fillHullEntry`-style far calls with the resident stack).

Why it matters: (1) the resident glue has no byte left before the fixed mission table (and 13 B before the flight tail), a new language needs its text tables (data) in banks 4-6 and a small copy or pointer switch in the resident part; (2) a mission overlay slot is 576 B with the largest at 561 (15 spare), so longer German or French mission texts need bigger slots (the slots can grow: bank 4 has 9.4 KB free, but the docked stub area in `LARGEAXX` `&17FD-&1A3F` is the real limit: it is 0 B spare); (3) the flip's per-frame copy costs time, not space.

## Overlay slots, ram damage, moving scoops (2026-12-04)

- **Overlay block in bank 5 (`&4000-&4FFF`, slots of `&200`):** slot 6 now holds overlay B (the quantity prompt of the buy and sell screens ("Quantity?", the free hold, Y = the most), `missions_overlay_b.asm`, 223 of 512 bytes (the padding of the old prompt routine holds `bgErrFirst` and `jobWTest`, 6 bytes spare), slot letter `P` for `jobOverlay`; the build script puts tag B in slot 6). Slots: J K L M N O at 0-5, B at 6, Q at 7. Overlay L (the jobs menu) is 471 and M 412 of 512 bytes (2026-12-05; the `W` / `Job?` chart code lives in M).
- **Resident:** `ramHit` in `glueFreeC` (36 of 37 bytes, `RAM_DAMAGE`), `scoopMoving` in the pad in front of the flight tail (10 bytes, `SCOOP_MOVING`, the pad is full now), `spawnRockOrCargo` in `glueFreeB` (24 of 31). `MarketBuyGoods` and `ApplyCollisionDamage` / `ScoopFuel` have hooks of the same size as the lines they replaced.

## Special cargo (2026-12-03)

Layout record of `SPECIAL_CARGO` (diary and formulas: `CHANGELOG_128K.md`, `docs/_special_cargo_plan.md`):
- **Overlays:** `INDICATO.BIN` is loaded at `&4000` now (`bankInit` unchanged except the load address): bank 5 `&4000-&4FFF` holds the overlays in slots of `&200` (J, K, L, M, N, O at slots 0-5, Q at slot 7, slot 6 free), `&5000` INDICATO, `&6000` the flight images. `jobOverlay` (commonxx glue, `glueFreeA`) copies 512 bytes from the slot to `mxOverlayBase` (`&183D-&1A3C`, the end of the `LARGEAXX` tail) with port `&7FC5`; interrupts off while the bank is mapped.
- **Resident glue** (`glueFreeA`, the old copy loop, 176 bytes shared with the laser sound): `jobDockHook`, `jobStatusHook`, `jobKeyHook` (entered by `jp` from `SUB_ram_2a70`, whose first 5 bytes became `jp jobKeyHook / nop / nop`), `jobOverlay`; 1 byte spare. `killHook` (hull glue region, 0 spare) ends in `call placeCursor / jp jobStatusGate`; `jobStatusGate` sits in the 10-byte padding of `printViewPortLabel` (`common2x.asm`) and also stands for one `call placeCursor` of the Inventory. All size-neutral: no label moved, the save key is unchanged.
- **Scratch** (docked disc stack area, menu only): `&A580-&A5C7` 9 records of 8 bytes, `&A5C8` the record being inserted, `&A5D0-&A5D7` counters and aliases, `&A5D8-&A5FB` the price table (4 bytes per line), `&A5FC-&A5FF` flag and price scratch (`job_defs.inc`, with assertions).
- **Save:** the job is 7 bytes at `&3928-&392E`, the dead saved sun position (`saveGame` no longer copies `posDataSun` there; 2 bytes of the 9 are free): x, y, jump counter at acceptance, reward byte (bit 7 = illegal), check byte (xor of the first four and `&A5`), jumps m, tons. The 104-byte save and its key are unchanged.
- **Flight rule:** an overlay copy over `&183D-&1A3C` in flight would overwrite parked data: the commander page and Inventory go through the docked-only gate (`todoUnknownStatusFlags == 0`).
