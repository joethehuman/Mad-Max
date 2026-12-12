#include "motion_video.h"

/* A short GDMA to a hidden slot cannot steal tile fetches from the LCD.
   Waiting for bit 1 clear leaves at least the entire following OAM scan
   (40 double-speed M-cycles). The poll exit + GDMA trigger + one block
   take under 30. Explicit addresses also work on emulators that reset
   HDMA1..4. No transfer is live across a bank change or a frame wait. */
void stream_tiles(const uint8_t *source,uint16_t destination,uint8_t tiles){
    if(!(LCDC_REG&LCDCF_ON)){
        HDMA1_REG=(uint16_t)source>>8;HDMA2_REG=(uint8_t)(uint16_t)source;
        HDMA3_REG=destination>>8;HDMA4_REG=(uint8_t)destination;
        HDMA5_REG=tiles-1;
        return;
    }
    do {
        HDMA1_REG=(uint16_t)source>>8;HDMA2_REG=(uint8_t)(uint16_t)source;
        HDMA3_REG=destination>>8;HDMA4_REG=(uint8_t)destination;
        __critical {
            while(STAT_REG&2){}
            HDMA5_REG=0;
        }
        source+=16;
        destination+=16;
    }while(--tiles);
}

/* Unroll the tile, not the column. The road and storm use the same 16-bit
   byte offsets into a dictionary in the caller's mapped ROM bank. */
const uint8_t *pattern_base;
void gather_tiles(const uint16_t *offsets,uint8_t *destination,uint8_t count) NAKED {
    offsets;destination;count;
    __asm
        ; sdcccall(1): DE = offsets, BC = destination, [SP+2] = length.
        ldhl sp,#2
        ld a,(hl)
        ld h,d
        ld l,e
        ld d,b
        ld e,c
    gather_next$:
        push af
        ld a,(hl+)
        ld c,a
        ld a,(hl+)
        ld b,a
        push hl
        ld a,(_pattern_base)
        ld l,a
        ld a,(_pattern_base+1)
        ld h,a
        add hl,bc
        .rept 16
        ld a,(hl+)
        ld (de),a
        inc de
        .endm
        pop hl
        pop af
        dec a
        jr nz,gather_next$
        pop hl
        inc sp
        jp (hl)
    __endasm;
}
