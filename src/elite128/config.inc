; Build configuration of the 128K build: one variant only (enhanced UI, mission hooks, title ship selection, Firebird loader). No -D flags are needed on the
; command line; tools add only the per-image flags -DFL_x (flight image x) and -DOVL_x (docked overlay x). Included first by every source file.
    IFNDEF ENHANCED
    DEFINE ENHANCED
    ENDIF
    IFNDEF MISSIONS
    DEFINE MISSIONS
    ENDIF
    IFNDEF TITLESEL
    DEFINE TITLESEL
    ENDIF
    IFNDEF FIREBIRD
    DEFINE FIREBIRD
    ENDIF
; Hostile ships start at a random distance and direction from the front 270 degrees instead of one of four fixed diagonal corners (spawnVariance in lasersights128.asm and spawnmod.asm, called by
; spawnShip). Remove the define for the original spawn rules. docs/_ship_spawning.md, TODO_128K.md.
    IFNDEF SPAWN_VARIANCE
    DEFINE SPAWN_VARIANCE
    ENDIF
; Now and then a free-floating cargo canister or escape pod instead of an asteroid (spawnRockOrCargo in commonxx.asm: 1 in 16 asteroid spawns, one in eight of those a pod).
; Remove the define for the original spawn rules.
    IFNDEF SPAWN_CARGO
    DEFINE SPAWN_CARGO
    ENDIF
; Ramming a ship hurts it by the ram force and kills it only when its energy is gone (ramHit in commonxx.asm); the player's damage is half the hull size. Moving fuel scoops (the NES rule):
; nothing is scooped at standstill (scoopMoving). Remove a define for the original rule. docs/_collision_plan.md.
    IFNDEF RAM_DAMAGE
    DEFINE RAM_DAMAGE
    ENDIF
    IFNDEF SCOOP_MOVING
    DEFINE SCOOP_MOVING
    ENDIF
; The quantity prompts of the buy and sell screens (overlay B in slot 6 of the overlay block, needs SPECIAL_CARGO for jobOverlay): "Quantity?", cash and free hold on the bottom row, Y buys or sells the most, trade errors under the Q: missions_overlay_b.asm.
; BUY_MAX also carries two things that look unrelated: jobWTest (largeaxx.asm, in the padding of the old prompt routine), which keeps W from loading overlay J on every screen but the commander page,
; and the clear-and-key-up changes of the trade feedback (bgErrFirst, printWithTokens03n07). A build with SPECIAL_CARGO but without BUY_MAX still flickers when W is held.
    IFNDEF BUY_MAX
    DEFINE BUY_MAX
    ENDIF
; The title screen's ship viewer (commonxx.asm titleArrows/titleName, common2x.asm titleSpawn; tools/ship128.py VIEW makes the table):
TITLE_SHIPS equ 29                  ; ships the title screen can show: the stock hulls, the Constrictor and the nine ship pack hulls (tools/ship128.py VIEW)
titleViewTable equ 0x6B00           ; bank 6, with the records of the pack hulls (fill128_packs.bin): per ship 4 bytes: base type, flight image slot, wanted hull type (0xFF: any), distance
titleViewNames equ 0x6B80           ; and 16 bytes per name, zero terminated
; Page flip without the wait for the vertical sync (fill.asm dbfFlip): the flip follows the frame work at once instead of the next vsync, which removes the 6 to 13 ms wait and the 20 ms steps
; of the frame time (docs/_128k_speedup.md item 1). The CRTC latches R12 at the next frame start, but the game writes into the old bank (cockpit copy, the next frame's direct drawing) from
; the flip on: while that bank is still on screen for the last milliseconds of the video frame, the cockpit rows could show a frame early. No glitch seen in RVM (2026-11-21); not tried on a
; real CPC. Comment the three lines out to get the wait back.
    IFNDEF FLIP_NOWAIT
    DEFINE FLIP_NOWAIT
    ENDIF
; The flight view is drawn straight into the draw screen bank (RAM bank 1 or 3 at &4000) instead of the off-screen bitmap at &A000 and the per-frame copy (branch direct-draw,
; direct_draw.asm, fillhull.asm, docs/_128k_speedup.md): the clear, the frame, the line plotter, the characters, the discs, the Trumbles and the hull fill (from RAM bank 2) use screen
; addresses. Comment the three lines out for the bitmap build (every file is then byte-identical to the build before the switch).
    IFNDEF DIRECT_DRAW
    DEFINE DIRECT_DRAW
    ENDIF
; Particle explosions (explode.asm, docs/_todo_notes.md): a killed ship stays for 13 frames as a growing cloud of dots instead of the one frame ring flash. Needs DIRECT_DRAW (the dots are
; written into the screen bank). Remove the define for the ring flash only.
    IFNDEF PARTICLE_EXPLOSION
    DEFINE PARTICLE_EXPLOSION
    ENDIF
    IFDEF PARTICLE_EXPLOSION
    IFNDEF DIRECT_DRAW
    ASSERT 0, "PARTICLE_EXPLOSION needs DIRECT_DRAW: the dots are written into the screen bank"
    ENDIF
    ENDIF
; Needs the spawn variance: the hull fill module's image rides in the block that bankInit copies for the spawn module (tools/build_dsk128.py).
    IFDEF DIRECT_DRAW
    IFNDEF SPAWN_VARIANCE
    ASSERT 0, "DIRECT_DRAW needs SPAWN_VARIANCE: the hull fill module is staged behind the spawn module"
    ENDIF
    ENDIF
; Laser sound (commonxx.asm sfxRegFunc5/sfxFunc5, effect 4, only the laser fire sets it): the C64's pulse laser start values (20 frames, volume 14, period 241 = 259 Hz) and a
; period that grows each frame instead of shrinking, so the pitch no longer rises. Same size as the stock bytes. Constants only: the C64 curve (period 241 to 536, docs/_ay_sound_table.md)
; needs about 13 more bytes. Remove the define for the stock sound.
    IFNDEF LASER_SOUND
    DEFINE LASER_SOUND
    ENDIF
; Special cargo jobs (docs/_special_cargo_plan.md): the buy prompt's M key opens overlay J, which rides in front of INDICATO.BIN in RAM bank 5 (bankInit loads the file at &4000 then).
; Needs LASER_SOUND's glue block (the routines sit in the old copy loop). Remove the define for the original behaviour.
    IFNDEF SPECIAL_CARGO
    DEFINE SPECIAL_CARGO
    ENDIF
