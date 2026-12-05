; Special cargo overlays J to O and Q (docs/_special_cargo_plan.md): J picks the lines, Q prices them, L shows them, M accepts one, K shows the active job, N pays or fails it at every docking, O adds it to the commander page and the Inventory. Each overlay is at most &200 bytes in its slot of RAM bank 5.
; Runs from mxOverlayBase, copied from RAM bank 5 by jobOverlay (commonxx.asm). Model and numbers: tools/special_cargo_model.py (the test compares the menu with it).
; Job state: 7 bytes in the dead saved-sun bytes jobState = &3928: destination x, y, jumpCounter low byte at acceptance, reward byte (x 10 Cr; bit 7 = illegal), check byte
; (x xor y xor start xor reward xor &A5; it rejects the default sun bytes and old saves), then the jumps m the tank needs (the speed bonus at delivery) and the tons the job holds.
; Scratch while the menu runs: the docked disc stack area &A580 (88 bytes; no disc call happens in the menu).
jobState    equ 0x3928                  ; (the saved sun position has 9 bytes, &3928-&3930: two are still free)
jobJumps    equ jobState + 5            ; the jumps m the tank needs
jobTons     equ jobState + 6            ; the tons the job holds
jobSeed     equ 0x3D28                  ; the working galaxy seed: word 0 (y in its high byte), word 1 (x in its high byte), word 2
jobRecs     equ 0xA580                  ; 9 records of 8 bytes: whole LY, legality (0 = legal), the system's 6 seed bytes
jobNew      equ jobRecs + 72            ; the record being inserted
jobN        equ jobNew + 8              ; lines wanted
jobCnt      equ jobN + 1                ; lines found
jobSkip     equ jobCnt + 1              ; systems still to skip before the next line
jobJ        equ jobSkip + 1
jobM        equ jobSkip                 ; scratch of jobPrice (job_reward.inc): the jumps the tank needs; J has finished with jobSkip
jobLeg      equ jobJ                    ; and the legality
jobSel      equ jobJ + 1                ; line being printed / the line chosen
jobTab      equ jobSel + 4              ; price pass (overlay Q): 4 bytes per line: reward byte, tons + 32 x jumps m, cost low, cost high (tenths of a credit); 36 bytes
jobSelChart equ 0xFF                    ; jobSel value that overlay L hands to M for "W at the menu": the chart (a real choice is 0 to 8)
jobAsk      equ jobTab + 36             ; 1: L only asks again (after an error line), without drawing the list
jobT        equ jobAsk + 1              ; scratch of jobPriceRec: the tons
jobDist     equ jobT + 1                ; the whole light years
jobF        equ jobDist + 1             ; the pay spread f
    ASSERT jobF < 0xA600, "the scratch must stay below the disc stack top"
    ASSERT jobTab == 0xA5D8
