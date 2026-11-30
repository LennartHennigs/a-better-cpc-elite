# Open items, full text

The one-line items in `TODO.md` link here. Moved unchanged; edit both when the status changes.

## Ship packs

Ship packs (`docs/_ship_packs.md`): play through a few jumps and launches (pack mix, 2 s load after a jump, asteroid crowding with `-DTRAFFIC`); try hiding the pack load (load at the end of `DockingSequence`, or chunked during the launch tunnel); Boulder and Transporter do not fit yet; check the new hulls' role flags and kill values against the C64 table.

## Added missions, English only

Added missions (Constrictor, plans, stolen ship, asteroids, Trumbles) are English only: no translated texts, and the mission disk and hooks are built only from `src/elite` (`build_dsk.py --missions` refuses `--de`/`--fr`). The biggest gap between the builds. Suggested: port the texts to German first, then French (same free-space limit as the flight images; the overlays carry the text).

## Write-protected save

Save on a write-protected disk resets to BASIC (seen in RVM on the mission disk). The game's own hook only catches AMSDOS's "Retry, Ignore or Cancel?" message (`LAB_ram_855e`, `checkMedia`); whether the stock game behaves the same, and what a graceful handler would cost in bytes, is untested (needs a clean boot in cpcxray on a read-only disk; `firebird_at_entry.sna` is not valid for disk-menu tests). Suggested: catch the AMSDOS error in `checkMedia` and return to the menu; measure the byte cost in the flight image first.

## Legal status number

(deferred 2026-11-16: no room in the mission build, left for now) Legal status number on the status line ("Status: Offender - 25"): a shared printing routine plus two small entries, about 14 bytes more in the head of every flight image; the images have 0 to 2 bytes left (2026-11-15), so it fits only without `-DMISSIONS` (about 450 bytes free in the tail) or after dropping the Trumble squeak (17 bytes, Trumbles only) and more in the packs. Also open: the kill count and the status number in German and French (spacing, width of the longer labels).

## Laser sights on the mission disk

Laser sights on the English mission disk: `-DENHANCED -DMISSIONS` keeps the stock cross because the sights (108 bytes) do not fit beside the flight images (about 13 bytes short after the cuts that keep the missions as they are; measured launch-table cut: 2 bytes per image; see `docs/_my_changes.md` "Laser sights"). Needs space in the `COMMONXX` tail (images T 608, packs 1/2 606/604, C 606 of 608 since the kill count) or a hull less in packs 1 and 2. The French sights are untested in an emulator (the German ones were played by hand). Suggested: move the sights into an overlay, or drop a hull from packs 1 and 2 to make the 108 bytes.

## Real playthrough

Real playthrough of the whole chain with save and load (so far only forced states, direct calls, the trainer pokes and a booted disk). A real docking triggering each offer has not been seen in the running game. Suggested: script it with cpcxray from `firebird_in_flight.sna`, forcing each offer by docking, saving a snapshot at each step.

## Furs when the Trumbles die in a sun

Optional: furs when the Trumbles die in a sun. Idea: when the sun brings the count to 0, add a fixed 4 t of furs (good 11, `cargoHold+11`), capped by `cargoSpaceFree`. Costs about 24 bytes in `mxSunImpl` (Trumbles image has 8 spare, limit `&9FFE`), so 16 bytes must be freed: cutting the sprite from 14 to 10 rows does it (drop rows 0, 6, 12, 13 of `missions_trumble_art.txt`, `ld c,10` in `mxBlit`). Once per commander (the offer is made once), so no trading exploit. A scaled amount (peak count) needs a stored byte and more space. Also a death sound for the sun: reuse an existing effect via a bit in `sfxFlags2Bitmap` (about 5 bytes), pick by ear with `TRUMBLE.BAS`.

## Hull dedup

