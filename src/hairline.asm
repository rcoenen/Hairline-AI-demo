; Hairline: one stroke writes the word, the thread is pulled into a
; horizon, it breathes, then folds into a window with rain inside. One SID voice whose
; filter follows the line.
;
; Build: tools/build_prg.sh (runs tools/gen_hairline.py, then ACME). PAL only.
;
; Two hires bitmaps in two VIC banks: buffer 0 = bank 1 (screen $4000, bitmap $6000),
; buffer 1 = bank 2 (screen $8000, bitmap $a000). The IRQ shows the other buffer once the
; main loop has finished drawing it.
;
; Each 25 Hz tick has an 8-byte record (tools/gen_hairline.py):
;   0 cnt       word mode: draw the first cnt points of the word; 0 = stream mode
;   1,2 stream  (x2, y) pairs; y = $fe lifts the pen, y = $ff ends
;   3,4 c0,c1   cell columns and
;   5,6 r0,r1   cell rows of everything this tick draws; cleared before the next picture.
;               r1 bit 7: the line runs through the side borders at HY; bit 6: at PENY
;   (on disk the record is 5 bytes: count, stream, box number into BXC0/BXC1/BXR0/BXR1,
;   caption; the player expands it to these 8)
;   7 caption  bits 7-5: caption number bits 0-2 (0 = none; bit 3 is r0 bit 5);
;              bits 4-0: height / 2, 31 = full (64)
!cpu 6510
!to "build/hairline.prg", cbm

RCOUNT = $cf00          ; renders per 2 ticks, 250 bytes, wraps after 20 s (measuring only)
MAGIC  = $cffe          ; "HL" once running (for tools/vice_peek.py)

; ------------------------------------------------------------------ zero page
p       = $02           ; bitmap byte pointer
mask    = $04
err     = $05
dx      = $06
dy      = $07
x0      = $08
y0      = $09
x1      = $0a
y1      = $0b
tmp     = $0c           ; 2
basehi  = $0e
frame   = $0f           ; 2, video frames since start (IRQ)
swapreq = $11
disp    = $12           ; buffer on screen
back    = $13           ; buffer being drawn
tl      = $14           ; tick, 0..499
th      = $15
rp      = $16           ; 2, record pointer
sp      = $18           ; 2, stream pointer
nrec    = $1a           ; 8, the record for this picture
ncnt    = nrec
nsplo   = nrec+1
nsphi   = nrec+2
nrf     = nrec+7
nrain   = $22
tm1     = $23           ; tick * 1, * 2, * 3 (rain speeds)
tm2     = $24
tm3     = $25
fillcur = $26
scp     = $27           ; 2, IRQ only
i0      = $29
row     = $2a
ncells  = $2b
px      = $2c           ; previous point of a stream
py      = $2d
havep   = $2e
lonely  = $2f           ; previous point has no segment yet
t0      = $30
t1      = $31
bcnt    = $32           ; per buffer (2 bytes each): what it shows now
bsplo   = $34
bsphi   = $36
bc0     = $38
bc1     = $3a
br0     = $3c
br1     = $3e
bcap    = $40           ; per buffer: caption byte
ppx     = $44           ; 2, polyline x array
ppy     = $46           ; 2, polyline y array
pn      = $48           ; polyline length
ml      = $49           ; caption height 0..64
cidx    = $4a
cneg    = $4b
flashi  = $4c           ; 0, or 1 + frames into the flash
gptr    = $4d           ; 2, next glow colour event
bbord   = $4f           ; per buffer (2): y of the line through the borders, 0 = none
nbord   = $51
bline   = $52           ; raster line for irqb
mptr    = $53           ; 2, next music event (IRQ only, like everything below)
mcmd    = $55
marg    = $56
vnote   = $57           ; per voice (3): note (MIDI - 24), 0 = none yet
vwave   = $5a           ; per voice: waveform without gate
vchord  = $5d           ; per voice: 0, or arpeggio chord
vtrig   = $60           ; per voice: gate on at the next frame
vstep   = $63           ; arpeggio step 0..2
mt0     = $64
mt1     = $65
blo     = $68           ; per buffer (2): logo columns blo..bhi-1 shown
bhi     = $6a
nlo     = $6c           ; for this picture
nhi     = $6d
lcol    = $6e           ; the logo's cell colours are on the screens
lmask   = $6f           ; $ff copy a column, 0 clear it
lcolumn = $70

