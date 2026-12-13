#pragma bank 182
#include "mind.h"
#include "motion_video.h"
#include "field_cards.inc"

extern const uint8_t field_patterns[],field_plates[];
uint8_t field_typeset;

/* Replace only the reserved 208..255 lettering tiles. The first stays
   blank, including on the road where it fills the last background row.
   The live readouts reclaim these tiles through font_load. */
static void typeset(uint16_t offset, uint8_t wake) NONBANKED {
    uint8_t caller=CURRENT_BANK;
    SWITCH_ROM(27);
    const uint8_t *plate=field_plates+offset;
    const uint8_t *src=plate+(wake?65:61);
    uint16_t dest=0x8d10u;
    VBK_REG=1;
    for(uint8_t i=*plate;i;i--){
        uint16_t glyph=src[0]|((uint16_t)src[1]<<8);
        stream_tiles(field_patterns+glyph,dest,1);
        src+=2;dest+=16;
    }
    fill_win_rect(0,0,20,3,15);
    if(wake){
        fill_bkg_rect(1,1,12,2,15);
        VBK_REG=0;
        set_bkg_tiles(1,1,12,2,plate+1);
        set_win_tiles(0,0,20,2,plate+25);
    }else{
        VBK_REG=0;
        set_win_tiles(0,0,20,3,plate+1);
    }
    SWITCH_ROM(caller);
}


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

void field_strip(uint8_t card) BANKED {
    hint_state=HINT_HIDDEN;
    HIDE_WIN;
    uint8_t wake=card>=STRIP_WAKE_0;
    uint8_t road=card==STRIP_WHEELS || card==STRIP_PAUSE_1 ||
                 (card>=STRIP_RETRY_LIP && card<=STRIP_RETRY_ROCK);
    typeset(strips[card],wake);
    field_typeset=1;
    field_pending=card>=STRIP_SAY_CALL && card<=STRIP_SAY_BOX;
    move_win(7,wake?128:road?123:120);SHOW_WIN;
}

/* Text pointers belong to the calling scene's ROM bank. */
void field_card(uint8_t role,const char *first,const char *second) NONBANKED {
    hint_state=HINT_HIDDEN;
    if(field_typeset)font_load();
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
