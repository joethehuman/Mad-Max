#pragma bank 194
#include "holly_board_art.h"
#include "holly_stone_art.h"
#include "holly_atlas.inc"

void holly_stones_light(void) BANKED {
    set_bkg_palette(0, 8, board_colors);
}
void holly_stones_load(void) BANKED {
    upload_patterns();
    put_tiles(0, 0, 20, 15, floor_map, floor_attr);
    set_sprite_data(0, sizeof(piece_patterns)/16u, piece_patterns);
    set_sprite_palette(0, 8, piece_colors);
}

void holly_shaft_light(uint8_t bright) BANKED {
    static const uint16_t flash[]={RGB(2,4,7),RGB(5,13,16),RGB(20,31,28),RGB(31,31,30)};
    set_bkg_palette(4, 1, bright ? flash : board_colors+16);
}
