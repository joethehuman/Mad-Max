#pragma bank 182
#include "mind.h"
#include "motion_video.h"
#include "music.h"
#include "field_cards.inc"

extern const uint8_t field_patterns[],field_plates[];
extern const uint8_t hint_patterns[],hint_plates[],board_patterns[],board_plates[];

/* Replace only the reserved 208..255 lettering tiles. The first stays
   blank for the open spaces on each card.
   The hints are two rows high. The wake panel has two extra sky rows. */
static void typeset(uint16_t offset,uint8_t card,uint8_t wake,uint8_t window_attr) NONBANKED {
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
    fill_win_rect(0,0,20,rows,window_attr);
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
    uint8_t wake=card>=STRIP_WAKE_1 && card<=STRIP_WAKE_2;
    uint8_t hint=card>=FIRST_HINT && card<FIRST_BOARD;
    uint8_t road=card==STRIP_PAUSE_1 ||
                 (card>=STRIP_RETRY_LIP && card<=STRIP_RETRY_ROCK);
    /* The ride lends palette 7 to scenery. Use the sky's bright palette
       0 and keep the letters above the board's shadow on a midair pause. */
    typeset(strips[card],card,wake,road?(BKGF_BANK1|BKGF_PRI):15);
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

#include "chapter_cards.inc"

/* Entrances are at scroll zero. While the simulation is stopped, borrow
   the idle map queue to remember the sky under the title. The actors and
   the course remain resident. Only 208..255 in bank 1 belong to type. */
enum { TITLE_W=17, TITLE_H=3 };
static uint8_t sky_count;
volatile uint8_t intro_active;
uint8_t intro_back;

void intro_stage(uint8_t track) BANKED {
    const uint8_t *card=intros[track-1];
    uint8_t width=card[1];
    uint8_t sky[TITLE_W*TITLE_H];
    sky_count=width*TITLE_H;
    for(uint8_t plane=0;plane<2;++plane){
        VBK_REG=plane;
        get_bkg_tiles(1,1,width,TITLE_H,sky);
        MapWrite *cell=mind_map_writes;
        uint8_t i=0;
        for(uint8_t y=1;y<=TITLE_H;++y){
            for(uint8_t x=1;x<=width;++x,++cell,++i){
                if(plane)cell->attr=sky[i];
                else{
                    cell->lo=y*32+x;
                    cell->hi=0x98;
                    cell->tile=sky[i];
                }
            }
        }
    }
    const uint8_t *title=card+2,*controls=title+sky_count;
    set_bkg_data(209,*card,controls+60);
    fill_bkg_rect(1,1,width,TITLE_H,15);
    fill_win_rect(0,0,20,3,15);
    VBK_REG=0;
    set_bkg_tiles(1,1,width,TITLE_H,title);
    set_win_tiles(0,0,20,3,controls);
    move_win(7,120);SHOW_WIN;
    intro_active=track;
}

uint8_t intro_wait(void) BANKED {
    uint8_t last=joypad();
    for(;;){
        vsync();
        uint8_t keys=joypad(),hit=keys&~last;
        last=keys;
        if(!(hit&(J_A|J_START|J_B))){
            if(intro_active<=3 || intro_active==5)music_tick();
            continue;
        }
        intro_back=!!(hit&J_B);
        if(!intro_back){
            mind_map_count=sky_count;
            mind_still_frame();
            HIDE_WIN;
        }
        intro_active=0;
        return !intro_back;
    }
}
