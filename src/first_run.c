#pragma bank 111
#include "first_run.h"
#include "campaign.h"
void piggy_release_recap(void) BANKED; /* Narrative renderer, no combat engine. */
#include "mind.h"
#include "storm_obj.h"
#include "tape.h"
#include <string.h>

typedef struct { uint16_t x; uint8_t width, kind, path; } Hazard;
typedef struct { uint16_t start, top, merge, end; } RunFork;
enum { CRACK, SWEEP, DEBRIS, COLLAPSE, LAST_GAP };
#include "first_run_course.h"
#include "final_run_course.h"

enum { OUTSIDE, SNOW_BALL, CHASING, RETRY, RUN_PAUSE, CLEAR, STORY, TAPE_LEAD };
enum { NO_MISS, FALL, OVERTAKEN };
enum { SHARED, UPPER, LOWER };
enum { RUN_ROWS = 16, STORM_ROWS = 14, ANCHOR = 70, AIR_BUFFER = 6,
       GAP_MAX = 57 * 32, GAP_RETRY = 55 * 32, GAP_CAUGHT = 8 * 32 };
static void reveal_course(uint8_t from_gym) NONBANKED;
enum { ART_BANK = 112, FIRST_MAP_BANK = 113, OBJECT_TILE = 72, EFFECT_SLOT = 32 };
extern const uint8_t run_patterns[], run_storm[], run_objects[];
extern const uint16_t run_palettes[];
extern const uint8_t run_map113[], run_map114[], run_map115[], run_map116[], run_map117[];
extern const uint8_t final_patterns[], final_storm[], final_map121[], final_map122[];
extern const uint8_t final_start_tiles[],final_start_attrs[];
extern const uint16_t final_palettes[];

typedef struct {
    const Hazard *hazards;
    const uint16_t *checkpoints;
    const RunFork *forks;
    const uint8_t *const *maps;
    uint8_t hazard_count, checkpoint_count, fork_count, map_bank;
    uint16_t finish;
} RunCourse;
#define COUNT(list) (sizeof(list) / sizeof(*(list)))

static const RunFork first_forks[] = {{RUN_FORK, RUN_FORK_TOP, RUN_MERGE, RUN_MERGE_END}};
static const uint8_t *const first_maps[] = {run_map113, run_map114, run_map115, run_map116, run_map117};
static const uint8_t *const final_maps[] = {final_map121, final_map122};
static const RunCourse first_course = {
    hazards, checkpoints, first_forks, first_maps, COUNT(hazards), COUNT(checkpoints),
    COUNT(first_forks), FIRST_MAP_BANK, RUN_FINISH
};
static const RunCourse final_course = {
    final_hazards, final_checkpoints, final_forks, final_maps, COUNT(final_hazards),
    COUNT(final_checkpoints), COUNT(final_forks), FINAL_MAP_BANK, FINAL_FINISH
};
static const RunCourse *course;
uint8_t finale; /* Read by the bank-111 selector. */

volatile uint8_t run_state, run_path, run_fail, run_stumble, run_hazard;
volatile uint16_t run_x, run_gap, run_elapsed;
uint16_t view_x, left_col; /* Renderer camera, shared inside bank 111. */
static uint16_t score_tick;
static int16_t storm_col, height, lift;
static uint8_t checkpoint, subpixel, speed, stride, crouch, air, jump_buffer, clipped, age;
static uint8_t last_prompt, pending_path;
static uint16_t storm_colors[2][4];
/* Only presentation state. Pause dismisses the current recovery row, never the
   collision or its timer. Only KEEP_MOVING can be temporarily sent to an
   offscreen window row; more urgent authored lines always get visible row 0. */
/* Storm scroll uploads at most 1*16 + 3*14 = 58 of 60 queued cells.
   Borrow the last cell while inside these chapters. Other scenes retain all
   60 slots; unlike new global WRAM this does not shift the boot/LCD phase. */
#define STORM_HUD_SCRATCH_OFS 236
typedef char storm_queue_budget_check[(RUN_ROWS + 3 * STORM_ROWS < PATCH_LIMIT &&
    (PATCH_LIMIT - 1) * sizeof(MapWrite) == STORM_HUD_SCRATCH_OFS) ? 1 : -1];
