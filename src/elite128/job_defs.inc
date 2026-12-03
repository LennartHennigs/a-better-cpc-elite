; Special cargo overlays J, K, L, M (docs/_special_cargo_plan.md): J picks the lines, L shows them, M accepts one, K shows the active job. Each overlay is at most &200 bytes in its slot of RAM bank 5.
; Runs from mxOverlayBase, copied from RAM bank 5 by jobOverlay (commonxx.asm). Model and numbers: tools/special_cargo_model.py (the test compares the menu with it).
; Job state: 7 bytes in the dead saved-sun bytes jobState = &3928: destination x, y, jumpCounter low byte at acceptance, reward byte (x 10 Cr; bit 7 = illegal), check byte
; (x xor y xor start xor reward xor &A5; it rejects the default sun bytes and old saves), then the jumps m the tank needs (the speed bonus at delivery) and the tons the job holds.
; Scratch while the menu runs: the docked disc stack area &A580 (88 bytes; no disc call happens in the menu).
jobState    equ 0x3928
jobRecs     equ 0xA580                  ; 9 records of 8 bytes: whole LY, legality (0 = legal), the system's 6 seed bytes
jobNew      equ jobRecs + 72            ; the record being inserted
jobN        equ jobNew + 8              ; lines wanted
jobCnt      equ jobN + 1                ; lines found
jobSkip     equ jobCnt + 1              ; systems still to skip before the next line
jobJ        equ jobSkip + 1
jobM        equ jobSkip                 ; scratch of jobPrice (job_reward.inc): the jumps the tank needs; J has finished with jobSkip
jobLeg      equ jobJ                    ; and the legality
jobSel      equ jobJ + 1                ; line being printed / the line chosen
jobTab      equ 0xA5D8                  ; price pass (overlay Q): 4 bytes per line: reward byte, tons + 32 x jumps m, cost low, cost high (tenths of a credit); ends at &A5FB
jobAsk      equ 0xA5FC                  ; 1: L only asks again (after an error line), without drawing the list
jobT        equ 0xA5FD                  ; scratch of jobPriceRec: the tons
jobDist     equ 0xA5FE                  ; the whole light years
jobF        equ 0xA5FF                  ; the pay spread f
cargoFree   equ 0x38F3                  ; free hold tons (stock cargoSpaceFree)
bayFlag     equ 0x38FB                  ; non-zero: large cargo bay (hold 35 t, else 20 t)
