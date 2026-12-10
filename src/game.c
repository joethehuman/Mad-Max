#include "story_film.h"
#include "mind.h"
#include "campaign.h"
#include "piggy.h"
#include "first_run.h"
#include "vecna.h"
#include "cave.h"
#include "tape.h"
#include "reunion.h"
#include "course.h"
void road_light(uint8_t stage) BANKED;
void road_birds_init(void) BANKED;
uint8_t road_bird_step(uint16_t encounter,uint16_t rider,uint8_t feet,uint8_t tucked) BANKED;
void road_bird_draw(uint16_t camera_x) BANKED;
uint8_t road_height(uint16_t x) BANKED;
void road_caption(uint8_t index) BANKED;
void road_end_captions(uint8_t mode) BANKED;
#include <string.h>

void audio_init(void); void silence(void); void music(uint8_t area);
void grit(uint8_t reg,uint8_t level); void chime(uint8_t n);
enum {TITLE,RIDE,PAUSED,CRASH,TRANCE=5,FILM,WAKE,END};
enum {COAST=43,PUSH,EXTEND,SETTLE,TUCK,OLLIE,BRAKE};
volatile uint8_t chapter_state,mark,shown_pose,shown_x,shown_y;
volatile uint16_t world_x,camera;
static uint16_t next_col,timer;
static uint8_t sub,speed,phase,push_time,z,air,last,granted;
static uint8_t clean_jumps, jump_clear;
uint8_t loaded=255,slot; /* Read by the course-only bank selector. */
static uint8_t previous_count;
static uint8_t jump_buffer,ride_anchor;

