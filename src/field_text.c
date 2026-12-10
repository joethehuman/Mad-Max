#pragma bank 182
#include "mind.h"

/* Four adjacent tape-icon glyph slots are available on gameplay cards.
   font_load restores the original icons when entering the tape interface. */
#include "field_tabs.inc"
#include "control_icons.h"
void field_tag(uint8_t role) BANKED {
    static const uint8_t tab[]={251,252,253,254};
    VBK_REG=1;set_bkg_data(239,5,control_icons);set_bkg_data(244,1,control_icons+96);set_bkg_data(251,4,tabs+(uint16_t)role*64);VBK_REG=0;
    set_win_tiles(0,0,4,1,tab);
}

/* Text pointers belong to the calling scene's ROM bank. */
void field_card(uint8_t role,const char *first,const char *second) NONBANKED {
    VBK_REG=0;fill_win_rect(0,0,20,1,208);
    line(1,first);line(2,second);field_tag(role);
    if((role>=FIELD_MAX && role<=FIELD_CASE) || role==FIELD_VOICE){
        uint8_t icon=239;
        set_win_tiles(19,*second?2:1,1,1,&icon);
    }
    move_win(7,*second?120:128);SHOW_WIN;
}

void field_wait(void) BANKED {
    while(joypad() & J_A)vsync();
    do { vsync(); } while(!(joypad() & J_A));
}

/* Sample one palette at a time during HBlank. The LCD keeps scanning while
   the destination room loads behind a dark field. */
void field_fade(void) BANKED {
    uint16_t colors[32];
    for(uint8_t i=0;i<32;++i){
        BCPS_REG=2*i;
        while((STAT_REG&3)==3){}
        uint8_t lo=BCPD_REG;
        BCPS_REG=2*i+1;
        while((STAT_REG&3)==3){}
        uint16_t rgb=lo|((uint16_t)BCPD_REG<<8);
        colors[i]=(rgb&0x7bde)>>1;
    }
    vsync();set_bkg_palette(0,8,colors);vsync();
}
