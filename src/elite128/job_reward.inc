; Special cargo overlays: reward byte from distance and legality, fee from reward byte.
jobReward:                              ; A = whole LY, E = legal (0 = legal) -> A = reward byte (units of 10 Cr, 5 to 54): 15 Cr per LY, an illegal job x 1.5
    ld l,a
    ld h,0
    ld b,h
    ld c,a
    add hl,hl
    add hl,bc                           ; x 3: half units of 10 Cr
    inc e
    dec e
    jr z,jobRew1
    ld b,h
    ld c,l
    srl b
    rr c
    add hl,bc                           ; x 1.5
jobRew1:
    inc hl
    srl h
    rr l                                ; rounded half
    ld a,l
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