; ------------------------------------------------------------------ start
* = $0801
        !word +, 2026
        !byte $9e
        !text "2061"
        !byte 0
+       !word 0

start   jmp cold                ; $080d: BASIC's SYS, when run as a single .prg
        jmp warm                ; $0810: from the disk loader, screens and bitmaps ready

prologue
        sei
        lda #$7f
        sta $dc0d
        sta $dd0d
        lda $dc0d
        lda $dd0d
        lda #$35                ; BASIC and KERNAL out, I/O in
        sta $01
        lda #0
        ldx #$02
-       sta $00,x
        inx
        cpx #$71
        bne -
        rts

cold    jsr prologue
        ; screens: light grey ink on black (the glow lights cells white and yellow)
        lda #$f0
        ldx #0
-       sta $4000,x
        sta $40fa,x
        sta $41f4,x
        sta $42ee,x
        sta $8000,x
        sta $80fa,x
        sta $81f4,x
        sta $82ee,x
        inx
        cpx #250
        bne -
        ; bitmaps clear
        ldy #0
        sty tmp
        ldx #$20
        lda #$60
        sta tmp+1
        lda #0
-       sta (tmp),y
        iny
        bne -
        inc tmp+1
        dex
        bne -
        ldx #$20
        lda #$a0
        sta tmp+1
        lda #0
-       sta (tmp),y
        iny
        bne -
        inc tmp+1
        dex
        bne -
        jmp common

; The loader has filled the screens, cleared the bitmaps and drawn the opening line into
; both of them. Tell the bookkeeping so the first clear of each buffer erases that line.
warm    jsr prologue
        ldx #1
-       lda #0
        sta bc0,x
        lda #39
        sta bc1,x
        lda #PENY >> 3
        sta br0,x
        sta br1,x
        dex
        bpl -

common
        ldx #0
-       sta RCOUNT,x
        inx
        bne -
        lda #$48
        sta MAGIC
        lda #$4c
        sta MAGIC+1
        ; VIC: hires bitmap, bank 1 shown
        lda #0
        sta $d020
        sta $d021
        sta $d015
        lda #$08
        sta $d016
        sta $d018
        lda #$3b
        sta $d011
        lda $dd00
        and #$fc
        ora #2
        sta $dd00
        ; SID: notes come from the music events; voice 1 goes through a resonant low-pass
        ; whose cutoff follows the line (CUT)
        ldx #$18
        lda #0
-       sta $d400,x
        dex
        bpl -
        lda #$08                ; pulse widths: voice 1 moves (IRQ), 2 and 3 fixed
        sta $d403
        sta $d40a
        lda #$06
        sta $d411
        lda #<MUSICEV
        sta mptr
        lda #>MUSICEV
        sta mptr+1
        lda #$10
        sta $d416
        lda #$61
        sta $d417
        lda #$1f
        sta $d418
        lda #<GLOWEV
        sta gptr
        lda #>GLOWEV
        sta gptr+1
        ; interrupts
        lda #<nmi
        sta $fffa
        lda #>nmi
        sta $fffb
        lda #<irq
        sta $fffe
        lda #>irq
        sta $ffff
        lda #252
        sta $d012
        lda #1
        sta $d01a
        lda #$ff
        sta $d019
        cli

; ------------------------------------------------------------------ main loop
main    lda swapreq
        bne main
        lda disp
        eor #1
        sta back
        beq +
        lda #$a0
        !byte $2c               ; skip the next instruction
+       lda #$60
        sta basehi
        jsr gettime
        jsr glow
        ldy #0                  ; the 5-byte record: count, stream, box number, caption
        lda (rp),y
        sta nrec
        iny
        lda (rp),y
        sta nsplo
        iny
        lda (rp),y
        sta nsphi
        iny
        lda (rp),y
        tax
        iny
        lda (rp),y
        sta nrf
        lda BXC0,x              ; the box, from the shared box table
        sta nrec+3
        lda BXC1,x
        sta nrec+4
        lda BXR0,x
        sta nrec+5
        lda BXR1,x
        sta nrec+6
        lda nrec+6              ; line through the borders: r1 bit 7 = at the horizon,
        ldx #HY                 ; bit 6 = at the pen's height (the first frame)
        asl
        bcs +
        ldx #PENY
        asl
        bcs +
        ldx #0
