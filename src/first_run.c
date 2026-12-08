#pragma bank 111
#include "first_run.h"
#include "campaign.h"
#include "mind.h"
#include <string.h>

typedef struct { uint16_t x; uint8_t width, kind, path; } Hazard;
enum { CRACK, SWEEP, DEBRIS };
#include "first_run_course.h"

enum { OUTSIDE, SNOW_BALL, CHASING, RETRY, RUN_PAUSE, CLEAR, STORY };
enum { NO_MISS, FALL, OVERTAKEN };
enum { SHARED, UPPER, LOWER };
enum { RUN_ROWS = 16, STORM_ROWS = 14, ANCHOR = 70, AIR_BUFFER = 6,
       GAP_MAX = 57 * 32, GAP_RETRY = 55 * 32, GAP_CAUGHT = 8 * 32 };
enum { ART_BANK = 112, FIRST_MAP_BANK = 113, OBJECT_TILE = 72, EFFECT_SLOT = 32 };
extern const uint8_t run_patterns[], run_intro_patterns[], run_intro[], run_storm[], run_objects[];
extern const uint16_t run_palettes[];
extern const uint8_t run_map113[], run_map114[], run_map115[], run_map116[], run_map117[];
static const uint8_t *const maps[] = { run_map113, run_map114, run_map115, run_map116, run_map117 };

volatile uint8_t run_state, run_path, run_fail, run_stumble, run_hazard;
volatile uint16_t run_x, run_gap, run_elapsed;
static uint16_t view_x, left_col, score_tick;
static int16_t storm_col, height, lift;
static uint8_t checkpoint, subpixel, speed, stride, crouch, air, jump_buffer, clipped, age;
static uint8_t last_prompt, threshold_pose;
static uint16_t storm_colors[2][4];

static void rom_read(uint8_t bank, void *dest, const void *source, uint16_t count) NONBANKED {
    uint8_t caller = CURRENT_BANK;
    SWITCH_ROM(bank);
    memcpy(dest, source, count);
    SWITCH_ROM(caller);
}

static void load_art(uint8_t intro) NONBANKED {
    uint8_t caller = CURRENT_BANK;
    SWITCH_ROM(ART_BANK);
    VBK_REG = 0;
    if (intro) {
        set_bkg_data(0, RUN_INTRO_TILES, run_intro_patterns);
    } else {
        set_bkg_data(0, 128, run_patterns);
        set_bkg_data(128, 128, run_patterns + 128u * 16);
        VBK_REG = 1;
        set_bkg_data(0, RUN_TILES - 256u, run_patterns + 256u * 16);
        VBK_REG = 0;
    }
    set_bkg_palette(0, 8, run_palettes);
    memcpy(storm_colors[0], run_palettes + 5 * 4, sizeof(storm_colors[0]));
    set_sprite_data(OBJECT_TILE, 16, run_objects);
    SWITCH_ROM(caller);
    memcpy(storm_colors[1], storm_colors[0], sizeof(storm_colors[1]));
    storm_colors[1][2] = RGB(26, 6, 9);
    storm_colors[1][3] = RGB(31, 17, 13);
}

static void prepare_display(uint8_t intro) {
    DISPLAY_OFF;
    blanks();
    flags();
    SPRITES_8x8;
    mind_face = mind_map_count = mind_vblank_overrun = mind_map_peak = 0;
    set_sprite_palette(0, 8, pal);
    load_art(intro);
    font_load();
    SHOW_BKG;
}

static void intro_card(void) {
    prepare_display(1);
    for (uint8_t y = 0; y < RUN_ROWS; ++y) {
        uint8_t pairs[40], row[20];
        rom_read(ART_BANK, pairs, run_intro + (uint16_t)y * sizeof(pairs), sizeof(pairs));
        for (uint8_t x = 0; x < 20; ++x) row[x] = pairs[2 * x];
        set_bkg_tiles(0, y, 20, 1, row);
        VBK_REG = 1;
        for (uint8_t x = 0; x < 20; ++x) row[x] = pairs[2 * x + 1];
        set_bkg_tiles(0, y, 20, 1, row);
        VBK_REG = 0;
    }
    line(0, "ELEVEN: RUN MAX!");
    line(1, "");
    line(2, "");
    move_win(7, 120);
    SHOW_WIN;
    SHOW_SPRITES;
    DISPLAY_ON;
    uint8_t last = joypad();
    for (uint8_t tick = 0; tick < 123; ++tick) {
        uint8_t keys = joypad();
        if (tick >= 36 && ((keys & ~last) & (J_A | J_START | J_RIGHT))) break;
        last = keys;
        draw_max(tick < 72 ? 1 : 26, 101, 108, 0);
    }
}

