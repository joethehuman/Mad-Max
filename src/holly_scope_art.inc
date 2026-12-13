#include "tape.h"
/* The three banks install complementary pattern groups once. Subsequent
   moves draw only the requested map into the hidden half of $9800. */
void SCOPE_VIEW(uint8_t page, uint8_t pan) BANKED {
    if (page == SCOPE_LOAD) {
        VBK_REG = SCOPE_BANK;
        tape_copy_tile_block(SCOPE_FIRST, scope_patterns, 128);
        VBK_REG = 1 - SCOPE_BANK;
        tape_copy_tile_block(SCOPE_SECOND, scope_patterns + 2048, (sizeof(scope_patterns)-2048u)/16u);
        VBK_REG = 0;
        return;
    }
    uint16_t offset = (uint16_t)pan * 300u;
    VBK_REG = 1;
    set_bkg_tiles(0, page, 20, 15, scope_attrs + offset);
    VBK_REG = 0;
    set_bkg_tiles(0, page, 20, 15, scope_maps + offset);
}
