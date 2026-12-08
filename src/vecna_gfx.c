#include "vecna.h"
#include "mind.h"
#include "tape.h"
#include <string.h>

enum { COLS=20, ROWS=16, CELLS=COLS*ROWS };

/* The plate occupies signed BG tiles. Holly lives in unsigned sprite tiles
   72–113, beyond Max's alternating pose slots. */
uint8_t holly_props[HOLLY_TILES];

uint8_t holly_walk_pose(uint8_t phase) NONBANKED {
    static const uint8_t cycle[]={H_STEP,H_PASS,H_IDLE,H_PASS};
    return cycle[(phase>>2)&3u];
}
uint16_t vecna_destination_inks[32];
uint8_t vecna_transfer_id;
extern const uint8_t *const vecna_live_maps[];
extern const uint8_t vecna_live_banks[];

/* With the screen masked, transfer aligned ROM tiles without switching off
   the LCD or racing its fetcher. General DMA is bounded inside VBlank;
   HBlank DMA copies anything remaining, one 16-byte tile per safe line.
   Do not switch either ROM or VRAM banks until the copy has completed. */
static void live_pattern_block(uint16_t dst,const uint8_t *data,uint8_t blocks) {
    uint16_t src=(uint16_t)data;
    if (src & 15u) { set_data((uint8_t *)dst,data,(uint16_t)blocks<<4); return; }
    for (;;) {
        HDMA1_REG=src>>8; HDMA2_REG=(uint8_t)src;
        HDMA3_REG=(dst>>8)&31u; HDMA4_REG=(uint8_t)dst;
        uint8_t scan=LY_REG;
        if (scan<144 || scan>=152) {
            HDMA5_REG=HDMA5F_MODE_HBL|(blocks-1);
            uint8_t status;
            while (!((status=HDMA5_REG)&0x80u)) {
                /* HDMA doesn't copy in VBlank. Retake the bus there rather
                   than waiting a whole idle VBlank with this bank pinned. */
                if (LY_REG>=144 && LY_REG<151) {
                    HDMA5_REG=0;
                    uint8_t left=(HDMA5_REG&0x7Fu)+1;
                    if (left>blocks) return; /* completed as we stopped */
                    uint8_t sent=blocks-left;
                    src+=(uint16_t)sent<<4; dst+=(uint16_t)sent<<4; blocks=left;
                    break;
                }
            }
            if (status&0x80u) return;
            continue;
        }
        uint8_t safe=(152-scan)*10;
        if (safe>=blocks) { HDMA5_REG=blocks-1; return; }
        HDMA5_REG=safe-1;
        src+=(uint16_t)safe<<4; dst+=(uint16_t)safe<<4;
        blocks-=safe;
    }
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
        if (dark==2) live_pattern_block(i & 1 ? 0x8800 : 0x9000, tiles, count);
        else if (dark) tape_copy_tile_block(i & 1 ? 0x8800 : 0x9000, tiles, count);
        else set_bkg_data((i & 1) * 128, count, tiles);
        tiles += (uint16_t)count*16;
        remaining -= count;
    }
    if(dark==2) {
        memcpy(vecna_destination_inks,colors,64);
        SWITCH_ROM(caller);
        uint8_t map_bank=vecna_live_banks[vecna_transfer_id];
        const uint8_t *native=vecna_live_maps[vecna_transfer_id]+((uint16_t)cel<<10);
        SWITCH_ROM(map_bank);
        VBK_REG=0; live_pattern_block(0x9800,native,32);
        VBK_REG=1; live_pattern_block(0x9800,native+512,32);
        VBK_REG=0; SWITCH_ROM(caller); return;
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
