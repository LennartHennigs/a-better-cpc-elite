; Special cargo overlay Q: the price pass. For every line overlay J chose, compute the reward byte, the tons, the jumps and the cost (job_reward.inc) into the table jobTab, then hand over to L.
    INCLUDE "job_defs.inc"
    xor a
    ld (jobSel),a
    ld (jobAsk),a
jobQLoop:
    ld a,(jobCnt)
    ld hl,jobSel
    cp (hl)
    jr z,jobQDone
    ld a,(hl)
    call jobRecAddr
    call jobPriceRec                    ; A = reward byte, HL = cost
    push hl
    ld c,a
    ld a,(jobSel)
    call jobTabAddr
    ld (hl),c
    inc hl
    ld a,(jobM)
    add a,a
    add a,a
    add a,a
    add a,a
    add a,a                             ; m x 32
    ld b,a
    ld a,(jobT)
    or b
    ld (hl),a
    inc hl
    pop de
    ld (hl),e
    inc hl
    ld (hl),d
    ld hl,jobSel
    inc (hl)
    jr jobQLoop
jobQDone:
    ld a,"L"
    jp jobOverlay
    INCLUDE "job_rec.inc"
    INCLUDE "job_tab.inc"
    INCLUDE "job_reward.inc"
    ASSERT $ <= mxOverlayBase + 0x200
