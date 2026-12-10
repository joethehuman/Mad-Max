#pragma bank 123
#include "story_film.h"
#include "mind.h"
#include "tape.h"
#include "vecna.h"
#include <string.h>

enum {
    BED_BANK = 124, BOULDER_BANK = 125,
    WIDTH = 20, HEIGHT = 18, STAGE_ROWS = 3, STAGE_PREP = HEIGHT / STAGE_ROWS,
    MINE_END = 174, BUTTON_DOWN = 84, BED_END = 218,
    PART_FIRST = 145, PART_SECOND = 172, PART_THIRD = 204, BOULDER_END = 329,
    HOLLY_HOLD = 188, HOLLY_TURN = 227, HOLLY_STOP = 259, MAX_GO = 239
};
extern const uint8_t bedside_reach[], bedside_press[], bedside_release[];
extern const uint8_t bedside_reel0[], bedside_reel1[], bedside_reel2[], bedside_reel3[];
extern const uint8_t shaft_listen[], shaft_bright[], shaft_dim[];
extern const uint8_t shaft_part1_tiles[], shaft_part2_tiles[], shaft_part3_tiles[];
extern const uint8_t shaft_part1_attrs[], shaft_part2_attrs[], shaft_part3_attrs[];

typedef struct {
    uint16_t at;
    const uint8_t *tiles, *attrs;
} BoulderPosition;
static const BoulderPosition boulder_positions[] = {
    {PART_FIRST, shaft_part1_tiles, shaft_part1_attrs},
    {PART_SECOND, shaft_part2_tiles, shaft_part2_attrs},
    {PART_THIRD, shaft_part3_tiles, shaft_part3_attrs}
};
volatile uint8_t tape_shot;
volatile uint16_t tape_elapsed;

void tape_dim_display(void) NONBANKED {
    static const uint16_t dark[32] = {0};
    vsync();
    blanks();
    flags();
    set_bkg_palette(0, 8, dark);
}

void tape_copy_tile_block(uint16_t address, const uint8_t *data, uint8_t count) NONBANKED {
    uint16_t source = (uint16_t)data;
    if (source & 15u) {
        set_data((uint8_t *)address, data, (uint16_t)count * 16u);
        return;
    }
    uint8_t active = LCDC_REG & LCDCF_ON;
    if (active && LY_REG < 144) vsync();
    HDMA1_REG = source >> 8;
    HDMA2_REG = (uint8_t)source;
    HDMA3_REG = (address >> 8) & 31u;
    HDMA4_REG = (uint8_t)address;
    HDMA5_REG = (count - 1) | (active ? HDMA5F_MODE_HBL : HDMA5F_MODE_GP);
    /* HALT can pause HBlank DMA. Keep the CPU awake until this bank is safe to switch. */
    if (active) while (!(HDMA5_REG & 0x80u)) {}
}

static void load_tiles(const uint8_t *data, uint16_t count) NONBANKED {
    uint8_t first = count < 128 ? count : 128;
    if (first) tape_copy_tile_block(0x9000, data, first);
    if (count > first) tape_copy_tile_block(0x8800, data + (uint16_t)first * 16u, count - first);
}

static void load_plate(uint8_t bank, const TapePlate *plate, uint8_t actors) NONBANKED {
    uint8_t caller = CURRENT_BANK;
    tape_dim_display();
    SPRITES_8x8;
    mind_map_count = 0;
    SWITCH_ROM(bank);
    uint16_t low_count = plate->count < 256 ? plate->count : 256;
    VBK_REG = 0;
    load_tiles(plate->patterns, low_count);
    set_bkg_tiles(0, 0, WIDTH, HEIGHT, plate->tiles);
    VBK_REG = 1;
    load_tiles(plate->patterns + low_count * 16u, plate->count - low_count);
    set_bkg_tiles(0, 0, WIDTH, HEIGHT, plate->attrs);
    VBK_REG = 0;
    if (actors) {
        set_sprite_palette(0, 8, pal);
        vecna_load_holly();
    }
    SWITCH_ROM(bank);
    vsync();
    set_bkg_palette(0, 8, plate->colors);
    SWITCH_ROM(caller);
    SHOW_BKG;
}

