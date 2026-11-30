# Direct drawing for the 128K build: proposal, measurements, changes

Branch `direct-draw` (local, not pushed), flag `DIRECT_DRAW` in `src/elite128/config.inc`. Written 2026-11-29. Details of the design: `docs/_128k_speedup.md` "Direct drawing".

## Proposal

Fessor's review of `elite128` found that the page flip was real, but the viewport was still drawn into a linear buffer at `&A000-&BFFF` and copied with `ldi`. The proposal was to draw straight into the screen bank. The plan had phases with gates and predicted:

- about 35 ms saved per frame;
- 4 to 7 KB of freed memory (this claim turned out wrong, see Space);
- two known blockers: the hull fill in bank 6 cannot reach screen bank 1, and the old bank can stay on screen briefly after a flip.

## Time (cpcxray, same scenes, frame time)

| | Before | Now |
|---|---|---|
| Launch scene (planet, sights, stars) | 226.4 ms | **184.8 ms** |
| Cobra straight ahead, `z` = 6 | 331.7 ms | **292 ms**, measured before the frame-routine rewrite, so a few ms better now |
| Copy phase (`ldi` loop plus border) | 54.8 ms | **7.1 ms** (frame and margins only) |

That is about 41 ms per frame, about 22% more frames per second in the launch scene. All figures come from the emulator and one fixed scene each; nothing has been measured on real hardware.

## Space