Hull dedup behind `-DENHANCED`/`-DMISSIONS` (default keeps the original bytes): point the Splinter header's edge offset (`shipdatSplinter` +14) at `shipdatCapsule`'s edge block and drop the duplicate 24 bytes; move the later hulls down so the free tail grows by the same amount. Check the Splinter and Capsule faces and all other sub-blocks for partial overlaps first (only whole equal blocks were compared; Cargo/Pirate1/Thargon differ). Risks as in the hull compression item: shifted tail addresses, `check_src.sh` marker, all three trees, `tools/tests/test_flight_hull.py` per ship.

## Spawn variance in the 64K build

**Built 2026-11-21 for the English `-DMISSIONS` builds (hostiles only; see `docs/_ship_spawning.md`); the plan below is kept for the German and French builds and for what differs.** Plan, 2026-11-21. The 128K build has `SPAWN_VARIANCE` (commit `ff0a988`, `spawnVariance` in `src/elite128/lasersights128.asm`, 59 bytes, `docs/_ship_spawning.md`): a hostile (bit 2 of the ship's byte `+33`) starts at x_hi, y_hi random 0 to 63, z_hi 32 to 63, random z sign, and a ship behind the player inside the rear cone is put in front (front 270 degrees). Port it to `src/elite` behind `-DSPAWN_VARIANCE` (default build keeps the original bytes; `check_src.sh` en, de, fr).

**Why it does not fit today.** With `-DMISSIONS` the routine has to be in every flight image, about 62 bytes each (59 + the call). Images against the 608-byte limit: default 182, packs 3 to 7 448 to 508, mission images P, S, R 284, 379, 303 (all fit); pack 1 606, pack 2 604, Constrictor 606, Trumbles 608 (do not). The main binary has no spare bytes either. Dropping a whole pack frees nothing for the others: each image is separate.

**Decisions (2026-11-21).**
- Packs 1 and 2 lose one hull each: drop the **Cobra Mk I** and the **Worm**, keep the Gecko (replaces the Sidewinder) and the Moray (replaces the Krait). Images become about 405 and 425 bytes (467 and 487 with the routine). Both packs then use the single-type test of packs 3 and 4 (`cp 16 / ret nz`, `cp 17 / ret nz`) and the `ASSERT` on adjacent records goes. All seven packs stay in the picker; the 64K build has 7 of the 9 pack hulls, the 128K build keeps all 9 (so README, `_ship_packs.md`, `_my_changes.md` counts differ between the two).
- The Constrictor and Trumbles images do not carry the routine: a `ret` at its entry, so spawns during those two missions keep the stock corner start. The Trumbles image has 0 to 1 spare bytes: find the byte (or use an 11th vector in the table) before relying on it.
- The pack hulls are no catch: the role bytes ANDed with `&6F` have bit 2 set for Gecko, Cobra Mk I, Worm, Moray, Mamba and Adder (the Sidewinder and Krait stand-ins, so they get the variance) and clear for Boa, Anaconda, Shuttle and Boulder (traders and rocks, left alone). Checked statically in `src/elite/missions_ships.asm` and in the 128K flight images. `docs/_ship_spawning.md` line 29 says the opposite for the pack hulls: fix it.

**Steps.**
1. Cut packs 1 and 2 in `missions_flight_k.asm` (`FL_1`: Gecko only, `FL_2`: Moray only), `tools/fessor_ships.py` and the build lists, the 64K ship viewer data if it lists the two hulls, `tools/tests/test_ship_packs.py` (packs 1 and 2 expectations). Build; read the real image sizes (`mxFlightEnd`, `ASSERT <= &9FFE`). `check_src.sh` en, de, fr.
2. The 3-byte `call` at the end of `spawnShip` (`src/elite/commonxx.asm`, before `xor a / ret`; the routine must not leave A changed: the 128K call sits before `xor a`). The main binary has no spare bytes: the 18-byte pirate block (`jr nz,spwnIsNoPirate` to the two `and 7` stores) may be merged or shortened to make 3. If not, a `jp` in place of `xor a / ret` costs 2.
3. The routine (port of `spawnVariance`, `getRandomNumber` instead of `GETRND`, no bank handling) at a fixed entry label at the start of the flight tail in the default and pack images, so the call in `spawnShip` needs no vector; the opt-out images put a `ret` there. Non-missions builds (`make original`, enhanced, de, fr): the routine goes into the free tail of `COMMONXX` (610 bytes, 128 for the laser sights, about 480 left; check each locale).
4. Tests: sample `spawnShip` 80 times per hostile type (Sidewinder, Krait, a pack hull, a Python pirate) as in the 128K check (ranges, none in the rear cone, 12 to 25 of 80 behind); types 8, 15, 18, traders, asteroids unchanged; the Constrictor and Trumbles images spawn as stock; `test_ship_packs.py`, `test_launch.py`, `make test`, `make test-emu`. Play test: does a ship from the side or behind feel right?
5. Docs: `_ship_spawning.md` (64K section, fix line 29), `_ship_packs.md` (table, hull count, limits), `_missions_built.md` (image sizes), `_my_changes.md` (new switch and slot), `README.md` (counts only, no mission names), `src/disk/README.TXT` (one short line), `CHANGELOG.md`, `NOTICE`/credits unchanged. Note the port in `TODO_128K.md` ("the same switch in the 64K build").

**Not in this item:** asteroids and traders. Packs staying together (`spawnEscortPack`) was added on 2026-11-22 inside `mxSpawnVar` (the stack-peek design, 63 bytes; not the bank 6 module of the 128K build): `docs/_ship_spawning.md` "The 64K build". Image sizes with it: default 309, packs 1 and 2 525 and 545, pack 5 575, pack 6 587 (room 21), P 414, S 506, R 430; packs 3, 4 and 7 (568 to 572) skip it (`NO_PACKCOH`).

## Remaining dat labels

The remaining 7 `dat_` labels in `src/elite/` (counted with `grep -c "^dat_"`), checked 2026-11-09 (23 before this pass). Done: 16 address/message-id immediates
  (`&2000 &4000 &3FC0 &7F00 &7F01 &7F03 &7F10 &7F89 &640A &7B05 &6170 &7EFD &80FF &C03F &C040 &CE00`) are numeric operands in
  `src/elite`, `elite_de` and `elite_fr`; `dat_6161`/`dat_6163` are `smcIndicatorPatch1/2`; 2026-11-09: `&2710 &5B4E &5C4C &58C1 &FFFF` also numeric, and renamed
  `saveChk0..3` (`&0F5B-&0F5E`), `edgeVecX/Y/Z` (`&5921-&5925`), `catalogBuf`, `tempString1End`, `casOutAddr`, `keybFlags0` (`&8E23`, a flag byte decoded as `adc a,h`).
  `dat_2F36` is now `fuelPriceByte`, `dat_38DE` is byte 2 of the credits high word. Left: `dat_0F01` (code label whose address is loaded), `dat_38DE`, `dat_38E1`
  (cargo/market bytes, see `docs/_savegame.md`), `dat_3D2D` (planet-type byte after the target seed), `dat_8427` (return-address stub), `dat_90A2` (inside ship data).
  - **Variables with an unknown role**: `&1B2A-&1B73` (entity slot workspace), `&38DE`/`&38E1` (block pointers; `&38E1` is the
    market byte, see `docs/_missions.md` section 3), `&3B3F-&3B69` (galactic chart buffers), `&3D2D` (7 bytes after the target
    seed), `&5921-&5925` (three words in the ship-edge drawing code), `&1BE3`, `&2F36`, `&864B`, `&C083`, `&FFFF`, and `largeaxx`
    `&0F01-&0F5E` (save menu; `&0F01` is a code label whose address is loaded).
  - **Labels inside or between instructions** (dead code or operand bytes, name or fold into the neighbour): `&2710`, `&3A6C`,
    `&5860`, `&58C1`, `&5B4E`, `&5C4C`, `&7406`, `&8427`, `&8E23`, `&90A2` (label inside ship data; the end sequence clears 5 bytes from it).
  Method that worked: align the declaration order of Fessor's variable blocks (`extended/source/EliteMasterSource.asm`) with
  the stock block by count of bytes, check one anchor (`work/fessor_to_stock.sym`) and the initial data value, then read the uses.

## Particle explosions

Particle explosions (`-DPARTICLE_EXPLOSION`, compile switch, off = today's behaviour; plan only) and **the 11 original BBC ships** as optional flags. Today (`todoDrawExplosions`, `common2x.asm`): a sound and 15 expanding rings (`drawradius` + 2 per ring, `SUB_ram_e74c`) at the screen position cached for the exploding slot (`cache_explosion_screen_pos`, flag bits 4 and 5), `sfxFlags2Bitmap` bit 6 for the sound. The C64 and BBC (`DOEXP`/`PTCLS` in `work/ext_c64`, `ext_bbc`): at each of the first n projected vertices (n from the blueprint's explosion-count byte) a cloud of 1 to 8 particles, offsets = random x cloud size, size = 8 x counter / distance, the counter starting at 18 and rising by 4 per frame; the random numbers come from four seed bytes kept per ship, XORed with the vertex index, so the cloud is the same every frame; points are clipped and plotted with a size from the distance; the C64 adds a sprite flash on the first frame. How it fits here:
  - Keep the sound and the ring flash as the first frame; the particles take over after it. No erase pass (the off-screen bitmap is wiped every frame; the per-ship seed keeps the cloud coherent).
  - Code in a bank 6 module, not in the glue: replace the ring code in bank 7 by a far-call stub (the `hullDraw` pattern: resident stack, config C6, call, `mapMain`, stack back), the particle code (150-250 bytes) in bank 6 with its own pixel plot (bank 7 is hidden in C6), a new stage chunk in the blank bytes of `COMMON2X` (check blankness in `build_dsk128.py`) and a vector next to `fillHullEntry`; per-slot state (cloud counter, 4 seed bytes, 8 slots) in a bank 6 table, reset when a slot starts to explode.
  - Phase 1: one cloud at the cached screen centre, radius from the counter and the distance. Phase 2: clouds at the vertices (`hullVertexBuf` already holds the projected ones for the fill), n capped at about 12; check that the explosion-count byte of the CPC blueprint is where the 6502 header has it.
  - The counter step must be larger than the 6502's 4 (the CPC draws 5 to 6 frames per second), or an explosion would last 10 seconds. Cost: up to about 28 x 8 = 220 dots a frame, roughly 10 ms; clip to the 256 x 128 viewport and skip vertices behind the viewer.
  - Checks: screenshots at several distances and counter values, frame time with several exploding ships, the special explosions (Constrictor, station, escape pod), the pens used by the flight view.

## Clipping v2

Plan and estimate, 2026-11-21. Trigger: a thin stray triangle when flying close to the station (RVM state `Untitled.rvmstate`, screenshots 21:08; `TODO_128K.md`).

**What goes wrong.** `getVertex` (`fill.asm`) turns the engine's projected vertex (x magnitude, y magnitude, flag) into absolute 8-bit coordinates and CLAMPS it into the viewport (`VIEW_X0..X1`, `VIEW_Y0..Y1`). A vertex that is outside the view but not flagged off (`bit 7`) therefore moves to the border, which bends the edges of every triangle that touches it (the sliver) and also feeds wrong coordinates to `cull`, so a face can be culled or kept wrongly. In the saved state vertices 0, 2, 5, 7 of the Coriolis were at y = 147, -10, 168, -25 (view 0..127). Vertices flagged off view (`bit 7`: the engine's own limit, magnitude over 255 or behind the viewer) still drop their triangle; the engine keeps no 16-bit projection, so those cannot be recovered (a hull right in front of the slot will still lose triangles; the plan fixes the "a few pixels outside" range, which is what the screenshots show).

