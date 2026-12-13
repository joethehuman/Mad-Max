#pragma bank 61
#include "story_apu.h"
#include "story_film.h"
#include "snowball.h"
#include "mind.h"
enum {
    LIGHTS_OUT = 42,
    DOORWAY = 88,
    VECNA_LINE = 115,
    CAST = 151,
    IMPACT = CAST + 18,
    TITLE_AT = 262,
    TITLE_HOLD = 72,
    TITLE_LIGHT = 4
};

extern const uint16_t snow_bg_pal[], snow_tiles0_size, snow_tiles1_size;
extern const uint8_t snow_tiles0[], snow_tiles1[], snow_vecna[];
extern const uint8_t snow_cast_tiles[], snow_cast_attrs[];
extern const uint8_t snow_gym_map[], snow_gym_attr[], snow_title_map[], snow_title_attr[];

/* The replay uses the active plate to compare the exact LCD. */
volatile uint8_t snow_frame;

static void title_rows(uint8_t height) NONBANKED {
    uint8_t caller = CURRENT_BANK;
    SWITCH_ROM(62);
    VBK_REG=1;
    set_win_tiles(0,0,20,height,snow_title_attr);
    VBK_REG=0;
    set_win_tiles(0,0,20,height,snow_title_map);
    SWITCH_ROM(caller);
}

static void upload_film(void) NONBANKED {
    uint8_t caller = CURRENT_BANK;
    SWITCH_ROM(62);
    VBK_REG=0;
    set_data((uint8_t *)0x8800,snow_tiles0,snow_tiles0_size);
    VBK_REG=1;
    if (snow_tiles1_size) set_data((uint8_t *)0x9100,snow_tiles1,snow_tiles1_size);
    set_bkg_tiles(0,0,20,18,snow_gym_attr);
    VBK_REG=0;
    set_bkg_tiles(0,0,20,18,snow_gym_map);
    SWITCH_ROM(caller);
    title_rows(18);
}

static void caption_tiles(void) {
    VBK_REG=1;
    fill_win_rect(0,0,20,2,15);
    VBK_REG=0;
    field_prompt(FIELD_VECNA,"MAXINE.","");
}

static void pulse(uint8_t channel, uint16_t pitch, uint8_t envelope) {
    if (channel==1) {
        APU_WRITE(NR10_REG, 0); APU_WRITE(NR11_REG, 0x40); APU_WRITE(NR12_REG, envelope);
        APU_WRITE(NR13_REG, pitch); APU_WRITE(NR14_REG, 0x80|(pitch>>8));
    } else {
        APU_WRITE(NR21_REG, 0x80); APU_WRITE(NR22_REG, envelope);
        APU_WRITE(NR23_REG, pitch); APU_WRITE(NR24_REG, 0x80|(pitch>>8));
    }
}

void snowball_radio(uint16_t frame) BANKED {
    switch (frame) {
    case 1: silence(); grit(0x32,0x53); break;
    case 6: pulse(2,1357,0x52); break;
    case 12: pulse(2,1442,0x61); break;
    case 20: pulse(2,1293,0x42); break;
    case RADIO_REPLY-1: grit(0x23,0x42); break;
    case RADIO_REPLY+2: pulse(2,1180,0x51); break;
    case RADIO_REPLY+7: pulse(2,1293,0x62); break;
    case RADIO_REPLY+15: pulse(2,1230,0x52); break;
    case RADIO_REPLY+23: pulse(2,1180,0x42); grit(0x31,0x33); break;
    case RADIO_CUT-6: grit(0x23,0x54); break;
    case RADIO_CUT+4: grit(0x14,0x63); break;
    }
}

static void film_audio(uint16_t tick) {
    switch (tick) {
    case 0: grit(0x32,0x43); break;  /* Radio tails off over the threshold. */
    case 19: grit(0x63,0x24); break;
    case 34: pulse(1,1617,0x34); pulse(2,1181,0x32); break;
    case 53: pulse(1,1743,0x33); break;
    case 71: pulse(1,1857,0x33); break;
    case 92: pulse(1,1793,0x33); pulse(2,1113,0x32); break;
    case 111: pulse(1,1665,0x32); break;
    case 128: pulse(1,1617,0x42); break;
    case CAST: pulse(1,733,0x83); break;
    case IMPACT: grit(0x46,0x94); break;
    case 174: pulse(2,1181,0x32); break;
    case LIGHTS_OUT: case LIGHTS_OUT+25: case LIGHTS_OUT+51:
        grit(0x24,0x64); break;
    case LIGHTS_OUT+60: silence(); break;
    case TITLE_AT: silence(); pulse(1,1617,0x64); pulse(2,989,0x64); break;
    }
}

/* Preserve the original APU choreography, placing its light failure, cast and
   impact on their new illustrated cues. The chapter card owns the final chime. */
