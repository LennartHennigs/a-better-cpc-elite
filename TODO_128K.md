# TODO: Elite 128K (branch `elite128`)

Open work for the 128K build, cleaned up 2026-11-21 (first written 2026-11-20 by comparing the branch with `main`; `main` has not moved since the merge at `0b257db`). Finished items are in *Done* at the bottom. Overview: `docs/_128k_version.md`; diary: `CHANGELOG_128K.md`; the plan is outside the repo (`~/.claude/plans/delegated-seeking-aho.md`). Git is slow in this repo (iCloud, full disk) and the index has emptied itself before: run it in the background, one command at a time, and check `git status` for `D ` plus `??` before any commit.

## Open

### Direct drawing (branch `direct-draw`)

- [ ] Play-test in RVM and on a real CPC and CPC+: the flip latch (`dbWaitLatch`), tearing, the margins. cpcxray cannot show a CRTC race. Decide whether `DIRECT_DRAW` is on in `main`'s default build before merging.
- [ ] Not tested yet: particle explosions, a real dock and launch cycle (the fill tables are reinstalled), Trumble sprites near the bottom of the view (`scrLineDown` has no clamp), laser and ECM lines in game, the 10-minute soak (`test_soak128.py 10`).
- [ ] Use the free space (`&A19C-&A57F`, 996 bytes permanent; about 224 bytes in the old copy loop, `ClearBitmap` and `drawViewportFrame`; flight-only `&BB05-&BFFF`) for the next features; more by computing the column and mask tables (about 0.75 KB) or moving the dashboard stash into bank 6.
- [ ] Frame routine: about 10 ms against 5 ms for the old one (`drawViewportFrameDirect`, mostly the margin stores); see the notes in `docs/_128k_speedup.md`.
- [ ] Line plotter overshoot (1 to 3 lines past the view): TODO on `main`, `docs/_todo_notes.md`.

### Parity with `main`

- [ ] **German and French:** the 128K build is English only (the biggest gap). Tied to "one codebase for all languages" under *Later*.
- [ ] **Converted saves in play:** French and German saves converted by `CONVSAVE` load in the game's menu but have not been played. (The trainer's effects are checked in play, see *Done*.)

### Gameplay and content

