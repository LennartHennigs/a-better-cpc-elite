; Filled hulls for the 128K build: polygon fill into the game's off-screen bitmap (&A000, 128 lines of 64 bytes, Mode 1, 4 pixels per byte).
; Assembled to run in RAM bank 6, which the far-call glue maps at &4000 (config C6). Everything it writes (edge tables, variables) lives in that bank;
; it reads the projected vertices from a resident buffer (VBUF in main RAM, because buf_5860 at &5860 is hidden by the window) and writes the bitmap in bank 2.
; Ported from tools/proto_fill/flip.asm (same edge walk, quarter squares, reciprocal table, masked spans); differences: the target is the linear bitmap, the
; vertices are the engine's (x magnitude, y magnitude, flag), triangles whose screen winding is wrong are culled here (back faces), vertices flagged off view
; (bit 7) drop their triangle (clip v1).
;
; Entry points (all with bank 6 mapped at &4000):
;   fillInit   &4003     once at start: builds the tables (edge block, column and mask tables, quarter squares, reciprocals, bitmap row table)
;   fillHull   &4000     A = ship type (0..28). Draws the hull's triangles from VBUF. Carry set on return = the type has no fill record (draw wireframe instead)
;
; Bank layout (page numbers are the high bytes of the addresses): code &4000-&4EFF, variables &4F00, XL &5000, XR &5100, column &5200, left mask &5300,
; right mask &5400, quarter squares &5500-&5800 (low bytes &5500, &5600; high bytes &5700, &5800), reciprocals &5900 (low) &5A00 (high), bitmap row table &5B00 (low)
; &5C00 (high), unrolled edge block &5D00-&5F00, fill records &6000 (tools/ship128.py: fill128.bin).
    INCLUDE "config.inc"                ; FLIP_NOWAIT
    INCLUDE "direct_draw.inc"          ; the hull fill's addresses in bank 2 (DIRECT_DRAW)
    DEVICE AMSTRADCPC464
    IFNDEF VBUF
VBUF        equ 0x9D9E          ; resident copy of the projected vertices (3 bytes each); the build sets the real address
    ENDIF
    IFNDEF VISPOS
VISPOS      equ 1               ; 1: a triangle is front facing when its screen cross product is positive (clockwise on screen); 0: negative
    ENDIF
BITMAP      equ 0xA000
VIEW_X0     equ 9               ; inside the viewport frame (drawViewportFrame: left pixel 8, right pixel 247, rows 0 and 127)
VIEW_X1     equ 246
VIEW_Y0     equ 1
VIEW_Y1     equ 126

XLP         equ 0x50
XRP         equ 0x51
COLP        equ 0x52
LMP         equ 0x53
RMP         equ 0x54
SQLP        equ 0x55
RLOP        equ 0x59
RHIP        equ 0x5A
ROWLOP      equ 0x5B
ROWHIP      equ 0x5C
EDB         equ 0x5D00
EDEND       equ EDB + 512
DATA        equ 0x6000

    IF VISPOS
DOWNPAGE    equ XRP             ; clockwise on screen: the downward edges are the right edges
UPPAGE      equ XLP
    ELSE
DOWNPAGE    equ XLP
UPPAGE      equ XRP
    ENDIF

V_X0        equ 0x4F00
V_Y0        equ 0x4F01
V_X1        equ 0x4F02
V_Y1        equ 0x4F03
V_X2        equ 0x4F04
V_Y2        equ 0x4F05
V_PATE      equ 0x4F06
V_PATO      equ 0x4F07
V_PATC      equ 0x4F08
V_YMIN      equ 0x4F09
V_YMAX      equ 0x4F0A
V_Y         equ 0x4F0B
V_XA        equ 0x4F0C
V_YA        equ 0x4F0D
V_ROWS      equ 0x4F0E
V_NEG       equ 0x4F0F
V_DX        equ 0x4F10
V_PAGE      equ 0x4F11
V_ML        equ 0x4F12
V_NTRI      equ 0x4F13
V_TRIP      equ 0x4F14          ; word: next triangle record
V_S1        equ 0x4F16          ; sign work for the cull test
V_M1        equ 0x4F17          ; word
V_M2        equ 0x4F19          ; word
V_S2        equ 0x4F1B
TT_HOOK     equ 0x6540          ; the title text cache lives in fill_tt.asm, appended to the record file at this address (the code here is full)
TT_OFF      equ 0x6543
TT_ST       equ 0x4F30          ; title text cache: 0 empty, 1 the text rows are held in the other screen bank
TT_KEY      equ 0x4F31          ; the title ship index the cached text belongs to
TT_CNT      equ 0x4F32

    ORG 0x4000
    IFDEF DIRECT_DRAW
