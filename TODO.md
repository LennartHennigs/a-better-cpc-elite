# TODO

Open work first, finished items at the bottom (section *Done*). `CLAUDE.md` keeps the short list; details live in `docs/`. Things we do not know yet are in `docs/_open_questions.md`. Items that stay off the public repo (research notes on other versions) are in `TODO_internal.md` (untracked, in `.gitignore`).

## Open

### Game and build

- [ ] **Job screen: W asks "Job?" and a digit jumps to the galactic map (user idea, 2026-12-04).** On the job screen, W puts the question "Job?" on the bottom line; the digit typed then takes the player to the galactic map screen (to the destination of that job).
- [ ] **128K crash close to the sun (found 2026-12-04, user report with a screenshot: red block over the view, then back to BASIC; it happened once before).** Pre-existing: `main` crashes the same way, the 64K game does not (there the sun just fills the whole view, yellow or cyan). Reproduce: `flight128.sna` (`tools/tests/test_flight128.py`), write the sun's position `posDataSun` (`&1C26`) as `00 00 00  00 00 00  00 HH 00`, run 3 s: HH = `&A0` to `&A7` ends at the BASIC prompt, `&C0` and `&D0` give a garbage screen or BASIC, `&A8` to `&B0` and `&F0` are fine (the whole view filled). Cause found so far: the first disc call (`todoDrawFilledCircle`) has centre offsets y = 0, x = 0, flags `&0F` (x and y overflow, left, below) and radius `&72` (114: larger than the `&69` the disc test `test_discs128.py` sweeps, and the combination of overflow flags with zero offsets is not in it); a scanline fill then writes lines at y of 200 and more: the screen page has 192 usable lines of 80 bytes in blocks of 2 KB, and the rest of each block (the gap, offset `&600` and up) holds resident code (`&4E40` to `&4E5F` here: an `ld sp,&772E` fill routine), which the pixels overwrite; a `call` from the damaged code then leaves a wrong return address on the game stack (`&F398`) and the next `ret` runs screen data (`rst &38` at `&51FD`). The clamps `ddUpAddr`, `ddClampUp`, `ddClampDown` and `ddRowCheck` (`direct_draw.asm`) did not stop it, so another path (the partial scanlines, `cdr3`) takes the line without the check. Fix to try: a guard in the flight disc entry (`directCircleSetup`, `CircleEntrypoint2`) for a disc that covers the view (radius at or above the half height, or the overflow flags with the centre inside): fill the whole view with the disc colour and return, as the 64K game shows; then a test that sweeps the sun position (the two lines above) and the disc parameters (`test_discs128.py`: add radius `&72` to `&FF`, y and x of 0, all flags) and checks that the page gaps and the stack are untouched. The planet can do the same: check it.
- [ ] **Explosion clouds follow the world** (128K `PARTICLE_EXPLOSION`): fix A (the cloud belongs to the view of the kill) is built (`CHANGELOG_128K.md`, `test_explodeview128.py`); open is fix B of `docs/_explosion_plan.md`: the cloud sits at the screen position cached at the kill and does not move when you pitch or roll; the BBC keeps moving and projecting the dying ship. Needs bytes (the permanent block of bank 2 is full again) and a decision on whether it is wanted; play it in RVM first.
- [ ] **Play-test in RVM** (128K, 2026-12-04; only the emulator tests ran): courier jobs (J key: accept, pay, failure, save), free-floating canisters and escape pods (do they show up, are they scoopable, do they come at a pleasant rate), the enemy laser fix (lasers start at the ship's nose), and `run_all.py --emu128` on the merged `main`.
- [ ] Station entry after the exact clip (2026-12-01): the stray lines are fixed in 64K and 128K (see Done); check in play whether the distorted station entry (video of 2026-11-30) is also gone or comes from the clamped vertices of the hull fill (`docs/_todo_notes.md#line-plotter-overshoot`). The arithmetic Elite 3 clip (about 300 bytes) was not needed: the 128K exact clip went into the three holes of the stock clipper.
- [ ] **Trainer loading screen** (user, 2026-11-30): after `RUN"TRAINER` the screen shows garbage while the game loads. Cause: `CHEATB` (`src/cheats/CHEATB.ASC`) hides only pen 1 (`INK 1,0`, line 1), then `LOAD"common2x",&C000` (line 5) writes 16 KB of code into screen RAM while pens 2 and 3 still have their colours. The stock loader loads `!picture` to `&C000` first (inks 0,0 / 1,24 / 2,15 / 3,20, `MODE 1`, `BORDER 0`) and sets `INK 0,0 : INK 1,0 : INK 2,0 : INK 3,0` before the `common2x` load. Fix: do the same in `CHEATB` (picture after line 1, a black-ink line before line 5), rebuild with `tools/build_cheat.sh`, boot-test the 128K, one 64K mission disk, the German and the French disk (`CHEATB` is shared; check `PICTURE.BIN` and the loader names on each, the French disk has `E.BAS`/`EL.BAS` and `LOADERXX`).

- [ ] Equipment digit prompt in German and French (done in English 64K and 128K, 2026-12-01): 2 to 9 finish at once there; the German and French builds still need Return (the handler lives in `sell_all.asm`, which is English only so far; the German and French tails need their own copy and a room check).
- [ ] Ship packs (`docs/_ship_packs.md`): play through jumps and launches; try hiding the pack load; Boulder and Transporter do not fit yet; check role flags and kill values against the C64 table. [full text](docs/_todo_notes.md#ship-packs)
- [ ] Added missions are English only (no translated texts; the mission disk is built from `src/elite` only). Suggested: German first, then French. [full text](docs/_todo_notes.md#added-missions-english-only)
- [ ] French "Statut Legal" is still long: it needs 4 padding bytes that print nothing, and no code in the French message table does (`docs/_my_changes.md`).
- [ ] ships are still see-through (stars between the edges): options in `docs/_ship_occlusion.md`; try the bounding box (B) first, after measuring the free bytes in the `-DMISSIONS` build
- [ ] Optional speed: `drawViewportFrame` redraws a constant frame each frame (about 1.5% of the frame); unroll or draw the edge bytes once. Needs free bytes in flight, so low priority.
- [ ] Save on a write-protected disk resets to BASIC. Suggested: catch the AMSDOS error in `checkMedia`, return to the menu; measure the bytes first. [full text](docs/_todo_notes.md#write-protected-save)
- [ ] (deferred 2026-11-16, no room with `-DMISSIONS`) Legal status number on the status line, about 14 bytes per flight image; kill count and status number in German and French. [full text](docs/_todo_notes.md#legal-status-number)

- [ ] 128K dither from the TNK face colours (Fessor's hint, 2026-12-02): 11 hulls done (`hullfill.TONES`, judged in the ship viewer); open: small sizes in flight, tell Fessor. [full text](docs/_todo_notes.md#tnk-face-colours)

### Ideas (2026-12-01)

- [ ] Idea: support joystick fire 2 (2026-12-04). Today both fire buttons only fire the laser: in `tblKeyboardMatrix2` (`commonxx.asm`) row 9 bits 4 and 5 map to the same flag, `keybFlags4` bit 0 (read from the English source, not tested). Idea 1: fire 2 arms and disarms the missile as a toggle. Idea 2: NES style, a button combo (fire 2 + up/down) to speed up or slow down. A one-button joystick must work as before; needs a build flag, and idea 2 needs new code (measure the flight room first).
- [ ] To consider: a fast period wobble on the AY laser tone (alternate the period a few units each frame or each 1/150 s) to fake the C64's pulse width, which flips between two values every frame (`PULSEW` 2 and 6); listen to the result next to `docs/_ay_sound_table.md` (per-frame AY values for the C64 sounds, `tools/ay_sound_table.py`) before spending bytes on it.
- [ ] Pause screen with a volume control (128K first; check the sound and music routines for a volume hook).
- [ ] Landing screen like the C64: the docking sequence ends in a landing view instead of a plain cut to the docked screen.
- [ ] Enemy laser color: draw enemy shots in a different colour from the player's (check where the laser line is plotted and which pen it uses; the flight images are full, so measure the bytes first).
- [ ] Idea: drop the Trumble sprites (64K): frees 249 bytes in the Trumbles flight image (11 spare now, about 260 after; measured 2026-12-01 from the assembled labels: draw and blit about 122, movement about 67, state 24, shape 36; the hook falls back to `jp transferBuffertoScreen`). Would allow the spawn variance in that image and ends the "more than six Trumbles" item. Cost: the Trumbles are no longer drawn crawling over the view; breeding, eating, squeaks, sun deaths and the inventory line stay. 128K has the same code (not measured). Only worth it if variance during the Trumbles mission matters more than the visuals.

- [ ] Buy cargo screen: in front of the credits shown on the quantity line, show how many units of the current good we can afford, when that is less than the stock or the hold space (user idea, 2026-12-01). Format: "4 - 50,6", the affordable amount, a dash, then the cash the line shows today (the user's example: 50,6 is the current money; the numbers are only an example). The cash is already on the right of the prompt line (`clrLineCash`, `-DENHANCED`, `largeaxx.asm`), so the number goes in front of it. Needs a division of the cash by the row price (16-bit by 8-bit, or a repeated-subtraction loop like the dry run planned for the A key) and the minimum with the stock and with `&38F3` for goods counted in tonnes; the same count serves the A key ("buy the most"), so build them together. Open: the screen width on the quantity line (the typed quantity appears there too), the docked-tail room.
### Ideas (2026-12-04)

- [ ] Disk menu after the C64 Elite Compendium (https://elite.bbcelite.com/hacks/elite_compendium/technical_information.html#c64disk, read 2026-12-04; own words only): the Compendium gives the C64 disk menu what the BBC menu has and fixes the C1541's refusal to overwrite a file (a save over an existing commander failed without a warning; it now deletes the old file first, then saves). Its menu adds a multi-page catalogue (next page on a key, shows the commander files) and a delete option (names up to seven characters, the commander name limit). Check our menu (load, save, `CAT`, `LISTSAVE`) against it: a paged catalogue inside the game, a delete option, and a clear message when a save did not happen. AMSDOS overwrites a file, so only the catalogue, delete and message parts are open.
- [ ] Disk space indicator in the file menu (user idea, 2026-12-04): show the free space of the save disk (in K, or as the number of commanders that still fit) on the load and save screens; AMSDOS can report it (`CAT` prints it). Measure the overlay and menu bytes first (64K overlays and flight images are tight; 128K has more room).
- [ ] Read-only disk (write-protect) mode (user idea, 2026-12-04): detect a write-protected disk and show "Read only" in the file menu, with the save option greyed out or answered by a message, instead of the reset to BASIC that a save on such a disk causes today (see "Save on a write-protected disk resets to BASIC" above, which this extends: catch the AMSDOS error in `checkMedia`, return to the menu).

- [ ] Collision damage and ramming (user, 2026-12-04: "you can destroy ships by hitting them and in most cases you survive"). Findings: Mark Moxon's site documents no changed collision algorithm (the Compendium page and the NES comparison only say the NES docking computer can no longer kill you; the NES main loop code, `MA58` in `elite-source-bank-0.asm`, is the BBC code). BBC and NES: ramming any ship destroys it and costs one hit of 128 + its energy / 2 on the shield facing it (a station crash at speed 5 or more is death, slower is 5 damage). The CPC (`ApplyCollisionDamage`, `commonxx.asm`) also destroys the ship (its energy is set to 0), but the hit is the hull's size byte (blueprint `+01`, 10 to 160, a drawing-scale value, not an energy) and `ChkShieldsDown` takes it off the same shield up to five times in a row (measured in the emulator 2026-12-04: damage 5 takes 25, 32 takes 160, 65 and above empty a full shield). On a full shield a Sidewinder (65) or Cobra (80) ram empties it and takes 65 to 80 more from the first energy bank, a Python or Viper (95 to 99) about 190, out of four banks of 255: you survive nearly every time, and the damage does not depend on speed or on how hard the hit is. Ideas: use the BBC formula (a byte or two, in the 128K build first); or scale the damage with the closing speed (`movementspeed`, plus the other ship's speed) so a gentle bump is a dent and a head-on ram at full speed hurts, and a big hull can hurt back without being destroyed; decide whether ramming should still destroy the other ship. Check the five-fold loop against the Spectrum code (it may be a port quirk: `reduceShieldLoop` never advances HL) before changing it. **Proposed design (2026-12-04): the other ship takes a ram force `16 + 2 * speed` off its energy and dies only when it runs out, so toughness (blueprint `+07`) makes size matter; the player's damage follows the other hull's size byte and the closing speed; the surviving ship must not overlap again next frame (stop, push or cooldown). Plan and the facts to establish first: `docs/_collision_plan.md`.**

- [ ] **Plan: proportional ram damage** (2026-12-04, `docs/_collision_plan.md`; the findings are in the item above), 128K first behind `RAM_DAMAGE`:
  - [ ] 1. Trace the collision path in cpcxray (conditions, frequency, what ends the contact).
  - [ ] 2. Baseline table: shield and energy after one ram, every type, speeds 0, 10, 20, 40.
  - [ ] 3. The five-fold shield loop: original or port quirk (check the Spectrum code).
  - [ ] 4. What relies on an instant ram kill (missions, Constrictor, Thargons, asteroids, mining laser).
  - [ ] 5. After a surviving hit: stop, push or cooldown so it does not overlap next frame; AI reaction.
  - [ ] 6. Tune the formulas (ram force `16 + 2 * speed`, the player's damage) in a model, then `test_ram128.py`.
  - [ ] 7. Build the 128K version (about 30 to 40 bytes; measure `glueFreeC` and the overlay room first), switch-off md5 proof.
  - [ ] 8. Play-test in RVM; then decide on 64K from the flight image bytes.

- [ ] **Resident code room by moving cold code to bank 6** (128K, 2026-12-04, survey in `docs/_cold_code_survey.md`; named cold groups 3.8 KB, a realistic gain 1.5 to 2.5 KB):
  - [ ] Widen the coverage further (2026-12-04: launch, combat and `EnterStation` done with `tools/cover128_scen.py`, bank 7 72% executed; open: a real kill and ram, game over, a jump with a selected system, the file menu and trade screens).
  - [ ] Classify the unnamed routines (about 10 KB of the never-run code) by caller.
  - [ ] First module: title and boot code (871 bytes, title only), then the spawn commands; stub, bank 6 copy in `bankInit`, behaviour test, md5 of the other files.
  - [ ] Then drop the bitmap build's dead `IFDEF DIRECT_DRAW` branches and let the layout settle (16 arms; costs the bitmap A/B comparison).
  - [ ] Spike: one sjasmplus assembly with `DEVICE AMSTRADCPC6128` banks instead of the 354 generated `equ` lines (`gen_equs.py`, `sync_equs.py`).


### Missions

- [ ] Real playthrough of the whole chain with save and load; no real docking has triggered each offer yet. Suggested: script it with cpcxray from `firebird_in_flight.sna`. [full text](docs/_todo_notes.md#real-playthrough)
- [ ] Trumbles: a second end condition besides a sun or an escape pod (aboard they block every other added mission since 2026-11-13, so a player who never meets either stalls the chain), interplay with selling, the sprite-count thresholds.
- [ ] More than six Trumbles drawn (a fuller screen at big counts): the Trumbles flight image has 11 spare since 2026-12-01 (0 before, 119 before the laser sights); 12 sprites need about 25, so it does not fit unless something else goes (`docs/_missions_built.md` section 6).
- [ ] Tune the added missions (20 asteroids, 50% and 22% spawn rates, Birera as the police target); optionally the Cobra Mk III that Elite Plus adds to the asteroid mission.
- [ ] A per-commander random mission order (not built: no room in the stub plus Constrictor overlay).
- [ ] Space (2026-12-01, after the phase split): docked slot `&18A8`, plans overlay P the largest with 72 spare; flight images: Constrictor and Trumbles 11, smallest pack 9 (with the laser sights in) (`docs/_image_map.md`).
- [ ] Optional: furs (4 t) and a death sound when the Trumbles die in a sun; about 24 bytes, so the sprite must lose 4 rows. [full text](docs/_todo_notes.md#furs-when-the-trumbles-die-in-a-sun)
- [ ] A CPC colour option for the Trumble fur.
- [ ] Test `CHEAT` stock mission stages 2 and 3 (rows not run, `docs/_missions_built.md` section 7), the pirate-boarding poke and the unlimited-hold toggle in play.

### Space and speed

- [ ] **More room in the Constrictor and Trumbles flight images** (11 spare each since 2026-12-01 after the laser sights went in; 119 before them, after the kill count was dropped there; the Constrictor image is 261 hull, 113 spawn check, 25 kill hook, 23 laser rule, rest vectors and stubs). All optional:
  - [ ] (optional) Shorter spawn check (15 to 25 bytes: the five push and pop pairs, a cheaper "already alive" test than the six-slot scan).
  - [ ] (optional) Spawn the Constrictor at arrival (`mxArrive`, once per jump) instead of in the spawn check: no scan, no free-slot search, roughly 40 to 60 bytes (estimate), but a behaviour change (it appears on arrival, not at a random encounter roll): needs a flight test.
  - [ ] (optional, not recommended) Drop the military-laser rule (23 bytes): any laser would hurt it.
  - [ ] (optional, not recommended) A stock hull instead of Fessor's (up to 261 bytes): the ship is a credited part of the project.
  - Spawn variance (125 bytes, or the 62-byte variant) needs 114 (or 51) more bytes in these two images now that the sights are in: the optional cuts above, or dropping the Trumble sprites (249 bytes, Trumbles image only).
- [ ] Cheap flight-space savings (2026-11-13; each is small, so do them together and measure the tail with `-DMISSIONS`):
  - [ ] Hull dedup behind `-DENHANCED`/`-DMISSIONS`: point the Splinter edge offset at the Capsule's block, drop 24 duplicate bytes. [full text](docs/_todo_notes.md#hull-dedup)
  - [ ] String tables: re-encoding saves only about 48 bytes (`docs/_memory_map.md`); skip unless a mission needs exactly that.
- [ ] Peephole pass in a separate variant build, not in the byte-exact `src/elite/`: in `commonxx` 28 unconditional and 28 conditional `jp` within
      +-127 bytes can be `jr` (56 bytes), 24 `call X` + `ret` can be `jp X` (24 bytes, only if nothing jumps to the `ret`), up to 19 `ld a,0`
      to `xor a` (only where flags are unused) and 7 `cp 0` to `or a`: about 100 bytes. Everything after a shrunk routine moves, so cheat
      pokes, the save key offset (`&2BE`), pointer tables kept as `db` and self-patched code need rechecking. Low value for the effort.
- [ ] Write a script that lists each peephole candidate with address and references, to check them by hand.
- [ ] Measure the ISR's worst-case stack depth at `&A000` (the top of the free tail), then fix the safe size of the tail.

### Disassembly and research

- [ ] `tools/relabel.py` for `src/elite_de` and `src/elite_fr`, if wanted (needs `disasm_german.py`/`disasm_french.py` into a scratch dir; `src/elite` is done).
- [ ] Coverage of the data ranges so far: flight only (`firebird_in_flight.sna`); run `exec_in_data.py` from the entry snapshot, the docked state and the chart views too (`--sna`).
- [ ] Name the last `dat_` variables by tracing (`tools/trace_unknowns.py`; `dat_2F36` and `dat_38E1` were not hit, need a run with a real galactic jump and the inventory screen); the seed byte `dat_3D2D` is rewritten by `waggle_galaxy`.
- [ ] The remaining 7 `dat_` labels in `src/elite/` (`grep -c "^dat_"`): name them by tracing or fold them into their neighbours; variables of unknown role and labels inside instructions are listed. [full text](docs/_todo_notes.md#remaining-dat-labels)
- [ ] Optional: comments for `chardefs1-7` (`common2x`, never referenced by label) and `sEntityunknown` as a named field of the ship record (byte `+0x26`).
- [ ] Optional: strip the screen-address remarks from the German and French copies of the scanner and alert icon comments (not checked there).
- [ ] CPC+: check the other PSG/PPI port users for the same ordering problem (`MUSIQUEX`, joystick reads; grep `0xF4`/`0xF6` writes in `src/elite/`).
- [ ] Cleanups skipped in the /simplify pass: one shared cpcxray test harness (`tools/tests/test_*.py` copy about 500 lines), shared test snapshots, deriving the per-build patch addresses in `check_src.sh` from symbols, state-mask equates shared by the stub, picker and images.
- [ ] Share the listing parser between `tools/deadcode.py` and `tools/dbcode.py` (both define their own `parse()`).

### Housekeeping

- [ ] Update `work/xray/` disk copies and snapshots if they still use the old disk names.
- [ ] `.claude/` (holds only `scheduled_tasks.lock`): add it to `.gitignore` or leave it untracked.

## Done

- [x] **Buy and sell: "Quantity?" prompt, free hold at the bottom, Y buys or sells the most (2026-12-04, 128K, `BUY_MAX`, overlay B):** `CHANGELOG_128K.md`. The numbered buy list (all goods in a list, pick a number) was built and removed the same day as too crowded; if it comes back, the notes are in the changelog entry and in the commits `ec78b55` to `b55550c` on `buy-ram-scoop`. 64K and German and French not planned. Open: RVM play, the affordable amount in front of the cash (Ideas).
- [x] **Moving fuel scoops (2026-12-04, 128K, `SCOOP_MOVING`):** nothing is scooped at standstill (the NES rule); the BBC scales the amount with the speed (not done). 64K: `ScoopFuel` is in the full resident block, not planned.
- [x] **Proportional ram damage (2026-12-04, 128K, `RAM_DAMAGE`):** see `docs/_collision_plan.md` ("Built") and the collision item above, which keeps the open questions (a real ram in play, the Spectrum shield loop).
- [x] **128K crash close to the sun (2026-12-04):** the left end of a disc scanline never stopped for a disc that starts beyond the view and the scan overwrote resident code in the gaps of the screen page; `cdlRange` (`commonxx.asm`) adds the range check, `tools/tests/test_sun128.py`; `CHANGELOG_128K.md`. The planet goes through the same routine and is in the test too. Open: RVM play.
- [x] **Enemy laser from a random point (2026-12-03, 128K):** the direct-draw hull fill changed IY, so the ship draw read the gun vertex number from a wrong blueprint pointer and the laser started at a random vertex. `hullFillKeepIY` keeps IY (`explode.asm`, 8 bytes); `tools/tests/test_laservertex128.py`.
- [x] **Cargo canisters and escape pods in space (2026-12-04, 128K, `SPAWN_CARGO`):** they never turned up because no version spawns them by themselves: they only drop from a laser kill of a hull with a cargo byte (one canister; the common pirates have none) or from a damaged ship below a quarter of its energy (`ActDeponEnergy`; checked in the emulator 2026-12-03/04). The 128K build now makes one in 16 asteroid spawns a drifting canister, one in eight of those an escape pod (`spawnRockOrCargo` in `glueFreeB`, about 0.86% and 0.11% of the spawn rolls; `docs/_ship_spawning.md`, `tools/tests/test_spawncargo128.py`). 64K not planned (no room in the flight images). Open: RVM play.
- [x] Special cargo missions from Elite-A (**128K done 2026-12-03, merged into `main` 2026-12-04: menu, accept, job screen, payment, failure, save; 64K and German/French not planned (decision 2026-12-03, `docs/_special_cargo_plan.md` Phase 4); open: RVM play**): read the write-up (https://elite.bbcelite.com/deep_dives/elite-a_special_cargo_missions.html) and the Elite-A code (`work/ext_elitea`), then decide how to fit the idea into our mission chain (`docs/_missions.md`, `docs/_missions_built.md`). Own words only. Write-up: `docs/_elite_a_special_cargo.md`. **Build plan (2026-12-02): `docs/_special_cargo_plan.md`** (menu with distance and whole credits, job shown on the status page, 128K first). Explored 2026-12-01: Elite-A keeps 3 variables (16-bit reward, destination x, y; reward halves at every dock, pays at the destination) and a docked menu (`cour_buy`); the code fits as a docked overlay (about 350 to 450 bytes plus text; the 64K overlays have 72 to 241 spare since the phase split, 128K more), no flight image needed. Blocker: the four unused save bytes (`&38FD`, `&38FE`, `&3905-6`) are all taken by the missions; need 2 to 4 new bytes (candidates: `AlienItemsForSale` `&3925`, unverified; or share bits). The menu key and the dock check need hooks (the stub has no spare bytes of its own: measure).
- [x] Laser sounds per type (2026-12-02: 128K has four sounds (pulse the CPC's own, beam the C64's, military and mining their C64 pitches), `laserSfx` in `glueFreeA` (`commonxx.asm`), constants only; 64K English has the four pitches (`laserSfx` in effect 14's old room, same envelope for all; German and French still open); still open: the C64's falling pitch, per-type length and fade, and 64K, where the fire code sits in the full resident block; research done 2026-12-01: the C64 has pulse, beam/military and mining sounds, the NES four own sounds, the CPC one for all): build it, 128K first. At `LAB_ram_7a2e` (`commonxx.asm`, laser type in C) copy E (duration), D (volume), HL (start period) from a 3-entry table into the operands of `sfxRegFunc5` (effect 4, tone); pulse keeps today's values; about 25 to 30 bytes; 64K: the flight images have 9 to 11 spare in the fullest ones now. Check by reading the PSG registers in cpcxray, then tune by ear in RVM. C64: `elite-source.asm` near `sfxplas` (pulse 20 frames, beam and military 16, mining 112); NES: `soundData15-18` in bank 6.
- [x] **Laser sights on the English mission disk (2026-12-01):** the 108-byte block sits in the shared head of every flight image (`&9DBA`, `missions_flight.asm`), so the 64K mission build has the per-laser sights; room after it: Constrictor and Trumbles 11, smallest pack 9. Checked on the mission disk in cpcxray (military sight on screen), `make test` and the emulator suite. French sights untested in an emulator.
- [x] **Room in the Constrictor and Trumbles flight images by phases (2026-12-01, 64K):** the launch picker (96 bytes) moved from the flight tail to the docked stub (`call &1811`, `mxLaunchEntry`), the Constrictor image loads for the last hint stage only (`mxLaunchTable` `&73`/`&71`), and the docked overlays were split by phase (C offer and reward, H hints, P plans, S stolen ship; slot `&18A8`, largest overlay 336 against 508). Then the Constrictor and Trumbles images dropped the status page's kill count (23 bytes each, `NO_KILLCOUNT`), which paid for the laser sights. Room now: those two images 11 (0 before), smallest pack 9 (21 before; without the sights 117); overlays C 127, H 185, P 72 (was 5), S 238, T 233, R 241. 128K keeps its whole C and P overlays. `make test` and all 15 emulator tests pass, a fresh game launched from the title was checked (`docs/_image_map.md`, `docs/_missions_built.md`).
- [x] **Equipment numbers finish after one digit (2026-12-01, `-DENHANCED`, English 64K and 128K):** only a 1 waits for a second digit; `eqDigitHandler` in `sell_all.asm`, overlay header and `mxStageRow` shortened to pay for it (`docs/_my_changes.md`); `test_laserkeys` adjusted (no Return after the digit); checked in RVM.
- [x] **Line plotter strays (2026-12-01):** fixed in the 64K game by `-DEXACT_CLIP` and in the 128K build by the exact clip (`docs/_my_changes.md`, `tools/tests/test_lines64.py`, `test_lines128.py`); station entry check is the open item above.
- [x] **64K docking: no empty view before the tunnel (2026-12-01):** `-DDOCK_MARGIN` (all three languages, in the disks): a station accepts the approach `&30` earlier along z, `test_dock64.py margin` passes where the stock games show two empty frames (`docs/_my_changes.md`). To try: dock for real in RVM, by hand and with the docking computer, and look at the first docked screen.
- [x] **64K exact line clip (2026-12-01):** the stock clipper's stray lines (the turning station close up) are gone with `-DEXACT_CLIP` (the 128K clip in the three holes of the old clipper, `docs/_my_changes.md`, `tools/tests/test_lines64.py`: 775 -> 800 of 800 lines). All three languages. Kept for later: 16-bit projected coordinates (the 8-bit saturation that skips edges near the station is a separate cause of the empty frames before docking).

- [x] Spawn variance in the 64K build (2026-11-21): `-DSPAWN_VARIANCE` with `-DMISSIONS`, hostiles only; packs 1 and 2 dropped the Cobra Mk I and the Worm, the Constrictor and Trumbles images keep the stock start. `tools/tests/test_spawnvar.py`, `docs/_ship_spawning.md`. The Thargoid group (`spawnCommand1`) and the plans pair clear the random z sign again, so they never start behind the player (review fix, same day). Pack members start on the leader's point (2026-11-22, `spawnEscortRet`, 63 bytes per image; packs 3, 4 and 7 have no room: `NO_PACKCOH`). Left: German and French (no flight images, would need the routine in the `COMMONXX` tail), asteroid headings and traders (128K only so far), packs together in the packs 3, 4 and 7 images (36 to 40 bytes of room, needs about 63).

### General

- [x] allow Escape to exit the buy menu (goods): done (one byte, `docs/changelog_archive.md`)
- [x] Escape at the second digit of a buy or sell quantity undid nothing: fixed 2026-11-16 under `-DENHANCED` (`escQtyOperand`, same size, save key untouched).
- [x] Key pre-delay 0.43 s -> 0.16 s (`sub_403E`, `-DENHANCED`, 2026-11-10); play-tested by the user, feels faster.
- [x] `tools/z80dis.py` decoded no `push ix/iy` (missing case in `uses_hl`); fixed 2026-11-11, round trip of a fresh disassembly still byte-identical (49 instructions where 38 `db` runs were).
- [x] Fold the fixed decoder into the hand-edited trees without regenerating them: `tools/relabel.py` (done 2026-11-11 for `src/elite`: 33 `db` runs in `commonxx.asm`, 1 in `musiquex.asm`, 4 labels added; `check_src.sh` byte-exact).
- [x] Status screen tidy-up in German and French (2026-11-10, `docs/_my_changes.md`).
- [x] Station headlines in column 2 in German and French (2026-11-10).
- [x] Cash on the quantity line in German and French (2026-11-10).
- [x] stars no longer shine through the planet and sun (`STAR_OCCLUDE`, `docs/changelog_archive.md`)
- [x] star patch checked on the German and French builds by the user, 2026-11-16.
- [x] `tools/build_dsk.py --fr` builds `work/elite_fr_rebuilt.dsk` from the French Firebird disk (2026-11-10)
- [x] show different ships on load, arrow keys left/right for next (`TITLESEL`, all three builds, with the ship name; the press-space screen opens on the Cobra Mk III)

### Missions (build)

- [x] Trumble squeak: keep effect 13 (flags2 bit 5), chosen by ear with `RUN"TRUMBLE` on 2026-11-09.
- [x] Trumbles gate: offered once in the gap between the Constrictor reward and the plans offer (2026-11-09).
  - [x] Correct `docs/_memory_map.md`: the "`&9751-&97A0`, 80 bytes, filler" row is the Python/Big Trader edge block (live hull data), not free space. Doc-only, no bytes. Done 2026-11-16.
  - [x] Dead 10 bytes at `unusedGetFlightMode`/`unusedGetCloakFlag` (`&204E`, `&2053`): used by `killSpace` (kill count, 2026-11-15). Open: the 3 spare bytes of `unusedViewBorderFill`.
- [x] Fessor's Constrictor hull: he confirmed by private mail that the hull and his names and findings may be used; credited in `missions_hull.asm`, `README.md` and `docs/_references.md` (his source and beta stay out of the repo).
- [x] (done 2026-11-15) Kill count on the status page, "Rating: Harmless - 12": `src/elite/killcount.asm`, English only; German and French still need it (translated spacing, width check of the longer labels, and room: the French tail has about 65 bytes left after the laser sights).
- [x] Merge `addon-missions` into `main` (fast-forward 2026-11-16; `check_src.sh`, `de` and `fr` pass).
- [x] Macros: only `DUP` for the long runs (done); the short idioms and inline-argument calls stay as they are.
- [x] Built: Constrictor, Thargoid plans, stolen police ship (Elite Plus 4), asteroid bombardment (Elite Plus 6), Trumbles with sprites and squeak; trainer prompts, `saveedit.py`, `SHOWSAVE.BAS`, `EDITSAVE.BAS`; README and hidden files on the mission disk.

### Disassembly

- [x] Name the `dat_` variables: 109 of 176 named on 2026-11-07 (`tools/rename_labels.py`, then called `rename_dat.py`; map in `tools/rename_maps/`); `tools/check_src.sh` still byte-exact.
- [x] (done 2026-11-07: 8 tables, byte-exact) Turn pointer tables into `dw` and annotate; never rerun `tools/disasm_stock.py` into `src/elite`.
- [x] (done 2026-11-07: searched by use, `ld hl,<table>` followed by a word fetch; only `CircleParmTable` was new) Look for more pointer tables hiding behind unlabeled targets. `dustParticleAdrTable` is a runtime buffer in the code area, not a table.
- [x] (done 2026-11-07) Seed names from `work/fessor_to_stock.sym`: 1,471 of 1,581 descriptive names were already in `src/elite/`; the rest are Fessor-only code or weak `delta` matches. Last two (`cloakTick`, `commandsPatchTable`) named from callers. Remaining `LAB_ram_`/`dat_` labels need naming from callers or the Spectrum map.
- [x] Name the equipment bytes in the commander save (done 2026-11-07, see `docs/_savegame.md`). `&38E1` is the market random byte; the escape pod clears from it and so keeps alien items (`&38F2`): a confirmed off-by-one bug (`docs/_missions.md` section 3), fixed under `-DENHANCED` in all three trees (`podCleanOperand`); the default build keeps the original bytes.
- [x] (done 2026-11-07, `src/elite_de/`, `bash tools/check_src.sh de`) Do the German build (`Elite_DE_cracked.dsk`). Open: the 140 generic `sub_`/`loc_`/`dat_` labels there, the German-only routines (system data text, token printing in `COMMON2X`), `dw` tables, and a German text table decoder.

### Research

- [x] Obtain the CPC+ patch disk (UK) and diff it against the UK disk (done 2026-11-07: a one-byte patch, `&8DA0` `ED 79` -> `ED 49`, see `docs/_cpcplus.md`).
- [x] (done 2026-11-07, byte-exact vs Redbox patch, `check_src.sh` expects it) CPC+: apply the one-byte fix to `src/elite/commonxx.asm` (`getPPI_Input`, second `out (c),a` after `or 0xC0` -> `out (c),c`), assemble with `tools/check_src.sh`, and check that `COMMONXX` differs from stock in exactly that byte and equals `work/plus_patch/x/COMMONXX.BIN` (`docs/_cpcplus.md`).
- [x] (done 2026-11-07, byte-exact: one differing byte at `&8F3F`, `check_src.sh fr` expects it) CPC+: apply the fix to the French build. German needs nothing (the disk has it).
- [x] (done 2026-11-07: `work/elite_plus.dsk`; passes in Caprice32 on 6128 and 6128+, which does not reproduce the bug) CPC+: build a patched DSK from the Firebird disk and test. Still open: test in an emulator that models the Plus port order (WinAPE with Plus PPI emulation on), or on real hardware.
- [x] (done 2026-11-07: `Elite_DE_cracked.dsk` already has the fix, see `docs/_cpcplus.md`) CPC+: find the German patched disk (`Elite (G) ... Gepatcht Tastatur fur Plus.dsk`; forum attachment is gone) or apply the same one-byte change to the German routine (relocated, different address) once the German build is disassembled.
- [x] (done 2026-11-07, `docs/_missions.md`: the station takeover is the Thargoid invasion, system 0's station) Match the four missions Amtix lists (supernova, pirates take over Space Station 1, cloaking device, ECM jammer)
      to the code; the station-takeover one is not yet found. The ST and MSX sources have the Thargoid base invasion as mission 5;
      check whether Amtix's "pirates take over" is the same mission described loosely.
- [x] (done 2026-11-07, `docs/_architecture.md`) Find where the disk-drawing routine can crash when a planet leaves the screen. Open: sweep radii under 9, the screen-memory fill path (`ce2func46`) and a finer edge grid with `tools/circle_sweep.py`.
- [x] (done 2026-11-07) Verify Fessor-vs-stock findings in `extended/FESSOR_VS_STOCK.md`: nearly all flags were false positives (variables, or dead code Fessor drops). Open from it: name the stock dead blocks (`buf_5860`, `Filemenuloop` tail, `&B1/&A9` pair, `jp` stubs after `msgSupernovaMission`) and `buf_3A6C` as a data buffer.
- [x] (done 2026-11-07, `docs/_architecture.md`) Check whether `Elite_UK_original_protected.dsk` ships the Anaconda and Transporter after all: it does not. The German disk's second set of 14 blueprints is a second copy of `COMMONXX` in the raw image (tracks 7 and 27; all 17 sampled windows occur twice), not a new ship set; why the copy is there is unknown (`iDSK -l` lists only one `COMMONXX.BIN`).

### Missions (plan and phases)

- [x] Phase 0: no fixed-table save key needed (2026-11-08), DSK writer is `tools/build_dsk.py` (the dead-code reclaim is cancelled: there is none).
- [x] Phase 1-3: mission state byte, text compressor (`tools/textenc.py`), hull converter (`tools/fessor_hull.py`), Constrictor mission: built.
- [x] Phase 4: Thargoid plans and the Navy energy unit: built.
- [x] Read the Trumbles code in the C64 source (done, in `docs/_missions.md`). Still unread: `TRIBTA`/`TRIBMA` sprite count, inventory print, escape pod.
- [x] Decided: Trumbles are ported, with sprites (270 bytes) and squeak (`docs/_missions_built.md`).
- [x] (done 2026-11-07, `docs/_missions.md` "Colours") Check which of the two-colour sprite pens exist in every view (`setInks`) before drawing anything into the off-screen bitmap: only pen 2 (ink 20, black) is fixed in views 0-3; pens 0/1/3 vary by system, supernova mode and cloak. Confirmed in cpcxray (all 8 systems, supernova mode, cloak, energy-bomb flash); explosion flicker of pen 3 is listing-only.
- [x] (done 2026-11-07, `docs/_missions.md` section 3) Check the ten system names of the Constrictor and Plans chains against the CPC name generator: all ten exist once, in the right galaxy.
- [x] Decided the mission order and trigger: fixed chain Constrictor -> plans -> stolen ship -> asteroids after the stock missions, Trumbles independent (`docs/_missions_built.md` section 1).
- [x] Read the ST Cougar mission (`$40-$41`) and compare with the CPC Asp code (done 2026-11-07, table in `docs/_missions.md` section 1).
      "elite-msx-skoolkit" does not exist online; `elite-skoolkit` is the Spectrum one and `ricbit/elite` the MSX one (cloned, `docs/_references.md`).
- [x] Read the CPC's laser-only Asp draw test and the non-laser gate reset (done 2026-11-07, source only, not yet traced in cpcxray): `todoWorkVariable` -> `aspMissionState`, `LAB_ram_5755` -> `drawShipDistanceCheck`, `LAB_ram_5175` -> `aspGateClearIfBlueprint1E`, `LAB_ram_517c` -> `aspGateReset`. 
- [x] (first pass done 2026-11-07, `docs_other/_spectrum_map.md`) Mine `work/ext_msx/skoolkit/src/elite.skool` (Spectrum) to seed `src/elite/`: 43 names, ~140 cross-reference comments. Maths, circle, text, chart, trade, movement and spawn routines now commented (about 170); open: the 25 matched routines still without a comment, the unmatched rest; match the rest (routines the CPC splits differently); label `sqr_table` (`&C600`) and the default commander (`&39D1`).
- [x] Stolen police ship: built from the Elite Plus logic (`docs/_missions_built.md`).
- [x] Settled the two save-format disagreements with the type-in (2026-11-07, in-game jump): `&48` is the tech level minus 1 (`presentTechLevel`), and y is at `&43`, x at `&45`; see `docs/_savegame.md`.
- [x] Scan the `db` runs of `COMMONXX` for unreferenced code (`tools/dbcode.py`): about 130-155 bytes in six routines, plus 28 bytes of labelled
      dead code (`tools/deadcode.py`). See `docs/_architecture.md`.
- [x] (done 2026-11-08, `tools/dead_trace.py`, two 700-key runs; static check too) Those six chains are live code or a buffer, not dead (`docs/_architecture.md`). Free space is the 610-byte tail only.
- [x] (done 2026-11-09) Dynamic labels share prefixes in all three trees: `smc_` for the 59 self-patched code/operand labels (`smc_patchInk0`, `smc_PatchAND_1`, ...; `smcIndicatorPatch1/2` kept), `buf_` for 14 runtime buffers (`buf_5860`, `buf_3A6C`, `buf_3B3F..3B69`, `buf_1B2A..1B73`, `buf_7406`). Left alone: `altJrPoint*` (jump targets), `commandsPatchTable` (a table), the `equ` aliases and the operand labels without `patch` in the name (`dvRotatePixmask`, `irds22`, ...). `check_src.sh`, `de`, `fr` pass.
- [x] (2026-11-08, branch `missions-foundation`) `tools/textenc.py` and `tools/size_report.py`; open there: fixed-table save key, state bytes in `&38FD/&38FE/&3905/&3906`, string-table entry point, `chkMissions` dispatch, `-DMISSIONS` variant.
- [x] (2026-11-08) No fixed-table save key needed while the `EquipShip` window stays unchanged (`tools/size_report.py` checks it).
- [x] (2026-11-08) `-DMISSIONS` scaffold in `src/elite` (tails as conditional includes, `missionOrder` 21 bytes); next: string-table entry point, `chkMissions` dispatch, state-byte accessors, then mirror to `elite_de`/`elite_fr` if the missions are kept.
- [x] (2026-11-08) Docking hook, string-table entry (`missionShow`) and `missionState` byte `&38FD` working in cpcxray; next: accessors for the other state bytes, a real docked mission (Constrictor briefing), custom-token text measurement.
- [x] (2026-11-08) Constrictor docked part built and tested (offer, hints, reward; 772 bytes of the 812-byte docked tail). Open: flight part (hull, spawn at Orarra, kill hook setting state 3), shrinking the text (galaxy-1/2 briefings share most words; custom tokens; system names from the seed), Plans/Trumbles.
- [x] (2026-11-08, branch `mission-constrictor`) Hull in the flight tail (261 bytes) and ship type 19 via `mxShipTable`; flight tail 280/610 used. Wireframe close-up done (`work/xray/output/missions_constrictor_closeup.png`). Spawn at Orarra and the kill hook are built and tested (flight tail 441/610). Special behaviour built (only military lasers or better hurt it; flight tail 477/610). Open: play the whole chain through once in a real game (galaxy change, Orarra spawn, real kill, reward); check its ECM and missiles from the hull header; then Plans.
- [x] (2026-11-08, branch `mission-plans`) Thargoid plans built and tested: docked 402 bytes, flight +98 (575/610 with the Constrictor). Constrictor + Plans docked do not fit together (802 + 402 > 812): overlay or shared code/text needed. Open: real playthrough, Trumbles branch.
- [x] (2026-11-08) Overlay scheme built and tested (stub 97 + MISSIONC 711 / MISSIONP 362; docked tail 808/812; flight tail 575/610 with both missions). Open: the flight side is still resident (Trumbles needs room: shrink or overlay the flight code), name-hash order when Trumbles exists, shrinking the Constrictor text (the two briefings share most words), a real playthrough.
- [x] (2026-11-08, branch `mission-trumbles`) Trumbles built and tested; flight code is now overlaid too (images 125/587/223/286 bytes, vectors + launch hook); docked max 787/812.
- [x] Trumble sprites built (up to six, pen 3, `missions_trumble_art.txt`); count thresholds are in.
- [x] Constrictor flight image: now 609 of 610 bytes; trimming is tracked under Missions above ("Space").
- [x] Trumbles sound done (effect 13).
- [x] Branches are merged into one: `addon-missions` contains all of them; only its merge into `main` is open (see Missions above).

### Build and test

- [x] (done: `tools/saveedit.py`, `EDITSAVE.BAS`, `SHOWSAVE.BAS`) Build a commander save editor (`tools/`): show every field of a save (name, cash, kills and rank, legal status, galaxy,
      fuel, missiles, lasers, equipment, cargo, market stock, mission variables and flags such as the cloak and jammer bits)
      and let the user edit them, then write a valid save: re-encrypt with the right build's key (English `&2BE`, German
      `&2C2` in `LARGEAXX`) and recompute both checksums. Cash is a word pair (thousands of Cr plus decicredits), see
      `docs/_savegame.md`. Nicer than patching the default commander in `CHEAT`; `tools/savedec.py` already decodes, and `tools/elitekey.py` reads the key straight from a game disk.

### Housekeeping

- [x] Removed the redundant extractions in `work/` (done 2026-11-07: `ext_EliteSource`, `ext_EliteMasterSource`, `ext_ELITE_EXT_DISK`, `build_fessor_run`; each checked byte-for-byte against an archive that stays). `ext_st`, `ext_nes`, `ext_msx` are reference clones in use (tools read `ext_msx/skoolkit`), so they stay.
