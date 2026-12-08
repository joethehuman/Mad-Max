#pragma bank 118
#include "reunion.h"
#include "mind.h"
#include "tape.h"

enum { CEL_WIDTH = 20, CEL_HEIGHT = 18, MAP_SIZE = CEL_WIDTH * CEL_HEIGHT };
enum { FADE_DWELL = 6, BLACK_DWELL = 48, WIND_END = 42 };
static uint16_t bedside_age;
static uint8_t room_noise;

/* The same tape cue that plays in Chapter 5. The noise channel carries
   the last gust, then the room and transport sound. */
static void bedside_audio(void) NONBANKED {
    uint16_t age = bedside_age++;
    tape_music_tick(TAPE_MUSIC_ROOM);
    if (age < WIND_END && age % 14 == 0)
        grit(0x64, (3 - age / 14) << 4 | 2);
    if (room_noise && age >= WIND_END && (age - WIND_END) % 38 == 0)
        grit(0x35, 0x12);
}

static void room_patterns(void) NONBANKED {
    uint8_t caller_bank = CURRENT_BANK;
    SWITCH_ROM(REUNION_COMMON_BANK);
    VBK_REG = 0;
    set_data((uint8_t *)0x9000, reunion_resident, 16u * reunion_resident_first);
    if (reunion_resident_second)
        set_data((uint8_t *)0x8800, reunion_resident + 2048, 16u * reunion_resident_second);
    for (uint8_t bank = 0; bank < 2; ++bank) {
        VBK_REG = bank;
        const uint8_t *rows = reunion_room_map + bank * MAP_SIZE;
        for (uint8_t y = 0; y < CEL_HEIGHT; ++y) {
            set_data((uint8_t *)(0x9800u + 32u * y), rows, CEL_WIDTH);
            set_data((uint8_t *)(0x9c00u + 32u * y), rows, CEL_WIDTH);
            rows += CEL_WIDTH;
        }
    }
    VBK_REG = 0;
    SWITCH_ROM(caller_bank);
}

/* Each page has its own bank 1 tile slot. While a cel is visible, the
   next one can load its attributes and patterns into the hidden page. */
static void upload_cel(const ReunionCel *cel, uint8_t page) NONBANKED {
    uint8_t caller_bank = CURRENT_BANK;
    uint8_t *map = (uint8_t *)(page ? 0x9c00u : 0x9800u);
    uint8_t ids[CEL_WIDTH];
    __critical { SWITCH_ROM(cel->bank); }
    const uint8_t *rect = cel->data;
    uint8_t width = rect[2], height = rect[3];
    map += 32u * rect[1] + rect[0];
    uint16_t cells = (uint16_t)width * height;
    const uint8_t *tiles = rect + 4;
    const uint8_t *attrs = tiles + cells;
    VBK_REG = 1;
    if (cel->tile_count)
        set_data((uint8_t *)(page ? 0x8800u : 0x9000u), attrs + cells, 16u * cel->tile_count);
    for (uint8_t y = 0; y < height; ++y)
        set_data(map + 32u * y, attrs + width * y, width);
    VBK_REG = 0;
    for (uint8_t y = 0; y < height; ++y) {
        for (uint8_t x = 0; x < width; ++x) {
            ids[x] = *tiles++;
            if (page && (*attrs & 8)) ids[x] |= 128;
            ++attrs;
        }
        set_data(map + 32u * y, ids, width);
    }
    __critical { SWITCH_ROM(caller_bank); }
}

static void show_page(uint8_t page) {
    if (page) LCDC_REG |= LCDCF_BG9C00;
    else LCDC_REG &= ~LCDCF_BG9C00;
}

static void hold_since(uint16_t started, uint8_t ticks) {
    while ((uint16_t)(sys_time - started) < ticks) vsync();
}

void reunion_play(void) BANKED {
    DISPLAY_OFF;
    blanks();
    flags();
    room_patterns();
    upload_cel(reunion_cels, 0);
    set_bkg_palette(0, 8, reunion_palette);
    SHOW_BKG;
    bedside_age = 0;
    room_noise = 1;
    const uint8_t previous_volume = NR50_REG;
    tape_music_begin();
    NR50_REG = 0x33;
    __critical { add_VBL(bedside_audio); }
    DISPLAY_ON;
    vsync();

    uint8_t page = 0;
    uint16_t started = sys_time;
    for (uint8_t i = 1; i < reunion_credit_index; ++i) {
        upload_cel(reunion_cels + i, page ^ 1);
        hold_since(started, reunion_cels[i - 1].ticks);
        page ^= 1;
        show_page(page);
        started = sys_time;
    }
    hold_since(started, reunion_cels[reunion_credit_index - 1].ticks + FADE_DWELL);
    for (uint8_t step = 1; step <= REUNION_FADE_STEPS; ++step) {
        if (step == 8) NR50_REG = 0x22;
        if (step == 15) NR50_REG = 0x11;
        if (step == 19) room_noise = 0;
        if (step == 20) NR50_REG = 0;
        set_bkg_palette(0, 8, reunion_palette + 32u * step);
        if (step < REUNION_FADE_STEPS) hold_since(sys_time, FADE_DWELL);
    }
    __critical { remove_VBL(bedside_audio); }
    tape_music_end();
    NR50_REG = previous_volume;

    started = sys_time;
    for (uint8_t i = reunion_credit_index; i < reunion_cel_count; ++i) {
        upload_cel(reunion_cels + i, page ^ 1);
        hold_since(started, i == reunion_credit_index ? BLACK_DWELL : reunion_cels[i - 1].ticks);
        page ^= 1;
        show_page(page);
        set_bkg_palette(0, 8, reunion_palette);
        started = sys_time;
    }
    hold_since(started, reunion_cels[reunion_cel_count - 1].ticks);
    set_bkg_palette(0, 8, reunion_palette + 32u * REUNION_FADE_STEPS);
}
