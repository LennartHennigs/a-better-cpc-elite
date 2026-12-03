; Special cargo overlay N: run at every docking (jobDockHook in commonxx.asm, called first thing in the docked stub). With a job active: at the destination pay the reward
; (reward byte x 10 Cr) and show it; after 8 jumps the job fails and is shown once; both clear the job. No job or time left: returns at once.
    INCLUDE "job_defs.inc"
    call jobValid
    ret c
    ld a,(jobState)
    ld hl,mxPresentSystemX
    cp (hl)
    jr nz,jobAway
    ld a,(jobState+1)
    ld hl,mxPresentSystemY
    cp (hl)
    jr z,jobDeliver
jobAway:
    ld a,(jumpCounter)
    ld hl,jobState+2
    sub (hl)
    cp 8
    ret c                               ; still time
    call jobBegin
    ld hl,txtFailed
    call jobText
    call jobPrintName
    jr jobClear
jobDeliver:
    ld a,(jobState+3)
    and 0x7F
    ld l,a
    ld h,0
    ld d,h
    ld e,a
    add hl,hl
    add hl,hl
    add hl,de
    add hl,hl                           ; reward in Cr (byte x 10)
    push hl
    ld d,h
    ld e,l
    add hl,hl
    add hl,hl
    add hl,de
    add hl,hl                           ; in tenths
    ex de,hl
    ld hl,(creditsLowWord)
    add hl,de
    ld de,10000
    ld bc,(mxCredits)
jobPayLoop:
    and a
    sbc hl,de
    jr c,jobPayDone
    inc bc
    jr jobPayLoop
jobPayDone:
    add hl,de
    ld (creditsLowWord),hl
    ld (mxCredits),bc
    call jobBegin
    ld hl,txtDelivered
    call jobText
    call jobPrintName
    ld hl,txtPay
    call jobText
    ld a,1
    ld (numberOfDigits),a
    pop hl
    and a
    call todo_SomethingwithDigits
    ld hl,txtCr
    call jobText
jobClear:
    ld hl,jobState
    ld de,jobState+1
    ld (hl),0
    ld bc,4
    ldir
    jp mxActionsAtEndOfMessage          ; waits for a key, then back into the docking code
    INCLUDE "job_valid.inc"
    INCLUDE "job_text.inc"
    INCLUDE "job_name.inc"
txtFailed:    db "JOB FAILED: ",0
txtDelivered: db "DELIVERED TO ",0
txtPay:       db 0x09,0x09,"PAYMENT: ",0
txtCr:        db " CR",0
    ASSERT $ <= mxOverlayBase + 0x200
