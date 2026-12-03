; Special cargo overlay J (entered by the J key of the docked screens, or W on the commander page): choose the job lines (the seed walk of tools/special_cargo_model.py) into the scratch table, then hand over to L. With a job active it hands over to K.
    INCLUDE "job_defs.inc"
    ld a,(dataFromPPI+5)
    bit 5,a
    jp nz,jobIsW                        ; not J: it was W
jobKeyUp:
    call getPPI_Input                   ; wait for the J key to come up, or the screens' key wait takes it
    ld a,(dataFromPPI+5)
    bit 5,a
    jr z,jobKeyUp
    ld c,0x0E                           ; the view number of the job screens: a second J on them does nothing
    call transferDashboardFromScreenToBM
    call jobValid
    ld a,"K"
    jp nc,jobOverlay                     ; a job is active: show it
    ld hl,(PresentPlanetX)               ; the distance routine measures from the chart cursor: park it on the present system
    push hl
    ld a,(mxPresentSystemX)
    ld (PresentPlanetX),a
    ld a,(mxPresentSystemY)
    ld (PresentPlanetY),a
    ld a,(dat_38E1)
    ld hl,mxPresentSystemX
    xor (hl)
    ld hl,mxPresentSystemY
    xor (hl)
    ld hl,legalStatus
    xor (hl)
    ld hl,killScore
    xor (hl)
    ld c,a                              ; C = i
    ld a,(legalStatus)
    inc a
    ld hl,mxCurrentGalaxy
    add a,(hl)
    ld hl,presentTechLevel
    add a,(hl)
    ld (jobJ),a                         ; j
    add a,c
    and 7
    add a,2
    ld (jobN),a                         ; 2 to 9 lines
    ld a,c
    and 15
    ld (jobSkip),a
    xor a
    ld (jobCnt),a
    call todoGenerateGalaxy
    ld d,a                              ; D = 0: 256 systems
jobWalk:
    ld a,(jobSkip)
    and a
    jr z,jobTest
    dec a
    ld (jobSkip),a
    jp jobNext
jobTest:
    ld a,(jobJ)
    and 7
    inc a
    ld (jobSkip),a
    ld a,(jobSeed+3)                    ; x: high byte of seed word 1
    ld b,a
    ld a,(jobSeed+1)                    ; y: high byte of word 0
    push de
    call squared_distance_to_cursor
    call CalculateDistance              ; HL = tenths of a light year
    pop de
    ld a,h
    and a
    jp nz,jobNext
    ld a,l
    cp 245
    jp nc,jobNext                       ; 25 LY or more
    call jobLY
    ld b,a                              ; B = whole LY
    cp 3
    jp c,jobNext
    ld a,(jobSeed+3)                    ; legality from x, the high byte of word 2 and j
    ld hl,jobSeed+5
    xor (hl)
    ld hl,jobJ
    xor (hl)
    ld c,a
    and 3
    ld e,0                              ; E = legality
    jr nz,jobStore                      ; three jobs in four are legal
    ld a,(legalStatus)
    srl a
    add a,5
    cp 61
    jr c,jobTop
    ld a,60
jobTop:
    ld e,a                              ; top = min(60, 5 + status / 2)
    ld a,c
    srl a
    srl a
jobMod:
    cp e
    jr c,jobModDone
    sub e
    jr jobMod
jobModDone:
    inc a
    ld e,a
jobStore:                               ; insert (B, E, seed) behind the lines with the same or a shorter distance
    push de                             ; D = the walk counter
    ld hl,jobNew
    ld (hl),b
    inc hl
    ld (hl),e
    inc hl
    ex de,hl
    ld hl,jobSeed
    ld bc,6
    ldir
    ld a,(jobCnt)
    ld e,a                              ; E = position
jobFind:
    ld a,e
    and a
    jr z,jobPlace
    dec a
    call jobRecAddr
    ld a,(jobNew)
    cp (hl)
    jr nc,jobPlace
    dec e
    jr jobFind
jobPlace:
    push de
    ld a,(jobCnt)
    sub e
    jr z,jobWrite
    ld l,a
    ld h,0
    add hl,hl
    add hl,hl
    add hl,hl
    ld b,h
    ld c,l                              ; BC = bytes to move up
    ld a,(jobCnt)
    call jobRecAddr
    dec hl                              ; last byte of the last record
    push hl
    ld de,8
    add hl,de
    ex de,hl
    pop hl
    lddr
jobWrite:
    pop de
    ld a,e
    call jobRecAddr
    ex de,hl
    ld hl,jobNew
    ld bc,8
    ldir
    ld hl,jobCnt
    inc (hl)
    pop de                              ; the walk counter
jobNext:
    ld a,(jobCnt)
    ld hl,jobN
    cp (hl)
    jr z,jobDone
    push de
    call waggleGalaxy4Times               ; clobbers DE
    pop de
    dec d
    jp nz,jobWalk
jobDone:
    pop hl
    ld (PresentPlanetX),hl
    ld a,"Q"
    jp jobOverlay                       ; the price pass, which hands over to L
jobIsW:                                 ; W on the commander page with a job: the galactic chart, cursor on the destination (as W on the job screen)
    ld a,(mxViewdirection)
    cp 0x0B
    jr nz,jobNoW
    call jobValid
    jr c,jobNoW
jobWUp:
    call getPPI_Input
    ld a,(dataFromPPI+7)
    bit 3,a
    jr z,jobWUp
    ld a,(jobState)
    ld (PresentPlanetX),a
    ld a,(jobState+1)
    ld (PresentPlanetY),a
    ld c,7
    call transferDashboardFromScreenToBM
    sub 4
    call execSelectedKeyFunctions
    jp resetKeybuffers
jobNoW:
    pop hl                              ; the hook's return: carry on with the key handler
    jp jobKeyCont
    INCLUDE "job_rec.inc"
    INCLUDE "job_ly.inc"
    INCLUDE "job_valid.inc"
    ASSERT $ <= mxOverlayBase + 0x200
