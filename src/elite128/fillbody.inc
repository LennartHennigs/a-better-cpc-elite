; The triangle fill proper (fhLoop ... PATS), shared by fill.asm (bank 6, the bitmap build) and fillhull.asm (bank 2, DIRECT_DRAW). The includer defines the page and variable
; constants (XLP ... V_S2, VBUF, VIEWDIR, DB_KEY, VIEW_X0 ...). Entry: V_NTRI and V_TRIP set, then fhLoop; ends with `or a / ret` (carry clear: drawn).
fhLoop:
    ld a,(VIEWDIR)                      ; title screens (Viewdirection &94): stop filling as soon as a key is down, so a key press is answered within one triangle
    cp 0x94                             ; instead of after the whole ship (about 250 ms with a close hull)
    jr nz,fhNoKey
    ld a,(DB_KEY)
    inc a
    jr nz,fhDone
fhNoKey:
    ld a,(V_NTRI)
    and a
    jr z,fhDone
    dec a
    ld (V_NTRI),a
    ld hl,(V_TRIP)
    ld a,(hl)
    inc hl
    ld c,(hl)
    inc hl
    ld b,(hl)
    inc hl
    ld d,(hl)                   ; byte 3: pattern << 5 | group
    inc hl
    ld (V_TRIP),hl
    IFDEF FILL_CLIP
    ld (V_N0),a                 ; the vertex numbers (a face with a clamped vertex is filled from the true points)
    ld (V_N1),bc
    ld hl,V_CL
    ld (hl),0
    ENDIF
    push de                     ; D = pattern/group
    ld de,V_X0
    call getVertex              ; vertex A (v0): sets Z=0 / carry when off view
    jr c,fhSkip
    ld a,c
    ld de,V_X1
    call getVertex
    jr c,fhSkip
    ld a,b
    ld de,V_X2
    call getVertex
    jr c,fhSkip
    call cull                   ; carry set = back face or degenerate
    jr c,fhSkip
    pop de
    ld a,d
    rlca
    rlca
    rlca
    and 7                       ; pattern index
    add a,a
    ld e,a
    ld d,0
    ld hl,PATS
    add hl,de
    ld a,(hl)
    ld (V_PATE),a
    inc hl
    ld a,(hl)
    ld (V_PATO),a
    call fillTri
    jr fhLoop
fhSkip:
    pop de
    jr fhLoop
fhDone:
    or a                        ; carry clear: drawn
    ret
fhNone:
    scf
    ret

; A = vertex number, DE = destination (x, y); reads VBUF. Absolute x = 127 -/+ xmag (flag bit 1: left), y = 63 +/- ymag (flag bit 0: below). Carry set if off view.
getVertex:
    push bc
    ld l,a
    ld h,0
    ld c,l
    ld b,h
    add hl,hl
    add hl,bc
    ld bc,VBUF
    add hl,bc
    ld a,(hl)                   ; x magnitude
    inc hl
    ld b,(hl)                   ; y magnitude
    inc hl
    ld c,(hl)                   ; flag
    bit 7,c
    jr nz,gvOff
    bit 1,c
    jr z,gvXr
    ld l,a                      ; left of the centre: 127 - xmag, clamped at 0
    ld a,127
    sub l
    jr nc,gvXok
    xor a
    jr gvXok
gvXr:
    add a,127
    jr nc,gvXok
    ld a,255
gvXok:
    cp VIEW_X0                  ; keep inside the viewport frame (the frame is drawn into the bitmap first, a fill would paint over it)
    jr nc,gvXlo
    ld a,VIEW_X0
    IFDEF FILL_CLIP
    ld (V_CL),a                 ; flag: a vertex was clamped (A is a view limit, never 0)
    ENDIF
gvXlo:
    cp VIEW_X1 + 1
    jr c,gvXhi
    ld a,VIEW_X1
    IFDEF FILL_CLIP
    ld (V_CL),a                 ; flag: a vertex was clamped (A is a view limit, never 0)
    ENDIF
gvXhi:
    ld (de),a
    inc de
    ld a,b
    bit 0,c
    jr z,gvYu
    add a,63                    ; below the centre
    jr nc,gvYok
    ld a,255                    ; magnitude of 193 or more wrapped: do not wrap to the top of the view (the clamp below pulls it in)
    jr gvYok
gvYu:
    ld b,a
    ld a,63
    sub b                       ; above the centre
    jr nc,gvYok
    xor a
