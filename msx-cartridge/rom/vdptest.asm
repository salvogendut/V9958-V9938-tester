; MSX V9938/V9958 cartridge tester: Z80 test ROM (RASM syntax).
;
; 8 KB image at #4000. The planned Pico cartridge has no A13 input, so nothing
; may depend on #6000-#7FFF. The Z80 talks to the Pico with reads only:
;   read #5E00+n  sends byte n to the Pico
;   #5F00-#5FFF   reserved for Pico-to-Z80 data
; On an ordinary ROM or flash cartridge these reads do nothing.

VDPDATA equ #98
VDPCTRL equ #99
VDPPAL  equ #9A
VDPIND  equ #9B

CGTABL  equ #0004       ; BIOS: address of the 8x8 font
MSXVER  equ #002D       ; BIOS: 0 = MSX1
RG9SAV  equ #FFE8       ; BIOS copy of R#9, holds the machine's PAL/NTSC setting

TXPAGE  equ #5E
TX_BEGIN equ 1          ; test run starts
TX_STAGE equ 2          ; followed by the stage number about to run
TX_PASS equ 3
TX_FAIL equ 4

R_NONE  equ 0
R_PASS  equ 1
R_FAIL  equ 2
R_SKIP  equ 3

NSTAGES equ 6
RESULTS     equ #E000       ; one result byte per stage
VDPID   equ #E008
LINES_N equ #E00A       ; lines per frame measured with NTSC selected
LINES_P equ #E00C       ; and with PAL selected
INVERT  equ #E00E
F_BANK  equ #E00F       ; first VRAM mismatch
F_PAGE  equ #E010
F_LOW   equ #E011
F_WANT  equ #E012
F_GOT   equ #E013
INTCNT  equ #E014
INTS0   equ #E015
VARS_LEN equ #20
IM2TAB  equ #E100       ; 257 bytes of #E2
IM2JP   equ #E2E2           ; >>8 below: RASM rounds a plain division
STACK   equ #F000

        org #4000
        defb "AB"
        defw start
        defw 0,0,0
        defs 6,0

start:  di
        ld sp,STACK
        ld hl,RESULTS
        ld de,RESULTS+1
        ld bc,VARS_LEN-1
        ld (hl),0
        ldir
        ld a,TX_BEGIN
        call tx

        ld a,1
        call stage
        call test_id
        call store
        jr nc,known_vdp
        ; The remaining tests need V9938 registers.
        ld hl,RESULTS+1
        ld b,NSTAGES-1
skipall: ld (hl),R_SKIP
        inc hl
        djnz skipall
        jr report
known_vdp:
        ld a,2
        call stage
        call test_sync
        call store
        ld a,3
        call stage
        call test_vram
        call store
        push af
        ld a,4
        call stage
        call test_int
        call store
        pop af
        jr nc,vram_ok
        ld a,R_SKIP             ; both compare VRAM contents
        ld (RESULTS+4),a
        ld (RESULTS+5),a
        jr colours
vram_ok:
        ld a,5
        call stage
        call test_cmd
        call store
        ld a,6
        call stage
        call test_sprite
        call store
colours:
        call show_rgb
report:
        call show_result
wait_release:
        call space
        jr z,wait_release
wait_press:
        call space
        jr nz,wait_press
        jp start

