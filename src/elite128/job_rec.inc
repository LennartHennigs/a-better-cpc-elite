; Special cargo overlays: A = line index -> HL = its record in the scratch table.
jobRecAddr:                             ; A = index -> HL = record address
    push de
    ld l,a
    ld h,0
    add hl,hl
    add hl,hl
    add hl,hl
    ld de,jobRecs
    add hl,de
    pop de
    ret


jobTabAddr:                             ; A = index -> HL = its 4-byte price table entry
    push de
    add a,a
    add a,a
    ld e,a
    ld d,0
    ld hl,jobTab
    add hl,de
    pop de
    ret
