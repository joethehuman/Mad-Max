#pragma bank 182
#include "storm_landscape.h"
#include "storm_solid.inc"
#include "pursuit.inc"
#include "storm_tail.inc"
void storm_surfaces(void) BANKED {
    VBK_REG=0;set_sprite_data(64,sizeof(storm_tail)/16,storm_tail);set_bkg_data(0,SURFACE_COUNT,surface_tiles);
    VBK_REG=1;set_bkg_data(161,24,cloud_body);VBK_REG=0;
}

void storm_flash(uint8_t lit) BANKED {
    VBK_REG=1;set_bkg_data(167,6,lit?lit_folds:cloud_body+96);VBK_REG=0;
}
