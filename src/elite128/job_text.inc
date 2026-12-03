; Special cargo overlays: frame, colours and title (jobBegin), zero-terminated token strings (jobText). Included by each overlay that prints.
jobBegin:                               ; framed title box (as the other docked screens), view 14, header colours, the title; the cursor ends on row 3
    ld a,0x96
    call mxPrintStringA
    ld a,0x0E
    ld (mxViewdirection),a
    ld de,txtColors
    call mxSetColors
    call printStringFollowingByte
    db 0x06
    ld hl,txtTitle
    call jobText
    ld a,0x08
    call printString
    ld a,0x77
    call printString
    ld a,0x03
    call VerticalPlacement
    ret
jobText:                                ; HL = zero-terminated tokens
    ld a,(hl)
    inc hl
    and a
    ret z
    push hl
    call printString
    pop hl
    jr jobText

jobTon:                                 ; prints a lowercase t after a number, as the other screens do (a letter after a digit would be a capital)
    xor a
    ld (todoSomePrintFlag),a
    ld a,"T"
    jp printString
txtTitle:   db "CARGO JOBS",0
txtColors:  db "^CKTK"                  ; the screen's own colours: olive ground, pastel yellow frame line, white title and text (the other docked screens use green, blue, purple, black or dark red)
