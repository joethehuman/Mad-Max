#pragma bank 182
#include "storm_landscape.h"
#include "storm_solid.inc"

void storm_surfaces(void) BANKED {
    /* Only the wide moving slabs use the overflow. They have all
       scrolled out before the ending can reclaim these slots. */
    VBK_REG=0;set_bkg_data(0,128,surface_tiles);
    VBK_REG=1;set_bkg_data(128,SURFACE_COUNT-128,surface_tiles+128*16);
    VBK_REG=0;
}