; DIRECT_DRAW (hull fill relocated): the triangle fill runs from RAM bank 2 (fillhull.asm, in COMMONXX at &A000+), where it reaches the draw screen bank at &4000 whichever of banks 1 and
; 3 that is. Bank 6 keeps what only it can offer: the tables (built once by fillInit, at the old page numbers) and the hull records. fillFetch, called with config C6 like fillHull
; was, puts the tables into bank 2 when they are not there (they are lost whenever the parked block swap overwrites &A600-&BFFF: docking and launch) and copies the record of the
; ship type in A to RECBUF. Carry set: no record (draw a wireframe).
FILL_TABLES equ DD_FILLTAB
FILL_EDB    equ DD_FILLEDB          ; the edge block (generated code): its first bytes and its ret, with the first byte of the module, tell whether the tables and the module are in place
RECBUF      equ DD_RECBUF           ; the record of the hull being drawn: ntri, flags, 4 bytes per triangle (at most 114 bytes)
fillHull:
    jp fillFetch                ; &4000
    jp fillInit                 ; &4003
fillFetch:
    push af                     ; A = ship type
    ld hl,FILL_EDB
    ld a,(hl)
    cp 0x7C
    jr nz,ffInstall
    inc hl
    ld a,(hl)
    cp 0x12
    jr nz,ffInstall
    inc hl
    ld a,(hl)
    cp 0x1C
    jr nz,ffInstall
    ld a,(FILL_EDB + 512)
    cp 0xC9
    jr nz,ffInstall
    ld a,(DD_FILLMOD)           ; the module starts with ld hl,RECBUF (&21)
    cp 0x21
    jr z,ffHave
ffInstall:
    ld hl,0x5000
    ld de,FILL_TABLES
    ld bc,0x1000
    ldir
    ld hl,DD_FILLIMG            ; the fill module's image (fillhull.asm), staged behind the spawn module by bankInit
    ld de,DD_FILLMOD
    ld bc,DD_FILLSLOT
    ldir
ffHave:
    pop af
    cp 29                       ; types 0-19 stock and Constrictor, 20-28 the ship pack hulls (tools/ship128.py)
    jr nc,fhNone
    add a,a
    ld l,a
    ld h,0
    ld de,DATA + 1
    add hl,de
    ld e,(hl)
    inc hl
    ld d,(hl)
    ld a,d
    or e
    jr z,fhNone
    ld hl,DATA                  ; offsets in the fill file count from its start
    add hl,de                   ; HL = record
    ld a,(hl)                   ; ntri
    add a,a
    add a,a
    add a,2
    ld c,a
    ld b,0
    ld de,RECBUF
    ldir
    or a                        ; carry clear
    ret
fhNone:
    scf
    ret
    ELSE
fillHull:
    jp fillHullGo
    jp fillInit                 ; &4003
fillHullGo:
    cp 29                       ; types 0-19 stock and Constrictor, 20-28 the ship pack hulls (tools/ship128.py)
    jp nc,fhNone
    add a,a
    ld l,a
    ld h,0
    ld de,DATA + 1
    add hl,de
    ld e,(hl)
    inc hl
    ld d,(hl)
    ld a,d
    or e
    jr z,fhNone
    ld hl,DATA                  ; offsets in the fill file count from its start
    add hl,de                   ; HL = record: ntri, flags, triangles
    ld a,(hl)
    ld (V_NTRI),a
    inc hl
    inc hl                      ; skip the flags byte
    ld (V_TRIP),hl
    INCLUDE "fillbody.inc"
    ENDIF

; Builds the tables. Run once with bank 6 mapped.
fillInit:
    xor a
    ld (TT_ST),a
    ld hl,EDB                   ; edge block: 128 times ld a,h / ld (de),a / inc e / add hl,bc, then ret
    ld b,128
ibEdge:
    ld (hl),0x7C
    inc hl
    ld (hl),0x12
    inc hl
    ld (hl),0x1C
    inc hl
    ld (hl),0x09
    inc hl
    djnz ibEdge
    ld (hl),0xC9
    ld e,0                      ; column, left mask, right mask by x
