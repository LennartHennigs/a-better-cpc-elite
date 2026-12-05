; Special cargo overlay M: accept line jobSel: check the hold and the cash (an error line and back to the prompt of L), take the cost and the tons, raise the legal status for an illegal job, store the job, then show it (K).
    INCLUDE "job_defs.inc"
    ld a,(jobSel)
    cp jobSelChart
    jp z,jobWhere                       ; W at the menu (overlay L): "Job?", a number and the chart
    call jobTabAddr
    ld c,(hl)                           ; C = reward byte
    inc hl
    ld a,(hl)
    ld b,a
    and 31
    ld (jobT),a                         ; tons
    ld a,b
    rlca
    rlca
    rlca
    and 7
    ld (jobM),a                         ; jumps the tank needs
    inc hl
    ld e,(hl)
    inc hl
    ld d,(hl)
    ex de,hl                            ; HL = the cost in tenths
    ld a,(jobT)
    ld b,a
    ld a,(cargoSpaceFree)
    cp b
    jr nc,jobSpaceOk
    ld hl,txtNoSpace
    jp jobError
jobSpaceOk:
    ex de,hl
    call tryPayForGood                  ; the stock cash routine: carry = not enough, nothing changed (keeps BC)
    jr nc,jobCashOk
    ld hl,txtNoCash
    jp jobError
jobCashOk:
    ld a,(jobT)
    ld b,a
    ld a,(cargoSpaceFree)
    sub b
    ld (cargoSpaceFree),a                    ; the job's tons are not free any more
    ld a,(jobSel)
    call jobRecAddr
    inc hl
    ld a,(hl)                           ; legality
    and a
    jr z,jobLegalJob
    set 7,c
    ld hl,legalStatus
    add a,(hl)
    jr nc,jobRaise
    ld a,255
jobRaise:
    ld (legalStatus),a
jobLegalJob:
    ld a,(jobSel)
    call jobRecAddr
    inc hl
    inc hl
    inc hl
    ld a,(hl)                           ; y = seed byte 1
    inc hl
    inc hl
    ld b,(hl)                           ; x = seed byte 3
    ld hl,jobState
    ld (hl),b
    inc hl
    ld (hl),a
    xor b
    ld d,a
    inc hl
    ld a,(jumpCounter)
    ld (hl),a
    xor d
    ld d,a
    inc hl
    ld (hl),c
    ld a,c
    xor d
    xor 0xA5
    inc hl
    ld (hl),a
    ld a,(jobM)
    ld (jobJumps),a                   ; the jumps the tank needs: the speed bonus at delivery
    ld a,(jobT)
    ld (jobTons),a                   ; the tons the job holds
    ld a,"K"
    jp jobOverlay
jobWhere:                               ; W: "JOB?", a number, and the galactic chart with the cursor on that job's destination (as W on the job screen, overlay K)
    call clrLine0x15
    ld a,1
    ld (todoSomePrintFlag),a
    ld hl,txtWhich
    call jobText
jobRel:
    ld a,(pressedKey)                   ; wait until the W is let go (the next wait would read it again)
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
jobError:                               ; HL = the message: on the line below the prompt, with the beep and the delay of the trade screens, then the prompt again
    push hl
    call clrLine0x16
    ld hl,0x1600
    ld (mxCharXY),hl
    ld a,1
    ld (todoSomePrintFlag),a
    pop hl
    call jobText
    ld hl,0x161B
    ld (mxCharXY),hl
    ld a,(cargoSpaceFree)
    ld b,2
    call jobNum
    call jobTon                         ; the free hold stays at the bottom right, as the cash does in the trade screens
    call SUB_ram_09c4                   ; the key sound and the delay of the trade screens
    ld a,1
    ld (jobAsk),a
    ld a,"L"
    jp jobOverlay
txtNoSpace: db "NOT ENOUGH SPACE",0
txtWhich:   db "JOB?",0
txtNoCash:  db "NOT ENOUGH CASH",0
    ASSERT $ <= mxOverlayBase + 0x200
