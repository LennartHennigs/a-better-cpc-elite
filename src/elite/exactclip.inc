; Exact line clip for the 64K game (-DEXACT_CLIP): the entry and exit of the clip of src/elite128/direct_draw.asm (ddClipLine), hooked into the stock line routine: it falls through from the early
; returns of SUB_ram_7c45 and ends in ecPass, which jumps to the stock drawing (todo_drawJumpEntrypoint1). It replaces the stock clipper (the outcode logic after the early returns and the clip cases
; LAB_ram_7d7e to mult_a_c); see commonxx.asm. The arithmetic (ddAxis, ddHalf, ... and the variables) is src/elite/clipcore.inc, one source shared with the 128K build.
ecEntry:
    ld a,h
    or d
    add a,a
    jr c,ecWork                         ; an x magnitude of &80 or more (120-127 passes unclipped in the flight views too: stock behaviour, the frame overdraws those margin columns and test_lines64 leaves them out)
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
    ld (ddIn),a                         ; ddIn: magnitude and place in ddA of y1, x1, y2, x2
    ld a,h
    ld (ddIn + 2),a
    ld a,e
    ld (ddIn + 4),a
    ld a,d
    ld (ddIn + 6),a
    ld a,c
    xor 0x0A                            ; a set bit now means plus for all four: y below the centre, x right of it
    ld c,a
    ld hl,ddIn
    ld b,4
eccwLoop:
    ld a,(hl)                           ; magnitude
    inc hl
    ld e,(hl)                           ; place: y1 +0, y2 +2 (the y words), x1 +4, x2 +6 (the x words)
    inc hl
    push hl
    ld d,0
    ld hl,ddA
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
ecAxes:
    ld hl,ddA                           ; the y words, then the x words
    ld de,ddA + 4
    ld a,63
    call ddAxis
    ret c                               ; nothing of the line is on the view
    ld hl,ddA + 4
    ld de,ddA
    ld a,(Viewdirection)                ; the flight views clip to the 240 pixels of the view, the other screens to the full 256 (x magnitude below &80, as the stock test)
    cp 4
    ld a,119
    jr c,ecXlim
    ld a,127
ecXlim:
    call ddAxis
    ret c
    ld hl,ddIn
    ld b,4
    ld c,0                              ; C collects the sign bits from the top
eccbLoop:
    push hl
    inc hl
    ld e,(hl)
    ld d,0
    ld hl,ddA
    add hl,de
    ld e,(hl)
    inc hl
    ld d,(hl)                           ; DE = the coordinate
    ld a,e
    bit 7,d
    scf
    jr z,eccbAcc                        ; plus (carry set)
    neg                                 ; the magnitude
    and a                               ; minus (carry clear)
eccbAcc:
    rr c
    pop hl
    push af                             ; the magnitude
    inc hl
    inc hl
    djnz eccbLoop
    ld a,c
    rrca
    rrca
    rrca
    rrca
    xor 0x0A                            ; the stock sign bits again
    ld c,a
    pop af
    ld d,a                              ; x2
    pop af
    ld e,a                              ; y2
    pop af
    ld h,a                              ; x1
    pop af
    ld l,a                              ; y1
    jp ecPass
