# Special cargo jobs: build plan (64K and 128K)

Written 2026-12-02. Background and Elite-A's own design: `docs/_elite_a_special_cargo.md` (read it first; section 9 has the menu decisions). This file is the work plan. **Status 2026-12-03: the 128K build is done (branch `special-cargo`, `CHANGELOG_128K.md`); the 64K build is not planned (decision below, Phase 4); German and French do not exist (the 128K build is English only).** The overlay J of this plan became seven overlays J to O and Q in `&200` slots (the menu code alone was about 1,070 bytes), and the dock check is a 3-byte call in the stub that loads overlay N at every docking.

## Goal

A repeatable courier job in both builds, one at a time:
1. A **Special Cargo** menu on the docked Buy Cargo screen: up to 9 destinations, each line with number, system name, **distance in LY**, and **fee** all in whole credits.
2. The active job is shown on a **job screen** (the menu key while a job is active: destination, distance, jumps left, legal or illegal; `W` there opens the galactic chart with the crosshair on the destination). The Commander Status page gets a one-line addition only if phase 1 finds the bytes (see the decisions below).
3. Delivery pays at the destination (the reward is hidden until then). A job has 8 jumps: it fails when they are used up (`JOB FAILED`, the fee is lost). An illegal job lowers the player's standing on acceptance (the legal status number goes up, clamped at 255).
4. No hold space is used; whether the job is in the save file is decided in phase 1 (see "Where the job is stored"). The 104 save-key bytes do not move.

## What Elite-A has for viewing the job (checked in its source, 2026-12-02)

There is **no details screen** and nothing on the status page. The only view of an active job is the `W` key on the galactic and local charts, which moves the crosshair to the destination (`cmdr_courx`, `cmdr_coury`); the reward, the fee and the halving are never shown after you accept. Taking a job again while one is active only beeps. The state is cleared on death (flight code). So the status page line (goal 2) is new work, and the chart key is a cheap extra (about 12 bytes in the chart code): decide in phase 3.

## Money: cost, pay and speed (implemented in the 128K build 2026-12-03; supersedes the older numbers below)

Code: `src/elite128/job_reward.inc` (`jobPrice`), the pay at delivery in `missions_overlay_n.asm`; model and test: `price()` and `delivery_q()` in `tools/special_cargo_model.py`, `tools/tests/test_specialcargo128.py`. The menu shows only the **cost**; the pay stays hidden until delivery. Cash is in tenths of a credit, so the cost prints as `12.0`.

Inputs of a job: `LY` (whole light years, 3 to 24), legality (0 = legal, else the legality 1 to 60) and a random byte `r` = seed byte 2 xor seed byte 4 of the system's record (stable per job, so the menu needs no stored state).

1. **Jumps the tank needs:** `m = (LY + 6) / 7` (integer division; the tank is 7.0 LY): 1 to 7 LY: 1, 8 to 14: 2, 15 to 21: 3, 22 to 24: 4.
2. **Rate:** `rate = 5 + 2m` Cr per LY (7, 9, 11, 13): long jobs pay more per light year.
3. **Spread:** `f = 29 + (r >> 5)`, 29 to 36, read as `f / 32` (0.91 to 1.125, about +-10%).
4. **Pay:** `pay = LY x rate x f / 32` Cr (integer, rounded down); an illegal job: `pay = pay + pay / 2`.
5. **Reward byte:** `byte = (pay + 5) / 10`, 1 to 53; the job state stores it with bit 7 set for an illegal job. The pay is paid in steps of 10 Cr at the normal speed.
6. **Cost (paid when you accept):** `cost = byte x (27 + 3m)` tenths of a credit, that is 30% of the pay for one jump, +3 points per further jump (33, 36, 39%).
7. **Speed at delivery** (jumps used = `jumpCounter` now minus at acceptance; the state also keeps `m`): `k = used - m`; `q = 5` when `k <= 0`, else `q = max(1, 5 - k)`; the payment is `byte x q x 25` tenths of a credit (= `byte x 10 Cr x q / 4`): +25% when you fly the shortest way, the plain pay one jump slower, then -25% of the plain pay for each further jump, never below a quarter. The 8-jump limit is unchanged (the job fails when it is used up and you are not at the destination).
8. **Legal status:** an illegal job adds its legality to the legal status when you accept (clamped at 255).

State bytes (`&3928`): x, y, start (`jumpCounter` low byte), reward byte, check byte (x xor y xor start xor reward xor `&A5`), `m`. The first five are the old job record; `m` is the sixth of the nine dead sun bytes.

Examples (Cr; legal, then illegal; lowest and highest spread; pay / cost; a fast arrival adds a quarter):

