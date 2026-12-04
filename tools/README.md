# tools/

Helpers for building, checking and analysing the project. Each script has a header docstring with its usage; run Python ones with `python3 -I tools/NAME.py`. The `make` targets call the build ones; the cpcxray tests are in `tools/tests/` (own README).

## Build and disks
| File | Does |
|---|---|
| `check_src.sh [de\|fr]` | assembles `src/elite*` and compares with the original binaries (the byte-exact proof; `make check`) |
| `ay_sound_table.py` | writes `docs/_ay_sound_table.md`: per-frame AY register values for the C64 Elite sounds (from `work/ext_c64`) |
| `special_cargo_model.py` | host model of the special cargo jobs (docs/_special_cargo_plan.md): galaxy walk and names (self-checked against Lave at x=&14, y=&AD), whole-LY distance, menu, reward byte, jump countdown, save check byte; `SYSTEM [STATUS]` prints a menu |
| `build_dsk.py` | assembles a build into a copy of the base disk (`--stock`, `--missions`, `--de`, `--fr`) |
| `build_original.sh`, `build_expanded.sh` | the two `make` disks, written to `build/` |
| `build_cheat.sh`, `build_showship.sh` | tokenise the BASIC programs of `src/cheats/` and build the trainer and viewer disks (in `work/`) |
| `build_readme.md` | template for `build/README.md` |
| `image_map.py` | room left in every resident tail, flight image and docked overlay of the 64K and 128K builds, as Markdown (`--write docs/_image_map.md`) |
| `symfile.py` | `read_sym(path, *wanted)`: a sjasmplus `--sym` file as `{label: address}`; `assemble(src, flags)`: assemble into a temp dir, returns `(labels, raw image)` (used by `build_dsk.py`, `build_dsk128.py`, `cheat128.py`, `check_moved_labels.py`, `relo_numbers.py`, `mk_showship.py`, `mk_viewer128.py`, `hullfill.py`) |
| `dskx.py`, `add_files.py`, `hide_files.py` | list/extract, add, delete and rename (`OLD.EXT>NEW`, header included) files on DSK images, hide files (never write to `disks/`) |
| `loading_label.py` | write "64" or "128" next to the ELITE logo of `PICTURE.BIN` in the CPC ROM font (read from `work/xray/roms/os6128.rom` at build time); `build_expanded.sh` and `build_dsk128.py` call it |
| `cheat_tokenise.py`, `bastok.py` | tokenise CPC BASIC with the CPC's own BASIC (cpcxray), detokenise to text |
| `size_report.py` | bytes used in the free tails against the stock files |
| `rvmstate.py` | read an RVM `.rvmstate` file: registers, the 64 KB RAM image, the ship slots, and `--sna` to convert it to a snapshot cpcxray loads (`--curcfg` for a 128K game state; `docs/_build.md` "RVM state files") |

## 128K build (branch `elite128`; `src/elite128/README.md`)
| File | Does |
|---|---|
| `check_src128.sh` | assembles the four 128K files, builds the fill and title-text modules, fails on a stale cross-file `equ` (`make disk128`) |
| `build_dsk128.py`, `build_show128.sh`, `listing6128.sh` | the 128K disk (`build/elite128.dsk`), the `SHOWSHPS` viewer programs, the readable listing (`make listing6128`) |
| `ship128.py`, `hullfill.py`, `mk_viewer128.py` | filled hulls (stock blueprints or ArcElite), their fill records, the viewer's ship data (it follows the build's hull source: `--source` or `HULLS`); generated files go to `work/elite128/` and `work/viewer128/` |
| `tnk_compare.py` | Elite TNK face colours as a reference for the 128K dither (reads `work/ext_newkind`, copies nothing): per hull the TNK polygons against our triangles; `--emit` prints the `hullfill.TONES` table (already pasted in `hullfill.py`: the build does not need the clone) |
| `mk_spawntable.py` | `src/elite128/spawn_table.inc`: the 27 orientations of the asteroid spawn (`spawnmod.asm`) |
| `gen_equs.py`, `sync_equs.py`, `check_moved_labels.py` | cross-file `equ` lines after any size change (`sync_equs.py --check` exits 1 when stale, no option only reports), raw numbers that still point at a stock address whose label moved |