gvYok:
    cp VIEW_Y0
    jr nc,gvYlo
    ld a,VIEW_Y0
    IFDEF FILL_CLIP
    ld (V_CL),a                 ; flag: a vertex was clamped (A is a view limit, never 0)
    ENDIF
gvYlo:
    cp VIEW_Y1 + 1
    jr c,gvYhi
    ld a,VIEW_Y1
    IFDEF FILL_CLIP
    ld (V_CL),a                 ; flag: a vertex was clamped (A is a view limit, never 0)
    ENDIF
gvYhi:
    ld (de),a
    dec de                      ; DE back on x (the caller advances by name)
    pop bc
    or a
    ret
gvOff:
    pop bc
    scf
    ret

; Back-face test from the three absolute vertices in V_X0..V_Y2: cross = (x1-x0)*(y2-y0) - (x2-x0)*(y1-y0). Carry set = not front facing (or area 0).
cull:
    ld a,(V_X1)
    ld hl,V_X0
    sub (hl)                    ; dx1
    call absA                   ; A = |dx1|, C = 1 if negative
    ld d,a
    ld e,c
    ld a,(V_Y2)
    ld hl,V_Y0
    sub (hl)                    ; dy2
    call absA
    ld b,a                      ; |dy2|
    ld a,c
    xor e
    ld (V_S1),a                 ; sign of P1 = dx1 * dy2
    ld a,d
    ld c,b
    call mulq                   ; HL = |dx1| * |dy2|
    ld (V_M1),hl
    ld a,(V_X2)
    ld hl,V_X0
    sub (hl)                    ; dx2
    call absA
    ld d,a
    ld e,c
    ld a,(V_Y1)
    ld hl,V_Y0
    sub (hl)                    ; dy1
    call absA
    ld b,a
    ld a,c
    xor e
    ld (V_S2),a                 ; sign of P2 = dx2 * dy1
    ld a,d
    ld c,b
    call mulq
    ld (V_M2),hl                ; |dx2| * |dy1|
    ld a,(V_S1)
    ld hl,V_S2
    xor (hl)
    jr z,cuSame
    ld hl,(V_M1)                ; different signs: |cross| = m1 + m2, the sign is that of P1
    ld de,(V_M2)
    add hl,de
    ld a,h
    or l
    jr z,cuBad
    ld a,(V_S1)
    jr cuTest
cuSame:                         ; same signs: negative P1 and P2: cross = m2 - m1; positive: m1 - m2. Negative cross = borrow XOR (P1 negative)
    ld hl,(V_M1)
    ld de,(V_M2)
    or a
    sbc hl,de
    jr z,cuBad
    ld a,0
    rla                         ; A = borrow
    ld c,a
    ld a,(V_S1)
    xor c
cuTest:
    and 1
    IF VISPOS
    jr nz,cuBad                 ; negative = not front facing
    ELSE
    jr z,cuBad
    ENDIF
    or a
    ret
cuBad:
    scf
    ret

; A = signed difference (carry from the subtraction); returns A = |A|, C = 1 if the difference was negative. Needs the carry of the SUB: x - y borrows when negative.
absA:
    ld c,0
    ret nc
    neg
    ld c,1
    ret

fillTri:
    ld a,(V_Y0)                 ; B = ymin, C = ymax
    ld b,a
    ld c,a
    ld a,(V_Y1)
    cp b
    jr nc,ft1
    ld b,a
ft1:
    cp c
    jr c,ft2
    ld c,a
ft2:
    ld a,(V_Y2)
    cp b
    jr nc,ft3
    ld b,a
ft3:
    cp c
    jr c,ft4
    ld c,a
ft4:
    ld a,b
    ld (V_YMIN),a
    ld (V_Y),a
    ld a,c
    ld (V_YMAX),a
    IFDEF FILL_CLIP
    ld a,(V_CL)
    and a
    jp nz,ftClip
    ENDIF
    ld a,(V_X0)
    ld b,a
    ld a,(V_Y0)
    ld c,a
    ld a,(V_X1)
    ld d,a
    ld a,(V_Y1)
    ld e,a
    call edge
    ld a,(V_X1)
    ld b,a
    ld a,(V_Y1)
    ld c,a
    ld a,(V_X2)
    ld d,a
    ld a,(V_Y2)
    ld e,a
    call edge
    ld a,(V_X2)
    ld b,a
    ld a,(V_Y2)
    ld c,a
    ld a,(V_X0)
    ld d,a
    ld a,(V_Y0)
    ld e,a
    call edge
