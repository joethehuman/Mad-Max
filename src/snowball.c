#pragma bank 61
#include "snowball.h"
#include "mind.h"
#include <string.h>

enum { TITLE_LIGHT = 4 };
/* Named for controller replays checking each real LCD frame. */
volatile uint8_t snow_frame;

static void upload_film(void) NONBANKED {
    uint8_t caller = CURRENT_BANK;
    SWITCH_ROM(62);
    for (const SnowUpload *upload = snow_uploads; upload->address; ++upload) {
        VBK_REG = upload->bank;
        set_data((uint8_t *)upload->address, upload->data, upload->size);
    }
    VBK_REG = 1;
    set_bkg_tiles(0, 0, 20, 18, snow_gym_attr);
    set_win_tiles(0, 0, 20, 18, snow_title_attr);
    VBK_REG = 0;
    set_bkg_tiles(0, 0, 20, 18, snow_gym_map);
    set_win_tiles(0, 0, 20, 18, snow_title_map);
    SWITCH_ROM(caller);
}

static void pulse(uint8_t channel, uint16_t pitch, uint8_t envelope) {
    if (channel==1) {
        NR10_REG=0; NR11_REG=0x40; NR12_REG=envelope;
        NR13_REG=pitch; NR14_REG=0x80|(pitch>>8);
    } else {
        NR21_REG=0x80; NR22_REG=envelope;
        NR23_REG=pitch; NR24_REG=0x80|(pitch>>8);
    }
}

void snowball_radio(uint8_t frame) BANKED {
    switch (frame) {
    case 1: silence(); grit(0x32,0x53); break;
    case 6: pulse(2,1357,0x52); break;
    case 12: pulse(2,1442,0x61); break;
    case 20: pulse(2,1293,0x42); break;
    case 44: grit(0x23,0x42); break;
    case 47: pulse(2,1180,0x51); break;
    case 52: pulse(2,1293,0x62); break;
    case 60: pulse(2,1230,0x52); break;
    case 68: pulse(2,1180,0x42); grit(0x31,0x33); break;
    case 77: grit(0x23,0x54); break;
    case 90: grit(0x14,0x63); break;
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
    case 136: case 161: case 187: grit(0x24,0x64); break;
    case 196: silence(); grit(0x53,0x31); break;
    case 219: case 253: case 286: case 321: grit(0x76,0x65); pulse(2,487,0x53); break;
    case 343: case 365: grit(0x53,0x34); break;
    case 414: case 438: case 462: grit(0x54,0x35); break;
    case 484: pulse(1,1546,0x43); pulse(2,1097,0x44); break;
    case 510: grit(0x65,0x53); pulse(2,656,0x54); break;
    case 552: pulse(1,1617,0x54); break;
    case 590: pulse(1,1743,0x43); break;
    case 655: silence(); pulse(1,1617,0x64); pulse(2,989,0x64); break;
    }
}

void snowball_film(void) BANKED {
    static const uint16_t black[32]={0};
    vsync();
    blanks();
    flags();
    set_bkg_palette(0, 8, black);
    SPRITES_8x16;
    upload_film();
    set_sprite_palette(0, 7, snow_obj_pal);
    SHOW_BKG;

    uint8_t light=255;
    uint16_t time=0;
    for (uint8_t i=0; i<snow_frame_count; ++i) {
        const SnowFrame *frame=&snow_frames[i];
        if (frame->count) memcpy(shadow_OAM,frame->objects,4u*frame->count);
        memset(shadow_OAM+frame->count,0,4u*(40u-frame->count));
        ENABLE_OAM_DMA;
        vsync();
        if (light!=frame->light) {
            light=frame->light;
            set_bkg_palette(0, light==TITLE_LIGHT?1:8, snow_bg_pal+32u*light);
        }
        if (light==TITLE_LIGHT) {
            HIDE_SPRITES;
            LCDC_REG|=LCDCF_BG9C00;
        } else SHOW_SPRITES;
        snow_frame=i+1;
        for (uint8_t held=0; held<frame->ticks; ++held) {
            film_audio(time++);
            if (held+1u!=frame->ticks) vsync();
        }
        DISABLE_OAM_DMA;
    }
    vsync();
    snow_frame=0;
    silence();
}