## Saves and text
| File | Does |
|---|---|
| `saveedit.py`, `savedec.py`, `elitekey.py`, `savekeys.py` | edit and decode commander saves, read the save key from a disk (`saveedit.py --to-key-disk` converts a save between UK, French, German and 128K disks) |
| `cheat128.py` | the 128K build's trainer poke addresses and save key, derived from `src/elite128`; `--check` fails when `src/cheats` is stale (run by `check_src128.sh` and `build_dsk128.py`) |
| `mk_editsave.py`, `mk_listsave.py`, `mk_convsave.py`, `mk_showship.py` | generate `EDITSAVE.ASC`, `LISTSAVE.ASC`, `CONVSAVE.ASC` (UK, French, German and 128K keys), `SHOWSHPS.ASC` and the viewer data |
| `elitetext.py`, `textenc.py`, `textcomp.py`, `sprite_enc.py` | Elite text tokens (decode, encode, measure) and sprite art to bytes |

## Source trees (disassembly)
| File | Does |
|---|---|
| `disasm_stock.py`, `disasm_locale.py` (+ `disasm_german.py`, `disasm_french.py`) | disassemble to sjasmplus source with a round-trip check; **never write into the hand-edited trees**, use a scratch directory |
| `map_locale.py` (+ `map_german.py`, `map_french.py`), `map_labels.py` | carry names from the English tree to German and French; map Fessor's labels |
| `ghidra/` (`ExportDecomp.java`, `ReadOnlyBlocks.java`, `resolve_pools.py`) | Ghidra headless scripts for ArcElite (`scripts/ghidra-arcelite.sh`): decompile every function to C, then `resolve_pools.py` turns the ARM literal-pool names `DAT_x` into the globals they point at (`G_0005a960` = kills) |
| `legend_zesarux.py` | run the unpacked Elite Legend in headless ZEsarUX (`scripts/install-zesarux.sh`), type keys, write `ram.bin` (128 KB), `screen.png` and `state.zsf`; `python3 -I tools/legend_zesarux.py DUMPDIR OUTDIR 2 5` reaches the carrier market |
| `legend_unpack.py` | unpack the Elite Legend 128K TR-DOS disk (third party, `work/legend_trd/`) into `mem48.bin` and `bank0-7.bin` with a tiny interpreter for its LZ unpacker; `python3 -I tools/legend_unpack.py DISK.trd OUTDIR` |
| `relabel.py`, `rename_labels.py`, `z80dis.py`, `lstparse.py` | fold `db` runs into instructions, rename labels in all trees, the Z80 decoder and listing parser |
| `cover128.py`, `cover128_scen.py`, `cover128_report.py`, `cover128_routines.py` | byte coverage of the 128K build in flight (random keys, cpcxray traces per chunk), and the code bytes that never ran, per region (`docs/_cold_code_survey.md`) |
| `deadcode.py`, `dbcode.py`, `db_ranges.py`, `dead_trace.py`, `exec_in_data.py`, `trace_unknowns.py`, `circle_sweep.py` | find dead or hidden code and unknown variables, statically and by running the game |

## Missions and ships
| File | Does |
|---|---|
| `fessor_hull.py`, `fessor_ships.py` | convert Fessor's hulls (RASM) into `missions_hull.asm` and `missions_ships.asm` |
| `hull_dedupe.py` | measure duplicate byte runs across the ship blueprints |

## Other systems and sources
| File | Does |
|---|---|
| `spectrum_map.py`, `spectrum_data_map.py`, `apply_spectrum_names.py`, `gen_spectrum_map_doc.py` | match the CPC code to the ZX Spectrum disassembly and carry names over; regenerate `work/spectrum_map/` and `docs_other/_spectrum_map.md` with `python3 -I tools/spectrum_map.py && ... spectrum_data_map.py && ... gen_spectrum_map_doc.py`. Take only names and addresses from the Spectrum source, write comments in our own words and mark matches `; ZX Spectrum: name (&ADDR)` |
| `clip_model.py` | model of an arithmetic line clip (ratio of the increments in 8.8, limits 119 and 63) checked against the ideal clip on 600 lines: the basis for replacing the approximate Spectrum clipper (`docs/_todo_notes.md`, "Line plotter overshoot") |
| `cdt_direct_decode.py`, `unexepack.py`, `sparkx.py` | tape block decoder, DOS EXEPACK unpacker, SparkFS archive extractor |

Other folders: `bin/` (the locally built RASM, untracked), `rename_maps/` (maps used by `rename_labels.py`), `proto_fill/` (filled-ship prototype), `tests/`.

RASM (`tools/bin/rasm`, only for Fessor's source; gitignored, not in the repo) is built locally: `cc -O2 -DNO_3RD_PARTIES -DNOAPI -o rasm rasm.c -lm -lpthread` (the repo's makefile fails to link). Never run it on `work/build_fessor`'s other `.asm` files: it overwrites `rasmoutput.sym`.
