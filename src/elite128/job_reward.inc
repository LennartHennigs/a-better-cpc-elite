; Special cargo overlay Q (price pass): reward byte, tons, jumps and cost of a job from its record (docs/_special_cargo_plan.md, tools/special_cargo_model.py price()).
; tons: 2 to 12 (freight, 1 job in 16: 21 to 30) from the record's seed bytes; m = (LY + 6) / 7 = the jumps the 7 LY tank needs.
; Rate in half credits per LY: R2 = 4 + 2m + tons up to 12 tons, above 12 tons 4 + 2m + 12 + 4 x (tons - 12).  Pay (Cr) = ((LY x R2) / 2) x f / 32, f = 29 + a seed byte / 32 (about +-10%), x 1.5 when illegal.
; Reward byte = pay / 10 rounded (1 to 127, the cap is 1270 Cr). Cost = byte x (27 + 3 m) tenths of a credit: 30% of the pay for one jump, 3 points more per further jump.
jobPriceRec:                            ; HL = a record (LY, legality, 6 seed bytes) -> A = reward byte, HL = the cost in tenths; jobM = m, jobT = tons, jobLeg = legality
    ld c,(hl)
    ld a,c
    ld (jobDist),a
    inc hl
    ld a,(hl)
    ld (jobLeg),a
    inc hl
    ld a,(hl)                           ; seed byte 2
    inc hl
    inc hl
    ld d,(hl)                           ; seed byte 4
    inc hl
    xor (hl)                            ; xor seed byte 5
    ld b,a                              ; B = tons seed
    inc hl
    ld a,d
    xor (hl)                            ; seed byte 4 xor seed byte 6
    rrca
    rrca
    rrca
    rrca
    rrca
    and 7
    add a,29
    ld (jobF),a                         ; f
    inc hl
    ld e,(hl)                           ; seed byte 7
    dec hl
    dec hl
    dec hl
    dec hl
    ld a,(hl)                           ; seed byte 3
    xor e
    ld e,a                              ; E = freight seed
    ld a,b
    and 15
    jr z,jobFreight
    ld a,b
    rrca
    rrca
    rrca
    rrca
    and 15
jobMod11:
    cp 11
    jr c,jobTn
    sub 11
    jr jobMod11
jobTn:
    add a,2
    jr jobTset
jobFreight:
    ld a,e
jobMod10:
    cp 10
    jr c,jobTf
    sub 10
    jr jobMod10
jobTf:
    add a,21
jobTset:
    ld (jobT),a
    ld a,(jobDist)
    add a,6
    ld b,0
jobPm:
    sub 7
    jr c,jobPd
    inc b
    jr jobPm
jobPd:
    ld a,b
    ld (jobM),a
    add a,a
    add a,4
    ld l,a
    ld h,0                              ; HL = 4 + 2m
    ld a,(jobT)
    cp 13
    jr c,jobSmall
    sub 12
    add a,a
    add a,a
    ld e,a
    ld d,0
    add hl,de                           ; + 4 x (tons - 12)
    ld a,12
jobSmall:
    ld e,a
    ld d,0
    add hl,de                           ; HL = R2
    ld b,h
    ld c,l
    ld a,(jobDist)
    ld e,a
    ld hl,0
jobPr:
    add hl,bc
    dec e
    jr nz,jobPr                         ; HL = LY x R2
    srl h
    rr l
    ld b,h
    ld c,l
    ld a,(jobF)
    ld e,a
    ld hl,0
jobPf:
    add hl,bc
    dec e
    jr nz,jobPf
    ld b,5
jobPs:
    srl h
    rr l
    djnz jobPs                          ; HL = the pay in Cr
    ld a,(jobLeg)
    and a
    jr z,jobPl
    ld b,h
    ld c,l
    srl b
    rr c
    add hl,bc                           ; illegal: x 1.5
jobPl:
    ld de,5
    add hl,de
    ld de,10
    ld b,0
jobPb:
    and a
    sbc hl,de
    jr c,jobPc
    inc b
    jr jobPb
jobPc:
    ld a,b
    cp 128
    jr c,jobPcap
    ld a,127
jobPcap:
    ld b,a
    push bc                             ; B = the reward byte
    ld a,(jobM)
    ld e,a
    add a,a
    add a,e
    add a,27
    ld c,a
    ld d,b                              ; D = the reward byte, the counter
    ld b,0                              ; BC = 27 + 3 m
    ld hl,0
jobPk:
    add hl,bc
    dec d
    jr nz,jobPk                         ; HL = the cost in tenths
    pop de
    ld a,d
    ret