**Design.** Keep the fast path as it is (all three vertices inside the view: `getVertex` -> `cull` -> `fillTri` with 8-bit coordinates). Add a slow path for triangles with a vertex outside the view:
1. `getVertexWide`: the same vertex as signed 16-bit x, y (x = 127 -/+ xmag, y = 63 +/- ymag; range -128..382 and -192..318) into a small buffer; a flag `V_CLIPF` says that a vertex is outside (set where `getVertex` now clamps).
2. Trivial reject: all three vertices beyond the same side of the view -> drop (cheap, and the common case for the big side faces).
3. `cullWide`: the sign of the cross product with 9-bit signed differences (one shift-and-add 9 x 9 multiply, used twice), instead of the clamped 8-bit `cull`.
4. Sutherland-Hodgman against the four view sides on the 16-bit triangle (a polygon of at most 7 vertices; one generic pass routine run four times, intersection = interpolation by a 9-bit multiply and an 18 / 9-bit divide, shared with `cullWide`).
5. Fan-triangulate the clipped polygon (all vertices are inside the view now) and call `fillTri` for each triangle with the same pattern.

**Where it lives (no resident bytes).** A new block `fillclip.asm` at `&4840` in bank 6 (free: `&4834-&4EFF`, 1,740 B; `docs/_memory_map_128k.md`), assembled separately with the fill symbols (`fillTri`, `V_*`, `VIEW_*`, `PATS`) like `spawnmod.asm`. The fill region has 5 spare bytes (`fillEnd` `&43CB`, limit `&43D0`), so `getVertex` and `cull` (about 100 bytes) move into the new block, which frees that room for the dispatch in `fhLoop` (a flag test after the third vertex and a `jp` to the slow path). The boot copy costs nothing: stage the block directly behind the spawn module (`STAGE+0x3240`, if the 960 bytes there are blank pixel bytes: check with the blank-block assertion in `build_dsk128.py`) and raise the immediate `ld bc,0x0240` of the existing module `ldir` in `bankInit` (no new instruction); if that area is not blank, restage both at `STAGE+0x3800` (`ld hl` immediate changes, still no new bytes). Variables (two 7-vertex 16-bit buffers, about 60 bytes) go into the new block or the free end of the `&4F00` page.

