# Cold resident code in the 128K build (survey, 2026-12-04)

Question: which resident code runs rarely enough to move into a far-call module in bank 6 (like the hull fill and `spawnmod.asm`), to free bytes in bank 7, the bank 0 core and the bank 2 glue? Resident code space is the scarce kind (`docs/_memory_map_128k.md`: 0 + 13 + 15 bytes, 1 in bank 7; bank 6 has about 8.6 KB free for modules).

## Method

`tools/cover128.py` loads `flight128.sna` (the game in flight), presses a random key for 0.3 or 0.6 s and runs 2 s per chunk with a cpcxray trace on, 40 chunks (about 80 s of play, 8,500 distinct instructions, key mix as in `tools/exec_in_data.py`), and merges the executed instruction bytes. `tools/cover128_report.py` sets them against the sjasmplus listings of `commonxx.asm` and `common2x.asm` (code lines only: `db`, `dw`, `ds` are data) per region and per label.

## Result (one run, seed 1)

| Region | Code bytes | Executed | Never ran |
|---|---|---|---|
| bank 0 core `&1A40-&3F5F` | 6,908 | 3,359 (48%) | 3,549 |
| bank 2 `&8000-&A5FF` (glue, old code, direct drawing) | 6,185 | 1,573 (25%) | 4,612 |
| bank 7 `&C000-&FFFF` | 14,220 | 8,290 (58%) | 5,930 |

Never-run code by named group (the rest, about 10 KB, sits in routines named `SUB_ram_`, `LAB_ram_` and `loc_`, which the label grouping cannot classify):

| Group | Never ran | of |
|---|---|---|
| screen fills and circles (`ce2func*`, `LineFill`) | 1,150 | 1,579 |
| title and boot (`titleSpawnShip`, `titleArrows`, `bankInitGo`, `copyCharset`, `setupNewGame`, `Init_`) | 871 | 901 |
| spawning (`spawnCommand*`, `spawnItDrifting`, `chkSpawn*`) | 566 | 624 |
| launch, dock, jump (`launchSequence`, `DockingSequence`, `todoMisJump`, `chkLocalJump`) | 388 | 546 |
| disc and file menu (`discExit`, `loadFile`, `listFilecatalog`, `setFilemenuColors`) | 309 | 309 |
| explosions and effects (`peCloud`, `peDot`) | 297 | 1,336 |
| trade and inventory screens (`askBuyGood`, `Inventory`, `MarketPrices`) | 243 | 568 |

## After the scenarios (same day, `tools/cover128_scen.py`)

Launch from the docked snapshot, combat with planet and sun staged ahead (two Cobras, fire held), a forced kill (bit 4 of `ix+32`), a ram (a Cobra at z `&10` to `&30`), the game over flag, `EnterStation`, `todoMisJump` and `someHyperSpaceFunctions` called directly, the hyperspace key. 12,800 distinct instructions now.

| Region | Code bytes | Executed | Never ran |
|---|---|---|---|
| bank 0 core | 6,908 | 4,119 (59%) | 2,789 |
| bank 2 | 6,185 | 3,311 (53%) | 2,874 |
| bank 7 | 14,220 | 10,480 (73%) | 3,740 |

Reached now: a kill (`todo_killedsomeone`), the death sequence after game over, `DockingSequence` and `launchSequence`, the misjump entry (35 instructions, the rest of `todoMisJump` stays cold: the jump needs a target). Still not reached: the ram branch beyond its entry (`todoCollisionCheck`: the Cobra at that distance was not taken as a contact, so the damage code (`ApplyCollisionDamage`) is unchecked here), the galactic jump (`contGalacticJump`), the title and boot code (`bankInitGo`, `Init_`, `setupNewGame`: they need a boot from the disk, which a trace of 80 MB per 2 s makes impractical; they stay "title only" by reading the code), the file menu (`listFilecatalog`, `InputString`) and the trade screens (`askBuyGood`).

