# Special cargo jobs: build plan (64K and 128K)

Written 2026-12-02. Background and Elite-A's own design: `docs/_elite_a_special_cargo.md` (read it first; section 9 has the menu decisions). This file is the work plan. Nothing here is built yet.

## Goal

A repeatable courier job in both builds, one at a time:
1. A **Special Cargo** menu on the docked Buy Cargo screen: up to 9 destinations, each line with number, system name, **distance in LY**, and **fee** all in whole credits.
2. The active job is shown on the **Commander Status screen** (key 9; docked, and in flight if the room allows, see phase 3), so the player can always see where to go and what it pays.
3. Delivery pays at the destination, the reward halves at every other dock, an illegal job raises the legal status when accepted (clamped at 255).
4. No hold space is used; whether the job is in the save file is decided in phase 1 (see "Where the job is stored"). The 104 save-key bytes do not move.

## What Elite-A has for viewing the job (checked in its source, 2026-12-02)

There is **no details screen** and nothing on the status page. The only view of an active job is the `W` key on the galactic and local charts, which moves the crosshair to the destination (`cmdr_courx`, `cmdr_coury`); the reward, the fee and the halving are never shown after you accept. Taking a job again while one is active only beeps. The state is cleared on death (flight code). So the status page line (goal 2) is new work, and the chart key is a cheap extra (about 12 bytes in the chart code): decide in phase 3.

## Mock-ups (CPC BASIC, run in cpcxray, 2026-12-02)

Menu: ![special cargo menu](img/special_cargo_menu_mock.png) Status page: ![status page](img/special_cargo_status_mock.png)

Job screen (the menu key while a job is active): ![job screen](img/special_cargo_job_mock.png) Payout (and the failure line): ![payout](img/special_cargo_payout_mock.png)

The BASIC sources are `work/mockups/special_cargo_menu.bas` and `special_cargo_status.bas` (untracked). Numbers are invented. The menu uses two inks only and marks illegal jobs with `*`, not a colour: the status page's colour line in the first mock was red, but the real screens have four inks each (`ColorsCommanderStatus` and the like, set per screen), so the status line must use one of the pens that screen already has.

## Decisions after the mock-ups (2026-12-02, proposed, user to confirm)

- **Deadline in jumps, not halving.** A job starts with 8 jumps; every hyperspace jump takes one (`jumpCounter` is already kept). The status line reads `DELIVER TO LEESTI (6 JUMPS)`. Costs one more state byte (5 per job).
- **Failure is shown.** At 0 jumps the job is lost, the fee with it. The status line disappears.
- **Success is shown.** Docking at the destination with a job active clears the screen and prints `DELIVERED TO LEESTI` and `PAYMENT: 368 CR`, adds the cash, clears the job, waits about 2 s (Elite-A does this too, with `CARGO VALUE:`). Docking elsewhere shows nothing extra.
- **Menu: whole light years, no fractions, and no reward column (proposed).** Each line shows number, name, distance in LY and the fee; the reward is a surprise paid on arrival, which keeps the job mysterious. The fee is the reward divided by 8, so a player can still work it out: if that is too easy, keep the reward it hidden 
- .
- **Status line goes in the blank row between `Rating` and `EQUIPMENT:` (row 9), not at the bottom.** Measured on the user's screenshot of the real page (2026-12-02): the frame holds 32 columns and rows 1-22; the title is row 1, the six info lines rows 3-8, `EQUIPMENT:` row 10, the list starts at row 11. With 11 items (all but the galactic hyperdrive) it ends on row 21; with the hyperdrive too (12, the most `CommanderStatus` can print) it ends on row 22, the last row inside the frame, so a bottom line has no room. Row 9 is always blank and `DELIVER TO LEESTI` is 27 of the 31 usable characters (a longer system name still fits). The line uses the page's normal text ink. While a job is active the gap before `EQUIPMENT:` is gone.
- **A job screen instead of a status line (proposed, preferred).** The same key that opens the menu shows the current job when one is active (Elite-A only beeps): `DELIVER TO LEESTI`, distance, jumps left,  and whether it is illegal. It lives in overlay `J`, so it costs no resident byte, while a status-page line needs a hook in `CommanderStatus` in `COMMONXX`, where room is the tightest. The status page keeps the optional row-9 line only if phase 1 finds the bytes; otherwise it stays as it is. if the user presses "W" you are being taken to the planet in the map (5).
- **Legal status: an illegal job raises it (worse).** The legal status is 0 for clean, 1-49 offender, 50 and up fugitive; higher is worse, and it falls by itself over time. An illegal job adds its legality on acceptance (clamped at 255). Elite-A only offers a job whose legality is below your current status, so a clean pilot sees no illegal jobs at all and an offender sees dirtier, better paid ones. Let a clean pilot see small ones (legality 1 to 5) too, which makes them a minor offender: more risk and reward for everyone.
- **One job at a time at first.** Elite-A beeps if you ask for a second. The state is built as a table with a count byte so a limit of 2 or 3 can be raised later; each extra job costs 5 state bytes, one more status line, and a rule for which message comes first. Decide after phase 1 shows how many state bytes exist.

