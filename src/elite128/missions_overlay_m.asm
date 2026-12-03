; Special cargo overlay M: accept line jobSel: take the cost, raise the legal status for an illegal job, store the job, then show it (K).
    INCLUDE "job_defs.inc"
    ld a,(jobSel)
    call jobRecAddr
    call jobPriceRec
    ld c,a                              ; C = reward byte, HL = the cost
    push bc
    call jobCharge                      ; takes BC when the borrow comes from the thousands
    pop bc
    jr nc,jobPaid
    ld hl,txtPoor
    call jobText
    call mxWaitForKeypress
    jp Inventory
jobPaid:
    ld a,(jobSel)
    call jobRecAddr
    inc hl
    ld a,(hl)                           ; legality
    and a
    jr z,jobLegalJob
    set 7,c
    ld hl,legalStatus
    add a,(hl)
    jr nc,jobRaise
    ld a,255
jobRaise:
    ld (legalStatus),a
jobLegalJob:
    ld a,(jobSel)
    call jobRecAddr
    inc hl
    inc hl
    inc hl
    ld a,(hl)                           ; y = seed byte 1
    inc hl
    inc hl
    ld b,(hl)                           ; x = seed byte 3
    ld hl,jobState
    ld (hl),b
    inc hl
    ld (hl),a
    xor b
    ld d,a
    inc hl
    ld a,(jumpCounter)
    ld (hl),a
    xor d
    ld d,a
    inc hl
    ld (hl),c
    ld a,c
    xor d
    xor 0xA5
    inc hl
    ld (hl),a
    ld a,(jobM)
    ld (jobState+5),a                   ; the jumps the tank needs: the speed bonus at delivery
    ld a,"K"
    jp jobOverlay
    INCLUDE "job_text.inc"
    INCLUDE "job_rec.inc"
    INCLUDE "job_reward.inc"
    INCLUDE "job_charge.inc"
txtPoor:    db 0x09,0x09,"NOT ENOUGH CASH",0
    ASSERT $ <= mxOverlayBase + 0x200
