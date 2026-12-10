#pragma bank 54
#include "story_apu.h"
#include "story_film.h"
#include "cave.h"
#include "campaign.h"
#include "vecna.h"
#include <string.h>
#include "mind.h"
#include "tape.h"
#include "cave_palettes.h"
#include "cave_late.h"

enum { CAVE_START_X = 80, CAVE_FLOOR = 117, OPENING_FLOOR = 113 };
enum { CAVE_CAPTURE = 1, CAVE_GRIP, CAVE_STONE, CAVE_WAKE, CAVE_CONTROL, CAVE_PAUSED };
enum { BRACE = 37, RECOIL = 40, DOWN = 41, RISE = 42 };
uint8_t cave_state, cave_x;
extern const uint8_t capture_art_tiles[], capture_art_maps[];
extern const uint8_t grip_art_tiles[], grip_art_maps[];
extern const uint8_t stone_art_tiles[], stone_art_maps[];
static const CaveArt capture = {145, capture_art_tiles, capture_art_maps, capture_art_colors};
static const CaveArt grip = {146, grip_art_tiles, grip_art_maps, grip_art_colors};
static const CaveArt stone = {147, stone_art_tiles, stone_art_maps, stone_art_colors};

static void load(const CaveArt *art, uint8_t frame, uint8_t state) {
    tape_dim_display();
    mind_map_count = 0;
    SPRITES_8x8;
    cave_load_patterns(art);
    cave_load_rows(art, frame, 0, 0, 18);
    set_sprite_palette(0, 8, pal);
    vsync();
    if(state!=CAVE_CAPTURE)set_bkg_palette(0, 8, art->colors);
    SHOW_BKG;
    cave_state = state;
}

static void stand(uint8_t pose, uint8_t x, uint8_t feet) {
    draw_max(pose, x, feet, 0);
    SHOW_SPRITES;
}

static void sweep_tone(uint16_t frequency, uint8_t envelope, uint8_t sweep) {
    APU_WRITE(NR10_REG, sweep);
    APU_WRITE(NR11_REG, 0x80);
    APU_WRITE(NR12_REG, envelope);
    APU_WRITE(NR13_REG, (uint8_t)frequency);
    APU_WRITE(NR14_REG, 0x80 | (frequency >> 8));
}

static void cave_wind(void) {
    APU_WRITE(NR41_REG, 0);
    APU_WRITE(NR42_REG, 0x20);
    APU_WRITE(NR43_REG, 0x97);
    APU_WRITE(NR44_REG, 0x80);
}

static void cave_audio(uint8_t time) {
    if (time == 0) cave_wind();
    if (time == 44 || time == 145) sweep_tone(1832, 0x42, 0x1a);
}

static void capture_audio(uint8_t time) {
    switch (time) {
    case 0: sweep_tone(1750, 0x95, 0); break;
    case 24: sweep_tone(1732, 0x84, 0); break;
    case 48: sweep_tone(1493, 0x84, 0); break;
    case 72: chime(3); sweep_tone(1732, 0x74, 0); break;
    case 98: sweep_tone(1750, 0x74, 0); break;
    case 128: grit(0x35, 0x83); break;
    case 184: grit(0x46, 0xb3); chime(1); break;
    case 214: sweep_tone(1547, 0x73, 0); break;
    }
}

void cave_picture_audio(uint16_t tick) BANKED {
    /* The same recapture, hand-slip and shelter cues, timed to the illustrated
       approach, ankle catch, closing light, cold stone and awakening. */
    switch (tick) {
    case 0: capture_audio(0); break;
    case 46: capture_audio(24); break;      /* Shoes hit the ledge. */
    case 115: capture_audio(48); break;
    case 152: capture_audio(72); break;
    case 228: capture_audio(98); break;     /* He appears in the opening. */
    case 301: capture_audio(128); break;
    case 361: capture_audio(184); break;    /* The root closes on her ankles. */
    case 437: capture_audio(214); break;
    case 529: silence(); break;
    case 611: grit(0x55, 0x63); break;      /* The fingers lose their grip. */
    case 627: silence(); sweep_tone(1340, 0x42, 0); cave_wind(); break;
    case 663: case 745: case 832: sweep_tone(1832, 0x42, 0x1a); break;
    case 669: cave_wind(); break;
    }
}

