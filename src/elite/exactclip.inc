; Exact line clip for the 64K game (-DEXACT_CLIP): the code of src/elite128/direct_draw.asm (ddClipLine and friends), renamed ec..., hooked into the stock entry and exit (ecPass jumps to todo_drawJumpEntrypoint1).
; A COPY: the 128K tree has the same routines (ecAxis = ddAxis, ecHalf = ddHalf, ...). A change to the clip arithmetic goes into both, then tools/tests/test_lines64.py clip and test_lines128.py.
; It replaces the stock clipper (the outcode logic after the early returns of SUB_ram_7c45 and the clip cases LAB_ram_7d7e to mult_a_c); the variables are in exactclip_data.inc (the old line_lookup_table block); see commonxx.asm.
; Entry (falls through from the early returns of SUB_ram_7c45): the test for a line that is on the view already, then the conversion to signed numbers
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
ecAxes:
    ld hl,ecA                           ; the y words, then the x words
    ld de,ecA + 4
    ld a,63
    call ecAxis
    ret c                               ; nothing of the line is on the view
    ld hl,ecA + 4
    ld de,ecA
    ld a,(Viewdirection)                ; the flight views clip to the 240 pixels of the view, the other screens to the full 256 (x magnitude below &80, as the stock test)
    cp 4
    ld a,119
    jr c,ecXlim
    ld a,127
ecXlim:
    call ecAxis
    ret c
    ld hl,ecIn
    ld b,4
    ld c,0                              ; C collects the sign bits from the top
eccbLoop:
    push hl
    inc hl
    ld e,(hl)
    ld d,0
    ld hl,ecA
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
ecAxis:                                 ; HL -> the two words of one coordinate (the a words), DE -> the two of the other (b), A = the limit: clips the line to -limit..limit in a; carry set when nothing is left
    ld (ecLim),a
    ld (ecAP),hl
    ld (ecBP),de
    call ecHalf                         ; beyond +limit
    ret c
    call ecNeg                          ; the other edge becomes +limit
    call ecHalf
    ret c
ecNeg:                                  ; the two a words change sign (carry clear on return)
    ld hl,(ecAP)
    ld b,2
ecnLoop:
    xor a
    sub (hl)
    ld (hl),a
    inc hl
    ld a,0
    sbc a,(hl)
    ld (hl),a
    inc hl
    djnz ecnLoop
    and a
    ret
ecOver:                                 ; HL = a signed number: carry when it is above the limit
    ld a,(ecLim)
    sub l
    ld a,0
    sbc a,h                             ; the high byte of limit - HL: negative when HL is above
    rla
    ret
ecHalf:                                 ; clips the line to a <= limit: carry set when both ends are beyond it
    ld hl,(ecAP)
    ld e,(hl)
    inc hl
    ld d,(hl)
    inc hl
    ld c,(hl)
    inc hl
    ld b,(hl)                           ; DE = a of end 0, BC = a of end 1
    ex de,hl
    call ecOver
    sbc a,a
    ld d,a                              ; D = &FF when end 0 is beyond
    ld h,b
    ld l,c
    call ecOver
    sbc a,a
    ld e,a                              ; E = &FF when end 1 is beyond
    xor d
    jr nz,echCut
    ld a,e
    add a,1                             ; both beyond: carry; none: no carry
    ret
echCut:
    inc d
    dec d
    jr nz,echGo
    ld hl,(ecAP)                        ; end 1 is the one beyond: make it end 0
    call ecSwap2
    ld hl,(ecBP)
    call ecSwap2
echGo:                                  ; end 0 beyond the edge (E), end 1 on the right side of it (F)
    ld hl,(ecAP)
    ld e,(hl)
    inc hl
    ld d,(hl)
    inc hl
    ld c,(hl)
    inc hl
    ld b,(hl)                           ; DE = Ea, BC = Fa
    ld a,e
    ld hl,ecLim
    sub (hl)
    ld (ecD),a                          ; the excess over the edge, a byte
    ex de,hl
    or a
    sbc hl,bc
    ld (ecDa),hl                        ; the span in a
    ld hl,(ecBP)
    ld e,(hl)
    inc hl
    ld d,(hl)
    inc hl
    ld c,(hl)
    inc hl
    ld b,(hl)                           ; DE = Eb, BC = Fb
    ld h,b
    ld l,c
    or a
    sbc hl,de                           ; the span in b towards F
    ld a,h
    rla
    sbc a,a
    ld (ecDir),a                        ; &FF when b has to decrease
    jr z,echSpan
    xor a
    sub l
    ld l,a
    ld a,0
    sbc a,h
    ld h,a                              ; its size
echSpan:
    ld a,h
    rra
    ld a,l
    rra
    ld h,a
    ld a,0
    rra
    ld l,a                              ; HL = span in b * 128
    ld de,(ecDa)
    push de
    srl d
    rr e
    add hl,de                           ; + half the divisor, to round
    pop de
    ld a,h
    ld c,l
    ld hl,0
    ld b,16
echDiv:                                 ; A:C / DE: the ratio, 9 integer and 7 fraction bits, in A:C
    sla c
    rla
    adc hl,hl
    or a
    sbc hl,de
    jr nc,echBit
    add hl,de
    jr echNext
echBit:
    inc c
echNext:
    djnz echDiv
    ld d,a
    ld e,c                              ; DE = the ratio
    ld a,(ecD)
    ld b,a
    ld hl,0
    xor a
    ld c,8
echMul:                                 ; A:HL = excess * ratio
    add hl,hl
    rla
    sla b
    jr nc,echSkip
    add hl,de
    adc a,0
echSkip:
    dec c
    jr nz,echMul
    ld bc,64
    add hl,bc
    adc a,0                             ; to round
    sla l
    rl h
    rla                                 ; A:H = A:H:L / 128
    ld l,h
    ld h,a                              ; HL = the change of b
    ex de,hl
    ld hl,(ecBP)
    ld c,(hl)
    inc hl
    ld b,(hl)
    dec hl
    ld a,(ecDir)
    and a
    jr z,echAdd
    ld a,c
    sub e
    ld (hl),a
    inc hl
    ld a,b
    sbc a,d
    jr echPut
echAdd:
    ld a,c
    add a,e
    ld (hl),a
    inc hl
    ld a,b
    adc a,d
echPut:
    ld (hl),a
    ld hl,(ecAP)                        ; a becomes the limit
    ld a,(ecLim)
    ld (hl),a
    inc hl
    ld (hl),0
    xor a                               ; carry clear
    ret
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
