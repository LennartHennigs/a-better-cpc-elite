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
    call todoGenerateGalaxy
    ld d,0
jobFindName:
    ld a,(jobState)                     ; x and y are read again each round: the seed twist clobbers DE
    ld hl,0x3D2B
    cp (hl)
    jr nz,jobNotThis
    ld a,(jobState+1)
    ld hl,0x3D29
    cp (hl)
    jr nz,jobNotThis
    call name_planet
    ld hl,strTEMPNAME
    call jobText
    jr jobNameDone
jobNotThis:
    push de
    call waggleGalaxy4Times
    pop de
    dec d
    jr nz,jobFindName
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
    call mxWaitForKeypress
    pop hl
    ld (PresentPlanetX),hl
    jp Inventory

    INCLUDE "job_text.inc"
    INCLUDE "job_num.inc"
    INCLUDE "job_ly.inc"
txtLY:      db " LY",0
txtTo:      db "DELIVER TO ",0
txtDist:    db 0x09,"DISTANCE ",0
txtJumps:   db " JUMPS LEFT",0x09,0x09,0
txtLegal:   db "LEGAL JOB",0
txtIllegal: db "ILLEGAL JOB",0
    ASSERT $ <= mxOverlayBase + 0x200
