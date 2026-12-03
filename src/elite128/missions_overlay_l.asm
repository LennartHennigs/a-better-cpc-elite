; Special cargo overlay L: draw the lines the overlay J chose, ask for a number, hand the choice (jobSel) to M.
    INCLUDE "job_defs.inc"
    call jobBegin
    ld hl,txtHead
    call jobText
    xor a
    ld (jobSel),a
jobLine:
    ld a,(jobCnt)
    ld hl,jobSel
    cp (hl)
    jp z,jobFoot
    ld a,(hl)
    inc a
    ld b,2
    call jobNum                         ; the line number
    ld a," "
    call printString
    ld a,(jobSel)
    call jobRecAddr
    inc hl
    inc hl
    ld de,0x3D28
    ld bc,6
    ldir
    call name_planet
    ld hl,strTEMPNAME
    ld b,9
jobName:
    ld a,(hl)
    and a
    jr z,jobPad
    inc hl
    push hl
    push bc
    call printString
    pop bc
    pop hl
    djnz jobName
jobPad:
    ld a," "
    push bc
    call printString
    pop bc
    djnz jobPad
    ld a,(jobSel)
    call jobRecAddr
    ld a,(hl)
    ld b,3
    call jobNum                         ; whole LY
    ld a,(jobSel)
    call jobRecAddr
    ld a,(hl)
    inc hl
    ld e,(hl)
    push de
    call jobReward
    push af                             ; the reward byte
    ld a," "
    call printString
    pop af
    push af
    call jobFee                         ; HL = the cost in tenths of a credit, printed like the other money: 12.0
    ld a,5
    ld (numberOfDigits),a
    scf
    call todo_SomethingwithDigits
    ld a," "
    call printString
    pop af
    call jobFee
    ld d,h
    ld e,l
    add hl,hl
    srl d
    rr e
    add hl,de                           ; the reward: 100 Cr per byte = the cost x 2.5
    ld a,5
    ld (numberOfDigits),a
    scf
    call todo_SomethingwithDigits
    pop de
    ld a,e
    and a
    jr z,jobEol
    ld hl,txtStar
    call jobText
jobEol:
    ld a,0x09
    call printString
    ld hl,jobSel
    inc (hl)
    jp jobLine
jobFoot:
    ld hl,txtFoot
    call jobText
    call mxWaitForKeypress
    sub "1"
    jp c,Inventory
    ld hl,jobCnt
    cp (hl)
    jp nc,Inventory
    ld (jobSel),a
    ld a,"M"
    jp jobOverlay
    INCLUDE "job_text.inc"
    INCLUDE "job_num.inc"
    INCLUDE "job_rec.inc"
    INCLUDE "job_reward.inc"
txtHead:    db "   DEST.   DIST  COST   PAY",0x09,0
txtStar:    db " *",0
txtFoot:    db 0x09,"* ILLEGAL CARGO",0x09,"COST NOW, PAY ON ARRIVAL.",0x09,0x09,"JOB NUMBER?",0
    ASSERT $ <= mxOverlayBase + 0x200
