#pragma bank 182
#include "storm_landscape.h"
#include "storm_solid.inc"
#include "pursuit.inc"
void storm_surfaces(void) BANKED {
    VBK_REG=0;set_bkg_data(0,SURFACE_COUNT,surface_tiles);
    VBK_REG=1;set_bkg_data(161,BODY_CELLS,rolling);VBK_REG=0;
}
void storm_roll(uint8_t clock) BANKED {
    uint8_t frame=clock>>3,first=(clock&7)*6;
    if(first>=BODY_CELLS)return;
    uint8_t count=BODY_CELLS-first;if(count>6)count=6;
    VBK_REG=1;set_bkg_data(161+first,count,rolling+((uint16_t)frame*BODY_CELLS+first)*16);VBK_REG=0;
}
