; Buy overlay B (BUY_MAX, slot 6 of the overlay block, loaded by jobOverlay with A = "P"): the quantity prompt of the buy screen, with the A key = buy the most.
; Called from MarketBuyGoods in place of `ld hl,buyQuantityofGood / call getInputForFunctionHL` and returns what that call returned (nc: bought, carry: A = 1 ask again, 2 next good, any other key
; leaves the screen). The key A used to leave the screen; now it buys as many units as stock, free hold space (goods counted in tonnes), room for the held amount (at most 255) and cash allow:
; the limit is found first, then tryPayForGood is called per unit between snapshot_trade_state and restore_trade_state (a dry run), and the count goes through buyQuantityofGood, which keeps the
; illegal goods check and the error messages. Nothing fits: the error tokens of the stock buy (capacity, cash).
    ld hl,buyQuantityofGood
    call getInputForFunctionHL
    ret nc                              ; a quantity was typed and bought
    cp "A"
    scf                                 ; the carry the other keys came back with (cp "A" clears it for a key above A: Esc and the letters would count as a purchase)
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