static void patch(uint8_t bank, const uint8_t *changes) NONBANKED {
    uint8_t caller = CURRENT_BANK;
    SWITCH_ROM(bank);
    uint8_t count = *changes++;
    memcpy(mind_map_writes, changes, count * sizeof(MapWrite));
    SWITCH_ROM(caller);
    mind_map_count = count;
}

/* Build a whole new arrangement offscreen before swapping the map at VBlank. */
static void queue_rows(const uint8_t *tiles, const uint8_t *attrs, uint8_t row,
                       uint16_t address) NONBANKED {
    uint8_t caller = CURRENT_BANK;
    uint16_t start = (uint16_t)row * WIDTH;
    address += (uint16_t)row << 5;
    SWITCH_ROM(BOULDER_BANK);
    tiles += start;
    attrs += start;
    MapWrite *write = mind_map_writes;
    for (uint8_t y = 0; y < STAGE_ROWS; ++y, address += 32) {
        for (uint8_t x = 0; x < WIDTH; ++x, ++write) {
            write->lo = (uint8_t)(address + x);
            write->hi = (uint8_t)((address + x) >> 8);
            write->tile = *tiles++;
            write->attr = *attrs++;
        }
    }
    SWITCH_ROM(caller);
    mind_map_count = WIDTH * STAGE_ROWS;
}

static void stage_holly(uint8_t x, uint8_t feet, uint8_t frame, uint8_t left) {
    DISABLE_OAM_DMA;
    uint8_t flip = left ? S_FLIPX : 0;
    for (uint8_t i = 0; i < HOLLY_PARTS; ++i) {
        volatile OAM_item_t *part = shadow_OAM + HOLLY_OAM + i;
        part->x = x + (((i & 1u) ^ left) << 3);
        part->y = feet - 8 + ((i >> 1) << 3);
        uint8_t offset = frame * HOLLY_PARTS + i;
        part->tile = HOLLY_TILE + offset;
        part->prop = holly_props[offset] | flip;
    }
}

static void clear_threshold_caption(void) {
    for (uint8_t i = 0; i < 2 * WIDTH; ++i) {
        MapWrite *cell = mind_map_writes + i;
        cell->lo = i < WIDTH ? i : i - WIDTH + 32;
        cell->hi = 0x9a; /* $9800 + 16 rows */
        cell->tile = 208; /* Empty letter tile from the shaft's window font. */
        cell->attr = 15;
    }
    mind_map_count = 2 * WIDTH;
}

static void mine_wall(void) {
    static const uint8_t hands[] = {32, 33, 34, 34, 35};
    uint8_t x = shown_x, y = shown_y;
    mind_face = 0;
    silence();
    /* Keep the extant shaft layout and actor positions from the controller path. */
    HIDE_WIN;
    clear_threshold_caption();
    for (uint16_t frame = 0; frame < MINE_END; ++frame) {
        tape_elapsed = frame;
        uint8_t pose = frame < 22 ? (frame >> 4) & 3 :
                       frame < 92 ? hands[(frame - 22) / 14] : (frame >> 4) & 3;
        if (frame == 50) grit(0x56, 0x61);
        draw_max(pose, x, y, 0);
    }
}

static void bedside(void) {
    static const uint8_t *const reels[] = {
        bedside_reel1, bedside_reel2, bedside_reel3, bedside_reel0
    };
    load_plate(BED_BANK, &bedside_plate, 0);
    for (uint16_t frame = 0; frame < BED_END; ++frame) {
        tape_elapsed = MINE_END + frame;
        if (frame == BUTTON_DOWN - 13) patch(BED_BANK, bedside_reach);
        if (frame == BUTTON_DOWN) {
            patch(BED_BANK, bedside_press);
            tape_music_begin();
            grit(0x24, 0xb1);
        }
        if (frame == BUTTON_DOWN + 10) patch(BED_BANK, bedside_release);
        if (frame >= BUTTON_DOWN + 15 && !((frame - BUTTON_DOWN - 15) & 7u))
            patch(BED_BANK, reels[((frame - BUTTON_DOWN - 15) >> 3) & 3u]);
        if (frame >= BUTTON_DOWN + 5) tape_music_tick(TAPE_MUSIC_ROOM);
        mind_still_frame();
    }
}