+       stx nbord
        lda nrec+6
        and #$1f
        sta nrec+6
        ldx back
        ; same picture as this buffer holds already: nothing to draw
        lda nrf
        cmp bcap,x
        bne +
        lda ncnt
        cmp bcnt,x
        bne +
        lda nsplo
        cmp bsplo,x
        bne +
        lda nsphi
        cmp bsphi,x
        bne +
        jmp present
+       ; the word growing over a shorter copy of itself: add only the new part
        lda ncnt
        beq full
        lda bcnt,x
        beq full
        lda ncnt
        cmp bcnt,x
        bcc full
        ldy bcnt,x
        dey
        sty i0
        jsr drawword
        jmp store

full    ldx back
        lda br0,x
        bmi +
        jsr clearbox
        jmp drawnew
+       jsr eraseold
drawnew
        lda ncnt
        beq +
        lda #0
        sta i0
        jsr drawword
        jmp ++
+       lda nsplo
        sta sp
        lda nsphi
        sta sp+1
        jsr drawstream
++      jsr drawcap

store   lda nbord           ; the line reaches the right border: plot pixel 319 too
        beq +
        tax
        lda rowlo,x
        clc
        adc #<312
        sta tmp
        lda rowhi,x
        adc #>312
        clc
        adc basehi
        sta tmp+1
        txa
        and #7
        tay
        lda (tmp),y
        ora #1
        sta (tmp),y
+       ldx back
        lda nbord
        sta bbord,x
        lda ncnt
        sta bcnt,x
        lda nsplo
        sta bsplo,x
        lda nsphi
        sta bsphi,x
        lda nrec+3
        sta bc0,x
        lda nrec+4
        sta bc1,x
        lda nrec+5
        sta br0,x
        lda nrec+6
        sta br1,x
        lda nrf
        sta bcap,x
        lda th                  ; count this render (measuring)
        lsr
        lda tl
        ror
        tax
        inc RCOUNT,x
present jsr dologo
        lda #1
        sta swapreq
        jmp main

; ------------------------------------------------------------------ glow
; Apply every colour event that is due: tick <= now (all of them once past tick 255).
glow    ldy #0
        lda (gptr),y
        cmp #$ff
        beq gldone
        ldx th
        bne +
        cmp tl
        beq +
        bcs gldone
+       iny
        lda (gptr),y
        sta tmp                 ; cell, low byte
        iny
        lda (gptr),y
        tax
        and #$0f
        clc
        adc #$40                ; screen 0 at $4000
        sta tmp+1
        txa
        and #$f0                ; ink colour, black paper
        ldy #0
        sta (tmp),y
        tax
        lda tmp+1
        clc
        adc #$40                ; screen 1 at $8000
        sta tmp+1
        txa
        sta (tmp),y
        lda gptr
        clc
        adc #3
        sta gptr
        bcc glow
        inc gptr+1
        jmp glow
gldone  rts

; ------------------------------------------------------------------ time
; tick = frame / 2, held at LASTT; rp = REC + tick * 5
gettime lda frame+1
        sta t0
        lda frame
        sta t1
        lda frame+1
        cmp t0
        bne gettime
        lsr
        sta th
        lda t1
        ror
        sta tl
        sta tm1
        asl
        sta tm2
        clc
        adc tm1
        sta tm3
        lda th                  ; hold at the last tick
        cmp #>LASTT
        bcc ++
        bne +
        lda tl
        cmp #<(LASTT + 1)
        bcc ++
+       lda #<LASTT
        sta tl
        lda #>LASTT
        sta th
++      lda tl                  ; rp = REC + tick * 5
        sta rp
        lda th
        sta rp+1
        asl rp
        rol rp+1
        asl rp
        rol rp+1
        lda rp
        clc
        adc tl
        sta rp
        lda rp+1
        adc th
        sta rp+1
        lda rp
        clc
        adc #<REC
        sta rp
        lda rp+1
        adc #>REC
        sta rp+1
        rts