## The screen fills were not dead (disc scenario, same day)

My first reading was that the `ce2func*` fills (1,150 never-run bytes) are bitmap-build leftovers that the direct drawing makes dead. The check says no: the combat scenario never really drew a disc (the planet staged ahead made `todoDrawFilledCircle` return at once, `ddUpAddr` and `ddDownAddr` never ran). A scenario that calls the disc entries (`todoDrawFilledCircle`, `CircleEntrypoint1`, `clearCircle`) over all 16 flag values, three y, two x and two radii covers most of them: the never-run bytes in that group fell from 1,150 to 539 (bank 0 core now 4,873 of 6,908 code bytes executed, 71%). What still does not run: `ce2func43FillCompleteLinesinBM` (38 B, the bitmap filler of `circle_run_up`: probably dead with `DIRECT_DRAW`, to be proven by a reference check), `ce2func47FillCompleteLinesScrMem` and `ce2func54FillScreenLineWithFF` (60 B each, the screen-memory variants of the charts, not entered because the chart flag was not set), and a few small branches. Totals by group after all scenarios: fills and circles 539 B never ran (of 1,850), spawning 363 (of 624), title and boot 282 (of 901), disc and file menu 223 (of 341), trade screens 204 (of 568), launch, dock, jump 142 (of 583), explosion cloud 64 (of 1,336), unnamed 6,832 (of 21,110).

## What this does and does not say

- **Never ran in a random flight is not movable.** It includes branches of hot routines (`todoCollisionCheck`, `calculate_visibility`) and events the run never reached: no docking, no launch, no jump, no planet in view, no death. A routine can only move if every path through it is rare, and its callers must reach it by a far call that keeps the stack and the banks safe.
- **Some groups cannot move easily.** The disc and file code runs on the resident `discStack` with the firmware (`CAS_*` trampolines) and the lower ROM; a far call into bank 6 over that is fragile. The screen fills (`ce2func*`) draw the planet, sun and station discs in flight; the run had none in view, so their "cold" status is an artefact.
- **Likely movable (far-call module, runs on an event):** the spawn rules that are not per frame (`spawnCommand*`, drifting items; part of this is in `spawnmod.asm` already), the launch, docking and misjump sequences (each runs once per dock or jump, but they flip pages and touch the stack, so measure), the title ship selection and viewer code (title only), the particle cloud (`peCloud`, `peDot`, bank 2).
- **A realistic gain is about 1.5 to 2.5 KB** of the 3.8 KB in the named groups, at one far call (about 100 T-states) per use, against a module and call stubs that cost bytes too (the fill's `fillHullEntry` pattern: a 3-byte call plus the bank switch and stack move, about 30 bytes shared).
- One cargo-style stub (`spawnRockOrCargo`, 24 bytes) already lives in `glueFreeB`; more resident room would allow bigger features in place instead of squeezing (ram damage 30 to 40 bytes, speed-scaled fuel scoops, disk menu additions).

## Next steps

1. Widen the coverage further (done in part, see above): a kill and a ram that really happen (stage the ship in the crosshair with the laser aimed, or set bit 4 of `ix+32`), the game over flag, a jump with a selected system and fuel, the file menu and trade screens from `docked128.sna`.
2. Classify the unnamed ("other") routines by caller: follow `call` targets from the event handlers (`DockingSequence`, `launchSequence`, `someHyperSpaceFunctions`, `titleSpawn`) with `tools/` call-graph helpers or the listing.
3. Pick the first module: the title and boot code (871 bytes, runs only at the title) is the safest, then the spawn commands; for each: the entry stub, the bank 6 copy at boot (`bankInit`, like `spawnmod`), a test that the routine's behaviour is unchanged (md5 of the other three files, a behaviour test).
4. Only then reorder what is left (see the earlier remark: the bitmap build's dead branches are the other lever).