- [ ] **Spawn variance, what is left:** hostiles, asteroids and packs are done (`SPAWN_VARIANCE`, see *Done*). Open: traders (they have AI and need a destination first), a play test (does a ship, rock or pack from the side or behind feel right? the rocks' direction is cut to 26 headings, up to about 45 degrees off), `test_spawnvar128.py` into `run_all.py --emu128`. Notes: `docs/_ship_spawning.md` "Phase 2".
- [ ] **Ship scanner (buy item, deferred):** a new equipment item; a key in flight shows the type name and `(H)` of the ship in the crosshair after 2 s. About 300 to 350 bytes (module in bank 6, hook in the `bankInit` overlay), 1.5 to 2 days, 128K only. Plan: `docs/_todo_notes.md` "Ship scanner (buy item)".

### Speed

- [ ] **`FLIP_NOWAIT` on a real CPC:** the page flip without the vsync wait is ON since 2026-11-21 (`config.inc`; frame 239.6 -> 226.5 ms in cpcxray, no glitch seen in RVM). Try it on a real 6128 and a 6128 Plus (gauges, scanner and compass in flight, the title); if it glitches, comment the switch out, if not, delete the dead wait code in `dbfFlip`. `docs/_128k_speedup.md` item 1.
- [ ] **Scanner cost, what is left:** the flip copy is 18 ms (was 47) and `UpdateScanner` itself takes about 23 ms before the first blip (three `div_hl_a_de`/`BCdiv` projections, the same in the 64K game): a cheaper projection or skipping it when nothing moved is the bigger target; the copy has only small options (unrolled `ldi`, less per-strip overhead, about 2 ms). Frame now 239.6 ms against 201 ms in the 64K game (226.5 ms with `FLIP_NOWAIT`).

### Verification

- [ ] **Verification pass** (plan, last step): 10-minute soak with key events, `test_flip128.py`, one hull per run, launch and mission tests, before/after screenshots; `test_order128.py` and `test_frametime.py` on the final layout.
- [ ] **Played by hand:** the branch was tested with cpcxray scripts and soaks only; play it in an emulator that shows real timing (Virtual Retro) before calling it done.
- [ ] **Coverage:** `tools/exec_in_data.py` has not been run from the title screen and the chart views as start states (old TODO item).
- [ ] **Unexplained crash (2026-11-21):** an RVM state (`Untitled.rvmstate`, first one) showed bank 0 overwritten with repeating byte pairs, with interrupts off in a key-delay loop on the short range chart. The second state (S flicker) was not a crash. The first one is not reproduced; the S flicker fix does not obviously explain it.
- [ ] **Run after the 2026-11-21 review fixes:** `test_order128.py` (now reads `c128.sym`) and `test_spawnvar128.py` were not run on the new build, and `test_filemenu128.py`'s new catalogue check was not seen failing with the old broken text hook (build with the raw descriptor once and confirm it fails).

### Tooling cleanups (from the /simplify pass, 2026-11-21)

- [ ] `tools/check_moved_labels.py` only finds raw numbers that equal a moved stock address; add the opposite pass (a label used as a number, `ld bc,LABEL`, which turned `buf_7406` into `0xF30A`), filtering the real pointer families (`Colors*`, tables, buffers, `gfx*`), and drop the one-off note in `src/elite128/CLAUDE.md`.
- [ ] One shared `tools/sjasm.py` (assemble to a temp dir, return labels and bytes) instead of the six copies of the assemble-and-parse-`.sym` code (`cheat128.py`, `mk_viewer128.py`, `build_dsk128.py`, `check_moved_labels.py`, `relo_numbers.py`, `mk_showship.py`, `hullfill.py`).
- [ ] Guard `main()` in `tools/mk_showship.py` with `__main__` so `mk_viewer128.py` can reuse its ship lists and `blueprint()`.
- [ ] `tools/cheat128.py --check` assembles four files per run, once from `check_src128.sh` and once from `build_dsk128.py` (a few seconds): take the stock symbols from `ship128.stock_image()` if it gets annoying.
- [ ] Test speed (from the second /simplify pass): `test_ship_packs.py` makes about six MCP calls per hook call (a Z80 loop that appends the record addresses to a buffer would need 3 calls per type), reloads the snapshot and reassembles for every pack (load once, assemble the seven images in parallel), and `test_parked_save128.py` saves a 128K snapshot per step to look at 3 KB (`memory_read` of `&A600-&BFFF` is enough). The shared cpcxray harness item above covers the copied `c()`, `call()`, `snap()`, `key()` and `typ()` helpers.
- [ ] Generate the 128K address row and the keys into the tokenised programs at build time instead of pasting and checking (`cheat128.py --write` already makes the paste one command).

### Constraints (facts, not tasks)

- Free space (measured 2026-11-21): resident glue 0 + 13 + 15 bytes, 6 bytes in the `bankInit` overlay (slot of 256, 242 used), bank 7 has 1 byte. Code can only live in bank 2, bank 7, the overlay or a far-call module like the fill (`docs/_memory_map_128k.md`); about 27.5 KB are free in banks 4-6, data only.
- Full blocks: the spawn module in bank 6 (`spawnmod.asm`) is 576 of 576 bytes (`bankInit` copies 0x240; a new spawn rule needs a bigger copy and staging block), the laser sights block ends 1 byte before `HOME + 0x80` (the music block follows).

## Later, from the plan (outside the repo)

- [ ] **One codebase for all languages** (`lang/<xx>/strings.txt`, a build-time tokenizer, byte-exact gates for English, German and French; 128K per language from banks 4-6). Large.
- [ ] **Particle explosions** (`-DPARTICLE_EXPLOSION`, compile switch, off = today's behaviour; plan only) and **the 11 original BBC ships** as optional flags: the C64/BBC particle clouds in a bank 6 module behind a far-call stub, replacing the 15 rings. [full text](docs/_todo_notes.md#particle-explosions)

## Deferred

Wanted, but not now (the work-around holds).

- **Title name band:** a tall filled hull under the ship name (text row 1) spoils the text: the name is printed into the same off-screen bitmap after the ship and the recolouring pass in `titleName` assumes a plain background (seen with the Thargoid in Virtual Retro, 2026-11-20). Worked around by distance (Thargoid 5, Cobra Mk III 3 in `tools/ship128.py` `VIEW`). Proper fix: clear text row 1, columns 1-30 of the bitmap to the background before printing the name (about 15 bytes: the glue has about 9 free, the `bankInit` overlay can grow a little); then the distances need no tuning.

## Not doing

- **Scanner dirty rectangle** (2026-11-21, does not fit): tracking the blip box needs about 30 bytes of code in `UpdateScanner` (bank 7), the resident code has none, and a diff of the two banks costs as much as the copy (`docs/_128k_speedup.md` item 2). Reopen if resident bytes become available (e.g. after the language work).
- **464/664 fallback** (2026-11-21, decided it is fine as is): the 128K disk shows a "128K CPC REQUIRED" message on a 464 or 664 (checked on cpcxray's 664 config) and does not start; there is no 64K fallback in that disk, the 64K disks are the build for those machines.
- **Clipping v2** (2026-11-21, decided against again after it showed in play): close to the station a thin stray triangle can show (RVM state `Untitled.rvmstate`, screenshots 21:08). Cause: `getVertex` in `fill.asm` clamps a vertex that is outside the view but not flagged off to the viewport edge, which bends the triangles that touch it (in that state the Coriolis had vertices at y = 147, -10, 168, -25; the view is 0..127). The rotation itself is right. A real clip would fix only the "a few pixels outside" band: vertices the engine flags off view still drop their triangle, so the closest range (the docking approach) would still glitch, and the clipped frames would get 50 to 120 ms slower. Plan and estimate (3 to 4 hours, 320 to 380 bytes in a new bank 6 block at `&4840`, no resident bytes): [full text](docs/_todo_notes.md#clipping-v2). Reopen if it bothers in play, or when the engine keeps 16-bit projected coordinates.
- **LOD twins** (2026-11-21, decided against): the fill is not what limits the frame (`docs/_128k_speedup.md`: flip copy and scanner), the hulls have 4 to 28 triangles, and a second hull per ship does not fit (`HULL_REGION_SIZE` has 18 bytes free).
- **Hull polish** (2026-11-21, decided against): (ArcElite source only) confirm each hull's axis map (`AXIS_OVERRIDE` in `tools/ship128.py`: plausible, not proven). Stock source: the lighting and tones were tuned by eye on two palettes; look at the ships from other angles than the rear view, per-hull tone tweaks (the Thargoid needed one), more hand-made details for the most-seen ships (each vertex costs 6 of the 18 spare bytes of the hull slot; the Cobra is at the 28-vertex limit).
- **Boulder in the 128K packs and the viewer** (2026-11-21, decided against): the 64K game leaves Fessor's Boulder out of every pack (165 bytes; with the Boa the flight image is 9 bytes over, `docs/_ship_packs.md`); the 128K build has the nine pack hulls (types 20-28), so it never spawns a Boulder and `RUN"SHOWSHPS` shows 29 ships against the 64K viewer's 30. Adding it would mean: `Boulder` in `PACK_HULLS` in `tools/ship128.py` (type 29), a pack slot (a flight image in bank 5 or a place in an existing pack) and a `mxHullType` entry, then `PACK_NAMES`/`STOCK` in `tools/mk_viewer128.py` (3 banks hold 33 ships); `spawnVariance` is no problem (slot flag byte `+33` = blueprint byte `+18` AND `&6F`, the Boulder's `&00` has bit 2 clear). Not checked: a hard limit of 29 types in the glue and the type chain, the pick odds of the packs, `test_packs128.py`. Reopen if the viewer count or the Boulder matters; the wording "not a 128K hull" in `docs/_128k_version.md` and `README.md` stays.

## Done

- [x] **Real docking checked (2026-11-22, by the user in play):** docked both with the docking computer and by hand on the 128K build; the screen after docking was fine (no flight frame with noise, no status-page problem). That closes the open item from the cpcxray jump into `EnterStation` (2026-11-21), whose noise screen was an artefact of jumping in. The gauge panels after the next launch were not reported separately; if they ever show noise, it is a new report (`tools/tests/test_dock128.py` was never written).
- [x] **Trainer effects played on the 128K build (2026-11-22, by the user):** energy bomb, cargo (unlimited hold), one-hit kills and the other cheats work in flight, and docking with the docking computer works too. The trainer asks "Docking computer?" now (flag at save offset 56 of the default commander; `test_tools128.py` checks it, and the 64K disk gave the same bytes in a scratch run).
- [x] **Laser sights 3.6 ms cheaper (2026-11-21):** two-line data for the pulse and military sights, `2 + (index & 1)` lines, offset `4 * (2 * index + index / 2)`; pixel-identical, `handleLaser` to the transfer 11.4 -> 7.8 ms (`lasersights128.asm`, see `CHANGELOG_128K.md`).
- [x] **Speedups measured and dropped (2026-11-21):** the scanner busy flag (the planet's blip is drawn every frame in the launch scene: no gain, reverted) and the entity loop (6.9 ms against 7.6 ms in the 64K game: no gap, the old 14.7 ms was another scene). `docs/_128k_speedup.md` items 3 and 4.
- [x] **Title music:** listen to it (Virtual Retro). While a far call hides bank 7 (the ship fill, most of each title frame) the ticks are owed and run in bursts afterwards (at most 24 at once), so the tempo holds but the notes come in clumps; if that sounds bad, shorten the fill windows or make the player independent of bank 7. Not checked: the docked screens after docking back from flight. The title exit reads `NOTMUSIC.BIN` from disk (about a second, as in the 64K game); a bank copy needs resident bytes that do not exist.
- [x] **Sound sometimes goes out of tune (accepted 2026-11-21).** Heard on the build with the interrupt-enabled flip copy, rare. The user decided to keep it as is: the filled 3D ships are worth a slightly buggy title sound. Not known whether the change causes it; if it is ever worth chasing, play `work/xray/disk/elite128_base.dsk` (interrupts off during the copy) to compare. The sound runs from the interrupt (`IRdrivenSound`), and the copy can now be interrupted anywhere, so a tick landing inside a `dbCopy` is the first suspect.
- [x] **S indicator flickered or stayed on after a jump (2026-11-21):** the flip did not sync the S strip when the scanner was idle (see `CHANGELOG_128K.md`); fixed with `dbZIndic` in `fill.asm`. The ECM "E" letter and the alert light sit in the same zone family: the E letter is inside the scanner zone and is therefore synced only while the scanner is busy; check it the same way if it ever sticks.
- [x] **Raw addresses in `db` blobs (checked 2026-11-21):** scanned every `db` run of `src/elite128/commonxx.asm` for a jump, call or `rst 0x18` far-call opcode followed by a target in `&8060-&9FFF` (18 opcodes). Two hits, both false: the stale interrupt stack bytes at `stack5` (`.`, `0xC3,0x1E,0x9D` is `ld l,&C3 / ld e,&9D` data) and a pixel pattern near `allinks_0`. So `dat_8427` and the `myTEXTOUTACTION` descriptor were the only stale ones. `common2x.asm` and `largeaxx.asm` were not scanned (they are code, not blobs).
- [x] **Review fixes (2026-11-21):** the firmware text hook's far-call descriptor held raw stock addresses (empty catalogue, no disc error text), now labels; Thargoid group, plans pair and Constrictor no longer start behind the player (random z sign cleared); stale pack leader checked in `spawnmod.asm`; `test_order128.py` reads `c128.sym`; `test_filemenu128.py` checks the catalogue text; `run_all.py --emu128` reports a generator timeout. See `CHANGELOG_128K.md`.
- [x] **Marked Asp's escort never appeared (2026-11-21):** stale raw `jp &84E0` in `dat_8427`, now by label.
- [x] **Spawn variance, phase 2 (2026-11-21):** escort packs stay together and asteroids start anywhere around the player with a heading towards it. The rules are in a bank 6 module (`src/elite128/spawnmod.asm`, `&4600`, 564 bytes); the overlay on `bankInit` keeps three stubs (`spawnVariance`, `spawnRock`, `spawnPackShip`, 231 of 248 bytes). `tools/tests/test_spawnvar128.py` passes (hostiles, traders unchanged, 120 rocks, 60 packs); the five emulator tests are in `CHANGELOG_128K.md`. Details: `docs/_ship_spawning.md` "Phase 2".
- [x] **Ship viewer follows the hull source (2026-11-21):** `tools/mk_viewer128.py` takes `--source` or `HULLS` like `tools/ship128.py` and, for `arcelite`, the same fitted ArcElite hulls and ranked patterns the game uses (Constrictor as before); `tools/build_dsk128.py` passes the source of `work/elite128/hulls_source.txt` on. All 29 ships fit banks 4-6 with both sets; the stock output is byte-identical to before. `work/viewer128/hulls_source.txt` records the set.
- [x] **Alloy plate got a thickness (2026-11-21):** `alloy()` in `tools/ship128.py` moves vertices 0 and 2 (the ends of one diagonal) `ALLOY_T` = 4 units along the plate's normal in opposite directions, so the four vertices span a thin tetrahedron (same 4 vertices and triangles, wound outward, up-facing pair one colour, the other pair the second); the plate no longer vanishes edge-on, it shows as a thin sliver (checked from 0 to 160 degrees about the x axis, front view). Blueprint size and byte count unchanged.
- [x] **Small ships were hard to see in the rear view (2026-11-21):** the traffic and pirate hulls were mostly the dithered mix tone (half as bright), vanishing on black at a few pixels. Fixed in `tools/hullfill.py` (`LIFT`, `LIFT_DARK`): those hulls get solid hull colour on all but their darkest faces, no engine change, no bytes. Dead ends, for the record: the stock wireframe fallback cannot work (the generated blueprints have no edge lists; its lines are the hull colour anyway), and a pen 3 outline would not be brighter (pen 3 IS the hull colour). Close up the Viper is flat (1 of 17 triangles in the mix): lower `LIFT_DARK` for more shading, at the cost of dimmer distant ships.
- [x] **Station looked skewed when leaving the dock, stock-based hull (2026-11-21):** not the shape (stock and ArcElite are both cuboctahedron-like, the stock one turned 45 degrees: diamond end faces, the original CPC wireframe's shape) but the shading: `hullfill.py` lit each face by the key light, so the corner triangles got tones 4, 2, 2, 4 and the sides 3, 4, 4, 2, left and right differing. `design()` now has a `shipdatCoriolis` case: tones by face class (end faces solid, eight corner triangles mixed, four sides dim, slot decal accent), as ArcElite's four-fold symmetric colours; no size change. Head-on renders are symmetric. Still to check: the other symmetric hulls (cargo canister, Thargon, alloy plate) for the same light-based asymmetry.

### Bringing `main` into the branch (2026-11-20)

- Merged `main` (`957072a`; dry run with `git merge-tree` found 8 conflicts, all resolved); `check_src.sh` en, de, fr stayed byte-exact, `check_src128.sh`, `--emu128` and `make test` passed afterwards.
- Worktree set up (`work/elite128/` a real folder; `work/arcelite`, `work/xray`, `work/stock_mem_image.bin` and the Firebird disk are symlinks into the main checkout, all gitignored). Gotcha: from `work/xray` a relative `../../tools/...` resolves to the main checkout, so run the 128K tests with absolute script paths.
- Scripts follow `main`'s layout (`disks/`, `build/elite128.dsk`, `dskx.is_original`, `make disk6128` / `listing6128`); one `CLAUDE.md` (the 128K notes live in `src/elite128/CLAUDE.md`); one `rvmstate.py` (`--sna OUT --curcfg`); `check_src128.sh` fails on a stale `equ`; Firebird's `CHEAT.BAS` taken off the 128K disk (then replaced by our trainer, below); `docs/_filled_ships.md` untracked as on `main` (it lives in `docs_other/` of the main checkout).
- Checked 2026-11-21: `main` defines its own `add_file` in `tools/build_dsk.py`, so the "`make expanded` fails on `main`" note of 2026-11-20 does not apply to `main` (the branch calls `dskx.add_file`).

### Features `main` got since the fork (all ported, 2026-11-20 unless noted)

- Trumbles aboard block the other added missions (6 bytes at the start of the docked stub; `TR=5 test_mission128.py` loads no overlay).
- A sells the whole hold (`src/elite128/sell_all.asm`, `test_sellall128.py`).
- Ship packs (13 flight images in bank 5, a random pack at every launch, nine hulls as types 20-28 generated by `tools/ship128.py`, `hullFindType` via `mxHullType`; `test_packs128.py`) and C64-like traffic (hostile limit `0x5A`, junk width 35, escort pack 1-4).
- Laser sights as an overlay on `bankInit` (`lasersights128.asm`; `test_sights128.py`).
- Kill count on the status page (own `killHook` in the glue, same page text as `main`; `test_killcount128.py`).
- Esc at the second digit of a quantity (`test_escdigit128.py`).
- Trainer, save editor, save lister and the ship viewer (2026-11-21, below).
- German and French trees changed on `main`: nothing to do for 128K (English only).

### Pirates in the top right (closed 2026-11-21, on the user's word)

- Reported as "pirates always appear in the top right". Disproved as a spawn bias: `spawnShip` is byte-identical in the 64K and 128K sources, 80 spawns per type land in all four quadrants (z always `&3200`), and a Cobra Mk III at (+1500, +1000) and (-1500, -1000) draws at the upper right and lower left, so neither the spawn nor the projection is biased. The hostile start was replaced anyway by the spawn variance (`SPAWN_VARIANCE`). Closed because it was proven wrong and fixed; I did not re-test the symptom myself. If it ever comes back: an RVM state or screenshot at the moment it happens (`tools/rvmstate.py --sna`, slots with `--slots`), compare the sign bytes, look at the later movement and the other callers (`spawnCommand0`, `spawnEscortPack`, the missions, `-DTRAFFIC`'s pack code). Comparison with the other versions: `docs/_ship_spawning.md`.

### Licence, parked RAM and pack test (2026-11-21)

- **Licence files:** `NOTICE_128K.md` is folded into `NOTICE` as items 6 to 10 ("Not in this repository" extends item 5) and removed; `LICENSE` lists `src/elite128/` under "no licence granted", `src/viewer128/` under MIT and the 128K docs under CC BY. Nothing to decide about ArcElite for the default build (own hulls from the game's blueprints; Fessor's hulls with his permission; only `HULLS=arcelite` reads ArcElite data, kept in `work/`).
- **Parked-RAM rule re-verified on the relocated layout** (`BUILD=128` for `test_parked_ram.py` and `test_parked_save.py`, new menu-driven `test_parked_save128.py`): over flight, two dock and launch cycles and a hyperspace jump 0 of 3100 marker bytes in the 34 zero runs changed; the docked save works without markers, and marking a single run (`&B819`, 22 bytes, `&1259` in low memory) is enough to break it, so the firmware's disk code reads zero runs of the docked copy as state. The old probe's forced-PC save does not complete on the 128K build. The rule stands: no code in the zero runs of the parked block.
- **Ship pack hook test:** `tools/tests/test_ship_packs128.py` (in `run_all.py --emu128`): each pack's flight image at `&9D9E`, `mxShipTable` hands out the extra hull about half the time, never touches types 8, 15 and 18, keeps A, B and DE; all seven packs pass.

### 2026-11-21

- **Trainer and save tools on the 128K disk:** `TRAINER`, `EDITSAVE`, `LISTSAVE`, `CONVSAVE` and a ready commander `LEN.BIN`; fourth address row in `CHEATB.ASC` (line 830) derived by `tools/cheat128.py`, which `check_src128.sh` and `build_dsk128.py` run as a stale check (`--write` fixes the row). `tools/tests/test_tools128.py` (in `run_all.py --emu128`): pokes at `CALL &1C82` and after the title, `EDITSAVE`, `LISTSAVE`. Details: `docs/_cheats.md` "The 128K build".
- **Save key decided:** the 128K build has its own key (the relocated `EquipShip` code), compatibility comes from the converter; `test_saves.py` pins the four keys.
- **`CONVSAVE`:** converts a save between the UK, French, German and 128K builds, either way, equal to `saveedit.py --to-key-disk` byte for byte; on the 128K disk and `elite64.dsk` (the French and German 64K disks have no room for it).
- **Ship viewer:** `RUN"SHOWSHPS` shows the same 29 ships as the title selector with the 64K viewer's layout (yellow name and counter, sky blue frame and labels, kills/bounty/speed/energy from the blueprint header; `tools/mk_viewer128.py`, `src/viewer128/viewer.asm`, `test_viewer128.py`).
- **`buf_7406` bug:** the galactic hyperdrive start loaded `0xF30A` instead of `0x7406` after the relocation (a number labelled as an address); now a literal.
- **Title music** on the title screens only, as in the 64K game (`musiquex.asm`, the player overlays 4 KB of flight-only code in bank 7, `NOTMUSIC.BIN` restores it; `test_music128.py`). Checked on `elite64.dsk`: the 64K game has it on the title only too.
- **Spawn variance, phase 1** (`SPAWN_VARIANCE` in `config.inc`, on): hostile types start at a random distance and direction from the front 270 degrees (`spawnVariance` in the overlay on `bankInit`, 59 bytes, called at the end of `spawnShip`); measured over 80 spawns per type, none in the rear cone; the five emulator tests, flight and `make test` pass.
- **`docs/_memory_map.md` split:** the 64K map stays there, the 128K banks, the Gate Array notes and the layout table are in `docs/_memory_map_128k.md`.
- **Title:** the Cobra over the prompt text is fixed (text printed after the ship, double-buffered title with a text cache); checked after the merge.