ftRows:
    ld a,(V_YMIN)
    call spPass
    ld a,(V_YMIN)
    inc a
spPass:                         ; A = first line
    ld hl,V_YMAX
    cp (hl)
    jr c,spPassGo
    ret nz                      ; beyond the last line
spPassGo:
    ld (V_Y),a
    and 1
    ld a,(V_PATE)
    jr z,spPatSet
    ld a,(V_PATO)
spPatSet:
    ld (V_PATC),a
spRow:
    ld a,(V_Y)
    ld e,a
    ld d,XRP
    ld a,(de)
    ld c,a                      ; xr
    ld d,XLP
    ld a,(de)                   ; xl
    cp c
    jr z,spOK
    jp nc,spNext                ; xl > xr: nothing
spOK:
    ld l,a
    ld h,COLP
    ld b,(hl)                   ; byte column of xl
    ld h,LMP
    ld a,(hl)
    ld (V_ML),a                 ; left mask
    ld l,c
    ld h,COLP
    ld a,(hl)
    sub b
    ld d,a                      ; bytes between the first and the last
    ld h,RMP
    ld c,(hl)                   ; right mask
    ld h,ROWHIP                 ; HL = row start in the bitmap
    ld l,e
    ld a,(hl)
    ld h,ROWLOP
    ld l,(hl)
    ld h,a
    ld a,b                      ; + first byte column
    add a,l
    ld l,a
    adc a,h
    sub l
    ld h,a
    ld a,(V_PATC)
    ld b,a
    ld a,d
    and a
    jr nz,spWide
    ld a,(V_ML)                 ; one byte: both masks
    and c
    ld c,a
    ld a,(hl)
    ld e,a
    xor b
    and c
    xor e
    ld (hl),a
    jr spNext
spWide:
    push hl                     ; right byte first
    ld a,l
    add a,d
    ld l,a
    adc a,h
    sub l
    ld h,a
    ld a,(hl)
    ld e,a
    xor b
    and c
    xor e
    ld (hl),a
    pop hl
    ld a,(V_ML)                 ; left byte
    ld c,a
    ld a,(hl)
    ld e,a
    xor b
    and c
    xor e
    ld (hl),a
    dec d                       ; whole bytes in between
    jr z,spNext
    ld a,b
    ld b,d
    inc hl
spMid:
    ld (hl),a
    inc hl
    djnz spMid
spNext:
    ld a,(V_Y)
    add a,2
    ld (V_Y),a
    ld hl,V_YMAX
    cp (hl)
    jp c,spRow
    jp z,spRow
    ret

; HL = A * C, by quarter squares: a*c = sq[a+c] - sq[|a-c|]
mulq:
    ld b,a
    add a,c
    ld l,a
    ld h,SQLP
    jr nc,mq1
    inc h
mq1:
    ld e,(hl)
    inc h
    inc h
    ld d,(hl)                   ; DE = sq[a+c]
    ld a,b
    sub c
    jr nc,mq2
    neg
mq2:
    ld l,a
    ld h,SQLP
    ld a,(hl)
    inc h
    inc h
    ld h,(hl)
    ld l,a                      ; HL = sq[|a-c|]
    ex de,hl
    or a
    sbc hl,de
    ret

; B = xa, C = ya, D = xb, E = yb: write x for every line of the edge into one edge table (down edges into one, up edges into the other)
edge:
    ld a,c
    cp e
    ret z                       ; flat edges add nothing
    jr c,edDown
    ld a,b                      ; going up: swap so that ya < yb
    ld b,d
    ld d,a
    ld a,c
    ld c,e
    ld e,a
    ld a,UPPAGE
    jr edGo
edDown:
    ld a,DOWNPAGE
edGo:
    ld (V_PAGE),a
    ld a,b
    ld (V_XA),a
    ld a,c
    ld (V_YA),a
    ld a,e
    sub c
    ld (V_ROWS),a               ; dy
    ld a,d
    sub b                       ; dx
    ld hl,V_NEG
    ld (hl),0
    jr nc,edPos
    neg
    ld (hl),1
