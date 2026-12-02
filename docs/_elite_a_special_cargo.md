# Elite-A special cargo missions, and what they would take on the CPC

Written 2026-12-01. Sources read, nothing copied: the deep dive https://elite.bbcelite.com/deep_dives/elite-a_special_cargo_missions.html and the annotated Elite-A source `work/ext_elitea/repo/1-source-files/main-sources/elite-source-docked.asm` (routines `cour_buy`, `cour_count`, `cour_dock`; the key hook in `TT219`; the docking hook near `JSR cour_dock`; the "W" key on the chart). The rest of Elite-A: `docs/_elite_a.md`.

## 1. What the feature is

A repeatable courier job, one at a time. The player pays a fee at a station, flies to a named system and is paid when docking there. The reward shrinks with every dock on the way. There is exactly **one kind** of job in the code: the "documents, medical supplies, passengers, illegal goods" of the manual are flavour, no item is stored or carried (no cargo slot, no hold space, nothing to scoop or lose). The job is only three variables, a menu and a dock check.

## 2. The state: four bytes

| Variable | Size | Meaning |
|---|---|---|
| `cmdr_cour` | 16 bit | the reward (units of 0.1 Cr, as the cash). Non-zero = a job is active; the same word is the "timer" |
| `cmdr_courx`, `cmdr_coury` | 8 bit each | galactic x and y of the destination (the same coordinates the chart uses; they identify the system) |

Elite-A stores them in four bytes the BBC save file never used (before the missile count). They are saved with the commander, so a job survives a save and load. No other state: the fee is paid at once and the legal status change is applied at once.

## 3. The menu (`cour_buy`, `cour_count`)

Opened with CTRL-f1 on the docked Buy Cargo screen. If a job is already active the key only beeps (one job at a time).

The destinations are **generated, not stored**, and are stable for one stay in the station (they change after a launch or a changed status):

1. Two seed bytes from things that do not change while docked: `i = marketRandomByte xor x xor y xor legalStatus xor rankLowByte`, and `j = 1 + legalStatus + galaxy + shipType`. (The ship type is Elite-A only; the CPC needs another byte for the entropy, e.g. the cash low byte or `presentTechLevel`.)
2. Menu length `n = (i + j + carry - courx - coury) and 15`, 0 to 15 lines. Zero = no menu, beep. The previous destination feeds the count, so taking a job changes the next menu.
3. Walk the galaxy from system 0 by twisting the three seed words (`TT20`: the CPC has the seed twist, `commonxx.asm` "one step of the galaxy seed twist"), skipping `i` systems before the first line and `j` before each next one, until `n` lines are found or all 256 systems are used up. The current system is skipped.
4. For each candidate, from its seeds:
   - destination x = `s1_hi`, y = `s0_hi`;
   - legality `L = (s1_hi xor s2_hi xor j)`; it is used only if it is **below the player's legal status**, otherwise 0 (a clean pilot sees only legal jobs, an offender sees dirtier and better paid ones);
   - distance `d = sqrt(dx^2 + (dy/2)^2)` (y halved, the chart is twice as wide as high);
   - `A = max(d, (s0_hi xor s2_hi xor j) / 8)`, then `A = A or L`: illegal jobs pay more;
   - reward = the 16-bit value with high byte `A` and low byte `cost low`; cost = `(A A) / 8` (about one eighth of the reward, so the player always pays about 12% up front);
   - the line shows number, system name and cost.
5. The menu data (x, y, legality, reward, cost) sits in a 16-entry table in page `&0C`, one byte array per field.
6. The prompt asks for a number; a wrong or empty answer beeps. The cost is taken with the game's "subtract cash, only if enough" routine; no money prints "CASH?". On success the three variables are set and the **legality is added to the legal status at once** (illegal jobs make an offender of the player on acceptance, not on delivery).

## 4. On every docking (`cour_dock`, called after the hangar delay in the docking sequence)

- No job: return.
- Not at the destination (x and y compare): **halve the reward** (`lsr` high, `ror` low). When it reaches zero the job is gone, the fee is lost.
- At the destination: clear the top screen, print "CARGO VALUE:" and the reward, add it to the cash, set the reward to 0, wait about 2 s. (The code then runs the halving on the zero, harmless.)
- **The docking fee is `stay_here`, not a charge at docking.** In Elite-A, CTRL-f0 on a docked screen (f0 alone launches) pays 50.0 Cr (value 500) to stay and refresh the station's market prices: it calls the cash routine, and only if the player could pay it calls `cour_dock` again. So an active job loses half its reward for every market refresh, and the refresh reseeds the market random byte, which is why the special cargo menu changes after it (the menu seed uses that byte). If the player is at the destination with the job still active (not paid at docking) the same call pays it out. Nothing else halves the reward: the 'docking fee' wording of the deep dive means this key. CPC: the stock game has no market refresh while docked, so the halving would only apply if that feature is built (`docs/_elite_a.md`, section 4, item 3).

So the time limit is "number of docks", not time: a direct flight of a few jumps keeps most of the reward, a detour through five stations keeps 3%.

## 5. Other hooks

- Galactic chart: the key "W" moves the crosshair to the destination (a few lines, 12 bytes of 6502 at most).
- Two new text tokens ("SPECIAL CARGO", "CARGO VALUE:"), the item prompt and "CASH?" which exists already.

## 6. What it would take on the CPC

Size estimate (not written, not assembled): Z80 for the menu loop, seed walk and the distance (the CPC has a sqrt on a 16-bit value, `approx_sqrt_16bit`, in 8.8; an integer root of the sum is needed) about 350 to 450 bytes plus about 80 bytes of text (two strings, any language needs its own). The dock check and payout about 80 bytes with the text.

| Question | Answer |
|---|---|
| Where does the code live? | A docked overlay. It does not touch flight. 64K: overlays R and T have 341 and 333 bytes spare (`docs/_image_map.md`): too small for menu plus payout in the same file, so either a new overlay file (`MISSIONJ.BIN`, loaded when the key is pressed, about 2 s of emulated disk time) or a trimmed version. 128K: the overlays come from bank 4, more room. |
| Overlay clash with the missions? | The overlay area is shared (one overlay at a time at `&1844`). The menu is opened by the player, the mission overlays by the stub at docking, so they never need to be in RAM together; the load just replaces whichever is there. |
| The key | The stub is full (0 spare in the Constrictor overlay); a menu key on the Buy Cargo screen needs a hook in `LARGEAXX` (the file is reloaded at every docking, so a hook there costs nothing at flight time, but its free bytes must be measured: `BuyGoods` in `largeaxx.asm`). CTRL does not exist as a CPC combination in the menu code, a plain key (for example `C`, if the Buy screen does not use it) would do. Not checked. |
| The dock check | the same place as `chkMissions` (the stub is called there, after the hangar): active job test and halving is about 10 bytes; paying out needs the overlay (or the text in the stub). Loading the overlay at every docking while a job is active costs 2 s each time; testing in the stub first and loading only at the destination keeps the cost to one load. The stub has 0 bytes spare, so it needs a trade (see the Constrictor overlay, `docs/_my_changes.md`). |
| The save | 4 bytes needed (2 with a scaled reward and a system index). **All four spare save bytes are used by the missions** (`&38FD`, `&38FE`, `&3905-6`). Unverified candidates: `AlienItemsForSale` (`&3925`). Free bits: the Trumble count is kept at 15 bits (`&3906` bit 7). The key does not care about the layout, but nothing may move (the save key, `docs/_savegame.md`). |
| Conflict with the mission chain | The missions tests (cash, galaxy, system table) do not depend on the job. The job does not hold hold space, so Trumbles and the escape pod do not matter. The legality change is the one interaction: a mission test on `legalStatus` would see it. |
| Flight code | none (no flight image changes). The only flight-side thing is the crosshair on the chart, which is docked code. |
| German and French | Two strings and the menu layout; the overlay is language-specific as the mission texts are (`src/elite_de`, `src/elite_fr` have no mission overlays today). English first. |

## 7. Differences from the Elite-A idea that suit the CPC

- Elite-A's one job type is already enough; adding real cargo (a good that sits in the hold) would reuse `cargoHold` slot 16 (alien items) but costs hold handling in the sell, the scoop and the pod code: not worth it.
- A deadline in jumps instead of docks (a counter decremented at `jumpCounter`, which the missions already keep) would use a byte more but is more readable.
- A per-job flavour string from the seed (documents, medicine, a passenger) would cost a few bytes of table and no state; it is purely text.

## 8. Plan if it is built

1. Verify the save byte (trace who reads `&3925` and the high bit of `&3906`) or free one by squeezing the mission state.
2. Write the overlay as `missions_overlay_j.asm`, 128K first (`bank 4`), with a host test in the style of `test_mission_hook.py` (menu is deterministic: assert the seed walk against a Python model of the same algorithm; assert halving and payout).
3. Hook the key and the dock check; measure the stub and `LARGEAXX` tail.
4. Doc updates: `docs/_my_changes.md`, `docs/_missions_built.md` (a new overlay row), `README.TXT` line.

## 9. Decisions for the CPC version (2026-12-02, from the user's look at Elite-A's menu)

What Elite-A's menu shows (checked in `cour_count`, `elite-source-docked.asm`): item number, system name and **one number, the fee** you pay up front (6 digits with a decimal point, e.g. `568.6`). It shows **no cargo** (nothing is carried or named: the job is three variables), **no distance** and **not the reward** (the reward is about 8 times the fee and is only revealed when you dock somewhere else and it halves).

Wanted for ours:
- **Distance per destination** on every line, in light years. The code already computes it for the reward (`d = sqrt(dx^2 + (dy/2)^2)` in chart units); the game's own distance in tenths of a light year is `4 * d`, so the value is free and only needs printing (`x.x LY`, the same routine as the Data on System screen).
- **Whole numbers only.** Keep the job in whole credits instead of tenths: the 16-bit reward is stored in credits (cash adds `reward * 10`, the cash is in 0.1 Cr), the fee is `reward / 8` rounded, both printed without a decimal point. This also drops the six-digit padded print. The reward is shown on the line next to the fee, so the player sees what the job pays before taking it.
- Line layout (40 columns, Mode 1): number, name (8 characters), distance, fee, reward. To be measured against the real font width when written.
- Optional: a cargo kind per line (documents, medical supplies, a passenger, ...) taken from a seed byte. Text only, about 60 bytes of table, no state; not stored in the save. Decide when the overlay is sized.
