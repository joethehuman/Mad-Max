#include "storm_landscape.h"
#include "motion_video.h"
#include "storm_mix.inc"
#include <string.h>

#define DECLARE(n) extern const StormSky storm_sector_##n; extern const StormEdge storm_edge_##n
DECLARE(0); DECLARE(1); DECLARE(2); DECLARE(3); DECLARE(4);
DECLARE(5); DECLARE(6); DECLARE(7); DECLARE(8); DECLARE(9);
static const StormSky *const skies[]={
    &storm_sector_0,&storm_sector_1,&storm_sector_2,&storm_sector_3,&storm_sector_4,
    &storm_sector_5,&storm_sector_6,&storm_sector_7,&storm_sector_8,&storm_sector_9};
static const StormEdge *const edges[]={
    &storm_edge_0,&storm_edge_1,&storm_edge_2,&storm_edge_3,&storm_edge_4,
    &storm_edge_5,&storm_edge_6,&storm_edge_7,&storm_edge_8,&storm_edge_9};

/* Only the outermost column changes. Its VRAM slot is already outside
   both the current and previous visible window, even on a reversal. */
void storm_sky(uint8_t key,uint16_t world,uint8_t door,uint8_t *p){
    uint8_t caller=CURRENT_BANK;
    uint8_t ring=world%SKY_WIDTH,bank=ring>=12,slot=bank?(ring-12)*10:128+ring*10;
    const StormSky *sky=skies[key];
    SWITCH_ROM(SKY_BANK+key);
    const uint8_t *bits,*ink;
    if(door<11){
        bits=sky->opening+208u*door;ink=sky->door_inks+13u*door;
        VBK_REG=1;stream_tiles(bits+160,0x8800u+48u*door,3);
    }else{
        uint8_t col=world&31;
        bits=sky->sky+160u*col;ink=sky->inks+10u*col;
    }
    VBK_REG=bank;stream_tiles(bits,(bank?0x9000u:0x8800u)+((uint16_t)(slot&127)<<4),10);
    VBK_REG=0;
    uint8_t attr=bank<<3,y=10;
    do {*p++=slot++;*p++=*ink++|attr;}while(--y);
    y=8;
    if(door<11){
        slot=128+3*door;
        for(uint8_t i=3;i;--i){*p++=slot++;*p++=*ink++|8;}
        y=5;
    }
    SWITCH_ROM(caller);
    do {*p++=0;*p++=3;}while(--y);
}
void storm_edge(uint8_t key,uint16_t world,uint8_t *mix,uint8_t *inks){
    uint8_t caller=CURRENT_BANK;
    const StormEdge *e=edges[key];
    SWITCH_ROM(EDGE_BANK+key);
    uint16_t seam=world-e->start;
    uint8_t col=e->start && seam<7?32+(uint8_t)seam:world&31;
    uint16_t first=(uint16_t)col*MIX_COUNT;
    pattern_base=e->bits;
    gather_tiles(e->offsets+first,mix,MIX_COUNT);
    memcpy(inks,e->inks+first,MIX_COUNT);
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
