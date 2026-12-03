; Special cargo overlay K: the job screen (destination, distance, jumps left, legal or illegal).
    INCLUDE "job_defs.inc"
    ld hl,(PresentPlanetX)
    push hl
    ld a,(mxPresentSystemX)
    ld (PresentPlanetX),a
    ld a,(mxPresentSystemY)
    ld (PresentPlanetY),a
    call jobBegin
    ld hl,txtTo
    call jobText
    call jobPrintName
jobNameDone:
    ld hl,txtDist
    call jobText
    ld a,(jobState+1)
    ld hl,jobState
    ld b,(hl)
    call squared_distance_to_cursor
    call CalculateDistance
    call jobLY
    ld b,1
    call jobNum
    ld hl,txtLY
    call jobText
    ld a,0x09
    call printString
    ld hl,txtCargo
    call jobText
    ld a,(jobState+6)
    ld b,1
    call jobNum
    ld a,"T"
    call printString
    ld a,0x09
    call printString
    ld a,(jumpCounter)
    ld hl,jobState+2
    sub (hl)
    cp 8
    jr nc,jobNoJumps
    ld b,a
    ld a,8
    sub b
    jr jobJumps
jobNoJumps:
    xor a
jobJumps:
    ld b,1
    call jobNum
    ld hl,txtJumps
    call jobText
    ld a,(jobState+3)
    and 0x80
    ld hl,txtLegal
    jr z,jobKind
    ld hl,txtIllegal
jobKind:
    call jobText
    ld hl,txtHint
    call jobText
    call mxWaitForKeypress
    cp "W"
    jr z,jobChart
    pop hl
    ld (PresentPlanetX),hl
    jp Inventory
jobChart:                               ; W: the galactic chart, with the cursor left on the destination (what key 5 does: view 7 = entry 3 of the key table)
    pop hl
    ld a,(jobState)
    ld (PresentPlanetX),a
    ld a,(jobState+1)
    ld (PresentPlanetY),a
    ld c,7
    call transferDashboardFromScreenToBM
    sub 4
    call execSelectedKeyFunctions
    jp resetKeybuffers

    INCLUDE "job_text.inc"
    INCLUDE "job_name.inc"
    INCLUDE "job_num.inc"
    INCLUDE "job_ly.inc"
txtLY:      db " LY",0
txtCargo:   db "CARGO ",0
txtTo:      db "DELIVER TO ",0
txtDist:    db 0x09,"DISTANCE ",0
txtJumps:   db " JUMPS LEFT",0x09,0x09,0
txtHint:    db 0x09,0x09,"PRESS W FOR THE CHART",0
txtLegal:   db "LEGAL JOB",0
txtIllegal: db "ILLEGAL JOB",0
    ASSERT $ <= mxOverlayBase + 0x200
