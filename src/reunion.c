#pragma bank 118
#include "story_apu.h"
#include "story_film.h"
#include "reunion.h"
#include "mind.h"
#include "tape.h"
#include <string.h>

enum { CEL_WIDTH = 20, CEL_HEIGHT = 18, MAP_SIZE = CEL_WIDTH * CEL_HEIGHT };
enum { FADE_DWELL = 6, BLACK_DWELL = 48 };
static uint8_t room_noise, room_voice, noise_wait, gust_level;

/* The same tape cue that plays in Chapter 5. The noise channel carries
   the last gust, then the room and transport sound. */
static void bedside_audio(void) NONBANKED {
    tape_music_tick(room_voice);
    if (!noise_wait) {
        if (gust_level) { grit(0x64, (gust_level-- << 4) | 2); noise_wait=14; }
        else { if (room_noise) grit(0x35,0x12); noise_wait=38; }
    }
    --noise_wait;
}

void reunion_picture_audio(void) NONBANKED {
    if (story_fade == 8) { APU_WRITE(NR50_REG, 0x22); room_voice = TAPE_HOSPITAL_FADE; }
    if (story_fade == 15) APU_WRITE(NR50_REG, 0x11);
    if (story_fade == 19) room_noise = 0;
    if (story_fade == 20) APU_WRITE(NR50_REG, 0);
    bedside_audio();
}

static void room_patterns(void) {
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
}

/* Read the cel while fixed code owns the ROM bank, then perform the
   composition in the film's bank using a single shared staging buffer. */
static uint8_t staged[4 + 2 * MAP_SIZE + 128 * 16];
static void read_cel(const ReunionCel *cel) NONBANKED {
    uint8_t caller = CURRENT_BANK;
    const uint8_t *data = cel->data;
    uint8_t count = cel->tile_count;
    __critical { SWITCH_ROM(cel->bank); }
    uint16_t size = 4u + 2u * data[2] * data[3] + 16u * count;
    memcpy(staged, data, size);
    __critical { SWITCH_ROM(caller); }
}

/* Each page owns half of the signed tile IDs in VRAM bank 1. */
static void upload_cel(const ReunionCel *cel, uint8_t page) {
    uint8_t *map = (uint8_t *)(page ? 0x9c00u : 0x9800u);
    uint8_t ids[CEL_WIDTH];
    read_cel(cel);
    const uint8_t *rect = staged;
    uint8_t count = cel->tile_count;
    uint8_t width = rect[2], height = rect[3];
    map += 32u * rect[1] + rect[0];
    uint16_t cells = (uint16_t)width * height;
    const uint8_t *tiles = rect + 4;
    const uint8_t *attrs = tiles + cells;
    VBK_REG = 1;
    if (count)
        set_data((uint8_t *)(page ? 0x8800u : 0x9000u), attrs + cells, 16u * count);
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
}

static void show_page(uint8_t page) {
    if (page) LCDC_REG |= LCDCF_BG9C00;
    else LCDC_REG &= ~LCDCF_BG9C00;
}

static void hold_since(uint16_t started, uint8_t ticks) {
    while ((uint16_t)(sys_time - started) < ticks) vsync();
}

void reunion_play(void) BANKED {
    /* The last storm frame cuts into a dark plate load, never the LCD-off
       white field. Only light the fully composed hospital room at VBlank. */
    tape_dim_display();
    mind_map_count = 0;
    const uint8_t previous_volume = NR50_REG;
    noise_wait = 0;
    gust_level = 3;
    room_noise = 1;
    room_voice = TAPE_HOSPITAL;
    NR50_REG = 0x33;
    uint8_t illustrated = story_play(STORY_REUNION, 0, 0);
    room_patterns();
    if (!illustrated) upload_cel(reunion_cels, 0);
    vsync();
    if (!illustrated) set_bkg_palette(0, 8, reunion_palette);
    SHOW_BKG;

    __critical { add_VBL(bedside_audio); }
    DISPLAY_ON;
    vsync();

    uint8_t page = 0;
    uint16_t started = sys_time;
    for (uint8_t i = 1; !illustrated && i < reunion_credit_index; ++i) {
        upload_cel(reunion_cels + i, page ^ 1);
        hold_since(started, reunion_cels[i - 1].ticks);
        page ^= 1;
        show_page(page);
        started = sys_time;
    }
    if (!illustrated) hold_since(started, reunion_cels[reunion_credit_index - 1].ticks + FADE_DWELL);
    for (uint8_t step = 1; !illustrated && step <= REUNION_FADE_STEPS; ++step) {
        if (step == 8) {
            NR50_REG = 0x22;
            room_voice = TAPE_HOSPITAL_FADE;
        }
        if (step == 15) NR50_REG = 0x11;
        if (step == 19) room_noise = 0;
        if (step == 20) NR50_REG = 0;
        set_bkg_palette(0, 8, reunion_palette + 32u * step);
        if (step < REUNION_FADE_STEPS) hold_since(sys_time, FADE_DWELL);
    }
    __critical { remove_VBL(bedside_audio); }
    tape_music_end();
    /* A master volume of zero is still the quietest gain, not mute.
       Disconnect the mixer inputs for genuinely silent black and credits. */
    const uint8_t previous_pan=NR51_REG;
    NR51_REG=0;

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
    NR50_REG = previous_volume;
    NR51_REG = previous_pan;
}