static void hear_the_tape(void) {
    uint8_t max_x = 70, holly_x = 46, light = 0, pulse = 0, stage = 0;
    load_plate(BOULDER_BANK, &boulders_plate, 1);
    for (uint16_t frame = 0; frame < BOULDER_END; ++frame) {
        tape_elapsed = MINE_END + BED_END + frame;
        uint8_t attack = tape_music_tick(frame < PART_FIRST ? TAPE_MUSIC_ROCK :
                                                          TAPE_MUSIC_OPENING);
        if (frame == 7) {
            patch(BOULDER_BANK, shaft_listen);
            light = 1;
        } else if (light && frame < PART_FIRST - STAGE_PREP) {
            if (attack) pulse = 5;
            const uint8_t wanted = pulse ? 2 : 1;
            if (wanted != light) {
                patch(BOULDER_BANK, wanted == 2 ? shaft_bright : shaft_dim);
                light = wanted;
            }
            if (pulse) --pulse;
        }
        uint8_t swap = 0;
        if (stage < sizeof(boulder_positions)/sizeof(*boulder_positions)) {
            const BoulderPosition *rocks = boulder_positions + stage;
            if (frame >= rocks->at - STAGE_PREP) {
                uint8_t row = (frame - (rocks->at - STAGE_PREP)) * STAGE_ROWS;
                queue_rows(rocks->tiles, rocks->attrs, row, stage & 1u ? 0x9800 : 0x9c00);
                swap = row == HEIGHT - STAGE_ROWS;
            }
        }
        uint8_t max_walking = (frame >= 41 && frame < 110) || frame >= MAX_GO;
        uint8_t holly_left = frame >= HOLLY_TURN;
        uint8_t holly_walking = (frame >= 112 && frame < HOLLY_HOLD) ||
                                (holly_left && frame < HOLLY_STOP);
        if (max_walking && !(frame & 1u)) ++max_x;
        if (holly_walking && !(frame & 3u)) {
            if (holly_left) --holly_x;
            else ++holly_x;
        }
        /* Holly names her choice at the third parting. They look across the shaft, then
           Holly chooses the way back, not the opening Max is running toward. */
        mind_face = frame >= PART_THIRD && frame < MAX_GO - 6;
        stage_holly(holly_x, 120, holly_walking ? holly_walk_pose((frame - 112) >> 1) : H_IDLE,
                    holly_left);
        uint8_t pose = max_walking ? 4 + ((frame >> 3) & 7u) : (frame >> 4) & 3;
        draw_max(pose, max_x, 120, 0);
        SHOW_SPRITES;
        if (swap) {
            LCDC_REG ^= LCDCF_BG9C00;
            ++stage;
        }
    }
}

extern const struct { uint16_t bedside, press, shaft, flare; } story_tape_marks;

void tape_picture_audio(uint16_t tick) BANKED {
    tape_elapsed = tick;
    if (!tick) { tape_shot = 1; silence(); }
    if (tick == 50) grit(0x56, 0x61);
    if (tick == story_tape_marks.bedside) tape_shot = 2;
    if (tick == story_tape_marks.press) { tape_music_begin(); grit(0x24, 0xb1); }
    if (tick == story_tape_marks.shaft) tape_shot = 3;
    if (tick >= story_tape_marks.flare) tape_music_tick(TAPE_MUSIC_OPENING);
    else if (tick >= story_tape_marks.shaft) tape_music_tick(TAPE_MUSIC_ROCK);
    else if (tick >= story_tape_marks.press + 5) tape_music_tick(TAPE_MUSIC_ROOM);
}

void tape_handoff(void) BANKED {
    if (story_play(STORY_TAPE, 0, 0)) { tape_shot = 0; return; }
    tape_shot = 1;
    mine_wall();
    tape_shot = 2;
    bedside();
    tape_shot = 3;
    hear_the_tape();
    tape_shot = 0;
}