| | Before | Now |
|---|---|---|
| `&A000-&BFFF` (8 KB) | bitmap, 0 free | not a bitmap any more |
| Permanent free, docked-safe | 0 | **8 bytes** (`&A578-&A57F`; 957 before the exact line clip (474 bytes with its data), the hull fill's edge clip (254 bytes) and the explosion cloud (`explode.asm`, 261 bytes)) |
| Glue (old copy loop, `ClearBitmap` and frame bodies) | 0 free | **about 224 bytes** free (`glueFreeA/B/C`) |
| Flight-only space in bank 2 | none | about 1.25 KB (`&BB05-&BFFF`), must be re-installable |
| Fill tables and module | tables in bank 6 | tables 4.5 KB and module 0.93 KB in bank 2 (flight only), image 0.93 KB in bank 6 |

So the memory gain is about 1.2 KB permanent, far short of the 7 KB first pitched, because the fill and its tables moved into that area.

## What changed

- **Drawing:** clear and frame in the screen bank, no copy to the screen (`direct_draw.asm`). The line plotter, dust, text, discs and Trumbles use screen addresses.
- **Hull fill:** now a stand-alone module for `&B800` in bank 2, installed on demand with its tables (`fillFetch` in bank 6, signature check).
- **Flip latch:** the title, death and tunnel loops wait until the video chip has taken the new screen address; no cost in flight.
- **Review fixes:** one flag (`DIRECT_DRAW`), an assert for `SPAWN_VARIANCE`, layout constants in `direct_draw.inc`, a stronger signature check, dead code freed.
- **Bugs found:** the stock line plotter can draw 1 to 3 lines past the view (TODO on `main`, `docs/_todo_notes.md`; clamped in this branch).
- **Tests and docs:** `tools/tests/test_direct128.py`; docs and `CLAUDE.md` updated.

The regression suite passes 10 of 10 (`run_all.py --emu128`); with the flag off, the four code files are byte-identical to the bitmap build.

## Checks of 2026-11-30

- With `DIRECT_DRAW` off the build is byte-identical to the disk built just before the branch (`COMMONXX`, `COMMON2X`, `LARGEAXX`, `MUSIQUEX`, `INDICATO`: same hashes). By hand; nothing in `check_src128.sh` guards it.
- `tools/tests/test_scenes128.py` and `compare_scenes128.py` ran the same script on both builds. The seven docked screens (main, galactic and local chart, planet data, market, status, inventory) are identical pixel for pixel. In flight the first scene differs only in the Cobra and the dust (60 pixels, the Cobra's turn depends on the frame count); the dashboard matches exactly.
- Chart round trip in flight (key 5, back with key 1, then the hull fill reinstalls its tables over the dashboard stash `&AE00-&BDFF`): the dashboard stays intact in both builds. The flip copies the whole page on return, so nothing reads the stash afterwards.
- The scanner blip moves by one pixel line after a view change, in both builds, in the same order of states: it follows game time, not the drawing. Not a defect.
- Not checkable in cpcxray: docking from flight. `EnterStation` calls `drawDashboard`, which copies from the stash when the byte at `&4000` is not `&0F`; with the fill tables in the stash that would draw garbage. Reaching it needs a stray pixel in column 0 of line 0 at that moment, which the y clamp and the margin restore make very unlikely. Dock for real in RVM (`TODO_128K.md`).

## Planet at the bottom edge (2026-11-30)

Found by the user in RVM: a planet below the view did not rise into it, it appeared suddenly. Cause: the stock screen variant of the disc code ends a scanline run when the row of its right end is outside lines 2-125 (`circlecalcDetailsRightSide`, written for the charts); the bitmap variant allowed the whole buffer. A cap at the bottom of the view starts at line 127, so the run ended at once and nothing was drawn. Fix: `ddRowCheck` allows lines 0-127 in the flight views (view direction below 4), the charts keep 2-125. The whole-line fillers (`ce2func46` and `ce2func53` in `commonxx.asm`) now clamp their line count to the view like the bitmap build did (`ddUpAddr`, `ddClampUp`, `ddClampDown`); without it a disc that reached below line 127 would run into the dashboard. `tools/tests/test_discs128.py` calls the disc routine for 320 placements on both builds: before the fix 52 differed (nothing drawn where the bitmap build drew a cap), now none. The station seen from very close (user report, same day, `Bildschirmfoto 12.18.38`: the view filled with two big areas and a straight edge, the last frame before docking empty) is not reproduced yet: stations spawned at 0x400-0x2800 look the same on both builds; it needs an RVM state.

## Line clip (2026-11-30)

The user saw lines "randomly off" (laser fire from the enemy's gun to the view edge) and a distorted station entry; the bitmap build shows the same line when leaving the station in the rear view, so the cause is the stock clipper `SUB_ram_7c45`. The skoolkit notes call it a tuned, approximate clipper: it lets some lines run a few pixels past the edge. In the bitmap layout the wrap landed on the margin or the next line; in the screen layout a wrap past column 0 or 63 lands 24 lines away. `ddClipLine` clips exactly (see `CHANGELOG_128K.md`); `test_lines128.py` checks 800 drawings against the ideal line (the stock clipper fails about one in five). The user saw the same off-angle line on the bitmap disk when leaving the station in the rear view, so the line is the stock clipper (plan on `main`: `TODO.md`, `docs/_todo_notes.md` "Line plotter overshoot", updated 2026-11-30). The distorted station entry on docking (video 13.27.06: 0:15 the entry sliver, 0:16 empty) is open and is probably stock too; not caused by direct drawing as far as known.

## Hull fill clipping (2026-11-30)

Close to a big hull (the station at docking) `getVertex` clamped every vertex into the view, so the edges of the filled faces bent and the entry slot skewed. A triangle with a clamped vertex is now filled from the true vertices: `ddClipEdge` (`direct_draw.asm` at `DD_CLIPEDGE`) clips each edge to the view rows and columns with the line clip's routines and turns the parts beyond a side into vertical pieces; the module walks the pieces with its own `edge`. Plan, measurements and limits: `docs/_hull_clipping_plan.md`; check: `tools/tests/test_fillclip128.py` (150 random triangles against an exact clip: stock 127 of 133 triangles off, now 0). Triangles inside the view take the old path. The price is time in the frames with a close big hull: the staged station takes 9 to 11% longer a frame (z = &300: 384 to 426 ms; the plan's gate was 5%), see the plan for the figures and the ways to cut it.

## Open

Particle explosions, a real dock (see above), the soak test, and play-testing on RVM and real CPC and CPC+ hardware. Not yet merged to `main`; decide first whether `DIRECT_DRAW` is on in the default build.