; ------------------------------------------------------------------ clear the old picture
; Cells bc0..bc1 x br0..br1 of the back buffer.
clearbox
        ldx back
        lda bc1,x
        sec
        sbc bc0,x
        clc
        adc #1
        sta ncells
        lda br0,x
        and #$1f
        sta row
        lda bc0,x               ; column offset = c0 * 8
        sta t0
        lda #0
        sta t1
        asl t0
        rol t1
        asl t0
        rol t1
        asl t0
        rol t1
cbrow   ldx row
        lda rowlo8,x
        clc
        adc t0
        sta tmp
        lda rowhi8,x
        adc t1
        clc
        adc basehi
        sta tmp+1
        ldx ncells
        ldy #0
        lda #0
-       sta (tmp),y
        iny
        sta (tmp),y
        iny
        sta (tmp),y
        iny
        sta (tmp),y
        iny
        sta (tmp),y
        iny
        sta (tmp),y
        iny
        sta (tmp),y
        iny
        sta (tmp),y
        iny
        bne +
        inc tmp+1
+       dex
        bne -
        ldx back
        lda row
        inc row
        cmp br1,x
        bcc cbrow
        rts
rowlo8  !for r, 0, 24 { !byte <(r * 320) }
rowhi8  !for r, 0, 24 { !byte >(r * 320) }

; The buffer's picture was cheaper to erase by drawing it again with zeros (the record
; said so in bit 7 of r0). Such pictures never have a caption.
eraseold
        lda #<esegment
        sta segv+1
        lda #>esegment
        sta segv+2
        lda #<epoint
        sta pointv+1
        lda #>epoint
        sta pointv+2
        ldx back
        lda bsplo,x
        sta sp
        lda bsphi,x
        sta sp+1
        jsr drawstream
        lda #<segment
        sta segv+1
        lda #>segment
        sta segv+2
        lda #<point
        sta pointv+1
        lda #>point
        sta pointv+2
        rts

; ------------------------------------------------------------------ polylines
; drawword: the word's points i0..ncnt-1
drawword
        lda #<TX
        sta ppx
        lda #>TX
        sta ppx+1
        lda #<TY
        sta ppy
        lda #>TY
        sta ppy+1
        lda ncnt
        sta pn
; drawpoly: points i0..pn-1 of (ppx),(ppy); one point alone is plotted
drawpoly
        ldy i0
        iny
        cpy pn
        bcc dploop
        dey
        lda (ppy),y
        tax
        lda (ppx),y
        jmp point
dploop  ldy i0
        lda (ppx),y
        sta x0
        lda (ppy),y
        sta y0
        iny
        cpy pn
        bcs +
        lda (ppx),y
        sta x1
        lda (ppy),y
        sta y1
        sty i0
        jsr segment
        jmp dploop
+       rts

; drawcap: the caption standing on the horizon at height ml/64. Each point's y is
; HY -/+ (|y - HY| * ml) >> 6, the product by quarter squares: ab = (a+b)^2/4 - (a-b)^2/4.
drawcap lda nrec+5              ; caption number: bits 7-5 of the caption byte, and r0
        and #$20                ; bit 5 for 8 and up
        lsr
        lsr
        sta cidx
        lda nrf
        lsr
        lsr
        lsr
        lsr
        lsr
        ora cidx
        bne +
        rts
+       tax                     ; caption 1..15
        lda #0
        sta ppx
        sta ppy
        lda capxh,x
        sta ppx+1
        clc
        adc #1
        sta tmp+1               ; caption y page
        lda #0
        sta tmp
        lda capn,x
        sta pn
        lda nrf
        and #$1f
        cmp #31
        bne +
        lda #32
+       asl
        sta ml
        ldy #0
dcloop  sty cidx
        lda (tmp),y
        sec
        sbc #HY
        ldx #0
        bcs +
        eor #$ff                ; above the horizon: d = HY - y
        adc #1
        ldx #1
