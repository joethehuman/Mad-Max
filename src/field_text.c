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

enum { HINT_HIDDEN, HINT_AT_HOTSPOT, HINT_LINGERING };
enum { HINT_LINGER_FRAMES=60 };
static uint8_t hint_state;
static uint16_t hint_left_at;

/* Text pointers belong to the calling scene's ROM bank. */
void field_card(uint8_t role,const char *first,const char *second) NONBANKED {
    hint_state=HINT_HIDDEN;
    VBK_REG=0;fill_win_rect(0,0,20,1,208);
    line(1,first);line(2,second);field_tag(role);
    move_win(7,*second?120:128);SHOW_WIN;
}

void field_hint(uint8_t role,const char *text) NONBANKED {
    field_card(role,text,"");
    hint_state=HINT_AT_HOTSPOT;
}

/* Repeatable object hints can linger after leaving an interactable. */
void field_linger_hint(void) BANKED {
    if(hint_state==HINT_AT_HOTSPOT){
        hint_left_at=sys_time;
        hint_state=HINT_LINGERING;
    }else if(hint_state==HINT_LINGERING && (uint16_t)(sys_time-hint_left_at)>=HINT_LINGER_FRAMES){
        HIDE_WIN;
        hint_state=HINT_HIDDEN;
    }
}

uint8_t field_pending;

void field_prompt(uint8_t role,const char *first,const char *second) NONBANKED {
    uint8_t icon=239;
    field_card(role,first,second);
    /* Keep the A beside the tab so a full line of dialogue and the hearts both fit. */
    set_win_tiles(5,0,1,1,&icon);
    field_pending=1;
}

void field_dismiss(void) NONBANKED {
    HIDE_WIN;
    hint_state=HINT_HIDDEN;
    field_pending=0;
}

uint8_t field_acknowledge(void) BANKED {
    uint8_t keys;
    while(joypad() & J_A)vsync();
    do { vsync(); keys=joypad(); } while(!(keys & J_A));
    return keys;
}

uint8_t field_wait(void) BANKED {
    uint8_t keys=field_acknowledge();
    field_dismiss();
    return keys;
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