| LY | m | legal pay / cost | illegal pay / cost |
|---|---|---|---|
| 3 | 1 | 20 / 6.0 | 30 / 9.0 |
| 7 | 1 | 40 to 60 / 12.0 to 18.0 | 70 to 80 / 21.0 to 24.0 |
| 8 | 2 | 70 to 80 / 23.1 to 26.4 | 100 to 120 / 33.0 to 39.6 |
| 14 | 2 | 110 to 140 / 36.3 to 46.2 | 170 to 210 / 56.1 to 69.3 |
| 15 | 3 | 150 to 190 / 54.0 to 68.4 | 220 to 280 / 79.2 to 100.8 |
| 21 | 3 | 210 to 260 / 75.6 to 93.6 | 310 to 390 / 111.6 to 140.4 |
| 22 | 4 | 260 to 320 / 101.4 to 124.8 | 390 to 480 / 152.1 to 187.2 |
| 24 | 4 | 280 to 350 / 109.2 to 136.5 | 420 to 530 / 163.8 to 206.7 |

Why: Elite-A pays about 8 times the fee and halves the pay at every docking; here a one-jump job nets about what an ordinary trade jump does, a job of several jumps nets more per jump if you fly it straight, and one wasted jump costs nothing. The 128K key is `J` on the docked screens (the menu, or the job screen while a job is active; `W` on the commander page, key `9`, opens the chart on the destination).

## A job takes hold space (built 2026-12-03 in the 128K build; decided with the user, from Privateer)

Privateer puts mission cargo into the hold, flags it unsellable, refuses a mission when the hold is too small and loses the cargo if you dock elsewhere (sources in the chat reply: the Gemini Gold manual, WCNews, GameFAQs). Here the job is a **number of tons**, not a hold item: it lowers `cargoSpaceFree` (`&38F3`, the free tons the buy code checks and the save keeps) while the job is active.

**Rules**
1. Every job needs `tons` of free hold. Accepting with less free space is refused (see "Screen").
2. `tons` comes from the system's seed bytes (stable per job, the menu stays generated): 2 to 12 t for most jobs (seed bytes w0lo xor w1hi, its high nibble modulo 11, plus 2); one job in 16 (that seed's low nibble is 0) is a freight job of 21 to 30 t (w0hi xor w2hi modulo 10, plus 21), which only fits with the large cargo bay (35 t; the plain hold is 20 t).
3. Accept: `cargoSpaceFree -= tons`, `tons` is stored in the job state (`&392E`, the seventh of the nine dead sun bytes; `&392D` holds the jumps m; the last two stay free). Delivery and failure: `cargoSpaceFree = min(cargoSpaceFree + tons, hold size)` (hold size 20, or 35 with the bay), `tons` cleared with the rest. The clamp also covers an escape pod, which resets the free tons to the full hold while the job stays.
4. The save already holds `cargoSpaceFree`, so a saved game with a job loads consistently; a new commander resets both.
5. Nothing in the buy, sell and scoop code changes: the tons are simply not free, so you cannot sell them and cannot fill them. (Stock reads `cargoSpaceFree` in the buy check, the scoop and the cargo-destroyed code.)

**Pay with tons** (replaces the rate in "Money" above; the cost share, the speed factor and the 8-jump limit stay)
- **Built 2026-12-03 (final; the user: the small jobs of the second revision paid too much, level up the large ones):** in half credits per LY, `R2 = 4 + 2m + min(tons, 12) + 4 x max(0, tons - 12)`, that is `(2 + m)` Cr per LY plus half a credit per ton up to 12 t and **2 Cr per ton above 12** (freight). `pay = ((LY x R2) / 2) x f / 32` Cr, x 1.5 when illegal, reward byte = pay / 10 rounded, capped at 127 (1270 Cr). m = jumps the tank needs, f the seed spread (29 to 36). Cost = reward byte x (27 + 3m) tenths (30% for one jump, +3 points per jump). Code: `job_reward.inc` (overlay Q), model `price()` in `tools/special_cargo_model.py`.
- Examples (legal, f = 1; pay / cost): 7 LY (1 jump) 2 t 28 / 8, 6 t 42 / 13, 12 t 63 / 19, freight 25 t 245 / 74; 14 LY (2 jumps) 2 t 70 / 23, 6 t 98 / 32, 12 t 140 / 46, freight 25 t 504 / 166; 24 LY (4 jumps) 6 t 216 / 84, 12 t 288 / 112, freight 30 t 1152 / 449. Illegal x 1.5.
- Per ton and jump: ordinary jobs 5 to 9 Cr (the level of food and radioactives), freight 9 to 11 (the level of liquor); small 2 t jobs pay more per ton because the distance part dominates.

