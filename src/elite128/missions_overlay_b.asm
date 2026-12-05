; Quantity overlay B (BUY_MAX, slot 6 of the overlay block, loaded by jobOverlay with A = "P"): the quantity prompt of the buy and the sell screen. bmCall (largeaxx.asm, in the place of
; printInputQuestionforQuantity) pushes the row handler in HL (buyQuantityofGood or sellQuantityofGood) and jumps here; the overlay prints the prompt and the bottom line, reads the quantity
; through getInputForFunctionHL as the stock code did and returns what that call returned (nc: done, carry: A = 1 ask again, 2 next good, another key leaves or, at the sell screen, A sells all).
; The prompt line says only "Quantity?" (it used to name the good and its unit, which the row above shows already); on the line below, right aligned, the cash and the free hold: "761926.4 - 23t".
; The key Y at the prompt: at the buy screen it buys the most the stock, the free hold (goods counted in tonnes), the room for the held amount (at most 255) and the cash allow (a dry run of
; tryPayForGood between snapshot_trade_state and restore_trade_state, then buyQuantityofGood, which keeps the illegal goods check and the error messages); at the sell screen it sells all of the
; good the prompt is for (the key A there sells the whole hold, sell_all.asm).
    pop hl                              ; the row handler
    push hl
    call bmBottom
    pop hl
    push hl
    call getInputForFunctionHL
    pop de                              ; DE = the row handler (the flags of the input stay)
    ret nc                              ; a quantity was typed and bought or sold
    cp "Y"
    scf                                 ; the carry the other keys came back with (cp "Y" clears it for a key above Y: Esc and some letters would count as done)
    ret nz                              ; 1 = ask again, 2 = next good, other keys leave (A at the sell screen: sell all), as before
    ld hl,buyQuantityofGood
    and a
    sbc hl,de
    jr z,bmBuyMax
    ld hl,(SCREEN+0x2FF6)               ; the sell screen: all of this good
    ld a,(hl)
    ld (todo_storestringnumber),a
    jp sellQuantityofGood
bmBuyMax:
    call snapshot_trade_state           ; the error tokens restore the state: take the snapshot before any of them can run
    ld hl,(SCREEN+0x2FFA)
    ld c,(hl)                           ; C = the limit so far: the stock
    call todoReturnPressed              ; carry: this good is counted in tonnes
    jr nc,bmHeld
    ld a,(cargoSpaceFree)
    cp c
    jr nc,bmHeld
    ld c,a                              ; free hold space
bmHeld:
    ld hl,(SCREEN+0x2FF6)
    ld a,(hl)
    cpl                                 ; 255 - held
    cp c
    jr nc,bmCount
    ld c,a
bmCount:
    ld a,c
    and a
    jp z,errorforNotEnoughCapacity      ; nothing fits
    ld b,0                              ; B = the units we can pay for
bmPay:
    ld a,b
    cp c
    jr z,bmDone
    ld hl,(SCREEN+0x2FF8)
    ld e,(hl)
    inc hl
    ld d,(hl)
    push bc
    call tryPayForGood
    pop bc
    jr c,bmDone
    inc b
    jr bmPay
bmDone:
    call restore_trade_state
    ld a,b
    and a
    jp z,errorforNotEnoughCash
    ld (todo_storestringnumber),a
    jp buyQuantityofGood

bmBottom:                               ; the prompt "Quantity?" on row 21 and, on row 22, the cash and the free hold ("761926.4 - 23t")
    call clrLine0x15
    ld a,1
    ld (todoSomePrintFlag),a
    ld hl,bmTxt
bmPr:
    ld a,(hl)
    and a
    jr z,bmPrEnd
    push hl
    call printString                    ; capitals print as themselves, the game lowercases after the first letter
    pop hl
    inc hl
    jr bmPr
bmPrEnd:
    ld a,"?"
    call CallprintString
    call bmMoney
    ld a,1
    ld (todoSomePrintFlag),a            ; the lowercase t above must not leave the next good's name in lowercase
    ld hl,0x150A                        ; the cursor on the prompt row, two cells behind the "?": the typed quantity goes there (cashHome put it at the start of the row, over the Q)
    ld (charXY),hl
    ret
bmMoney:                                ; "12926.4 - 20t": the balance, a dash and the free hold in a field of 3 columns; the dash and the hold sit at fixed columns, the balance ends at column 23, in front of the dash
    ld hl,0x160C
    ld (charXY),hl
    call getMoneyinHLDE                 ; printed once at column 13 to find where it ends, once more shifted right to end at column 23 (the row is cleared in between)
    ld a,23
    ld hl,charXY
    sub (hl)
    jr z,bmDash
    jr c,bmDash
    push af
    call clrLine0x16
    pop af
    add a,12
    ld l,a
    ld h,0x16
    ld (charXY),hl
    call getMoneyinHLDE
bmDash:
    ld hl,0x1618                        ; the dash at column 25
    ld (charXY),hl
    ld a,"-"
    call CallprintString
    ld hl,0x1619                        ; the free hold from column 26
    ld (charXY),hl
    ld a,3                              ; the free hold is at most 3 digits: a right aligned field of 3
    ld (numberOfDigits),a
    ld a,(cargoSpaceFree)
    call printNumber
    xor a
    ld (todoSomePrintFlag),a            ; the unit is a lowercase t after the number
    ld a,"T"
    jp printString
bmTxt:
    db "QUANTITY",0
