; Cycle-timed CGB palette streaming based on the GBDK-2020 CC0 hicolor example.
; Run on the fixed bank while the raster streams native color spans from the MBC5 atlas.
.module story_raster
.globl _story_active, _story_elapsed, _tape_elapsed, _tape_shot, _tape_score_frame
.globl _story_skip_mask, _story_keys, _story_sound_enabled, _joypad
.globl _story_lengths, _story_emit, _story_rewind_audio, _story_audio_overflow
.globl _story_catalog, _story_init, _story_field, _story_flip, __current_bank
.globl _story_bank, _story_next, _story_ticks, _story_fade, _story_cel
.globl _story_addresses, _story_address, _story_tape_marks
.area _DATA
_story_bank:: .ds 1
_story_address:: .ds 2
; Keep the next fifteen bytes in the same order as the cartridge cel header.
_story_next:: .ds 1
next_address: .ds 2
_story_ticks:: .ds 1
_story_fade:: .ds 1
_story_caption_state:: .ds 1
next_plan_bank: .ds 1
next_plan_address: .ds 2
own_plan_bank: .ds 1
own_plan_address: .ds 2
seed_bank: .ds 1
seed_address: .ds 2
palette_program: .ds 2
plan_bank: .ds 1
plan_cursor: .ds 2
groups_left: .ds 1

_story_cel:: .ds 1
.globl _story_holding
story_sp: .ds 2
audio_cursor: .ds 2
audio_bank: .ds 1
audio_one_bank: .ds 1
_story_audio_overflow:: .ds 1
front: .ds 1
slow_count: .ds 1
.area _HRAM
; The display loop uses SP as a ROM palette pointer. Keep a bounded, bank-independent
; list of hidden-page transfers in HRAM so no call or push is needed on a scanline.
early_data: .ds 50
early_index: .ds 1
early_left: .ds 1
early_bank: .ds 1
early_blocks: .ds 1
early_src: .ds 2
early_dst: .ds 2
color_bank: .ds 1
palette_cursor: .ds 2
rows_left: .ds 1
.area _HOME
_story_catalog::
    .ds 7
_story_addresses::
    .ds 14
_story_lengths::
    .rept 14
        .db 0
    .endm
_story_tape_marks::
    .dw 0,0,0,0               ; bedside / Play / return to shaft / flare; native.json
; CGB WRAM banks 2..7 hold the timed APU register stream. The game lives in
; banks 0/1. No stack access or interrupt may occur during this bank switch.
_story_rewind_audio::
    ; The second rewind follows audio preparation. When the whole command
    ; stream fits in WRAM bank 2, playback needs no boundary test per byte.
    ld a,(audio_bank)
    cp #3
    ld a,#0
    jr nc,save_audio_mode
    inc a
save_audio_mode:
    ld (audio_one_bank),a
    xor a
    ld (audio_cursor),a
    ld a,#0xd0
    ld (audio_cursor+1),a
    ld a,#2
    ld (audio_bank),a
    ret

.macro start_audio
    ld a,(audio_cursor)
    ld l,a
    ld a,(audio_cursor+1)
    ld h,a
    ldh a,(0x70)
    ld d,a
    ld a,(audio_bank)
    ld b,a
    ldh (0x70),a
.endm
.macro advance_audio ?done
    ld a,h
    cp #0xe0
    jr nz,done
    ld h,#0xd0
    inc b
    ld a,b
    ldh (0x70),a
done:
.endm
end_audio:
    ld a,d
    ldh (0x70),a
    ld a,l
    ld (audio_cursor),a
    ld a,h
    ld (audio_cursor+1),a
    ld a,b
    ld (audio_bank),a
    ret
_story_emit::
    ld c,a
    ld a,(audio_bank)
    cp #8
    jr c,store_audio_byte
    ; A future, exceptionally dense score must never wrap into game WRAM.
    ld a,#1
    ld (_story_audio_overflow),a
    ret
