; Special cargo overlays: reward byte from distance and legality, fee from reward byte.
jobReward:                              ; A = whole LY, E = legality (0 = legal) -> A = reward byte (units of 5 Cr)
    ld l,a
    ld h,0
    add hl,hl
    add hl,hl
    add hl,hl
    add hl,hl                           ; 16 Cr per LY
    inc e
    dec e
    jr z,jobRew1
    ld b,h
    ld c,l
    srl b
    rr c
    add hl,bc                           ; illegal: x 1.5
jobRew1:
    inc hl
    inc hl
    ld b,0
    ld de,5
jobRew2:
    and a
    sbc hl,de
    jr c,jobRew3
    inc b
    jr jobRew2
jobRew3:
    ld a,b
    ret

jobFee:                                 ; A = reward byte -> A = fee in Cr: reward / 8, rounded up
    ld l,a
    ld h,0
    ld d,h
    ld e,a
    add hl,hl
    add hl,hl
    add hl,de
    ld de,7
    add hl,de
    srl h
    rr l
    srl h
    rr l
    srl h
    rr l
    ld a,l
    ret

