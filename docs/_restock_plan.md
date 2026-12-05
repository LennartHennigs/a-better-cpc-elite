# Plan: goods you sell show up in the station's stock (128K, `SELL_RESTOCK`)

Status: plan only (2026-12-05), nothing built.

## What the game does today
- Selling lowers the hold byte of the good and adds the money. The station's quantity for sale is not touched, so the goods you sell are not on the Market screen (8) or the buy list (2) afterwards.
- The original Elite (BBC `TT208`) adds the sold amount to the market stock (a byte per good, at most 255). Prices do not change within a visit, so nothing else moves.

## Where the bytes are
- Hold of good `i` at `&38E2 + i`, market stock of good `i` at `&3915 + i` (hold + `&33`). The sell routine `sellQuantityofGood` (largeaxx.asm) has the hold pointer in `(SCREEN+0x2FF6)` after the decrement, so the stock byte is `(that pointer) + &33`.
- The stock is regenerated on every jump (`GenPriceAndStockEntry1`); it is not saved with the commander. So a restock lasts for the visit only, as in the original.

## The problem: no room in the resident code
- `sellQuantityofGood` sits in the block whose labels are fixed (the laser block pads to `&0CC4`); the sell-all code ends exactly at `mxOverlayBase`; the padding left of the old quantity prompt has about 1 byte spare; the glue has 1.
- So the restock cannot be added to `sellQuantityofGood` itself (about 17 bytes: pointer + &33, add, clamp to 255, store).

## Design
1. **Overlay B owns the sell row handler.** In overlay B (223 of 512 bytes) the entry already receives the row handler in HL. For the sell screen (`HL = sellQuantityofGood`) it pushes `bmSellWrap` instead. `bmSellWrap`: `call sellQuantityofGood`; `ret c` (an error: nothing sold); then stock(i) = min(255, stock(i) + `todo_storestringnumber`); `and a` (carry clear); `ret`. About 25 bytes. This covers typed quantities and the Y key (Y calls the wrapper, not `sellQuantityofGood`).
2. **Sell all (A)** moves into overlay B too: the loop of `sell_all.asm` (it calls `sellQuantityofGood` per good) calls `bmSellWrap` instead, then `jp Inventory`. The resident `sellAllEntry` shrinks to a jump into the overlay (frees a few bytes in the stub). About 30 bytes more in B. The end-of-menu entry of `sellAllEntry` (the `A` that arrives after the last good) goes the same way.
3. Switch `SELL_RESTOCK` in `config.inc` (needs `BUY_MAX`, the overlay); off: the same bytes as today (md5 proof of the four files with the defines removed).

## Open points to check first
- `snapshot_trade_state` / `restore_trade_state` save and restore the stock byte through `(SCREEN+0x2FFA)`. On the sell screen that pointer may be stale: a sell error could restore a wrong byte (an existing quirk). Check with a test (sell more than held), fix inside the wrapper if needed.
- Illegal goods and the job tons: job cargo is not in the hold list, so it never shows up; illegal goods (slaves, narcotics, firearms) are restocked like any other.
- Gameplay: buy back at the same price is possible, as in the original; no new arbitrage because buy and sell prices are the same table.

## Tests (extend `test_buymax128.py`)
- Sell 5 t of Food by typing and by Y: stock before + 5, hold - 5, cash up.
- Cap: stock 250, sell 10: stock 255.
- Sell all (A) with three goods in the hold: each stock up by its hold amount, hold empty.
- Error case: sell more than held: stock unchanged, hold unchanged.
- The Market screen text lists the sold good with its new quantity.

## Cost
- About 55 bytes in overlay B (room: 289), no resident bytes (a few freed), one switch. A day-fraction of work, mostly tests.