static void stage_map(const CaveArt *art, uint8_t frame, uint8_t *high, uint8_t step) {
    /* Prepare three rows per frame on the hidden map. Reveal it as one sheet. */
    if (step < 6) cave_load_rows(art, frame, !*high, 3 * step, 3);
    else {
        *high ^= 1;
        if (*high) LCDC_REG |= LCDCF_BG9C00;
        else LCDC_REG &= ~LCDCF_BG9C00;
    }
}

static void capture_scene(void) {
    static const uint8_t turns[] = {128, 176, 184, 218, 239, 255};
    uint8_t high = 0, next = 0;
    load(&capture, 0, CAVE_CAPTURE);
    for (uint16_t t = 0; t < 272; ++t) {
        if (next < sizeof(turns) && t >= turns[next]-6) {
            stage_map(&capture, next+1, &high, t - (turns[next]-6));
            if (t == turns[next]) ++next;
        }
        if (t == 184) set_bkg_palette(0, 8, capture_flash);
        if (t == 191) set_bkg_palette(0, 8, capture.colors);
        if (t == 239) silence();
        if (t < 239) capture_audio(t);

        uint8_t x = 113, y = OPENING_FLOOR, pose = (t >> 4) & 3;
        mind_face = 0;
        if (t < 13) pose = 25;
        else if (t >= 84 && t < 114) {
            x += (t-84)/4;
            pose = 4 + (t-84)/5;
        } else if (t >= 114 && t < 128) {
            x = 121; pose = 4;
        } else if (t >= 128 && t < 148) {
            x = 121; pose = RECOIL;
        } else if (t >= 148 && t < 167) {
            x = 121 - (t-148)/3; pose = 27; mind_face = 1;
        } else if (t >= 167 && t < 184) {
            x = 115 - (t-167)/5; y += 3; pose = 36; mind_face = 1;
        } else if (t >= 184 && t < 218) {
            x = 112; y += 3; pose = t < 194 ? 36 : BRACE; mind_face = 1;
        } else if (t >= 218 && t < 255) {
            x = 112 - (t-218)/2; y += 3; pose = t < 239 ? BRACE : RECOIL; mind_face = 1;
        } else if (t >= 255) {
            x = 93 - (t-255); pose = DOWN; mind_face = 1;
        }
        stand(pose, x, y);
        if (!t) set_bkg_palette(0, 8, capture.colors);
    }

    high = 0;
    load(&grip, 0, CAVE_GRIP);
    for (uint8_t t = 0; t < 37; ++t) {
        if (t >= 11 && t <= 17) stage_map(&grip, 1, &high, t-11);
        if (t == 17) grit(0x55, 0x63);
        vsync();
    }
    silence();
    load(&stone, 0, CAVE_STONE);
    for (uint8_t t = 0; t < 49; ++t) {
        if (t == 0) sweep_tone(1340, 0x42, 0);
        cave_audio(t);
        vsync();
    }
}

/* Draw the actual idle companion at the incoming shelter anchor. The
   already scheduled Max actor commit publishes both; no new frame waits. */
static void holly_prelap(void) {
    DISABLE_OAM_DMA;
    for (uint8_t tile = 0; tile < HOLLY_PARTS; ++tile) {
        move_sprite(HOLLY_OAM + tile, 56 + (tile & 1u) * 8, 112 + (tile >> 1) * 8);
        set_sprite_tile(HOLLY_OAM + tile, HOLLY_TILE + tile);
        set_sprite_prop(HOLLY_OAM + tile, holly_props[tile]);
    }
}

