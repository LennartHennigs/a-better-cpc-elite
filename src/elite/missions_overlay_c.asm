; Constrictor module: offer and reward (the hints are the module H, missions_overlay_h.asm: split off 2026-12-01 to shrink the overlay slot). Loaded at mxOverlayBase by the stub in missions_docked.asm.
    dw missionTextTable                ; +0: the stub reads it; the code starts at +2 (mxOverlayBase+2)
mxModuleEntry:
    ld a,(missionState)
    and 0x03
    jr z,mxBriefing                   ; 0: not offered yet
                                      ; 3: killed, collect the reward (the stub loads this module for 0 and 3 only; 1 hunting is the module H, 2 finished loads nothing)
; Reward: 5,000 Cr and one rank step, like the stock rewards (inc killScoreHigh).
mxDebrief:
    ld a,(missionState)
    and 0x8C
    or 0x02                           ; finished, stage cleared
    ld (missionState),a
    ld hl,mxKillScoreHigh
    inc (hl)
    ld de,0x0005
    call mxAddDEtoMoney
    ld a,0x05                         ; string 5
    jp mxShowEnd
; Offer (the stub has checked 256 kill points and galaxy 1 or 2). Galaxy 2 skips the first two hints and starts at Cearso (stage 2).
mxBriefing:
    ld a,(mxCurrentGalaxy)
    ld c,a
    rrca
    rrca
    rrca                              ; galaxy 1: stage 0, galaxy 2: stage 2 (0x20)
    ld b,a
    ld a,(missionState)
    and 0x8C                          ; keep the Plans and Trumbles bits
    or b
    inc a                             ; hunting (bit 0 was clear)
    ld (missionState),a
    ld a,0x02
    add a,c                           ; middle part: string 2 (galaxy 1) or 3 (galaxy 2)
    push af
    ld a,0x01                         ; head, then the middle, then the common tail (string 4), all in one box
    ld de,mxColorsMessage
    ld hl,0x0200
    call missionShow
    pop af
    call missionPrint
    ld a,0x04
    call missionPrint
    jp mxActionsAtEndOfMessage

; Strings (source missions_text.txt; regenerate with python3 -I tools/textenc.py --asm src/elite/missions_text.txt > src/elite/missions_text.asm)
missionTextTable:
    INCLUDE "missions_text.asm"
