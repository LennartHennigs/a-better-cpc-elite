; DIRECT_DRAW (branch direct-draw, docs/_128k_speedup.md): the flight view is drawn straight into the draw screen bank (bank 1 or 3 at &4000, the CPU's draw configuration C1/C3)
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
    ASSERT $ <= DD_YSTEP, "scrRowAddr runs into plotYStep"
    DS DD_YSTEP - $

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

    ASSERT $ <= DD_LINEDOWN, "directCircleSetup runs into scrLineDown"
    DS DD_LINEDOWN - $

; HL = the address of a pixel one line further down (the plotter's step without the patching): used by the Trumble sprites.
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

; The exact line clip (flight views). The stock clipper (common2x.asm SUB_ram_7c45, the Spectrum's tuned approximation) sometimes lets a line run past the view: a few pixels past a
; column edge wrapped to the other side of the screen as stray stubs (laser fire, hull edges close to the station). SUB_ram_7c45 now jumps here in place of its first three pushes.
; In: HL = (x1, y1), DE = (x2, y2) projected magnitudes from the centre of the view, C = sign bits (0 y1, 1 x1, 2 y2, 3 x2; a set y sign is below the centre, a set x sign left of it).
; A point is on the view when its x magnitude is below &80 and its y magnitude below &40. When both are, the line goes on untouched. Otherwise the points become pixel coordinates
; (x = &7F -/+ magnitude, y = &3F +/- magnitude, held in quarter pixels), the segment is clipped to x 0-254, y 0-126 by Cohen-Sutherland with the intersections found by bisection (about ten halvings, no multiply
; or divide), and the result is turned back into magnitudes and signs, so the stock code finds both ends on the view and draws the line as it is.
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
    jp DD_CLIPCONT
ddclWork:
    ld (ddIn),hl                        ; ddIn: y1, x1, y2, x2
    ld (ddIn + 2),de
    ld a,c
    ld (ddInC),a
    cpl
    and 2
    ld e,a                              ; x1: plus unless the sign bit 1 is set
    ld a,(ddIn + 1)
    ld bc,0x007F
    call ddPoint
    ld (ddP1),hl
    ld a,(ddInC)
    and 1
    ld e,a                              ; y1: plus when bit 0 is set
    ld a,(ddIn)
    ld bc,0x003F
    call ddPoint
    ld (ddP1 + 2),hl
    ld a,(ddInC)
    cpl
    and 8
    ld e,a                              ; x2
    ld a,(ddIn + 3)
    ld bc,0x007F
    call ddPoint
    ld (ddP2),hl
    ld a,(ddInC)
    and 4
    ld e,a                              ; y2
    ld a,(ddIn + 2)
    ld bc,0x003F
    call ddPoint
    ld (ddP2 + 2),hl
    ld a,12
    ld (ddGuard),a
ddclLoop:
    ld hl,ddP1
    call ddOut
    ld (ddOc1),a
    ld c,a
    ld hl,ddP2
    call ddOut
    ld b,a                              ; B = outcode of point 2, C = of point 1
    or c
    jr z,ddclDone                       ; both on the view
    ld a,c
    and b
    ret nz                              ; both beyond the same edge: nothing to draw
    ld a,c
    and a
    jr z,ddclTake2
    ld hl,ddP1
    ld de,ddP2
    jr ddclGo
ddclTake2:
    ld hl,ddP2
    ld de,ddP1
    ld c,b
ddclGo:                                 ; HL = a point beyond an edge, DE = the other end, C = its outcode
    ld a,c
    ld b,a
    neg
    and b                               ; the lowest edge bit
    call ddBisect
    ld hl,ddGuard
    dec (hl)
    jr nz,ddclLoop
    ret                                 ; no result after twelve rounds: draw nothing
ddclDone:
    ld hl,ddP1
    call ddRound
    ld hl,ddP1 + 2
    call ddRound
    ld hl,ddP2
    call ddRound
    ld hl,ddP2 + 2
    call ddRound
    xor a
    ld (ddOutC),a
    ld hl,ddP1                          ; back to magnitudes and signs
    ld bc,0x007F
    call ddBack
    ld (ddRes + 1),a
    ld a,d
    and a
    jr z,ddclX1
    ld a,(ddOutC)
    or 2
    ld (ddOutC),a
ddclX1:
    ld hl,ddP1 + 2
    ld bc,0x003F
    call ddBack
    ld (ddRes),a
    ld a,d
    and a
    jr nz,ddclY1
    ld a,(ddOutC)
    or 1
    ld (ddOutC),a
ddclY1:
    ld hl,ddP2
    ld bc,0x007F
    call ddBack
    ld (ddRes + 3),a
    ld a,d
    and a
    jr z,ddclX2
    ld a,(ddOutC)
    or 8
    ld (ddOutC),a
ddclX2:
    ld hl,ddP2 + 2
    ld bc,0x003F
    call ddBack
    ld (ddRes + 2),a
    ld a,d
    and a
    jr nz,ddclY2
    ld a,(ddOutC)
    or 4
    ld (ddOutC),a
ddclY2:
    ld hl,(ddRes)
    ld de,(ddRes + 2)
    ld a,(ddOutC)
    ld c,a
    push de
    push hl
    push bc
    jp DD_CLIPCONT

ddPoint:                                ; A = magnitude, BC = centre, E non-zero: HL = (BC + A) * 4, else (BC - A) * 4: the clip works in quarter pixels, so that the bisection stays on the line
    ld l,a
    ld h,0
    ld a,e
    and a
    jr z,ddpSub
    add hl,bc
    jr ddpScale
ddpSub:
    ld a,c
    sub l
    ld l,a
    ld a,b
    sbc a,h
    ld h,a
ddpScale:
    add hl,hl
    add hl,hl
    ret

ddRound:                                ; HL -> a coordinate word in quarter pixels: replaced by the nearest whole pixel
    ld e,(hl)
    inc hl
    ld d,(hl)
    ex de,hl
    ld bc,2
    add hl,bc
    sra h
    rr l
    sra h
    rr l
    ex de,hl
    ld (hl),d
    dec hl
    ld (hl),e
    ret

ddBack:                                 ; HL -> a coordinate word, BC = centre: A = the distance from the centre, D = 1 when the coordinate is below the centre value
    ld e,(hl)
    inc hl
    ld d,(hl)
    ex de,hl
    or a
    sbc hl,bc
    ld d,0
    bit 7,h
    jr z,ddbkPos
    ld d,1
    ld a,l
    neg
    ret
ddbkPos:
    ld a,l
    ret

ddOut:                                  ; HL -> a point (x lo, x hi, y lo, y hi) in quarter pixels: A = outcode, bit 0 x < 0, bit 1 x > 254, bit 2 y < 0, bit 3 y > 126; keeps HL, BC, DE
    push bc
    push de
    push hl
    ld c,0
    ld e,(hl)
    inc hl
    ld d,(hl)
    inc hl
    bit 7,d
    jr z,ddoX1
    set 0,c
    jr ddoY
ddoX1:
    ld a,d
    cp 4
    jr nc,ddoXBig                       ; x >= 1024 (256 pixels)
    cp 3
    jr nz,ddoY
    ld a,e
    cp 0xF9                             ; x >= 1017: beyond 254 pixels
    jr c,ddoY
ddoXBig:
    set 1,c
ddoY:
    ld e,(hl)
    inc hl
    ld d,(hl)
    bit 7,d
    jr z,ddoY1
    set 2,c
    jr ddoEnd
ddoY1:
    ld a,d
    cp 2
    jr nc,ddoYBig                       ; y >= 512
    cp 1
    jr nz,ddoEnd
    ld a,e
    cp 0xF9                             ; y >= 505: beyond 126 pixels
    jr c,ddoEnd
ddoYBig:
    set 3,c
ddoEnd:
    ld a,c
    pop hl
    pop de
    pop bc
    ret

ddSmall:                                ; HL = a signed difference: carry set when it is -1, 0 or 1
    inc hl
    ld a,h
    and a
    jr nz,ddsNo
    ld a,l
    cp 3
    ret
ddsNo:
    and a
    ret

ddBisect:                               ; HL -> a point beyond the edge A (a mask), DE -> the other end, which is on the right side of it: moves the point along the segment to within a quarter pixel of the edge
    ld (ddMask),a
    ld (ddPPtr),hl
    push de
    ld de,ddL
    ld bc,4
    ldir
    pop hl
    ld de,ddH
    ld bc,4
    ldir
ddbLoop:
    ld hl,(ddH)
    ld de,(ddL)
    or a
    sbc hl,de
    call ddSmall
    jr nc,ddbMid
    ld hl,(ddH + 2)
    ld de,(ddL + 2)
    or a
    sbc hl,de
    call ddSmall
    jr c,ddbDone
ddbMid:
    ld hl,(ddL)
    ld de,(ddH)
    add hl,de
    sra h
    rr l
    ld (ddM),hl
    ld hl,(ddL + 2)
    ld de,(ddH + 2)
    add hl,de
    sra h
    rr l
    ld (ddM + 2),hl
    ld hl,ddM
    call ddOut
    ld hl,ddMask
    and (hl)
    jr nz,ddbOut
    ld hl,(ddM)
    ld (ddH),hl
    ld hl,(ddM + 2)
    ld (ddH + 2),hl
    jr ddbLoop
ddbOut:
    ld hl,(ddM)
    ld (ddL),hl
    ld hl,(ddM + 2)
    ld (ddL + 2),hl
    jr ddbLoop
ddbDone:
    ld hl,ddH
    ld de,(ddPPtr)
    ld bc,4
    ldir
    ret

ddIn:       ds 4
ddInC:      db 0
ddP1:       ds 4
ddP2:       ds 4
ddL:        ds 4
ddH:        ds 4
ddM:        ds 4
ddRes:      ds 4
ddOutC:     db 0
ddOc1:      db 0
ddMask:     db 0
ddGuard:    db 0
ddPPtr:     dw 0

directDrawEnd:
    ASSERT directDrawEnd <= 0xA580, "direct_draw.asm runs into the docked disc stack (&A580-&A5FF, discStackTop &A600)"