static uint8_t floor_at(uint16_t x, uint8_t path) {
    if (path == SHARED || x < RUN_FORK || x >= RUN_MERGE_END) return 104;
    uint8_t extent = 64;
    if (x < RUN_FORK_TOP) extent = x - RUN_FORK;
    if (x >= RUN_MERGE) extent = RUN_MERGE_END - x;
    return path == UPPER ? 104 - ((extent * 3) >> 3) : 104 + (extent >> 2);
}

static void terrain_column(uint16_t col, uint8_t *pairs) {
    uint8_t chunk = col / RUN_MAP_CHUNK;
    uint16_t offset = (col % RUN_MAP_CHUNK) * (RUN_ROWS * 2);
    rom_read(FIRST_MAP_BANK + chunk, pairs, maps[chunk] + offset, RUN_ROWS * 2);
}

/* The opaque body and two jagged edge columns advance independently of Max.
   Repainting the small strip at the edge restores the scenery as it falls back. */
static void paint_column(uint16_t col, uint8_t rows, uint8_t queued) {
    uint8_t pairs[RUN_ROWS * 2];
    uint8_t x = col & 31;
    terrain_column(col, pairs);
    int16_t dist = storm_col - (int16_t)col;
    if (dist >= 0) {
        uint8_t storm[STORM_ROWS * 4 + 4];
        rom_read(ART_BANK, storm, run_storm, sizeof(storm));
        for (uint8_t y = 0; y < STORM_ROWS; ++y) {
            uint8_t offset = dist >= 2 ? STORM_ROWS * 4 + ((y & 1) << 1) :
                             (y << 2) + (dist ? 0 : 2);
            pairs[2 * y] = storm[offset];
            pairs[2 * y + 1] = storm[offset + 1];
        }
    }
    if (queued) {
        uint16_t address = 0x9800u + x;
        for (uint8_t y = 0; y < rows; ++y, address += 32) {
            MapWrite *w = mind_map_writes + mind_map_count++;
            w->lo = address;
            w->hi = address >> 8;
            w->tile = pairs[y * 2];
            w->attr = pairs[y * 2 + 1];
        }
    } else {
        uint8_t strip[RUN_ROWS];
        for (uint8_t y = 0; y < rows; ++y) strip[y] = pairs[y * 2 + 1];
        VBK_REG = 1;
        set_bkg_tiles(x, 0, 1, rows, strip);
        for (uint8_t y = 0; y < rows; ++y) strip[y] = pairs[y * 2];
        VBK_REG = 0;
        set_bkg_tiles(x, 0, 1, rows, strip);
    }
}

static int16_t edge_at(void) {
    int16_t edge = ((int16_t)run_x - (run_gap >> 5) - 5) >> 3;
    if (run_state == CLEAR) edge -= age >> 1;
    if (run_state == RETRY && run_fail == OVERTAKEN) edge += age >> 1;
    return edge;
}

static void scroll(void) {
    view_x = run_x - ANCHOR;
    uint16_t next = view_x >> 3;
    int16_t old = storm_col, target = edge_at();
    /* 3 edge columns x 14 rows and one incoming x 16 fit the VBlank limit. */
    if (old < target) ++storm_col;
    else if (old > target) --storm_col;
    if (left_col != next) {
        left_col = next;
        paint_column(left_col + 21, RUN_ROWS, 1);
    }
    if (old == storm_col) return;
    int16_t first = (old < storm_col ? old : storm_col) - 1;
    for (int16_t col = first; col <= first + 2; ++col) {
        if (col >= (int16_t)left_col && col < (int16_t)(left_col + 21))
            paint_column(col, STORM_ROWS, 1);
    }
}