**Size.** About 320 to 380 bytes of code (wide vertex 30, `cullWide` 70, multiply and divide 60, clip passes 100 to 130, fan and dispatch 40, glue 20) plus 60 bytes of variables: fits the 1,740 free bytes with room. `ASSERT`s: block end `<= &4EFF`, `bankInit` copy length equals the staged length, fill code `<= &43D0`.

**Speed.** Only triangles with an outside vertex take the slow path. A clip is about 15 to 25 thousand T-states (4 to 7 ms) per triangle, so a station filling the view (10 to 20 such triangles) adds roughly 50 to 120 ms to those frames, on top of the fill itself (a close hull already costs about 250 ms); the trivial reject removes the faces that are entirely outside. Frames with no clipped triangle are unchanged (one flag test per triangle, about 1 us).

**Tests.** (a) Load the saved state in cpcxray (`tools/rvmstate.py --sna ... --curcfg`): the sliver must be gone and the face edges straight. (b) `test_hulls128.py` with `POS=0,0,z` for the station and a few big hulls at 4 to 5 distances plus a roll (set `ix+9..` orientation words), screenshots before and after. (c) A Python reference: take `VBUF` and the triangle records from a snapshot, clip and rasterise in Python, compare with the game bitmap at `&A000` (the prototype in `tools/proto_fill/` has the fill) and require over 99% of the pixels equal. (d) Frame time with `test_frametime.py --ship 0,2` before and after (fast path unchanged, slow path as estimated). (e) `run_all.py --emu128`, `test_flip128.py`, the title ship viewer (it draws every hull at a set distance: no change expected).