ibCol:
    ld d,COLP
    ld a,e
    srl a
    srl a
    ld (de),a
    ld a,e
    and 3
    ld c,a
    ld b,0
    ld hl,ibLM
    add hl,bc
    ld a,(hl)
    inc d
    ld (de),a
    ld hl,ibRM
    add hl,bc
    ld a,(hl)
    inc d
    ld (de),a
    inc e
    jr nz,ibCol
    ld hl,0                     ; quarter squares n*n/4, n = 0..511: k*k for n = 2k, k*k + k for n = 2k+1
    ld de,0                     ; HL = k*k, DE = k
ibSq:
    push hl
    ld a,e                      ; n = 2k: BC = page, index
    add a,a
    ld c,a
    ld a,d
    rla
    add a,SQLP
    ld b,a
    ld a,l
    ld (bc),a
    inc b
    inc b
    ld a,h
    ld (bc),a
    add hl,de                   ; n = 2k+1
    dec b
    dec b
    inc c
    jr nz,ibSq2
    inc b
ibSq2:
    ld a,l
    ld (bc),a
    inc b
    inc b
    ld a,h
    ld (bc),a
    pop hl                      ; (k+1)^2 = k*k + 2k + 1
    add hl,de
    add hl,de
    inc hl
    inc de
    ld a,d
    cp 1
    jr c,ibSq
    ld a,e
    and a
    jr nz,ibSq                  ; stop at k = 256
    ld c,1                      ; reciprocals 65535 / dy
ibRec:
    ld hl,0xFFFF
    ld b,16
    xor a
ibDiv:
    add hl,hl
    rla
    cp c
    jr c,ibDivS
    sub c
    inc l
ibDivS:
    djnz ibDiv
    ld d,RLOP
    ld e,c
    ld a,l
    ld (de),a
    inc d
    ld a,h
    ld (de),a
    inc c
    ld a,c
    cp 128
    jr nz,ibRec
    ld e,0                      ; bitmap row table: row y at BITMAP + y * 64
    IFDEF DIRECT_DRAW
ibRow:                          ; screen layout (direct_draw.asm scrRowAddr): lo = (y & &18) << 3, hi = &40 + ((y & 7) << 3) + (y >> 5)
    ld a,e
    and 0x18
    rlca
    rlca
    rlca
    ld d,ROWLOP
    ld (de),a
    ld a,e
    and 7
    add a,a
    add a,a
    add a,a
    or 0x40
    ld c,a
    ld a,e
    rlca
    rlca
    rlca
    and 3
    or c
    inc d
    ld (de),a
    inc e
    ld a,e
    cp 128
    jr nz,ibRow
    ret
    ELSE
ibRow:
    ld a,e
    and 3
    rrca
    rrca                        ; (y & 3) << 6
    ld d,ROWLOP
    ld (de),a
    ld a,e
    srl a
    srl a
    add a,BITMAP >> 8
    inc d
    ld (de),a
    inc e
    ld a,e
    cp 128
    jr nz,ibRow
    ret
    ENDIF
ibLM:   db 0xFF, 0x77, 0x33, 0x11
ibRM:   db 0x88, 0xCC, 0xEE, 0xFF
fillEnd:
    ASSERT fillEnd <= 0x43D0
    DS 0x43D0-$

; --- page flip (runs here, in RAM bank 6, so that the resident glue stays small): called through dbFlipTail (commonxx.asm) with config C6 and the resident stack ---
; The addresses of the resident variables and of dbCopy come from the build (tools/check_src128.sh).
    IFNDEF DB_CURCFG
DB_CURCFG   equ 0
DB_ON       equ 0
DB_SHOWN    equ 0
DB_CNT      equ 0
DB_COPY     equ 0
DB_SCAN     equ 0
DB_MISS     equ 0
DB_STAT     equ 0
DB_LOCK     equ 0
DB_VARS     equ 0
DB_VLEN     equ 0
DB_KEY      equ 0
DB_PEND     equ 0
DB_SHIPNR   equ 0
DB_PRT1     equ 0
DB_PRT2     equ 0
    ENDIF
