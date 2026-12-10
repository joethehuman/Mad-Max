#pragma bank 201
#include "campaign.h"
#include "track_card.inc"

/* The shared atlas covers the paper area. The footer keeps its native button
   and type tiles in bank one at 200 and 208 respectively. */
static uint8_t shown[17];
static void strip(uint8_t top,uint8_t height,const uint8_t *lines){
    for(uint8_t i=0;i<height;++i){
        uint8_t row=lines[i];
        if(shown[top+i]==row)continue;
        shown[top+i]=row;
        uint16_t start=(uint16_t)row*20;
        VBK_REG=1;set_bkg_tiles(0,top+i,20,1,card_attrs+start);
        VBK_REG=0;set_bkg_tiles(0,top+i,20,1,card_rows+start);
    }
}
void track_card(uint8_t fresh) BANKED {
    uint8_t normal=opening_page==TRACK_LIST;
    uint8_t count=normal?saves[active_slot].cleared:0;
    if(fresh){
        static const uint16_t paper[]={RGB(31,28,22),RGB(27,23,17),RGB(13,14,14),RGB(4,5,7)};
        set_bkg_palette(4,1,paper);
        VBK_REG=0;set_bkg_data(0,128,card_tiles);set_bkg_data(128,128,card_tiles+2048);
        VBK_REG=1;set_bkg_data(0,128,card_tiles+4096);
        set_bkg_data(128,CARD_TILES-384,card_tiles+6144);VBK_REG=0;
        for(uint8_t y=0;y<17;++y)shown[y]=255;
    }
    strip(0,3,card_headers+3*(3*count+(normal?active_slot+1:0)));
    for(uint8_t pair=0;pair<3;++pair){
        int8_t cleared=(int8_t)count-2*pair;
        uint8_t status=opening_page==DEV_TRACKS?4:cleared<0?0:cleared>1?3:1+cleared;
        uint8_t focus=opening_cursor/2==pair?1+(opening_cursor&1):0;
        strip(3+3*pair,3,card_pairs+3*(pair*15+status*3+focus));
    }
    strip(12,5,card_modes+5*((opening_cursor==TRACK_COUNT?3:0)+course_assist));
}