enum { HIT_LIP=21, SHORT_LANDING, HIT_OVERHEAD, HIT_RUBBLE };
static uint8_t rough_time,ride_replay;
enum { PUSH_SPEED=52, FAST_SPEED=58, ROLL_SPEED=28 };
static int16_t height,lift;
static uint8_t palette_stage;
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
static void commit_camera(void){
    if(!pending)return;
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
static uint8_t pavement(void){
    if(world_x<4032 || world_x>5968)return 120;
    return 120-road_height(world_x);
}
void draw_max(uint8_t pose,uint8_t x,uint8_t y,uint8_t scroll){
    uint8_t caller_bank=CURRENT_BANK;
    const Pose *f=&poses[pose];const uint8_t *q=f->part;
    DISABLE_OAM_DMA;
    SWITCH_ROM(f->bank);
    /* The runner has same-address mirrored 2bpp banks. Its cycle-matched ROMX
       entry joins at this fixed-bank MBC write, then uses this unchanged body.
       tools/storm_obj_pack.py --verify-rom checks the latch opcode and layout. */
    __asm
        _storm_after_bank_latch::
    __endasm;
    if(loaded!=pose){slot^=32;VBK_REG=0;set_sprite_data(slot,f->count,f->tile);loaded=pose;}
    uint8_t i=0;
    for(;i<f->count;i++,q+=3){
        shadow_OAM[i].x=mind_face?x+8+f->ax-q[0]-8:x+8+q[0]-f->ax;shadow_OAM[i].y=y+16+q[1]-f->ay;
        shadow_OAM[i].tile=slot+i;shadow_OAM[i].prop=q[2]|(mind_face?S_FLIPX:0);
    }
    if(chapter_state==RIDE && air && z){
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
static uint8_t aligned_space[3*256];
uint8_t film_row_workspace[2][6*64+1];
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
    scan=film_row_workspace[film_active&1u];LYC_REG=*scan;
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
        memcpy(film_row_workspace[page],p,len);film_row_workspace[page][len]=255;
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
static void column(uint16_t col){
    // Twenty-four independently replaceable columns. Only offscreen slots are streamed.
    uint8_t bank=col/48,cache=col%24,base=(cache%12)*17;
    uint8_t ids[17],attr[17],vb=cache>=12;
    SWITCH_ROM(bank<17 ? 6+bank : 162+(bank-17));
    const RoadBlock *block = road_banks[bank];
    const uint16_t *offsets = block->offsets + (col % 48) * 17u;
    uint8_t patterns[17*16];
    for (uint8_t i=0; i<17; ++i) {
        const uint8_t *cell = block->cells + *offsets++;
        memcpy(patterns + 16u*i, cell, 16);
        ids[i]=base+i;
        attr[i]=cell[16] | (vb<<3);
    }
    VBK_REG=vb;set_bkg_data(base,17,patterns);
    VBK_REG=1;set_bkg_tiles(col&31,0,1,17,attr);VBK_REG=0;set_bkg_tiles(col&31,0,1,17,ids);
}
static void follow(void){
    uint16_t wanted=world_x>54?world_x-54:0;
    camera=wanted;
    uint16_t left=camera>>3;
    if(next_col<left){column(left+21);next_col=left;}
    else if(next_col>left){column(left);next_col=left;}
}
static uint8_t district(void){return world_x<2020?0:world_x<4050?1:2;}
static uint8_t ride_palette(void){
    return world_x>>7;
}
static uint16_t checkpoint_x(uint8_t cleared){
    return cleared?marks[cleared-1].x+marks[cleared-1].width+16:34;
}
static uint8_t ride_tutorial;
static uint16_t ride_tutorial_start;
static void begin_ride(uint8_t show_tutorial){
    DISPLAY_OFF;blanks();flags();SPRITES_8x8;
    if(!course_assist) ride_anchor=0;
    mark=ride_anchor;
    world_x=pending_tracks[active_slot]==1 ? FINISH : checkpoint_x(mark);
    camera=world_x>54?world_x-54:0;next_col=camera>>3;
    sub=speed=phase=air=z=granted=push_time=jump_buffer=0;
    rough_time=clean_jumps=jump_clear=0;
    height=lift=0;palette_stage=ride_palette();
    for(uint8_t i=0;i<22;i++)column(next_col+i);
    road_birds_init();road_light(palette_stage);set_sprite_palette(0,8,pal);
    static const uint8_t contact[64]={
#include "contact.inc"
    };
    VBK_REG=0;set_sprite_data(64,4,contact);
    font_load();VBK_REG=1;fill_bkg_rect(0,17,32,1,8);VBK_REG=0;fill_bkg_rect(0,17,32,1,208);
    ride_tutorial=show_tutorial && world_x<72;
    if(ride_tutorial)road_caption(0);
    SHOW_BKG;SHOW_SPRITES;
    SCX_REG=(uint8_t)camera;chapter_state=RIDE;DISPLAY_ON;draw_max(COAST,world_x-camera,pavement(),(uint8_t)camera);
    if(pending_tracks[active_slot]==1){chapter_state=TRANCE;timer=0;silence();road_caption(15);}
    else chime(8);
    ride_tutorial_start=sys_time;
    last=joypad();
}
static void crash(uint8_t reason){
    ride_tutorial=0;
    chapter_state=CRASH;timer=0;speed=z=air=jump_buffer=0;height=lift=0;
    grit(0x64,0xa2);road_caption(reason);
}
static void ride(uint8_t j,uint8_t hit){
    if(ride_tutorial && (uint16_t)(sys_time-ride_tutorial_start)>=FIELD_TUTORIAL_FRAMES){
        ride_tutorial=0; HIDE_WIN;
    }
    if(hit&J_START){ride_tutorial=0;chapter_state=PAUSED;road_caption(12);silence();return;}
    uint16_t before=world_x;
    ++phase;
    if(rough_time)--rough_time;
    /* Three clean obstacle landings earn each additional cruising gear. */
    if(!(j&J_RIGHT) || (j&J_LEFT)){clean_jumps=0;jump_clear=0;}
    uint8_t cap=PUSH_SPEED+4*(clean_jumps/3);
    if(j&J_LEFT){speed=speed>4?speed-4:0;push_time=0;}
    else if((j&J_RIGHT)&&!air && !(j&(J_DOWN|J_B))){
        if(!push_time){push_time=30;grit(0x23,0x21);}
        if(speed<cap)speed=(cap-speed<3)?cap:speed+3;
        else if(speed>cap && !(phase&7))--speed;
    }else if(!(j&J_RIGHT) && speed)--speed;
    if(push_time)--push_time;

    if(hit&J_A)jump_buffer=6;
    if(jump_buffer && !air && !(j&(J_DOWN|J_B))){
        jump_buffer=0;lift=48;height=0;air=1;grit(0x24,0x63);
    }
    if(jump_buffer)--jump_buffer;
    if(air){
        // A quick pop clears a single drain. Holding through the rise carries a wide bed of roots.
        if(!(j&J_A)&&air>3&&lift>12)lift=12;
        height+=lift;lift-=2;
        if(height<=0){height=lift=0;air=0;
            if(jump_clear && clean_jumps<9)++clean_jumps;
            jump_clear=0;grit(0x43,0x52);}else ++air;
    }
    z=height>>4;sub+=speed;world_x+=sub>>5;sub&=31;
    if(mark<MARK_COUNT){
        const Mark *m=&marks[mark];
        uint16_t far=m->x+m->width;
        if(road_bird_step(m->kind==BIRD?m->x:0,world_x,pavement()-z,!air && (j&(J_DOWN|J_B)))){
            crash(HIT_OVERHEAD);return;
        }
        if((m->kind==RUBBLE || m->kind==CONES) && world_x>=m->x && world_x<far && z<5){
            crash(HIT_RUBBLE);return;
        }
        /* The board needs ground under its trucks on landing. A clipped far
           rim is survivable only after the front truck has found pavement. */
        if(m->kind==GAP && world_x+3>=m->x && world_x<far+3 && z<3 && !granted){
            if(air && lift<0 && world_x+3>=far){
                granted=1;speed=speed*3/4;rough_time=25;grit(0x47,0x63);
            }else{crash(world_x<m->x+4?HIT_LIP:SHORT_LANDING);return;}
        }
        if(m->kind==ROUGH && world_x>=m->x && world_x<far && z<4){
            if(!granted){grit(0x47,0x52);rough_time=26;granted=1;}
            if(speed>ROLL_SPEED)speed=(speed-ROLL_SPEED>7)?speed-7:ROLL_SPEED;
        }
        if(world_x>=far+(m->kind==GAP?3:0)){
            if(air && !granted && (j&J_RIGHT) && !(j&J_LEFT) &&
               (m->kind==ROUGH || m->kind==RUBBLE || m->kind==CONES || m->kind==GAP))jump_clear=1;
            ++mark;granted=0;
            if(ride_checkpoint(course_assist,mark)){ride_anchor=mark;save_ride(mark);}
        }
    }
    if(world_x>=FINISH){ride_tutorial=0;save_ride_clear();chapter_state=TRANCE;timer=0;silence();road_caption(15);return;}
    uint8_t stage=ride_palette();
    if(stage!=palette_stage){road_light(stage);palette_stage=stage;}
    if(!air && before>=4032 && world_x<=5968 && before!=world_x && !(j&J_LEFT)){
        uint8_t from=road_height(before),to=road_height(world_x);
        if(to>from && speed>1)--speed;
        if(to<from && speed<FAST_SPEED)++speed;
    }
    if(world_x<FINISH-150)music(district());
}
static uint8_t pose(uint8_t j){
    if(chapter_state==CRASH)return timer<7?40:41;
    if(chapter_state==TRANCE)return timer<21?BRAKE:timer<51?0:33;
    if(air)return air<=4?TUCK:OLLIE;
    if(j&(J_DOWN|J_B))return TUCK;
    if(j&J_LEFT)return BRAKE;
    if((j&J_RIGHT)&&push_time>14)return push_time>=25?PUSH:push_time>=20?EXTEND:SETTLE;
    return COAST;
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
        uint8_t j=joypad(),hit=j&~last;last=j;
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
            if(track==1){ride_replay=dev_mode || saves[active_slot].cleared>=1; campaign_track=1;ride_anchor=(!ride_replay && course_assist)?saves[active_slot].ride_mark:0;begin_ride(1);continue;}
            menu_page=campaign_play_from(track);
            chapter_state=TITLE;
            continue;
        }
        if(chapter_state==WAKE){
            ++timer;uint8_t p=timer<30?41:timer<50?42:timer<80?0:timer<94?32:33;
            draw_max(p,84,128,0);if(timer==32)chime(2);if(timer==123){end_card();save_seen(1);}continue;
        }
        if(chapter_state==PAUSED){
            if(hit&J_START){chapter_state=RIDE;HIDE_WIN;}
            else if(hit&J_B){chapter_state=TITLE;menu_page=MAIN_MENU;}
            vsync();continue;
        }
        if(chapter_state==RIDE){ride(j,hit);if(chapter_state==PAUSED){vsync();continue;}}
        else if(chapter_state==CRASH){
            if(timer<7)++timer;
            if(hit&J_B){chapter_state=TITLE;menu_page=MAIN_MENU;continue;}
            if(hit&J_A){
                begin_ride(0);continue;
            }
        }else if(chapter_state==TRANCE){
            if(timer==1 || timer==39){
                if(!(hit&J_A)){draw_max(pose(j),world_x-camera,pavement()-z,(uint8_t)camera);continue;}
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
        follow();DISABLE_OAM_DMA;road_bird_draw(camera);draw_max(pose(j),world_x-camera,pavement()-z,(uint8_t)camera);
    }
}

const uint16_t mind_width[]={448,480,512,480,336,480,320,704,432,264,160};
