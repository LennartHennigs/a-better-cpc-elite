; Flight tail of COMMONXX (&9D9E-&9FFF), assembled with -DMISSIONS. The tail holds a vector table at fixed addresses, an id byte and the code of at most one
; mission image. Without a flight flag it is the default image (no mission): every vector points at a stub that does what the hooked stock instruction did.
; With -DFL_C / -DFL_P / -DFL_T the same layout carries that mission's code; tools/build_dsk.py cuts those images out as MFLIGHTC.BIN / MFLIGHTP.BIN / MFLIGHTT.BIN
; (mxFlightBase to mxFlightEnd) and the launch hook below loads the one the state byte asks for.
mxTrCount equ 0x3905                ; Trumble count, 16 bit, kept at 0x7FFF or less (save bytes the stock game never uses; docs/_savegame.md)
mxStateByte equ 0x38FD              ; missionState (see missions_docked.asm): bits 0-1 Constrictor, bits 2-3 Thargoid plans, bits 4-6 hint stage, bit 7 Trumbles
mxMissionByte2 equ 0x38FE            ; first mission: jumps to wait; second mission (after the first is paid): state in bits 0-1, asteroids to go in bits 2-7
mxTypeConstrictor equ 19            ; ship type after the 19 stock ships (0-18)

    IFDEF FL_C
    DEFINE FLID "C"
    DEFINE NO_SPAWNVAR                ; the image is full: no spawn variance routine (mxSpawnVar below)
    DEFINE NO_KILLCOUNT               ; nor the kill count of the status page (23 bytes): a `jp` to the stock rank print instead
    DEFINE HAS_SHIP
    DEFINE HAS_SPAWN
    DEFINE HAS_KILL
    DEFINE HAS_LASER
    ENDIF
    IFDEF FL_P
    DEFINE FLID "P"
    DEFINE HAS_SPAWN
    ENDIF
    IFDEF FL_T
    DEFINE FLID "T"
    DEFINE NO_SPAWNVAR
    DEFINE NO_KILLCOUNT
    DEFINE HAS_SPAWN
    DEFINE HAS_ARRIVE
    DEFINE HAS_SUN
    DEFINE HAS_INV
    DEFINE HAS_DRAW
    ENDIF
    IFDEF FL_S
    DEFINE FLID "S"
    DEFINE HAS_SPAWN
    DEFINE HAS_KILL
    DEFINE HAS_ARRIVE
    ENDIF
    IFDEF FL_R
    DEFINE FLID "R"
    DEFINE HAS_SPAWN
    DEFINE HAS_KILL
    ENDIF
    IFDEF FL_1
    DEFINE FLID "1"
    DEFINE FL_PACK
    ENDIF
    IFDEF FL_2
    DEFINE FLID "2"
    DEFINE FL_PACK
    ENDIF
    IFDEF FL_3
    DEFINE FLID "3"
    DEFINE FL_PACK
    DEFINE NO_PACKCOH                 ; 36 to 40 bytes of room only: the pack members keep their own random places
    ENDIF
    IFDEF FL_4
    DEFINE FLID "4"
    DEFINE FL_PACK
    DEFINE NO_PACKCOH                 ; 36 to 40 bytes of room only: the pack members keep their own random places
    ENDIF
    IFDEF FL_5
    DEFINE FLID "5"
    DEFINE FL_PACK
    ENDIF
    IFDEF FL_6
    DEFINE FLID "6"
    DEFINE FL_PACK
    ENDIF
    IFDEF FL_7
    DEFINE FLID "7"
    DEFINE FL_PACK
    DEFINE NO_PACKCOH                 ; 36 to 40 bytes of room only: the pack members keep their own random places
    ENDIF
    IFDEF FL_PACK
    DEFINE HAS_SHIP
    ENDIF
    IFNDEF FLID
    DEFINE FLID "0"
    ENDIF

mxFlightBase:
    ASSERT mxFlightBase == 0x9D9E             ; the tail starts here: the launch hook, tools/build_dsk.py and the tests rely on it
; Vector table: the hook sites in commonxx.asm call or jump to these fixed addresses (3 bytes each).
mxShipTable:                        ; replaces `ld hl,shipGFXdataTable` in spawnShip: A = ship type (kept), HL = table base
    jp mxShipTableImpl
