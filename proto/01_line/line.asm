; Prototype 1: one unbroken line, one height per pixel column, double buffered.
; Scene 0 = horizon (gentle, slope <= 1, fast path). Scene 1 = waveform (any slope).
; Border is red while the CPU is drawing. Bottom row: cycles (sampled) / worst in
; this scene / video frames per update (1 = 50 fps, 2 = 25 fps).
;
; Layout: 3 bands of 6 char rows, each with its own charset. Band b uses char
; 6b+6c+r at column c, so a pixel lives at  CS + 48c + y + $800*b  (y = 0..143).
; Inside a band a whole pixel column is linear in y.
!cpu 6510
!to "build/line.prg", cbm

CS0 = $6000             ; VIC bank 1, screen $4000
CS1 = $e000             ; VIC bank 3, screen $c000
H0  = $3000             ; heights, 320 bytes (H0-1 = copy of H0)
H1  = $3200
SCENELEN = 300          ; updates per scene

p     = $02
cur   = $04
hbase = $05
ptr1  = $06
ptr2  = $08
ready = $0a
disp  = $0b             ; buffer being shown
scene = $0c
tick  = $0d             ; 16 bit
vb    = $0f
vbshow= $10
ph1   = $11
ph2   = $12
el    = $13             ; 24 bit elapsed
worst = $16             ; 24 bit
num   = $19             ; 24 bit
drawn0= $1c             ; how buffer n was last drawn (0 fast, 1 slow)
drawn1= $1d
lev   = $1e
tmp   = $1f

* = $0801
        !byte $0b,$08,$0a,$00,$9e,$32,$30,$36,$31,$00,$00,$00
* = $080d
        sei
        lda #$7f
        sta $dc0d
        sta $dd0d
        lda $dc0d
        lda $dd0d
        lda #0
        ldx #$1f
-       sta $02,x
        dex
        bpl -
        ; digits out of char ROM into band 2 chars 0..9 (both buffers)
        lda #$31
        sta $01
        ldx #79
-       lda $d000+$30*8,x
        sta tmpglyph,x
        dex
        bpl -
        lda #$35
        sta $01
        ; clear both charsets, $2000 bytes each
        lda #<CS0
        sta p
        lda #>CS0
        jsr clr8k
        lda #>CS1
        jsr clr8k
        ldx #79
-       lda tmpglyph,x
        sta CS0+$1000,x
        sta CS1+$1000,x
        dex
        bpl -
        jsr buildscreen
        ldx #0
        lda #0
-       sta H0-1,x
        sta H0+$ff,x
        sta H1-1,x
        sta H1+$ff,x
        inx
        bne -
        sta $d020
        sta $d021
        sta $d015
        lda #$08
        sta $d016
        sta $d018
        lda #$1b
        sta $d011
        lda $dd00
        and #$fc
        ora #2
        sta $dd00               ; show bank 1
        lda #<nmi
        sta $fffa
        lda #>nmi
        sta $fffb
        lda #<irqv
        sta $fffe
        lda #>irqv
        sta $ffff
        lda #250
        sta $d012
        lda #1
        sta $d01a
        sta $d019
        cli

; ---------------------------------------------------------------- main loop
main    lda ready
        bne main                ; wait for the flip
        lda #2
        sta $d020
        lda #$ff
        sta $dd04
        sta $dd05
        sta $dd06
        sta $dd07
        lda #$51
        sta $dd0f
        lda #$11
        sta $dd0e
        lda disp
        bne +
        jsr frame1              ; showing 0, draw into 1
        jmp ++
+       jsr frame0
++      lda #0
        sta $dd0e
        sta $d020
        lda $dd04
        eor #$ff
        sta el
        lda $dd05
        eor #$ff
        sta el+1
        lda $dd06
        eor #$ff
        sta el+2
        jsr stats
        jsr advance
        lda #1
        sta ready
        jmp main

frame0  lda drawn0
        bne +
        jsr erase_f0
        jmp ++
+       jsr erase_s0
++      lda scene
        sta drawn0
        bne +
        jsr gen_h0
        jmp draw_f0
+       jsr gen_w0
        jmp draw_s0

frame1  lda drawn1
        bne +
        jsr erase_f1
        jmp ++
+       jsr erase_s1
++      lda scene
        sta drawn1
        bne +
        jsr gen_h1
        jmp draw_f1
+       jsr gen_w1
        jmp draw_s1

; ---------------------------------------------------------------- animation
advance inc ph1
        lda ph2
        clc
        adc #3
        sta ph2
        inc tick
        bne +
        inc tick+1
+       lda tick
        cmp #<SCENELEN
        bne +
        lda tick+1
        cmp #>SCENELEN
        bne +
        lda #0
        sta tick
        sta tick+1
        sta worst
        sta worst+1
        sta worst+2
        lda scene
        eor #1
        sta scene