VIEWDIR     equ 0x1C02
; Flight views: wait for the vertical sync, point the CRTC at the bank just drawn (R12 &1C = bank 1, &3C = bank 3), make the other bank the draw bank, then copy what the game
; writes straight to the screen (cockpit rows 16-23 of each scan line block, two 16-byte variable areas in the gaps) from the shown bank to the new draw bank.
; The first call after a non-flight view copies the whole page. Charts and docked screens draw into the displayed bank (dbIsr in the ISR).
dbFlip6:
    ld a,(VIEWDIR)
    cp 4
    ret nc
    call TT_HOOK                        ; title frames (marked by getTitleKey) take their text rows from the screen on show (fill_tt.asm); every other frame switches the cache off
    ld a,(DB_ON)
    and a
    jr nz,dbfFlip
    inc a
    ld (DB_ON),a
    ei                                  ; the copies run with interrupts on (see dbCopy in commonxx.asm)
    ld a,(DB_CURCFG)                    ; entering: the draw bank is the one on screen; the other one gets a full copy
    call dbBases
    ld a,64
    ld (DB_CNT),a
dbfAll:
    ld bc,256
    call DB_COPY
    ld a,(DB_CNT)
    dec a
    ld (DB_CNT),a
    jr nz,dbfAll
dbfFlip:
    IFNDEF FLIP_NOWAIT
    ld bc,0xF500
dbfw1:
    in a,(c)
    rra
    jr c,dbfw1                          ; wait until the frame is not in vsync
dbfw2:
    in a,(c)
    rra
    jr nc,dbfw2                         ; and until the next one starts
    ENDIF
    di                                  ; with FLIP_NOWAIT (config.inc) the vsync wait above is gone: the CRTC takes the new start address at the next frame start by itself
    ld a,(DB_CURCFG)
    ld (DB_SHOWN),a
    and 2
    add a,a
    add a,a
    add a,a
    add a,a
    add a,0x1C
    ld bc,0xBC0C
    out (c),c
    ld b,0xBD
    out (c),a
    IFDEF DIRECT_DRAW
    ld a,1                              ; the chip takes the new start address at the next frame start: dbWaitLatch (commonxx.asm) holds the next clear back until then
    ld (DB_PEND),a
    ENDIF
    ld a,(DB_SHOWN)
    xor 2                               ; C1 <-> C3
    ld (DB_CURCFG),a
    ei
    ; what changed in the cockpit since the last flip, found without hooks in the drawing routines:
    ;  gauges (bars, missiles, speed digit, text): the player variables the bars are drawn from (DB_VARS, with their "last drawn" copies) and the missile count, compared with a
    ;  snapshot; every 64th frame in any case (alert light, station and ECM letters are drawn on events that have no variable of their own here)
    ;  scanner: busy while a ship is in range or ECM runs, one frame longer for the clean-up (dbScanFlag, computed by dbFlipTail)
    ;  compass: every frame
    ld c,0
    ld hl,DB_VARS
    ld de,dbSnap
    ld b,DB_VLEN
dbfCmp:
    ld a,(de)
    cp (hl)
    jr z,dbfSame
    ld a,(hl)
    ld (de),a
    ld c,1
dbfSame:
    inc hl
    inc de
    djnz dbfCmp
    ld hl,dbWatch                       ; single variables behind indicators that are drawn on events: missiles, lock state, station near
    ld de,dbSnapM
    ld b,3
dbfW:
    ld a,(hl)
    inc hl
    push hl
    ld h,(hl)
    ld l,a
    ld a,(de)
    cp (hl)
    jr z,dbfWs
    ld a,(hl)
    ld (de),a
    ld c,1
dbfWs:
    pop hl
    inc hl
    inc de
    djnz dbfW
    ld hl,dbTick
    inc (hl)
    ld a,(hl)
    and 63
    jr nz,dbfNoTick
    ld c,1
dbfNoTick:
    ld a,c
    and a
    jr z,dbfPart
    ld a,(DB_SHOWN)                     ; everything: the 8 cockpit rows of every scan line block
    call dbBases
    ld bc,0x0400
    add hl,bc
    ex de,hl
    add hl,bc
    ex de,hl
    ld a,8
    ld (DB_CNT),a
dbfRows:
    ld bc,256
    call DB_COPY
    ld bc,256
    call DB_COPY
    ld bc,0x0600
    add hl,bc
    ex de,hl
    add hl,bc
    ex de,hl
    ld a,(DB_CNT)
    dec a
    ld (DB_CNT),a
    jr nz,dbfRows
    jr dbfGaps