+       stx cneg
        sta t0                  ; d
        clc
        adc ml
        tax                     ; d + ml
        lda t0
        sec
        sbc ml
        bcs +
        eor #$ff
        adc #1
+       tay                     ; |d - ml|
        lda SQLO,x
        sec
        sbc SQLO,y
        sta t1
        lda SQHI,x
        sbc SQHI,y
        asl t1                  ; (product >> 6) = hi << 2 | lo >> 6
        rol
        asl t1
        rol
        ldy cidx
        ldx cneg
        beq +
        eor #$ff                ; HY - p
        sec
        adc #HY
        jmp ++
+       clc                     ; HY + p
        adc #HY
++      sta CYL,y
        iny
        cpy pn
        bne dcloop
        lda #<CYL
        sta ppy
        lda #>CYL
        sta ppy+1
        lda #0
        sta i0
        jmp drawpoly

; ------------------------------------------------------------------ a stream
drawstream
        lda #0
        sta havep
dsnext  ldy #1
        lda (sp),y
        cmp #$fe
        bcs dsmark
        sta y1
        dey
        lda (sp),y
        sta x1
        lda sp
        clc
        adc #2
        sta sp
        bcc +
        inc sp+1
+       lda havep
        beq dsfirst
        lda px
        sta x0
        lda py
        sta y0
        lda x1                  ; segment may swap its ends; keep the new point
        pha
        lda y1
        pha
        jsr segv
        pla
        sta py
        pla
        sta px
        lda #0
        sta lonely
        jmp dsnext
dsfirst lda x1
        sta px
        lda y1
        sta py
        lda #1
        sta havep
        sta lonely
        jmp dsnext
dsmark  pha
        lda havep
        beq +
        lda lonely
        beq +
        ldx py
        lda px
        jsr pointv
+       lda #0
        sta havep
        pla
        cmp #$ff
        beq +
        lda sp
        clc
        adc #2
        sta sp
        bcc dsnext
        inc sp+1
        jmp dsnext
+       rts

; ------------------------------------------------------------------ rain inside the window
; ------------------------------------------------------------------ drawing
; setpt: A = x2, X = y. Sets p to the start of the bitmap cell row plus column, mask,
; and Y = y & 7.
setpt   asl
        sta tmp
        lda #0
        rol
        sta tmp+1
        lda tmp
        and #7
        tay
        lda bittab,y
        sta mask
        lda tmp
        and #$f8
        clc
        adc rowlo,x
        sta p
        lda tmp+1
        adc rowhi,x
        clc
        adc basehi
        sta p+1
        txa
        and #7
        tay
        rts

point   jsr setpt
        lda (p),y
        ora mask
        sta (p),y
        rts
epoint  jsr setpt
        lda #0
        sta (p),y
        rts

segv    jmp segment             ; drawstream calls these; erasing points
pointv  jmp point               ; them at esegment and epoint

!macro PLOT .e {
    !if .e {
        lda #0
    } else {
        lda (p),y
        ora mask
    }
        sta (p),y
}

!macro DOWN {                   ; next pixel row
        iny
        cpy #8
        bne +
        ldy #0
        lda p
        clc
        adc #<320
        sta p
        lda p+1
        adc #>320
        sta p+1
+
}

!macro UP {
        dey
        bpl +
        ldy #7
        lda p
        sec
        sbc #<320
        sta p
        lda p+1
        sbc #>320
        sta p+1
+
}

!macro RIGHT {                  ; next pixel column
        lsr mask
        bcc +
        ror mask                ; mask = $80, carry clear
        lda p
        adc #8
        sta p
        bcc +
        inc p+1
+
}