**Typical trade margins for comparison** (computed from the game's own goods table at `&2EF1`, with the stock price rule price = 4 x (base + random mask / 2 + economy x gradient) tenths of a credit, checked against the Ra prices screenshot: food 2.0 and computers 100.8 at economy 7). Margin per ton and jump, rich industrial (economy 0) against poor agricultural (7); the average systems (1 against 6) give about 70%:

| Good | Industrial price | Agricultural price | Margin per ton | Direction |
|---|---|---|---|---|
| Food | 7.8 | 2.2 | 5.6 | agri to ind |
| Textiles, minerals | 8.6, 13.4 | 5.8, 10.6 | 2.8 | agri to ind |
| Radioactives | 27.4 | 19.0 | 8.4 | agri to ind |
| Liquor/wines | 36.2 | 22.2 | 14 | agri to ind |
| Furs | 83.0 | 57.8 | 25 | agri to ind |
| Machinery | 48.2 | 65.0 | 17 | ind to agri |
| Luxuries | 79.0 | 101.4 | 22 | ind to agri |
| Computers | 62.2 | 101.4 | 39 | ind to agri |
| Alloys | 37.4 | 40.2 | 3 | ind to agri |
| Illegal: slaves, firearms, narcotics | 22 / 51 / 118 | 8 / 87 / 199 | 14 / 36 / 81 | slaves agri to ind, the others ind to agri |

A full 20 t hold earns 112 (food) to 784 (computers) per jump, but only with the money to fill it: at the start (100 Cr) the best runs are food (20 t for 44 Cr, about +110) and 4 to 5 t of liquor or radioactives (about +40 to +60), because capital, not the hold, limits you. With the second revision a job of 4 to 6 t on a 7 LY jump pays 56 to 70 Cr (about 12 Cr per ton, the level of liquor) and costs 17 to 21 up front: it still does not beat machinery or computers, but it needs no capital and fills a leg that has no good trade, and a job and a trade fit in the same hold.

**Screen** (the job menu)
- New column `HOLD` after `FEE`: the tons as `4t`. Columns: number, name (10), `DIST` as `14 Ly` shortened to a 3-wide number (the ` Ly` suffix goes), `FEE` (5 wide, `12.0`), `HOLD` (3 wide plus `t`), the illegal mark. About 27 columns.
- The prompt moves to the bottom line (row `&15`) like the Equip Ship screen, and the free hold shows at the bottom right of the screen (row `&16`, where Equip shows the cash): `Hold 12t`.
- A refused choice (not enough space, or not enough cash) beeps and shows the stock message on the prompt line for a moment (`NOT ENOUGH CAPACITY?` is token `&CE`, `NOT ENOUGH CASH?` is `&C5`; the same `bgprintError` tail does the beep and the delay). **Only that line is redone, the list stays** (checked in `largeaxx.asm`: the Equip Ship screen prints the message with `printTokenAndToken0x20`, runs `SUB_ram_09c4` (key sound and `longDelay`) and returns through `eqContinueShopping` to `eqShoppingloop`, which clears the prompt line and the cash and asks `Item?` again). Here M sets a scratch flag and goes back to L, whose start skips the drawing when the flag is set and jumps to the prompt (clear line `&15`, `Job Number?`, hold at the bottom right, wait for a key). A key that is not a line number leaves the menu as now.
- The job screen (`J` while a job is active) and the commander page line show the tons (`Job: Erlaza 4t !`).

**Code** (as built; all in overlays, the resident glue and the save are untouched)
- The overlays are nearly full: J 428, K 384, **L 503** (2026-12-05, with `W` / `Job?`), M 361, N 356, O 178 of 512 bytes. The price routine (now about 110 bytes) is in both L and M. Plan: a new overlay **P** ("price pass", slot 7 of the bank 5 block) that J starts instead of L; it computes `tons`, reward byte and cost for every line into a 36-byte table (4 bytes per line: reward byte, tons, cost low and high) at `&A5D8-&A5FB`, still below the disc stack top `&A600`, then hands over to L. L only prints from the table (it shrinks by the price routine, so the HOLD column, the bottom-right hold and the prompt row fit); M takes reward byte, tons and cost from the table (it shrinks too and gains the space check, the `tons` store and the error return); N adds the refund (about 20 bytes); K and O add the tons (about 15 bytes each).
- Checks to add to `test_specialcargo128.py`: the model gets `tons` and the new pay (`special_cargo_model.price()`), the menu equals the model line by line (the table), accepting needs space (hold too small: refused, cash and `cargoSpaceFree` unchanged), accepting takes the tons, delivery and failure give them back (clamped), a freight job is refused without the bay and accepted with it, and the save and load test keeps the tons byte.
- Cost: about 150 bytes of overlay code in total, none resident. Trainer: "unlimited hold" simply makes the tons free again.

**Open questions**
- How often a freight job should appear (1 in 16 now); the longest freight jobs are capped at 1270 Cr by design.
- Whether an escape pod should end the job (the ship and its cargo are gone) instead of the clamp; that needs one hook in the pod code.
- Whether the pay now feels right against your own trading (rate base 3, 1 Cr per ton per LY, 2 above 12 t); they are three numbers.

## Mock-ups (CPC BASIC, run in cpcxray, 2026-12-02)

Menu: ![special cargo menu](img/special_cargo_menu_mock.png) Status page: ![status page](img/special_cargo_status_mock.png)

Job screen (the menu key while a job is active): ![job screen](img/special_cargo_job_mock.png) Payout (and the failure line): ![payout](img/special_cargo_payout_mock.png)

The BASIC sources are `work/mockups/special_cargo_{menu,status,job,payout}.bas` (untracked). Numbers are invented. The menu uses two inks only and marks illegal jobs with `*`, not a colour: the status page's colour line in the first mock was red, but the real screens have four inks each (`ColorsCommanderStatus` and the like, set per screen), so any status line must use one of the pens that screen already has.

## Decisions after the mock-ups (2026-12-02; the user edited this section: hidden reward, `W` to the map, key `M`, small illegal jobs for clean pilots)

- **Deadline in jumps, not halving.** A job has 8 jumps; the job screen and the optional status line show how many are left (`DELIVER TO LEESTI (6 JUMPS)`). **No flight hook is needed:** the game already counts every arrival in `jumpCounter` (`chkSuperNovaMission`, 16 bit); the job stores the low byte at acceptance, and jumps left = 8 minus (`jumpCounter` low byte minus the stored byte), mod 256. The job is checked when docked: at 0 or below it fails. State: 4 bytes (x, y, start counter, scaled reward).
- **Failure is shown.** The next docked screen after the last jump prints `JOB FAILED: LEESTI` once, the job is cleared, the fee is lost. (Elite-A shows nothing: its reward halves to zero and the job silently goes.)
- **Success is shown.** Docking at the destination with a job active clears the screen and prints `DELIVERED TO LEESTI` and `PAYMENT: 368 CR`, adds the cash, clears the job, waits about 2 s (Elite-A does this too, with `CARGO VALUE:`). Docking elsewhere shows nothing extra.
- **Menu: whole light years, no fractions, and no reward column (decided).** Each line shows number, name, distance in LY and the fee; the reward is a surprise paid on arrival, which keeps the job mysterious. The fee is the reward divided by 8, so a player can still work it out; if that is too easy, make the divisor vary per job (6 to 10) from the seed. Illegal jobs are marked `*` with a one-line key (in words: you become an offender).
- **Status line goes in the blank row between `Rating` and `EQUIPMENT:` (row 9), not at the bottom.** Measured on the user's screenshot of the real page (2026-12-02): the frame holds 32 columns and rows 1-22; the title is row 1, the six info lines rows 3-8, `EQUIPMENT:` row 10, the list starts at row 11. With 11 items (all but the galactic hyperdrive) it ends on row 21; with the hyperdrive too (12, the most `CommanderStatus` can print) it ends on row 22, the last row inside the frame, so a bottom line has no room. Row 9 is always blank and `DELIVER TO LEESTI` is 27 of the 31 usable characters (a longer system name still fits). The line uses the page's normal text ink. While a job is active the gap before `EQUIPMENT:` is gone.
- **A job screen instead of a status line (decided).** The menu key shows the current job when one is active (Elite-A only beeps): `DELIVER TO LEESTI`, distance, jumps left and whether it is illegal, no reward. `W` on it opens the galactic chart (key 5) with the crosshair on the destination. It lives in overlay `J`, so it costs no resident byte, while a status-page line needs a hook in `CommanderStatus` in `COMMONXX`, where room is the tightest. The status page keeps the optional row-9 line only if phase 1 finds the bytes; otherwise it stays as it is.
- **Menu order: closest first (decided).** The model sorts the lines by whole-LY distance, stable (equal distances keep the walk order). The Z80 needs a small insertion sort over at most 9 lines (about 30-40 bytes in the overlay) and a menu table of 9 entries of 4 bytes (x, y, reward byte, legality); the shown distance is recomputed from x and y or kept as a fifth byte.
- **Legal status (decided): an illegal job lowers your standing.** The legal status number is 0 for clean, 1-49 offender, 50 and up fugitive, and falls by itself over time; the status page shows only the word. An illegal job adds its legality to the number on acceptance (clamped at 255). Elite-A only offers a job whose legality is below your current status, so a clean pilot sees no illegal jobs; here a clean pilot also sees small ones (legality 1 to 5), which make them a minor offender.
- **One job at a time at first.** Elite-A beeps if you ask for a second. The state is built as a table with a count byte so a limit of 2 or 3 can be raised later; each extra job costs 5 state bytes, one more status line, and a rule for which message comes first. Decide after phase 1 shows how many state bytes exist.

## Where the job is stored, and can it be saved (2026-12-02)

The commander save is the 104 bytes at `&38CB-&3932` (`docs/_savegame.md`); the missions' state is **in it** (`jumpCounter` `&38DA`, `ThargonMissionVar` `&3926`, `Missionflag` `&3927`, and the four never-used equipment bytes `&38FD`, `&38FE`, `&3905`, `&3906`), so a mission survives save and load. A job needs 4 bytes: destination x, destination y, the jump counter at acceptance, and the reward in a scaled byte (reward = byte times 4, up to about 1000 Cr; the player never sees it). **No unused save byte is left.** Options, best first:
0. **The saved sun position (9 bytes, `&3928-&3930`): the best candidate, found 2026-12-02.** `saveGame` copies `posDataSun` into these bytes (`ldir` at `largeaxx.asm` `saveGame`), but a search of the 64K source finds no code that reads `&3928` back: `setupNewGame` takes the sun from the constant `storedPlanet3dcoords`, not from the save. If a trace confirms it (read breakpoint on `&3928-&3930` across save, load, launch), the job takes 4 of the 9 bytes (x, y, jumps, reward byte) with no change to the save size, the key or any other byte, and the `ldir` goes. Old saves hold a sun position there, which a load would read as a job: a check byte among the 5 spare ones (job bytes xor a constant) rejects them (false positive about 1 in 256, and a bad jump count or an invalid system also rejects). German, French and 128K have their own `saveGame`: check each.
1. **Pack into bytes that hold few bits (saved).** Candidates for phase 1 to check: the upper 5 bits of the four `laserTypes` bytes (values 0-4; every reader would need a mask: risky), the high byte of `jumpCounter` (`&38DB`; check whether anything uses it), the leftover bytes after the NUL of the commander name (`&38CB+8..10`; the disk file name uses the first 8; check the name entry limit). None of this moves a byte, so the 104-byte save key stays as it is, but it changes what old saves mean in those bits: tell the user first, as `CLAUDE.md` requires.
2. **Not saved.** The job lives in 4 plain bytes outside the block; it survives docking, launching and jumping, but a load or a new game clears it, and saving with a job active shows a warning line. No save-format risk, small cost; a player loses a job by saving and loading.
Recommendation: look for option 1 in phase 1 (an hour of tracing); fall back to option 2 if no byte is safe.

### Why not make the save bigger

Possible, but it costs more than the job is worth: (1) the block `&38CB-&3932` is followed by live variables (`BYTE_ram_3933`, `PresentPlanetX` `&3934`, ...) with raw addresses in several files, so a longer block means moving them or splitting the save in two parts; (2) `encryptSAV` XORs with a key of exactly 104 bytes of `EquipShip` code, and the checksums sit at bytes 102 and 103, so key length, both checksum routines, the file length (`getAdrLengthSaveGameRam`) and every reader of the block change; (3) every existing 104-byte save, the saves on `Elite_DE_savegames.dsk` and the tools (`savedec.py`, `saveedit.py`, `test_saves.py`, the trainer's `g+N` offsets) would need a second format; (4) German, French and the 128K build each have their own copy. `CLAUDE.md` requires telling the user before any change to the save layout. Reusing the dead sun bytes gets the same result with none of this.

## Design in one table

| Item | Decision |
|---|---|
| State | 4 bytes: destination x, destination y, the low byte of `jumpCounter` at acceptance, and the reward as a byte (reward = byte times 4, up to about 1000 Cr). Where they live: see "Where the job is stored". Reward byte 0 = no job. |
| Cleared when | a new game, a save is loaded without a valid job, the commander dies, the job is delivered or fails. |
| Menu | key `M` on the docked screens (to be checked against the existing keys in phase 1), overlay `J`: 128K from bank 4, 64K from `MISSIONJ.BIN` (about 2 s load when the key is pressed). With a job active the same key shows the job screen. |
| Destinations | generated from the seed walk as in Elite-A (`docs/_elite_a_special_cargo.md` section 3), entropy from a byte the CPC has (cash low byte, `presentTechLevel`), not stored. |
| Money | reward in credits (steps of 4), fee = reward / 8 rounded; cash is in 0.1 Cr, so the code adds or subtracts `value * 10`. |
| Legal | an illegal job adds its legality to `legalStatus` on acceptance, `min(255, status + L)` (Elite-A wraps past 255 and turns an offender clean). |
| Cargo kind | optional text per line from a seed byte, not stored (decide in phase 3). |
| Languages | English first. German and French only if room and text work are worth it. |

## Phases and gates

### Phase 1: facts that decide the design (no new code)
1. **Where does the job live?** Confirm that nothing reads the saved sun position `&3928-&3930` (read breakpoint across save, load, launch) and take 4 of those 9 bytes plus a check byte (see "Where the job is stored"); otherwise try the other candidates there, else the unsaved fallback. Check `InitVariables` and the launch swap do not touch them. *Gate: 4 safe bytes named, or the fallback (tell the user first: it changes what a load does).*
2. **Where is it cleared?** New game, `FileMenu` load (`CMDRLoadExtensions`), death (`GameOverFlag`). Find the one place each passes through.
3. **Status page hook (optional feature).** `CommanderStatus` (`commonxx.asm`) is resident; it ends with `jp drawTitleBoxframe`. A line needs a call there. Find out: is the page reachable in flight, which flag tells docked from flight, and how many dead bytes `COMMONXX` has for a 3 to 6 byte call site (the kill count hook used `killHookSite` plus 10 dead bytes at `&204E`). If there is no room the job screen alone is the design.
4. **Menu key and dock hook.** Is `M` free on the docked screens? Measure free bytes in the `LARGEAXX` tail for the key hook (`BuyGoods`, `largeaxx.asm`) and in the docked stub for the dock check (the stub is full: see how the Constrictor overlay traded bytes, `docs/_my_changes.md`). Also confirm `jumpCounter` rises by exactly 1 per arrival and nothing else writes it (the supernova mission reads it).
5. **Whole-LY distance.** Find the distance function the Data on System screen uses (`approx_sqrt_16bit`); whole LY = the displayed tenths divided by 10, rounded; confirm `4 * d` equals the displayed tenths.
*Deliverable: a short "facts" section appended here with addresses and byte counts. Gate: all five answered; if 3 or 4 fail, stop and re-plan.*

### Phase 2: the arithmetic, tested on the host
1. A Python model of the whole job logic in `tools/special_cargo_model.py`: seed walk, menu length, per-line legality, whole-LY distance, reward byte, fee rounding, jumps left from `jumpCounter`, payout, failure, legal clamp.
2. Decide the reward formula in whole credits (Elite-A: about `distance` times a legality factor, at least `seed/8`) and fix the table of expected menus for a few seeds.
*Gate: model reviewed with the user (reward sizes feel right: a 5 LY hop should not pay like 40 LY).*

### Phase 3: 128K build (bank 4 overlay, more room)
1. `src/elite128/missions_overlay_j.asm`: menu (draw lines, ask number, fee check with "CASH?", set state, legal change), job screen, payout screen (`DELIVERED TO <name>`, `PAYMENT: n CR`), failure message, helper for the optional status line.
2. Hooks: the menu key, the dock check (pay at the destination, fail when the jumps are used up), the optional status page call.
3. Optional status page line `DELIVER TO <name> (n JUMPS)` in row 9, docked only (the name needs the seed walk, so no flight form).
4. Test `tools/tests/test_specialcargo128.py` in cpcxray: menu equals the Python model, accept deducts the fee, jumps left falls with `jumpCounter`, payout at the destination, failure after 8 jumps, illegal job lowers standing, state cleared on a load without a job. Add it to `run_all.py --emu128` and the tests README.
*Gate: test passes, `check_src128.sh`, play it in RVM (user): menu, job screen, a delivery, a failure.*

### Phase 4: 64K build (decided 2026-12-03: not built, the feature stays 128K only)
Measured against the final 128K code. The 64K overlay slot is `&18A8-&1A3F` = 408 bytes, about 363 after the hooks, and a disk load takes about 2 s. The 128K overlays are J 428, K 381, L 429, M 337, N 382, O 251 and Q 312 bytes (512-byte slots): J, L, N and K do not fit, and one menu session is a chain J, Q, L (about 6 s before the menu appears), then M and K. The 64K stub has no free byte and the flight images leave 9 to 287 bytes; the per-frame `J` hook of the 128K build lives in resident glue and would also run in flight, where jumping into the parked block crashes, so only the Buy Cargo prompt key (the sub menu) is cheap. A cut-down version (menu, accept, payout and failure; no tons, hold errors, status and Inventory lines, job screen; pay from distance only) would need the menu split in two files and about 3 loads per session. The user agreed to leave it at 128K only. Nothing of the old 64K steps (a `MISSIONJ.BIN` file, `check_src.sh` slot rules, `test_specialcargo64.py`) was started.

### Phase 5: languages, docs, release
- German and French: two strings plus the menu layout; skip unless the room is there (the 64K de and fr trees have no overlays today).
- Docs: `docs/_my_changes.md`, `docs/_missions_built.md` (new overlay row), `docs/_image_map.md` (regenerate), `CHANGELOG.md` and `CHANGELOG_128K.md`, `TODO.md` item to Done, one short line in `src/disk/README.TXT`. `README.md` stays free of mission descriptions: counts only.
- Release in the next pair via the `/release` skill.

## Phase 1 facts (64K English, 2026-12-02; the 128K, German and French copies are still to be checked)

1. **The saved sun position `&3928-&3930` is dead storage.** Static: the only code that mentions the address is `saveGame` (`ld de,0x3928`, an `ldir` from `posDataSun`); no routine reads it, and no label name (`savedSunPos*`) is used in code. Dynamic (cpcxray, `output/_mission1_docked.sna` on the missions disk): a read and a write breakpoint on `&3928-&3930` had **0 hits** over a launch and 12 s of flight (a read breakpoint on `Viewdirection` hit at once, so the mechanism works). The bytes hold the default sun position `27 08 01 2A 4D 8F F2 88 05` (`storedPlanet3dcoords`), because `ClearSaveGameRam` copies 102 bytes: the 93-byte `emptyDefaultsave` table and these 9 bytes. Not yet traced: a real save, load and launch from the file menu (the static result says no reader). The job takes 4 of the 9 bytes plus a check byte; the check must reject that default pattern (`x xor y xor start xor reward xor &A5` gives `&A1` for it, the stored fifth byte is `&4D`: rejected) and every old save.
2. **Cleared:** a new game and a load go through `ClearSaveGameRam` or overwrite the block, so the check byte decides; death ends in the title and a new game or load. No other clearing code is needed.
3. **`jumpCounter` (`&38DA`, 16 bit) is written in one place**, the arrival routine at `chkSuperNovaMission` (`inc hl` and store); the overlays only read it (`mxJumpCounter`). The "8 minus (counter minus stored byte)" countdown needs no flight hook.
4. **Menu key:** the Buy Cargo screen (docked key 2) asks one good after another (`MarketBuyGoods`, `mbloopEntries`); any key that is not a digit, Return or Esc leaves the prompt with its code in A and ends at `loc_08E4: jp Inventory`. The sell menu's `A` already uses the same mechanism (`sellAllEntry`, `cp "A"-2` after two counts-down). Hook for `M`: replace that `jp Inventory` by a jump to a 5-byte test `cp "M"` then the special cargo entry, else `Inventory` (same size in place, the 5 bytes in the `LARGEAXX` tail: still to measure). `M` is not used on the docked screens I read (digits, `F B L R` on the equipment screen, `A` on the sell menu, `Y` on one prompt). The screen needs a one-line hint, since the key is hidden in a prompt.
5. **Distance:** the game has what is needed, resident: `squared_distance_to_cursor` (A = x, B = y of the target against the present system, halving the y difference) and `CalculateDistance` (square root, then times 4): HL = the distance in tenths of a light year, as the chart prints (`prLYDistance`). Whole LY = that divided by 10, rounded. The seed walk used by `searchGalaxyforPlanetName` (`SUB_ram_ef69`, `name_planet`) gives the names.
6. **New risk, overlay size:** the 64K overlay slot is `&18A8-&1A3F` = 408 bytes (the plans overlay P is 336). The write-up estimates 350-450 bytes for menu, job screen, payout and failure: too tight for one file. Plan for two overlays if needed: `J` (menu and job screen) and `K` (payout and failure, loaded only when docking at the destination or after a failure). 128K has more room.
7. **Room measured (64K English mission build, `-DENHANCED -DFIREBIRD -DMISSIONS -DTITLESEL -DTRAFFIC` plus `-DOVL_P`, labels from `tools/symfile.py`):**
   - The resident stub is `&1714-&18A7` (404 bytes: chain `&1714`, picker `&1811`, launch table to `&1871`, sell-all `&1871-&18A7`) and has **no free byte** (no zero run in it). The overlay slot is `&18A8-&1A3F` = 408 bytes; only the overlays have room (P 336 used, 72 spare; C 281; H 223; S 170; T 175; R 167).
   - Zero runs of 5 or more bytes in the whole 64K `LARGEAXX`: `&A36` (10), `&CFA` (5), `&D22` (6), `&1332` (6), plus P's 73 at the end. None is verified dead, and none is next to the hook site (`loc_08E4` is followed by the cash-line routine), so the hook goes through a `jp` into the stub.
   - **Resident cost of the feature, estimated:** the key hook about 13 bytes (`cp "M"`, `jp nz,Inventory`, load overlay `J` with the existing `mxLoadModule` and `mxOverlayName`, jump in), the dock check about 32 (check byte over the 4 state bytes, compare with `presentSystemX/Y`, jumps left from `jumpCounter`, then load `K` only at the destination or on expiry): **about 45 bytes**, taken from the end of the overlay slot. The slot then holds 363 bytes: P (336) still fits with 27 spare, and `J` and `K` must each stay under about 360.
   - Where the dock check goes: first thing in `missionsDockedEntry` (`&1714`, called after `loadLARGEAXX` in place of `chkMissions`), as a `call` whose routine sits before the chain code; the chain's early `ret`s then stay as they are.
   - Not measured: the 128K tail (`docs/_memory_map_128k.md` says its overlays come from bank 4 with more room), German and French (no overlays today).
8. **Not done yet:** a real save, load and launch trace from the file menu; the optional status page hook; the 128K, German and French copies of the facts above.

## Phase 3 facts (128K, 2026-12-02)

1. **Sun bytes:** `src/elite128/largeaxx.asm` `saveGame` writes `&3928` as in 64K; no other 128K file reads `&3928-&3930` (the `savedSunPos*` labels in `commonxx.asm` are data only). Same result, same plan. Still to trace in the emulator (no 128K save trace yet).
2. **Overlay slot is 518 bytes** (`&183A-&1A3F`; the 128K stub is `&1714-&1839`, 294 bytes, no free byte). The plans overlay P is 503 bytes, C 281: **P leaves only 15 bytes**, so every byte added to the stub in front of the slot must come out of P. The 4 K mission overlays sit in RAM bank 4 in slots of `&240` and are copied by `mxBankOverlay` (`&9C80`); the staging area they are carried in (`&D800-&FDFF` of `COMMON2X`, copied by `bankInit`) is full, so a new bank-4 overlay needs new staging space.
3. **Decision (revised after the staging exploration below): in 128K overlays `J` and `K` ride in front of `INDICATO.BIN` in bank 5 (option D); in 64K they are disk files.** The first idea was disk files in both builds** (`MISSIONJ.BIN`, `MISSIONK.BIN`, loaded with the `LARGEAXX` file loader on the key press or at the destination dock, about 2 s), not bank-4 slots. One loading mechanism, no change to `bankInit`, the staging area or `mxBankTable`; `build_dsk128.py` slices them like the 64K ones. Slot limits: 518 bytes in 128K, about 363 in 64K, so the 128K overlay can be the larger sibling or the same source with the sort and texts shared.
4. **Resident hooks in 128K go into `glueFreeA`** (`commonxx.asm`, in the old copy loop, about 85 of 156 bytes free after the laser sound, resident in bank 2 and callable from `LARGEAXX`): the key test for `M` (at `loc_08E4`, a 3-byte `jp` in place) and the dock check (a 3-byte `call` at the start of `missionsDockedEntry`; that adds 3 bytes to the stub, so P must stay below 515). The check logic (about 32 bytes) and the key code (about 13) fit in glueFreeA. Do not move any label of `commonxx.asm` (the cross-file `equ` lines): the free space is used inside the existing block with `ASSERT`.
5. **The 64K build cannot do the same** (its stub has 0 bytes and no glue): there the 45 resident bytes shrink the slot to 363 bytes (see "Phase 1 facts").
6. **Build order:** 128K first (more room, the test harness `test_*128.py`), then 64K.

### Boot staging for overlays J and K in 128K (explored 2026-12-02)

How the staging works today: `bankInit` (`commonxx.asm`) copies the four mission overlays out of blank rows of the window page into RAM bank 4 (`STAGE+0x1800` and `+0x2000`, two `ldir`s of `&480`), keeps a copy of `LARGEAXX` at bank 4 `&4900`, and reads `INDICATO.BIN` from the disk into bank 5 with `loadFile` (the flight images ride behind INDICATO in that file, `build_dsk128.py` line 142). `mxBankOverlayImpl` finds a slot by letter (`"CPTR"`, `&240` bytes each from bank 4 `&4000`). The BASIC loader is Firebird's scrambled `ELITE.BAS` (renamed `ELITE128.BAS`): it cannot be changed, so a new file cannot be loaded into a bank from BASIC.

| Option | Cost | Verdict |
|---|---|---|
| A. Stage J and K in the window page like the others | two more blocks in the window page (blank runs measured: `+0x1C80` 640 B, `+0x2480` 384 B, `+0x3240` 960 B, `+0x3800` 1,536 B, `+0x0085` 1,404 B) and one more `ldir` in `bankInit` (about 10 bytes) where the glue has **0 free**; the slot lookup also has to skip the `LARGEAXX` copy at bank 4 `&4900`, since the four slots end exactly where it starts | possible, but pays in the one place with no room |
| B. Disk files J and K read on the key press | no boot change, about 2 s per load | the fallback (the plan above) |
| C. A new file loaded from the BASIC loader | the loader is Firebird's and scrambled | no |
| **D. Put J and K in front of INDICATO in the file already loaded into bank 5** | **0 bytes in `bankInit`**: `dw 0x5000` becomes `dw 0x4000` (same size) and `build_dsk128.py` prepends a `0x1000` block (J at `&4000`, K at `&4240`, room for 5 more `&240` slots) to `INDICATO.BIN`, loaded at `&4000`; INDICATO stays at `&5000` and the images at `&6000`, so `bankIndicator` and `mxBankFlightImpl` do not change. Bank 5 `&4000-&4FFF` is free today (`docs/_memory_map_128k.md`). Boot reads 4 KB more (about 0.25 s). The copy routine (map C5, `ldir` from `&4000` or `&4240` to `mxOverlayBase`, `mapMain`; about 20 bytes) goes into `glueFreeA` next to the hooks | **recommended**: instant overlays, no resident growth in the tight places |

Checks before doing D: `tools/tests/test_disks.py` and `tools/split_block.py` mention `INDICATO` (a size or layout assert may need the new length), and `loadFile` must take the load address from the `dw`, not from the AMSDOS header (it does for `0x5000` today, where the header says `0x5000` too: confirm with a header of `0x4000`). One existing quirk to remember: `mxBankOverlayImpl` copies a full `&240` bytes to `mxOverlayBase` (`&183A`), which ends at `&1A79`, 58 bytes past the slot into the entity variables at `&1A40` (zero while docked); the new routine should copy only the overlay's length. The 64K build has no banks, so J and K stay disk files there.

## Risks

| Risk | Handling |
|---|---|
| The sun-position bytes turn out to be read somewhere | phase 1 gate; then the other candidates or the unsaved fallback (user decision) |
| Job state not cleared on death, or a stale job read from an old save | explicit tests in phase 3 (check byte rejects old saves' sun bytes) |
| Stub and `LARGEAXX` tail have no room for the hooks | measured in phase 1; trade bytes as the Constrictor overlay did |
| The status page is also used in flight, where `LARGEAXX` is swapped out | the call site checks the docked flag first; never call into docked code in flight |
| A job offered at the destination system itself | skip the current system (as Elite-A) |
| Reward balance too high or low | phase 2 review before code |
| Interaction with the mission chain | the job holds no hold space; legality is the only coupling (a mission test on `legalStatus` sees it): read the mission state tests once in phase 1 |

## Open questions for the user
1. Cargo kind text per menu line: yes or no (about 60 bytes).
2. German and French now or later?
3. Next step: measure the stub and `LARGEAXX` tail room, then write the Python model (phase 2)?

(Decided: job screen instead of a status line, `W` to the map, key `M`, small illegal jobs for clean pilots, hidden reward, jump deadline.)
