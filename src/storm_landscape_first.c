#pragma bank 182
#include "storm_landscape.h"
#include "storm_solid.inc"
extern uint8_t finale;

void storm_surfaces(void) BANKED {
    /* Both chapters have a permanent atlas. Only its tail differs. The
       opening reuses the upper slots after the last rock is offscreen. */
    if(finale){
        VBK_REG=0;set_bkg_data(0,SHARED_COUNT,surface_tiles);
        set_bkg_data(SHARED_COUNT,128-SHARED_COUNT,lift_tiles);
        VBK_REG=1;set_bkg_data(128,FINAL_COUNT-128,lift_tiles+(128-SHARED_COUNT)*16);
    }else{
        VBK_REG=0;set_bkg_data(0,128,surface_tiles);
        VBK_REG=1;set_bkg_data(128,SURFACE_COUNT-128,surface_tiles+128*16);
    }
    VBK_REG=0;
}
