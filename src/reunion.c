#pragma bank 118
#include "story_film.h"
#include "reunion.h"
#include "mind.h"
#include "motion_video.h"
#include "tape.h"
#include "score.h"

/* The illustrated reunion fades all the way to black. With the LCD
   still running, prepare both end cards there. No buffers or redraws
   are needed when the last page turns. */
static void load_cards(uint16_t first, uint16_t second) NONBANKED {
    uint8_t caller=CURRENT_BANK;
    SWITCH_ROM(119);
    const uint8_t *p=end_art;
    for(uint8_t page=0;page<2;++page){
        uint16_t count=page?second:first;
        uint16_t map=page?0x9c00u:0x9800u;
        VBK_REG=page;
        uint8_t n=count>128?128:count;
        stream_tiles(p,0x8800u,n);
        p+=(uint16_t)n*16;
        if(count>128){
            n=count-128;
            stream_tiles(p,0x9000u,n);
            p+=(uint16_t)n*16;
        }
        for(uint8_t plane=0;plane<2;++plane){
            VBK_REG=plane;
            stream_tiles(p,map,36);
            p+=576;
        }
    }
    VBK_REG=0;
    SWITCH_ROM(caller);
}

/* The dedication signature now finishes on the major third. Answer
   the last three tape notes over the skyline, then return to the title. */
static void coda(uint8_t page,uint8_t t){
    if(!page){
        switch(t){
            case 4:round_note(N_Eb4,207,SOFT);break;
            case 6:bell(N_Eb4,0x46);break;
            case 29:pluck(N_G4,0x36);break;
            case 52:bell(N_Bb4,0x46);break;
            case 58:round_note(N_Ab3,219,SOFT);break;
            case 75:pluck(N_G4,0x35);break;
            case 98:bell(N_C5,0x46);break;
            case 108:round_note(N_C4,205,SOFT);break;
            case 120:pluck(N_Eb4,0x35);break;
            case 132:bell(N_Bb4,0x36);break;
            case 151:round_note(N_Eb4,198,SOFT);break;
            case 155:bell(N_G4,0x46);break;
            case 178:pluck(N_Eb4,0x35);break;
        }
    }else{
        switch(t){
            case 0:round_note(N_Ab3,236,SOFT);break;
            case 4:bell(N_Bb4,0x46);break;
            case 27:pluck(N_G4,0x36);break;
            case 50:bell(N_C4,0x46);break;
            case 58:round_note(N_Bb3,231,SOFT);break;
            case 72:pluck(N_D4,0x35);break;
            case 87:bell(N_F4,0x36);break;
            case 109:round_note(N_Eb4,235,SOFT);break;
            case 111:bell(N_Eb4,0x47);break;
            case 127:pluck(N_Bb4,0x26);break;
            case 143:bell(N_G4,0x37);break;
        }
    }
}

void reunion_play(void) BANKED {
    story_play(STORY_REUNION,0,0);
    load_cards(end_patterns[0],end_patterns[1]);
    for(uint8_t page=0;page<2;++page){
        uint8_t n=end_duration[page], prior=255;
        for(uint8_t t=0;t<n;++t){
            /* Eight light levels, two fields apiece, inside the exposure. */
            uint8_t edge=t<n-1-t?t:n-1-t;
            uint8_t light=edge>>1;
            if(light>8)light=8;
            vsync();
            if(!t && page)LCDC_REG|=LCDCF_BG9C00;
            if(light!=prior){
                set_bkg_palette(0,8,end_palettes+((uint16_t)page*9+light)*32u);
                prior=light;
            }
            coda(page,t);
        }
    }
    tape_music_end();
    flags();
}
