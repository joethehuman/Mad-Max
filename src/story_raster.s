; Cycle-timed CGB palette streaming based on the GBDK-2020 CC0 hicolor example.
; Run on the fixed bank so the raster stack can address all 512 MBC5 banks.
.module story_raster
.globl _story_active, _story_elapsed, _tape_elapsed, _tape_shot, _tape_score_frame
.globl _story_skip_mask, _story_keys, _story_sound_enabled, _joypad
.globl _story_lengths, _story_emit, _story_rewind_audio, _story_audio_overflow
.globl _story_catalog, _story_init, _story_field, _story_flip, __current_bank
.globl _story_bank, _story_next, _story_ticks, _story_fade, _story_cel
PALETTE_STREAM = 0x5900
.area _DATA
_story_bank:: .ds 2
_story_next:: .ds 2
_story_ticks:: .ds 1
_story_fade:: .ds 1
_story_cel:: .ds 1
_story_caption_state:: .ds 1
.globl _story_holding
story_sp: .ds 2
audio_cursor: .ds 2
audio_bank: .ds 1
_story_audio_overflow:: .ds 1
front: .ds 1
stage: .ds 1
.area _HOME
_story_catalog::
    .rept 14
        .db 0
    .endm
_story_lengths::
    .rept 14
        .db 0
    .endm
; CGB WRAM banks 2..7 hold the timed APU register stream. The game lives in
; banks 0/1. No stack access or interrupt may occur during this bank switch.
_story_rewind_audio::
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
    start_audio
audio_loop:
    ld a,(hl+)
    ld c,a
    advance_audio
    ld a,c
    or a
    jr z,end_audio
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
    or a
    jr nz,after_bed_cut
    ld a,l
    cp #174                  ; the shaft cuts to the bedside
    ret nz
    ld a,#2
    ld (_tape_shot),a
    ret
after_bed_cut:
    dec a
    jr nz,increment_score
    ld a,l
    cp #2                    ; tick 258, Lucas presses Play
    jr nz,after_press
    xor a
    ld (_tape_score_frame),a
    ld (_tape_score_frame+1),a
    ret
after_press:
    cp #7                    ; score starts five refreshes after Play
    ret c
    cp #136                  ; tick 392, cut back to the shaft
    jr nz,increment_score
    ld a,#3
    ld (_tape_shot),a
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
    ld hl,#0x6b20
    ld a,(hl+)
    ld (_story_ticks),a
    ld a,(hl+)
    ld (_story_next),a
    ld a,(hl+)
    ld (_story_next+1),a
    ld a,(hl+)
    ld (_story_fade),a
    ld a,(hl)
    ld (_story_caption_state),a
    ret
_story_init::
    ld hl,#_story_bank
    call bank_hl
    call frame_info
    xor a
    ld (front),a
    ld (_story_cel),a
    ld (stage),a
    ldh (0x41),a
    ld hl,#jobs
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
    ld a,(_story_next)
    ld b,a
    ld a,(_story_next+1)
    or b
    jr z,field_end
    ld a,(stage)
    cp #4
    jr z,field_end
    ld b,a
    inc a
    ld (stage),a
    ld a,(front)
    xor #1
    add a,a
    add a,a
    add a,b
    add a,a
    ld b,a
    add a,a
    add a,b
    add a,a
    ld l,a
    ld h,#0
    ld de,#jobs
    add hl,de
    push hl
    ld hl,#_story_next
    call bank_hl
    pop hl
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
    call frame_info
    xor a
    ld (stage),a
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
    ld sp,#PALETTE_STREAM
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

jobs:
    ; Load 93 then 87 tiles per VRAM bank. The shorter fourth upload leaves
    ; time to flip maps on a four-refresh exposure, even while polling input.
    .db 0x00, 0x40, 0x00, 0x00, 0x00, 0x5c
    .db 0x01, 0x56, 0x80, 0x18, 0x00, 0x08
    .db 0x00, 0x45, 0xd0, 0x05, 0xd0, 0x56
    .db 0x01, 0x57, 0x10, 0x18, 0x90, 0x08
    .db 0x01, 0x4b, 0x40, 0x00, 0x00, 0x5c
    .db 0x01, 0x57, 0xa0, 0x19, 0x20, 0x08
    .db 0x01, 0x51, 0x10, 0x05, 0xd0, 0x56
    .db 0x01, 0x58, 0x30, 0x19, 0xb0, 0x08
    .db 0x00, 0x40, 0x00, 0x0c, 0x00, 0x5c
    .db 0x01, 0x56, 0x80, 0x1c, 0x00, 0x08
    .db 0x00, 0x45, 0xd0, 0x11, 0xd0, 0x56
    .db 0x01, 0x57, 0x10, 0x1c, 0x90, 0x08
    .db 0x01, 0x4b, 0x40, 0x0c, 0x00, 0x5c
    .db 0x01, 0x57, 0xa0, 0x1d, 0x20, 0x08
    .db 0x01, 0x51, 0x10, 0x11, 0xd0, 0x56
    .db 0x01, 0x58, 0x30, 0x1d, 0xb0, 0x08
