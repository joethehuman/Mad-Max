#pragma bank 195
#include "holly_board_art.h"
#include "holly_confirm.h"
#include "holly_atlas.inc"

void holly_confirm_view(uint8_t blocked) BANKED {
    uint16_t offset = blocked ? 300 : 0;
    upload_patterns();
    if(!blocked)music_tick();
    put_tiles(0, 0, 20, 15, scope_maps + offset, scope_attrs + offset);
    if (!blocked) {
        /* Without the control window, center the 120-line plate between
           two dark margins. Never expose tiles left by the last pan. */
        VBK_REG=1;
        fill_bkg_rect(0,30,20,2,15);
        fill_bkg_rect(0,15,20,2,15);
        VBK_REG=0;
        fill_bkg_rect(0,30,20,2,208);
        fill_bkg_rect(0,15,20,2,208);
        SCY_REG=244;
    }
}
