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
    ld b,10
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
    ld b,2
    call jobNum                         ; whole LY
    ld hl,txtLY
    call jobText
    ld a,(jobSel)
    call jobRecAddr
    ld a,(hl)
    inc hl
    ld e,(hl)
    push de
    call jobReward
    call jobFee                         ; HL = the fee in tenths of a credit, printed like the other money: 12.0
    ld a,4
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
txtHead:    db "   DEST.     DIST.  FEE",0x09,0
txtLY:      db " LY",0
txtStar:    db " *",0
txtFoot:    db 0x09,"* ILLEGAL CARGO",0x09,"FEE NOW, PAYMENT ON ARRIVAL.",0x09,0x09,"JOB NUMBER?",0
    ASSERT $ <= mxOverlayBase + 0x200
