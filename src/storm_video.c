#include "storm_landscape.h"
#include "motion_video.h"
#include "storm_mix.inc"

#define DECLARE(n) extern const StormSky storm_sector_##n
DECLARE(0); DECLARE(1); DECLARE(2); DECLARE(3);
static const StormSky *const skies[]={
    &storm_sector_0,&storm_sector_1,&storm_sector_2,&storm_sector_3};

/* A map word packs a tile offset (bits 4..13), a three-bit pattern
   bank (bits 3,15,14) and palette (bits 0..2). Only the hidden slot
   receives data. The main map stays live until the next VBlank. */
static void send_cells(const uint16_t *cells, uint8_t *p,
                       uint8_t bank, uint8_t slot, uint8_t count){
    uint16_t destination = 0x9000u + (int16_t)(int8_t)slot * 16;
    uint8_t map = CURRENT_BANK;
    VBK_REG = bank;
    do {
        uint16_t cell = *cells++;
        uint8_t hi=cell>>8;
        uint8_t pattern=STORM_ART+(hi>>6)+(((uint8_t)cell&8)>>1);
        HDMA1_REG = (hi & 0x3f) | 0x40;
        HDMA2_REG = (uint8_t)cell & 0xf0;
        HDMA3_REG = destination >> 8;
        HDMA4_REG = (uint8_t)destination;
        destination += 16;
        SWITCH_ROM(pattern);
        __critical {
            while(STAT_REG & 2){}
            HDMA5_REG = 0;
        }
        SWITCH_ROM(map);
        *p++ = slot++;
        *p++ = (uint8_t)(cell & 7) | (bank << 3);
    } while(--count);
}
void storm_sky(uint8_t key,uint16_t world,uint8_t door,uint8_t *p){
    uint8_t caller=CURRENT_BANK;
    uint8_t ring=world%SKY_WIDTH,bank=ring>=12,slot=bank?(ring-12)*10:128+ring*10;
    const StormSky *sky=skies[key];
    SWITCH_ROM(SKY_BANK+key);
    send_cells(sky->cells + (world-sky->start)*10u, p, bank, slot, 10);
    p+=20;
    uint8_t y=8;
    if(door<11){
        send_cells(sky->opening + 3u*door, p, 1, 128+3*door, 3);
        p+=6;
        y=5;
    }
    VBK_REG=0;
    SWITCH_ROM(caller);
    do {*p++=0;*p++=3;}while(--y);
}

/* Each brush entry is a byte offset from the first overlapping column,
   a palette destination, then 16 mask/paint pairs in CGB bitplane order.
   Compose in WRAM during game logic, without reading visible VRAM. */
#include "storm_brush.inc"
extern uint8_t lip_inks[];
static void paint_edge(const uint16_t *origin, uint8_t *to) NAKED {
    origin; to;
    __asm
        ; sdcccall(1): DE = origin, BC = destination.
        push de
        ld d,b
        ld e,c
        ld hl,#_storm_brush
    next_mix$:
        ld a,(hl+)
        cp #255
        jp z,mix_done$
        ld c,a
        ld b,#0
        push hl
        ldhl sp,#2
        ld a,(hl+)
        ld h,(hl)
        ld l,a
        add hl,bc
        ; BC = tagged source address. Keep all three background inks.
        ld a,(hl+)
        ld b,(hl)
        ld c,a
        pop hl
        push de
        ld e,(hl)
        inc hl
        ld d,#0
        push hl
        ld hl,#_lip_inks
        add hl,de
        and #7
        or #8
        ld (hl),a
        pop hl
        pop de
        ; The map is in ROMX. Save its bank while fetching the pattern.
        ldh a,(__current_bank)
        push af
        ld a,b
        rlca
        rlca
        and #3
        bit 3,c
        jr z,low_page$
        or #4
    low_page$:
        add a,#184
        ldh (__current_bank),a
        ld (#_rROMB0),a
        res 7,b
        set 6,b
        ld a,c
        and #0xf0
        ld c,a
        ; Aligned source tile. Only the destination can carry.
        .rept 16
        ld a,(bc)
        inc c
        and (hl)
        inc hl
        or (hl)
        inc hl
        ld (de),a
        inc de
        .endm
        pop af
        ldh (__current_bank),a
        ld (#_rROMB0),a
        jp next_mix$
    mix_done$:
        pop de
        ret
    __endasm;
}
void storm_edge(uint8_t key,uint16_t world,uint8_t *mix){
    uint8_t caller=CURRENT_BANK;
    const StormSky *sky=skies[key];
    SWITCH_ROM(SKY_BANK+key);
    paint_edge(sky->cells - 10*SKY_LEAD + (world-sky->start)*10u, mix);
    SWITCH_ROM(caller);
}

/* Render into WRAM until commit_actor_frame publishes this list. No
   interrupt reads a half-built list. At most four runs, 93 tiles total
   (both map planes + the edge) including the largest visible change.
   The 46-tile weather cel only shares a field with a small map update. */
StormTransfer storm_dma[4];
volatile uint8_t storm_count,storm_late;

static void send_list(void) NAKED {
    __asm
        ld a,(_storm_count)
        ld b,a
        ld hl,#_storm_dma
    storm_run$:
        ld a,(hl+)
        ldh (#0x4f),a
        ld a,(hl+)
        ldh (#0x51),a
        ld a,(hl+)
        ldh (#0x52),a
        ld a,(hl+)
        ldh (#0x53),a
        ld a,(hl+)
        ldh (#0x54),a
        ld a,(hl+)
        ldh (#0x55),a
        dec b
        jr nz,storm_run$
        xor a
        ldh (#0x4f),a
        ld (_storm_count),a
        ret
    __endasm;
}
void storm_commit(void){
    uint8_t caller=CURRENT_BANK;
    SWITCH_ROM(STORM_BODY_BANK);
    send_list();
    SWITCH_ROM(caller);
    if((LCDC_REG&LCDCF_ON) && (STAT_REG&3)!=1)storm_late=1;
}
