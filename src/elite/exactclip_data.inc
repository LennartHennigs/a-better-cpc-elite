; Exact line clip for the 64K game (-DEXACT_CLIP): the code of src/elite128/direct_draw.asm (ddClipLine and friends), renamed ec..., hooked into the stock entry and exit (ecPass jumps to todo_drawJumpEntrypoint1).
; The clip's variables; the code is in exactclip.inc; see commonxx.asm.
; The clip's variables (the place bytes of ecIn are constants)
ecIn:       db 0, 0, 0, 4, 0, 2, 0, 6   ; magnitude, place in ecA: y1, x1, y2, x2 (the place bytes are constants)
ecA:        ds 8                        ; y1, y2, x1, x2 as signed words, from the centre
ecAP:       dw 0
ecBP:       dw 0
ecDa:       dw 0
ecLim:      db 0
ecD:        db 0
ecDir:      db 0
