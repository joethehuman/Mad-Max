#pragma bank 232
#include "holly_board_art.h"
#include "holly_drawer_art.h"
#include "holly_atlas.inc"

typedef struct {const uint8_t *tiles, *inks;} Stamp;
#define STAMP(n) {n##_map, n##_attr}
static const Stamp symbols[] = {STAMP(one), STAMP(spider), STAMP(clock_face), STAMP(rose)};
static const Stamp carets[] = {STAMP(caret_off), STAMP(caret_on)};
static const Stamp cave[] = {
    STAMP(rock_wall0), STAMP(rock_wall1), STAMP(rock_floor), STAMP(rock_boulder),
    STAMP(rock_cap), STAMP(rock_hole), STAMP(rock_player)
};
static void stamp(uint8_t x, uint8_t y, uint8_t size, const Stamp *p) {
    put_tiles(x, y, size, size, p->tiles, p->inks);
}
void holly_lid_load(void) BANKED {
    upload_patterns();
    set_bkg_palette(0, 8, board_colors);
    put_tiles(0, 0, 20, 15, clock_lid_map, clock_lid_attr);
}
void holly_dial(uint8_t wheel, uint8_t value, uint8_t selected) BANKED {
    uint8_t x = 4 + 5 * wheel;
    stamp(x, 10, 2, symbols + value);
    stamp(x, 13, 1, carets + selected);
}
void holly_drawer_row(uint8_t row) BANKED {
    uint16_t offset = (uint16_t)row * 20u;
    put_tiles(0, row, 20, 1, open_drawer_map + offset, open_drawer_attr + offset);
}
void holly_stone_draw(uint8_t cell, uint8_t tile) BANKED {
    stamp(2 + (cell & 7) * 2, 1 + (cell >> 3) * 2, 2, cave + tile);
}
void holly_stones_load(void) BANKED {
    upload_patterns();
    set_bkg_palette(0, 8, board_colors);
    /* A dark stone surround and a brass title strip frame the 128x112 board. */
    VBK_REG = 1; fill_bkg_rect(0, 0, 20, 15, 15);
    VBK_REG = 0; fill_bkg_rect(0, 0, 20, 15, 208);
}
