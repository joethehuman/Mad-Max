#pragma bank 148
#include "skate.h"
#include "deck.h"
#include "campaign.h"
#include "motion_video.h"
#include <string.h>

#include "ride_dusk.inc"
#include "ride_bird.inc"

static uint16_t bird_origin;
static uint8_t flight_tick;
static uint8_t in_flight,drawn;

void road_light(uint8_t stage) BANKED {
    const uint16_t *colors=ride_dusk+(uint16_t)stage*32;
    if(LCDC_REG&LCDCF_ON){
        memcpy(ROAD_INKS,colors,64);
        road_fade=1;
    }else set_bkg_palette(0,8,colors);
}

void road_birds_init(void) BANKED {
    VBK_REG=0;
    set_sprite_data(68,sizeof(swallow_tiles)/16,swallow_tiles);
    drawn=in_flight=0;
    bird_origin=0;
}

static uint16_t bird_x(void) {
    return bird_origin+22-flight_tick/3;
}

static uint8_t bird_top(void) {
    uint16_t x=bird_x();
    uint8_t rise=x>=4032 && x<=5968?deck_height[x-4032]:0;
    /* A shallow glide through the lane. The arc and wingbeats depend
       only on the bird's own clock, even if Max brakes or jumps. */
    uint8_t above=flight_tick<40?(40-flight_tick)/8:
                  flight_tick>94?(flight_tick-94)/4:0;
    return 120-rise-45-above;
}

/* Trigger once, then let the swallow fly independently even if Max stops. */
uint8_t road_bird_step(uint16_t encounter,uint16_t rider,uint8_t feet,uint8_t tucked) BANKED {
    if(encounter && encounter!=bird_origin && rider+98>=encounter){
        bird_origin=encounter;flight_tick=0;in_flight=1;
    }else if(in_flight && ++flight_tick==250)in_flight=0;
    if(!in_flight)return BIRD_AWAY;
    int16_t dx=(int16_t)bird_x()-(int16_t)rider;
    /* A successful duck finishes under the trailing wing. A new A
       press still cancels the tuck before the next collision test. */
    if(tucked && dx>=-18 && dx<=8)return BIRD_PASSING;
    if(flight_tick==22 && dx>24 && dx<100)return BIRD_SWEEP;
    if(dx < -8 || dx > 4)return BIRD_AWAY;
    /* The lowest belly pixel is at (+1,+14). Bring it over the
       upright forehead before committing a strike. */
    uint8_t breast=bird_top()+14;
    if(breast >= feet-31 && breast-4 <= feet)return BIRD_HIT;
    return BIRD_AWAY;
}

void road_bird_draw(uint16_t camera_x) BANKED {
    if(!in_flight && !drawn)return;
    int16_t x=(int16_t)bird_x()-(int16_t)camera_x;
    /* On a miss the swallow skims the hair, then flies up and away
       instead of hanging in midair over the retry screen. */
    uint8_t escape=chapter_state==CRASH && timer>2?timer-2:0;
    x-=3*escape;
    if(!in_flight || x<=-16 || x>=168){
        if(drawn){
            for(uint8_t i=34;i<40;++i)shadow_OAM[i].y=0;
            drawn=0;
        }
        return;
    }
    drawn=1;
    static const uint8_t wing[]={68,74,80,74};
    uint8_t tile=wing[((flight_tick+escape*2)>>3)&3];
    uint8_t y=bird_top()+16;
    if(chapter_state==CRASH)y+=1-escape;
    for(OAM_item_t *o=&shadow_OAM[34];o<&shadow_OAM[37];++o,++tile,x+=8){
        uint8_t visible=x>0 && x<168;
        o[0].x=o[3].x=x;
        o[0].y=visible?y:0;
        o[3].y=visible?y+8:0;
        o[0].tile=tile;o[3].tile=tile+3;
        o[0].prop=o[3].prop=3;
    }
}

uint8_t road_height(uint16_t x) BANKED { return deck_height[x-4032]; }

/* Use the space to the right of the four-tile tab. At y=128 the
   wheels, gravel and the road surface all remain in view. */
static void road_card(uint8_t role,const char *top,const char *bottom){
    line(0,top);line(1,bottom);
    field_tag(role);
    move_win(7,128);SHOW_WIN;
}
void road_caption(uint8_t index) BANKED {
    static const char *const trouble[]={"     JUMP EARLIER","     HOLD a LONGER","     DUCK UNDER BIRD","     JUMP OVER IT"};
    if(index==0)road_card(FIELD_ACTION,"     r PUSH  l BRAKE","a JUMP  b/d DUCK");
    else if(index==12)road_card(FIELD_PAUSE,"     s RESUME","b BACK TO TITLE");
    else if(index==15)field_prompt(FIELD_VOICE,"MAX?","");
    else if(index==20)field_prompt(FIELD_VECNA,"MAXINE.","");
    else if(index>=21)road_card(FIELD_RETRY,trouble[index-21],"a RETRY  b TITLE");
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
    if(mode)field_card(FIELD_ACTION,mode==2?"a/b BACK TO TITLE":"a/b TRACK LIST","");
    else field_card(FIELD_ACTION,"a NEXT CHAPTER","b TRACK LIST");
}
