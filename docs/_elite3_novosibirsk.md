# Elite 3, the Novosibirsk Elite (ZX Spectrum, Vladimir Kladov, 1992-1993)

A Russian rework of the Spectrum Elite. First published as "Elite II" (1992), then "Elite 3" with the same gameplay and fixes so that it runs on more Soviet ZX clones. It never came out on the PC; the Elite Games site (elite-games.ru) offers a package with an emulator and a TR-DOS disk image. Analysed 2026-11-30 from the site's own articles and from the disk image. Nothing of it is in this repo: the archive (`e3novwin.rar`, with Unreal Speccy, ROMs and the image `ELIT3NOV.TRD`) is third party, not ours to redistribute, and stays in `work/e3novwin/` (ignored); the downloaded pages are in `work/e3web/` (converted from cp1251).

Sources (all Russian):

- `https://www.elite-games.ru/elite/novosib.shtml`: the section's front page (the download, the list of articles).
- `e3kladov.shtml`: Kladov's own article "Elite II" from the magazine ZX-REVIEW (1992, text of 1993): the list of changes. The main source here.
- `e3zametki.shtml`: "Subjective notes of an independent expert" by Anatoly Khorobrykh, from the electronic magazine SPECTROFON (about 1994): a play report, two parts.
- `novosib2.shtml`: comments on that article by the pilot SandreS (2007): tricks and details.
- `e3controls.shtml` (keys) and `e3prices.shtml` (prices, kill points, ranks).
- In the package: `unrealspeccy/doc/rules.txt` (the manual: a translation of the original game's rules, cp866) and `ships.txt` (a ship encyclopedia, one entry per hull).

## What is new (Kladov's article, confirmed by the play reports)

Setting: year 3192. Coriolis stations are fitted with surveillance, so any weapon may be used within sight of a station against enemies of the Federation. Ships of every kind dock there, and you can watch them leave.

**Ships.** All old ones (Asp, Fer-de-Lance, Cobra, Python, Viper, Sidewinder, Adder, Krait, Thargoid) plus Gecko and Mamba (new pirate hulls) and a six-sided Thargoid invasion ship, "Targoid-6" (bounty 60 Cr against 50 for the old one). Gecko and Mamba are new for the Spectrum. Hunters and pirates are the same hulls. Gecko and Mamba also exist in the BBC and C64 games and in our ship packs (`docs/_ship_packs.md`: Gecko is pack 1, Mamba pack 3); the Targoid-6 and the Cobra Mk IV hull do not.

**Behaviour (the part that changed the feel).** Ships act on each other and on the situation, not only on the player: police escorts (two Vipers come out to meet you near a planet and keep pirates off you; a J-drive jump is not allowed while escorted), police ambushes when you attack a trader Python (four Vipers or more), pirate clans that fight each other or join a fight against your attacker, bounty hunters that pick up wreckage and cargo, a pilot that has been shot down ejects and its capsule goes straight into hyperspace, Pythons that carry two to four small ships. Enemy skill rises with your rank. Some hostile ships have two lasers. Cloaking is no longer a cure-all: other pilots hunt the invisible ship with their radar and missile guidance (with a lower hit chance), and cloaked Thargoids exist. Attacking a station or a police ship makes you the "number one offender"; in galaxies 2 to 8 a police cordon meets such a pilot near the planet (see also "stations" below).

**Docking.** The expert reports the docking as very realistic: one degree off the course ends in Game Over; the "flip" entry below the tunnel does not work.

**Cobra equipment.** Every Cobra, yours included, is fitted with:

- a second radar ("locator", Caps Shift+L), useful at close range, which adds to the old one;
- a modified compass (Caps Shift+C): in a system, mode 1 points to the planet and mode 2 alternates between the sun and the planet (handy for finding the asteroid belt); in interstellar space it becomes a gyro compass (N-S, W-E as on the galaxy map), so a J-drive trip from one system to the next without a hyperspace jump is possible.

**Asteroid belts.** Asteroids come in groups of up to five; a belt refills (a new one appears on the radar when you destroy one) and is large. Mining with the mining laser gives one lump, not two fragments, in some cases. Hermits sit on some asteroids. Police may guard the belts that hide Mineral Life.

**New equipment and rules.**

- Super Laser at tech level 15 for 33,000 Cr.
- Firearms are legal now.
- Police ships are untouchable; destroying one or a station makes you offender number one. A destroyed station is rebuilt on the next visit.
- A Thargoid fleet may intercept you in hyperspace; Caps Shift+F in pause mode switches the seeking and intercepting of Thargoid warships on or off (the manual's ships text says they come in threes and fours then, and alone otherwise).
- A key toggles the inertial control (Caps Shift+R), keeps the pitch and roll rates (Caps Shift+D), inverts the keys (Caps Shift+Y and +B).

**Missions** (the old three, "cloaking device", "destroy the station taken by the Thargoids" and "rescue the refugees", can now repeat; four new ones):

- **4 Mineral Life.** In the asteroid belt of a main-diagonal system you may pick up a living crystal. Each ton sells for 1000 Cr, but at least 3 and at most 63 tons can be kept or sold; they eat 1 g of gem-stones per ton at every hyperspace jump, and if they starve or die the hold is "infected" until a refugee mission or a Desent delivery cleans it (SandreS: the first find turns all the minerals in the hold into living ones; buy minerals at the market for about 0.5 Cr and sell them as Mineral Life; gem-stones must be bought for the trip).
- **5 Alien Computer.** A container left by a destroyed Thargoid ship; with it Alien Items replace missiles (keys D+F), effective against Thargoids only, and they return to the ship after the kill. (The expert: they act like missiles; an ECM on the target cancels them; 50 or 60 Cr per kill.)
- **6 Cobra Mk IV.** On the main diagonal, near the sun, there are paired experimental Coriolis stations. The ship costs 250,000 Cr, takes up to four of each item (four Large Cargo Bays give 80 tons, extra Energy Units charge faster), carries its lasers on a turret that Caps Shift+A turns to a screen of your choice, and can jump to any galaxy (press 1-8 during the launch count); J gives a large speed and agility boost even next to big masses. The stations are guarded by a cordon of Asp Mk II (the SandreS trick: go to the planet, turn to the star at full speed and pitch up and down until the star is a four-pointed dot; then the cordon is replaced by asteroids with Mineral Life). The pair of stations has two entrances which may face opposite ways; the docking computer does not work there; cloaking in gives no Mk IV (the station's security sees through it) and, if caught, the 1 key is disabled so you cannot leave (reset).
- **7 Space Wars.** A campaign: the Thargoids invade a galaxy. The message "MAYDAY! Galactic N Invaded!" appears again and again and the invaded area grows; systems are marked RESISTING (fighting) or OCCUPIED (station taken), and an occupied system blockades. Volunteers start as lieutenants at any resisting system (evacuate civilians, wounded and refugees), then captain (weapons and food to the front), major (carry a Sidewinder landing craft to the occupied base: it replaces missiles and Alien Items in the hold; launch it from as close as possible; the deeper behind their lines, the more systems are freed), lieutenant colonel (find the command base somewhere in deep space; the staff names only the system it lies a few light years from). Volunteers fly their own ships with their own money.

The ranks from the prices page: Harmless, Mostly Harmless, Poor, Average, Above Average, Competent, Dangerous, Deadly, Elite as before; kill points differ (see below).

## Details from the pages

Kill points (price page): cargo canister 15, asteroid fragment 15, ship wreckage 16, asteroid 23, Viper (police) 40, Alien Items 50, Sidewinder 128, Adder 160, Krait 160, Mamba 167, missile 168, Python (trader) 320, Python (pirate) 448, Fer-de-Lance 448, Cobra Mk III 448, Asp Mk II 480, Gecko 576, Targoid 1096, Targoid-6 1224. Bounties quoted by the expert: Mamba 10, Gecko 25, Thargoid 50, Targoid-6 60 Cr.

Average prices: Food 4.4, Textiles 6.6, Radioactives 21.2, Slaves 8.0 (illegal), Liquor/Wines 25.2, Luxuries 91.2, Narcotics 114.8 (illegal), Computers 84, Machinery 56.4, Alloys 32.8, Firearms 70.4, Furs 56, Minerals 8, Gold 37.2, Platinum 65.2, Gem-Stones 16.4, Alien Items 27. Equipment: Fuel any, Missile 30 (TL 1), Large Cargo Bay 400 (1), ECM 600 (2), Extra Pulse Lasers 400 (3), Extra Beam Lasers 1000 (4), Fuel Scoops 525 (5), Escape Pod 1000 (6), Energy Bomb 900 (7), Energy Unit 1500 (8), Docking Computer 1500 (9), Galactic Hyperdrive 5000 (10), Military Laser 6000 (10), Mining Laser 800 (10), Super Laser 33,000 (15); Alien Computer from Thargoids and Cloaking Device from the cloaked Asp Mk II are captured; the station mission gives an ECM jammer.

Keys: screens 1-4 (front, rear, left, right), S X N M to steer, Space and Symbol Shift for speed, A fire, T arm a missile, U disarm, F fire, D+F Alien Items, J jump drive, H hyperspace, G+H galactic, E ECM, W energy bomb, Y cloak, C docking computer, Q escape capsule; maps I and O, R search, P planet data, D distance, B cursor home; K price table, L status, Enter cargo; Caps Shift pause, Caps Shift+Q title, Caps Shift+S sound.

The manual in the package is the translation of the original rules (start: Cobra Mk III, 100 Cr, 7 light years, three missiles, a pulse laser, 20 tons of hold, four energy banks, start at Lave; eight galaxies of 256 planets). The ship encyclopedia gives size, hold, weapons, speed in light-seconds, manoeuvrability (CF), crew, year, a short text and a drawing for Thargoid and Thargon, Sidewinder, Krait, Viper, Cobra Mk III, Python, Asp Mk II, Fer-de-Lance and Adder (not for the new hulls).

Author and history: Kladov worked on it from 1992 (the copyright line); the expert, a player who reached Elite in 1991, calls it "a new game", and says the Pentagon-128 with firmware 5.03 did not run it, a Profi+ ran it only under TR-DOS and he used turbo mode. The version number of the file set is not given on the pages.

## The disk image `ELIT3NOV.TRD` (655,360 bytes, TR-DOS, label `elit3nov`)

- Made with "ZX Spectrum Navigator 1.12" (a string in the disk info sector). Catalogue: `boot` (BASIC, 168 sectors = tracks 1 to 11, about 42 KB), and two commander saves `OSCAR` and `S.O.S.` (102 bytes each, in the usual TR-DOS code format).
- It is a cracked copy: sectors on track 20 hold the text "Shitting TITOV's ~PROTECTIONS~ was Killed by Michael Kondratyev, Vladimir Larkov and Antony in St-Petersburg on 31.03.1995", i.e. a Russian disk protection by Titov was removed and the game re-saved. The same sector range holds a character set and other fragments of the cracker's tools. Tracks 12, 13, 19, 20, 22 and 23 hold leftovers of the cracker's work (fill bytes `E`, small code fragments), not game data.
- The `boot` file starts with a one-line BASIC loader: `RANDOMIZE USR 23882` into machine code that sits in the line itself after a `REM`: `di, ld sp,&EA60, ld hl,&C350, push hl, ld de,(&5CF4)`, a TR-DOS call (`call &3D13`, function 5, 7 sectors) that reads the next 7 sectors to `&C350`, then a loop that XORs 1601 bytes there with `&96` and returns into them. So the game is stored in encrypted or packed chunks (entropy 6.1 to 7.3 bits per byte on tracks 3 to 11); the plain text on tracks 9 and 10 comes from game code and tables: "LIGHT YE...", "NOT FOUND", "DO YOU WANT TO BUY", "SCOOPS", " E L I T E", " GAME O(VER)", the keyboard table `LO92WSZMKI83EDXNJU74RFCBHY65TGV` and the planet-name digrams `...USEITILETSTONLONUTHNOALLEXEGEZACEBIS...` of the original Spectrum game, so the engine is the original's with changes, not a rewrite. The picture on tracks 1 and 2 is the title ("ELITE 3 screen", "ELITE3 loader").
- The save `OSCAR` is a "KOBRAMK4" commander (name `KOBRAMK4`): a ready-made owner of the Mk IV. Its 102 bytes show the layout of the original commander block (name, cash, fuel, galaxy number, equipment bytes); the new fields (Mk IV, Alien Computer, Mineral Life count, war rank) were not decoded.

Not done: the code was not unpacked (no Spectrum emulator is installed here, and the loader's later stages are packed), so which routines are new and where the new tables sit is open. The cheapest way: run the image in an emulator (Fuse, ZEsarUX or Unreal Speccy in Wine) with a memory dump after the title, diff the code against the skoolkit disassembly of the original (`work/ext_msx/skoolkit/src/elite.skool`) and look at the new strings and key tests.

## What it means for us

- The CPC game is the same Spectrum engine (`docs/_references.md`), so each new feature is a candidate port with its own cost; the ones that need only data are partly there already: Gecko and Mamba are in our ship packs (`docs/_ship_packs.md`); a Targoid-6 and a Cobra Mk IV hull would be new.
- Ship interaction (escorts, pirates against pirates, hunters taking wreckage) is the part that changed the play most and is the part our spawn work (`docs/_ship_spawning.md`) does not touch: the AI is in the entity update, with no new hull data needed.
- The Space Wars campaign (invasion state per system, ranks, a state byte per galaxy) would need save space (our save key leaves the 104 bytes as they are, `CLAUDE.md`), so any feature that adds state needs an out-of-block store.
- Hyperspace interception by Thargoids as an option (a pause key) is cheap in principle and gives an easy way to tune difficulty.
- Mineral Life is a pure economy feature (an item with a price, a 3-63 ton rule, a per-jump upkeep).
