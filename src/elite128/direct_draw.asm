; DIRECT_DRAW (docs/_128k_speedup.md): the flight view is drawn straight into the draw screen bank (bank 1 or 3 at &4000, the CPU's draw configuration C1/C3)
; instead of the linear off-screen bitmap at &A000 and the per-frame copy transferBuffertoScreen.
;
; Included by commonxx.asm behind `IFDEF DIRECT_DRAW`, at &A000 (the file grows by this code; &A000-&A3FF is free in flight once the bitmap is gone, and free when docked: the
; docked discStack starts at &A400 and the parked block at &A600). Bank 2 is mapped in every configuration, so the routines here are callable from bank 7 (common2x) and from the
; glue. The old code stays in place (jumped over), so every label of commonxx.asm keeps its address and the cross-file equ lines stay valid.
;
; Screen layout of the view (CPC Mode 1, the game's 64-byte character rows): pixel line y (0-127), byte column x (0-63) is at
;   &4000 + (y & 7) * &800 + (y >> 3) * &40 + x      =  H: &40 + ((y & 7) << 3) + (y >> 5),  L: ((y & &18) << 3) + x
; The buffer was &A000 + y * &40 + x, so only the row part differs; the byte columns are the same (columns 2-61 are the view, 0-1 and 62-63 the margin).
    ASSERT $ == DD_SCRROW

; HL = start address of pixel line A (0-127), byte column 0. Clobbers A, F. Same value the circle code's getByteAdrinScrMem builds.
scrRowAddr:                             ; y < 128: rotating left by 3 gives (y << 3) | (y >> 5), whose bits 5-3 and 1-0 are (y & 7) << 3 and y >> 5
    ld l,a
    rlca
    rlca
    rlca
    and 0x3B
    or 0x40
    ld h,a
    ld a,l
    and 0x18                            ; L = (y & &18) << 3 (bits 4,3 to bits 7,6)
    rlca
    rlca
    rlca
    ld l,a
    ret
    ASSERT $ == DD_YSTEP, "plotYStep must follow scrRowAddr at DD_YSTEP (direct_draw.inc)"

; The line plotter's y step (common2x.asm: dvscrgetnextline, dh1/dh2/dh3nextPixelline call it): HL = the address of the pixel just drawn; moves it one pixel line down or up. manipulate_drawroutine1/2
; patch the three marked opcodes (add <-> sub, inc h <-> dec h), as they patched the stock step. Pixel line y is at H = &40 + ((y & 7) << 3) + (y >> 5), L = ((y & &18) << 3) + column: one line
; is +-8 on H; the step crosses into the next character row when that leaves the block (bit 6 of H clears: H + 8 reaches &80.., H - 8 falls to &38..), where H goes back by one block (set 6, res 7) and
; L moves one 64-byte row (the carry of that goes into H, as the stock step did).
; The clamp below and the margin restore in drawViewportFrameDirect guard against lines that run past the view, which the stock line routine does (docs/_todo_notes.md, "Line plotter overshoot").
; In the flight views ddClipLine (below) now clips every line exactly, so they only matter for the other views; keep them.
plotYStep:
    ld a,h
pysAdd8:
    add a,8
    ld h,a
    bit 6,h
    ret nz
    bit 7,h                             ; the step leaves the character row: H = &80-&83 (down) or &38-&3B (up)
    jr nz,pysDown
    ld a,h                              ; up from line 0 (y >> 5 = 0 and row 0): stay. The stock line routine overshoots the view by a pixel; in the linear buffer that went into the
    and 3                               ; free tail below &A000, here line -1 would be the end of the screen page's gap, which holds the circle code
    jr nz,pysGo
    ld a,l
    and 0xC0
    jr nz,pysGo
    ld a,h
    add a,8
    ld h,a
    ret
pysDown:
    ld a,h                              ; down from line 127 (y >> 5 = 3 and row 15): stay (line 128 would be the first line of the dashboard)
    and 3
    cp 3
    jr nz,pysGo
    ld a,l
    and 0xC0
    cp 0xC0
    jr nz,pysGo
    ld a,h
    sub 8
    ld h,a
    ret
pysGo:
    set 6,h                             ; one block back (H = &40 + (y & 7) * 8 + (y >> 5)), the character row below or above: L +- &40, the carry into H as the stock step did
    res 7,h
    ld a,l
pysAdd40:
    add a,0x40
    ld l,a
    ret nc
pysInc:
    inc h
    ret
    ASSERT pysAdd8 == DD_YSADD8 && pysAdd40 == DD_YSADD40 && pysInc == DD_YSINC, "the patch addresses in direct_draw.inc do not match plotYStep"

; HL = the address of a pixel one line further down (the plotter's step without the patching): used by the Trumble sprites.
    ASSERT $ == DD_LINEDOWN, "scrLineDown must follow plotYStep at DD_LINEDOWN (direct_draw.inc)"
scrLineDown:
    ld a,h
    add a,8
    ld h,a
    bit 6,h
    ret nz
    set 6,h
    res 7,h
    ld a,l
    add a,0x40
    ld l,a
    ret nc
    inc h
    ret

; The planet, the sun and the range circle are drawn with the screen variants of the disc code (the flag the charts use), clipped to the view: from line 0 (cutoff 0) down to line 127 (the stop
; value &10 is line 128). SUB_ram_e74c (the explosion) uses the same two values.
directCircleSetup:
    ld a,1
    ld (CirclewheretoDrawFlag),a
    xor a
    ld (circleCutoffFromTop),a
    ld a,0x10
    ld (todoCircleParHeight),a
    ret


; Replaces ClearBitmap (the 0x0F background): rows of 62 bytes (columns 2-61) of the 128 view lines, 29 pushes and one direct word per line. The margin columns are never touched.
; An interrupt pushes its return address at SP-2, so SP must never rest at a place whose lower neighbour is not rewritten: mid-line that is the rest of the line, and for the last
; word SP is moved to a scratch slot (clsSafe) before the line's first two bytes are written directly.
clearViewDirect:
    push af                             ; ClearBitmap only changed B and DE: callers may keep anything else (the alternate set included) across it
    push bc
    push hl
    push ix
    exx
    push bc
    push de
    push hl
    exx
    call dbWaitLatch                    ; the draw bank may still be on show (title, death and tunnel loops clear right after a flip)
    ld (clsSP),sp
    ld hl,0x4002                        ; line 0, column 2
    ld ix,0x403E                        ; line 0, column 62 (the SP start of the pushes)
    ld bc,0x0040
    ld e,8                              ; blocks of 16 lines (1 KB each, 2 KB apart)
    exx
    ld de,0x0F0F                        ; the fill word, in the alternate set
    exx
cvBlock:
    ld d,16
cvRow:
    exx
    ld sp,ix
    DUP 29
    push de
    EDUP
    ld sp,clsSafe + 2                   ; an interrupt now pushes into the scratch slot
    exx
    ld (hl),0x0F                        ; columns 2, 3
    inc l
    ld (hl),0x0F
    dec l
    add hl,bc
    add ix,bc
    dec d
    jr nz,cvRow
    ld bc,0x0400                        ; the next block starts 2 KB after the previous one: the rows have advanced by 1 KB already
    add hl,bc
    add ix,bc
    ld bc,0x0040
    dec e
    jr nz,cvBlock
    ld sp,(clsSP)
    exx
    pop hl
    pop de
    pop bc
    exx
    pop ix
    pop hl
    pop bc
    pop af
    ret
clsSafe:
    dw 0

; Replaces drawViewportFrame: the top and bottom lines (columns 2-61 = &FF) and the left and right edge pixels of every line.
drawViewportFrameDirect:
; Per line (HL at column 2): the left edge pixel (&88) and the margin columns 0 and 1, the right edge pixel (&11) and the margin columns 62 and 63, all through HL, about 144 T-states.
; The margin restore is the second stopgap for the line overshoot (see plotYStep).
    ld hl,0x4002
    ld bc,0x0003                        ; from column 63 to column 2 of the next line
    ld e,8
dvfBlock:
    ld d,16
dvfRow:
    ld a,(hl)
    or 0x88                             ; left edge
    ld (hl),a
    dec l
    dec l
    ld (hl),0x0F                        ; columns 0, 1 back to the background (lines may run into the margin, the old copy to the screen cropped it)
    inc l
    ld (hl),0x0F
    ld a,l
    add a,60                            ; column 61
    ld l,a
    ld a,(hl)
    or 0x11                             ; right edge
    ld (hl),a
    inc l
    ld (hl),0x0F                        ; columns 62, 63
    inc l
    ld (hl),0x0F
    add hl,bc                           ; column 2 of the next line
    dec d
    jr nz,dvfRow
    ld bc,0x0400                        ; the next block starts 2 KB after the previous one: the lines have advanced by 1 KB already
    add hl,bc
    ld bc,0x0003
    dec e
    jr nz,dvfBlock
    ld hl,0x4002                        ; line 0
    ld de,0x4003
    ld bc,0x003B
    ld (hl),0xFF
    ldir
    ld hl,0x7BC2                        ; line 127 (block 7, row 15)
    ld de,0x7BC3
    ld bc,0x003B
    ld (hl),0xFF
    ldir
    ret

; The end of transferBuffertoScreen: the picture is on the screen already, so only the flip follows (pop af is done by dbFlipTail).
transferDirectTail:
    pop hl
    pop de
    pop bc
    jp dbFlipTail

; The end of hullDraw (commonxx.asm) with the hull fill in bank 2: fillHullEntry (bank 6) has fetched the record (carry set: there is none, draw the wireframe) and installed the tables and the
; module when they were missing (fillFetch); the fill itself runs at DD_FILLMOD.
hullDrawTail:
    jp nc,DD_FILLMOD
    jp todo_parseEdges

; The disc fillers (ce2func46.. upwards, ce2func53.. downwards: commonxx.asm) run B lines from the line in A and stopped at the bitmap's edge; in the screen layout a disc that reaches
; past line 127 went on into the dashboard and the gap below it, where the squares table, the circle code and variables live (the planet vanished, the station fill went wrong, the game reset).
; They now clamp the count to the view, 0-127, as the bitmap clamps did. HL (the line's address), DE and C are the fillers' own; the pushed copy of BC is restored at their end.
ddUpAddr:                               ; B = first line (the fill goes up from it); returns HL = its address as cirGetScrAddr; a start below line 127 is moved to 127 and the lines skipped counted
    ld a,b
    cp 128
    jr c,dduFirst
    sub 127
    ld b,127
    jr dduSet
dduFirst:
    xor a
dduSet:
    ld (ddSkip),a
    ld a,b
    ld (ddLine),a
    jp cirGetScrAddr
ddClampUp:                              ; B = lines wanted; leaves B = lines inside the view (at most line + 1 going up, less the skipped ones); none: on to ce2func49
    ld a,(ddSkip)
    ld e,a
    ld a,b
    sub e
    jr c,ddcuNone
    jr z,ddcuNone
    ld b,a
    ld a,(ddLine)
    inc a
    cp b
    jr nc,ddcuOk
    ld b,a
ddcuOk:
    ld a,b
    and a
    ret nz
ddcuNone:
    jp ce2func49
ddDownAddr:                             ; B = first line (the fill goes down from it)
    ld a,b
    ld (ddLine),a
    jp cirGetScrAddr
ddClampDown:                            ; B = lines wanted; leaves at most 128 - line; none (a start below the view): on to ce2func56
    ld a,(ddLine)
    cp 128
    jr nc,ddcdNone
    neg
    add a,128
    cp b
    jr nc,ddcdOk
    ld b,a
ddcdOk:
    ld a,b
    and a
    ret nz
ddcdNone:
    jp ce2func56
ddRowCheck:                             ; A = the line of a disc scanline's end (cdr3): ret to go on, cdr2 to give the run up
    push af
    ld a,(Viewdirection)
    cp 4
    jr c,ddrFlight
    pop af                              ; charts: lines 2-125, as the stock code
    cp 0x7E
    jp nc,cdr2
    cp 0x02
    jp c,cdr2
    ret
ddrFlight:
    pop af                              ; flight: lines 0-127 (a line above the view is address-wrapped to 128 or more)
    cp 0x80
    jp nc,cdr2
    ret
ddSkip:
    db 0
ddLine:
    db 0

; NOTE: the 64K game has a renamed copy of these routines (src/elite/exactclip.inc: ecAxis = ddAxis, ecHalf = ddHalf, ...): a change to the arithmetic goes into both.
; The exact line clip (flight views). The stock clipper (common2x.asm SUB_ram_7c45, the Spectrum's tuned approximation) sometimes lets a line run past the view: a few pixels past a
; column edge wrapped to the other side of the screen as stray stubs (laser fire, hull edges close to the station). SUB_ram_7c45 now jumps here in place of its first three pushes.
; In: HL = (x1, y1), DE = (x2, y2) projected magnitudes from the centre of the view, C = sign bits (0 y1, 1 x1, 2 y2, 3 x2; a set y sign is below the centre, a set x sign left of it).
; A point is on the view when its x magnitude is below &80 and its y magnitude below &40. When both are, the line goes on untouched. Otherwise the points become signed numbers from the
; centre and the segment is clipped against four half planes in turn, y > 63, y < -63, x > 119, x < -119 (the 240 x 127 pixels of the view): a point beyond the edge, with the other
; end on the right side of it, is moved onto the edge along the line; the other coordinate changes by (excess * span of that coordinate) / (span of the edge's coordinate), found as a ratio
; in 7 fraction bits (a 16 by 16 division, then a 16 by 8 multiply, both rounded). Both ends beyond the same edge: nothing to draw. The result is turned back into magnitudes and signs, so
; the stock code finds both ends on the view and draws the line as it is. The method is the idea of the clipper in Elite 3 (docs/_elite3_novosibirsk.md), written independently; tools/clip_model.py
; is the model, tools/tests/test_lines128.py the check.
; Nothing left of the line: returns to the caller of SUB_ram_7c45. Out: DE, HL, BC pushed (as the stock code did) and a jump to ddClipCont. IX, IY and the alternate registers are kept.
    ASSERT $ == DD_CLIPLINE, "ddClipLine must sit at DD_CLIPLINE (direct_draw.inc): the jump in common2x.asm uses it"
ddClipLine:
    ld a,(Viewdirection)
    cp 4
    jr nc,ddclPass                      ; charts and docked screens: as the stock code
    ld a,h
    or d
    add a,a
    jr c,ddclWork                       ; an x magnitude of &80 or more
    ld a,l
    or e
    and 0xC0
    jr nz,ddclWork                      ; a y magnitude of &40 or more
ddclPass:
    push de
    push hl
    push bc
    jp ddClipCont
ddclWork:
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
ddcwLoop:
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
    jr c,ddcwStore
    xor a
    sub l
    ld l,a
    sbc a,a
    ld h,a                              ; minus: the negative number
ddcwStore:
    ld a,l
    ld (de),a
    inc de
    ld a,h
    ld (de),a
    pop hl
    djnz ddcwLoop
    ld hl,ddA                           ; the y words, then the x words
    ld de,ddA + 4
    ld a,63
    call ddAxis
    ret c                               ; nothing of the line is on the view
    ld hl,ddA + 4
    ld de,ddA
    ld a,119
    call ddAxis
    ret c
    ld hl,ddIn
    ld b,4
    ld c,0                              ; C collects the sign bits from the top
ddcbLoop:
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
    jr z,ddcbAcc                        ; plus (carry set)
    neg                                 ; the magnitude
    and a                               ; minus (carry clear)
ddcbAcc:
    rr c
    pop hl
    push af                             ; the magnitude
    inc hl
    inc hl
    djnz ddcbLoop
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
    push de
    push hl
    push bc
    jp ddClipCont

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

; The hull fill's edge clip (fillhull.asm clipEdge, only while the fill module is installed). getVertex clamps every vertex into the view, which bends the edges of a big face close up
; (docs/_hull_clipping_plan.md). A triangle with a clamped vertex is filled from the true vertices instead: each of its three edges comes here as two signed points (x word, y word, from the
; centre, 255 at most), is clipped to the view rows (+-62, rows 1-125) and then to the columns (+-118, 9-245) with the line clip's own routines (ddAxis, ddHalf), and the parts that lie beyond
; a side become vertical pieces on that side (the fill's x is clamped per row, which is what clipping a polygon to a box comes to). Out: carry set = nothing to walk (a flat edge, or wholly
; above or below the view); else DD_PIECES holds three pieces of four bytes (xa, ya, xb, yb in screen coordinates, in the direction of the edge: the upper end first when it goes up).
; A piece with ya = yb adds nothing (the fill's edge routine returns at once). The pieces share the rows where they meet, with the same x there.
    ASSERT $ == DD_CLIPEDGE, "ddClipEdge must sit at DD_CLIPEDGE (direct_draw.inc): the fill module calls it"
ddClipEdge:                             ; HL -> point P (x, y words), DE -> point Q
    push de
    ld de,ddA + 4
    ldi
    ldi
    ld de,ddA
    ldi
    ldi
    pop hl
    ld de,ddA + 6
    ldi
    ldi
    ld de,ddA + 2
    ldi
    ldi
    ld hl,(ddA + 2)
    ld de,(ddA)
    or a
    sbc hl,de                           ; y2 - y1
    ld a,h
    or l
    scf
    ret z                               ; a flat edge
    ld a,h
    rla
    sbc a,a
    ld (DD_UP),a                        ; &FF: the edge goes up
    ld hl,ddA
    ld de,ddA + 4
    ld a,DD_CLIPY
    call ddAxis
    ret c                               ; no row of it on the view
    ld hl,ddA
    call ddSort                         ; lower end first
    ld hl,ddA
    ld de,ddB
    call ddConv                         ; E: the edge on the view rows, as bytes in ddB
    ld hl,ddA + 4
    ld de,ddA
    ld a,DD_CLIPX
    call ddAxis
    jr nc,ddceMid
    ld hl,ddB                           ; wholly beyond one side: the middle is E itself (both ends clamp to that side)
    ld de,ddB + 4
    ld bc,4
    ldir
    jr ddcePcs
ddceMid:
    ld hl,ddA
    call ddSort                         ; M: the part on the columns
    ld hl,ddA
    ld de,ddB + 4
    call ddConv
ddcePcs:
    ld a,(DD_UP)
    and 12
    add a,ddIdx & 0xFF
    ld e,a
    ld d,ddIdx >> 8                     ; the table for an edge that goes down, or the one with the ends swapped
    ld hl,DD_PIECES
    ld b,ddB >> 8
ddcePl:
    ld a,(de)                           ; the low byte of the address in ddB
    inc de
    ld c,a
    ld a,(bc)
    ld (hl),a
    inc hl
    ld a,l
    cp (DD_PIECES + 12) & 0xFF
    jr nz,ddcePl
    or a
    ret

ddSort:                                 ; HL -> a block like ddA (y0, y1, x0, x1 words): exchanges the two ends when y0 > y1. The y words are within +-63 (after the row clip), so their low bytes tell
    ld a,(hl)
    inc hl
    inc hl
    sub (hl)                            ; y0 - y1
    dec hl
    dec hl
    ret z
    ret m
    push hl
    call ddSwap2
    pop hl
    ld de,4
    add hl,de
    jp ddSwap2

ddConv:                                 ; HL -> y0, y1, x0, x1 words, DE -> four bytes out: y + 63 (clamped to +-62), x + 127 (clamped to +-118); DE on the last one
    ld b,DD_CLIPY
    call ddCl
    add a,63
    ld (de),a
    inc de
    ld b,DD_CLIPY
    call ddCl
    add a,63
    ld (de),a
    inc de
    ld b,DD_CLIPX
    call ddCl
    add a,127
    ld (de),a
    inc de
    ld b,DD_CLIPX
    call ddCl
    add a,127
    ld (de),a
    ret

ddCl:                                   ; HL -> a word (within +-255), B = limit: A = it clamped to -B..B, HL + 2
    ld a,(hl)
    inc hl
    bit 7,(hl)
    inc hl
    jr nz,ddclNeg
    cp b
    ret c
    ld a,b
    ret
ddclNeg:
    neg
    cp b
    jr c,ddclN
    ld a,b
ddclN:
    neg
    ret

; the pieces from ddB (E: y0, y1, x0, x1, then M: y0, y1, x0, x1; the entries are the low bytes of the addresses): the vertical piece on E's low end, M, the vertical piece on E's high end
ddIdx:      db (ddB + 2) & 0xFF, (ddB + 0) & 0xFF, (ddB + 2) & 0xFF, (ddB + 4) & 0xFF, (ddB + 6) & 0xFF, (ddB + 4) & 0xFF, (ddB + 7) & 0xFF, (ddB + 5) & 0xFF, (ddB + 3) & 0xFF, (ddB + 5) & 0xFF, (ddB + 3) & 0xFF, (ddB + 1) & 0xFF
            db (ddB + 2) & 0xFF, (ddB + 4) & 0xFF, (ddB + 2) & 0xFF, (ddB + 0) & 0xFF, (ddB + 7) & 0xFF, (ddB + 5) & 0xFF, (ddB + 6) & 0xFF, (ddB + 4) & 0xFF, (ddB + 3) & 0xFF, (ddB + 1) & 0xFF, (ddB + 3) & 0xFF, (ddB + 5) & 0xFF   ; the same with the ends of each piece swapped (an edge that goes up)
ddB:        ds 8
    ASSERT (ddB >> 8) == ((ddB + 7) >> 8), "ddcePl walks ddB with the low byte only: it must sit on one page"
    ASSERT (ddIdx >> 8) == ((ddIdx + 12) >> 8), "the two index tables must share a page"

directDrawEnd:
    ASSERT directDrawEnd <= 0xA580, "direct_draw.asm runs into the docked disc stack (&A580-&A5FF, discStackTop &A600)"
