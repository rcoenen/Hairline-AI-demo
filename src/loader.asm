; Hairline loader, first part on disk: loading action while Sparkle loads the demo.
;
; Sparkle (Sparta/OMG, BSD-3, see licenses/Sparkle-LICENSE.txt) loads this as bundle 0
; and jumps here with interrupts off and $01 = $35. The screen goes off so the whole
; picture is border colour, and a raster interrupt changes that colour every few lines:
; tape-loader stripes. Meanwhile the main code loads bundle 1, the demo itself.
; Once it is in, the CPU is free: it follows the beam line by line and closes the stripes
; in from top and bottom until one white line is left at the height of the pen's first
; pixel. The demo opens on that line. Then the drive is reset (the demo switches VIC banks
; through $dd00, which the loader also uses) and the demo starts.
!cpu 6510
!to "build/loader.prg", cbm
!source "build/pen.asm"         ; PENY, from tools/gen_hairline.py

Sparkle_SendCmd  = $17a
Sparkle_LoadNext = $21c
DEMO   = $080d          ; start of src/hairline.asm
TARGET = 51 + PENY      ; raster line of the pen's first pixel
FIRST  = 8              ; stripes use raster lines FIRST..LAST
LAST   = 250

seed    = $05           ; Sparkle uses $02-$04
ytop    = $06           ; while closing: stripes run from ytop to ybot
ybot    = $07
hold    = $08           ; frames the single line has been shown
cur     = $09           ; colour of the current stripe
last    = $0a           ; colour last written to $d020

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
        sta hold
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
        lda #FIRST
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
        lda #FIRST
        sta ytop
        lda #LAST
        sta ybot
        lda #$ff
        sta last

; ------------------------------------------------------------------ closing in, one frame
frame   bit $d011               ; wait for line FIRST of a new frame
        bmi frame
        lda $d012
        cmp #FIRST
        bne frame
        lda ytop                ; move ytop and ybot 3 lines toward the pen's line
        cmp #TARGET
        bcs +
        adc #3
        cmp #TARGET
        bcc ++
        lda #TARGET
++      sta ytop
+       lda ybot
        cmp #TARGET+1
        bcc +
        sbc #3
        cmp #TARGET
        bcs ++
        lda #TARGET
++      sta ybot
+       ldy #0
        ldx #FIRST
lineloop
-       cpx $d012               ; wait until the beam reaches line x (or is past it: a new
        beq +                   ; stripe takes longer than one line)
        bcs -
+
        cpx ytop
        bcc black
        cpx ybot
        beq +
        bcs black
+       lda ytop
        cmp ybot
        bne stripe
        lda #1                  ; the single line
        bne set
stripe  dey                     ; a new stripe every 2 to 9 lines
        bpl keep
        lda seed
        asl
        bcc +
        eor #$1d
+       sta seed
        and #$0f
        tay
        lda stripes,y
        sta cur
        lda seed
        lsr
        lsr
        lsr
        lsr
        and #7
        clc
        adc #1
        tay
keep    lda cur
        jmp set
black   lda #0
set     cmp last                ; only write on a change: every write to a colour register
        beq +                   ; leaves a grey dot on newer VIC-II chips
        sta $d020
        sta last
+        inx
        cpx #LAST+1
        bne lineloop
        lda #0
        cmp last
        beq +
        sta $d020
        sta last
+       lda ytop                ; one line left: show it for 40 frames, then hand over
        cmp ybot
        beq +
        jmp frame
+       inc hold
        lda hold
        cmp #40
        bcs +
        jmp frame
+

        lda #0
        sta $d020
        lda #$ff                ; reset the drive: the loader is no longer needed
        jsr Sparkle_SendCmd
        lda $dd02               ; the loader drives the bus through $dd02; make the two
        ora #$03                ; VIC bank bits of $dd00 outputs again for the demo
        sta $dd02
        jmp DEMO

; ------------------------------------------------------------------ stripes while loading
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
        cmp #LAST
        bcc ++
+       lda #FIRST              ; past the bottom: start again at the top
++      sta $d012
        pla
        sta $01
        pla
        tax
        pla
nmi     rti

stripes !byte 6, 14, 3, 1, 7, 13, 5, 0, 2, 10, 8, 15, 4, 12, 11, 9