+       ; breathing: level = triangle 0..14, one step per 8 updates
        lda tick
        lsr
        lsr
        lsr
        and #31
        cmp #16
        bcc +
        eor #31
+       cmp #15
        bcc +
        lda #14
+       sta lev
        rts

; ---------------------------------------------------------------- interrupts
nmi     rti
irqv    pha
        txa
        pha
        lda #1
        sta $d019
        lda #$08
        sta $d018
        inc vb
        lda ready
        beq +
        lda disp
        eor #1
        sta disp
        tax
        lda $dd00
        and #$fc
        ora banktab,x
        sta $dd00
        lda vb
        sta vbshow
        lda #0
        sta vb
        sta ready
+       lda #112
        ldx #<irq1
        bne irqset
irq1    pha
        txa
        pha
        lda #1
        sta $d019
        lda #114
-       cmp $d012
        bne -
        ldx #10                 ; land in the right border
-       dex
        bne -
        lda #$0a
        sta $d018
        lda #160
        ldx #<irq2
        bne irqset
irq2    pha
        txa
        pha
        lda #1
        sta $d019
        lda #162
-       cmp $d012
        bne -
        ldx #10                 ; land in the right border
-       dex
        bne -
        lda #$0c
        sta $d018
        lda #250
        ldx #<irqv
irqset  sta $d012
        stx $fffe
        cpx #<irqv              ; pick the matching high byte
        bne +
        lda #>irqv
        bne ++
+       cpx #<irq1
        bne +
        lda #>irq1
        bne ++
+       lda #>irq2
++      sta $ffff
        pla
        tax
        pla
        rti
banktab !byte 2,0

