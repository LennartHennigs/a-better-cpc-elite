# Elite Legend 128K (ZX Spectrum, `LW`, Orsk, 2021-2025)

A custom rework of the Spectrum Elite 128K. Thread: https://zx-pk.ru/threads/33861-elite-legend-128k.html (88 pages, 2021-10-30 to 2025; versions v1.01 to v1.09, the last of 2024-12-13). No source is published (the author said so on page 21 and was asked again on page 82); only TRD and TAP builds (English and Russian). Thread notes and the plan: `docs/_todo_notes.md` "Elite Legend 128K"; the thread text is in `work/ext_legend128/` (ignored).

This note covers the manual `EliteLegend_Info` (PDF of 2022-10-30, Russian, 861 lines of text; kept in `work/legend_info/`, third party, read only). Summary in our own words, read 2026-12-01. The game itself (TRD) has not been downloaded or run, so everything below is what the manual says, not what the code does.

## Controls that differ from stock

- Pause menu holds the options: sound, General Sound (TR-DOS build), inverted controls, inertial control, constant pitch/roll rate, auto ECM and auto-eject (when fitted), a hyperspace-interception switch for Thargoid warships (the same idea as Elite 3), locator on/off, simplified docking, a launch confirmation, turret turn (some ships).
- In flight: `B` changes the scanner mode (everything, ships only, containers only); `V` cycles a compass with nine modes (sun, planet, station, military station, hermit asteroid, service station, gate, compass points); `Z` is an autopilot (only ships built with it); `R+H` uses an experimental galaxy drive; `F` is context fire (missile, Thargon, drone, refuel, grab a container); `D` selects what the targeting system does.
- Docked: `3` buys, sells and swaps ships (a ship park; equipment stays with the pilot, the hold is sold automatically; a ship on another station is delivered for a fee); `4` equipment with repair (`A`/Space repairs the selected device); `5` the carrier market and the contract log; Symbol Shift opens a save/load of a suspended state and a demo mode.
- Trade menu: `N`/`M` sell or buy one unit, `A` or Space buys or sells **all** (the same idea as our `A` key in the sell menu).

## Equipment (about 50 items, in three tiers: civil, Naval, Targoid)

Missile and ECM-hardened missile; passenger cabin (each takes 5 t of hold); fuel tanks (1 and 4 light years, tech 10 and up); pulse, pulse Mk 2, beam, beam Mk 2, military, Naval military and Targoid laser (the last cannot be bought) and a mining laser; large cargo bay (+15 t); compass upgrade; target lock; hull auto-repair (nanobots); cargo-bay life support (slaves and animals die or sell as fertiliser and meat without it; people need it too); navigation arrays (journey time, the experimental one for any galaxy); energy unit (civil, Naval, Targoid); galaxy hyperdrive (civil one-shot, military, experimental to any known galaxy, the way to Raxxla); ECM (civil, Naval); fuel injectors (civil, military); energy bomb, Q-bomb, auto ECM, auto eject; ship capture system (civil, Naval); shield generator and military shield upgrade; laser cooling booster (beam Mk 2 and military lasers need cooling); cloaking device; Alien Computer; ore processor; escape pod; fuel collector and scoops; docking computer; auto-take cargo; a system that discards cargo from the hold screen.

## Carrier market (key 5)

Three kinds of contract, listed per station with colours for available (white), something missing (yellow: hold, cabins or deposit money) and not available here (blue):

- **Freight:** a large hold (Python or Anaconda class) and a deposit; the goods are loaded at once, deposit back plus fee at the destination.
- **Passengers:** one free cabin each, an advance when they board and the rest on arrival.
- **Courier:** a packet that takes no room; the easiest.

Each has a time limit (days and hours, shown in the log; long jumps take much longer, 5 to 7 light years a hop is advised), a reputation that rises with completed contracts and falls when one is broken (also when you leave the galaxy: contracts are per galaxy and are cancelled by an intergalactic jump). An escape pod loses cargo and passengers and cancels the contract. A late delivery near the goal may still pay but gives no reputation; lost cargo can be replaced anywhere on the route.

### Contract rules from the author's forum answers