static void object(uint8_t slot, int16_t x, int16_t y, uint8_t tile, uint8_t palette) {
    if (x <= -8 || x >= 160 || y <= -8 || y >= 128) return;
    shadow_OAM[slot].x = x + 8;
    shadow_OAM[slot].y = y + 16;
    shadow_OAM[slot].tile = OBJECT_TILE + tile;
    shadow_OAM[slot].prop = palette;
}

static uint8_t eligible(const Hazard *h) {
    return h->path == SHARED || h->path == run_path;
}

static void tell(const Hazard *h, uint8_t *slot) {
    int16_t ahead = (int16_t)h->x - (int16_t)run_x;
    if (!eligible(h) || ahead > 96 || ahead < -(int16_t)(h->width + 5)) return;
    int16_t x = (int16_t)h->x - (int16_t)view_x;
    uint8_t floor = floor_at(h->x, h->path);
    if (h->kind == SWEEP) {
        x += ahead > 0 ? ahead / 3 : 0;
        uint8_t parts = (h->width + 7) >> 3;
        for (uint8_t i = 0; i < parts; ++i)
            object((*slot)++, x + i * 8, floor - 25 + (((stride + i * 3) >> 3) & 1),
                   4 + (i ? (i & 1) + 1 : 0), 6);
    } else if (h->kind == DEBRIS) {
        uint8_t y = floor - 8;
        if (ahead >= 0) y -= (uint8_t)ahead * 3 / 4;
        object((*slot)++, x + 4, floor - 5, 2, 0);
        object((*slot)++, x + 12, floor - 5, 3, 0);
        object((*slot)++, x + 2, y - 4, 0, 6);
        object((*slot)++, x + 10, y - 3, 1, 6);
    } else if (ahead < 48) {
        uint8_t drift = ((48 - ahead) + stride) & 15;
        object((*slot)++, x + 6 + drift, floor + (drift >> 1), 7, 1);
        object((*slot)++, x + 16 + (drift >> 1), floor + ((drift + 5) & 7), 8, 1);
    }
}

static void effects(void) {
    uint8_t slot = EFFECT_SLOT;
    int16_t edge = (storm_col + 1) * 8 - (int16_t)view_x;
    DISABLE_OAM_DMA;
    for (uint8_t i = EFFECT_SLOT; i != 40; ++i) shadow_OAM[i].y = 0;
    if (run_state != CLEAR && run_hazard < sizeof(hazards) / sizeof(*hazards))
        tell(hazards + run_hazard, &slot);
    if (run_state == CHASING && run_x >= RUN_FORK - 55 && run_x < RUN_FORK) {
        if (slot <= 38) {
            int16_t split = (int16_t)RUN_FORK + 25 - (int16_t)view_x;
            object(slot++, split, 74, 12, 1);
            object(slot++, split + 8, 108, 13, 1);
        }
    }
    for (uint8_t i = 0; slot < 40 && i < 3; ++i) {
        uint8_t drift = (age + (i << 3)) & 31;
        object(slot++, edge + (drift >> 1) - 4, 14 + i * 37 - (drift >> 2),
               8 + (drift >> 3), 1);
    }
}

enum { KEEP_MOVING, LEAP, DUCK, SHADOW, FORK, HIGH_PATH, LOW_PATH, CLOCK_LANDMARK,
       FIND_LIGHT, LANDING, RETRY_FALL, RETRY_STORM, CLEARED, PAUSE, NO_PROMPT };
static void prompt(uint8_t id) {
    static const char *const lines[] = {
        "FOLLOW THE MUSIC >", "A  JUMP AT CRACKS", "DOWN  DUCK THE SWEEP",
        "WATCH THE SHADOW", "UP RIDGE  DOWN COVER", "RIDGE / HOLD A",
        "COVER / KEEP LOW", "THE BROKEN CLOCK", "THE LIGHT IS CLOSE",
        "KEEP RUNNING >", "GROUND GAVE WAY", "THE STORM CAUGHT UP",
        "YOU MADE IT!", "START  RESUME"
    };
    if (id == last_prompt) return;
    last_prompt = id;
    line(0, lines[id]);
    if (id == PAUSE || id == CLEARED || id == RETRY_FALL || id == RETRY_STORM) {
        line(1, id == PAUSE ? "B  BACK TO TAPE" : id == CLEARED ? "CHAPTER 4 CLEAR" : "A  QUICK RETRY");
        move_win(7, 128);
    } else move_win(7, 136);
}

