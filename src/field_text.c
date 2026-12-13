#pragma bank 182
#include "mind.h"
#include "motion_video.h"
#include "field_cards.inc"

extern const uint8_t field_patterns[],field_plates[];
extern const uint8_t hint_patterns[],hint_plates[],board_patterns[],board_plates[];

/* Replace only the reserved 208..255 lettering tiles. The first stays
   blank, including on the road where it fills the last background row.
   The hints are two rows high. The wake panel has two extra sky rows. */
static void typeset(uint16_t offset,uint8_t card,uint8_t wake) NONBANKED {
    uint8_t caller=CURRENT_BANK,rows=3;
    const uint8_t *patterns,*plate;
    if(card>=FIRST_BOARD){
        SWITCH_ROM(127);
        patterns=board_patterns;plate=board_plates;
    }else if(card>=FIRST_HINT){
        SWITCH_ROM(95);
        patterns=hint_patterns;plate=hint_plates;rows=2;
    }else{
        SWITCH_ROM(27);
        patterns=field_patterns;plate=field_plates;
    }
    plate+=offset;
    const uint8_t *src=plate+(wake?65:rows==2?41:61);
    uint16_t dest=0x8d10u;
    VBK_REG=1;
    for(uint8_t i=*plate;i;i--){
        uint16_t glyph=src[0]|((uint16_t)src[1]<<8);
        stream_tiles(patterns+glyph,dest,1);
        src+=2;dest+=16;
    }
    fill_win_rect(0,0,20,rows,15);
    if(wake){
        fill_bkg_rect(1,1,12,2,15);
        VBK_REG=0;
        set_bkg_tiles(1,1,12,2,plate+1);
        set_win_tiles(0,0,20,2,plate+25);
    }else{
        VBK_REG=0;
        set_win_tiles(0,0,20,rows,plate+1);
    }
    SWITCH_ROM(caller);
}

enum { HINT_HIDDEN, HINT_AT_HOTSPOT, HINT_LINGERING };
enum { HINT_LINGER_FRAMES=60 };
static uint8_t hint_state;
static uint16_t hint_left_at;

void field_strip(uint8_t card) BANKED {
    hint_state=HINT_HIDDEN;
    HIDE_WIN;
    uint8_t wake=card>=STRIP_WAKE_0 && card<=STRIP_WAKE_2;
    uint8_t hint=card>=FIRST_HINT && card<FIRST_BOARD;
    uint8_t road=card==STRIP_WHEELS || card==STRIP_PAUSE_1 ||
                 (card>=STRIP_RETRY_LIP && card<=STRIP_RETRY_ROCK);
    typeset(strips[card],card,wake);
    field_pending=(card>=STRIP_SAY_CALL && card<=STRIP_SAY_BOX) ||
                  (card>=STRIP_SAY_BLUR && card<=STRIP_SAY_CAVE);
    uint8_t speech=card==STRIP_SAY_CALL || card==STRIP_SAY_CURSE;
    move_win(7,(wake||hint)?128:road?123:speech?122:120);SHOW_WIN;
}

void field_hint(uint8_t card) BANKED {
    field_strip(card);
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
