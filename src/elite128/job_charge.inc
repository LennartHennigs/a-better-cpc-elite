; Special cargo overlays: take tenths of a credit from the cash.
jobCharge:                              ; HL = tenths of a credit to pay; carry = not enough cash (nothing changed)
    ex de,hl
    ld hl,(creditsLowWord)
    and a
    sbc hl,de
    jr nc,jobCharged
    ld bc,(mxCredits)
    ld a,b
    or c
    scf
    ret z
    dec bc
    ld (mxCredits),bc
    ld de,10000
    add hl,de
jobCharged:
    ld (creditsLowWord),hl
    and a
    ret