**Effort.** About 3 to 4 hours of work in four steps: (1) move `getVertex` and `cull` into the new block, the staging and the `bankInit` immediate, byte-identical output on the fast path (45 min); (2) `getVertexWide`, trivial reject, `cullWide` (60 min); (3) the clip passes, fan and fill, first against the saved state (75 to 90 min); (4) tests, timing, docs (45 min). Risks: 16-bit arithmetic slips (the reference rasteriser in test (c) is the safety net), the unverified blankness of `STAGE+0x3240`, and the remaining holes for engine-flagged vertices (documented limit).

**Not covered.** Vertices flagged off view by the engine (magnitude over 255 or behind the viewer) still drop their triangle. Fixing that needs the engine to keep 16-bit projected coordinates (the 6502 original does; this port stores 8-bit magnitudes in `buf_5860`) or a clip against the near plane in 3D before projection: a separate, much larger change in code that has no free bytes.

## Ship scanner (buy item)

Plan and estimate, 2026-11-22; deferred. A new item in the equipment menu: in flight a key (`I`, unchecked: see step 2) starts a scan, and 2 s later the name and stance of the ship in the crosshair appear, e.g. `Cobra MK I (H)`. **128K build only.** Estimated from reading the source only: nothing was built or measured.

**Why not 64K.** The cap `ld a,0x0E` of `EquipShip` lies inside the 104 bytes that decode every commander save, so a 15th item changes the save key (ask the user first); the `LARGEAXX` docked stub area has 0 spare bytes; with `-DMISSIONS` every flight image is full (C and T 0 bytes, the others 21 to 40), so about 300 bytes of names and code would cost another feature. Cheapest 64K variant if ever wanted: stock 19 types, short names, no Cobra MK I.

