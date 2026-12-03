; Special cargo overlays: HL = tenths of a light year -> A = whole LY, rounded.
jobLY:                                  ; HL = tenths of a light year -> A = whole LY, rounded (keeps DE)
    push de
    ld de,5
    add hl,de
    ld b,0
    ld e,10
jobLY1:
    and a
    sbc hl,de
    jr c,jobLY2
    inc b
    jr jobLY1
jobLY2:
    ld a,b
    pop de
    ret

