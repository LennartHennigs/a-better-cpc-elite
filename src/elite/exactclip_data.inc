; Exact line clip for the 64K game (-DEXACT_CLIP): the code of src/elite128/direct_draw.asm (ddClipLine and friends), renamed ec..., hooked into the stock entry and exit (ecPass jumps to todo_drawJumpEntrypoint1).
; It replaces the stock clipper (line_lookup_table, the outcode logic after the early returns of SUB_ram_7c45, the clip cases LAB_ram_7d7e to mult_a_c) in three pieces; see commonxx.asm.
; Piece 1 (the old line_lookup_table block): the clip's variables
ecIn:       db 0, 0, 0, 4, 0, 2, 0, 6   ; magnitude, place in ecA: y1, x1, y2, x2 (the place bytes are constants)
ecA:        ds 8                        ; y1, y2, x1, x2 as signed words, from the centre
ecAP:       dw 0
ecBP:       dw 0
ecDa:       dw 0
ecLim:      db 0
ecD:        db 0
ecDir:      db 0