static void cues(void) {
    uint8_t tip = KEEP_MOVING;
    if (run_x > 6656) tip = LANDING;
    else if (run_x >= 5104) tip = FIND_LIGHT;
    else if (run_x >= RUN_MERGE - 32 && run_x < 4016) tip = CLOCK_LANDMARK;
    else if (run_x >= RUN_FORK && run_x < RUN_MERGE) tip = run_path == UPPER ? HIGH_PATH : LOW_PATH;
    else if (run_x >= RUN_FORK - 88 && run_x < RUN_FORK) tip = FORK;
    else if (run_x >= 166 && run_x < 292) tip = LEAP;
    else if (run_x >= 411 && run_x < 552) tip = DUCK;
    else if (run_x >= 711 && run_x < 830) tip = SHADOW;
    prompt(tip);
}

static void play_score(uint8_t clear) {
    /* A distant original cassette phrase over a noise pulse. As the noise
       intensifies the pulse gets louder and faster. The opening resolves it. */
    static const uint16_t notes[] = { 1547, 1602, 1694, 1650, 1493, 1574, 1750, 1732 };
    static const uint8_t motif[] = { 0, 2, 4, 3, 1, 4, 5, 2, 1, 3, 0, 4, 5, 3, 1, 0 };
    static const uint8_t finish[] = { 0, 2, 4, 6, 7, 6, 4, 7 };
    uint8_t pulse = (uint8_t)score_tick++;
    uint8_t distance = run_gap >> 5;
    if (clear) {
        if (age % 18) return;
    } else {
        uint8_t mask = distance < 20 ? 7 : distance < 38 ? 15 : 31;
        if (!(pulse & mask)) grit(0x65, distance < 20 ? 0x84 : distance < 38 ? 0x53 : 0x32);
        if (pulse & 15) return;
    }
    uint8_t n = clear ? finish[(age / 18) & 7] : motif[pulse >> 4];
    uint16_t tone = notes[n];
    NR10_REG = 0;
    NR11_REG = 0x80;
    NR12_REG = clear ? 0x95 : run_x > 5400 ? 0x53 : 0x32;
    NR13_REG = tone;
    NR14_REG = 0x80 | (tone >> 8);
    if (clear || !(pulse & 63)) {
        tone = notes[n < 3 ? n : 1] - 300;
        NR21_REG = 0x40;
        NR22_REG = clear ? 0x65 : 0x22;
        NR23_REG = tone;
        NR24_REG = 0x80 | (tone >> 8);
    }
}

static void approach(uint8_t initial) {
    static const uint16_t dark[32] = {0};
    uint16_t colors[32];
    if (initial) prepare_display(0);
    else {
        vsync();
        set_bkg_palette(0, 8, dark);
        blanks();
    }
    run_x = checkpoints[checkpoint];
    if (run_x < RUN_FORK || run_x >= RUN_MERGE_END) run_path = SHARED;
    if (run_x >= RUN_FORK_TOP && run_x < RUN_MERGE && run_path == SHARED) run_path = LOWER;
    height = lift = 0;
    speed = run_path == LOWER ? 16 : 18;
    air = crouch = stride = run_stumble = clipped = subpixel = jump_buffer = age = 0;
    run_gap = checkpoint ? GAP_RETRY : 50u * 32;
    run_hazard = 0;
    while (run_hazard < sizeof(hazards) / sizeof(*hazards) &&
           run_x >= hazards[run_hazard].x + hazards[run_hazard].width + 5) ++run_hazard;
    view_x = run_x - ANCHOR;
    left_col = view_x >> 3;
    storm_col = ((int16_t)run_x - (run_gap >> 5) - 5) >> 3;
    for (uint8_t i = 0; i < 22; ++i) paint_column(left_col + i, RUN_ROWS, 0);
    SCX_REG = view_x;
    last_prompt = NO_PROMPT;
    cues();
    if (initial) DISPLAY_ON;
    draw_max(12, ANCHOR, floor_at(run_x, run_path), view_x);
    if (!initial) {
        rom_read(ART_BANK, colors, run_palettes, sizeof(colors));
        set_bkg_palette(0, 8, colors);
    }
    SHOW_WIN;
    SHOW_SPRITES;
    run_state = CHASING;
    run_fail = NO_MISS;
}

