#pragma bank 148
#include "mind.h"
#include "deck.h"
#include "campaign.h"

uint8_t road_height(uint16_t x) BANKED { return deck_height[x-4032]; }

void road_caption(uint8_t index) BANKED {
    static const char *const lines[]={
        "RIGHT  PUSH OFF","RELEASE TO COAST","TAP A  SHORT GRATE","LEFT BRAKE / A OLLIE",
        "HOLD DOWN TO CLEAR","HAWKINS MIDDLE / 3PM","MAIN ST / THE HAWK","IRON SPAN / CREEK",
        "A  POP THE ROOT","HOLD DOWN LOW BRANCH","ROLL OVER THE HUMP","CLEAN POP / SPEED UP",
        "START  RESUME","A  QUICK RETRY","BACK ON YOUR FEET","MAX?","ONE STOP FOR BILLY.",
        "PUSH / HOLD A  ROOTS","PUSH / HOLD A  GRATE","THE WHEELS GO QUIET","VECNA / MAXINE.",
        "MISSED THE LIP","LANDED TOO SHORT","GET UNDER THE LINE","STAY TUCKED LONGER",
        "BRAKE OR POP OVER","BLOCKED / B TO CARVE","B  CARVE AROUND","ROUGH LANDING"
    };
    line(0,lines[index]);
}

void road_end_captions(uint8_t mode) BANKED {
    // A caption in the left corner leaves the cemetery sky visible on the right.
    static const char captions[4][13]={" CHAPTER 2  "," MAX'S MIND ","  TRACK 01  ","  COMPLETE  "};
    uint8_t row[12];
    VBK_REG=1;fill_bkg_rect(1,1,12,2,15);VBK_REG=0;
    for(uint8_t y=0;y<2;y++){
        for(uint8_t x=0;x<sizeof(row);x++)row[x]=font_id(captions[(mode?2:0)+y][x]);
        set_bkg_tiles(1,1+y,12,1,row);
    }
    if(mode){
        line(0,mode==2?"A / B  RETURN TITLE":"A / B  TRACK LIST");
        line(1,"START  ALSO RETURNS");
    }else {line(0,"START  INTO THE MIND");line(1,"B  TRACK LIST");}
}
