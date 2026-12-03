; Special cargo overlays: frame, colours and title (jobBegin), zero-terminated token strings (jobText). Included by each overlay that prints.
jobBegin:                               ; frame, view 14, colours, cursor, the title
    call mxDrawFrame
    ld a,0x0E
    ld (mxViewdirection),a
    ld de,mxColorsMessage
    call mxSetColors
    ld hl,0x0100
    ld (mxCharXY),hl
    call placeCursor                    ; capital letter for the first word; moves to row 2
    ld hl,txtTitle
jobText:                                ; HL = zero-terminated tokens
    ld a,(hl)
    inc hl
    and a
    ret z
    push hl
    call printString
    pop hl
    jr jobText

txtTitle:   db "SPECIAL CARGO",0x09,0x09,0
