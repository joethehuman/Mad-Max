#pragma bank 148
#include "mind.h"
#include "deck.h"
#include "campaign.h"

#include "ride_dusk.inc"
#include "ride_bird.inc"

static uint16_t bird_origin;
static uint8_t flight_tick;
static uint8_t in_flight;

void road_light(uint8_t stage) BANKED {
    set_bkg_palette(0,8,ride_dusk+(uint16_t)stage*32);
}

void road_birds_init(void) BANKED {
    VBK_REG=0;
    set_sprite_data(68,sizeof(swallow_tiles)/16,swallow_tiles);
    in_flight=0;
    bird_origin=0;
}

static uint16_t bird_x(void) {
    return bird_origin+27-(flight_tick>>1);
}

static uint8_t bird_top(void) {
    uint16_t x=bird_x();
    uint8_t rise=x>=4032 && x<=5968?deck_height[x-4032]:0;
    uint8_t above=flight_tick<40?(40-flight_tick)/2:
                  flight_tick>94?(flight_tick-94)/3:0;
    return 120-rise-41-above;
}

/* Trigger once, then let the swallow fly independently even if Max stops. */
uint8_t road_bird_step(uint16_t encounter,uint16_t rider,uint8_t feet,uint8_t tucked) BANKED {
    if(encounter && encounter!=bird_origin && rider+84>=encounter){
        bird_origin=encounter;flight_tick=0;in_flight=1;
    }else if(in_flight && ++flight_tick==250)in_flight=0;
    if(!in_flight)return 0;
    int16_t dx=(int16_t)bird_x()-(int16_t)rider;
    if(dx < -8 || dx > 8)return 0;
    uint8_t breast=bird_top()+10;
    return breast >= feet-(tucked?28:33) && breast-4 <= feet;
}

void road_bird_draw(uint16_t camera_x) BANKED {
    int16_t x=(int16_t)bird_x()-(int16_t)camera_x;
    uint8_t active=in_flight && x>-20 && x<165;
    uint8_t top=0,frame=0;
    if(active){
        top=bird_top();
        static const uint8_t wing[]={0,1,2,1};
        frame=wing[(flight_tick>>3)&3];
    }
    for(uint8_t i=0;i<6;i++){
        int16_t left=x-8+(i%3)*8;
        OAM_item_t *o=&shadow_OAM[34+i];
        o->y=active && left>-8 && left<160?top+16+(i/3)*8:0;
        o->x=(uint8_t)(left+8);o->tile=68+frame*6+i;o->prop=3;
    }
}

uint8_t road_height(uint16_t x) BANKED { return deck_height[x-4032]; }

void road_caption(uint8_t index) BANKED {
    static const char *const lines[]={
        "RIGHT  PUSH OFF","RELEASE TO COAST","A  OLLIE THE GAP","LEFT BRAKE / A OLLIE",
        "","HAWKINS MIDDLE / 3PM","MAIN ST / THE HAWK","IRON SPAN / CREEK",
        "A  OLLIE THE ROCKS","BIRD / DOWN TO TUCK","GRAVEL / POP OR ROLL","CLEAN POP / SPEED UP",
        "START  RESUME","A  QUICK RETRY","BACK ON YOUR FEET","MAX?","BILLY'S CEMETERY",
        "A  JUMP THE CONES","HOLD A  LONG OLLIE","THE WHEELS GO QUIET","VECNA / MAXINE.",
        "MISSED THE LIP","LANDED TOO SHORT","DUCK THE BIRD","JUMP THE OBSTACLE",
        "WHEELS RATTLED"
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