store_audio_byte:
    start_audio
    ld a,c
    ld (hl+),a
    advance_audio
    jr end_audio
audio_field:
    ld a,(_story_sound_enabled)
    or a
    ret z
    ld a,(audio_one_bank)
    or a
    jr z,audio_across_banks
    start_audio
audio_short_loop:
    ld a,(hl+)
    or a
    jp z,end_audio
    ld c,a
    ld a,(hl+)
    ldh (c),a
    jr audio_short_loop
audio_across_banks:
    start_audio
audio_loop:
    ld a,(hl+)
    ld c,a
    advance_audio
    ld a,c
    or a
    jp z,end_audio
    ld a,(hl+)
    ldh (c),a
    advance_audio
    jr audio_loop

; Publish the active tape scene and its public transport clock during the
; last scanline. A page flip can then use the rest of VBlank for palettes.
film_clock:
    ld a,(_story_active)
    cp #6                    ; the reunion continues the running score
    jr z,increment_score
    cp #5
    ret nz
    ld a,(_story_elapsed)
    ld l,a
    ld (_tape_elapsed),a
    ld a,(_story_elapsed+1)
    ld (_tape_elapsed+1),a
    ld h,a
    ; The upcoming audio tick and transport counters share the edit's
    ; absolute field marks, including scores which cross a 256-field page.
    ld a,(_story_tape_marks+3)
    cp h
    jr c,tape_running
    jr nz,tape_before_press
    ld a,(_story_tape_marks+2)
    cp l
    jr c,tape_running
    jr nz,tape_before_press
    xor a
    ld (_tape_score_frame),a
    ld (_tape_score_frame+1),a
    ret
tape_before_press:
    ld a,(_story_tape_marks+1)
    cp h
    ret nz
    ld a,(_story_tape_marks)
    cp l
    ret nz
    ld a,#2
    ld (_tape_shot),a
    ret
tape_running:
    ld a,(_story_tape_marks+5)
    cp h
    jr nz,tape_start_score
    ld a,(_story_tape_marks+4)
    cp l
    jr nz,tape_start_score
    ld a,#3
    ld (_tape_shot),a
tape_start_score:
    ; Start score movement five fields after the button clicks.
    ld a,(_story_tape_marks+2)
    add a,#5
    ld b,a
    ld a,(_story_tape_marks+3)
    adc a,#0
    cp h
    jr c,increment_score
    ret nz
    ld a,b
    cp l
    jr z,increment_score
    ret nc
increment_score:
    ld hl,#_tape_score_frame
    inc (hl)
    ret nz
    inc hl
    inc (hl)
    ret

; Every pointer in the 4 MiB image uses an eight-bit ROM bank.
restore_bank:
    ldh a,(__current_bank)
    ld (0x2000),a
    ret

.macro load_word address
    ld a,(address)
    ld l,a
    ld a,(address+1)
    ld h,a
.endm
.macro save_word address
    ld a,l
    ld (address),a
    ld a,h
    ld (address+1),a
.endm

frame_info:
    ld a,(_story_bank)
    ld (0x2000),a
    load_word _story_address
    ld de,#_story_next
    .rept 15
        ld a,(hl+)
        ld (de),a
        inc de
    .endm
    save_word palette_program
    ret

; A = program bank, HL = program start. One group is consumed per LCD field.
set_plan:
    ld (plan_bank),a
    or a
    jr z,no_plan
    ld (0x2000),a
    ld a,(hl+)
    ld (groups_left),a
    save_word plan_cursor
    ret
no_plan:
    ld (groups_left),a
    ret
successor_plan:
    load_word next_plan_address
    ld a,(next_plan_bank)
    jp set_plan

_story_init::
    xor a
    ld (0x3000),a
    ld (front),a
    ld (_story_cel),a
    ldh (0x41),a
    call frame_info
    load_word own_plan_address
    ld a,(own_plan_bank)
    call set_plan