static void miss(uint8_t reason) {
    run_fail = reason;
    run_state = RETRY;
    age = 0;
    silence();
    grit(0x65, 0xa3);
    prompt(reason == FALL ? RETRY_FALL : RETRY_STORM);
}

static void stumble(void) {
    clipped = 1;
    run_stumble = 72;
    speed = 6;
    run_gap = run_gap > 10u * 32 ? run_gap - 10u * 32 : 0;
    grit(0x42, 0x92);
}

static void footwork(uint8_t keys, uint8_t hit) {
    crouch = !air && (keys & (J_DOWN | J_B)) && !(run_x >= RUN_FORK - 52 && run_x < RUN_FORK);
    if (hit & J_A) jump_buffer = AIR_BUFFER;
    if (jump_buffer && !air && !crouch) {
        jump_buffer = 0;
        air = 1;
        lift = 48;
        grit(0x32, 0x41);
    }
    if (jump_buffer) --jump_buffer;
    if (air) {
        if (!(keys & J_A) && air > 3 && lift > 12) lift = 12;
        height += lift;
        lift -= 2;
        if (height <= 0) {
            height = lift = air = 0;
            grit(0x42, 0x31);
        } else ++air;
    }
    uint8_t cap = run_path == UPPER ? 22 : run_path == LOWER ? 16 : 18;
    if (keys & J_LEFT) cap = 3;
    else if (run_stumble > 47) cap = 7;
    else if (crouch) cap -= 3;
    if (speed > cap) --speed;
    if (speed < cap && !(age & 1)) ++speed;
    if (run_stumble) --run_stumble;
    subpixel += speed;
    run_x += subpixel >> 4;
    subpixel &= 15;
    if (speed > 5) ++stride;
}

static void pressure(uint8_t keys) {
    int16_t gap = run_gap;
    if (keys & J_LEFT) gap -= 13;
    else if (run_stumble > 20) gap -= 7;
    else if (run_path == LOWER) gap -= !(age & 1);
    else if (crouch || (run_x >= 2072 && run_x < RUN_FORK)) gap -= 2;
    else if (run_path != UPPER) gap += 3;
    if (gap > GAP_MAX) gap = GAP_MAX;
    run_gap = gap > 0 ? gap : 0;
}

static void hazards_passed(void) {
    while (run_hazard < sizeof(hazards) / sizeof(*hazards)) {
        const Hazard *h = hazards + run_hazard;
        if (run_x < h->x + h->width + 5) break;
        if (h->path == UPPER && run_path == UPPER && !clipped) {
            run_gap += 5 * 32;
            if (run_gap > GAP_MAX) run_gap = GAP_MAX;
        }
        ++run_hazard;
        clipped = 0;
    }
    /* Once the fork closes, skip the other line's obstacle entirely. */
    while (run_hazard < sizeof(hazards) / sizeof(*hazards) &&
           run_x >= RUN_FORK_TOP && !eligible(hazards + run_hazard)) ++run_hazard;
}

static void collision(void) {
    if (run_hazard >= sizeof(hazards) / sizeof(*hazards)) return;
    const Hazard *h = hazards + run_hazard;
    if (!eligible(h) || run_x < h->x + 2 || run_x >= h->x + h->width - 2) return;
    uint8_t up = height >> 4;
    if (h->kind == CRACK) {
        if (up < 3) miss(FALL);
        return;
    }
    if (clipped) return;
    if ((h->kind == SWEEP && !crouch) ||
        (h->kind == DEBRIS && up < 19))
        stumble();
}

static uint8_t chase_pose(void) {
    if (air) return air < 6 ? 20 : lift > 8 ? 21 : lift > -8 ? 22 : 23;
    if (run_stumble > 60) return 40;
    if (crouch) return 29;
    if (speed < 8) return 4 + ((age >> 3) & 7);
    return 12 + ((stride >> 2) % 7);
}

