; Hairline, first part on disk: loading action while Sparkle loads the demo.
;
; Sparkle (Sparta/OMG, BSD-3, see licenses/Sparkle-LICENSE.txt) loads this as bundle 0
; and jumps here with interrupts off and $01 = $35. The screen goes off so the whole
; picture is border colour, and a raster interrupt changes that colour every few lines:
; tape-loader stripes. Meanwhile the main code loads bundle 1, the demo itself. Then the
; drive is reset (the demo switches VIC banks through $dd00, which the loader also uses)
; and the demo starts.
!cpu 6510
!to "build/stage1.prg", cbm

Sparkle_SendCmd  = $17a
Sparkle_LoadNext = $21c
DEMO   = $080d          ; start of proto/02_sketch/sketch.asm
seed   = $05            ; Sparkle uses $02-$04

* = $cc00
start   sei
        lda #$35
        sta $01
        lda #$7f
        sta $dc0d
        sta $dd0d
        lda $dc0d
        lda $dd0d
        lda #$0b                ; screen off: the whole picture is border colour
        sta $d011
        lda #0
        sta $d015
        sta $d020
        lda #$a7
        sta seed
        lda #<irq
        sta $fffe
        lda #>irq
        sta $ffff
        lda #<nmi
        sta $fffa
        lda #>nmi
        sta $fffb
        lda #20
        sta $d012
        lda #1
        sta $d01a
        lda #$ff
        sta $d019
        cli
        jsr Sparkle_LoadNext    ; the demo
        sei
        lda #0
        sta $d01a
        lda #$ff
        sta $d019
        sta $d020               ; (light grey for a moment; the demo sets black)
        lda #$ff                ; reset the drive: the loader is no longer needed
        jsr Sparkle_SendCmd
        lda $dd02               ; the loader drives the bus through $dd02; make the two
        ora #$03                ; VIC bank bits of $dd00 outputs again for the demo
        sta $dd02
        jmp DEMO

; One stripe: a new colour, and the next interrupt 2 to 9 lines further down.
irq     pha
        txa
        pha
        lda $01
        pha
        lda #$35
        sta $01
        lda #$ff
        sta $d019
        lda seed                ; 8-bit LFSR
        asl
        bcc +
        eor #$1d
+       sta seed
        and #$0f
        tax
        lda stripes,x
        sta $d020
        lda seed
        lsr
        lsr
        lsr
        lsr
        and #7
        clc
        adc #2
        adc $d012
        bcs +
        cmp #250
        bcc ++
+       lda #8                  ; past the bottom: start again at the top
++      sta $d012
        pla
        sta $01
        pla
        tax
        pla
nmi     rti

stripes !byte 6, 14, 3, 1, 7, 13, 5, 0, 2, 10, 8, 15, 4, 12, 11, 9
