#ifndef MAD_MAX_MIND_PLATES_H
#define MAD_MAX_MIND_PLATES_H
#include "game.h"
#include "music.h"
extern uint8_t maze_crossing;
#include <string.h>
extern uint16_t maze_room_colors[28];
/* These routines execute in the plate's own ROM bank, under the dark transition palette. */
extern uint8_t maze_ajar[];
typedef struct {
    uint8_t hinge,x,y,w,h;
    const uint8_t *tiles;
} Ajar;
typedef struct {
    const uint8_t *patterns,*map,*attrs;
    const uint16_t *palette;
    uint16_t tiles;
    uint8_t cols, count;
    const Ajar *doors;
} MazePlate;
static inline void load_maze_plate(const MazePlate *p){
    uint16_t n=p->tiles;
    VBK_REG=0;
    set_data((uint8_t*)0x8800,p->patterns,(n>256?256:n)*16u);
    /* Keep the ostinato moving through a dark doorway. A banked call
       restores the plate bank before the next VRAM transfer. */
    if(maze_crossing)music_tick();
    if(n>256){
        VBK_REG=1;
        uint16_t upper=n-256u;
        set_data((uint8_t*)0x9000,p->patterns+4096u,(upper>128u?128u:upper)*16u);
        if(upper>128u)set_data((uint8_t*)0x8800,p->patterns+6144u,(upper-128u)*16u);
    }
    if(maze_crossing)music_tick();
    VBK_REG=1;set_bkg_tiles(0,0,p->cols,18,p->attrs);
    VBK_REG=0;set_bkg_tiles(0,0,p->cols,18,p->map);
    /* A few map cells under the same dark transition as the plate.
       Changes to the shared hall are visible on all four floors. */
    const Ajar *door=p->doors;
    for(uint8_t i=0;i<p->count;++i,++door){
        if(!maze_ajar[door->hinge])continue;
        VBK_REG=1;set_bkg_tiles(door->x,door->y,door->w,door->h,door->tiles+door->w*door->h);
        VBK_REG=0;set_bkg_tiles(door->x,door->y,door->w,door->h,door->tiles);
    }
    memcpy(maze_room_colors,p->palette,sizeof(maze_room_colors));
}
#endif
