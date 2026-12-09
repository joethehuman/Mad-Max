#pragma bank 183
#include "storm_landscape.h"
#include "storm_final_art.inc"
#define LOAD storm_last_tiles
#define COLUMN storm_last_column
#include "storm_landscape.inc"

uint8_t storm_last_gate_tile(uint8_t i) BANKED {
    if(i>=GATE_UPLOADS)return 0;
    uint16_t slot=storm_gate_slots[i];
    VBK_REG=slot>>8;
    set_bkg_data(slot,1,storm_pixels+(464u+i)*16u);
    VBK_REG=0;return i+1<GATE_UPLOADS;
}