static uint8_t through_opening(uint8_t pose) {
    // Trailing shoe x relative to the approved cels' foot anchor, by pose.
    static const uint8_t heel[] = {
        [4]=2, [5]=1, [6]=3, [7]=4, [8]=4, [9]=4, [10]=2, [11]=1,
        [12]=5, [13]=4, [14]=1, [15]=2, [16]=3, [17]=1, [18]=2,
        [20]=5, [21]=4, [22]=2, [23]=7, [29]=5, [40]=9
    };
    return run_x - heel[pose] >= RUN_FINISH;
}

static void cross_threshold(uint8_t pose) {
    threshold_pose = pose;
    save_first_run_clear();
    run_state = CLEAR;
    age = 0;
    run_fail = NO_MISS;
    silence();
    prompt(CLEARED);
}

static void advance(uint8_t keys, uint8_t hit) {
    if (run_x >= RUN_FORK - 52 && run_x < RUN_FORK) {
        if (keys & J_UP) run_path = UPPER;
        else if (keys & J_DOWN) run_path = LOWER;
    }
    if (run_x >= RUN_FORK && run_x < RUN_FORK_TOP && run_path == SHARED) run_path = LOWER;
    if (run_x >= RUN_MERGE_END) run_path = SHARED;
    footwork(keys, hit);
    pressure(keys);
    ++run_elapsed;
    if (run_x >= RUN_FINISH) {
        uint8_t pose = chase_pose();
        if (through_opening(pose)) {
            cross_threshold(pose);
            return;
        }
    }
    if (checkpoint + 1 < sizeof(checkpoints) / sizeof(*checkpoints) && run_x >= checkpoints[checkpoint + 1])
        ++checkpoint;
    hazards_passed();
    collision();
    if (run_state == RETRY) return;
    if (run_gap <= GAP_CAUGHT) {
        miss(OVERTAKEN);
        return;
    }
    cues();
    play_score(0);
}

static void render(void) {
    scroll();
    effects();
    uint8_t pose = chase_pose();
    if (run_state == RETRY) pose = age < 9 ? 40 : 41;
    else if (run_state == CLEAR) {
        if (!age) pose = threshold_pose;
        else if (height) pose = 23;
        else if (age >= 13) pose = (age >> 4) & 3;
    }
    uint8_t feet = floor_at(run_x, run_path) - (height >> 4);
    if (run_state == RETRY && run_fail == FALL) feet += age < 13 ? age * 2 : 26;

    draw_max(pose, run_x - view_x, feet, view_x);
    if (!(age & 7) && run_state != CLEAR) set_bkg_palette(5, 1, storm_colors[(age >> 3) & 1]);
}

uint8_t first_run_play(uint8_t snow_ball_intro) BANKED {
    silence();
    run_state = SNOW_BALL;
    if (snow_ball_intro) intro_card();
    run_path = SHARED;
    run_fail = checkpoint = 0;
    run_elapsed = score_tick = 0;
    approach(1);
    uint8_t last = joypad();
    for (;;) {
        uint8_t keys = joypad(), hit = keys & ~last;
        last = keys;
        if (run_state == RUN_PAUSE) {
            if (hit & J_B) {
                run_state = OUTSIDE;
                silence();
                return FIRST_RUN_EXIT;
            }
            if (hit & J_START) {
                run_state = CHASING;
                cues();
            }
            vsync();
            continue;
        }
        ++age;
        if (run_state == CHASING) {
            if (hit & J_START) {
                run_state = RUN_PAUSE;
                silence();
                prompt(PAUSE);
                vsync();
                continue;
            }
            advance(keys, hit);
        } else if (run_state == RETRY) {
            if (age >= 34 || (age >= 12 && (hit & J_A))) {
                approach(0);
            }
        } else {
            if (age < 13) { ++run_x; ++stride; }
            if (height > 0) height = height > 32 ? height - 32 : 0;
            if (age >= 90) {
                /* This event starts the subsequent story scene. Keep it wholly
                   outside the chase's failure and retry states. */
                run_state = STORY;
                silence();
                return FIRST_RUN_OPENING_REACHED;
            }
            play_score(1);
        }
        render();
    }
}
