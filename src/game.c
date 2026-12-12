#include "story_film.h"
#include "mind.h"
#include "campaign.h"
#include "piggy.h"
#include "first_run.h"
#include "vecna.h"
#include "cave.h"
#include "tape.h"
#include "reunion.h"
#include "skate.h"
#include "motion_video.h"
void road_bird_draw(uint16_t camera_x) BANKED;
void road_caption(uint8_t index) BANKED;
void road_end_captions(uint8_t mode) BANKED;
#include <string.h>

void audio_init(void); void silence(void); void music(uint8_t area);
void grit(uint8_t reg,uint8_t level); void chime(uint8_t n);
volatile uint8_t chapter_state,shown_pose,shown_x,shown_y;
uint16_t timer;
static uint8_t last,ride_replay,previous_count;
static uint8_t loaded=255,slot;
static volatile uint8_t cam_latch,pending;
uint8_t font_id(char c){const char *p=glyphs;while(*p && *p!=c)++p;return *p?208+(uint8_t)(p-glyphs):208;}
void line(uint8_t y,const char *s){
    uint8_t row[20], attrs[20];
    for(uint8_t i=0;i<20;i++){
        char c=*s ? *s++ : ' ';
        attrs[i]=15;
        switch(c){
        case 'a': row[i]=239;break; case 'b': row[i]=240;break;
        case 's': row[i]=241;break; case 't': row[i]=242;break;
        case 'r': attrs[i]|=S_FLIPX; /* fall through */
        case 'l': row[i]=243;break;
        case 'd': attrs[i]|=S_FLIPY; /* fall through */
        case 'u': row[i]=244;break;
        default: row[i]=font_id(c);break;
        }
    }
    VBK_REG=1;set_win_tiles(0,y,20,1,attrs);
    VBK_REG=0;set_win_tiles(0,y,20,1,row);
}
void font_load(void){
    VBK_REG=1;set_bkg_data(208,strlen(glyphs),font);
    fill_win_rect(0,0,20,5,15);VBK_REG=0;
}
void flags(void){LCDC_REG=(LCDC_REG & ~(LCDCF_BG8000|LCDCF_BG9C00))|LCDCF_WIN9C00;SCX_REG=SCY_REG=0;}
void blanks(void){
    HIDE_SPRITES;HIDE_WIN;DISABLE_OAM_DMA;pending=0;
    for(uint8_t i=0;i<40;i++)shadow_OAM[i].y=0;
    loaded=255;previous_count=0;
}
MapWrite mind_map_writes[PATCH_LIMIT];
volatile uint8_t mind_map_count;
volatile uint8_t mind_map_peak,mind_vblank_overrun;
volatile uint16_t mind_display_mask;
/* All patterns are already resident. Even the largest verified batch of
   60 map cells fits one CGB double-speed VBlank, including the OAM DMA.
   The interrupt owns VBK until all tile/palette pairs are committed. */
