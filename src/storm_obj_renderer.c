#pragma bank 111
#include <gb/gb.h>
#include <stdint.h>
#include "storm_obj.h"

/* Link after the signed course code/table to preserve all old string
   addresses. SDCC emits a page-carry branch for each cue character; moving
   an unrelated string would change HBlank waits and physical input timing. */
extern uint8_t finale;
extern uint16_t view_x, left_col;
extern uint8_t loaded, slot;

/* A second entry to draw_max, executing initially in the course's ROM bank
   111. It selects the lossless packed OBJ bank, then joins the stock renderer.
   Same count and upload length. Stable path reaches the existing loop at 448 T;
   both changed-pose paths reach the existing upload CALL at 732 T before
   the CALL itself. No IRQ or additional WRAM. One byte of the Chapter 1
   film scratch is available exclusively after the film and before reentry. */
extern uint8_t film_row_workspace[2][385];
extern const uint8_t storm_masks[1536];
static void storm_latch(void) NONBANKED NAKED {
    __asm
        ld (#_rROMB0),a
        jp (hl)
    __endasm;
}
void storm_draw_max(uint8_t pose,uint8_t x,uint8_t y,uint8_t scroll) NAKED{
    pose;x;y;scroll;
    __asm
        add sp,#-16
        ldhl sp,#12
        ld (hl-),a
        ld (hl),e
        ldhl sp,#0
        ld (hl),#111
        ld bc,#_poses
        ld l,a
        ld h,#0
        add hl,hl
        add hl,hl
        add hl,hl
        add hl,bc
        ld c,l
        ld b,h
        ld hl,#4
        add hl,bc
        ld a,(hl+)
        ld e,a
        ld d,(hl)
        ldhl sp,#14
        ld a,e
        ld (hl+),a
        ld (hl),d
        xor a
        ldh (__shadow_OAM_base),a
        inc c ; count field is one byte beyond pose; ABI checker excludes wrap
        ldhl sp,#9
        ld (hl),c
        inc hl
        ld (hl),b
        dec c
        ld a,(_loaded)
        ldhl sp,#12
        cp (hl)
        jr z,same_layout$
        ld a,(hl)
        cp #29
        jr nz,from_window$
        ld a,#150
        .rept 28
        nop
        .endm
        jr chosen$
    from_window$:
        ; One byte per camera tile. Adding 1024 selects the shorter finale.
        ld a,(_finale)
        add a,a
        add a,a
        ld hl,#_left_col+1
        add a,(hl)
        ld d,a
        dec hl
        ld e,(hl)
        ld hl,#_storm_masks
        add hl,de
        ld a,(_view_x)
        and #7
        cp (hl)
        sbc a,a
        and #150
    chosen$:
        ld (_film_row_workspace+1),a
        xor a
        ldh (_VBK_REG),a
        ld hl,#6
        add hl,bc
        ld a,(hl+)
        ld d,(hl)
        ld e,a
        push de
        inc c
        ld a,(bc)
        ld d,a
        dec c
        ld hl,#_slot
        ld a,(hl)
        xor #32
        ld (hl),a
        ld e,a
        push de
        ld a,(_film_row_workspace+1)
        ld hl,#(_storm_after_bank_latch+63)
        jr selected$
    same_layout$:
        .rept 11
        nop
        .endm
        ld a,(_film_row_workspace+1)
        ld hl,#(_storm_after_bank_latch+74)
    selected$:
        ld e,a
        ld a,(bc)
        add a,e
        ldh (__current_bank),a
        jp _storm_latch
    __endasm;
}
