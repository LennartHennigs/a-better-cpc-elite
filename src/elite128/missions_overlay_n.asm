; Special cargo overlay N: run at every docking (jobDockHook in commonxx.asm, called first thing in the docked stub). With a job active: at the destination pay the reward
; (reward byte x 10 Cr, more or less after the jumps used) and show it; after 8 jumps the job fails and is shown once; both clear the job. No job or time left: returns at once.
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
jobDeliver:                             ; pay = reward byte x 10 Cr x q / 4: q = 5 in the fewest jumps the tank needs (m), 4 one jump slower, then 3, 2, 1 (not less)
    ld a,(jumpCounter)
    ld hl,jobState+2
    sub (hl)
    ld hl,jobJumps
    sub (hl)                            ; jumps used minus m
    ld b,5
    jr c,jobQ
    jr z,jobQ
    ld b,a
    ld a,5
    sub b
    jr c,jobQ1
    jr nz,jobQs
jobQ1:
    ld a,1
jobQs:
    ld b,a
jobQ:
    ld a,(jobState+3)
    and 0x7F
    ld e,a
    ld d,0
    ld hl,0
jobQm:
    add hl,de
    djnz jobQm                          ; HL = byte x q
    ld d,h
    ld e,l
    add hl,hl
    add hl,hl
    add hl,hl
    ld b,h
    ld c,l
    add hl,hl
    add hl,bc
    add hl,de                           ; x 25: tenths of a credit
    push hl
    ex de,hl
    call getMoney                       ; the stock cash routine: adds DE tenths, carries 10000 into the thousands once
    ld de,0
    call getMoney                       ; a pay of 20000 tenths or more with a high remainder carries twice
    call jobBegin
    ld hl,txtDelivered
    call jobText
    call jobPrintName
    ld hl,txtPay
    call jobText
    ld a,1
    ld (numberOfDigits),a
    pop hl
    scf
    call todo_SomethingwithDigits
    ld hl,txtCr
    call jobText
jobClear:                               ; the job's tons are free again: free = min(free + tons, hold - the goods aboard) (an escape pod resets the free tons and the goods)
    xor a
    ld b,17
    ld hl,cargoHold
jobGoods:
    add a,(hl)
    inc hl
    djnz jobGoods
    ld c,a                              ; C = the goods in the hold
    ld a,(largeCargoBay)
    and a
    ld a,0x14
    jr z,jobCap
    ld a,0x23
jobCap:
    sub c
    jr nc,jobCapOk
    xor a
jobCapOk:
    ld c,a                              ; C = the most that can be free
    ld a,(jobTons)
    ld hl,cargoSpaceFree
    add a,(hl)
    cp c
    jr c,jobCapStore
    ld a,c
jobCapStore:
    ld (hl),a
    ld hl,jobState
    ld de,jobState+1
    ld (hl),0
    ld bc,6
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
