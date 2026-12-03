; Special cargo overlays: print the name of the job's destination (the system with the state's x and y).
jobPrintName:
    call todoGenerateGalaxy
    ld d,0
jobFindName:
    ld a,(jobState)                     ; x and y are read again each round: the seed twist clobbers DE
    ld hl,0x3D2B
    cp (hl)
    jr nz,jobNotThis
    ld a,(jobState+1)
    ld hl,0x3D29
    cp (hl)
    jr nz,jobNotThis
    call name_planet
    ld hl,strTEMPNAME
    jp jobText
jobNotThis:
    push de
    call waggleGalaxy4Times
    pop de
    dec d
    jr nz,jobFindName
    ret