**Pieces (about 300 to 350 bytes, most of it names).**
1. Menu item 15 in the bank 4 `LARGEAXX` copy (the 128K tree has its own save key): price entry (3), name text, cap `0x0E` to `0x0F`, own branch in `eqShoppingloop` (items from 13 up go to the laser path; the generic slot lookup would hit `galaxySeed`). Flag byte: `equipSlotMiningLaser` or another unused slot, already inside the save block. About 30 bytes. Also show it in the status screen's equipment list.
2. Key: a free flag bit in `tblKeyboardMatrix2` (check that `I` is unused, else pick another key), a countdown byte.
3. Target: `shipInCrosshair` (set in `handleEntitys`, used by the missile lock). Copy the slot at the key press; when the countdown ends, check the slot is still alive and the same type.
4. Text: type to name (table of about 10 bytes per name: 19 stock types plus the pack types 20 to 28 that exist only while their flight image is loaded, so the table must follow the image), `(H)` from bit 2 of `ix+33` (hostile). Print like `titleName` (own string routine, not the token table).
5. Where: logic and name table in a bank 6 far-call module (about 2.3 KB code space; the `hullDraw` pattern); the resident hook is 8 to 12 bytes, put in the overlay on `bankInit` (`lasersights128.asm`: 6 bytes free, the stage slot allows 14). Show the line with the in-flight message path (`prinFlightMessage`) or a fixed text row.
6. Page flip: a line drawn into one screen bank flickers. Draw it into both banks or add a zone to `dbCopy` (`fill.asm`, `dbZ*`).

**Checks.** cpcxray: buy the item (cash drops, flag set, saved and reloaded), press the key at a spawned hostile and at a trader, `screen_text` after 2 s and before; ship leaves or dies during the scan; no item bought = no effect; `test_flip128.py` (banks equal), `run_all.py --emu128`, frame time unchanged without the key.

**Effort.** About 1.5 to 2 days: half a day for menu, flag and save round trip; one to one and a half for the flight part, the flip-safe print and the tests. Risks: the flip, the resident hook bytes, pack-dependent names.

## Line plotter overshoot

Found 2026-11-29 while porting the 128K flight view to screen RAM (branch `direct-draw`). The line routine (`SUB_ram_7c45` / `drawLaserLine` in `common2x.asm`, loops `drawVerticals`, `drawHorizontals*`) sometimes draws lines that run past the 256x128 view.

