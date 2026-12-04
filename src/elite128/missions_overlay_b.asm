; Buy overlay B (BUY_MAX, slot 6 of the overlay block, loaded by jobOverlay with A = "P"): the quantity prompt of the buy screen, with the A key = buy the most.
; Called from MarketBuyGoods in place of `ld hl,buyQuantityofGood / call getInputForFunctionHL` and returns what that call returned (nc: bought, carry: A = 1 ask again, 2 next good, any other key
; leaves the screen). The key A used to leave the screen; now it buys as many units as stock, free hold space (goods counted in tonnes), room for the held amount (at most 255) and cash allow:
; the limit is found first, then tryPayForGood is called per unit between snapshot_trade_state and restore_trade_state (a dry run), and the count goes through buyQuantityofGood, which keeps the
; illegal goods check and the error messages. Nothing fits: the error tokens of the stock buy (capacity, cash).
    IFDEF BUY_LIST
    jp blList                           ; entered from MarketBuyGoods: the numbered list; bmPrompt below is its quantity prompt
    ENDIF
bmPrompt:
    ld hl,bmBuyDigit
    call getInputForFunctionHL
    ret nc                              ; a quantity was typed and bought
    cp "A"
    ret nz                              ; 1 = ask again, 2 = next good, other keys leave, as before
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
bmBuyDigit:                             ; the row handler of the quantity prompt: the stock buy, but a digit that cannot start a two-digit quantity finishes at once (no Return), as
    call buyQuantityofGood              ; the equipment screen does: a second digit is possible only when 10 x the digit does not exceed the stock before this purchase
    ret c                               ; an error: as before
    ld a,(todo_storestringnumber)
    ld b,a
    add a,a
    add a,a
    add a,b
    add a,a                             ; 10 x the digit (only the first digit matters: a two-digit quantity ends the prompt anyway)
    ld c,a
    ld a,(BYTE_ram_0a3b)                ; the stock before the purchase (snapshot_trade_state)
    cp c
    ret nc                              ; 10 x digit <= stock: wait for a second digit or Return
    and a
    pop hl                              ; no second digit possible: drop the return into getInputForFunctionHL, its caller gets no carry
    ret
    IFDEF BUY_LIST
