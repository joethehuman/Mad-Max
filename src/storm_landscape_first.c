#pragma bank 182
#include "storm_landscape.h"
#include "storm_solid.inc"

void storm_surfaces(void) BANKED {
    VBK_REG=0;set_bkg_data(0,SURFACE_COUNT,surface_tiles);
}
