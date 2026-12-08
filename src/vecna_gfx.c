#include "vecna.h"
#include "mind.h"
#include "tape.h"
#include <string.h>

enum { COLS=20, ROWS=16, CELLS=COLS*ROWS };

/* The plate occupies signed BG tiles. Holly lives in unsigned sprite tiles
   72–113, beyond Max's alternating pose slots. */
uint8_t holly_props[HOLLY_TILES];

void vecna_load_holly(void) NONBANKED {
    uint8_t caller=CURRENT_BANK;
    SWITCH_ROM(BANK(holly_tiles));
    set_sprite_data(HOLLY_TILE,HOLLY_TILES,holly_tiles);
    memcpy(holly_props,holly_attrs,HOLLY_TILES);
    SWITCH_ROM(caller);
}

uint8_t holly_walk_pose(uint8_t phase) NONBANKED {
    static const uint8_t cycle[]={H_STEP,H_PASS,H_IDLE,H_PASS};
    return cycle[(phase>>2)&3u];
}
void vecna_load_plate(const MemoryPlate *plate, uint8_t cel, uint8_t dark) {
    uint8_t caller = CURRENT_BANK;
    const uint8_t *tiles = plate->patterns;
    const uint8_t *ids = plate->maps + (CELLS*2u)*cel;
    const uint16_t *colors = plate->palettes;
    uint16_t remaining = plate->count;
    SWITCH_ROM(plate->bank);
    for (uint8_t i = 0; remaining; ++i) {
        uint8_t count = remaining > 128 ? 128 : remaining;
        VBK_REG = i >> 1;
        if (dark) tape_copy_tile_block(i & 1 ? 0x8800 : 0x9000, tiles, count);
        else set_bkg_data((i & 1) * 128, count, tiles);
        tiles += (uint16_t)count*16;
        remaining -= count;
    }
    VBK_REG=0; set_bkg_tiles(0,0,COLS,ROWS,ids);
    VBK_REG=1; set_bkg_tiles(0,0,COLS,ROWS,ids+CELLS);
    VBK_REG=0;
    if (dark) vsync();
    set_bkg_palette(0,8,colors);
    SWITCH_ROM(caller);
}

void vecna_swap_plate(const MemoryPlate *plate, uint8_t from, uint8_t to) {
    uint8_t caller = CURRENT_BANK;
    const uint8_t *old = plate->maps + (CELLS*2u)*from;
    const uint8_t *next = plate->maps + (CELLS*2u)*to;
    SWITCH_ROM(plate->bank);
    for (uint8_t row=0; row<ROWS; ++row) {
        for (uint8_t col=0; col<COLS; ++col, ++next, ++old) {
            if (*old == *next && old[CELLS] == next[CELLS]) continue;
            MapWrite *cell = &mind_map_writes[mind_map_count++];
            cell->lo = (row<<5) + col;
            cell->hi = 0x98 + (row>>3);
            cell->tile = *next; cell->attr = next[CELLS];
            if (mind_map_count == PATCH_LIMIT) mind_still_frame();
        }
    }
    if (mind_map_count) mind_still_frame();
    SWITCH_ROM(caller);
}