dbfPart:
    ld a,(DB_SCAN)
    and a
    ld hl,dbZScanner
    jr nz,dbfZ
    ld hl,dbZCompass
dbfZ:
    call dbZone
dbfGaps:
    ld hl,dbZIndic                      ; the S indicator, every frame: it is drawn and erased on events, and a flag that is set and cleared again between two flips (near the planet) never shows up in
    call dbZone                         ; the watched variables, so the letter ended up in one buffer only and flickered with the flip; the partial syncs (compass, busy scanner) did not cover it
    ld a,(DB_SHOWN)
    call dbBases
    ld bc,0x0E00
    add hl,bc
    ex de,hl
    add hl,bc
    ex de,hl
    ld bc,16
    call DB_COPY
    ld a,(DB_SHOWN)
    call dbBases
    ld bc,0x2FF0
    add hl,bc
    ex de,hl
    add hl,bc
    ex de,hl
    ld bc,16
    call DB_COPY
    ld a,(DB_SHOWN)                     ; smc_dfcPatchpos (&27B0): the opcode that drawFilledCircle's size test is patched to. It is patched in the draw bank only but runs from either one,
    call dbBases                        ; so a stale copy made planets and suns blink on alternate frames
    ld bc,0x27B0
    add hl,bc
    ex de,hl
    add hl,bc
    ex de,hl
    ld bc,1
    jp DB_COPY
; HL = zone descriptor: offset in the page of the first strip (word), width (byte), rows (byte), step to the next row = 64 - width (word), step to the next scan line block (word).
; Copies rows x width bytes in each of the 8 scan line blocks from the shown bank to the draw bank.
dbZone:
    ld e,(hl)
    inc hl
    ld d,(hl)
    inc hl
    ld c,(hl)
    inc hl
    ld b,(hl)
    inc hl
    ld (zWR),bc                         ; C = width, B = rows
    ld c,(hl)
    inc hl
    ld b,(hl)
    inc hl
    ld (zRowStep),bc
    ld c,(hl)
    inc hl
    ld b,(hl)
    ld (zBlkStep),bc
    ld (zOff),de
    ld a,(DB_SHOWN)
    call dbBases
    ld bc,(zOff)
    add hl,bc
    ex de,hl
    add hl,bc
    ex de,hl
    ld a,8
    ld (zBlk),a
dbzBlk:
    ld a,(zWR+1)
    ld (zRow),a
dbzRow:
    ld a,(zWR)
    ld c,a
    ld b,0
    call DB_COPY
    ld bc,(zRowStep)
    add hl,bc
    ex de,hl
    add hl,bc
    ex de,hl
    ld a,(zRow)
    dec a
    ld (zRow),a
    jr nz,dbzRow
    ld bc,(zBlkStep)
    add hl,bc
    ex de,hl
    add hl,bc
    ex de,hl
    ld a,(zBlk)
    dec a
    ld (zBlk),a
    jr nz,dbzBlk
    ret
; compass: columns 42-47 of rows 17-19; scanner, ECM letter and compass: columns 16-47 of rows 17-23
dbZCompass:
    dw 17*64+42
    db 6, 3
    dw 64-6, 0x0800-3*64
dbZScanner:
    dw 17*64+16
    db 32, 7
    dw 64-32, 0x0800-7*64
; the station indicator ("S", SCREEN+0x5AC): columns 44-47 of rows 22-23
dbZIndic:
    dw 22*64+44
    db 4, 2
    dw 64-4, 0x0800-2*64
zWR:        dw 0
zRowStep:   dw 0
zBlkStep:   dw 0
zOff:       dw 0
zBlk:       db 0
zRow:       db 0
dbTick:     db 0
dbSnapM:    ds 3
dbWatch:    dw DB_MISS, DB_STAT, DB_LOCK
dbSnap      equ 0x4F40                  ; DB_VLEN bytes in the variable page (it would not fit in the 0x600 staged bytes of code)
    ASSERT 0x4F40 + DB_VLEN <= 0x5000
; A = config of the bank to copy from; returns HL = its address and DE = the other bank's address in the C0 configuration
dbBases:
    bit 1,a
    ld hl,0x4000
    ld de,0xC000
    ret z
    ex de,hl
    ret
dbFlip6End:
    ASSERT dbFlip6End <= 0x4600             ; the staging copy of bankInit is 0x600 bytes (a stage area is 0x600 blank pixel bytes in a screen page)
