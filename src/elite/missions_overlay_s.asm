; Stolen police ship module (the stub loads it at stage 2 or 4 of missionState bits 4-6, after the plans are delivered): 2 ready -> offer, 3 hunting (a flight matter);
; 4 killed -> reward 4,000 Cr, 5 paid. Split from the plans module P on 2026-12-01 (the overlay slot is as large as the largest overlay).
    dw missionTextTable                ; +0: the stub reads it; the code starts at +2 (mxOverlayBase+2)
mxModuleEntry:
    ld a,(missionState)
    and 0x70
    cp 0x20
    jr z,mxStolenOffer
    cp 0x40
    ret nz
    ld hl,missionState
    set 4,(hl)                        ; stage 4 -> 5
    ld de,0x0004
    call mxAddDEtoMoney
    ld a,0x02                         ; string 2: the reward
    jp mxShowEnd
mxStolenOffer:
    ld hl,missionState
    set 4,(hl)                        ; stage 2 -> 3
    ld a,0x01                         ; string 1: the offer
    jp mxShowEnd

; Strings (source missions_text_s.txt; regenerate with python3 -I tools/textenc.py --asm src/elite/missions_text_s.txt > src/elite/missions_text_s.asm)
missionTextTable:
    INCLUDE "missions_text_s.asm"