static void cave_checkpoint(uint8_t wake) {
    cave_x = CAVE_START_X;
    mind_face = 0;
    load(&stone, 1, wake ? CAVE_WAKE : CAVE_CONTROL);
    if (!wake) {
        stand(0, cave_x, CAVE_FLOOR);
        return;
    }
    for (uint8_t t = 0; t < 190; ++t) {
        cave_audio(t);
        uint8_t pose = DOWN;
        if (t >= 36) pose = RISE;
        if (t >= 82 && t < 113) mind_face = 1;
        if (t >= 113) mind_face = 0;
        if (t >= 147) pose = 25;
        if (t >= 164) pose = 0;
        uint8_t feet=CAVE_FLOOR;
        // The spare BG slots prepare the later tooth in the settled rise.
        // Do not touch the future dialogue-window map or lengthen the load.
        if (wake==2 && t>=96 && t<96+(STONE_LATE_TILES+2)/3) {
            uint8_t from = (t-96)*3, count = STONE_LATE_TILES-from;
            if (count>3) count=3;
            VBK_REG=1;
            set_data((uint8_t *)(STONE_LATE_VRAM+(uint16_t)from*16),
                     stone_late_patterns+(uint16_t)from*16, (uint16_t)count*16);
            VBK_REG=0;
        }
        /* Only a first clear enters Holly's room. Finish the existing wake
           in its entrance blocking; standalones still use the centre hold. */
        if (wake==2 && t>=121) {
            pose=25;
            if (t>=130 && t<178) {
                --cave_x;
                mind_face=1;
                pose=4+(((t-130)>>2)&7);
            } else if (t>=178) {
                pose=0; mind_face=t<183;
            }
            if (cave_x<44) feet+=(44-cave_x)>>2;
            /* The stone sheet keeps bank-1 tiles 208+ available. The hidden
               window font (208+) and Holly (OBJ 72+) are disjoint. */
            if (t==182 || t==184) {
                uint8_t first = t==182 ? 0 : 24;
                uint8_t count = first ? strlen(glyphs)-24 : 24;
                VBK_REG=1;
                set_bkg_data(208+first,count,font+(uint16_t)first*16);
                if (first) fill_win_rect(0,0,20,5,15);
                VBK_REG=0;
            }
            // Preload the six-part cameo on a repeated gait cel. Loading
            // it with Max's stand swap would spill an extra displayed field.
            if(t==172) vecna_load_holly();
            if(t==176) {
                memcpy(mind_map_writes, stone_late_map, sizeof stone_late_map);
                mind_map_count = sizeof stone_late_map / sizeof stone_late_map[0];
            }
            if(t==179) holly_prelap();
        }
        stand(pose, cave_x, feet);
    }
    cave_state = CAVE_CONTROL;
}

void cave_play(uint8_t from_opening) BANKED {
    if (!from_opening) silence();
    uint8_t illustrated = from_opening && story_play(STORY_CAPTURE, 0, 0);
    if (from_opening && !illustrated) capture_scene();
    cave_checkpoint(illustrated ? 0 : from_opening);

    uint8_t last = joypad(), phase = 0, time = 0;
    for (;;) {
        uint8_t keys = joypad(), hit = keys & ~last;
        last = keys;
        if (hit & J_START) {
            if (cave_state == CAVE_PAUSED) {
                cave_state = CAVE_CONTROL;
                HIDE_WIN;
                cave_wind();
            } else {
                /* The playfield stays resident while the pause window is open. */
                static const uint16_t pause_colors[] = {RGB(3,5,8),0,RGB(22,21,17),RGB_WHITE};
                set_bkg_palette(7, 1, pause_colors);
                font_load();
                field_card(FIELD_PAUSE,"s  RESUME","b  BACK TO TITLE");
                cave_state = CAVE_PAUSED;
                silence();
            }
        } else if (cave_state == CAVE_PAUSED && hit & J_B) {
            silence();
            cave_state = 0;
            return;
        }

        if (cave_state == CAVE_PAUSED) {
            vsync();
            continue;
        }
        cave_audio(time++);
        if (time == 190) time = 0;
        uint8_t pose = (phase >> 4) & 3;
        if (keys & (J_LEFT | J_RIGHT)) {
            mind_face = (keys & J_LEFT) != 0;
            if (mind_face && cave_x > 15) --cave_x;
            if (!mind_face && cave_x < 143) ++cave_x;
            pose = 4 + ((phase >> 2) & 7);
        }
        ++phase;
        stand(pose, cave_x, CAVE_FLOOR);
    }
}

void cave_handoff_to_vecna(uint8_t replay) BANKED {
    chapter_state=11;
    if (story_play(STORY_CAPTURE, 0, 0)) {
        cave_x = replay || dev_mode ? CAVE_START_X : 32;
        cave_state = CAVE_CONTROL;
    } else {
        capture_scene();
        cave_checkpoint(!replay && !dev_mode ? 2 : 1);
    }
    silence();
}
