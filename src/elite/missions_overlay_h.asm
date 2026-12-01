; Constrictor hint module: shows the hint of the next stage. Loaded at mxOverlayBase by the stub in missions_docked.asm, only at the system of the current stage (mxStageTable),
; so the stage just advances and its text is shown. Split from the Constrictor module C on 2026-12-01 (the overlay slot is as large as the largest overlay).
    dw missionTextTable                ; +0: the stub reads it; the code starts at +2 (mxOverlayBase+2)
mxModuleEntry:
mxHint:
    ld a,(missionState)
    add a,0x10                        ; next stage
    ld (missionState),a
    rrca
    rrca
    rrca
    rrca
    and 0x07                          ; the new stage 1-7 is the string number
    jp mxShowEnd

; Strings (source missions_text_h.txt; regenerate with python3 -I tools/textenc.py --asm src/elite/missions_text_h.txt > src/elite/missions_text_h.asm)
missionTextTable:
    INCLUDE "missions_text_h.asm"
