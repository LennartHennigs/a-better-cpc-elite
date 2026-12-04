; Special cargo overlays L, M and Q: A = line index -> HL = its 4-byte entry of the price table.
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