## Where the job is stored, and can it be saved (2026-12-02)

The commander save is the 104 bytes at `&38CB-&3932` (`docs/_savegame.md`); the missions' state is **in it** (`jumpCounter` `&38DA`, `ThargonMissionVar` `&3926`, `Missionflag` `&3927`, and the four never-used equipment bytes `&38FD`, `&38FE`, `&3905`, `&3906`), so a mission survives save and load. A job needs 4 bytes: destination x, destination y, jumps left, and the reward in a scaled byte (reward = byte times 4, up to about 1000 Cr; the player never sees it). **No unused save byte is left.** Options, best first:
0. **The saved sun position (9 bytes, `&3928-&3930`): the best candidate, found 2026-12-02.** `saveGame` copies `posDataSun` into these bytes (`ldir` at `largeaxx.asm` `saveGame`), but a search of the 64K source finds no code that reads `&3928` back: `setupNewGame` takes the sun from the constant `storedPlanet3dcoords`, not from the save. If a trace confirms it (read breakpoint on `&3928-&3930` across save, load, launch), the job takes 4 of the 9 bytes (x, y, jumps, reward byte) with no change to the save size, the key or any other byte, and the `ldir` goes. Old saves hold a sun position there, which a load would read as a job: a check byte among the 5 spare ones (job bytes xor a constant) rejects them (false positive about 1 in 256, and a bad jump count or an invalid system also rejects). German, French and 128K have their own `saveGame`: check each.
1. **Pack into bytes that hold few bits (saved).** Candidates for phase 1 to check: the upper 5 bits of the four `laserTypes` bytes (values 0-4; every reader would need a mask: risky), the high byte of `jumpCounter` (`&38DB`; check whether anything uses it), the leftover bytes after the NUL of the commander name (`&38CB+8..10`; the disk file name uses the first 8; check the name entry limit). None of this moves a byte, so the 104-byte save key stays as it is, but it changes what old saves mean in those bits: tell the user first, as `CLAUDE.md` requires.
2. **Not saved.** The job lives in 4 plain bytes outside the block; it survives docking, launching and jumping, but a load or a new game clears it, and saving with a job active shows a warning line. No save-format risk, small cost; a player loses a job by saving and loading.
Recommendation: look for option 1 in phase 1 (an hour of tracing); fall back to option 2 if no byte is safe.

### Why not make the save bigger

