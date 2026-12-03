; Special cargo overlays: reward byte, cost and jump count of a job from its record (docs/_special_cargo_plan.md, tools/special_cargo_model.py).
; Pay (Cr) = LY x (5 + 2 m) x f / 32, f = 29 + a seed byte / 32 (about +-10%), x 1.5 when illegal; m = (LY + 6) / 7 = the jumps the 7 LY tank needs. Reward byte = pay / 10 rounded (1 to 53).
; Cost = byte x (27 + 3 m) tenths of a credit: 30% of the pay for one jump, 3 points more for each further jump.
jobPriceRec:                            ; HL = a record (LY, legality, 6 seed bytes) -> as jobPrice with the random byte from its seed
    ld c,(hl)
    inc hl
    ld e,(hl)
    inc hl
    inc hl
    inc hl
    ld a,(hl)
    inc hl
    inc hl
    xor (hl)
    ld d,a
    ld a,c
jobPrice:                               ; A = whole LY, E = legality (0 = legal), D = random byte -> A = reward byte, HL = the cost in tenths; jobM = jumps m, jobLeg = legality
    ld c,a
    ld a,e
    ld (jobLeg),a
    ld a,c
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
    add a,5
    ld e,a                              ; E = 5 + 2 m
    ld b,0                              ; BC = LY
    ld hl,0
jobPr:
    add hl,bc
    dec e
    jr nz,jobPr                         ; HL = LY x (5 + 2 m)
    ld b,h
    ld c,l
    ld a,d
    rrca
    rrca
    rrca
    rrca
    rrca
    and 7
    add a,29
    ld e,a                              ; E = f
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
