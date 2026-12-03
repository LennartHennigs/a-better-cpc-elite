; Special cargo overlay O: one line for the commander page (key 9) while a job is active: "Job: <name>". Without a job it only gives the rank line its second new line. Entered through jobStatusGate (common2x.asm, docked only), the first new line is done; ends in the caller of killHook.
    INCLUDE "job_defs.inc"
    call jobValid
    jp c,placeCursor                    ; no job: the second new line
    ld hl,txtJob
    call jobText
    call jobPrintName
    ld a," "
    call printString
    ld a,(jobState+6)
    ld b,1
    call jobNum
    ld a,"T"
    call printString                    ; the tons
    ld a,(jobState+3)
    add a,a
    jr nc,jobLegalLine
    ld hl,txtStar
    call jobText                        ; an illegal job: " !" (the font draws * as !)
jobLegalLine:
    call placeCursor                    ; the line's end, then the blank line
    jp placeCursor
    INCLUDE "job_text.inc"
    INCLUDE "job_name.inc"
    INCLUDE "job_valid.inc"
    INCLUDE "job_num.inc"
txtJob:     db "JOB: ",0
txtStar:    db " *",0
    ASSERT $ <= mxOverlayBase + 0x200