; The numbered buy list (BUY_LIST): MarketBuyGoods jumps here after its headline instead of walking the goods one prompt at a time. Every good in stock is a row with the number
; at the right margin (the first column; row n is good n - 1, a good out of stock keeps its row with a dash and its number beeps when chosen). The prompt takes the number like the equipment screen does (2 to 9 at once, a 1 waits
; for a second digit or Return when there are ten rows or more: blDigit), then the quantity prompt of the chosen good (bmPrompt: digits, A = the most, 1 = ask again after an error). A purchase redraws the whole screen
; (jp MarketBuyGoods: the stock, the holds and the cash have changed), Return at the quantity goes back to the list, any other key at the number leaves for the Inventory.
blList:
    call blHeader                       ; the stock headline is not printed (MarketBuyGoods skips it with BUY_LIST): this one has the columns moved
    ld hl,0x0400
    ld (charXY),hl                      ; the first row: row 4 (the title is on row 1; the column headline is left out for now: the stock one has the stock's columns)
blRow:
    ld hl,(SCREEN+0x2FF6)
    inc hl
    ld (SCREEN+0x2FF6),hl               ; the hold pointer steps as in the stock loop (storedByteVariable is 0 from setPointerstoBeginofInventories)
    xor a
    call blCol
    ld a,2
    ld (numberOfDigits),a
    ld a,(storedByteVariable)
    inc a
    call printNumber                    ; the row number in the first column: the good's number plus one, so a number stays the same good (empty rows stay, with a dash)
    ld a,3
    call blCol
    call blRowPrint                     ; name, unit, price, stock; the cursor goes to the next line
    ld hl,storedByteVariable
    inc (hl)
    ld a,(hl)
    cp 0x11
    jr c,blRow
blAsk:
    call clrLineCash                    ; the prompt line (the cash stays at its right)
    ld hl,blText
    call blPrint
    ld a,"?"
    call CallprintString
    call snapshot_trade_state           ; the second digit of a number runs restore_trade_state (it undoes the first digit's trade): with this snapshot it changes nothing
    ld hl,blDigit
    call getInputForFunctionHL
    jp c,Inventory                      ; Return, Esc or another key: leave
    ld a,(todo_storestringnumber)
    cp 0x12
    jr nc,blAsk                         ; no such row
    dec a
    ld e,a                              ; E = the good (the number was 1 to 17)
    ld d,0
    ld hl,0x3915
    add hl,de
    ld a,(hl)
    and a
    jr z,blEmpty                        ; nothing of it for sale
    ld a,e
    ld (storedByteVariable),a
    ld hl,0x38E2
    add hl,de
    ld (SCREEN+0x2FF6),hl               ; hold, stock and price pointers of that good (the stock loop leaves them there after its increments)
    ld hl,0x3915
    add hl,de
    ld (SCREEN+0x2FFA),hl
    ld hl,0x3E2C
    add hl,de
    add hl,de
    ld (SCREEN+0x2FF8),hl
blQty:
    call printInputQuestionforQuantity
    call bmPrompt
    jr nc,blBought
    cp 0x01
    jr z,blQty                          ; an error message was shown: ask again
    jp MarketBuyGoods                   ; Return, Esc: back to the list
blBought:
    call printWithTokens03n07           ; the message and the pause of the stock loop
    jp MarketBuyGoods
blEmpty:
    call sfxForKeyInput                 ; just a beep, then the prompt again
    jr blAsk
blDigit:                                ; the row handler after a digit (as eqDigitHandler): a 1 waits for a second digit or Return (rows 10 to 17), any other digit finishes at once
    ld a,(todo_storestringnumber)
    cp 1
    ret z                               ; no carry: wait for the second digit
    and a
    pop hl                              ; drop the return into getInputForFunctionHL: its caller gets no carry
    ret
blCol:                                  ; the cursor to column A of its row
    ld hl,(charXY)
    ld l,a
    ld (charXY),hl
    ret
blRowPrint:                             ; askBuyGood with the columns moved right (the number takes the first three): the tab tokens of the stock row are fixed columns, a name of 12
    ld a,(storedByteVariable)           ; letters would run into them
    add a,0xD0
    call printString
    ld a,16
    call blCol
    call parseStoredToken               ; the unit
    ld a,18
    call blCol
    ld hl,(SCREEN+0x2FF8)
    inc hl
    inc hl
    ld (SCREEN+0x2FF8),hl
    ld e,(hl)
    inc hl
    ld d,(hl)
    ex de,hl
    scf
    ld a,4
    ld (numberOfDigits),a
    call todo_SomethingwithDigits       ; the price
    ld a,24
    call blCol
    ld hl,(SCREEN+0x2FFA)
    inc hl
    ld (SCREEN+0x2FFA),hl
    ld a,(hl)
    and a
    jr nz,blStock
    ld a,"-"
    jp CallprintString                  ; no stock: a dash, which ends the line itself (askBuyGood does the same and the market screen shows no blank lines)
blStock:
    ld a,2
    ld (numberOfDigits),a
    ld a,(hl)
    call printNumber                    ; the stock and its unit
    call parseStoredToken
    jp placeCursor
blHeader:                               ; the headline of the stock screen with the columns moved right (name 3, unit 16, price 18 (the field is five wide), stock 24: the names take up to column 14, the headline ends at column 30): table of row, column, text
    ld hl,blHdr
blHl:
    ld a,(hl)
    inc hl
    and a
    jr z,blHdrEnd
    ld d,a
    ld e,(hl)
    inc hl
    ex de,hl
    ld (charXY),hl                      ; H = row, L = column
    ex de,hl
    call blPrintCaps
    inc hl
    jr blHl
blHdrEnd:
    xor a
    ld (todoSomePrintFlag),a            ; the capital flag stays set after the last letter
    ld a,0x08
    jp printString                      ; token 8 ends the capitals of the title box style (the cargo job screens do the same after their title), so the rows print in regular case
blHdr:
    db 1,1,"BUY CARGO",0
    db 0
blPrintCaps:                            ; the text at HL in capitals: the flag that asks for a capital is set before every letter (the printer lowercases letters after the first)
    ld a,(hl)
    and a
    ret z
    ld a,1
    ld (todoSomePrintFlag),a
    ld a,(hl)
    push hl
    call printString
    pop hl
    inc hl
    jr blPrintCaps
blPrint:                                ; the text at HL, zero terminated
    ld a,(hl)
    and a
    ret z
    push hl
    call printString                    ; capital letters print as themselves (lowercase codes are text tokens): the text is in capitals, the game lowercases after the first letter
    pop hl
    inc hl
    jr blPrint
blText:
    db "NUMBER",0
    ENDIF
