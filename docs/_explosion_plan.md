# Particle explosions: they belong to a view (plan 2026-12-04; fix A built the same day, B open)

Report (user): the dot clouds of a kill do not stay where they belong. Something that explodes in the front view shows its cloud in the rear view too, if you switch views fast enough (the cloud lives 13 frames, about 2 seconds at 5 to 6 frames a second).

## What the code does today (`src/elite128/explode.asm`, hooks in `common2x.asm`)

- A kill sets the slot to the exploding state (bit 5 of `ix+32`); `peStart` writes the counter to `ix+9` and a signature to `ix+10`. The cloud's centre is the one the old rings used: the **screen position** cached when the ship was last drawn: `ix+28` x magnitude, `ix+29` y magnitude, `ix+30` the two direction bits (`cache_explosion_screen_pos`).
- `peDrawAll` (called at the start of `todoDrawExplosions`, every frame) draws the cloud of every exploding slot at that cached screen position. **It never looks at `Viewdirection`**, so the cloud appears in whichever view is on screen, and it stays glued to the screen: a roll or pitch (or a view switch) does not move it with the world.
- `peHold` ends the entity's turn while the cloud lives, so the dying ship is not moved by the update loop: its position vector (`ix+0` to `ix+8`) stays as it was at the kill, and the cache is not refreshed.

## Two fixes, the second one includes the first

**A. Tag the view (small).** At `peStart` store `Viewdirection` in a free orientation byte of the dead ship (`ix+11`; the cloud already uses `ix+9` and `ix+10`), and let `peDrawAll` skip a slot whose tag differs from the current view. Result: the cloud shows in the view where the ship died, and not in the others (it continues when you switch back, as the counter runs on). Cost: about 8 to 10 bytes. Cheap and enough for the report.

**B. Put the cloud in the world (proper, as the BBC and C64 do).** The 6502 versions keep moving the dying ship and project its centre again every frame, so the cloud follows the world when you pitch, roll or turn, and it is simply not drawn when the ship is behind you in the current view (switching to the rear view shows it only if it is really behind). Here: let `peHold` run the position update of the slot (the move and rotate code the update loop calls for a live ship, without the ship's own spin) and re-run the projection that fills `pitchVal`, `rollVal` and the sign bits (the start of the ship draw routine, up to `cache_explosion_screen_pos`) for exploding slots in `peDrawAll`; a slot behind the view or outside it draws nothing. Needs bytes and care: the update and the projection are in bank 7, the cloud code in bank 2 (far calls are not free, per frame and per slot), and the dying ship's velocity should be zero or slow.

## Room

The permanent block of bank 2 (`&A473-&A57F`) is full (`hullFillKeepIY` took the last 8 bytes). The cloud only exists in flight, so `explode.asm` can move to the flight-only part of bank 2 (`&A600-&BFFF`, about 1.1 KB free, reinstalled after every dock, launch and dashboard stash by `fillFetch` like the hull fill module), which frees about 270 bytes of the permanent block for fix B and for other things (`docs/_memory_map_128k.md`). Fix A alone needs only the few bytes: find 10 in the block (the cloud code has a few instructions to shave) or do the move first.

## Steps

1. **Reproduce and measure** (cpcxray, `tools/tests/test_explode128.py` stages a kill: bit 4 of `ix+32` and energy `&FF`): kill a ship in the front view, switch to the rear view after 2 frames (key for the rear view) and count the dots of pen 0 in the picture: today there are about as many as in the front view. Also roll the ship (write `rollVal`/the position or press the roll key) during the cloud and see that the centre stays on the screen.
2. **Fix A**: the view tag, a test (`test_explode128.py`: a cloud shows in the view of the kill only, and again after switching back), the other explosions (the Constrictor, a station, an escape pod) stay as they are, `test_explode128rear.py`.
3. Decide on **fix B** after A: does the cloud need to follow the world? Check in RVM how it looks when you turn while a ship explodes; if it feels wrong, build B with the free bytes of the move.
4. Optional: move `explode.asm` to the flight-only block first (own test: the cloud after a dock and a launch).
5. PR, changelog (`CHANGELOG_128K.md`), `docs/_todo_notes.md` "Particle explosions".

## Questions for you

- Is the view tag (A) enough, or should the cloud also follow the world when you turn (B)?
- In the rear view, should an explosion that happened in front be invisible (A) or shown where it really is, behind you (B: only if it is within the rear view)?

## Status (2026-12-04)

Fix A is built: `ix+10` = `PE_SIG` + the view; `peHold` accepts any view, `peDrawAll` draws a cloud only in the view it started in. Room: `peOff` now follows `peRnd` (falls through), `peAdd` lives in the free room of the disc code (`commonxx.asm`, behind `cdlRange`; 6 of its 12 free bytes left). The permanent block of bank 2 is full again; fix B (or anything else for the clouds) wants `explode.asm` moved to the flight-only block first. Test: `tools/tests/test_explodeview128.py`.