void snowball_picture_audio(uint16_t tick) BANKED {
    static const struct {uint16_t at; uint8_t original;} cues[] = {
        {0, 0}, {28, 19}, {64, 34},
        {112, LIGHTS_OUT}, {121, 53}, {135, LIGHTS_OUT + 25},
        {143, 71}, {150, 92}, {151, LIGHTS_OUT + 51},
        {160, LIGHTS_OUT + 60}, {184, 111}, {264, 128},
        {374, CAST}, {422, IMPACT}, {450, 174}
    };
    static uint8_t next;
    if (!tick) next = 0;
    if (next < sizeof(cues)/sizeof(cues[0]) && tick == cues[next].at)
        film_audio(cues[next++].original);
}

static uint8_t light_at(uint16_t tick) {
    static const uint8_t flicker[]={1,0,1,2,1,2,3,2};
    static const uint8_t until[]={3,6,25,28,31,51,54,57};
    if (tick < LIGHTS_OUT) return 0;
    tick-=LIGHTS_OUT;
    for (uint8_t i=0; i<sizeof(flicker); ++i) {
        if (tick<until[i]) return flicker[i];
    }
    return 3;
}

/* As he walks in, Vecna uses the warm skin ramp already loaded for Max. */
static void stage_vecna(uint8_t travel) {
    uint8_t left = 120 - travel;
    uint8_t top = 48 + (travel >> 1);
    DISABLE_OAM_DMA;
    for (uint8_t row = 0; row < 4; ++row) {
        for (uint8_t col = 0; col < 3; ++col) {
            uint8_t index = 3 * row + col;
            OAM_item_t *piece = &shadow_OAM[24 + index];
            piece->x = left + col * 8 + 8;
            piece->y = top + row * 8 + 16;
            piece->tile = 64 + index;
            piece->prop = 1;
        }
    }
}

static void hold_cast(void) {
    DISABLE_OAM_DMA;
    for (uint8_t i=24; i<36; ++i) shadow_OAM[i].y=0;
    VBK_REG=1;
    set_bkg_tiles(13,7,3,4,snow_cast_attrs);
    VBK_REG=0;
    set_bkg_tiles(13,7,3,4,snow_cast_tiles);
}

void snowball_film(uint8_t return_mode) BANKED {
    static const uint16_t black[32]={0};
    uint8_t illustrated = story_play(STORY_SNOW_BALL, 0, 0);
    /* Track 03 opens over Eleven's arrival. Do not load a duplicate card. */
    if (illustrated && !return_mode) { snow_frame=0; return; }
    vsync();
    blanks();
    flags();
    set_bkg_palette(0,8,black);
    SPRITES_8x8;
    font_load();
    upload_film();
    set_sprite_data(64,12,snow_vecna);
    set_sprite_palette(0,8,pal);
    SHOW_BKG;

    if (illustrated) {
        if (!return_mode) title_rows(2);
        else {
            mind_face=0;
            set_bkg_palette(0,8,snow_bg_pal+32u*3);
            draw_max(37,22,76,0);
            SHOW_SPRITES;
            move_win(7,128);
        }
    }
    uint8_t light=255;
    for (uint16_t tick=0; !illustrated && tick<TITLE_AT; ++tick) {
        uint8_t x=94, y=112, pose=(tick>>4)&3;
        mind_face=0;
        if (tick >= DOORWAY && tick < CAST) {
            uint16_t elapsed = tick - DOORWAY;
            stage_vecna(elapsed < 64 ? (uint8_t)(elapsed >> 2) : 16);
        }
        if (tick == CAST) hold_cast();
        if (tick >= CAST) {
            uint8_t flight = tick < IMPACT ? (uint8_t)(tick-CAST) : 18;
            x -= flight * 4;
            y -= flight * 2;
            pose = tick < IMPACT ? 40 : 37;  /* Recoil, then brace against the brickwork. */
        }
        if (tick==VECNA_LINE) caption_tiles();
        if (tick==TITLE_AT-42) {
            HIDE_WIN;
            if (!return_mode) title_rows(2);
        }
        draw_max(pose,x,y,0);
        uint8_t next=light_at(tick);
        if (light!=next) {
            light=next;
            set_bkg_palette(0,8,snow_bg_pal+32u*light);
        }
        if (!tick) SHOW_SPRITES;
        if (tick==VECNA_LINE){SHOW_WIN;field_wait();}
        snow_frame=light+1;
        film_audio(tick);
    }
    vsync();
    if (return_mode) {
        /* The dance really happened; the selected tape ends here. Keep Max and
           the actual gym visible instead of announcing a chapter we will not play. */
        field_card(FIELD_GOAL,"TRACK 02 COMPLETE",return_mode==2?"a BACK TO TITLE":"a TRACK LIST");
    } else {
        HIDE_SPRITES;
        DISABLE_OAM_DMA;
        LCDC_REG|=LCDCF_BG9C00;
        set_bkg_palette(0,1,snow_bg_pal+32u*TITLE_LIGHT);
    }
    snow_frame=TITLE_LIGHT+1;
    film_audio(TITLE_AT);
    if(return_mode)field_wait();
    else for (uint8_t i=0; i<TITLE_HOLD; ++i) vsync();
    snow_frame=0;
    silence();
}