; segment: x0,y0 to x1,y1 (x halved, both ends drawn). May swap the ends.
; The erase variant writes 0 to every byte the segment touches.
!macro SEGMENT .e {
.segment lda x1                  ; draw left to right
        cmp x0
        bcs +
        ldx x0
        sta x0
        stx x1
        lda y0
        ldx y1
        stx y0
        sta y1
+       lda x1
        sec
        sbc x0
        asl
        sta dx
        lda x0
        ldx y0
        jsr setpt
        lda y1
        sec
        sbc y0
        bcs .sgdn
        jmp .sgup
.sgdn    sta dy
        cmp dx
        bcs .yd0
        lda dx                  ; flat, going down
        lsr
        sta err
        ldx dx
        inx
.xd      +PLOT .e
        dex
        beq .sgend
        +RIGHT
        lda err
        sec
        sbc dy
        bcs .xd2
        adc dx
        sta err
        +DOWN
        jmp .xd
.xd2     sta err
        jmp .xd
.sgend   rts
.yd0     lda dy                  ; steep, going down
        lsr
        sta err
        ldx dy
        inx
.yd      +PLOT .e
        dex
        beq .sgend
        +DOWN
        lda err
        sec
        sbc dx
        bcs .yd2
        adc dy
        sta err
        +RIGHT
        jmp .yd
.yd2     sta err
        jmp .yd

.sgup    eor #$ff
        adc #1
        sta dy
        cmp dx
        bcs .yu0
        lda dx                  ; flat, going up
        lsr
        sta err
        ldx dx
        inx
.xu      +PLOT .e
        dex
        beq .sgend2
        +RIGHT
        lda err
        sec
        sbc dy
        bcs .xu2
        adc dx
        sta err
        +UP
        jmp .xu
.xu2     sta err
        jmp .xu
.sgend2  rts
.yu0     lda dy                  ; steep, going up
        lsr
        sta err
        ldx dy
        inx
.yu      +PLOT .e
        dex
        beq .sgend2
        +UP
        lda err
        sec
        sbc dx
        bcs .yu2
        adc dy
        sta err
        +RIGHT
        jmp .yu
.yu2     sta err
        jmp .yu
}

segment  +SEGMENT 0
esegment +SEGMENT 1

bittab  !byte $80, $40, $20, $10, $08, $04, $02, $01
rowlo   !for yy, 0, 199 { !byte <((yy >> 3) * 320) }
rowhi   !for yy, 0, 199 { !byte >((yy >> 3) * 320) }

; ------------------------------------------------------------------ interrupts
irq     pha
        txa
        pha
        tya
        pha
        lda #$ff
        sta $d019
        inc frame
        bne +
        inc frame+1
+       lda swapreq
        beq +
        lda disp
        eor #1
        sta disp
        tax
        lda $dd00
        and #$fc
        ora bankbits,x
        sta $dd00
        lda #0
        sta swapreq