**Evidence.** Default 128K build (`DIRECT_DRAW` off, linear bitmap at `&A000`), wireframe forced by patching `call hullFindType` in `hullDraw` to `scf / nop / nop`, a Cobra spawned straight ahead (`z` high byte 1), write watch in cpcxray on `&9F80-&9FFD`: the line plotter writes there (`&9F96`, `&9F9C`, `&9FDC`, `&9FE6`), that is lines -1 to -3. One captured line: entry at `&FB49` with HL `&17CD`, DE `&230A`, C `&0C`; the plotter starts at `&B257` (line 73), `drawVerticals`, going up, count D `&4D` (77 pixels), slope step B `&45`: it ends at line -3. The stock 64K Firebird game with the same routine did not write below the bitmap for a Cobra at four distances (a control watch on line 0 shows its lines do reach the top edge), so the trigger is a specific kind of line.

**Suspect (not confirmed).** The endpoint test at the start of `SUB_ram_7c45` only looks at the low bytes (`cp 0x80` for x, `cp 0x40` for y) to set bits 0 and 1 of B; the overflow flags in C bits 2 and 3 are not part of that test. With the example (C = `&0C`, E = `&0A`) B and 3 is 0 and the code takes the path at `LAB_ram_7cc0` that clips only the first endpoint, so the far endpoint is drawn unclipped. To confirm: decode the flags of the captured line and follow `todo_calculationstuff`.

**Why it matters.** Lines below the view end at `&C000+`: the screen in the 64K game, RAM bank 7 (`COMMON2X`, code) in the 128K configurations C1/C3: unchecked. Lines above end in `&9F80-&9FFF`, the zero tail in stock but the end of the flight image in the `-DMISSIONS` builds (Trumbles and Constrictor images are full up to `&9FFE`). In the screen-layout branch the same overshoot hit the circle code in a screen gap and reset the game; there the y step now stays on lines 0 and 127 (`plotYStep` in `direct_draw.asm`).

**Next steps.** (1) Watch `&C000-&C07F` the same way in the 128K and 64K builds, and `&9F80-&9FFD` on `elite64.dsk` (needs a flight snapshot of it). (2) Decode the captured line and confirm or drop the suspect. (3) Fix in the clip (or clamp the count), which costs bytes in the full `COMMON2X`/`COMMONXX`: measure first; a cheaper guard is a `ret`-style check in the y step.

**Update 2026-11-30.** The user saw the same off-angle line on the stock bitmap build (`build/elite128_bitmap.dsk`, `DIRECT_DRAW` off) when leaving the station in the rear view, so this is the Spectrum clipper, not the screen-RAM change. The skoolkit notes of the Spectrum game (`work/ext_msx/skoolkit/src/elite.skool`, routine `draw_clipped_line`) call it "a tuned, approximate clipper (not exact Cohen-Sutherland)", so some overshoot is by design. In the bitmap layout a wrap past column 0 or 63 lands on the margin or the next line and goes unseen; in the screen layout it lands 24 lines away and shows as a stub. Input encoding (checked with the tests): `HL` = (x1, y1), `DE` = (x2, y2) as magnitudes from the centre of the view, `C` = sign bits (0 y1, 1 x1, 2 y2, 3 x2; a set y sign is below the centre, a set x sign left of it); a point is on the view when x < `&80` and y < `&40`; `drawEnemyLaser` passes `HL` = (255 - r, r) and `DE` = the gun vertex.

**Fix that exists.** Branch `direct-draw`, `src/elite128/direct_draw.asm` `ddClipLine` (commits `dae00f6`, `40fa04b`): the three pushes at the start of `SUB_ram_7c45` become `jp ddClipLine`; it converts both points to quarter pixels (x = `&7F` -/+ magnitude, y = `&3F` +/- magnitude), clips to x 0-254, y 0-126 by Cohen-Sutherland with the intersections found by bisection (about ten halvings, no multiply or divide), converts back to magnitudes and signs and jumps on, so the stock code sees both ends on the view. 437 bytes in bank 2, no measurable frame time. `tools/tests/test_lines128.py` (that branch) checks 800 lines against the ideal line (wire and laser; the stock clipper fails about one in five). The 64K game has no such room (`COMMON2X` and `COMMONXX` are full): options are a smaller clip, an overlay or the flight-image tail, or only guarding the x wrap.

