; Diverged copy of the 64K plans module as it was before 2026-12-01 (plans and stolen ship in one overlay): the 64K tree split the stolen ship into the module S to shrink its overlay slot; 128K has room and keeps the whole module.
; Thargoid plans module. Loaded at mxOverlayBase by the stub in missions_docked.asm.
; State: missionState bits 2-3: 0 not offered, 1 briefed (go to Ceerdi), 2 plans aboard (go to Birera), 3 finished (reward paid).
; Delivering the plans schedules the stolen police ship (bits 4-6: 1 waiting 5-12 jumps (counter mxMissionByte2), 2 ready, 3 hunting at Birera, 4 killed, 5 paid). This module makes the offer (2 -> 3) and pays 4,000 Cr (4 -> 5).
; Needs the Constrictor finished (bits 0-1 = 2), 1280 kill points (killScoreHigh >= 5) and galaxy 3. Systems checked against the CPC name generator
; (docs/_missions.md section 3): Ceerdi galaxy 3 x 215 y 84, Birera galaxy 3 x 63 y 72.
    dw missionTextTable                ; +0: the stub reads it; the code starts at +2 (mxOverlayBase+2)
mxModuleEntry:
    ld a,(missionState)
    ld b,a
    and 0x03
    cp 0x02
    ret nz                            ; the Constrictor hunt must be finished
    ld a,b
    and 0x0C
    jr z,mxPlansBrief
    cp 0x0C
    jr z,mxStolenShip                 ; plans delivered
    ld a,b                            ; stage 1 or 2: the stub loaded this module only at Ceerdi or Birera respectively
    add a,0x04                        ; next stage
    ld (missionState),a
    and 0x0C
    cp 0x0C
    jr z,mxDelivered
    rrca
    rrca                              ; the string number: 2 (the plans)
    jp mxShowEnd
mxDelivered:                          ; the Navy energy unit, one rank step, and the stolen police ship scheduled: it waits 5 to 12 jumps (stage 1), then is offered
    ld a,0xFE
    ld (mxExtraEnergyUnit),a
    ld hl,mxKillScoreHigh
    inc (hl)
    call mxGetRandomNumber
    and 0x07
    add a,0x05
    ld (mxMissionByte2),a            ; jumps to wait (the flight image counts them down)
    ld hl,missionState
    set 4,(hl)                        ; stage 1 (waiting)
    ld a,0x03
    jp mxShowEnd

; Stolen police ship stages (the stub loads this module at stage 2 or 4): 2 ready -> offer, 3 hunting; 4 killed -> reward 4,000 Cr, 5 paid.
mxStolenShip:
    ld a,b
    and 0x70
    cp 0x20
    jr z,mxStolenOffer
    cp 0x40
    ret nz
    ld hl,missionState
    set 4,(hl)                        ; stage 4 -> 5
    ld de,0x0004
    call mxAddDEtoMoney
    ld a,0x05
    jp mxShowEnd
mxStolenOffer:
    ld hl,missionState
    set 4,(hl)                        ; stage 2 -> 3
    ld a,0x04
    jp mxShowEnd

; Offer: Constrictor done, 1280 kill points, galaxy 3.
mxPlansBrief:
    ld a,(mxKillScoreHigh)
    cp 0x05
    ret c
    ld a,(mxCurrentGalaxy)
    cp 0x02
    ret nz
    ld a,b
    or 0x04
    ld (missionState),a
    ld a,0x01
    jp mxShowEnd

; Strings of the mission table (source missions_text_plans.txt; python3 -I tools/textenc.py --asm src/elite/missions_text_plans.txt > src/elite/missions_text_plans.asm)
missionTextTable:
    INCLUDE "missions_text_plans.asm"