#define HUD_MUTE (_mind_map_writes+STORM_HUD_SCRATCH_OFS)
#define HUD_SINK (_mind_map_writes+STORM_HUD_SCRATCH_OFS+1)

static void rom_read(uint8_t bank, void *dest, const void *source, uint16_t count) NONBANKED {
    uint8_t caller = CURRENT_BANK;
    SWITCH_ROM(bank);
    memcpy(dest, source, count);
    SWITCH_ROM(caller);
}

static void load_art(uint8_t cut) NONBANKED {
    uint8_t caller = CURRENT_BANK;
    const uint8_t *patterns = finale ? final_patterns : run_patterns;
    const uint16_t *colors = finale ? final_palettes : run_palettes;
    uint8_t bank = finale ? FINAL_ART_BANK : ART_BANK;
    uint8_t upper_tiles = (finale ? FINAL_TILES : RUN_TILES) - 256u;
    SWITCH_ROM(bank);
    VBK_REG = 0;
    if (finale) {
        tape_copy_tile_block(0x9000, patterns, 128);
        tape_copy_tile_block(0x8800, patterns + 128u * 16u, 128);
        VBK_REG = 1;
        tape_copy_tile_block(0x9000, patterns + 256u * 16u, upper_tiles > 128 ? 128 : upper_tiles);
        if (upper_tiles > 128) tape_copy_tile_block(0x8800, patterns + 384u * 16u, upper_tiles - 128);
        VBK_REG = 0;
    } else {
        set_bkg_data(0, 128, patterns);
        set_bkg_data(128, 128, patterns + 128u * 16);
        VBK_REG = 1;
        set_bkg_data(0, upper_tiles, patterns + 256u * 16);
        VBK_REG = 0;
    }
    if (!cut) set_bkg_palette(0, 8, colors);
    memcpy(storm_colors[0], colors + 5 * 4, sizeof(storm_colors[0]));
    SWITCH_ROM(ART_BANK);
    set_sprite_data(OBJECT_TILE, 16, run_objects);
    SWITCH_ROM(caller);
    memcpy(storm_colors[1], storm_colors[0], sizeof(storm_colors[1]));
    storm_colors[1][2] = RGB(26, 6, 9);
    storm_colors[1][3] = RGB(31, 17, 13);
}

/* In a standalone First Run the recap's signed font occupies VRAM1 $8d00+.
   The storm's bank-1 unsigned tiles start at $8000 and must not reach it. */
typedef char recap_preserves_font[(RUN_TILES - 256u <= 208u) ? 1 : -1];
static void prepare_display(uint8_t cut, uint8_t from_gym) {
    if (cut) tape_dim_display();
    else {
        DISPLAY_OFF;
        blanks();
        flags();
    }
    SPRITES_8x8;
    mind_face = mind_map_count = mind_vblank_overrun = mind_map_peak = 0;
    if(!from_gym)set_sprite_palette(0,8,pal);
    load_art(cut);
    /* The gym has already loaded this same bank-1 font and window ink;
       First Run's bank-1 pattern range ends below it. Load neither twice.
       Publish the new OBJ colors atomically with the runner below. */
    if(!from_gym)font_load();
    SHOW_BKG;
}

static const RunFork *fork_at(uint16_t x, uint8_t lookahead) {
    for (uint8_t i = 0; i < course->fork_count; ++i) {
        const RunFork *fork = course->forks + i;
        if (x + lookahead >= fork->start && x < fork->end) return fork;
    }
    return 0;
}

static uint8_t floor_at(uint16_t x, uint8_t path) {
    if (path == SHARED) return 104;
    const RunFork *fork = fork_at(x, 0);
    if (!fork) return 104;
    uint8_t extent = 64;
    if (x < fork->top) extent = x - fork->start;
    if (x >= fork->merge) extent = fork->end - x;
    return path == UPPER ? 104 - ((extent * 3) >> 3) : 104 + (extent >> 2);
}

static void terrain_column(uint16_t col, uint8_t *pairs) {
    uint8_t chunk = col / RUN_MAP_CHUNK;
    uint16_t offset = (col % RUN_MAP_CHUNK) * (RUN_ROWS * 2);
    rom_read(course->map_bank + chunk, pairs, course->maps[chunk] + offset, RUN_ROWS * 2);
}

