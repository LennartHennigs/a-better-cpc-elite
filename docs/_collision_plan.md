# Collision damage plan (2026-12-04, exploration; nothing built)

Goal: ramming a ship no longer always destroys it. The other ship takes damage from the closing speed and survives while its energy lasts, so the hull's toughness (blueprint `+07`, max energy) makes size matter; the damage to the player follows the other hull and the speed. Background and measurements: `TODO.md` ("Collision damage and ramming"). 128K first (`RAM_DAMAGE` in `src/elite128/config.inc`), 64K only if the bytes allow.

## Facts to establish first (no code changes)

1. **The path.** Which conditions reach `ApplyCollisionDamage` (`commonxx.asm`, `tsgZSite` area: the distance test against blueprint `+01`, `ix+8`, `ix+38` bits 1 and 2, station and scoop branches), how often it runs per frame, and what clears the contact (the ship is removed because `ix+34` is 0). Trace it in cpcxray with a ship staged on top of the player (`test_hulls128.py` shows how to stage a ship).
2. **Baseline table.** For every type 1..18 and speeds 0, 10, 20, 40: shield and energy banks before and after one ram, from a test that calls `ApplyCollisionDamage` with IX = a staged slot and IY = its blueprint (like `shield.py` in the scratch notes: `ChkShieldsDown` took 5 -> 25, 32 -> 160, 65 and up empty a full shield).
3. **The five-fold shield loop.** `reduceShieldLoop` never advances HL, so every hit counts up to five times. Find the same routine in the Spectrum disassembly (`work/ext_msx/skoolkit/src/elite.skool`, which has no shield names: search by the energy-bank code) and decide whether it is original or a port quirk. It changes every damage number, laser hits included.
4. **What relies on an instant kill.** Grep the mission code and the AI for uses of the ram path (`mxKillHook`, the Constrictor and Trumbles images, Thargons, asteroids and the mining laser, the escape pod, the station branches). A ram kill gives no bounty today (`no_bounty`); keep that.
5. **The bump after a hit.** The station case ends with `flagCorrectOrientation` and a speed drop; the BBC sets `DELTA` to 1 for a non-fatal bump (`MA67`). Work out the cheapest way for a surviving ship to stop overlapping (our speed to about 1, a push along the line between the ships, or a short cooldown flag in a free bit of `ix+38`), and how the AI reacts (a rammed ship turning hostile).

## Design to test (parameters, not decided)

- Ram force on the other ship `F = 16 + 2 * movementspeed` (18 at a crawl, 96 at 40), subtracted from `ix+34`; below zero it dies as today. Energies: Sidewinder 70, asteroid 60, Python 150, Cobra 250, Thargoid 240.
- Player damage: the other hull's size byte (blueprint `+01`) plus the closing speed, once. Options: the BBC rule (128 + its energy / 2), or the Atari ST rule (a flat dent, the other ship loses a fixed amount).
- A switch `RAM_DAMAGE`; off = original bytes (prove with `md5` of the four 128K files).

## Steps

1. Facts 1 to 5 above, written into this file as they are found (a short results section).
2. A test `test_ram128.py`: stage each type at several speeds, ram it, compare the energy left, the shield and the energy banks with the model; also a no-overlap check for the frame after a surviving hit.
3. Build for the 128K build behind `RAM_DAMAGE` (about 30 to 40 bytes in `ApplyCollisionDamage`: measure the room in `glueFreeC` (37 bytes) or the overlay first, `docs/_memory_map_128k.md`).
4. Play in RVM: bump a trader at crawl speed (a dent, both survive), ram a Sidewinder at full speed (dies), ram a Python (survives the first hit), station and docking unchanged.
5. 64K: measure the flight images (`tools/image_map.py`), decide, document the decision either way.

## Built (2026-12-04, 128K)

`RAM_DAMAGE` (`ramHit` in `glueFreeC`, hook in `ApplyCollisionDamage`): force `15 + 2 * speed` off the other ship's energy, death only when that is not enough, a survivor thrown 256 units out along z, speed to 1, the player's damage half the size byte. The plan's facts 1 to 5 were not all established first: the contact branch (`todoCollisionCheck`) did not run in the coverage scenarios (`docs/_cold_code_survey.md`), the test calls `ApplyCollisionDamage` directly (`tools/tests/test_ramscoop128.py`), and the five-fold shield loop was not compared with the Spectrum code (it multiplies the half size by about five, so a Cobra costs about 200, close to the BBC's 128 + energy / 2). Open: a play test of real rams (a survivor must not overlap you again next frame: the z throw of 256 is meant to ensure that), the Spectrum check of the shield loop, whether a missile or a laser kill should drop the same way, 64K (no room in the flight images).
