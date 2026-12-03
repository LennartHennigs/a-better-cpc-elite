; Special cargo overlays: reward byte from distance and legality, fee from reward byte.
jobReward:                              ; A = whole LY, E = legal (0 = legal) -> A = reward byte (units of 10 Cr, 1 to 127): 1.5 Cr x LY squared, an illegal job x 1.5
    ld c,a
    ld b,a
    ld a,e
    and a
    push af                             ; Z = a legal job
    ld hl,0
    ld e,c
    ld d,0
jobRew0:
    add hl,de
    djnz jobRew0                        ; HL = LY squared
    ld d,h
    ld e,l
    add hl,hl
    add hl,de                           ; x 3
    pop af
    jr z,jobRew1
    ld b,h
    ld c,l
    srl b
    rr c
    add hl,bc                           ; x 1.5
jobRew1:
    ld de,10
    add hl,de
    ld de,20
    ld b,0
jobRew2:
    and a
    sbc hl,de
    jr c,jobRew3
    inc b
    jr jobRew2
jobRew3:
    ld a,b
    cp 128
    ret c
    ld a,127
    ret

jobFee:                                 ; A = reward byte -> HL = fee in tenths of a credit: 40% of the reward (4 Cr per byte)
    ld l,a
    ld h,0
    add hl,hl
    add hl,hl
    add hl,hl
    ld d,h
    ld e,l
    add hl,hl
    add hl,hl
    add hl,de                           ; x 40
    ret