Possible, but it costs more than the job is worth: (1) the block `&38CB-&3932` is followed by live variables (`BYTE_ram_3933`, `PresentPlanetX` `&3934`, ...) with raw addresses in several files, so a longer block means moving them or splitting the save in two parts; (2) `encryptSAV` XORs with a key of exactly 104 bytes of `EquipShip` code, and the checksums sit at bytes 102 and 103, so key length, both checksum routines, the file length (`getAdrLengthSaveGameRam`) and every reader of the block change; (3) every existing 104-byte save, the saves on `Elite_DE_savegames.dsk` and the tools (`savedec.py`, `saveedit.py`, `test_saves.py`, the trainer's `g+N` offsets) would need a second format; (4) German, French and the 128K build each have their own copy. `CLAUDE.md` requires telling the user before any change to the save layout. Reusing the dead sun bytes gets the same result with none of this.

## Design in one table

| Item | Decision |
|---|---|
| State | 4 bytes outside the save: reward (16 bit, whole Cr), destination x, destination y. Reward 0 = no job. |
| Cleared when | a new game, a save is loaded, the commander dies, the reward halves to 0. |
| Menu | on "M" key docked overlay `J`, opened by a key on the Buy Cargo screen; 128K from bank 4, 64K from `MISSIONJ.BIN` (about 2 s load when the key is pressed). |
| Destinations | generated from the seed walk as in Elite-A (`docs/_elite_a_special_cargo.md` section 3), entropy from a byte the CPC has (cash low byte, `presentTechLevel`), not stored. |
| Money | reward in credits, fee = reward / 8 rounded, cash is in 0.1 Cr so the code adds or subtracts `value * 10`. |
| Legal | an illegal job adds its legality to `legalStatus` on acceptance, `min(255, status + L)` (Elite-A wraps past 255 and turns an offender clean). |
| Cargo kind | optional text per line from a seed byte, not stored (decide in phase 3). |
| Languages | English first. German and French only if room and text work are worth it. |

## Phases and gates

### Phase 1: facts that decide the design (no new code)
1. **Where does the job live?** Find 4 bytes that survive docking and launch (the `&0040-&1A3F` swap) and are neither in the 104 save bytes nor zeroed by `InitVariables`. Candidates: bytes after the save block in `COMMONXX` data, or the mission state area (`mxMissionByte2` etc., check which bits are free). Trace with cpcxray (write breakpoints) that nothing else writes them. *Gate: 4 safe bytes named, or fall back to squeezing mission bits (tell the user first: it touches the save).*
2. **Where is it cleared?** New game, `FileMenu` load (`CMDRLoadExtensions`), death (`GameOverFlag`). Find the one place each passes through.
3. **Status page hook.** `CommanderStatus` (`commonxx.asm`) is resident; it ends with `jp drawTitleBoxframe`. A line needs a call there. Find out: is the page reachable in flight (it is a key in flight too: check), which flag tells docked from flight, and how many dead bytes `COMMONXX` has for a 3 to 6 byte call site (the kill count hook used `killHookSite` plus 10 dead bytes at `&204E`).
4. **Menu key and dock hook.** Measure free bytes in the `LARGEAXX` tail for the Buy Cargo key (`BuyGoods`, `largeaxx.asm`) and in the docked stub for the dock check (the stub is full: see how the Constrictor overlay traded bytes, `docs/_my_changes.md`).
5. **Print a decimal distance.** Find the routine the Data on System screen uses for "x.x LY" and the distance function (`approx_sqrt_16bit`); confirm `4 * d` equals the displayed tenths.
*Deliverable: a short "facts" section appended here with addresses and byte counts. Gate: all five answered; if 3 or 4 fail, stop and re-plan.*

### Phase 2: the arithmetic, tested on the host
1. A Python model of the whole job logic in `tools/special_cargo_model.py`: seed walk, menu length, per-line legality, distance, reward, fee rounding, halving, payout, legal clamp.
2. Decide the reward formula in whole credits (Elite-A: about `distance` times a legality factor, at least `seed/8`) and fix the table of expected menus for a few seeds.
*Gate: model reviewed with the user (reward sizes feel right: a 5 LY hop should not pay like 40 LY).*

### Phase 3: 128K build (bank 4 overlay, more room)
1. `src/elite128/missions_overlay_j.asm`: menu (draw lines, ask number, fee check with "CASH?", set state, legal change), payout screen ("CARGO VALUE:"), helper that prints the status line.
2. Hooks: the Buy Cargo key, the dock check (halve or pay), the status page call.
3. Status page line, e.g. `DELIVER TO <name>  <d> LY  <reward> CR`, below the equipment list; docked only unless phase 1 shows room for a flight-resident part (the name needs the seed walk, so in flight a short "DELIVERY: <reward> CR" is the cheap form).
4. Test `tools/tests/test_specialcargo128.py` in cpcxray: menu equals the Python model, accept deducts the fee, halving on a dock elsewhere, payout at the destination, illegal job raises status, state cleared on a load. Add it to `run_all.py --emu128` and the tests README.
*Gate: test passes, `check_src128.sh`, play it in RVM (user): menu, status line, a delivery.*

### Phase 4: 64K build
1. Same overlay as `MISSIONJ.BIN` (new file in `tools/build_dsk.py` `FILES`, hidden attribute), loaded on the menu key; the dock check stays in the stub (halving 10 bytes), the payout in the overlay.
2. Pay for the hooks (stub, `LARGEAXX` tail, `COMMONXX` status call) by the usual trades; `check_src.sh` rules for new slots; flight images untouched.
3. Test `test_specialcargo64.py` (mission disk, from the docked snapshot).
*Gate: `make test`, `make test-emu`, `tools/image_map.py` numbers recorded, save key check (`check_src.sh`, `test_disks.py`).*

### Phase 5: languages, docs, release
- German and French: two strings plus the menu layout; skip unless the room is there (the 64K de and fr trees have no overlays today).
- Docs: `docs/_my_changes.md`, `docs/_missions_built.md` (new overlay row), `docs/_image_map.md` (regenerate), `CHANGELOG.md` and `CHANGELOG_128K.md`, `TODO.md` item to Done, one short line in `src/disk/README.TXT`. `README.md` stays free of mission descriptions: counts only.
- Release in the next pair via the `/release` skill.

## Risks

| Risk | Handling |
|---|---|
| No 4 free bytes outside the save | phase 1 gate; fallback squeezes mission bits (user decision, touches the save layout rules) |
| Job state not cleared on load or death | explicit test in phase 3 |
| Stub and `LARGEAXX` tail have no room for the hooks | measured in phase 1; trade bytes as the Constrictor overlay did |
| The status page is also used in flight, where `LARGEAXX` is swapped out | the call site checks the docked flag first; never call into docked code in flight |
| A job offered at the destination system itself | skip the current system (as Elite-A) |
| Reward balance too high or low | phase 2 review before code |
| Interaction with the mission chain | the job holds no hold space; legality is the only coupling (a mission test on `legalStatus` sees it): read the mission state tests once in phase 1 |

## Open questions for the user
1. Cargo kind text per menu line: yes or no (about 60 bytes).
2. Show the status line in flight too (short form), or docked only?
3. German and French now or later?
4. A chart key that jumps the crosshair to the destination, as Elite-A's `W` (cheap): yes or no.
5. Which key opens the menu on the Buy Cargo screen (a plain key such as `C` if free)?
