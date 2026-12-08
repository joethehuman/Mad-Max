#pragma bank 148
#include "mind.h"
#include "deck.h"

uint8_t road_height(uint16_t x) BANKED { return deck_height[x-4032]; }

void road_caption(uint8_t index) BANKED {
    static const char *const lines[]={
        "RIGHT  PUSH OFF","RELEASE TO COAST","TAP A  SHORT GRATE","LEFT BRAKE / A OLLIE",
        "HOLD DOWN TO CLEAR","HAWKINS MIDDLE / 3PM","MAIN ST / THE HAWK","IRON SPAN / CREEK",
        "A  POP THE ROOT","HOLD DOWN LOW BRANCH","ROLL OVER THE HUMP","CLEAN POP / SPEED UP",
        "START  RESUME","A  QUICK RETRY","BACK ON YOUR FEET","MAX?","COAST TO THE GATE",
        "PUSH / HOLD A  ROOTS","PUSH / HOLD A  GRATE","THE WHEELS GO QUIET","VECNA / MAXINE.",
        "MISSED THE LIP","LANDED TOO SHORT","GET UNDER THE LINE","STAY TUCKED LONGER",
        "BRAKE OR POP OVER","BLOCKED / B TO CARVE","B  CARVE AROUND","ROUGH LANDING"
    };
    line(0,lines[index]);
}
