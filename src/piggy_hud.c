#pragma bank 144
#include "piggy.h"
#include "mind.h"
#include "pig_hud_ids.h"
#include "pig_vitals.h"

/* The hall's OBJ set ends at 195. The signed background addresses above
   it in bank 0 hold the heading, meter and a single row of transport keys.
   Bank 1 keeps the waffle patterns just below the shared cards. */
enum { GOLD=7, RED=1 };

void pig_hud_load(void) BANKED {
    uint8_t gym=pig_room==BALLROOM;
    VBK_REG=1;
    set_bkg_data(WAFFLES,16,waffles);
    VBK_REG=0;
    set_bkg_data(LABEL,28,headings+(gym?3:pig_room)*448u);
    set_sprite_data(GUARD_ARC,FX_COUNT,guard_fx);
    if(gym)set_bkg_data(METER,12,bindings);
}

/* The window is on the 9C00 map. During play only changed quarters and
   groups are queued, so the hit pose and the new meter share one VBlank. */
static void cell(uint8_t x,uint8_t y,uint8_t id,uint8_t attr){
    /* When extending the window, fill its hidden third row directly.
       The two visible rows leave room for an 18-cell scrolling column.
       Only a pause during the stationary tutorial redraws all 60 cells. */
    if(y==2 && WY_REG==128){
        VBK_REG=1;set_win_tile_xy(x,y,attr);
        VBK_REG=0;set_win_tile_xy(x,y,id);
        return;
    }
    MapWrite *w=mind_map_writes+mind_map_count++;
    w->lo=(y<<5)+x;w->hi=0x9c;w->tile=id;w->attr=attr;
}

static uint8_t portion(uint8_t hp,uint8_t offset){
    if(hp<=offset)return 0;
    hp-=offset;
    return hp>3?3:hp;
}

static void layout(uint8_t row){
    if(pig_strip==STRIP_SCHOOL){
        uint8_t right[18];
        field_strip(STRIP_SCHOOL);
        get_win_tiles(9,0,6,3,right);
        set_win_tiles(7,0,6,3,right);
        fill_win_rect(13,0,7,3,208);
    }else{
        for(uint8_t x=0;x<14;++x){
            cell(x,row,LABEL+x,GOLD);
            if(pig_room!=BALLROOM || x>=9)cell(x,row+1,LABEL+14+x,GOLD);
        }
        if(row){
            set_bkg_data(KEYS,20,prompts+(pig_strip==STRIP_PAUSE_3?0:320));
            for(uint8_t x=0;x<20;++x)cell(x,0,KEYS+x,GOLD);
        }
    }
}

void pig_hud_draw(uint8_t old_health,uint8_t old_boss) BANKED {
    uint8_t row=pig_strip!=PIG_NO_STRIP;
    if(pig_dirty)layout(row);
    for(uint8_t n=0;n<3;++n){
        uint8_t hp=portion(pig_health,3*n);
        if(pig_dirty || hp!=portion(old_health,3*n)){
            uint8_t id=WAFFLES+4*hp;
            uint8_t x=14+2*n;
            cell(x,row,id,S_BANK|GOLD);
            cell(x+1,row,id+1,S_BANK|GOLD);
            cell(x,row+1,id+2,S_BANK|GOLD);
            cell(x+1,row+1,id+3,S_BANK|GOLD);
        }
        if(pig_room==BALLROOM){
            hp=portion(pig_boss_hp,3*n);
            if(pig_dirty || hp!=portion(old_boss,3*n)){
                uint8_t id=METER+3*hp;
                for(uint8_t i=0;i<3;++i)cell(3*n+i,row+1,id+i,RED);
            }
        }
    }
}
