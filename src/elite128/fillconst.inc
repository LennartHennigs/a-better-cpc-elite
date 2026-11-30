; Constants of the triangle fill (fillbody.inc) shared by fill.asm (bank 6, the bitmap build and the table builder) and fillhull.asm (bank 2, DIRECT_DRAW). The includer defines FILLVARS (the
; variable page), XLP and XRP (the edge table pages) and optionally VISPOS before including this file.
    IFNDEF VISPOS
VISPOS      equ 1               ; 1: a triangle is front facing when its screen cross product is positive (clockwise on screen); 0: negative
    ENDIF
VIEW_X0     equ 9               ; inside the viewport frame (drawViewportFrame: left pixel 8, right pixel 247, rows 0 and 127)
VIEW_X1     equ 246
VIEW_Y0     equ 1
VIEW_Y1     equ 126
    IF VISPOS
DOWNPAGE    equ XRP             ; clockwise on screen: the downward edges are the right edges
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
V_TRIP      equ FILLVARS + 0x14    ; word: next triangle record
V_S1        equ FILLVARS + 0x16    ; sign work for the cull test
V_M1        equ FILLVARS + 0x17    ; word
V_M2        equ FILLVARS + 0x19    ; word
V_S2        equ FILLVARS + 0x1B
V_N0        equ FILLVARS + 0x1C    ; FILL_CLIP: the vertex numbers of the triangle being tested
V_N1        equ FILLVARS + 0x1D
V_N2        equ FILLVARS + 0x1E
V_CL        equ FILLVARS + 0x1F    ; FILL_CLIP: non-zero when getVertex clamped a vertex of the triangle (set at each clamp)
V_T0        equ FILLVARS + 0x20    ; FILL_CLIP: the true centre-relative points (x word, y word) of the three vertices
V_T1        equ FILLVARS + 0x24
V_T2        equ FILLVARS + 0x28