mxSpawnCheck:                       ; replaces `ld a,(cargoSlaves)` at the start of spawnCommand0 and must end with it
    jp mxSpawnCheckImpl
mxKillHook:                         ; replaces `call getBounty` in todo_killedsomeone (IY = the dead ship's blueprint)
    IFDEF HAS_KILL
    jp mxKillHookImpl
    ELSE
    jp getBounty                    ; an image without the hook jumps straight to the stock routine (no stub)
    ENDIF
mxLaserHook:                        ; replaces `ld (ix+34),a` after `sub c` in applyLaserDamagetoEntity (flags from the sub must survive)
    jp mxLaserHookImpl
mxRecharge:                         ; replaces `call nz,SUB_ram_3693` in RechargeEnergy
    jp mxRechargeImpl
mxArrive:                           ; replaces `ld (tunnelFlag2),a` at the start of setShipvarsAtArrival (A = 1, must be kept)
    jp mxArriveImpl
mxSun:                              ; replaces `ld hl,CockpitTemp` in todoOverheating (A must be kept)
    jp mxSunImpl
mxInvHook:                          ; replaces `call prQuantityofGoodinCargohold` in the Inventory loop (carry of the result must survive)
    IFDEF HAS_INV
    jp mxInvHookImpl
    ELSE
    jp prQuantityofGoodinCargohold
    ENDIF
mxFlightDraw:                       ; replaces the `call transferBuffertoScreen` in Spaceflight (draws into the off-screen bitmap, then jumps there)
    IFDEF HAS_DRAW
    jp mxFlightDrawImpl
    ELSE
    jp transferBuffertoScreen
    ENDIF
mxFlightId:
    ASSERT mxFlightId == 0x9DB9       ; the launch picker in the LARGEAXX stub compares and loads at these addresses (missions_docked_defs.asm)
    db FLID                         ; "0" default, "C", "P": which image is in RAM (the launch picker compares it)

; The launch picker (which image the state asks for) is in the docked stub, missions_docked.asm: launchSequence calls it there, `call 0x17xx` (mxLaunchEntry; it was in this tail until 2026-12-01).
    IF LASER_SIGHTS
laserSightsBlock:                     ; the sights (lasersights.asm, 108 bytes) at the same address in every image: LaserSights jumps to laserSightsNew
    INCLUDE "lasersights.asm"
    ASSERT laserSightsBlock == 0x9DBA
    ENDIF
    IF KILL_COUNT
    IFDEF NO_KILLCOUNT
killCountHook:                        ; the Constrictor and Trumbles images have no room for the count: the status page prints the rank alone, as in the stock game
    jp anotherPrintwithTokeninA       ; the call site is `call killCountHook`, so this returns to it
killCountHookEnd:
    ELSE
    INCLUDE "killcount.asm"           ; shared head: the same address in every image (the hook in commonxx.asm calls it)
    ENDIF
    ASSERT killCountHook == 0x9E26, "the kill count hook must sit at the same address in every flight image (the status code calls it): the shared head changed size"
    ENDIF

; Spawn variance (-DSPAWN_VARIANCE; the 128K build has the same rules in the overlay on bankInit, docs/_ship_spawning.md): spawnShip ends with `jp mxSpawnVar`, after the stock start
; position and the random low bytes. A hostile type (bit 2 of byte +33: Sidewinder, Krait, the pirates, the Asp, the Thargoid and the pack hulls that stand in for them) no longer starts in
; one of the four fixed corners: x_hi and y_hi random 0 to 63, z_hi 32 to 63 (8,000 to 16,000 units), the z sign random, and a ship that would land behind the player inside the rear cone
; (x_hi and y_hi both below z_hi) is put in front: the front 270 degrees remain. Same address in every image (it follows the shared kill count head); the Constrictor and Trumbles images
; are full and keep the stock start (an immediate return). A is 0 on return, like the stock `xor a / ret` this replaces.
    IFDEF SPAWN_VARIANCE
mxSpawnVar:
    IFNDEF NO_SPAWNVAR
    bit 2,(ix+33)
    jr z,mxSpawnVarEnd
    call getRandomNumber                ; preserves BC and HL
    and 0x3F
    ld (ix+1),a
    call getRandomNumber
    and 0x3F
    ld (ix+4),a
    call getRandomNumber
    and 0x1F
    or 0x20
    ld (ix+7),a
    call getRandomNumber
    and 0x80
    ld (ix+8),a
    jr z,mxSpawnVarPlaced               ; in front
    ld a,(ix+1)
    cp (ix+7)
    jr nc,mxSpawnVarPlaced              ; x_hi >= z_hi: outside the rear cone
    ld a,(ix+4)
    cp (ix+7)
    jr nc,mxSpawnVarPlaced
    res 7,(ix+8)                        ; inside the rear cone: in front instead
mxSpawnVarPlaced:
    IFNDEF NO_PACKCOH
; A pack (spawnEscortLoop in commonxx.asm calls spawnShip for each member with BC pushed: C = the ships still to come, this one included) starts on one point like the stock game:
; the first member keeps the place above, the others copy the leader's x, y and z (9 bytes). The caller is told by the return address at the top of the stack; the leader is
; the ship before it while the count goes down by one (mxPackLeft = what the last member left, 0 after a complete pack) and still a live hostile ship (a pack cut short by a
; full slot table leaves a stale leader: its slot may hold anything by now).
    pop hl
    push hl                             ; the return address of spawnShip
    ld de,spawnEscortRet
    or a
    sbc hl,de
    jr nz,mxSpawnVarEnd                 ; not a pack member
    ld hl,2
    add hl,sp
    ld c,(hl)                           ; C of the BC pushed by spawnEscortLoop
    ld hl,mxPackLeft
    ld a,(hl)
    cp c
    ld a,c
    dec a                               ; (carry stays)
    ld (hl),a
    jr c,mxPackLeader                   ; more to come than the last member left: a new pack
    ld iy,(mxPackLead)
    ld a,(iy+34)
    and a
    jr z,mxPackLeader                   ; the leader is gone
    bit 2,(iy+33)
    jr z,mxPackLeader                   ; and its slot holds something else
    push iy
    pop hl
    push ix
    pop de
    ld bc,0x0009
    ldir                                ; x, y, z and their signs
    jr mxSpawnVarEnd
mxPackLeader:
    ld (mxPackLead),ix
    jr mxSpawnVarEnd
mxPackLead: dw 0
mxPackLeft: db 0
    ENDIF
    ENDIF
mxSpawnVarEnd:
    xor a
    ret
    ENDIF

; Defaults for the vectors the image does not use.
    IFNDEF HAS_SHIP
mxShipTableImpl:
    ld hl,shipGFXdataTable
    ret
    ENDIF
    IFNDEF HAS_SPAWN
mxSpawnCheckImpl:
    ld a,(cargoSlaves)
    ret
    ENDIF
    IFNDEF HAS_LASER
mxLaserHookImpl:
    ld (ix+34),a
    ret
    ENDIF

    IFNDEF HAS_ARRIVE
mxArriveImpl:
    ld (tunnelFlag2),a
    ret
    ENDIF
    IFNDEF HAS_SUN
mxSunImpl:
    ld hl,CockpitTemp
    ret
    ENDIF

; Navy energy unit (extraEnergyUnit = &FE, the Thargoid plans reward): it stays fitted after the mission, so this is in every image. One extra recharge step
; for an extra energy unit, and a second one for the Navy unit: 3 steps per call (ordinary unit 2, none 1).
mxRechargeImpl:
    call SUB_ram_3693
    ld a,(extraEnergyUnit)
    cp 0xFE
    ret nz
    jp SUB_ram_3693

    IFDEF FL_C
    INCLUDE "missions_flight_c.asm"
    ENDIF
    IFDEF FL_P
    INCLUDE "missions_flight_p.asm"
    ENDIF
    IFDEF FL_T
    INCLUDE "missions_flight_t.asm"
    ENDIF
    IFDEF FL_S
    INCLUDE "missions_flight_s.asm"
    ENDIF
    IFDEF FL_R
    INCLUDE "missions_flight_r.asm"
    ENDIF
    IFDEF FL_PACK
    INCLUDE "missions_flight_k.asm"
    ENDIF
mxFlightEnd:
    ASSERT mxFlightEnd <= 0x9FFE              ; with SP at &A000 an interrupt pushes at &9FFE-&9FFF (docs/_architecture.md): no image byte may sit there
