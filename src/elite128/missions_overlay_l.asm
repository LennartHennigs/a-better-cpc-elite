; Special cargo overlay L: draw the lines overlay J chose (the price table of overlay Q gives cost and tons), ask for a number, hand the choice (jobSel) to M. After an error line of M (jobAsk = 1)
; only the prompt line and the free hold are done again, the list stays (as the Equip Ship screen does it).
    INCLUDE "job_defs.inc"
    ld a,(jobAsk)
    and a
    jp nz,jobPrompt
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
    ld de,jobSeed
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
    ld a," "
    call printString
    ld a,(jobSel)
    call jobTabAddr
    inc hl
    ld a,(hl)
    and 31
    push af                             ; the tons
    inc hl
    ld e,(hl)
    inc hl
    ld d,(hl)
    ex de,hl                            ; HL = the cost in tenths of a credit, printed like the other money: 12.0
    ld a,4
    ld (numberOfDigits),a
    scf
    call todo_SomethingwithDigits
    ld a," "
    call printString
    ld a," "
    call printString
    pop af
    ld b,2
    call jobNum
    call jobTon
    ld a,(jobSel)
    call jobRecAddr
    inc hl
    ld a,(hl)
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
jobPrompt:                              ; the prompt line (row &15) and the free hold at the bottom right (row &16)
    xor a
    ld (jobAsk),a
    call clrLine0x15
    ld a,1
    ld (todoSomePrintFlag),a
    ld hl,txtAsk
    call jobText
    ld hl,0x161B                        ; the free hold at the bottom right: 10t
    ld (mxCharXY),hl
    ld a,(cargoSpaceFree)
    ld b,2
    call jobNum
    call jobTon
    call mxWaitForKeypress
    cp "W"
    jr z,jobWhere
    sub "1"
    jp c,Inventory
    ld hl,jobCnt
    cp (hl)
    jp nc,Inventory
    ld (jobSel),a
    ld a,"M"
    jp jobOverlay
jobWhere:                               ; W: "JOB?", a number, and the galactic chart with the cursor on that job's destination (as W on the job screen, overlay K)
    call clrLine0x15
    ld a,1
    ld (todoSomePrintFlag),a
    ld hl,txtWhich
    call jobText
jobRel:
    ld a,(0x8E10)                       ; pressedKey: wait until the W is let go (the next wait would read it again)
    cp 0xFF
    jr nz,jobRel
    call mxWaitForKeypress
    sub "1"
    jp c,Inventory
    ld hl,jobCnt
    cp (hl)
    jp nc,Inventory
    call jobRecAddr
    inc hl
    inc hl
    inc hl
    ld a,(hl)                           ; y = seed byte 1
    ld (PresentPlanetY),a
    inc hl
    inc hl
    ld a,(hl)                           ; x = seed byte 3
    ld (PresentPlanetX),a
    ld c,7
    call transferDashboardFromScreenToBM
    sub 4
    call execSelectedKeyFunctions
    jp resetKeybuffers
    INCLUDE "job_text.inc"
    INCLUDE "job_num.inc"
    INCLUDE "job_rec.inc"
    INCLUDE "job_tab.inc"
txtHead:    db 0x06,"   DEST.   DIST   FEE HOLD",0x08,0x09,0x09,0
txtStar:    db " *",0
txtFoot:    db 0x09,"           ILLEGAL CARGO - *",0   ; right-aligned: the mark lands in the column of the marks above (27)
txtAsk:     db "JOB NUMBER?",0
txtWhich:   db "JOB?",0
    ASSERT $ <= mxOverlayBase + 0x200
