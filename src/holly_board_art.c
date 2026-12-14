#pragma bank 232
#include "holly_board_art.h"
#include "holly_drawer_art.h"
#include "holly_atlas.inc"

typedef struct {const uint8_t *tiles, *inks;} Stamp;
#define STAMP(n) {n##_map, n##_attr}
static const Stamp symbols[2][CLOCK_SIGNS] = {
    {STAMP(sign_0), STAMP(sign_1), STAMP(sign_2), STAMP(sign_3), STAMP(sign_4), STAMP(sign_5)},
    {STAMP(old_sign_0), STAMP(old_sign_1), STAMP(old_sign_2), STAMP(old_sign_3), STAMP(old_sign_4), STAMP(old_sign_5)}
};
static const Stamp totals[2][4] = {
    {STAMP(total_0), STAMP(total_1), STAMP(total_2), STAMP(total_3)},
    {STAMP(old_total_0), STAMP(old_total_1), STAMP(old_total_2), STAMP(old_total_3)}
};
static const Stamp carets[] = {STAMP(caret_off), STAMP(caret_on)};
static void stamp(uint8_t x, uint8_t y, uint8_t size, const Stamp *p) {
    put_tiles(x, y, size, size, p->tiles, p->inks);
}
void holly_lid_light(void) BANKED {
    set_bkg_palette(0, 8, board_colors);
}
void holly_lid_load(void) BANKED {
    upload_patterns();
    put_tiles(0, 0, 20, 15, clock_lid_map, clock_lid_attr);
}
void holly_dial(uint8_t wheel, uint8_t value, uint8_t selected) BANKED {
    uint8_t x = 4 + 5 * wheel;
    stamp(x, 11, 2, symbols[0] + value);
    const Stamp *mark = carets + selected;
    put_tiles(x, 14, 2, 1, mark->tiles, mark->inks);
}
void holly_history(const ClockTry *history, uint8_t count) BANKED {
    for (uint8_t row = 0; row < count; ++row) {
        const ClockTry *entry = history + row;
        uint8_t y = 8 - 2 * row;
        const Stamp *sign = symbols[row != 0], *number = totals[row != 0];
        for (uint8_t i = 0; i != 3; ++i) stamp(4 + 2 * i, y, 2, sign + entry->wheel[i]);
        stamp(11, y, 2, number + entry->exact);
        stamp(16, y, 2, number + entry->misplaced);
    }
}
void holly_drawer_row(uint8_t row) BANKED {
    uint16_t offset = (uint16_t)row * 20u;
    put_tiles(0, row, 20, 1, open_drawer_map + offset, open_drawer_attr + offset);
}
