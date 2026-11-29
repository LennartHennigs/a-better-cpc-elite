; The hull fill for DIRECT_DRAW: the same triangle fill as fill.asm (fillbody.inc), but assembled into COMMONXX behind direct_draw.asm, so it sits in RAM bank 2 (&8000-&BFFF, mapped in every
; configuration). It runs in the draw configuration (C1/C3) and writes straight into the draw screen bank at &4000, which is why it cannot stay in bank 6 (C6 has no bank 1 at &4000).
; It lives in the permanent part of &A000-&A57F (COMMONXX is loaded there; the docked parked block starts at &A600 and discStack ends below it). Its tables and variables are not
; permanent: they sit at &A600-&B7FF, which docking and launch overwrite. fillFetch (fill.asm, bank 6) copies the tables there (the pages of bank 6 &5000-&5FFF, built once by fillInit)
; whenever they are missing, and puts the record of the hull into RECBUF.
;
; Entry (hullDraw, after fillFetch returned carry clear): fillDrawEntry. The projected vertices are in VBUF (hullVertexBuf). Carry clear on return.
    MODULE fh
FILLVARS    equ 0xA600
XLP         equ 0xA7            ; the page numbers of the tables: bank 6's &50-&5F plus &57
XRP         equ 0xA8
COLP        equ 0xA9
LMP         equ 0xAA
RMP         equ 0xAB
SQLP        equ 0xAC            ; four pages: low bytes SQLP, SQLP + 1, high bytes SQLP + 2, SQLP + 3
RLOP        equ 0xB0
RHIP        equ 0xB1
ROWLOP      equ 0xB2            ; the row table in screen layout (fill.asm ibRow)
ROWHIP      equ 0xB3
EDB         equ 0xB400
EDEND       equ EDB + 512
RECBUF      equ 0xB700
VBUF        equ hullVertexBuf
VIEWDIR     equ Viewdirection
DB_KEY      equ pressedKey
VISPOS      equ 1
VIEW_X0     equ 9
VIEW_X1     equ 246
VIEW_Y0     equ 1
VIEW_Y1     equ 126
    IF VISPOS
DOWNPAGE    equ XRP
UPPAGE      equ XLP
    ELSE
DOWNPAGE    equ XLP
UPPAGE      equ XRP
    ENDIF
V_X0        equ FILLVARS + 0x00
V_Y0        equ FILLVARS + 0x01
V_X1        equ FILLVARS + 0x02
V_Y1        equ FILLVARS + 0x03
V_X2        equ FILLVARS + 0x04
V_Y2        equ FILLVARS + 0x05
V_PATE      equ FILLVARS + 0x06
V_PATO      equ FILLVARS + 0x07
V_PATC      equ FILLVARS + 0x08
V_YMIN      equ FILLVARS + 0x09
V_YMAX      equ FILLVARS + 0x0A
V_Y         equ FILLVARS + 0x0B
V_XA        equ FILLVARS + 0x0C
V_YA        equ FILLVARS + 0x0D
V_ROWS      equ FILLVARS + 0x0E
V_NEG       equ FILLVARS + 0x0F
V_DX        equ FILLVARS + 0x10
V_PAGE      equ FILLVARS + 0x11
V_ML        equ FILLVARS + 0x12
V_NTRI      equ FILLVARS + 0x13
V_TRIP      equ FILLVARS + 0x14    ; word
V_S1        equ FILLVARS + 0x16
V_M1        equ FILLVARS + 0x17    ; word
V_M2        equ FILLVARS + 0x19    ; word
V_S2        equ FILLVARS + 0x1B
fillDraw:
    ld hl,RECBUF                ; the record fillFetch copied: ntri, flags, then 4 bytes per triangle
    ld a,(hl)
    ld (V_NTRI),a
    inc hl
    inc hl                      ; skip the flags byte
    ld (V_TRIP),hl
    INCLUDE "fillbody.inc"
fillModuleEnd:
    ENDMODULE
fillDrawEntry   equ fh.fillDraw
fillModuleEnd   equ fh.fillModuleEnd
    ASSERT fillModuleEnd <= 0xA580, "the hull fill module runs into discStack (&A580-&A600) and the parked block"