/* The opaque body and two jagged edge columns advance independently of Max.
   Repainting the small strip at the edge restores the scenery as it falls back. */
static void paint_column(uint16_t col, uint8_t rows, uint8_t queued) {
    uint8_t pairs[RUN_ROWS * 2];
    uint8_t x = col & 31;
    int16_t dist = storm_col - (int16_t)col;
    if (rows > STORM_ROWS || dist < 0) terrain_column(col, pairs);
    if (dist >= 0) {
        uint8_t storm[STORM_ROWS * 4 + 4];
        rom_read(finale ? FINAL_ART_BANK : ART_BANK, storm,
                 finale ? final_storm : run_storm, sizeof(storm));
        for (uint8_t y = 0; y < STORM_ROWS; ++y) {
            uint8_t offset = dist >= 2 ? STORM_ROWS * 4 + ((y & 1) << 1) :
                             (y << 2) + (dist ? 0 : 2);
            pairs[2 * y] = storm[offset];
            pairs[2 * y + 1] = storm[offset + 1];
        }
    }
    if (queued) {
        uint16_t address = 0x9800u + x;
        MapWrite *w = mind_map_writes + mind_map_count;
        const uint8_t *pixel = pairs;
        for (uint8_t y = rows; y; --y, address += 32, ++w) {
            w->lo = address;
            w->hi = address >> 8;
            w->tile = *pixel++;
            w->attr = *pixel++;
        }
        mind_map_count += rows;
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
    /* In the mine lead-in the storm can be left of world column zero. */
    int16_t storm_x = (int16_t)run_x - (int16_t)(run_gap >> 5) - 5;
    int16_t edge = storm_x >> 3;
    if (run_state == CLEAR) edge -= age >> 1;
    if (run_state == RETRY && run_fail == OVERTAKEN) edge += age >> 1;
    return edge;
}

static uint16_t camera_at(uint16_t x) {
    return x > ANCHOR + 2 ? x - ANCHOR : 2;
}

static void scroll(void) {
    view_x = camera_at(run_x);
    if (run_state==CLEAR && !finale) {
        // Let Max drift to the same side and scale as in the recapture shot.
        // This only moves the camera, never takeoff or collision coordinates.
        uint8_t pan=age > 43 ? 43 : age;
        view_x-=pan;
    }
    uint16_t next = view_x >> 3;
    int16_t old = storm_col, target = edge_at();
    /* 3 edge columns x 14 rows and one incoming x 16 fit the VBlank limit. */
    if (old < target) ++storm_col;
    else if (old > target) --storm_col;
    if (left_col != next) {
        uint16_t exposed=next<left_col ? next : next+21;
        left_col = next;
        paint_column(exposed, RUN_ROWS, 1);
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
        for (uint8_t i = 0; i < parts && *slot < 40; ++i)
            object((*slot)++, x + i * 8, floor - 25 + (((stride + i * 3) >> 3) & 1),
                   4 + (i ? (i & 1) + 1 : 0), 6);
    } else if (h->kind == DEBRIS && *slot <= 36) {
        uint8_t y = floor - 8;
        if (ahead >= 0) y -= (uint8_t)ahead * 3 / 4;
        object((*slot)++, x + 4, floor - 5, 2, 0);
        object((*slot)++, x + 12, floor - 5, 3, 0);
        object((*slot)++, x + 2, y - 4, 0, 6);
        object((*slot)++, x + 10, y - 3, 15, 6);
    } else if (h->kind != DEBRIS && ahead < 48 && *slot <= 38) {
        uint8_t drift = ((48 - ahead) + stride) & 15;
        object((*slot)++, x + 6 + drift, floor + (drift >> 1), 7, 1);
        object((*slot)++, x + 16 + (drift >> 1), floor + ((drift + 5) & 7), 8, 1);
    }
}

static const RunFork *effects_fork(uint16_t, uint8_t) NAKED;

static void effects(void) {
    uint8_t slot = EFFECT_SLOT;
    int16_t edge = (storm_col + 1) * 8 - (int16_t)view_x;
    /* The old indexed clear used 800 T. The same hidden slots need only 128 T
       unrolled. Keep the cold approach at its original phase; on a teaching
       frame, share time with effects_fork() before the same OAM publication.
       Direct stores touch only shadow Y, just like DISABLE_OAM_DMA + the loop. */
    __asm
        xor a
        ldh (__shadow_OAM_base),a
    _hud_enter::
        ld (#_shadow_OAM+128),a
        ld (#_shadow_OAM+132),a
        ld (#_shadow_OAM+136),a
        ld (#_shadow_OAM+140),a
        ld (#_shadow_OAM+144),a
        ld (#_shadow_OAM+148),a
        ld (#_shadow_OAM+152),a
        ld (#_shadow_OAM+156),a
        ld a,(_run_x+1)
        cp #4
        jr nc,late_slots$
        ld a,(_run_stumble)
        cp #36
        jr c,cold_slots$
        nop
        jr slots_done$
    late_slots$:
        .rept 8
        nop
        .endm
        jr slots_done$
    cold_slots$:
        ld c,#37
    cold_slot_delay$:
        dec c
        jr nz,cold_slot_delay$
        nop
        nop
    slots_done$:
    _hud_end::
    __endasm;
    if (run_state != CLEAR && run_hazard < course->hazard_count) {
        tell(course->hazards + run_hazard, &slot);
        /* Show the landing sweep while Max is still approaching the gap. */
        if (finale) {
            for (uint8_t i = run_hazard + 1; i < course->hazard_count; ++i) {
                const Hazard *next = course->hazards + i;
                if ((int16_t)next->x - (int16_t)run_x > 96) break;
                if (next->kind != SWEEP || !eligible(next)) continue;
                tell(next, &slot);
                break;
            }
        }
    }
    const RunFork *fork = effects_fork(run_x, 55);
    if (run_state == CHASING && fork && run_x < fork->start && slot <= 38) {
        uint8_t blocked = finale && fork == final_forks + 1;
        int16_t split = (int16_t)fork->start + (blocked ? 4 : 25) - (int16_t)view_x;
        object(slot++, split, 74, 12, 1);
        if (blocked) {
            uint8_t drop = (age & 15) >> 1;
            object(slot++, split + 16, 104 + drop, 0, 6);
            if (slot < 40) object(slot++, split + 25, 112 + drop, 15, 6);
        } else object(slot++, split + 8, 108, 13, 1);
    }
    for (uint8_t i = 0; slot < 40 && i < 3; ++i) {
        uint8_t drift = (age + (i << 3)) & 31;
        object(slot++, edge + (drift >> 1) - 4, 14 + i * 37 - (drift >> 2),
               8 + (drift >> 3), 1);
    }
}

enum { KEEP_MOVING, LEAP, DUCK, SHADOW, FORK, HIGH_PATH, LOW_PATH, CLOCK_LANDMARK,
       FIND_LIGHT, LANDING, RETRY_FALL, RETRY_STORM, CLEARED, PAUSE,
       TAPE, CHAIN, COVER_CLOSED, LUCAS, PORTAL_JUMP, PORTAL_AHEAD, COVER_GONE, RETRY_RIDGE, NO_PROMPT };
#include "storm_prompt.h"

static void final_cues(void) {
    const RunFork *fork = fork_at(run_x, 136);
    uint8_t tip = KEEP_MOVING;
    if (run_x < 182) tip = TAPE;
    else if (run_x < 322) tip = SHADOW;
    else if (run_x >= 400 && run_x < 526) tip = DUCK;
    else if (run_x >= 600 && run_x < 774) tip = CHAIN;
    else if (fork == final_forks && run_x < fork->start) tip = FORK;
    else if (run_x >= FINAL_FORK_HINT && fork == final_forks + 1 && run_x < fork->start)
        tip = COVER_CLOSED;
    else if (fork == final_forks && run_x < fork->merge) tip = run_path == UPPER ? HIGH_PATH : LOW_PATH;
    else if (fork == final_forks + 1 && run_x < fork->merge) tip = run_path==LOWER ? COVER_GONE : CHAIN;
    else if (run_x >= FINAL_LIP - 158)
        tip = run_x >= FINAL_LIP + 40 ? LUCAS :
              /* Retain the normal lip, motion and hold-to-extend jump. Advertise a
                 fresh hold only inside the observed native takeoff window. */
              run_x < FINAL_LIP - 16 ? PORTAL_AHEAD : air ? LANDING : PORTAL_JUMP;
    prompt(tip);
}

static void cues(void) {
    if (finale) {
        final_cues();
        return;
    }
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
    if (finale) {
        uint8_t near = clear || run_x >= FINAL_LIP - 74;
        tape_music_tick(near ? TAPE_MUSIC_NEAR : TAPE_MUSIC_STORM);
        if (!near && !(pulse & (distance < 20 ? 7 : distance < 38 ? 15 : 31)))
            grit(0x65, distance < 20 ? 0x84 : distance < 38 ? 0x53 : 0x32);
        return;
    }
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
    NR12_REG = clear ? 0x95 : run_x > course->finish - 1352 ? 0x53 : 0x32;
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

static void load_tape_approach(void) NONBANKED {
    uint8_t caller = CURRENT_BANK;
    SWITCH_ROM(FINAL_ART_BANK);
    set_bkg_tiles(0, 0, 22, RUN_ROWS, final_start_tiles);
    VBK_REG = 1;
    set_bkg_tiles(0, 0, 22, RUN_ROWS, final_start_attrs);
    VBK_REG = 0;
    SWITCH_ROM(caller);
}

static void reveal_course(uint8_t from_gym) NONBANKED {
    uint8_t caller = CURRENT_BANK;
    if(from_gym){
        /* Replace the normal reveal wait with a real runner OAM commit.
           The gym has a different OBJ palette, sprite map and bank. Hidden
           until this same VBlank publishes the runner and its own palette.
           The selector must own the priming upload as well as later poses. */
        HIDE_SPRITES;
        storm_draw_max(12, run_x-view_x, floor_at(run_x,run_path), view_x);
        set_sprite_palette(0,8,pal);
    }else vsync();
    SWITCH_ROM(finale ? FINAL_ART_BANK : ART_BANK);
    set_bkg_palette(0, 8, finale ? final_palettes : run_palettes);
    if(from_gym)SHOW_SPRITES;
    SWITCH_ROM(caller);
}

static void approach(uint8_t cinematic, uint8_t retry, uint8_t from_gym) {
    static const uint16_t dark[32] = {0};
    if (retry) {
        vsync();
        set_bkg_palette(0, 8, dark);
        blanks();
    } else prepare_display(1,from_gym);
    pending_path = SHARED;  /* No fork input from an earlier attempt. */
    run_x = run_state==CLEAR ? course->finish : cinematic ? 24 : course->checkpoints[checkpoint];
    const RunFork *fork = fork_at(run_x, 0);
    if (!fork) run_path = SHARED;
    else if (run_x >= fork->top && run_x < fork->merge && run_path == SHARED) run_path = LOWER;
    height = lift = 0;
    speed = run_path == LOWER ? 16 : 18;
    air = crouch = stride = run_stumble = clipped = subpixel = jump_buffer = age = 0;
    run_gap = checkpoint ? GAP_RETRY : 50u * 32;
    run_hazard = 0;
    while (run_hazard < course->hazard_count &&
           run_x >= course->hazards[run_hazard].x + course->hazards[run_hazard].width + 5)
        ++run_hazard;
    view_x = camera_at(run_x);
    left_col = view_x >> 3;
    run_fail = NO_MISS;
    storm_col = edge_at();
    if (cinematic) load_tape_approach();
    else for (uint8_t i = 0; i < 22; ++i) paint_column(left_col + i, RUN_ROWS, 0);
    SCX_REG = view_x;
    last_prompt = NO_PROMPT;
    if (cinematic) {
        /* The later HUD covers these rows. During the lead-in they stay as a matte. */
        VBK_REG = 1;
        fill_bkg_rect(0, 16, 32, 2, 15);
        VBK_REG = 0;
        fill_bkg_rect(0, 16, 32, 2, 208);
    } else {
        if(run_state==CLEAR)prompt(CLEARED);else cues();
        SHOW_WIN;
        if(!from_gym)SHOW_SPRITES;
    }
    if (retry) {
        uint16_t colors[32];
        storm_draw_max(12, run_x - view_x, floor_at(run_x, run_path), view_x);
        rom_read(finale ? FINAL_ART_BANK : ART_BANK, colors,
                 finale ? final_palettes : run_palettes, sizeof(colors));
        set_bkg_palette(0, 8, colors);
    } else { reveal_course(from_gym); DISPLAY_ON; }
}

static void miss(uint8_t reason) {
    run_fail = reason;
    run_state = RETRY;
    age = 0;
    silence();
    grit(0x65, 0xa3);
    uint8_t collapse=finale && reason==FALL && run_path==LOWER &&
        run_hazard<course->hazard_count && course->hazards[run_hazard].kind==COLLAPSE;
    prompt(collapse ? RETRY_RIDGE : reason == FALL ? RETRY_FALL : RETRY_STORM);
}

static void stumble(void) {
    clipped = 1;
    run_stumble = 72;
    speed = 6;
    run_gap = run_gap > 10u * 32 ? run_gap - 10u * 32 : 0;
    grit(0x42, 0x92);
}

static void footwork(uint8_t keys, uint8_t hit) {
    const RunFork *fork = fork_at(run_x, 52);
    crouch = !air && (keys & (J_DOWN | J_B)) && !(fork && run_x < fork->start);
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
    else if (crouch || (!finale && run_x >= 2072 && run_x < RUN_FORK)) gap -= 2;
    else if (run_path != UPPER) gap += 3;
    if (gap > GAP_MAX) gap = GAP_MAX;
    run_gap = gap > 0 ? gap : 0;
}

static void hazards_passed(void) {
    while (run_hazard < course->hazard_count) {
        const Hazard *h = course->hazards + run_hazard;
        if (run_x < h->x + h->width + 5) break;
        if (h->path == UPPER && run_path == UPPER && !clipped) {
            run_gap += 5 * 32;
            if (run_gap > GAP_MAX) run_gap = GAP_MAX;
        }
        ++run_hazard;
        clipped = 0;
    }
    /* Skip the opposite lane only after committing to that hazard's fork. */
    while (run_hazard < course->hazard_count) {
        const Hazard *h = course->hazards + run_hazard;
        const RunFork *fork = fork_at(h->x, 0);
        if (!fork || run_x < fork->top || eligible(h)) break;
        ++run_hazard;
    }
}

static void collision(void) {
    if (run_hazard >= course->hazard_count) return;
    const Hazard *h = course->hazards + run_hazard;
    if (!eligible(h) || run_x < h->x + 2 || run_x >= h->x + h->width - 2) return;
    uint8_t up = height >> 4;
    if (h->kind == CRACK || h->kind == LAST_GAP || h->kind == COLLAPSE) {
        if (up < 3 || h->kind == COLLAPSE) miss(FALL);
        return;
    }
    if (clipped) return;
    if ((h->kind == SWEEP && !crouch) ||
        (h->kind == DEBRIS && up < 19))
        stumble();
}

static void cross_threshold(void) {
    save_track_clear(finale ? FINAL_RUN_TRACK : FIRST_RUN_TRACK);
    run_state = CLEAR;
    age = 0;
    run_fail = NO_MISS;
    silence();
    prompt(CLEARED);
}

static void advance(uint8_t keys, uint8_t hit) {
    const RunFork *fork = fork_at(run_x, finale ? 136 : 52);
    if (fork && run_x < fork->start) {
        if (keys & J_UP) run_path = UPPER;
        else if (keys & J_DOWN) run_path = LOWER;
        else if (run_path == SHARED) run_path = pending_path;
    } else if (!fork && !finale && last_prompt == FORK) {
        /* The first course shows its question before its lanes affect speed.
           Remember a response to that visible cue, without changing lanes yet. */
        if (keys & J_UP) pending_path = UPPER;
        else if (keys & J_DOWN) pending_path = LOWER;
    }
    if (!fork) run_path = SHARED;
    else if (run_x >= fork->start && run_x < fork->top && run_path == SHARED) run_path = LOWER;
    footwork(keys, hit);
    pressure(keys);
    ++run_elapsed;
    if (run_x >= course->finish && (!finale || !air)) {
        cross_threshold();
        return;
    }
    if (checkpoint + 1 < course->checkpoint_count && run_x >= course->checkpoints[checkpoint + 1])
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
    uint8_t pose = 12 + ((stride >> 2) % 7);
    if (run_state == RETRY) pose = age < 9 ? 40 : 41;
    else if (run_state == CLEAR) pose = age < 13 ? pose : (age >> 4) & 3;
    else if (air) pose = air < 6 ? 20 : lift > 8 ? 21 : lift > -8 ? 22 : 23;
    else if (run_stumble > 60) pose = 40;
    else if (crouch) pose = 29;
    else if (speed < 8) pose = 4 + ((age >> 3) & 7);
    uint8_t feet = floor_at(run_x, run_path) - (height >> 4);
    if (run_state == RETRY && run_fail == FALL) feet += age < 13 ? age * 2 : 26;
    if (run_state == CLEAR && height) pose = 23;
    storm_draw_max(pose, run_x - view_x, feet, view_x);
    if (!(age & 7) && run_state != CLEAR) set_bkg_palette(5, 1, storm_colors[(age >> 3) & 1]);
}

static void tape_lead_in(void) {
    /* From the mine mouth to the normal chase starting mark, using the same rendering
       and movement state that the first input frame will use. */
    speed = 0;
    while (run_x < course->checkpoints[0]) {
        ++age;
        if (age >= 38) footwork(0, 0);
        else if (age >= 14) {
            speed = 6;
            if (!(age & 1)) ++run_x;
        }
        tape_music_tick(TAPE_MUSIC_STORM);
        render();
        SHOW_SPRITES;
    }
    run_state = CHASING;
}

static uint8_t play(const RunCourse *selected, uint8_t snow_ball_intro, uint8_t from_tape) {
    course = selected;
    finale = selected == &final_course;
    if (!from_tape) {
        if (finale) tape_music_begin();
        else silence();
    }
    run_state = SNOW_BALL;
    if (snow_ball_intro==1) piggy_release_recap();
    run_path = SHARED;
    run_fail = checkpoint = 0;
    run_elapsed = score_tick = 0;
    run_state = snow_ball_intro==2 ? CLEAR : from_tape ? TAPE_LEAD : CHASING;
    approach(from_tape, 0, snow_ball_intro==1);
    if (from_tape) tape_lead_in();
    uint8_t last = joypad();
    for (;;) {
        uint8_t keys = joypad(), hit = keys & ~last;
        last = keys;
        if (run_state == RUN_PAUSE) {
            if (hit & J_B) {
                run_state = OUTSIDE;
                if (finale) tape_music_end();
                else silence();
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
                if (finale) NR51_REG &= (uint8_t)~0x44;
                prompt(PAUSE);
                SHOW_WIN;
                __asm
                    ; An interruption cancels only an existing collision.
                    ld a,(_run_stumble)
                    add a,#255
                    sbc a,a
                    and #12
                    ld HUD_MUTE,a
                    xor a
                    ld HUD_SINK,a
                __endasm;
                vsync();
                continue;
            }
            advance(keys, hit);
            if (from_tape) {
                SHOW_WIN;
                from_tape = 0;
            }
        } else if (run_state == RETRY) {
            if (finale) tape_music_tick(TAPE_MUSIC_STORM);
            if (age >= 34 || (age >= 12 && (hit & J_A))) {
                approach(0, 1, 0);
                run_state = CHASING;
            }
        } else {
            if (!finale && age < 13) { ++run_x; ++stride; }
            if (!finale && (age==18 || age==38)) {
                static const uint16_t rim[2][4]={
                    {RGB(4,2,4), RGB(16,9,11), RGB(25,17,15), RGB(31,30,26)},
                    {RGB(4,2,4), RGB(22,10,9), RGB(31,21,13), RGB(31,30,26)}
                };
                set_bkg_palette(4,1,rim[age==38]);
            }
            if (height > 0) height = height > 32 ? height - 32 : 0;
            if (age >= 138 || (age >= 90 && (hit & (J_A | J_START)))) {
                /* This event starts the subsequent story scene. Keep it wholly
                   outside the chase's failure and retry states. */
                run_state = STORY;
                if (finale) { play_score(1); return FINAL_RUN_REUNION; }
                silence();
                return FIRST_RUN_OPENING_REACHED;
            }
            play_score(1);
        }
        render();
    }
}


uint8_t first_run_play(uint8_t snow_ball_intro) BANKED {
    return play(&first_course, snow_ball_intro, 0);
}

uint8_t final_run_play(void) BANKED {
    return play(&final_course, 0, 0);
}

uint8_t final_run_coda(void) BANKED {
    return play(&final_course,2,0);
}

uint8_t final_run_play_from_tape(void) BANKED {
    return play(&final_course, 0, 1);
}

#include "storm_hit_hud.h"
