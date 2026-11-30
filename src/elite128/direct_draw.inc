; Fixed entry points of direct_draw.asm (assembled in commonxx.asm at &A000, behind IFDEF DIRECT_DRAW) for the files that cannot see its labels (common2x.asm).
; direct_draw.asm asserts that its labels sit at these addresses. Constants only, no bytes: harmless when DIRECT_DRAW is off.
DD_SCRROW   equ 0xA000      ; HL = start of pixel line A (byte column 0) in the screen bank at &4000; keeps BC
DD_YSTEP    equ 0xA011      ; the line plotter's y step: one pixel line down or up, as patched by manipulate_drawroutine1/2
DD_YSADD8   equ DD_YSTEP + 1 ; the opcode byte (add a,n / sub n) of its first step
DD_YSADD40  equ 0xA043      ; the opcode byte of its second step (the character row)
DD_YSINC    equ 0xA047      ; the opcode byte (inc h / dec h) of the carry out of the character row
DD_LINEDOWN equ 0xA049      ; HL moves one pixel line down (the same step as the plotter's, fixed direction); keeps everything else
; The hull fill (fillhull.asm, fill.asm): its tables, variables, record buffer and module in RAM bank 2, and where its image waits in bank 6. All files that need an address include this.
DD_FILLVARS equ 0xA600      ; the module's variables (V_X0 ... V_S2)
DD_FILLTAB  equ 0xA700      ; the 16 table pages of bank 6 &5000-&5FFF, copied here: XL, XR, column, two masks, 4 quarter squares, 2 reciprocals, 2 row, 3 edge block
DD_FILLEDB  equ DD_FILLTAB + 0xD00      ; the edge block (generated code): its first bytes and its ret are the signature of a valid install
DD_RECBUF   equ 0xB700      ; the record of the hull being drawn, copied by fillFetch (at most 0x100 bytes)
DD_FILLMOD  equ 0xB800      ; the hull fill module, copied from bank 6
DD_FILLIMG  equ 0x4840      ; its image in bank 6: behind the 0x240 bytes of the spawn module that bankInit copies to &4600
DD_FILLSLOT equ 0x340       ; bytes reserved for the module (and copied); tools/build_dsk128.py checks the image against it
DD_CLIPLINE equ 0xA19B     ; the exact line clip (ddClipLine): SUB_ram_7c45 in common2x.asm jumps here instead of pushing DE, HL, BC
DD_CLIPCONT equ 0xFB58     ; ddClipCont in common2x.asm (bank 7): where ddClipLine goes on; common2x.asm asserts the address
