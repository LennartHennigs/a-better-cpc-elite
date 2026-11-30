# Plan: big hulls close up in the 128K build (clamped vertices, clip, fill)

Written 2026-11-30. Problem: close to a big hull (the station at docking, but any large ship) the picture bends: edges point the wrong way, filled faces become slivers or vanish, the entry slot skews. It is stock behaviour (seen on the stock bitmap 128K build and in the 64K wireframe), not an effect of direct drawing. Background and evidence: `docs/_todo_notes.md` "Line plotter overshoot"; the Elite 3 clipper: `docs/_elite3_novosibirsk.md`.

## What is known

1. **Projection saturates.** `todo_parseVertices` (`common2x.asm`) stores each screen coordinate as an 8-bit magnitude plus sign bits; `div_de_h` returns `&FF` once the quotient reaches 1.0. A vertex beyond about 254 pixels from the centre has a wrong coordinate.
2. **Lines.** `SUB_ram_7c45` (the stock clipper) is approximate and lets lines run past the view. Fixed on this branch for the flight views by `ddClipLine` (arithmetic half-plane clip, 474 bytes, 800 of 800 test lines). The saturated input still gives the wrong angle for far vertices.
3. **Fill.** `getVertex` (`fillbody.inc`) clamps every vertex into the view frame; `cull` (back-face test) and `fillTri` then work on the clamped points. Hypothesis H1: a big face with all three vertices clamped to the same frame edge degenerates, `cull` drops it (area 0 or the wrong sign) and the face is missing or a sliver. Hypothesis H2: a face that is clamped only partly is bent.
4. Space: bank 7 and the flight images are full; bank 2 has 523 bytes free (`&A375-&A57F`); the fill module slot has 59 spare bytes (`DD_FILLSLOT`) and can grow into the bank 6 staging block.
5. Tools: `tools/tests/test_station128.py` (the turning station close up), `test_lines128.py`, `test_discs128.py`, `test_scenes128.py`, `run_all.py --emu128`; the bitmap disk for comparison.

## Phases (each ends with a gate; a failed gate stops the plan)

**Phase 0, measure (no code change).** Count what the fill does per frame for the staged station at several `z`: triangles seen, skipped off view (`gvOff`), culled (`cuBad`), drawn. Gate: if triangles are culled as degenerate or wrongly signed when the hull is close and clamped, H1 holds and Phase 1 is worth building; if not, go to Phase 2.

**Phase 1, cull on true coordinates.** `getVertex` also keeps the centre-relative signed coordinate before the clamp (a 9-bit value from the magnitude and the sign bits); `cull` computes the cross product from these (differences halved when above 255, only the sign matters) instead of the clamped bytes; the fill proper still gets the clamped points. Cost: about 40 to 70 bytes in the fill module (59 spare; the slot may need a few more bytes in bank 6). Gate: the staged station shows its faces where Phase 0 counted wrong culls; `test_fill128`/`run_all --emu128` pass; frame time not worse than 2%.

**Phase 2, a fill that clips.** Only if H2 matters (bent but present faces). The edge walker (`edge`, `mulq`, the column tables) keeps true endpoints: start at the first visible row, advance x by the slope times the skipped rows, clamp the span ends per row to the view. Needs 9-bit x in the walk. Cost estimate 100 to 200 bytes in the module; slot and staging block grow. Gate: faces that cross the frame keep their edge angles (compare with a polygon clipped offline in Python); speed within 5%.

**Phase 3, true coordinates from the projection.** Only if far vertices still bend after Phases 1 and 2. 16-bit screen coordinates (5-byte vertex records), a 16-bit division in `todo_parseVertices`, the edge drawer and `ddClipLine` taking 16-bit magnitudes, the fill reading them. About 200 to 320 bytes and 75 bytes of RAM, mostly in bank 7: it needs the stock clip code (about 550 bytes) deleted first (move `ddClipLine` into its slot). Gate: Phases 0 to 2 leave a visible error in the staged cases and the bytes are found.

**Phase 4, tests and docs.** A picture check for the station and one big ship at three distances against a Python reference (`tools/clip_model.py` extended to polygons), results into `docs/_direct_draw.md`, `docs/_memory_map_128k.md`, `CHANGELOG_128K.md`; then the 64K item (`TODO.md`).

## Results (2026-11-30)

**Phase 0** (stock fill, the staged station, 23 triangles a frame): at z = &600 / &400 / &300 / &220 / &1A0 the fill drew 8.0 / 8.2 / 8.1 / 5.6 / 4.0 and culled 14.0 / 13.8 / 11.2 / 16.4 / 18.0. At z = &300 and closer every triangle drawn had a clamped vertex (6.0, 6.9, 4.6 a frame).

**Phase 1 (cull on the true coordinates): dropped.** Built and measured: 8.0 / 8.2 / 8.6 / 6.9 / 4.6 drawn, i.e. 0.6 to 1.3 triangles a frame more at z = &220 and closer, the pictures equal the stock ones, the module grew from 773 to 925 bytes and the frame took 3 to 4 % longer with the test always on. H1 (degenerate culls) holds only a little. The patch is kept in `work/phase1_truecull.patch` (local). In the random test below the stock cull also loses the same 9 of 142 triangles.

**Phase 2 (a fill that clips): done.** H2 is the main effect. The edge walker stays as it is; a triangle with a clamped vertex (a counter in `getVertex`, `V_CL`) is filled from the true vertices: `trueXY` reads the centre-relative signed coordinates from `VBUF`, `ddClipEdge` (`direct_draw.asm`, permanent, 285 bytes with its data) clips each of the three edges to the view rows (+-62) and columns (+-118) with the line clip's own `ddAxis`/`ddHalf`, and turns the parts beyond a side into vertical pieces on that side; `clipEdge` (module) walks the three pieces with `edge`. The vertex coordinates are the saturated 8-bit ones, exact below 255; at z = &220 and closer almost no vertex is saturated (0 to 2.5 of about 18 a frame), so Phase 3 is not needed there.
Check: `tools/tests/test_fillclip128.py` puts 150 random triangles (vertices from the view to 254 pixels out) through the module and compares every row with the exact clipped triangle: stock build 127 of 133 triangles with more than 2 rows off (10,324 rows), this build 0 of 133 (0 rows). Cost: module 773 to 957 bytes (slot `DD_FILLSLOT` &3C0, the staging block is full), permanent bank 2 free 523 to 238 bytes; triangles without a clamped vertex take the old path, so no time is lost there. Known limits: rows 1-125 only (row 126 is left out when a clipped face reaches it), a face wholly beyond a side leaves a one pixel column on that side, the cull still uses the clamped vertices (9 of 142 test triangles missing).

## Risks and rules

- Every change keeps `check_src128.sh` and `run_all.py --emu128` green; the fill module keeps its signature check and the `ASSERT` on its slot.
- The default 64K build is not touched by any phase (own TODO).
- A phase that costs more than its gate allows is dropped and written up, not forced.
