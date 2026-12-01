; Exact line clip for the 64K game (-DEXACT_CLIP): the code of src/elite128/direct_draw.asm (ddClipLine and friends), renamed ec..., hooked into the stock entry and exit (ecPass jumps to todo_drawJumpEntrypoint1).
; It replaces the stock clipper (line_lookup_table, the outcode logic after the early returns of SUB_ram_7c45, the clip cases LAB_ram_7d7e to mult_a_c) in three pieces; see commonxx.asm.
; Piece 2 (the old entry logic, from the push de after the early returns of SUB_ram_7c45): the test for a line that is on the view already, then the conversion to signed numbers
ecEntry:
    ld a,h
    or d
    add a,a
    jr c,ecWork                         ; an x magnitude of &80 or more
    ld a,l
    or e
    and 0xC0
    jr nz,ecWork                        ; a y magnitude of &40 or more
ecPass:
    push de                             ; both ends are on the view: draw as it is (the stock path for two ends on the view)
    push hl
    push bc
    jp todo_drawJumpEntrypoint1
ecWork:
    ld a,l
    ld (ecIn),a                         ; ecIn: magnitude and place in ecA of y1, x1, y2, x2
    ld a,h
    ld (ecIn + 2),a
    ld a,e
    ld (ecIn + 4),a
    ld a,d
    ld (ecIn + 6),a
    ld a,c
    xor 0x0A                            ; a set bit now means plus for all four: y below the centre, x right of it
    ld c,a
    ld hl,ecIn
    ld b,4
eccwLoop:
    ld a,(hl)                           ; magnitude
    inc hl
    ld e,(hl)                           ; place: y1 +0, y2 +2 (the y words), x1 +4, x2 +6 (the x words)
    inc hl
    push hl
    ld d,0
    ld hl,ecA
    add hl,de
    ex de,hl                            ; DE = the word
    ld l,a
    ld h,0
    srl c
    jr c,eccwStore
    xor a
    sub l
    ld l,a
    sbc a,a
    ld h,a                              ; minus: the negative number
eccwStore:
    ld a,l
    ld (de),a
    inc de
    ld a,h
    ld (de),a
    pop hl
    djnz eccwLoop
    jp ecAxes
ecSwap2:                                ; HL -> two words: exchanges them
    ld e,(hl)
    inc hl
    ld d,(hl)
    inc hl
    ld c,(hl)
    ld (hl),e
    inc hl
    ld b,(hl)
    ld (hl),d
    dec hl
    dec hl
    dec hl
    ld (hl),c
    inc hl
    ld (hl),b
    ret