; ---------------------------------------------------------------- line macros
; .h heights, .cs charset base. Each routine does cells 0-31, then 32-39.
!macro fastsetup .hi, .o {
        lda cell_lo+.o,x
        sta p
        lda .hi+.o,x
        sta p+1
}
!macro next .loop, .half {
        txa
        clc
        adc #8
        tax
        !if .half = 1 { cpx #64 }
        beq .n
        jmp .loop
.n
}
!macro drawfast .h, .hi {
        !for .half, 0, 1 {
        ldx #0
        +drawfasthalf .h, .hi, .half
        }
        rts
}
!macro drawfasthalf .h, .hi, .half {
.l      +fastsetup .hi, .half*256
        !for .k, 0, 7 {
        ldy .h+.half*256+.k,x
        lda (p),y
        ora #$80>>.k
        sta (p),y
        }
        +next .l, .half
}
!macro erasefast .h, .hi {
        !for .half, 0, 1 {
        ldx #0
        +erasefasthalf .h, .hi, .half
        }
        rts
}
!macro erasefasthalf .h, .hi, .half {
.l      +fastsetup .hi, .half*256
        lda #0
        !for .k, 0, 7 {
        ldy .h+.half*256+.k,x
        sta (p),y
        }
        +next .l, .half
}
!macro pix .op, .m {
        lda bandhi,y
        ora hbase
        sta p+1
        !if .op = 0 {
        lda (p),y
        ora #.m
        } else {
        lda #0
        }
        sta (p),y
}
!macro run .a, .op, .m {
        lda .a,x
        sta cur
        ldy .a-1,x
        cpy cur
        beq .one
        bcs .up
.dn     iny
        +pix .op, .m
        cpy cur
        bne .dn
        beq .done
.up     dey
        +pix .op, .m
        cpy cur
        bne .up
        beq .done
.one    +pix .op, .m
.done
}
!macro slowhalf .h, .hi, .half, .op {
.l      lda cell_lo+.half*256,x
        sta p
        lda .hi+.half*256,x
        sta hbase
        !for .k, 0, 7 {
        +run .h+.half*256+.k, .op, $80>>.k
        }
        +next .l, .half
}
!macro slow .h, .hi, .op {
        !for .half, 0, 1 {
        ldx #0
        +slowhalf .h, .hi, .half, .op
        }
        rts
}

draw_f0  +drawfast H0, cellf0
draw_f1  +drawfast H1, cellf1
erase_f0 +erasefast H0, cellf0
erase_f1 +erasefast H1, cellf1
draw_s0  +slow H0, cells0, 0
draw_s1  +slow H1, cells1, 0
erase_s0 +slow H0, cells0, 1
erase_s1 +slow H1, cells1, 1

; ---------------------------------------------------------------- generators
!macro genh .h {
        ldx lev
        lda ltab_lo,x
        clc
        adc ph1
        sta ptr1
        lda ltab_hi,x
        adc #0
        sta ptr1+1
        ldy #0
.a      !for .i, 1, 8 {
        lda (ptr1),y
        sta .h,y
        iny
        }
        bne .a
        inc ptr1+1
.b      !for .i, 1, 8 {
        lda (ptr1),y
        sta .h+256,y
        iny
        }
        cpy #64
        bne .b
        lda .h
        sta .h-1
        rts
}
!macro genw .h {
        lda #<w1
        clc
        adc ph1
        sta ptr1
        lda #>w1
        adc #0
        sta ptr1+1
        lda #<w2
        clc
        adc ph2
        sta ptr2
        lda #>w2
        adc #0
        sta ptr2+1
        ldy #0
        clc                     ; sums stay below 256, carry stays clear
.a      !for .i, 1, 8 {
        lda (ptr1),y
        adc (ptr2),y
        sta .h,y
        iny
        }
        bne .a
        inc ptr1+1
        inc ptr2+1
.b      !for .i, 1, 8 {
        lda (ptr1),y
        adc (ptr2),y
        sta .h+256,y
        iny
        }
        cpy #64
        clc
        bne .b
        lda .h
        sta .h-1
        rts
}
gen_h0  +genh H0
gen_h1  +genh H1
gen_w0  +genw H0
gen_w1  +genw H1

; ---------------------------------------------------------------- statistics
stats   lda worst
        cmp el
        lda worst+1
        sbc el+1
        lda worst+2
        sbc el+2
        bcs +
        ldx #2
-       lda el,x
        sta worst,x
        dex
        bpl -
+       ; readout is slow, so only every 32nd update; the update after a readout
        ; may take one frame longer and is not representative
        lda tick
        and #31
        beq +
        lda tick
        and #31
        cmp #16
        beq ++
        rts
+       ldx #2
-       lda el,x
        sta num,x
        dex
        bpl -
        ldx #0
        jmp dec6
++      ldx #2
-       lda worst,x
        sta num,x
        dex
        bpl -
        lda vbshow
        and #7
        sta $4000+22*40+18
        sta $c000+22*40+18
        ldx #8
dec6    ldy #0
.d      lda #0
        sta tmp
.s      lda num
        sec
        sbc d0,y
        sta cur
        lda num+1
        sbc d1,y
        sta hbase
        lda num+2
        sbc d2,y
        bcc .x
        sta num+2
        lda hbase
        sta num+1
        lda cur
        sta num
        inc tmp
        bne .s
.x      lda tmp
        sta $4000+22*40+2,x
        sta $c000+22*40+2,x
        inx
        iny
        cpy #6
        bne .d
        rts
d0      !byte 100000&255,<10000,<1000,<100,<10,<1
d1      !byte (100000>>8)&255,>10000,>1000,>100,>10,>1
d2      !byte 100000>>16,0,0,0,0,0

; ---------------------------------------------------------------- init helpers
clr8k   sta p+1
        lda #0
        sta p
        ldx #$18                ; 3 charsets, leaves $f800 up alone
        tay
-       sta (p),y
        iny
        bne -
        inc p+1
        dex
        bne -
        rts

buildscreen
        ldx #0
-       lda #255                ; always blank
        !for .i, 0, 3 {
        sta $4000+.i*250,x
        sta $c000+.i*250,x
        }
        lda #1
        !for .i, 0, 3 { sta $d800+.i*250,x }
        inx
        cpx #250
        bne -
        ldx #0
.c      txa
        sta tmp
        asl
        clc
        adc tmp
        asl                     ; 6c
        sta cur
        !for .b, 0, 2 {
        !for .r, 0, 5 {
        lda cur
        clc
        adc #6*.b+.r
        sta $4000+(2+.b*6+.r)*40,x
        sta $c000+(2+.b*6+.r)*40,x
        }
        }
        inx
        cpx #40
        beq +
        jmp .c
+       lda #11
        ldx #39
-       sta $d800+22*40,x
        dex
        bpl -
        rts

tmpglyph !fill 80, 0

cell_lo !for .i, 0, 319 { !byte <(48*int(.i/8)) }
cellf0  !for .i, 0, 319 { !byte >(CS0+$800+48*int(.i/8)) }
cellf1  !for .i, 0, 319 { !byte >(CS1+$800+48*int(.i/8)) }
cells0  !for .i, 0, 319 { !byte >(CS0+48*int(.i/8)) }
cells1  !for .i, 0, 319 { !byte >(CS1+48*int(.i/8)) }
bandhi  !for .i, 0, 143 { !byte 8*int(.i/48) }
ltab_lo !for .i, 0, 14 { !byte <(levels+.i*576) }
ltab_hi !for .i, 0, 14 { !byte >(levels+.i*576) }
        !if * > H0-1 { !error "code runs into the height arrays: ", * }

PI = 3.14159265358979
* = $8000
; horizon: amplitude 0..14, rounded once so neighbours differ by at most 1
levels  !for .l, 0, 14 {
        !for .i, 0, 575 { !byte int(72.5 + .l*sin(2*PI*.i/256.0)) }
        }
w1      !for .i, 0, 575 { !byte int(48.5 + 30*sin(2*PI*2*.i/256.0)) }
w2      !for .i, 0, 575 { !byte int(24.5 + 24*sin(2*PI*5*.i/256.0)) }
