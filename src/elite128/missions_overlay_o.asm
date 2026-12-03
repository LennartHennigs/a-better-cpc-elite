; Special cargo overlay O: the job as one line on the commander page (key 9: "Job: <name> <n>t !") and on the Inventory screen (key 0: "Cargo for <planet>     <n>t") while a job is active. Without a job it only gives the rank line its second new line. Entered through jobStatusGate (common2x.asm, docked only), the first new line is done; ends in the caller of killHook.
    INCLUDE "job_defs.inc"
    ld a,(mxViewdirection)
    cp 0x0C
    jr z,jobInv                         ; the Inventory screen (key 0)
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
    call jobTon                         ; the tons
    ld a,(jobState+3)
    add a,a
    jr nc,jobLegalLine
    ld hl,txtStar
    call jobText                        ; an illegal job: " !" (the font draws * as !)
jobLegalLine:
    call placeCursor                    ; the line's end, then the blank line
    jp placeCursor
jobInv:                                 ; Inventory: "Cargo for <planet>     <n>t" as the first item of the list, after the new line the call stood for
    call placeCursor
    call jobValid
    ret c
    ld hl,txtCargoFor
    call jobText
    xor a
    ld (todoSomePrintFlag),a            ; "for" in lowercase
    ld hl,txtFor
    call jobText
    call jobPrintName
    call printFollowingTokenWithSpace
    db 0x16                             ; the column of the prices on the Equip Ship screen
    ld a,(jobState+6)
    ld b,2
    call jobNum
    call jobTon
    jp placeCursor
    INCLUDE "job_text.inc"
    INCLUDE "job_name.inc"
    INCLUDE "job_valid.inc"
    INCLUDE "job_num.inc"
txtJob:     db "JOB: ",0
txtCargoFor: db "CARGO ",0
txtFor:      db "FOR ",0
txtStar:    db " *",0
    ASSERT $ <= mxOverlayBase + 0x200
