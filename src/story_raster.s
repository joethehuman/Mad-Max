; Cycle-timed CGB palette streaming based on the GBDK-2020 CC0 hicolor example.
; Run on the fixed bank so the raster stack can address all 512 MBC5 banks.
.module story_raster
.globl _story_active, _story_elapsed, _tape_elapsed, _tape_shot, _tape_score_frame
.globl _story_skip_mask, _story_keys, _story_sound_enabled, _joypad
.globl _story_lengths, _story_emit, _story_rewind_audio, _story_audio_overflow
.globl _story_catalog, _story_init, _story_field, _story_flip, __current_bank
.globl _story_bank, _story_next, _story_ticks, _story_fade, _story_cel
.globl _story_pages, _story_page, _story_tape_marks
.area _DATA
_story_bank:: .ds 2
_story_page:: .ds 1
_story_next:: .ds 2
next_page: .ds 1
next_tiles: .ds 2
next_tiles_page: .ds 1
_story_ticks:: .ds 1
_story_fade:: .ds 1
_story_caption_state:: .ds 1
job_pos: .ds 1
job_stop: .ds 1
_story_cel:: .ds 1
.globl _story_holding
story_sp: .ds 2
audio_cursor: .ds 2
audio_bank: .ds 1
audio_one_bank: .ds 1
_story_audio_overflow:: .ds 1
front: .ds 1
.area _HOME
_story_catalog::
    .rept 14
        .db 0
    .endm
_story_pages::
    .ds 7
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

bank_hl:
    ld a,(hl+)
    ld (0x2000),a
    ld a,(hl)
    ld (0x3000),a
    ret
restore_bank:
    xor a
    ld (0x3000),a
    ldh a,(__current_bank)
    ld (0x2000),a
    ret
frame_info:
    ; Header holds successor banks/pages, exposure/interaction state, precomputed
    ; DMA job bounds and, finally, a tile pointer used only on film entry.
    ld a,(_story_page)
    ld h,a
    ld l,#0
    ld de,#_story_next
    .rept 11
        ld a,(hl+)
        ld (de),a
        inc de
    .endm
    ret
_story_init::
    ld hl,#_story_bank
    call bank_hl
    call frame_info
    ld a,(hl+)
    ld b,a
    ld a,(hl+)
    ld c,a
    ld a,(hl)
    ld h,a
    ld l,#0
    ld a,b
    ld (0x2000),a
    ld a,c
    ld (0x3000),a
    xor a
    ld (front),a
    ld (_story_cel),a
    ldh (0x41),a
    ld b,#4
initial_stage:
    push bc
initial_vblank:
    ldh a,(0x44)
    cp #144
    jr nz,initial_vblank
    call dma
    call dma
    pop bc
    dec b
    jr nz,initial_stage
    call audio_field
first_display_vblank:
    ldh a,(0x44)
    cp #144
    jr nz,first_display_vblank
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
_story_field::
    ld hl,#_story_bank
    call bank_hl
    call raster
    ; Once the last visible row has the correct palette, its remaining LCD
    ; time is available for the next APU event ahead of the VBlank DMA.
    ld a,(_story_holding)
    or a
    jr nz,sample_keys
    call film_clock
    call audio_field
sample_keys:
    ld a,(_story_skip_mask)
    or a
    jr z,wait_dma
    call _joypad
    ld (_story_keys),a
wait_dma:
    ldh a,(0x44)
    cp #144
    jr c,wait_dma
    ld a,(job_pos)
    ld l,a
    ld a,(job_stop)
    cp l
    jr z,field_end
    ld a,l
    add a,#12
    ld (job_pos),a
    ld a,(next_tiles)
    ld (0x2000),a
    ld a,(next_tiles+1)
    ld (0x3000),a
    ld a,(next_tiles_page)
    ld h,a
    call dma
    call dma
field_end:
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
    ld hl,#_story_next
    call bank_hl
    ld a,(_story_next)
    ld (_story_bank),a
    ld a,(_story_next+1)
    ld (_story_bank+1),a
    ld a,(next_page)
    ld (_story_page),a
    call frame_info
    jp restore_bank
; Six bytes per job: VRAM bank plus registers HDMA1..5. Bit 7 of HDMA5=0 (GDMA).
dma:
    ld a,(hl+)
    ldh (0x4f),a
    ld c,#0x51
    .rept 5
        ld a,(hl+)
        ldh (c),a
        inc c
    .endm
    ret

; Cycle-sensitive. SP temporarily streams RGB555 words from the mapped ROM bank.
; Seed all eight palettes during VBlank, then replace alternating groups of four.
raster:
    ld (story_sp),sp
    ld a,(_story_page)
    ld h,a
    ld l,#16
    ld sp,hl
    ld hl,#0xff68
    ld a,#0x80               ; BG palette index zero with auto-increment
    ld (hl+),a               ; HL now points to the color data register
    .rept 32
        pop de
        ld (hl),e
        ld (hl),d
    .endm
wait_for_display:
    ldh a,(0x41)
    bit 1,a
    jr z,wait_for_display
raster_line:
    pop bc
    pop de
    xor a
    ldh (0x0f),a
    halt                     ; resume on mode-0 request, with four bytes ready
    ld (hl),c
    ld (hl),b
    ld (hl),e
    ld (hl),d
    .rept 14
        pop de
        ld (hl),e
        ld (hl),d
    .endm
    ldh a,(0x44)
    cp #143
    jr c,raster_line
    ld a,(story_sp)
    ld l,a
    ld a,(story_sp+1)
    ld h,a
    ld sp,hl
    ret
