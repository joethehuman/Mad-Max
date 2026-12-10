#ifndef MAD_MAX_MIND_PLATES_H
#define MAD_MAX_MIND_PLATES_H
#include "game.h"
/* These routines execute in the plate's own ROM bank, with the LCD blank. */
typedef struct {
    const uint8_t *patterns,*map,*attrs;
    const uint16_t *palette;
    uint16_t tiles;
    uint8_t cols;
} MazePlate;
static inline void load_maze_plate(const MazePlate *p){
    uint16_t n=p->tiles;
    VBK_REG=0;
    set_data((uint8_t*)0x8800,p->patterns,(n>256?256:n)*16u);
    if(n>256){
        VBK_REG=1;
        uint16_t upper=n-256u;
        set_data((uint8_t*)0x9000,p->patterns+4096u,(upper>128u?128u:upper)*16u);
        if(upper>128u)set_data((uint8_t*)0x8800,p->patterns+6144u,(upper-128u)*16u);
    }
    VBK_REG=1;set_bkg_tiles(0,0,p->cols,16,p->attrs);
    VBK_REG=0;set_bkg_tiles(0,0,p->cols,16,p->map);
    VBK_REG=1;fill_bkg_rect(0,16,32,2,8);VBK_REG=0;fill_bkg_rect(0,16,32,2,208);
    set_bkg_palette(0,7,p->palette);
}
#endif
