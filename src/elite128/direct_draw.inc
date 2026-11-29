; Fixed entry points of direct_draw.asm (assembled in commonxx.asm at &A000, behind IFDEF DIRECT_DRAW) for the files that cannot see its labels (common2x.asm).
; direct_draw.asm asserts that its labels sit at these addresses. Constants only, no bytes: harmless when DIRECT_DRAW is off.
DD_SCRROW   equ 0xA000      ; HL = start of pixel line A (byte column 0) in the screen bank at &4000; keeps BC
DD_YSTEP    equ 0xA020      ; the line plotter's y step: one pixel line down or up, as patched by manipulate_drawroutine1/2
DD_YSADD8   equ 0xA021      ; the opcode byte (add a,n / sub n) of its first step
DD_YSADD40  equ 0xA052      ; the opcode byte of its second step (the character row)
DD_YSINC    equ 0xA056      ; the opcode byte (inc h / dec h) of the carry out of the character row
DD_LINEDOWN equ 0xA080      ; HL moves one pixel line down (the same step as the plotter's, fixed direction); keeps everything else
