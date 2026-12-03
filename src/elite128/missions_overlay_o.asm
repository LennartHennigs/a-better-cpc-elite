; Special cargo overlay O: one line for the commander page (key 9) while a job is active: "Job: <name>, <n> jumps left". Without a job it only gives the rank line its two new lines. Entered by jp from killHook (commonxx.asm); ends in the caller of killHook.
    INCLUDE "job_defs.inc"
    call placeCursor                    ; the first of the two new lines the rank line gets
    call jobValid
    jp c,placeCursor                    ; no job: the second
    ld hl,txtJob
    call jobText
    call jobPrintName
    ld hl,txtLeft
    call jobText
    ld a,(jumpCounter)
    ld hl,jobState+2
    sub (hl)
    cp 8
    jr nc,jobNone
    ld b,a
    ld a,8
    sub b
    jr jobShow
jobNone:
    xor a
jobShow:
    ld b,1
    call jobNum
    ld hl,txtJumps
    call jobText
    call placeCursor                    ; the line's end, then the blank line
    jp placeCursor
    INCLUDE "job_text.inc"
    INCLUDE "job_name.inc"
    INCLUDE "job_num.inc"
    INCLUDE "job_valid.inc"
txtJob:     db "JOB: ",0
txtLeft:    db ", ",0
txtJumps:   db " JUMPS LEFT",0
    ASSERT $ <= mxOverlayBase + 0x200