; Z when SPACE is held. Reads the keyboard matrix without the BIOS.
space:  in a,(#AA)
        and #F0
        or 8
        out (#AA),a
        in a,(#A9)
        and 1
        ret

; Announce stage A and remember it for STORE.
stage:  ld (RESULTS+7),a
        push af
        ld a,TX_STAGE
        call tx
        pop af
        jp tx

; Record carry (set = failed) for the current stage. Preserves AF.
store:  push af
        ld c,R_PASS
        jr nc,store1
        ld c,R_FAIL
store1: ld a,(RESULTS+7)
        dec a
        ld e,a
        ld d,0
        ld hl,RESULTS
        add hl,de
        ld (hl),c
        pop af
        ret

; Send A to the Pico. Preserves everything.
tx:     push hl
        push af
        ld h,TXPAGE
        ld l,a
        ld a,(hl)
        pop af
        pop hl
        ret

; ---------------------------------------------------------------- VDP access

; R#C = B. Changes A.
wreg:   ld a,b
        out (VDPCTRL),a
        ld a,c
        or #80
        out (VDPCTRL),a
        ret

macro   VREG reg,val
        ld bc,{val}*256+{reg}
        call wreg
mend

; Point the VDP at 16K bank E, offset HL. Changes A and BC.
vread:  ld b,e
        ld c,14
        call wreg
        ld a,l
        out (VDPCTRL),a
        ld a,h
        and #3F
        out (VDPCTRL),a
        nop
        nop
        ret
vwrite: ld b,e
        ld c,14
        call wreg
        ld a,l
        out (VDPCTRL),a
        ld a,h
        and #3F
        or #40
        out (VDPCTRL),a
        ret

; Known state: blanked, interrupts and sprites off, machine's own TV standard.
; High registers go first because an MSX1 VDP aliases them onto R#0-R#7.
initvdp:
        ld a,(RG9SAV)
        and 2
        ld b,a
        ld c,9
        call wreg
        ld a,(VDPID)
        cp 2
        jr nz,init1
        VREG 25,0
        VREG 26,0
        VREG 27,0
init1:  VREG 46,0               ; stop any running command
        VREG 45,0               ; CPU access to main VRAM
        VREG 23,0
        VREG 18,0
        VREG 17,0
        VREG 15,0
        VREG 14,0
        VREG 11,0
        VREG 10,0
        VREG 8,#0A              ; 64K DRAMs, sprites off
        VREG 0,0
        VREG 1,0
        ret

; Wait C x 10 ms at 3.58 MHz. Changes A, C and DE.
delay:  ld de,1193
delay1: dec de
        ld a,d
        or e
        jr nz,delay1
        dec c
        jr nz,delay
        ret

; ------------------------------------------------------------- 1 identification

test_id:
        call initvdp
        VREG 15,1
        in a,(VDPCTRL)
id_read:
        rrca
        and #1F
        ld (VDPID),a
        VREG 15,0
        ld a,(MSXVER)           ; an MSX1 VDP has no S#1 to read
        or a
        jr z,id_msx1
        ld a,(VDPID)
        or a
        ret z                   ; V9938
        cp 2
        ret z                   ; V9958
        scf
        ret
id_msx1:
        ld a,#FF
        ld (VDPID),a
        scf
        ret

; ------------------------------------------------------- 2 sync, from S#2 flags

test_sync:
        call initvdp
        VREG 9,0
        call count_lines
        ld (LINES_N),de
        ld hl,262
        call near
        push af
        VREG 9,2
        call count_lines
        ld (LINES_P),de
        ld hl,313
        call near
        pop bc                  ; C bit 0 = carry of the NTSC check
        jr c,sync1
        rr c
sync1:  push af
        call initvdp
        pop af
        ret

; Carry unless DE is within 2 of HL.
near:   inc hl
        inc hl
        or a
        sbc hl,de
        ret c
        ld a,h
        or a
        jr nz,near1
        ld a,l
        cp 5
        ccf
        ret
near1:  scf
        ret

; DE = horizontal retraces in one frame, 0 when either flag is stuck.
count_lines:
        ld c,10
        call delay              ; let the new standard settle
        VREG 15,2
        ld c,0                  ; find the start of vertical retrace
        call wait_vr
        jr c,cl_bad
        ld c,#40
        call wait_vr
        jr c,cl_bad
        ld de,0
cl_vr:  call one_line
        jr c,cl_bad
        in a,(VDPCTRL)
        and #40
        jr nz,cl_vr
cl_act: call one_line
        jr c,cl_bad
        in a,(VDPCTRL)
        and #40
        jr z,cl_act
        ret
cl_bad: ld de,0
        ret

; Wait until VR equals C. Carry on timeout.
wait_vr:
        ld hl,0
wv1:    in a,(VDPCTRL)
        and #40
        cp c
        ret z
        dec hl
        ld a,h
        or l
        jr nz,wv1
        scf
        ret

; Wait for one HR pulse and count it. Carry on timeout or runaway count.
one_line:
        ld b,0
ol1:    in a,(VDPCTRL)
ol1_read:
        and #20
        jr nz,ol2
        djnz ol1
        scf
        ret
ol2:    ld b,0
ol3:    in a,(VDPCTRL)
        and #20
        jr z,ol4
        djnz ol3
        scf
        ret
ol4:    inc de
        ld a,3
        cp d
        ret

; ------------------------------------------------------------------- 3 VRAM

; Same address-dependent pattern as the bench tester, then its inverse.
test_vram:
        call initvdp
        xor a
        call vram_pass
        ret c
        ld a,#FF
vram_pass:
        ld (INVERT),a
        ld e,0
vw_bank:
        ld a,e                  ; moving backdrop shows the test is alive
        add a,2
        ld b,a
        ld c,7
        call wreg
        ld hl,0
        call vwrite
        ld d,0
vw_page:
        call pattern
        ld l,0
vw1:    ld a,l
        xor c
        out (VDPDATA),a
        inc l
        jp nz,vw1
        inc d
        ld a,d
        cp 64
        jr nz,vw_page
        inc e
        ld a,e
        cp 8
        jr nz,vw_bank
vram_verify:
        ld e,0
vr_bank:
        ld a,e
        add a,2
        ld b,a
        ld c,7
        call wreg
        ld hl,0
        call vread
        ld d,0
vr_page:
        call pattern
        ld l,0
vr1:    in a,(VDPDATA)
        xor c
        cp l
        jr nz,vr_bad
        inc l
        jp nz,vr1
        inc d
        ld a,d
        cp 64
        jr nz,vr_page
        inc e
        ld a,e
        cp 8
        jr nz,vr_bank
        or a
        ret
vr_bad: xor c                   ; undo the comparison to recover the byte read
        ld (F_GOT),a
        ld a,l
        ld (F_LOW),a
        xor c
        ld (F_WANT),a
        ld a,e                  ; address bits 15-8 and 16
        rrca
        rrca
        and #C0
        or d
        ld (F_PAGE),a
        ld a,e
        rrca
        rrca
        and 1
        ld (F_BANK),a
        scf
        ret

; C = the part of the pattern that is constant over page D of bank E.
pattern:
        ld a,e
        rrca
        rrca
        ld b,a
        and #C0
        or d
        ld c,a
        ld a,b
        and 1
        xor c
        xor #5A
        ld c,a
        ld a,(INVERT)
        xor c
        ld c,a
        ret

; -------------------------------------------------------------- 4 interrupts

test_int:
        call initvdp
        ld hl,IM2TAB            ; private vectors, whatever the bus floats to
        ld de,IM2TAB+1
        ld bc,256
        ld (hl),IM2JP>>8
        ldir
        ld a,#C3
        ld (IM2JP),a
        ld hl,isr
        ld (IM2JP+1),hl
        ld a,IM2TAB>>8
        ld i,a
        im 2
        call int_checks
        push af
        di
        im 1
        call initvdp
        pop af
        ret

int_checks:
        call int_clear
        VREG 1,#60              ; display and VBlank interrupt on
        ei
ints_off:
        ld c,10
        call delay              ; 5 PAL or 6 NTSC frames
        di
        VREG 1,#40
        ld a,(INTCNT)
        cp 3
        ret c
        cp 10
        ccf
        ret c
        ld a,(INTS0)            ; F must have been set every time
        rlca
        ccf
        ret c
        call int_clear          ; and /INT must stay high once disabled
        ei
        ld c,5
        call delay
        di
        ld a,(INTCNT)
        or a
        scf
        ret nz

        VREG 19,100             ; line interrupt flag, polled
        VREG 15,1
        VREG 0,#10
        in a,(VDPCTRL)
        ld de,0
li1:    in a,(VDPCTRL)
        rrca
        jr c,li2
        dec de
        ld a,d
        or e
        jr nz,li1
        scf
        ret
li2:    in a,(VDPCTRL)          ; reading S#1 must have cleared FH
        rrca
        ret

int_clear:
        VREG 15,0
        in a,(VDPCTRL)
        xor a
        ld (INTCNT),a
        dec a
        ld (INTS0),a
        ret

isr:    push af
        push hl
        ld hl,INTS0
        in a,(VDPCTRL)
        and (hl)
        ld (hl),a
        ld hl,INTCNT
        inc (hl)
        ld a,(hl)
        cp 32                   ; /INT stuck low: leave interrupts off
        jr nc,isr1
        pop hl
        pop af
        ei
        ret
isr1:   pop hl
        pop af
        ret

; ---------------------------------------------------------- 5 command engine

test_cmd:
        call initvdp
        VREG 0,#06              ; GRAPHIC 4, 128 bytes per line
        VREG 1,#40
        VREG 2,#1F
        VREG 15,2
        call cmd_checks
        push af
        call initvdp
        pop af
        ret

cmd_checks:
        ld hl,0                 ; guard byte just below the filled area
        ld e,l
        ld h,#10
        call vwrite
        ld a,#3C
        out (VDPDATA),a
        ld hl,cmd_fill          ; 256x32 pixels of #A5
        call command
        ret c
cmd_filled:
        ld hl,0
        ld e,0
        call vread
        ld de,#1000
cf1:    in a,(VDPDATA)
        cp #A5
        scf
        ret nz
        dec de
        ld a,d
        or e
        jr nz,cf1
        in a,(VDPDATA)
        cp #3C
        scf
        ret nz

        ld hl,0                 ; 256-byte ramp on lines 0-1
        ld e,0
        call vwrite
        xor a
cr1:    out (VDPDATA),a
        inc a
        nop
        jr nz,cr1
        ld hl,cmd_copy          ; copy it to line 64
        call command
        ret c
        ld d,0
        call check_ramp
        ret c
        ld hl,cmd_xor           ; invert alternate bits of the copy
        call command
        ret c
        ld d,#55

; Compare 256 bytes at line 64 with ramp XOR D.
check_ramp:
        ld hl,64*128
        ld e,0
        call vread
        ld l,0
cp1:    in a,(VDPDATA)
        xor d
        cp l
        scf
        ret nz
        inc l
        jr nz,cp1
        or a
        ret

; Run the 15-byte command block at HL. S#2 must be selected. Carry on timeout.
command:
        VREG 17,32
        ld bc,15*256+VDPIND
        otir
        ld de,0
cmd1:   in a,(VDPCTRL)
        rrca
        ret nc
        dec de
        ld a,d
        or e
        jr nz,cmd1
        scf
        ret

;                SX SY DX DY  NX  NY  CLR ARG CMD
cmd_fill: defw 0, 0, 0, 0, 256, 32
          defb #A5,0,#C0        ; HMMV
cmd_copy: defw 0, 0, 0, 64, 256, 2
          defb 0,0,#D0          ; HMMM
cmd_xor:  defw 0, 0, 0, 64, 256, 2
          defb 5,0,#83          ; LMMV, XOR

; --------------------------------------------------------- 6 sprite collision

test_sprite:
        call initvdp
        ld hl,#3800             ; pattern 0: solid 8x8
        ld e,0
        call vwrite
        ld b,8
        ld a,#FF
sp1:    out (VDPDATA),a
        nop
        djnz sp1
        VREG 6,#07
        VREG 5,#36              ; attributes at #1B00
        ld a,84                 ; overlapping
        call sprite_flag
        and #20
        jr z,sp_bad
        ld a,200                ; apart
        call sprite_flag
        and #20
        jr nz,sp_bad
        call initvdp
        or a
        ret
sp_bad: call initvdp
        scf
        ret

; Place the second sprite at X=A and return S#0 after two full frames.
sprite_flag:
        push af
        VREG 1,0
        ld hl,#1B00
        ld e,0
        call vwrite
        ld hl,sprites
        ld bc,5*256+VDPDATA
        otir
        pop af
        out (VDPDATA),a
        ld hl,sprites+6
        ld bc,3*256+VDPDATA
        otir
        VREG 8,#08
        VREG 1,#40
sprite_wait:
        ld c,5
        call delay
        in a,(VDPCTRL)          ; clear old flags
        ld c,5
        call delay
        in a,(VDPCTRL)
        ret
sprites: defb 80,80,0,15        ; Y, X, pattern, colour
         defb 84,84,0,15
         defb 208               ; end of list

; ------------------------------------------------------------------ display

; Full-screen red, green and blue. Judged by eye.
show_rgb:
        call initvdp
        call palette
        ld a,8
rgb1:   push af
        ld b,a
        ld c,7
        call wreg
        ld c,70
        call delay
        pop af
        inc a
        cp 11
        jr nz,rgb1
        ret

palette:
        ld hl,colours_tab
pal1:   ld a,(hl)
        inc a
        ret z
        ld b,(hl)
        inc hl
        ld c,16
        call wreg
        ld a,(hl)
        inc hl
        out (VDPPAL),a
        ld a,(hl)
        inc hl
        out (VDPPAL),a
        jr pal1
;                 index, red/blue, green
colours_tab: defb 2,#00,2       ; dark green: pass background
             defb 6,#40,0       ; dark red: fail background
             defb 8,#70,0
             defb 9,#00,7
             defb 10,#07,0
             defb 15,#77,7
             defb #FF

show_result:
        call initvdp
        call palette
        VREG 2,0
        VREG 4,1
        VREG 1,#10              ; 40-column text, still blanked
        ld hl,#0800
        ld e,0
        call vwrite
        ld hl,(CGTABL)
        ld bc,#0800
font1:  ld a,(hl)
        out (VDPDATA),a
        inc hl
        dec bc
        ld a,b
        or c
        jr nz,font1
        ld hl,0
        call vwrite
        ld bc,40*24
clr1:   ld a,' '
        out (VDPDATA),a
        dec bc
        ld a,b
        or c
        jr nz,clr1

        ld hl,1*40+4
        ld de,t_title
        call prtat
        call crlf

        ld hl,3*40+4
        ld de,t_vdp
        call prtat
        ld a,(VDPID)
        ld de,t_v9938
        or a
        jr z,sr1
        ld de,t_v9958
        cp 2
        jr z,sr1
        ld de,t_msx1
        inc a
        jr z,sr1
        ld de,t_unknown
        call puts
        ld a,(VDPID)
        call hex
        jr sr2
sr1:    call puts
sr2:    call crlf

        ld ix,RESULTS               ; one line per stage
        ld de,t_stages
        ld hl,6*40+4
        ld b,NSTAGES
sr3:    push bc
        push hl
        call prtat
        push de
        ld a,(ix+0)
        inc ix
        ld de,t_pass
        cp R_PASS
        jr z,sr4
        ld de,t_fail
        cp R_FAIL
        jr z,sr4
        ld de,t_skip
sr4:    call puts
        call crlf
        pop de
        pop hl
        ld bc,40
        add hl,bc
        pop bc
        djnz sr3

        ld a,(RESULTS+1)            ; details
        cp R_SKIP
        jr z,sr5
        ld hl,13*40+4
        ld de,t_lines
        call prtat
        ld hl,(LINES_N)
        call dec3
        ld de,t_pal
        call puts
        ld hl,(LINES_P)
        call dec3
        call crlf
sr5:    ld a,(RESULTS+2)
        cp R_FAIL
        jr nz,sr6
        ld hl,14*40+4
        ld de,t_bad
        call prtat
        ld a,(F_BANK)
        add a,'0'
        call emit
        ld a,(F_PAGE)
        call hex
        ld a,(F_LOW)
        call hex
        ld de,t_wrote
        call puts
        ld a,(F_WANT)
        call hex
        ld de,t_read
        call puts
        ld a,(F_GOT)
        call hex
        call crlf

sr6:    ld hl,RESULTS               ; overall verdict: every stage must pass
        ld b,NSTAGES
        ld c,TX_PASS
sr7:    ld a,(hl)
        inc hl
        cp R_PASS
        jr z,sr8
        ld c,TX_FAIL
sr8:    djnz sr7
        push bc
        ld hl,17*40+4
        ld de,t_result
        call prtat
        pop bc
        push bc
        ld a,c
        ld de,t_pass
        cp TX_PASS
        jr z,sr9
        ld de,t_fail
sr9:    call puts
        call crlf
        ld hl,20*40+4
        ld de,t_again
        call prtat
        call crlf
        pop bc
        ld a,c
        call tx
        cp TX_PASS
        ld b,#F2
        jr z,sr10
        ld b,#F6                ; visible even when the text is unreadable
sr10:   ld c,7
        call wreg
        VREG 1,#50
result_shown:
        ret

; Print the zero-terminated string DE at screen offset HL. DE ends after it.
prtat:  push de
        ld e,0
        call vwrite
        pop de
puts:   ld a,(de)
        inc de
        or a
        ret z
        call emit
        jr puts

emit:   out (VDPDATA),a         ; screen and Pico serial log
        jp tx

crlf:   ld a,13
        call tx
        ld a,10
        jp tx

hex:    push af
        rrca
        rrca
        rrca
        rrca
        call hex1
        pop af
hex1:   and 15
        add a,'0'
        cp '9'+1
        jr c,emit
        add a,7
        jr emit

; HL as three decimal digits, HL < 1000.
dec3:   ld de,100
        call digit
        ld de,10
        call digit
        ld a,l
        add a,'0'
        jr emit
digit:  ld a,'0'-1
dg1:    inc a
        or a
        sbc hl,de
        jr nc,dg1
        add hl,de
        jr emit

t_title:   defb "V9938/V9958 CARTRIDGE TESTER",0
t_vdp:     defb "VDP: ",0
t_v9938:   defb "V9938",0
t_v9958:   defb "V9958",0
t_msx1:    defb "MSX1 - NEEDS MSX2 OR LATER",0
t_unknown: defb "UNKNOWN, ID ",0
t_stages:  defb "1 IDENTIFICATION   ",0
           defb "2 SYNC FLAGS       ",0
           defb "3 VRAM 128K        ",0
           defb "4 INTERRUPTS       ",0
           defb "5 COMMAND ENGINE   ",0
           defb "6 SPRITE COLLISION ",0
t_pass:    defb "PASS",0
t_fail:    defb "FAIL",0
t_skip:    defb "SKIP",0
t_lines:   defb "LINES: NTSC ",0
t_pal:     defb "  PAL ",0
t_bad:     defb "VRAM ",0
t_wrote:   defb " WROTE ",0
t_read:    defb " READ ",0
t_result:  defb "RESULT: ",0
t_again:   defb "SPACE = TEST AGAIN",0

        assert $<=#5E00
        defs #6000-$,#FF
