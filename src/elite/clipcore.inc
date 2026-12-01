; The arithmetic core of the exact line clip, shared by the 128K build (src/elite128/direct_draw.asm) and the 64K game (src/elite/exactclip.inc): ddAxis clips a line to -limit..limit in one
; coordinate (ddHalf one half plane, ddNeg, ddOver, ddSwap2 helpers), then the clip's variables (ddIn: the places of the four signed words, ddA: the words, ddAP .. ddDir: the working bytes).
; One source: a change to the arithmetic is made here and then tested with tools/tests/test_lines128.py and test_lines64.py clip. The entry and exit around it differ per build.
ddAxis:                                 ; HL -> the two words of one coordinate (the a words), DE -> the two of the other (b), A = the limit: clips the line to -limit..limit in a; carry set when nothing is left
    ld (ddLim),a
    ld (ddAP),hl
    ld (ddBP),de
    call ddHalf                         ; beyond +limit
    ret c
    call ddNeg                          ; the other edge becomes +limit
    call ddHalf
    ret c
ddNeg:                                  ; the two a words change sign (carry clear on return)
    ld hl,(ddAP)
    ld b,2
ddnLoop:
    xor a
    sub (hl)
    ld (hl),a
    inc hl
    ld a,0
    sbc a,(hl)
    ld (hl),a
    inc hl
    djnz ddnLoop
    and a
    ret

ddOver:                                 ; HL = a signed number: carry when it is above the limit
    ld a,(ddLim)
    sub l
    ld a,0
    sbc a,h                             ; the high byte of limit - HL: negative when HL is above
    rla
    ret

ddHalf:                                 ; clips the line to a <= limit: carry set when both ends are beyond it
    ld hl,(ddAP)
    ld e,(hl)
    inc hl
    ld d,(hl)
    inc hl
    ld c,(hl)
    inc hl
    ld b,(hl)                           ; DE = a of end 0, BC = a of end 1
    ex de,hl
    call ddOver
    sbc a,a
    ld d,a                              ; D = &FF when end 0 is beyond
    ld h,b
    ld l,c
    call ddOver
    sbc a,a
    ld e,a                              ; E = &FF when end 1 is beyond
    xor d
    jr nz,ddhCut
    ld a,e
    add a,1                             ; both beyond: carry; none: no carry
    ret
ddhCut:
    inc d
    dec d
    jr nz,ddhGo
    ld hl,(ddAP)                        ; end 1 is the one beyond: make it end 0
    call ddSwap2
    ld hl,(ddBP)
    call ddSwap2
ddhGo:                                  ; end 0 beyond the edge (E), end 1 on the right side of it (F)
    ld hl,(ddAP)
    ld e,(hl)
    inc hl
    ld d,(hl)
    inc hl
    ld c,(hl)
    inc hl
    ld b,(hl)                           ; DE = Ea, BC = Fa
    ld a,e
    ld hl,ddLim
    sub (hl)
    ld (ddD),a                          ; the excess over the edge, a byte
    ex de,hl
    or a
    sbc hl,bc
    ld (ddDa),hl                        ; the span in a
    ld hl,(ddBP)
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
    ld (ddDir),a                        ; &FF when b has to decrease
    jr z,ddhSpan
    xor a
    sub l
    ld l,a
    ld a,0
    sbc a,h
    ld h,a                              ; its size
ddhSpan:
    ld a,h
    rra
    ld a,l
    rra
    ld h,a
    ld a,0
    rra
    ld l,a                              ; HL = span in b * 128
    ld de,(ddDa)
    push de
    srl d
    rr e
    add hl,de                           ; + half the divisor, to round
    pop de
    ld a,h
    ld c,l
    ld hl,0
    ld b,16
ddhDiv:                                 ; A:C / DE: the ratio, 9 integer and 7 fraction bits, in A:C
    sla c
    rla
    adc hl,hl
    or a
    sbc hl,de
    jr nc,ddhBit
    add hl,de
    jr ddhNext
ddhBit:
    inc c
ddhNext:
    djnz ddhDiv
    ld d,a
    ld e,c                              ; DE = the ratio
    ld a,(ddD)
    ld b,a
    ld hl,0
    xor a
    ld c,8
ddhMul:                                 ; A:HL = excess * ratio
    add hl,hl
    rla
    sla b
    jr nc,ddhSkip
    add hl,de
    adc a,0
ddhSkip:
    dec c
    jr nz,ddhMul
    ld bc,64
    add hl,bc
    adc a,0                             ; to round
    sla l
    rl h
    rla                                 ; A:H = A:H:L / 128
    ld l,h
    ld h,a                              ; HL = the change of b
    ex de,hl
    ld hl,(ddBP)
    ld c,(hl)
    inc hl
    ld b,(hl)
    dec hl
    ld a,(ddDir)
    and a
    jr z,ddhAdd
    ld a,c
    sub e
    ld (hl),a
    inc hl
    ld a,b
    sbc a,d
    jr ddhPut
ddhAdd:
    ld a,c
    add a,e
    ld (hl),a
    inc hl
    ld a,b
    adc a,d
ddhPut:
    ld (hl),a
    ld hl,(ddAP)                        ; a becomes the limit
    ld a,(ddLim)
    ld (hl),a
    inc hl
    ld (hl),0
    xor a                               ; carry clear
    ret

ddSwap2:                                ; HL -> two words: exchanges them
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

ddIn:       db 0, 0, 0, 4, 0, 2, 0, 6   ; magnitude, place in ddA: y1, x1, y2, x2 (the place bytes are constants)
ddA:        ds 8                        ; y1, y2, x1, x2 as signed words, from the centre
ddAP:       dw 0
ddBP:       dw 0
ddDa:       dw 0
ddLim:      db 0
ddD:        db 0
ddDir:      db 0
