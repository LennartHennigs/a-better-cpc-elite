; The line drawing proper, from the entry for a line with both ends on the view (todo_drawJumpEntrypoint1) to the two routines that patch the drawing code (manipulate_drawroutine1/2).
; Shared by both builds: with -DEXACT_CLIP (../elite/exactclip.inc) it follows the new clip, without it it follows the stock entry logic; its bytes are the same either way, only the address differs.
todo_drawJumpEntrypoint1:
    pop bc
    pop hl
    pop de
    ld b,c
    call todo_calculationstuff
    call CalcPointAdressinBitmap
    inc h
    inc l
    ld d,b
    bit 4,b
    ld a,l
    jr z,todo_drawJumpEntrypoint2
    ld a,h
todo_drawJumpEntrypoint2:
    exx
    cp 0x02
    jr nc,LAB_ram_7cec
    ld a,0x02
LAB_ram_7cec:
    dec a
    ld d,a
    exx
    ld a,d
    and 0x1C
    cp 0x0E
    jr nc,manipulate_drawroutine2
    cp 0x06
; Patches the line-drawing code (opcode and address bytes) to suit the line's length and slope
manipulate_drawroutine1:
    jr nc,LAB_ram_7d06
    cp 0x02
    ld hl,0x012D
    ld de,0xC624
    jr c,smc_md1_patchcommands
    jr LAB_ram_7d10
LAB_ram_7d06:
    cp 0x0A
    ld hl,0x092C
    ld de,0xC624
    jr c,smc_md1_patchcommands
LAB_ram_7d10:
    set 4,d
    inc e
smc_md1_patchcommands:
    ld a,h
    ld (0x81B8),a
    ld (0x81EB),a
    ld a,l
    ld (dvgetscrbyte),a
    ld (dh2SetnextByteadr),a
    ld a,d
    ld (smc_dvpatchadr5),a
    ld (smc_dhpatchadr6),a
    ld a,e
    ld (smc_dvpatchadr7),a
    ld (dh2nextPixellineBlock),a
    exx
    ld a,(flagDrawLaserline)
    and a
    jp nz,LAB_ram_803d
    jp drawVerticals
manipulate_drawroutine2:
    cp 0x16
    jr nc,LAB_ram_7d4a
    cp 0x12
    ld hl,0xC624
    ld de,0x012D
    jr c,smc_md2_patchcommands
    jr LAB_ram_7d54
LAB_ram_7d4a:
    cp 0x1A
    ld hl,0xC624
    ld de,0x092C
    jr c,smc_md2_patchcommands
LAB_ram_7d54:
    set 4,h
    inc l
smc_md2_patchcommands:
    ld a,h
    ld (dh1nextPixelline),a
    ld (dh3nextPixelline),a
    ld a,l
    ld (dh1nextPixellineBlock),a
dat_7F02:
    ld (dh3nextPixellineBlock),a
    ld a,d
    ld (0x81D7),a
    ld (0x820D),a
    ld a,e
    ld (dh1SetnextByteadr),a
dat_7F10_2:
    ld (dh3SetnextByteadr),a
    exx
    ld a,(flagDrawLaserline)
    and a
    jp nz,gotodrawHPB3
    jp drawHorizontals
lineDrawCoreEnd:
