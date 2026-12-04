; Special cargo overlays: print A as a decimal number at least B digits wide.
jobNum:                                 ; print A as a decimal number at least B digits wide
    ld hl,numberOfDigits
    ld (hl),b
    jp printNumber

