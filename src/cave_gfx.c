#include "cave.h"

/* Keep the bank switches and VRAM copies together in ROM0. */
void cave_load_patterns(const CaveArt *art) NONBANKED {
    uint8_t caller = CURRENT_BANK;
    const uint8_t *data = art->patterns;
    SWITCH_ROM(art->bank);
    for (uint8_t bank = 0; bank < 2; ++bank) {
        VBK_REG = bank;
        for (;;) {
            uint16_t address = data[0] | ((uint16_t)data[1] << 8);
            data += 2;
            if (!address) break;
            uint8_t count = *data++;
            set_data((uint8_t *)address, data, count);
            data += count;
        }
    }
    VBK_REG = 0;
    SWITCH_ROM(caller);
}

void cave_load_rows(const CaveArt *art, uint8_t frame, uint8_t high,
                    uint8_t row, uint8_t rows) NONBANKED {
    uint8_t caller = CURRENT_BANK;
    const uint8_t *source = art->maps + (uint16_t)frame * 720u + row * 20u;
    uint8_t *map = (uint8_t *)(high ? 0x9c00u : 0x9800u);
    SWITCH_ROM(art->bank);
    VBK_REG = 0; set_tiles(0, row, 20, rows, map, source);
    VBK_REG = 1; set_tiles(0, row, 20, rows, map, source + 360);
    VBK_REG = 0;
    SWITCH_ROM(caller);
}