warmup:
    call begin_group
    call wait_new_vblank
    call transfer_group
    ld a,(groups_left)
    or a
    jr nz,warmup
    call successor_plan
    call audio_field
    call wait_new_vblank
    xor a
    ldh (0x42),a
    ldh (0x43),a
    ld a,#0x91
    ldh (0x40),a
    ld a,#2
    ldh (0xff),a
    ld a,#8
    ldh (0x41),a
    jp restore_bank
wait_new_vblank:
    ldh a,(0x44)
    cp #144
    jr nc,wait_new_vblank
wait_for_vblank:
    ldh a,(0x44)
    cp #144
    jr c,wait_for_vblank
    ret

_story_field::
    call seed_palettes
    call begin_group
    call raster
    ld a,(_story_holding)
    or a
    jr nz,sample_keys
    call film_clock
    call audio_field
sample_keys:
    ld a,(_story_skip_mask)
    or a
    jr z,field_transfer
    call _joypad
    ld (_story_keys),a
field_transfer:
    call wait_for_vblank
    call transfer_group
    jp restore_bank

_story_flip::
    ld hl,#_story_cel
    inc (hl)
    ld a,(front)
    xor #1
    ld (front),a
    ld a,#0x91
    jr z,set_page
    ld a,#0x89
set_page:
    ldh (0x40),a
    ld a,(_story_next)
    ld (_story_bank),a
    load_word next_address
    save_word _story_address
    call frame_info
    call successor_plan
    jp restore_bank

; Each group begins with its visible-strip and VBlank-strip counts. The
; startup plan has no visible strips while the first page is still dark.
begin_group:
    xor a
    ldh (early_left),a
    ld (slow_count),a
    ld hl,#groups_left
    ld a,(hl)
    or a
    ret z
    dec (hl)
    ld a,(plan_bank)
    ld (0x2000),a
    load_word plan_cursor
    ld a,(hl+)
    ldh (early_left),a
    ld b,a
    ld a,(hl+)
    ld (slow_count),a
    ld c,#<early_data
    ld a,c
    ldh (early_index),a
    ld a,b
    or a
    jr z,group_ready
copy_strip:
    .rept 5
        ld a,(hl+)
        ldh (c),a
        inc c
    .endm
    dec b
    jr nz,copy_strip
group_ready:
    save_word plan_cursor
    ret

transfer_group:
    ld a,(slow_count)
    or a
    ret z
    ld c,a
    ld a,(plan_bank)
    ld (0x2000),a
    load_word plan_cursor
next_transfer:
    ld a,(hl+)
    ld b,a
    ld a,(hl+)
    ldh (0x51),a
    ld a,(hl+)
    ldh (0x52),a
    swap a
    ldh (0x54),a
    ld a,(hl+)
    ldh (0x53),a
    rlca
    ldh (0x4f),a
    ld a,(hl+)
    ld d,a
    ld a,b
    ld (0x2000),a
    ld a,d
    ldh (0x55),a
    ld a,(plan_bank)
    ld (0x2000),a
    dec c
    jr nz,next_transfer
group_done:
    save_word plan_cursor
    ret

; Switch sources before HBlank. Adjacent rows in the same ROM span continue
; directly from SP. Interrupts stay disabled while SP reads palette colors.
.macro palette_row ?continuing,?ready
    ldh a,(rows_left)
    or a
    jr nz,continuing
    ld a,(_story_bank)
    ld (0x2000),a
    ldh a,(palette_cursor)
    ld l,a
    ldh a,(palette_cursor+1)
    ld h,a
    ld sp,hl
    pop de                  ; E = source bank, D = address high
    pop bc                  ; C = address low and run length
    dec sp                  ; the next span begins three bytes later
    ld (palette_cursor),sp
    ld a,e
    ldh (color_bank),a
    ld (0x2000),a
    ld h,d
    ld a,c
    and #0xe0
    ld l,a
    ld sp,hl
    ld hl,#0xff69
    ld a,c
    and #31
    jr ready
continuing:
    dec a
ready:
    ldh (rows_left),a
.endm

