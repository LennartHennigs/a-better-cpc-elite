; Particle explosions (-DPARTICLE_EXPLOSION, needs DIRECT_DRAW). Included by commonxx.asm behind direct_draw.asm, in the permanent free block of bank 2 (&A473-&A57F).
;
; Today a kill is a one frame flash: rings at the cached screen centre (todoDrawExplosions), then the slot is freed. With this switch the slot stays in the exploding state (bit 5 of
; ix+32 set, bit 4 clear) for 256 / PE_STEP frames and a cloud of dots grows around the cached centre, like the explosion cloud of the C64 and BBC versions (DOEXP/PTCLS: random, repeatable
; offsets, size growing with a counter, the number of dots rising to the middle of the life and falling again). The kill accounting (bounty, kill score, mission hook) simply runs when the
; cloud ends. docs/_todo_notes.md "Particle explosions".
;
; Three hooks in common2x.asm (bank 7), all behind IFDEF PARTICLE_EXPLOSION:
;   update loop, bit 5 alone:   call peHold in place of res 5,(ix+32)    (does not return while the cloud lives: it ends the slot's turn)
;   todoDrawExplosions, start:  call peDrawAll                            (the clouds of all slots)
;   todoDrawExplosions, rings:  call peStart in place of res 4,(ix+32)    (starts the cloud of a slot that was drawn this frame)
; The cloud state lives in orientation bytes of the dead ship: ix+9 = counter, ix+10 = a signature (a ship that exploded while it was off the view got no cloud and the counter is not
; valid; a chance of 1 in 256 that its orientation byte looks like the signature costs it a cloud of stray dots).
; The centre is the one the rings use: ix+28 = x magnitude, ix+29 = y magnitude (todoDrawExplosions loads them as one word into circleOffsetY/circleOffsetXlo: low byte first), ix+30 bit 0 = x right of the centre, bit 1 = y above it (circle code: x = &80 +- xmag, y = &40 -+ ymag).
PE_STEP     equ 20              ; counter step per frame: 13 frames of cloud
PE_SIG      equ 0xA0              ; the signature in ix+10: PE_SIG + the view the ship died in (Viewdirection, 0 to 3)
peCX        equ DD_FILLVARS + 0x40      ; the cloud's variables sit in the hull fill's variable page (flight only, free from +0x40)
peCY        equ DD_FILLVARS + 0x41
peX         equ DD_FILLVARS + 0x42
peSeed      equ DD_FILLVARS + 0x43
    ASSERT peCX >= DD_PIECES + 12, "the cloud's variables run into the hull fill's variables"

peStart:
    res 4,(ix+32)
    xor a
    ld (ix+9),a
    ld a,(Viewdirection)
    or PE_SIG                   ; the cloud belongs to the view of the kill: peDrawAll draws it in that view only
    ld (ix+10),a
    ret

peHold:                         ; A = 0 on entry (the caller's sub 0x20), IX = the slot, 2 bytes of caller's return address on the stack
    ld a,(ix+10)
    and 0xFC
    cp PE_SIG
    jr nz,peEnd
    ld a,(ix+9)
    add a,PE_STEP
    ld (ix+9),a
    jr c,peEnd
    pop hl                      ; the cloud lives on: this entity's turn is over (the code after the call is the kill accounting)
    jp LAB_ram_51fb
peEnd:
    xor a                       ; the slot ends as before (res 5, accounting); bit 5 gone, so peDrawAll draws nothing more
    res 5,(ix+32)
    ret

peDrawAll:
    ld ix,sEntityxlo
    ld b,8
peSlot:
    push bc
    ld a,(ix+34)
    and a
    jr z,peNext                 ; a slot whose energy went to 0 (a hit, a cleaned slot) draws no more
    bit 5,(ix+32)
    jr z,peNext
    ld a,(Viewdirection)
    or PE_SIG
    cp (ix+10)                  ; the signature of a cloud started in this view
    call z,peCloud
peNext:
    pop bc
    ld de,0x0027
    add ix,de
    djnz peSlot
    ret

; One cloud: IX = the slot. The dots come from a xorshift generator (shifts 1, 1, 2: period 255) that starts from the slot's address every frame, so the pattern is the same each frame
; and only its size changes.
peCloud:
    ld a,(ix+30)
    rra
    ccf                         ; carry = the centre is left of the middle
    ld a,0x80
    ld b,(ix+28)
    call peAdd
    ret c                       ; centre beyond the screen: no cloud
    ld (peCX),a
    ld a,(ix+30)
    rra
    rra                         ; carry = the centre is above the middle
    ld a,0x40
    ld b,(ix+29)
    call peAdd
    ret c
    ld (peCY),a
    ld c,(ix+9)                 ; counter
    ld a,c
    srl a
    srl a
    inc a
    ld e,a
    ld d,0                      ; DE = the size of the cloud, kept for all the dots (nothing below changes DE)
    ld a,c
    add a,a
    sbc a,a
    xor c                       ; the counter, inverted in the second half of the life
    rrca
    and 0x38
    or 8                        ; 8, 24, 40 or 56 dots: 1 to 7 (odd) times 8
    ld b,a
    push ix
    pop hl
    ld a,l
    or 1
    ld (peSeed),a
peDot:
    push bc
    ld hl,peCX
    ld bc,0x09F6                ; columns 9 to 245
    call peAxis
    jr c,peOut
    ld (peX),a
    ld hl,peCY
    ld bc,0x017E                ; rows 1 to 125
    call peAxis
    jr c,peOut
    call DD_SCRROW              ; HL = the start of pixel line A (BC kept)
    ld a,(peX)
    ld c,a
    rrca
    rrca
    and 0x3F
    add a,l
    ld l,a
    ld a,c
    and 0x03
    ld b,a
    ld a,0x88
    jr z,peSet
peRot:
    rrca
    djnz peRot
peSet:
    cpl
    and (hl)                    ; both planes cleared: pen 0, the colour of the stars (the view's background is pen 1)
    ld (hl),a
peOut:
    pop bc
    djnz peDot
    ret

; peAdd (A = base +- B, carry in: subtract, carry out: left the 0-255 range) lives in commonxx.asm behind cdlRange: the permanent block here is full

; One coordinate of a dot: HL = the centre byte, B = lowest, C = highest + 1 allowed. Out: A, carry set = off the view
peAxis:
    push bc
    push hl
    call peRnd                  ; the random byte and, falling into peOff, A = |offset|, carry = negative
    ld b,a
    pop hl
    ld a,(hl)
    call peAdd
    pop bc
    ret c
    cp b
    ret c
    cp c
    ccf
    ret

peRnd:
    ld a,(peSeed)
    ld c,a
    add a,a
    xor c
    ld c,a
    srl a
    xor c
    ld c,a
    add a,a
    add a,a
    xor c
    ld (peSeed),a                 ; falls into peOff (A = the new random byte)

; A = random byte, DE = size -> A = |offset| = (A & &7F) * size / 128, carry = the top bit of A (the sign)
peOff:
    add a,a
    push af
    ld hl,0
    ld b,8
peMul:
    add hl,hl
    rla
    jr nc,peMs
    add hl,de
peMs:
    djnz peMul
    pop af
    ld a,h
    ret

; Runs the hull fill of hullDrawTail (direct_draw.asm) with IY kept: the fill module changes IY, and the ship draw reads the gun vertex from the blueprint pointer in IY after hullDraw
; (without this the enemy laser started at a random vertex). Placed here because bank 2 has no free byte at the fixed addresses before it; 8 bytes, the free slot up to &A580.
hullFillKeepIY:
    push iy
    call DD_FILLMOD
    pop iy
    ret
peEnd2:
    ASSERT peEnd2 <= 0xA580, "explode.asm runs into the docked disc stack (&A580-&A5FF)"