There is no source and the game was not run, so the rules below come from `LW`'s replies in the thread (`work/ext_legend128/`, post numbers in brackets, saved by us). They fill gaps in the manual:

- **Money.** The advance is paid on acceptance and the fee on completion; the profit is advance plus fee, not a split of the fee (#10, #11, 2021-10-31). Time is counted in hours.
- **Limit.** At most six contracts at once, independent of reputation (#175).
- **Reputation.** Shown in the rating as a small bar, green for positive and red for negative (#10). It rises with the price of the contract: a contract worth 2000 in total gave 15 units, one division is 228 units (#613); cheap contracts give little. With no contract held it drains slowly (#175); v1.09 removed that drain (#728). An intergalactic jump costs much more (#175). It is kept per galaxy, which a player criticised as tying one to a galaxy (#799). The best contracts need high reputation (#10).
- **Goods.** Freight can be slaves, narcotics or weapons; carrying them changes legal status with or without a contract (#15). The list can show one good while another is loaded (the author confirmed "Furs" listed, "Minerals" in the hold; Animals gave Medicines, Lox gave Live Animals; #169). The same freight order may be offered while you already carry it (#173).
- **Delivery.** Landing at a military base of the destination planet counts (#172). Passenger names are generated, so the same names and routes repeat (#615, #799).
- **Fixes over time** (posts #1, #248, #728): v1.01 could take only one passenger contract and showed a wrong journey time; v1.04 had counted kilograms and grams as tons in freight and reworked the prices; v1.09 cancels only passenger contracts when you change ships, fixed the reputation change for parcels and the reward for people from a generation ship.

What this means for a CPC version: the state is small per contract (kind, goods and amount, destination system, hours left, advance, fee, deposit) times six, plus one reputation word per galaxy. That is about 8 bytes a contract and 16 for the reputations, so a store of roughly 70 bytes would do, but it cannot go in the 104-byte save block (`docs/_savegame.md`).

## The disk and its unpacking (read 2026-12-01, v1.09 English TRD)

Downloaded by the user from page 1 of the thread (`Elite_Legend_128K_Eng.trd_1.09.zip`, 169,037 bytes; the older `.trd.zip` and the `.hdd.zip` are in `~/Downloads` too); unzipped into `work/legend_trd/` (ignored, third party, read only). The TRD has five files: `EliteLeg.B` (a one-line BASIC loader, 91 bytes, but the file entry spans 255 sectors that hold the game), `eliteleg.C` (2,010 bytes at `&4000`), `setup.ini` and two General Sound sample files.

How it starts: the BASIC line sets the screen, reads 8 sectors to `&4000` through the TR-DOS entry `&3D13` and jumps there. That stage 1 (plain code) reads ten blocks in turn from the sectors after it, 10 to 40 sectors each, into `&6000` or `&4800`, and unpacks each into a 128K bank (the `&7FFD` value is the `A` of each call, `&17` to `&1F`) or into `&8000`, `&B981` and `&6000`; the unpacker at `&432C` is an LZ coder with Elias-gamma lengths and a self-patched last offset (the ZX0 family). It then probes for a hard-disk interface (ports `&B3`/`&BB`, the v1.09 HDD support), loads the General Sound samples when present and jumps to `&793C`, the game's own start. `tools/legend_unpack.py` repeats the ten blocks with a small interpreter for exactly the unpacker's opcodes and writes `mem48.bin` (`&4000-&BFFF`) and `bank0.bin` to `bank7.bin`: all ten blocks decode, `&793C` is sensible code (clear screens, set `SP` to `&5FFF`, enter the main loop at `&8B64`), `&8004` is the bank-switch routine (`out (c),a` to `&7FFD` with the saved ROM bit), and the menu, equipment and market texts are plain ASCII, in bank 3 (equipment names at `&E45D`, the carrier-market screen strings `CARRIER MARKET`, `CURRENT CONTRACTS`, `VACANT CABINS:`, `REPUTATION:`, `FREE CARGO:`, `DEPOSIT`, `ADVANCE`, `PACKAGE` and the contract texts around `&F9AC-&FBFF`) and the pirate and mission messages in bank 1.

Running it (2026-12-01): `scripts/install-zesarux.sh` builds ZEsarUX 13.0 into `~/.local`; `tools/legend_zesarux.py` starts it headless (`--vo null`), writes the unpacked banks into its RAM through the remote protocol (ZRCP, port 10000: `load-binary`, `read-memory`, `set-membreakpoint`, `send-keys-event`, `save-screen`, `snapshot-save`), sets `SP=&5FFF`, `PC=&793C`, answers N at "Load New Commander" and presses Space at the title. The game runs: docked at the start system with 100 Cr, key `5` shows the carrier market (three freight lines with tons, destination, hours, deposit and fee, and three passenger lines with name, destination, hours, advance and fee; "Vacant Cabins: 0", a reputation bar, "Free Cargo: 20"). The TR-DOS loader itself was not run (the BASIC line and `&3D13` need the Beta disk interface and its ROM, and the 128 menu autoloads the tape before a key can be sent). A snapshot and a 128 KB RAM image of that screen are written by the script.

First look at the numbers: the deposits, fees and advances are not stored as plain 16-bit values (a search for 1331, 830, 474, 691, 751, 799, 126 and 507 finds nothing in a consistent place), so they are computed from other fields when the list is drawn. A read breakpoint on the goods-name table did not fire either. The next step is an execution trace of the key `5` handler (cpu history), not a value search.

Not found yet: the contract code itself (the generator, the six-slot table and the reputation arithmetic). The text banks are mapped at `&C000` by the `&7FFD` value, so a string address like `&F9B4` means a different text in each bank; the code that calls the market screens has to be traced from the key handler (key `5`), then the record layout read from the loops. Bank 1 `&F660-&F780` is ship-record code (`iy+34`, `iy+38`), not the market. Next steps are in `TODO.md`.

## Stations and places

Coriolis, Dodo (high tech) and a new truncated octahedron "Octo" (very rich, high tech planets); hermit asteroids (free market, illegal goods, luxury, gems and gold cheap, alien artefacts); military stations (cheaper weapons, democracies and corporate states); service stations (tech 4 and up, not in anarchies or feudal systems: cheap fuel and the only place that repairs hull and equipment); gates (tech 8 and up, stable government, 250 Cr for an instant trip to orbit, useful for heavy haulers).

## Missions

Supernova refugees (reward: life support), Cloaking Device (an Asp Mk 2 among the attackers carries it), Targoid Station (Naval ECM), Alien Computer, Constrictor Hunt (800 kills; reward Naval military laser or 10,000 Cr), Thargoid plans (1280 kills; Naval energy unit or 30,000 Cr), **Space War** (the Elite 3 campaign with ranks from sergeant to general, ending with retirement), Confrontation (Naval capture system, Targoid energy unit, Targoid laser) and Retribution (v1.08). Legends: generation ships (attacking one makes you an Outlaw), space platforms, Raxxla (a portal guarded by a secret society of pilots with a rating of Elite).

## What is worth looking at for the CPC game (not decided)

The thread has no code, so these are ideas, not ports. Ranked by what we know about our room (docked `LARGEAXX` tail: Constrictor overlay now 0 spare; flight images full with `-DMISSIONS`; `docs/_memory_needs.md`):

| Idea | Where it lives | Notes |
|---|---|---|
| `A` or Space buys all in the buy menu | docked, `LARGEAXX` | The sell side exists (`sell_all.asm`); needs a quantity routine (stock, cash, hold) that costs more than the sell side |
| Launch confirmation, scanner mode, compass modes | flight and pause | each needs flight bytes we do not have in the mission build |
| Carrier market (contracts) | docked screens + a save area | needs state beyond the 104-byte save block (the save key must stay), so a separate store (about 70 bytes, estimate); the largest idea; rules in the section above |
| Gate, service station, hermit asteroid | station models and systems | would need new hull and docking logic |
| Equipment tiers (Naval, Targoid) | save block has no free bytes | tied to the same save limit |

The manual also lists the Elite 3 ideas (Space War, Alien Computer, the Thargoid interception switch); see `docs/_elite3_novosibirsk.md`.
