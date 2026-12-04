; Test-loop proof: sets the border colour and nothing else.
!cpu 6510
!to "build/border.prg", cbm
* = $0801
        !byte $0b,$08,$0a,$00,$9e,$32,$30,$36,$31,$00,$00,$00  ; 10 SYS2061
* = $080d
        lda #$05        ; green
        sta $d020
-       jmp -