**Station entry (video of 2026-11-30, `Bildschirmaufnahme 13.27.06`, on the user's Desktop).** Frames: 0:09 the big orange face with a hatched side face and a dotted diagonal edge crossing it; 0:12 to 0:14 face and blue entry slot rotating, filling the view; 0:15.5 the slot as a long diagonal sliver; 0:16 empty space with one hatched triangle (past the entry), then the landing starts. Seen on the bitmap build too. Hypotheses: the clipper (edges are drawn by the line plotter), the clamped vertices of the hull fill (`getVertex` clamps a vertex outside 0-255 / 0-127 that has no flag bit 7, which bends its triangles), a face whose vertices lie behind the camera. A staged station at `z` `&400` to `&2800` shows nothing like it, so a state close to the station (RVM, `tools/rvmstate.py --sna ... --curcfg`) is needed.

**Elite 3 did replace this routine** (2026-11-30, `docs/_elite3_novosibirsk.md`): at the same stock address `#B044`, same call interface, it clips arithmetically by the ratio of the increments in 8.8 fixed point, limits y to 63 and the outer x to 119 (the 240-pixel view), re-tests after each cut and keeps a few original quirks. Its source is in `work/ext_e3_disasm/Source/Game/Wireframe/DrawClippedLine.asm` (read only, unlicensed; learn the idea, write our own). It fits the slot of the old routine (the old table stays in the image unused), so it may be a smaller fix than the 437-byte bisection clip.

**Next.** (1) A state just before the entry distorts, on the stock bitmap disk. (2) Draw its edges and the fill separately to see which one bends. (3) Port or guard the clip for the default builds once the bytes are known.

## Elite 3 Spectrum code

Goal: learn what the Novosibirsk Elite (`docs/_elite3_novosibirsk.md`) changed against the stock Spectrum Elite, routine by routine. 2026-11-30: a published source reconstruction was found (`DeadlyKom/DisasmElite`, see the doc; the author's own source is not published), so the plan of unpacking the disk in an emulator is not needed. Third party and unlicensed: read only in `work/`, our own words in the docs, no code copied.

1. Read `work/ext_e3_disasm/Docs/Functions.md` (every routine with its address) next to the stock sources: `work/ext_zx128` (Elite 128K, the base) and the 48K skool disassembly; the stock routines have the same addresses in the patched game, so the list of new or changed ranges is short: the blocks `#5D70-#70AF` and `#F0EB-#FC0F`, the line clipper at `#B044`, and the touched spots in Combat, Motion, Objects, Trade, Travel, Menus.
2. Ship interaction (the biggest change in play): object metadata with linked targets, `ChooseLinkedObjectTarget`, `ScheduleLinkedObjectLaser`, `SetObjectAggressionFlag`, the tactics in `Motion`, variant slots. How does a ship pick another ship as its target; how are pirates, police and hunters told apart; what do escorts do?
3. The line clipper at `#B044` (arithmetic, 8.8 slope, limits 63 and 119): compare with our overshoot problem (`docs/_todo_notes.md` "Line plotter overshoot") and with `ddClipLine`; could it be a cheaper or smaller fix for the 64K game?
4. The missions and the war: state fields in the 102-byte commander block, the handlers per mission (`Docs/Manual.md` maps them), the clock and the front of the invasion; what would a port cost in bytes and in save space?
5. Check that `ELIT3NOV.TRD` (our image, the Elite Games package) and `ELITE3HL.TRD` (theirs) share the game code: the repo needs sjasmplus with Lua and the original image to rebuild (a script for the user, `scripts/`), or compare windows of the source's constants with our image.
6. Write the findings into `docs/_elite3_novosibirsk.md` (section "Code").
