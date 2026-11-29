; The hull fill for DIRECT_DRAW: the same triangle fill as fill.asm (fillbody.inc), but assembled for &B800 in RAM bank 2 (&8000-&BFFF, mapped in every configuration). It runs in the
; draw configuration (C1/C3) and writes straight into the draw screen bank at &4000, which is why it cannot stay in bank 6 (C6 has no bank 1 at &4000).
; Not permanent: &A600-&BFFF is overwritten by docking, launch and the dashboard stash. The image (work/elite128/fillmod.bin, tools/check_src128.sh) is kept in bank 6 at &4840
; (staged behind the spawn module, copied there by bankInit) and fillFetch (fill.asm, bank 6) copies it, with the tables (the pages of bank 6 &5000-&5FFF, built once by fillInit), to
; &B800 / &A700 whenever the tables' signature is gone. fillFetch also puts the record of the hull into RECBUF. So &A19C-&A5FF of COMMONXX stays free.
;
; Entry (hullDraw, after fillFetch returned carry clear): &B800. The projected vertices are in VBUF. Carry clear on return.
; The build passes the three resident addresses: -DHULLVBUF=hullVertexBuf -DVIEWDIRADDR=Viewdirection -DPRESSEDKEYADDR=pressedKey
    INCLUDE "direct_draw.inc"
    ORG DD_FILLMOD
    MODULE fh
FILLVARS    equ DD_FILLVARS
XLP         equ DD_FILLTAB >> 8 ; the page numbers of the tables: bank 6's &50-&5F (fill.asm) moved to DD_FILLTAB
XRP         equ XLP + 1
COLP        equ XLP + 2
LMP         equ XLP + 3
RMP         equ XLP + 4
SQLP        equ XLP + 5         ; four pages: low bytes SQLP, SQLP + 1, high bytes SQLP + 2, SQLP + 3
RLOP        equ XLP + 9
RHIP        equ XLP + 10
ROWLOP      equ XLP + 11        ; the row table in screen layout (fill.asm ibRow)
ROWHIP      equ XLP + 12
EDB         equ DD_FILLEDB
EDEND       equ EDB + 512
RECBUF      equ DD_RECBUF
VBUF        equ HULLVBUF
VIEWDIR     equ VIEWDIRADDR
DB_KEY      equ PRESSEDKEYADDR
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
    ASSERT fh.fillDraw == DD_FILLMOD
    ASSERT fh.fillModuleEnd <= DD_FILLMOD + DD_FILLSLOT, "the hull fill module outgrew its slot in bank 6 (DD_FILLSLOT)"
    ASSERT DD_RECBUF + 0x100 <= DD_FILLMOD, "the record buffer runs into the module"
