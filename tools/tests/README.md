# tools/tests/

Test scripts that drive the game in the **cpcxray** emulator (headless, through its MCP server). They check one routine or feature each: a hook, a mission, a flight image, a screen. They are not unit tests of Python code. For the byte-exact check of the source, use `bash tools/check_src.sh [de|fr]` (or `make check`).

## Running everything

```bash
make test        # rebuilds the disks, then check_src (en, de, fr), test_saves and test_disks; about a minute, no emulator
make test-emu    # the cpcxray tests that print ALL OK (builds and copies the disks itself); several minutes
python3 -I tools/tests/run_all.py [--host] [--emu] [--only NAME ...]
```

`run_all.py` prints one line per test and exits non-zero if any failed. The screenshot and probe tests (`test_star_occlusion`, `test_station_screens`, `test_keydelay`, `test_cloak_asp`, `test_flight_hull`, `test_trumbles_screens`, `test_parked_*`) have no pass/fail and are run by hand.

## Host tests (no emulator)

| Test | Checks |
|---|---|
| `test_disks` | every disk in `build/`: only `.BAS`, `.TXT` and saves visible in `CAT`, valid AMSDOS headers, no block on an odd-sector track, the needed files present, the save key unchanged against the original game of that language |
| `test_saves` | the four build keys (UK, French, German and the 128K build's from `src/elite128`), the saves of the original disks decode with their own key and not with another, decode and encode round trip, German to UK to German conversion, every save to the 128K key and back |

## Running one emulator test

```bash
export PATH="$HOME/.local/bin:$PATH"
cd work/xray                      # the scripts use relative paths (output/, disk/, config/)
~/.local/share/uv/tools/cpcxray/bin/python -I ../../tools/tests/test_NAME.py [args]
```

- Use cpcxray's own Python (above), not the system one: it has the `mcp` package.
- Most tests assemble from `src/` when they start, so do not edit `src/` while one runs.
- Most need a built disk copied by hand into `work/xray/disk/` (the build scripts no longer copy there) and the snapshot `work/xray/output/firebird_in_flight.sna`. The header of each script says what to build first.
- Long runs: start them in the background and poll the output; the foreground stops at two minutes.
- Output goes to `work/xray/output/` (screenshots, snapshots); the tests print the result.

## The tests

| Test | Checks | Needs |
|---|---|---|
| `test_mission_hook` | the docked mission stub and the Constrictor and plans overlays | mission disk |
| `test_mission_flight` | `mxSpawnCheck` (Constrictor spawn) and `mxKillHook` | mission disk |
| `test_flight_hull` | spawns the Constrictor and shows it (also a tool for looking at any hull) | mission disk |
| `test_plans` | the flight side of the plans mission (Thargoid and Thargon spawn, energy unit) | mission disk |
| `test_stolen_ship` | the stolen police ship (spawn at Birera, stages) | mission disk |
| `test_rocks` | the asteroid mission (spawns, kill countdown) | mission disk |
| `test_trumbles`, `test_trumble_sprites` | the Trumbles image: breeding, heat death, inventory line, the sprites | mission disk |
| `test_trumbles_screens` | a watch, not a test: one Trumble, then jumps (the game's own arrival code) up to a swarm, screenshots at four stages (`output/trumbles_*.png`) | mission disk |
| `test_launch` | the launch picker (docked stub, `&1811`) puts the right flight image in the `COMMONXX` tail | mission disk, same flags as the disk (`-DENHANCED -DTITLESEL -DTRAFFIC -DMISSIONS`) |
| `test_ship_packs` | the ship pack hook hands out the extra hulls about half the time | in-flight snapshot, any disk |
| `test_spawnvar` | spawn variance on the 64K build (`-DSPAWN_VARIANCE`): hostile start ranges, none in the rear cone, traders and the Viper stock, packs start on the leader's point (images 0 and 1; scattered in image 3), image C keeps the stock corner; `ALL OK` line; in `run_all.py --emu` | in-flight snapshot, any disk |
| `test_sellall` | the A key of the sell menu | mission disk (or a disk as argument) |
| `test_title_ships` | title-screen ship selection | `build_dsk.py` disk (`elite_rebuilt.dsk`) |
| `test_station_screens` | screenshots of the docked screens with the `-DENHANCED` changes | rebuilt disks (`en`, `de`, `fr`) |
| `test_star_occlusion` | stars are not drawn over the planet or sun (`off`, `far`, `sun` as arguments) | in-flight snapshot |
| `test_keydelay` | key pre-delay, stock against `-DENHANCED` | Firebird disk copy |
| `test_cloak_asp` | is the cloaking-mission Asp visible (view and scanner) | Firebird disk copy |
| `test_parked_ram`, `test_parked_save` (`BUILD=128` for the 128K build, config and zero-run helpers in `parked_common.py`; `test_parked_save128` drives the 128K file menu instead, `RUNSEL=a:b` marks only some zero runs) | probes: is the zero space in parked firmware RAM really unused, and what survives a disk save. The result is "do not put code there" (`docs/_memory_map.md`); kept as evidence. | Firebird disk copy |

## 128K tests (branch `elite128`)

Run from `work/xray` with absolute script paths (in this worktree `work/xray` is a symlink to the main checkout). They need `build/elite128.dsk` copied to `work/xray/disk/elite128.dsk` (or `DISK128=...`); `python3 -I tools/tests/run_all.py --emu128` builds the disk and runs `packs`, `ship_packs`, `sellall`, `escdigit`, `filemenu`, `music`, `tools`, `spawnvar` and `laserkeys` (the ones with an `ALL OK` line); the rest are screenshots and probes, run by hand. Flight tests start from `output/flight128.sna` (`test_flight128.py 3`), launch and docking tests from `output/docked128.sna` (`snap_docked128.py`; regenerate it after any code change).

| Test | Checks |
|---|---|
| `test_boot128`, `snap_docked128`, `test_flight128` | boot to the title, a docked snapshot for the quick tests, launch and fly (the snapshots the others start from) |
| `test_station64` | stages the station close up and turning in the 64K game (from `output/firebird_in_flight.sna`) and saves eight pictures, `test_station64.py OUTDIR`: a look at the stock distortion of big hulls (`docs/_todo_notes.md`); not pass/fail |
| `test_spawncargo128` | `spawnRockOrCargo` (`SPAWN_CARGO`): canister + pod about 1/16 of the asteroid spawns, pod 1/128 (ALL OK; needs a fresh `flight128.sna`) |
| `test_ramscoop128` | `RAM_DAMAGE` and `SCOOP_MOVING`: `ApplyCollisionDamage` for four hulls at four speeds against the formula, the scoop at speed 0 and 10 (ALL OK; needs a fresh `flight128.sna`) |
| `test_buymax128` | the Y key at the quantity prompt buys the most (rich, stock-limited, poor, no free hold) and at the sell screen sells all of the good, Esc and X leave, the goods listed with Enter all start with a capital; needs a fresh `docked128.sna` (`snap_docked128.py`), the key taps are short on purpose |
| `test_explodeview128` | an explosion cloud belongs to the view of the kill: shows in front, absent in the rear view, back in front (ALL OK; needs a fresh `flight128.sna`) |
| `test_sun128` | the sun close to the ship (z high byte &40 to &F0): the game must still run (interrupt vector, `myVBL`, program counter); the crash of 2026-12-04 (ALL OK; needs a fresh `flight128.sna`) |
| `test_hypercount128` | the hyperspace count in the header corner (128K): on the galactic chart in flight every sample of its cell is exactly one digit (a pile-up of digits fails), the digit changes while it counts down, the front view shows it |
| `test_trainer128` | `RUN"TRAINER` end to end on the 128K disk: the question order, then the typed cash and kills (and the Enter defaults, 10000 Cr and 0 kills) are the commander's values in the game |
| `test_laservertex128` | IY kept by the filled-hull draw (the enemy laser's gun vertex came from a clobbered IY; ALL OK; needs a fresh `flight128.sna`) |
| `test_fill128`, `test_hulls128`, `test_order128`, `test_views128` | the polygon fill in bank 6, every hull type, draw order, the other views |
| `test_frametime` | frame time of the flight loop in one scene, any build (symbols from a sym file, `--phases`/`--marks` stop at routines and print the time between them, `--clean` empties the ship slots, `--poke ADDR=HEX` moves things, `--ship TYPE`); 64K: `Elite_UK_Firebird_cracked_trainer.dsk` + `output/firebird_in_flight.sna` + `work/elite128/c.sym`, 128K: `elite128.dsk` + `output/flight128.sna` + `c128.sym`; `elite64.dsk` needs its own flight snapshot |
| `test_flip128`, `test_isrjitter128`, `test_soak128` | page flip (banks equal after each flip), raster split jitter, soak with a reset breakpoint |
| `test_ship_packs128` | `test_ship_packs.py` with `BUILD=128` (a two-line wrapper): the pack hook on the 128K build: each pack's flight image at `&9D9E`, the extra hull about half the time, types 8, 15 and 18 untouched (needs `output/flight128.sna`) |
| `test_launch128`, `test_mission128`, `test_packs128` | flight image copied from bank 5, mission overlays from RAM, the random ship pack per launch |
| `test_titleships128`, `test_viewer128` | the title ship selector, `RUN"SHOWSHPS` |
| `test_spawnvar128` | spawn variance (`spawnmod.asm`): 60 spawns per case of the hostile types (ranges, none in the rear cone, some behind), traders and the Viper unchanged, 120 asteroids (heading towards the player, orthonormal frame), packs stay together; `ALL OK` line, not in `run_all` yet |
| `test_scenes128` + `compare_scenes128` | DIRECT_DRAW against the bitmap build, picture for picture: `test_scenes128.py DISK OUTDIR` (cpcxray python, from `work/xray`) plays the same script on two disks (docked screens, a launch, a staged Cobra, a chart trip and a rear-view trip in flight); `compare_scenes128.py DIR_DIRECT DIR_BITMAP` (system `python3`, PIL) compares pen numbers: docked screens must be identical, flight scenes may differ by a few dozen pixels (dust, the Cobra's turn, the scanner blip, which follows game time), and the dashboard must survive the chart trip. The bitmap disk: comment out `DEFINE DIRECT_DRAW` in `config.inc`, `check_src128.sh` and `build_dsk128.py`, copy `build/elite128.dsk` away, restore the line. Manual, not in `run_all.py` |
| `test_lines128` | the exact line clip (`ddClipLine`): `SUB_ram_7c45` (wire, high plane bit) and `drawLaserLine` (low plane bit cleared) for 800 lines (both ends on the view, random with magnitudes up to 255, laser fire as `drawEnemyLaser` sets it); every pixel on the view proper must lie within 2 pixels of the ideal line and reach within 3 of both visible ends; `test_lines128.py disk/elite128.dsk` (cpcxray python, from `work/xray`, about 3 minutes); `ALL OK` |
| `test_fillclip128` (in `run_all --emu128`) | the hull fill's clip (`ddClipEdge`, `clipEdge`): stages the station so that the module is installed, runs `fillDraw` on 150 random triangles (vertices up to 254 pixels out) and compares every row with the exact clipped triangle (within 2 pixels, shallow edges as a band); `test_fillclip128.py DISK [N]`, `ALL OK` or `FAIL`, reports triangles missing (culled on clamped vertices). The stock build fails 127 of 133. Direct disk only. |
| `snap_flight64` (not in `run_all`) | makes the 64K flight start state for the German and French stock games, like `output/firebird_in_flight.sna` for the English one: boots a copy of the original disk (`disk/Elite_DE_cracked.dsk`, `disk/Elite_FR_firebird.dsk`), N, Space, F1 and saves `output/flight64_de.sna` / `flight64_fr.sna` and pictures. `snap_flight64.py de|fr`. |
| `test_lines64` (`lines64_clip` in `run_all --emu`: the English game with `clip`) | the 64K line routine: 600 wire lines (`SUB_ram_7c45`) and 200 laser lines (`drawLaserLine`) drawn into the buffer at `&A000` and checked against the ideal line (every pixel within two of it, both visible ends reached, a line that misses the view draws at most two pixels). From `output/firebird_in_flight.sna`; with `clip` every byte the `-DEXACT_CLIP` build changes is written into memory first. Stock clipper: 775 of 800, exact clip: 800 of 800. `test_lines64.py [en|de|fr] [clip]` (de and fr from the snapshots of `snap_flight64.py`), `ALL OK` or `FAIL`. Direct disk only. |
| `test_dock64` (`dock64_margin` in `run_all --emu`: the English game with `margin`; without it the test fails on the stock game, which is the finding) | the 64K side of `test_dock128` (`test_dock64.py [en|de|fr] [margin] [SPEED]`; de and fr from `snap_flight64.py`, `margin` writes the `-DEXACT_CLIP -DDOCK_MARGIN` bytes into memory first): the station head on at speed 30 from `output/firebird_in_flight.sna`, the picture counted in the buffer at `&A000` when `transferBuffertoScreen` is entered; lists the empty frames (picture at 6340 pixels or less) before `EnterStation`. Measured 2026-11-30: two (z `&C8` and `&AE`). `test_dock64.py [SPEED]`, `ALL OK` or `FAIL`; saves `output/dock64_docked.png`. Direct disk only. |
| `test_dock128` (in `run_all --emu128`) | the docking approach: stages the station head on (nose towards us, station flag set, no roll) and flies into it frame by frame at speed 30; prints z and the pen 2/3 pixel count of each drawn frame; the last frame drawn before `EnterStation` must show the station (at least 80% of the best of the five frames before it), not an empty view; saves `output/dock128_docked.png`, the first docked screen, which must be looked at (a fix that passed the pixel check left it corrupted). `test_dock128.py [SPEED]`, `ALL OK` or `FAIL`. Direct disk only. |
| `test_multihull128` (in `run_all --emu128`) | the 128K hull queue: stages the station head on (nearest, slot 0) and a second ship farther away with another orientation (slot 1, built last) and reads the fill record and vertex buffer of the station: its entry face (group 0) must be front facing. Fails on a build that makes the ship calculation table when a hull is queued instead of when it is drawn (the station is then rotated with the other ship's matrix). `test_multihull128.py`, `ALL OK` or `FAIL`. Direct disk only. |
| `test_explode128` (in `run_all --emu128`) | particle explosions: spawns a ship in each quadrant of the view, sets the kill bit, runs 20 frames: the slot must live 13 frames in the exploding state, then the kill accounting runs, and at frame 2 of the cloud the new pen 0 pixels (the dots) must lie in the ship's quadrant (at least 12, twice any other quadrant); screenshots `output/explode128_<quadrant>.png`. `test_explode128.py [TYPE]`, `ALL OK` or `FAIL`. `test_explode128rear.py` (also in `run_all --emu128`) does it in the rear view (ships behind the player, the cloud on the mirrored side). Direct disk only. |
| `test_fillhull128` (in `run_all --emu128`) | the same fill on a real hull: stages the station at z = &600, &300, &220, &1A0 (three poses each), takes its real vertices and triangle record at a `handleEntitys` stop, makes every triangle solid, runs `fillDraw` and compares the picture with the union of the exactly clipped front facing triangles; the differing pixels must stay under 1% (this fill: 0.000-0.002, the stock fill up to 0.087). `test_fillhull128.py [DISK [MAXRATIO]]`. Direct disk only. |
| `test_station128` | stages the station close up and turning (z, roll rate, orientation written at a `handleEntitys` stop) and saves ten pictures, `test_station128.py DISK OUTDIR [Z]`: a look at the stock distortion of big hulls, direct build against bitmap build; not pass/fail |
| `test_discs128` | the disc routine (planet, sun) on the direct and the bitmap build for 320 placements around and across the view edges: the view must be identical (lines 1-126); `test_discs128.py DIRECT.dsk BITMAP.dsk` (cpcxray python, from `work/xray`, about 4 minutes); the bitmap disk as in `test_scenes128`; `ALL OK` |
| `test_direct128` | DIRECT_DRAW (`direct_draw.asm`, `fillhull.asm`): `scrRowAddr` for all 128 lines, `plotYStep` down and up with the clamp at lines 127 and 0, the hull fill reinstalled after `&A600-&BDFF` is overwritten (the ship is drawn again), `dbWaitLatch`; starts from `output/flight128.sna`; `ALL OK`, or `ALL OK (skipped: ...)` when `config.inc` has no `DIRECT_DRAW` **Known failure (2026-12-05):** step 4 fails on `main` too (`TODO.md`). |
| `test_lasersound128` | `laserSfx` (`LASER_SOUND`): types 1-4 (and 0, 9 = mining) copy E, D, period and the `dec hl`/`inc hl` opcode into effect 4, BC and DE kept, effect bit set; from `output/flight128.sna`; `ALL OK` or `ALL OK (skipped: ...)` |
| `test_specialcargo128` | special cargo jobs (`SPECIAL_CARGO`), from `output/docked128.sna`: M at the buy prompt runs overlay J, the menu (lines, distance, legality, order) equals `tools/special_cargo_model.py`, accepting a job takes the fee, stores the state with its check byte and raises the legal status; W then a digit at the menu opens the galactic chart on that line's destination; the dock hook (overlay N) leaves a job with time left alone, fails one after 8 jumps and pays one at its destination; nothing past `&1A3F` written. `ALL OK` |
| `test_jobsave128` | a special cargo job survives the disk menu's save and load (the five bytes at `&3928`), the default sun bytes are not a job; `ALL OK` |
| `test_laserkeys` | laser position keys F, B, L, R (screen text, slot filled, refund on other keys); `64` (mission disk) or `128` (default) as argument; `test_laserkeys64` is the 64K run for `run_all.py --emu` |
| `test_sellall128`, `test_escdigit128`, `test_killcount128`, `test_sights128`, `test_filemenu128` | A key of the sell menu, Esc at the second digit, kill count on the commander page, laser sights, catalogue (the `Commanders:` heading must be on the screen: it proves the firmware text hook `myTEXTOUTACTION`)/save/load |
| `test_tools128` | the 128K disk's tools: `CONVSAVE` UK to 128K and 128K to UK compared byte for byte with the host, `LISTSAVE` names the builds, `EDITSAVE` edits a 128K save, `TRAINER` with every cheat on (the 13 poke targets, the commander block, still there after the title is up) |
| `test_viewer128` | screenshots of the ship viewer (`RUN"SHOWSHPS`): first ships, the last one, Q back to BASIC; look at `output/viewer128_*.png` (no pass/fail) |
| `test_music128` | the title music: PSG registers change on the title, stop after it, the bank 7 slot is `NOTMUSIC.BIN` again |

Tips: stop at `handleEntitys` (`&5066`) and restore the registers when injecting calls; `run` reports `time_limit`, not a breakpoint stop, so count hits with `breakpoint_list`; hold keys 1.2 to 1.5 s. More in `docs/_build.md` ("Tests and the emulator").