+       ldx disp                ; the picture on screen runs through the borders: colour
        lda bbord,x             ; the border on its raster line (irqb, two lines early: the
        beq +                   ; line before is a badline for HY, and a badline stalls the
        clc                     ; interrupt's preparation past the start of the line)
        adc #51
        sta bline
        sec
        sbc #2
        sta $d012
        lda #<irqb
        sta $fffe
        lda #>irqb
        sta $ffff
+       ; sound: one value per 25 Hz tick from the tables, held at the last one
        lda frame+1
        lsr
        tax
        lda frame
        ror                     ; x:a = frame / 2
        cpx #>SNDLAST
        bcc +
        bne ++
        cmp #<(SNDLAST + 1)
        bcc +
++      lda #<SNDLAST
        ldx #>SNDLAST
+       sta scp
        txa
        clc
        adc #>CUT
        sta scp+1
        ldy #0
        lda (scp),y
        sta $d416
        lda frame               ; pulse width: a slow triangle, 5..12
        lsr
        lsr
        lsr
        lsr
        and #15
        cmp #8
        bcc +
        eor #15
+       clc
        adc #5
        sta $d403
        jsr music
        lda frame+1             ; the ending: release every voice, then silence
        cmp #>GATEOFF
        bne +
        lda frame
        cmp #<GATEOFF
        bne +
        lda vwave
        sta $d404
        lda vwave+1
        sta $d40b
        lda vwave+2
        sta $d412
+       lda frame+1
        cmp #>MUTE
        bne +
        lda frame
        cmp #<MUTE
        bne +
        lda #0
        sta $d418
+       lda frame+1             ; the last pixel goes out in a flash of colour
        cmp #>FLASH
        bne +
        lda frame
        cmp #<FLASH
        bne +
        lda #1
        sta flashi
+       ldx flashi
        beq +
        lda #$2b                ; screen off: the whole picture is border colour
        sta $d011
        lda flashtab-1,x
        sta $d020
        cpx #flashend - flashtab
        bcs +
        inc flashi
+       lda frame+1             ; one second after the flash: reset the C64
        cmp #>RESETF
        bne +
        lda frame
        cmp #<RESETF
        bne +
        lda #$37                ; ROMs back in, then the CPU's own reset vector
        sta $01
        jmp ($fffc)
+       pla
        tay
        pla
        tax
        pla
nmi     rti

; at the start of that line and of the next, then back to the main interrupt at line 252.
irqb    pha
        txa
        pha
        lda #$ff
        sta $d019
        lda #15                 ; light grey, white on the first frames (the loader's line)
        ldx frame+1
        bne +
        ldx frame
        cpx #8
        bcs +
        lda #1
+       ldx bline
-       cpx $d012
        bne -
        sta $d020
        ldx #10                 ; black 57 cycles after the white: just before the next line's
-       dex                     ; border, whatever the jitter of the first write
        bne -
        lda #0
        sta $d020
        lda #252
        sta $d012
        lda #<irq
        sta $fffe
        lda #>irq
        sta $ffff
        pla
        tax
        pla
        rti
bankbits !byte 2, 1             ; buffer 0 = bank 1, buffer 1 = bank 2
; white, yellow, white, then down the cool path of Veto's Colfade tables to black,
; two frames each: 1 7 1 13 3 14 4 6 11 0
flashtab !byte 1,1,7,7,1,1,13,13,3,3,14,14,4,4,6,6,11,11,0
flashend

codeend


!source "build/hairline_data.asm"

* = MUSICCODE                   ; in the RAM under the KERNAL, after the music data
; ------------------------------------------------------------------ music
; Events due this frame (MUSICEV, from tools/gen_hairline.py), then every voice's frequency:
; its note plus, for an arpeggio, 0/3/7 or 0/4/7 semitones in turn, one per frame.
music   ldy #1
        lda (mptr),y            ; event frame, high byte
        cmp frame+1
        bcc mdue
        bne mupd
        dey
        lda (mptr),y
        cmp frame
        beq mdue
        bcs mupd
mdue    ldy #2
        lda (mptr),y
        sta mcmd
        iny
        lda (mptr),y
        sta marg
        lda mcmd
        and #3
        tax                     ; voice
        lda mcmd
        lsr
        lsr
        and #7
        bne +
        lda marg                ; 0: note on, gate off now and on next frame
        sta vnote,x
        ldy voff,x
        lda vwave,x
        sta $d404,y
        lda #1
        sta vtrig,x
        jmp mnext
+       cmp #1
        bne +
        ldy voff,x              ; 1: gate off
        lda vwave,x
        sta $d404,y
        jmp mnext
+       cmp #2
        bne +
        ldy marg                ; 2: instrument
        lda INSTWV,y
        sta vwave,x
        lda INSTAD,y
        sta mt0
        lda INSTSR,y
        sta mt1
        ldy voff,x
        lda mt0
        sta $d405,y
        lda mt1
        sta $d406,y
        jmp mnext
+       lda marg                ; 3: chord
        sta vchord,x
mnext   lda mptr
        clc
        adc #4
        sta mptr
        bcc music
        inc mptr+1
        jmp music

mupd    inc vstep
        lda vstep
        cmp #3
        bcc +
        lda #0
        sta vstep
+       ldx #2
mvoice  lda vnote,x
        beq mnone
        lda vchord,x
        asl
        asl
        ora vstep
        tay
        lda chordofs,y
        clc
        adc vnote,x
        tay
        lda NOTELO,y
        sta mt0
        lda NOTEHI,y
        sta mt1
        ldy voff,x
        lda mt0
        sta $d400,y
        lda mt1
        sta $d401,y
        lda vtrig,x
        beq mnone
        lda vwave,x
        ora #1
        sta $d404,y
        lda #0
        sta vtrig,x
mnone   dex
        bpl mvoice
        rts

voff     !byte 0, 7, 14
chordofs !byte 0, 0, 0, 0,  0, 3, 7, 0,  0, 4, 7, 0

; The line through the side borders: border colour on raster line bline only, written right
musicend

* = LOGOCODE                    ; also under the KERNAL, between the filter and box tables
; ------------------------------------------------------------------ the logo
; In its slot the logo wipes in and out by cell columns (LOGOLO/LOGOHI per tick, from
; tools/gen_hairline.py). Each buffer remembers its columns; only the difference is copied or
; cleared. The logo's cell colours are written to both screens for the length of the slot.
dologo  lda #0
        sta nlo
        sta nhi
        lda tl
        sec
        sbc #<LOGOT0
        tay
        lda th
        sbc #>LOGOT0
        bcc dlout               ; before the slot
        bne dlout               ; long after it
        cpy #LOGOLEN
        bcs dlout
        lda LOGOLO,y
        sta nlo
        lda LOGOHI,y
        sta nhi
        lda lcol                ; first tick of the slot: the colours
        bne dldiff
        lda #1
        sta lcol
        jsr logocolours
        jmp dldiff
dlout   lda lcol                ; after the slot: colours back to the line's grey
        beq dldiff
        lda #0
        sta lcol
        jsr logocolours
dldiff  ldx back
        lda nlo
        cmp blo,x
        bne +
        lda nhi
        cmp bhi,x
        beq dldone
+       ldx #15                 ; every column whose state differs
dlcol   stx lcolumn
        lda #0                  ; want: nlo <= c < nhi
        cpx nlo
        bcc +
        cpx nhi
        bcs +
        lda #$ff
+       sta lmask
        ldy back                ; had: blo <= c < bhi
        txa
        cmp blo,y
        bcc dlnot
        cmp bhi,y
        bcs dlnot
        lda #$ff
        bne +
dlnot   lda #0
+       cmp lmask
        beq +
        jsr logocolumn
+       ldx lcolumn
        dex
        bpl dlcol
        ldx back
        lda nlo
        sta blo,x
        lda nhi
        sta bhi,x
dldone  rts

; One cell column (lcolumn) of the logo into the back buffer: copied (lmask $ff) or cleared.
logocolumn
        lda lcolumn
        clc
        adc #LOGOC0
        asl
        asl
        asl
        sta tmp                 ; row 0 of the column: basehi:(LOGOC0 + c) * 8
        lda basehi
        sta tmp+1
        lda lcolumn             ; source: LOGOBM + c * 128
        lsr
        sta ppx+1
        lda #0
        ror
        clc
        adc #<LOGOBM
        sta ppx
        lda ppx+1
        adc #>LOGOBM
        sta ppx+1
        ldx #16
lcrow   ldy #7
-       lda (ppx),y
        and lmask
        sta (tmp),y
        dey
        bpl -
        lda ppx
        clc
        adc #8
        sta ppx
        bcc +
        inc ppx+1
+       lda tmp
        clc
        adc #<320
        sta tmp
        lda tmp+1
        adc #>320
        sta tmp+1
        dex
        bne lcrow
        rts

; The logo's 16 x 16 cell colours on both screens (lcol 1), or the line's grey back (lcol 0).
logocolours
        lda #<($4000 + LOGOC0)
        sta tmp
        lda #>($4000 + LOGOC0)
        sta tmp+1
        lda #<LOGOCOL
        sta ppx
        lda #>LOGOCOL
        sta ppx+1
        lda #16
        sta lgrows
lgrow   ldy #15
-       lda (ppx),y
        ldx lcol
        bne +
        lda #$f0
+       sta (tmp),y
        pha
        lda tmp+1
        clc
        adc #$40                ; screen 1, $4000 further
        sta tmp+1
        pla
        sta (tmp),y
        lda tmp+1
        sec
        sbc #$40
        sta tmp+1
        dey
        bpl -
        lda ppx
        clc
        adc #16
        sta ppx
        bcc +
        inc ppx+1
+       lda tmp
        clc
        adc #40
        sta tmp
        bcc +
        inc tmp+1
+       dec lgrows
        bne lgrow
        rts
lgrows  !byte 0

logoend
!if codeend > REC { !error "code runs into the records at ", REC }
!if musicend > LOGOBM { !error "music code runs into the logo" }
!if logoend > BXC0 { !error "logo code runs into the box table" }