edPos:
    ld (V_DX),a
    IFDEF FILL_CLIP
    jr z,edVert                 ; dx = 0 (the flags are still those of the subtraction): no slope to compute
    ENDIF
    ld a,(V_ROWS)               ; slope = |dx| * (65535 / dy) / 256 = |dx| * Rh + (|dx| * Rl) / 256
    ld l,a
    ld h,RHIP
    ld c,(hl)
    ld a,(V_DX)
    call mulq
    push hl
    ld a,(V_ROWS)
    ld l,a
    ld h,RLOP
    ld c,(hl)
    ld a,(V_DX)
    call mulq
    pop de
    ld a,h
    add a,e
    ld l,a
    ld h,d
    jr nc,edSl1
    inc h
edSl1:
    ld a,(V_NEG)
    and a
    jr z,edSlope
    xor a                       ; HL = -HL
    sub l
    ld l,a
    sbc a,a
    sub h
    ld h,a
edSlope:
    ld b,h                      ; BC = slope
    ld c,l
    ld a,(V_ROWS)               ; lines = dy + 1; entry = EDEND - 4 * lines
    inc a
    ld l,a
    ld h,0
    add hl,hl
    add hl,hl
    ex de,hl
    ld hl,EDEND
    or a
    sbc hl,de
    push hl
    pop iy
    ld a,(V_XA)
    ld h,a                      ; HL = xa + 0.5
    ld l,0x80
    ld a,(V_YA)
    ld e,a
    ld a,(V_PAGE)
    ld d,a
    jp (iy)
    IFDEF FILL_CLIP
edVert:                         ; A = 0: slope 0 (the vertical pieces of the clip)
    ld h,a
    ld l,a
    jr edSlope
    ENDIF

    IFDEF FILL_CLIP
; A triangle with a clamped vertex: its edges come from ddClipEdge (direct_draw.asm) as clipped pieces, the rest of the fill is the same. The edge pieces cover the rows 1-125, so the
; last row (VIEW_Y1) is left out when the triangle reaches it (its table entries would be stale).
ftClip:
    ld a,(V_YMAX)
    cp VIEW_Y1
    jr c,fcY
    ld a,VIEW_Y1 - 1
    ld (V_YMAX),a
fcY:
    ld a,(V_N0)
    ld de,V_T0
    call trueXY
    ld a,(V_N1)
    ld de,V_T1
    call trueXY
    ld a,(V_N2)
    ld de,V_T2
    call trueXY
    ld hl,V_T0
    ld de,V_T1
    call clipEdge
    ld hl,V_T1
    ld de,V_T2
    call clipEdge
    ld hl,V_T2
    ld de,V_T0
    call clipEdge
    jp ftRows

; HL -> point P, DE -> point Q: the three pieces of the clipped edge (in the direction of the edge) go to edge
clipEdge:
    call DD_CLIPEDGE
    ret c
    ld a,3
    ld hl,DD_PIECES
ceLoop:
    push af
    push hl
    ld b,(hl)
    inc hl
    ld c,(hl)
    inc hl
    ld d,(hl)
    inc hl
    ld e,(hl)
    call edge
    pop hl
    ld de,4
    add hl,de
    pop af
    dec a
    jr nz,ceLoop
    ret

; A = vertex number, DE = destination: the centre-relative signed x and y of the vertex as two words (VBUF: x = -xmag when flag bit 1, y = +ymag when flag bit 0).
trueXY:
    ld l,a
    ld h,0
    ld c,l
    ld b,h
    add hl,hl
    add hl,bc
    ld bc,VBUF
    add hl,bc
    ld a,(hl)                   ; x magnitude
    inc hl
    ld b,(hl)                   ; y magnitude
    inc hl
    ld c,(hl)                   ; flag
    ex de,hl
    ld e,a
    ld a,c
    rra
    rra                         ; carry = flag bit 1: left, the x is negative
    call txW
    ld e,b
    ld a,c
    rra
    ccf                         ; carry = not flag bit 0: above, the y is negative
txW:                            ; E = magnitude, carry = negative: the word at (HL), HL + 2
    ld d,0
    jr nc,txS
    xor a
    sub e
    ld e,a
    sbc a,a
    ld d,a
txS:
    ld (hl),e
    inc hl
    ld (hl),d
    inc hl
    ret
    ENDIF

; dither patterns (even line, odd line), Mode 1 pens 0-3: solid pen 1, solid pen 2, solid pen 3, 1/3, 2/3, 1/2 checkers. Tuned by eye later.
PATS:   db 0x0F,0x0F, 0xF0,0xF0, 0xFF,0xFF, 0x5F,0xAF, 0xF5,0xFA, 0x5A,0xA5