static void commit_map(void) NAKED {
    __asm
        ld a, (_mind_map_count)
        ld b, a
        ld hl, #_mind_map_writes
    map_cell_loop$:
        ld a, (hl+)
        ld e, a
        ld a, (hl+)
        ld d, a
        xor a
        ldh (#0x4f), a
        ld a, (hl+)
        ld (de), a
        ld a, #1
        ldh (#0x4f), a
        ld a, (hl+)
        ld (de), a
        dec b
        jr nz, map_cell_loop$
        xor a
        ldh (#0x4f), a
        ld (_mind_map_count), a
        ret
    __endasm;
}
/* Gameplay alone owns the input latch. Waiting for a fresh action after a
   menu or a failure never replays an earlier thumb press. */
static volatile uint8_t sampling,pad_held,pad_edges;
uint8_t action_hit,action_fields;
static uint8_t last_sample;
void action_start(void){
    __critical {
        pad_held=joypad();
        pad_edges=0;
        sampling=1;
        last_sample=(uint8_t)sys_time;
    }
}
void action_end(void){sampling=0;}
uint8_t action_read(void){
    uint8_t keys;
    __critical {
        /* Count displayed fields, with no catch-up across pause or retry.
           Some entries consume the first sample in this very VBlank. */
        uint8_t now=(uint8_t)sys_time;
        action_fields=now-last_sample;
        if(!action_fields)action_fields=1;
        last_sample=now;
        keys=pad_held;
        action_hit=pad_edges;
        pad_edges=0;
    }
    return keys;
}
volatile uint8_t road_fade;
static void commit_camera(void){
    if(sampling){
        uint8_t keys=joypad();
        pad_edges|=keys&~pad_held;
        pad_held=keys;
    }
    if(!pending)return;
    if(storm_count)storm_commit();
    if(road_fade){
        set_bkg_palette(0,8,(const uint16_t *)ROAD_INKS);
        road_fade=0;
    }
    if(mind_map_count){
        if(mind_map_count>mind_map_peak)mind_map_peak=mind_map_count;
        commit_map();
        if(LY_REG<144)mind_vblank_overrun=1;
    }
    mind_display_mask=mind_mask;SCX_REG=cam_latch;pending=0;
}
void mind_still_frame(void){cam_latch=0;pending=1;vsync();}
void commit_actor_frame(uint8_t scroll){
    __critical {cam_latch=scroll;pending=1;ENABLE_OAM_DMA;}
    vsync();
}
uint8_t pavement(void){
    if(world_x<4032 || world_x>5968)return 120;
    return 120-road_height(world_x);
}
/* During the chase and ride, walk the OAM page in register pairs. All
   tile data is already in the inactive slot. Keep the original drawing
   path (and timings) for the cutscenes and the other three chapters. */
static uint8_t action_x,action_y;
static void action_parts(const uint8_t *parts,uint16_t count_slot) NAKED {
    parts;count_slot;
    __asm
        ; DE source, B count, C first tile. Each input triplet is x,y,attr.
        ld h,d
        ld l,e
        ld de,#_shadow_OAM
        ld a,(_mind_face)
        or a
        jr nz,left_parts$
    right_parts$:
        ld a,(_action_x)
        add (hl)
        inc hl
        inc e
        ld (de),a
        dec e
        ld a,(_action_y)
        add (hl)
        inc hl
        ld (de),a
        inc e
        inc e
        ld a,c
        inc c
        ld (de),a
        inc e
        ld a,(hl+)
        ld (de),a
        inc e
        dec b
        jr nz,right_parts$
        ret
    left_parts$:
        ld a,(_action_x)
        sub (hl)
        inc hl
        inc e
        ld (de),a
        dec e
        ld a,(_action_y)
        add (hl)
        inc hl
        ld (de),a
        inc e
        inc e
        ld a,c
        inc c
        ld (de),a
        inc e
        ld a,(hl+)
        or #0x20
        ld (de),a
        inc e
        dec b
        jr nz,left_parts$
        ret
    __endasm;
}
void draw_max(uint8_t pose,uint8_t x,uint8_t y,uint8_t scroll){
    uint8_t caller_bank=CURRENT_BANK;
    const Pose *f=&poses[pose];const uint8_t *q=f->part;
    DISABLE_OAM_DMA;
    SWITCH_ROM(f->bank);
    if(loaded!=pose){
        slot^=32;
        VBK_REG=0;
        if(sampling)stream_tiles(f->tile,0x8000u+((uint16_t)slot<<4),f->count);
        else set_sprite_data(slot,f->count,f->tile);
        loaded=pose;
    }
    uint8_t i=0;
    if(sampling){
        i=f->count;
        action_x=mind_face?x+f->ax:x+8-f->ax;
        action_y=y+16-f->ay;
        action_parts(q,((uint16_t)i<<8)|slot);
    }else for(;i<f->count;i++,q+=3){
        shadow_OAM[i].x=mind_face?x+8+f->ax-q[0]-8:x+8+q[0]-f->ax;shadow_OAM[i].y=y+16+q[1]-f->ay;
        shadow_OAM[i].tile=slot+i;shadow_OAM[i].prop=q[2]|(mind_face?S_FLIPX:0);
    }
    if((chapter_state==RIDE || chapter_state==CRASH) && air && z){
        // Two dithered ground-contact tiles stay beneath the board during a jump.
        uint8_t ground=pavement()+17;
        for(uint8_t side=0;side<2;side++,i++){
            shadow_OAM[i].x=x+side*8;shadow_OAM[i].y=ground;
            shadow_OAM[i].tile=(z>18?66:64)+side;shadow_OAM[i].prop=3;
        }
    }
    uint8_t total=i;
    for(;i<previous_count;i++)shadow_OAM[i].y=0;
    previous_count=total;
    commit_actor_frame(scroll);
    shown_pose=pose;shown_x=x;shown_y=y;SWITCH_ROM(caller_bank);
}
static const uint8_t *paint_shot(const Shot *s){
    SWITCH_ROM(s->bank);
    const uint8_t *p=s->data;
    for(uint8_t b=0;b<2;b++){
        VBK_REG=b;
        for(;;){
            uint16_t addr=p[0]|((uint16_t)p[1]<<8);p+=2;
            if(!addr)break;
            uint8_t len=*p++;set_data((uint8_t *)addr,p,len);p+=len;
        }
    }
    VBK_REG=0;
    return p;
}
// Enter during VBlank. Black covers the VRAM upload, then the whole still opens together.
static const uint16_t black[32]={0};
static void wake_plate(const Shot *s,const uint16_t *colors){
    HIDE_SPRITES;set_bkg_palette(0,8,black);
    blanks();flags();paint_shot(s);
    /* HW OAM still belongs to the raster film. Upload the first complete
       wake pose and transfer its shadow at VBlank before enabling OBJ. */
    set_sprite_palette(0,8,pal);draw_max(41,84,128,0);
    set_bkg_palette(0,8,colors);SHOW_BKG;SHOW_SPRITES;
}
extern const uint16_t witness_inks[];
uint8_t scene_work[1538];
#define aligned_space scene_work
#define film_row(n) (scene_work+768+385u*(n))
static uint8_t *scan;
static volatile uint8_t film_active,film_next;
static const uint8_t register_index[]={2*8,3*8,7*8,1*8,2*8};
// Each row job is armed on LY==LYC. Decode the next job in mode 2/3;
// keep the four OAM or eight palette writes together at the front of HBlank.
// A C loop here can spill the pointer arithmetic *between* OAM writes.
static void film_line(void) NAKED {
    __asm
        ld a,(_scan)
        ld l,a
        ld a,(_scan+1)
        ld h,a
        inc hl
        ld a,(hl+)
        ld b,a
        ld d,h
        ld e,l
        inc hl
        inc hl
        inc hl
        inc hl
        ld a,(hl)
        ldh (_LYC_REG),a
        ld a,l
        ld (_scan),a
        ld a,h
        ld (_scan+1),a
        ld a,b
        cp #40
        jr nc,film_ink$
        add a,a
        add a,a
        ld c,a
        ld b,#0xfe
        ld h,d
        ld l,e
    film_wait_oam$:
        ldh a,(_STAT_REG)
        and #3
        jr nz,film_wait_oam$
        ld a,(hl+)
        ld (bc),a
        inc c
        ld a,(hl+)
        ld (bc),a
        inc c
        ld a,(hl+)
        ld (bc),a
        inc c
        ld a,(hl)
        ld (bc),a
        ret
    film_ink$:
        sub #40
        ld e,a
        ld d,#0
        ld hl,#_register_index
        add hl,de
        cp #3
        ld c,#0x68
        jr c,film_bg$
        ld c,#0x6a
    film_bg$:
        ld a,(hl)
        or #0x80
        ldh (c),a
        inc c
        ld a,e
        add a,a
        add a,a
        add a,a
        ld e,a
        ld hl,#_witness_inks
        add hl,de
    film_wait_ink$:
        ldh a,(_STAT_REG)
        and #3
        jr nz,film_wait_ink$
        ld a,(hl+)
        ldh (c),a
        ld a,(hl+)
        ldh (c),a
        ld a,(hl+)
        ldh (c),a
        ld a,(hl+)
        ldh (c),a
        ld a,(hl+)
        ldh (c),a
        ld a,(hl+)
        ldh (c),a
        ld a,(hl+)
        ldh (c),a
        ld a,(hl)
        ldh (c),a
        ret
    __endasm;
}
static void film_vblank(void){
    if(film_next==254){
        film_active=film_next=255;LYC_REG=255;HIDE_SPRITES;
        set_bkg_palette(0,8,black);return;
    }
    if(film_next!=255){if(film_active==255)set_bkg_palette(0,7,rise_pal);film_active=film_next;film_next=255;}
    if(film_active==255)return;
    set_bkg_palette(2,2,rise_pal+8);
    set_bkg_palette(7,1,rise_accents+4u*film_active);
    set_sprite_palette(1,2,rise_objects+4);
    scan=film_row(film_active&1u);LYC_REG=*scan;
    if(film_active&1u)LCDC_REG|=LCDCF_BG9C00;else LCDC_REG&=~LCDCF_BG9C00;
    SHOW_BKG;SHOW_SPRITES;
}
static void cemetery_film(void){
    uint8_t displayed_at=(uint8_t)sys_time;
    uint8_t *oam=(uint8_t *)(((uint16_t)aligned_space+255u)&0xff00u);
    uint8_t old_stat=STAT_REG,old_lyc=LYC_REG,old_ie=IE_REG;
    blanks();flags();SPRITES_8x8;
    set_bkg_palette(0,8,black);set_sprite_palette(0,8,rise_objects);
    film_active=film_next=255;
    __critical{
        LYC_REG=255;STAT_REG=STATF_LYC;IF_REG&=~LCD_IFLAG;
        add_LCD(film_line);add_VBL(film_vblank);IE_REG|=LCD_IFLAG;
    }
    for(uint8_t i=0;i<rise_count;++i){
        const uint8_t *p=paint_shot(&rise_shots[i]);
        uint8_t page=i&1u;
        uint8_t *initial=oam+(page?256:0);
        uint8_t count=*p++;
        memcpy(initial,p,4u*count);memset(initial+4u*count,0,4u*(40-count));p+=4u*count;
        uint16_t len=6u*(*p++);
        memcpy(film_row(page),p,len);film_row(page)[len]=255;
        if(i){
            uint8_t hold=rise_shots[i-1].ticks-1;
            while((uint8_t)(sys_time-displayed_at)<hold)vsync();
        }
        __critical{SET_SHADOW_OAM_ADDRESS(initial);film_next=i;}
        vsync();displayed_at=(uint8_t)sys_time;
        // The layered film ends with the bright fork, afterimage, and unlit
        // apex. Trigger the thunder/chime on the fork's display, not its upload.
        if(i+3u==rise_count){grit(0x64,0x93);chime(1);}
    }
    for(uint8_t held=0;held<rise_shots[rise_count-1].ticks;++held){
        if(held+1u==rise_shots[rise_count-1].ticks)film_next=254;
        vsync();
    }
    __critical{
        LYC_REG=255;remove_LCD(film_line);remove_VBL(film_vblank);
        IE_REG=old_ie;STAT_REG=old_stat;LYC_REG=old_lyc;DISABLE_OAM_DMA;
    }
    wake_plate(other_shots,other_pal);chapter_state=WAKE;timer=0;
    set_bkg_palette(7,1,tape_font_colors);font_load();silence();
}
/* The caller supplies a palette for a cold load. A live transition leaves
   the card black while the caller draws its text, then reveals it together. */
void opening_background(const Shot *shot, const uint16_t *colors) {
    uint8_t caller = CURRENT_BANK;
    if (colors) {
        DISPLAY_OFF;
    } else {
        vsync();
        set_bkg_palette(0,8,black);
    }
    blanks(); flags(); paint_shot(shot);
    if (colors) set_bkg_palette(0,8,colors);
    font_load(); SHOW_BKG;
    SWITCH_ROM(caller);
}
void road_column(uint16_t col){
    uint8_t caller=CURRENT_BANK;
    // Twenty-four independently replaceable columns. Only offscreen slots are streamed.
    uint8_t bank=col/48,cache=col%24,base=(cache%12)*17;
    uint8_t ids[17],attr[17],vb=cache>=12;
    SWITCH_ROM(bank<17 ? 6+bank : 162+(bank-17));
    const RoadBlock *block = road_banks[bank];
    const uint16_t *offsets = block->offsets + (col % 48) * 17u;
    /* The inactive cinema buffer is disjoint from the display page. */
    uint8_t *patterns=(uint8_t *)(((uint16_t)aligned_space+15u)&0xfff0u);
    pattern_base=block->cells;
    gather_tiles(offsets,patterns,17);
    for (uint8_t i=0; i<17; ++i) {
        const uint8_t *cell = block->cells + *offsets++;
        ids[i]=base+i;
        attr[i]=cell[16] | (vb<<3);
    }
    VBK_REG=vb;
    /* BG patterns use signed tile IDs, wrapping from $97ff to $8800. */
    if(base<=111 || base>=128)
        stream_tiles(patterns,(base<128?0x9000u:0x8000u)+((uint16_t)base<<4),17);
    else{
        uint8_t split=128-base;
        stream_tiles(patterns,0x9000u+((uint16_t)base<<4),split);
        stream_tiles(patterns+((uint16_t)split<<4),0x8800u,17-split);
    }
    VBK_REG=1;set_bkg_tiles(col&31,0,1,17,attr);VBK_REG=0;set_bkg_tiles(col&31,0,1,17,ids);
    SWITCH_ROM(caller);
}
static void end_card(void){
    road_end_captions(ride_replay ? (dev_mode?2:1) : 0);
    chapter_state=END;
}
void main(void){
    uint8_t menu_page=MAIN_MENU;
    cpu_fast();audio_init();add_VBL(commit_camera);saves_load();opening_dedication();
    while(1){
        uint8_t track=0;
        uint8_t j,hit;
        if(chapter_state==RIDE){
            j=action_read();hit=action_hit;
        }else{
            j=joypad();hit=j&~last;
        }
        last=j;
        if(chapter_state==TITLE){
            track=opening_menu(menu_page);
            menu_page=MAIN_MENU;
        }else if(chapter_state==END){
            if(ride_replay && (hit&(J_START|J_A|J_B))){chapter_state=TITLE;menu_page=TRACK_LIST;}
            else if(hit&(J_START|J_A))track=2;
            else if(hit&J_B){chapter_state=TITLE;menu_page=TRACK_LIST;}
            else vsync();
            if(!track)continue;
        }
        if(track){
            if(track==1){ride_replay=dev_mode || saves[active_slot].cleared>=1; campaign_track=1;ride_anchor=(!ride_replay && course_assist)?saves[active_slot].ride_mark:0;begin_ride(1);last=(chapter_state==RIDE)?pad_held:joypad();continue;}
            menu_page=campaign_play_from(track);
            chapter_state=TITLE;
            continue;
        }
        if(chapter_state==WAKE){
            ++timer;uint8_t p=timer<30?41:timer<50?42:timer<80?0:timer<94?32:33;
            draw_max(p,84,128,0);if(timer==32)chime(2);if(timer==123){end_card();save_seen(1);}continue;
        }
        if(chapter_state==PAUSED){
            if(hit&J_START){chapter_state=RIDE;HIDE_WIN;action_start();}
            else if(hit&J_B){chapter_state=TITLE;menu_page=MAIN_MENU;}
            vsync();continue;
        }
        if(chapter_state==RIDE){ride(j,hit);if(chapter_state==PAUSED){vsync();continue;}}
        else if(chapter_state==CRASH){
            skate_crash_tick();
            /* An attempted duck a few fields late belongs to the road.
               Only a fresh press after impact can leave the tape. */
            if(timer>16 && (hit&J_B)){chapter_state=TITLE;menu_page=MAIN_MENU;continue;}
            if(hit&J_A){
                begin_ride(0);last=(chapter_state==RIDE)?pad_held:joypad();continue;
            }
        }else if(chapter_state==TRANCE){
            if(timer==1 || timer==39){
                if(!(hit&J_A)){draw_max(skate_pose(j),world_x-camera,pavement()-z,(uint8_t)camera);continue;}
                field_dismiss();
                if(timer==1){chime(2);timer=37;}
                else{chime(1);timer=76;}
            }
            if(timer==38)road_caption(20);
            if(timer==0)chime(3);
            if(++timer==101){
                vsync();chapter_state=FILM;
                if (story_play(STORY_CEMETERY, 0, 0)) {
                    wake_plate(other_shots, other_pal);
                    set_bkg_palette(7, 1, tape_font_colors); font_load();
                    draw_max(33, 84, 128, 0); silence();
                    end_card(); save_seen(1); last = joypad();
                } else cemetery_film();
                continue;
            }
        }
        skate_follow();DISABLE_OAM_DMA;road_bird_draw(camera);draw_max(skate_pose(j),world_x-camera,pavement()-z,(uint8_t)camera);
    }
}

const uint16_t mind_width[]={448,480,512,480,336,480,320,704,432,264,160};
