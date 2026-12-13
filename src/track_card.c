#pragma bank 201
#include "campaign.h"
#include "mind.h"
#include "motion_video.h"
#include "tape.h"
#include <string.h>

typedef struct {
    uint8_t bank;
    uint16_t count;
    const uint8_t *data;
    const uint16_t *inks;
} Sleeve;

#include "track_card.inc"

/* Page changes transfer behind a dark palette with the LCD still running.
   Cursor and transport changes touch only the hidden tilemap, then flip at
   VBlank. No loaded tile is redefined under the scanner. The 3x18 pairs of row IDs
   share storage with the mutually exclusive road cache. */
#define ROWS (scene_work+72)
static uint8_t phase, last_turn, resident;
static void compose(uint8_t first, uint8_t n, const uint8_t *strips, uint8_t which) {
    n *= 2;
    memcpy(ROWS + 2*first, strips + (uint16_t)which * n, n);
}

static void transfer(uint8_t bank, const uint8_t *data, uint16_t count, uint8_t replace) NONBANKED {
    uint8_t caller=CURRENT_BANK;
    uint16_t map=LCDC_REG&LCDCF_BG9C00 ? 0x9800u : 0x9c00u;
    uint8_t *old=scene_work+(map==0x9800u?0:36);
    SWITCH_ROM(bank);
    if(replace){
        memset(scene_work,255,72);
        for(uint8_t page=0;page<2 && count;page++){
            uint16_t dest=0x8800u;
            VBK_REG=page;
            for(uint8_t part=0;part<2 && count;part++){
                uint8_t n=count>=128?128:(uint8_t)count;
                stream_tiles(data,dest,n);
                data+=(uint16_t)n<<4;dest+=2048;count-=n;
            }
        }
    } else data+=count<<4;
    for(uint8_t i=0;i!=36;i++){
        uint8_t line=ROWS[i];
        if(line==old[i])continue;
        VBK_REG=i&1;
        stream_tiles(data+((uint16_t)line<<5),map+((uint16_t)(i>>1)<<5),2);
        old[i]=line;
    }
    VBK_REG=0;
    SWITCH_ROM(caller);
}

static void main_screen(void) {
    uint8_t occupied=saves[0].occupied || saves[1].occupied;
    compose(0,5,shell_top,0);
    compose(5,3,transport,phase);
    compose(8,4,shell_base,0);
    for(uint8_t i=0;i<3;i++){
        uint8_t item=i==1 && !occupied?3:i;
        compose(12+2*i,2,main_items,2*item+(opening_cursor==i));
    }
}

static void difficulty(const uint8_t *label,const uint8_t *modes,uint8_t focus) {
    compose(12,2,label,focus?1+course_assist:0);
    compose(14,2,modes,course_assist+(focus?3:0));
}

static void slot_screen(void){
    uint8_t create=opening_page==NEW_SLOT,erase=opening_page==ERASE_SLOT;
    uint8_t action;
    compose(0,3,tape_header,erase?2:!create);
    if(erase){
        compose(3,5,erase_message,active_slot);
        compose(8,8,erase_choices,opening_cursor);
        action=4;
    }else{
        for(uint8_t i=0;i<2;i++){
            uint8_t status=saves[i].occupied?saves[i].cleared+1:0;
            compose(3+4*i,4,tape_slot,16*i+8*(opening_cursor==i)+status);
        }
        compose(11,1,tape_gap,0);
        if(create){
            difficulty(tape_label,tape_modes,opening_cursor==2);
            action=opening_cursor==2?5:saves[opening_cursor].occupied;
        }else{
            compose(12,4,tape_list,0);
            action=saves[opening_cursor].occupied?2:3;
        }
    }
    compose(16,2,tape_actions,action);
}

static void track_screen(void){
    uint8_t normal=opening_page==TRACK_LIST,dev=opening_page==DEV_TRACKS;
    uint8_t count=normal?saves[active_slot].cleared:0;
    compose(0,3,index_header,normal?2+7*active_slot+count:dev);
    for(uint8_t pair=0;pair<3;pair++){
        int8_t cleared=(int8_t)count-2*pair;
        uint8_t state=dev?4:cleared<0?0:cleared>1?3:1+cleared;
        uint8_t local=opening_cursor-2*pair;
        uint8_t focus=local<2?local+1:0;
        compose(3+3*pair,3,index_pairs,15*pair+3*state+focus);
    }
    difficulty(index_label,index_modes,opening_cursor==TRACK_COUNT);
    uint8_t action=opening_cursor==TRACK_COUNT?5:dev?4:opening_cursor>count?3:
                   opening_cursor<count?2:normal?1:0;
    compose(16,2,index_actions,action);
}

void track_card(uint8_t request) BANKED {
    const Sleeve *art;
    if(opening_page==MAIN_MENU){
        if(request==1){phase=0;last_turn=sys_time;}
        if(request==2){
            if((uint8_t)(sys_time-last_turn)<5)return;
            last_turn=sys_time;
            if(++phase==6)phase=0;
        }
        main_screen();art=&title0_art;
    }else if(opening_page==NEW_SLOT || opening_page==CONTINUE_SLOT || opening_page==ERASE_SLOT){
        slot_screen();art=&liner0_art;
    }else{
        track_screen();art=&tracks0_art;
    }
    /* Going back to a menu from play always replaces the game patterns.
       Only the keep/erase page can be opened from another tape page. */
    uint8_t replace=request==1 && (resident!=art->bank || art!=&liner0_art);
    if(replace)tape_dim_display();
    transfer(art->bank,art->data,art->count,replace);
    vsync();
    LCDC_REG^=LCDCF_BG9C00;
    if(replace){set_bkg_palette(0,8,art->inks);SHOW_BKG;}
    resident=art->bank;
}
