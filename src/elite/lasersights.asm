; Laser sights (-DENHANCED, LASER_SIGHTS): a sight for each laser type instead of the one cross for all of them. Included at the start of the free zero tail of COMMONXX
; (laserSightsBlock, LASER_SIGHTS_SIZE bytes, zero padded); LaserSights jumps here. Same file in src/elite, src/elite_de and src/elite_fr.
; Drawing: every sight is three lines given for one quadrant (x1, y1, x2, y2 as offsets from the view centre, the form drawLaserLine takes in H, L, D, E) and drawn four times,
; mirrored through the quadrant bits of C (0, 0x05 = y flipped, 0x0A = x flipped, 0x0F = both; the stock code sets the same bits per arm). Pen 0 on the 0x0F background, like the cross.
; No laser in the view (laserTypes = 0): no sight, like the ST. Previews: docs_other/laser_sights/cpc_laser_sights.png.
laserSightsStart:
laserSightsNew:
    ld a,(Viewdirection)
    ld e,a
    ld d,0x00
    ld hl,laserTypes                ; 0 none, 1 pulse, 2 beam, 3 military, 4 mining; one byte per view (front, rear, left, right)
    add hl,de
    ld a,(hl)
    and a
    ret z
    dec a
    ld c,a
    add a,a
    add a,c
    add a,a
    add a,a                         ; 12 bytes per sight (three lines of four bytes)
    ld e,a
    ld hl,lsData                    ; D is still 0
    add hl,de
    call lsLine
    call lsLine                     ; the third line follows by falling through
; One line at (HL): load H, L, D, E from its four bytes, draw it with C = 0x0F, 0x0A, 0x05, 0x00; HL = the next line on return
lsLine:
    ld a,(hl)
    inc hl
    ld c,(hl)
    inc hl
    ld d,(hl)
    inc hl
    ld e,(hl)
    inc hl
    push hl
    ld h,a
    ld l,c
    ld c,0x0F
lsMirror:
    push bc
    push hl
    push de
    call drawLaserLine
    pop de
    pop hl
    pop bc
    ld a,c
    sub 0x05
    ld c,a
    jr nc,lsMirror
    pop hl
    ret
; x1, y1, x2, y2 for one quadrant, three lines per sight
lsData:
    db 8,0,16,0,   0,8,0,16,   0,8,0,16        ; pulse: the stock cross (the third line repeats the second)
    db 0,7,15,7,   0,7,0,11,   15,7,15,4       ; beam: two bars with a tick at the centre and short ends
    db 5,5,13,13,  7,5,15,13,  7,5,15,13       ; military: four double diagonals pointing at the centre (the third line repeats the second)
    db 0,7,15,7,   0,7,0,11,   0,0,0,0         ; mining: the same bars and ticks without the ends, plus a dot in the centre
laserSightsEnd:
    ASSERT laserSightsEnd - laserSightsStart <= LASER_SIGHTS_SIZE, "lasersights.asm does not fit its block"
    IFNDEF MISSIONS
    DS LASER_SIGHTS_SIZE - (laserSightsEnd - laserSightsStart)
    ENDIF                           ; with -DMISSIONS the block is not padded: it sits in the shared head of every flight image (missions_flight.asm)
