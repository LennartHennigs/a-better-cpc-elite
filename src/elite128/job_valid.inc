; Special cargo overlays: is a job active (state bytes and check byte)?
jobValid:                               ; carry clear = a job is active
    ld hl,jobState
    ld a,(hl)
    inc hl
    xor (hl)
    inc hl
    xor (hl)
    inc hl
    xor (hl)
    xor 0xA5
    inc hl
    cp (hl)
    scf
    ret nz
    dec hl
    ld a,(hl)
    and 0x7F
    cp 1                                ; carry when the reward byte is 0
    ret