; Seed all eight top-row palettes in VBlank, before copying the next tile
; descriptors. The bytes are contiguous even when the following rows are
; scattered through the atlas. The first visible line can then draw at once.
seed_palettes:
    ld (story_sp),sp
    ld a,(seed_bank)
    ld (0x2000),a
    load_word seed_address
    ld sp,hl
    ld hl,#0xff69
    ld a,#0x80
    ldh (0x68),a
    .rept 32
        pop de
        ld (hl),e
        ld (hl),d
    .endm
    load_word story_sp
    ld sp,hl
    ret

.macro prepare_ink
    pop bc
    pop de
.endm
.macro await_hblank
    halt
    nop                      ; a pending STAT with IME off can repeat this fetch
    xor a
    ldh (0x0f),a             ; acknowledge this HBlank only after it arrives
.endm
.macro write_ink
    ld (hl),c
    ld (hl),b
    ld (hl),e
    ld (hl),d
    .rept 14
        pop de
        ld (hl),e
        ld (hl),d
    .endm
.endm

.macro finish_palette_row
    prepare_ink
    await_hblank
    write_ink
.endm

raster:
    ld (story_sp),sp
    load_word palette_program
    save_word palette_cursor
    xor a
    ldh (rows_left),a
    ldh (0x0f),a
wait_for_display:
    ldh a,(0x41)
    bit 1,a
    jr z,wait_for_display
    ldh a,(early_left)
    or a
    jp z,raster_line
    ; The first line follows the tile and cel bookkeeping in VBlank. Give
    ; that palette the entire scanline before starting hidden-page work.
    palette_row
    finish_palette_row
; One setup step per line. The intervening regular line after every transfer
; leaves the full setup window for the next palette even at a ROM span boundary.
strip_source:
    palette_row
    ldh a,(early_index)
    ld c,a
    ldh a,(c)
    ldh (early_bank),a
    inc c
    ldh a,(c)
    ldh (early_src+1),a
    inc c
    ldh a,(c)
    and #0xf0
    ldh (early_src),a
    ldh a,(c)
    swap a
    and #0xf0
    ldh (early_dst),a
    inc c
    ld a,c
    ldh (early_index),a
    finish_palette_row
strip_destination:
    palette_row
    ldh a,(early_index)
    ld c,a
    ldh a,(c)
    ldh (early_dst+1),a
    rlca
    ldh (0x4f),a
    inc c
    ldh a,(c)
    inc a
    ldh (early_blocks),a
    inc c
    ld a,c
    ldh (early_index),a
    finish_palette_row
; Program both addresses for each block; the CGB DMA registers are write-only.
; Prepare one address per scanline while scanout is busy, then use HBlank for
; the transfer itself. Advance the full address across low-byte boundaries.
strip_block:
    palette_row
    ldh a,(early_src)
    ldh (0x52),a
    add a,#16
    ldh (early_src),a
    ldh a,(early_src+1)
    ldh (0x51),a
    adc a,#0
    ldh (early_src+1),a
    finish_palette_row
    palette_row
    ldh a,(early_dst)
    ldh (0x54),a
    add a,#16
    ldh (early_dst),a
    ldh a,(early_dst+1)
    ldh (0x53),a
    adc a,#0
    ldh (early_dst+1),a
    prepare_ink
    ldh a,(early_bank)
    ld (0x2000),a
    await_hblank
    ; One aligned 16-byte GDMA begins at HBlank.
    xor a
    ldh (0x55),a
    ldh a,(color_bank)
    ld (0x2000),a
    write_ink
    palette_row
    finish_palette_row
    ldh a,(early_blocks)
    dec a
    ldh (early_blocks),a
    jp nz,strip_block
    ldh a,(early_left)
    dec a
    ldh (early_left),a
    jp nz,strip_source
raster_line:
    palette_row
    finish_palette_row
    ldh a,(0x44)
    cp #143
    jp c,raster_line
    load_word story_sp
    ld sp,hl
    ret
