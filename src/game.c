#include "mind.h"
#include "campaign.h"
#include "course.h"
#include "deck.h"
#include <string.h>

void audio_init(void); void silence(void); void music(uint8_t area);
void grit(uint8_t reg,uint8_t level); void chime(uint8_t n);
enum {TITLE,RIDE,PAUSED,CRASH,REWIND,TRANCE,FILM,WAKE,END};
enum {COAST=43,PUSH,EXTEND,SETTLE,TUCK,OLLIE,BRAKE};
volatile uint8_t chapter_state,mark,shown_pose,shown_x,shown_y;
volatile uint16_t world_x,camera;
static uint16_t target,next_col,timer;
static uint8_t sub,speed,phase,push_time,z,air,frame,last,misses,granted,loaded=255,slot,previous_count;
static int16_t height,lift;
static uint8_t palette_stage,last_tip=255;
static volatile uint8_t cam_latch,pending;
uint8_t font_id(char c){const char *p=glyphs;while(*p && *p!=c)++p;return *p?208+(uint8_t)(p-glyphs):208;}
void line(uint8_t y,const char *s){
    uint8_t row[20];for(uint8_t i=0;i<20;i++)row[i]=*s?font_id(*s++):208;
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
static uint8_t pavement(void){
    if(world_x<4032 || world_x>5968)return 120;
    return 120-deck_height[world_x-4032];
}
void draw_max(uint8_t pose,uint8_t x,uint8_t y,uint8_t scroll){
    uint8_t caller_bank=CURRENT_BANK;
    const Pose *f=&poses[pose];const uint8_t *q=f->part;
    DISABLE_OAM_DMA;
    SWITCH_ROM(f->bank);
    if(loaded!=pose){slot^=32;VBK_REG=0;set_sprite_data(slot,f->count,f->tile);loaded=pose;}
    uint8_t i=0;
    for(;i<f->count;i++,q+=3){
        shadow_OAM[i].x=mind_face?x+8+f->ax-q[0]-8:x+8+q[0]-f->ax;shadow_OAM[i].y=y+16+q[1]-f->ay;
        shadow_OAM[i].tile=slot+i;shadow_OAM[i].prop=q[2]|(mind_face?S_FLIPX:0);
    }
    if(pose>=COAST && chapter_state<=END && chapter_state!=WAKE){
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
    __critical {cam_latch=scroll;pending=1;ENABLE_OAM_DMA;}
    vsync();
    shown_pose=pose;shown_x=x;shown_y=y;SWITCH_ROM(caller_bank);
}
extern const uint16_t film_bands[];
static volatile uint8_t next_band;
static void film_scanline(void){
    uint8_t row=next_band;
    set_bkg_palette((row&1)*4,4,film_bands+(uint16_t)row*16);
    next_band=row==17?0:row+1;
    LYC_REG=1+(row<<3);
}
static void film_color_on(void){
    __critical {next_band=1;LYC_REG=1;STAT_REG=STATF_LYC;add_LCD(film_scanline);}
    set_interrupts(IE_REG|LCD_IFLAG);
}
static void film_color_off(void){
    __critical {IE_REG &= ~LCD_IFLAG;STAT_REG=0;remove_LCD(film_scanline);}
}
static void paint_shot(const Shot *s){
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
}
static void plate(const Shot *s,const uint16_t *colors){
    static const uint16_t black[32]={0};
    vsync();HIDE_SPRITES;set_bkg_palette(0,8,black);
    blanks();flags();paint_shot(s);vsync();set_bkg_palette(0,8,colors);
    SHOW_BKG;
}
/* This entry point is called from banked menu code. Load the whole card
   with the LCD off, then return its caller's bank before adding live text. */
void opening_background(const Shot *shot, const uint16_t *colors) {
    uint8_t caller = CURRENT_BANK;
    DISPLAY_OFF;
    blanks(); flags(); paint_shot(shot);
    set_bkg_palette(0,8,colors);
    font_load(); SHOW_BKG;
    SWITCH_ROM(caller);
}
static void column(uint16_t col){
    // Twenty-four independently replaceable columns. Only offscreen slots are streamed.
    uint8_t bank=col/48,cache=col%24,base=(cache%12)*17;
    uint8_t ids[17],attr[17],vb=cache>=12;
    SWITCH_ROM(6+bank);
    const uint8_t *data=road_banks[bank]+(col%48)*289u;
    VBK_REG=vb;set_bkg_data(base,17,data);
    for(uint8_t i=0;i<17;i++){ids[i]=base+i;attr[i]=data[272+i]|(vb<<3);}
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
static void tip(uint8_t index){
    static const char *const lines[]={
        "RIGHT  PUSH OFF","RELEASE  COAST","A  OLLIE THE GRATE","LEFT  BRAKE TO YIELD",
        "DOWN  UNDER FLAGS","HAWKINS MIDDLE / 3PM","MAIN ST / THE HAWK","IRON SPAN / CREEK",
        "A  POP THE LOG","DOWN  LOW BRANCH","CROSS WHEN SLOW","LAST BELL / ROLL OUT",
        "START  RESUME","A  QUICK RETRY","BACK ON YOUR FEET","MAX?","COAST TO THE GATE",
        "BRAKE / POP / TUCK","HOLD A  HIGHER OLLIE","THE WHEELS GO QUIET","VECNA / MAXINE."
    };
    if(index!=last_tip){line(0,lines[index]);last_tip=index;}
}
static void cues(void){
    if(world_x<115){tip(0);return;}
    if(world_x<213){tip(1);return;}
    if(world_x>=5390 && world_x<5410){tip(17);return;}
    if(mark<MARK_COUNT && world_x+112>=marks[mark].x){
        uint8_t kind=marks[mark].kind;
        tip(kind==YIELD?(granted?10:3):kind==LOW?(district()==2?9:4):district()==2?8:2);
    }else if(world_x>6000)tip(16);
    else if(world_x>5835 && world_x<5870)tip(19);
    else if(world_x>450 && world_x<560)tip(18);
    else tip(5+district());
}
static uint8_t ride_palette(void){
    return world_x<=4020?0:world_x<5800?1+(world_x-4021)/445:5;
}
static void begin_ride(void){
    DISPLAY_OFF;blanks();flags();SPRITES_8x8;
    mark=saves[active_slot].cleared ? 0 : saves[active_slot].ride_mark;
    world_x=mark ? marks[mark-1].x+marks[mark-1].width+3 : 34;
    camera=world_x>54?world_x-54:0;next_col=camera>>3;
    sub=speed=phase=air=z=frame=misses=granted=push_time=0;
    height=lift=0;palette_stage=ride_palette();last_tip=255;
    for(uint8_t i=0;i<22;i++)column(next_col+i);
    set_bkg_palette(0,8,sunsets[palette_stage]);set_sprite_palette(0,8,pal);
    static const uint8_t contact[64]={
#include "contact.inc"
    };
    VBK_REG=0;set_sprite_data(64,4,contact);
    font_load();cues();move_win(7,136);SHOW_WIN;SHOW_BKG;SHOW_SPRITES;
    SCX_REG=(uint8_t)camera;chapter_state=RIDE;DISPLAY_ON;draw_max(COAST,world_x-camera,pavement(),(uint8_t)camera);chime(8);last=joypad();
}
static void crash(void){
    chapter_state=CRASH;timer=0;if(misses<99)++misses;speed=z=air=0;height=lift=0;
    grit(0x64,0xa2);tip(13);
}
static void ride(uint8_t j,uint8_t hit){
    if(hit&J_START){chapter_state=PAUSED;tip(12);line(1,"B  SAVE AND TITLE");move_win(7,128);silence();return;}
    ++phase;
    if(j&J_LEFT){speed=speed>2?speed-2:0;push_time=0;}
    else if((j&J_RIGHT)&&!air && !(j&J_DOWN)){
        if(!push_time){push_time=38;grit(0x23,0x21);}
        if(speed<27)++speed;
    }else if(!(phase&15)&&speed) --speed;
    if(push_time)--push_time;
    if((hit&J_A)&&!air){lift=48;height=0;air=1;grit(0x24,0x63);}
    if(air){
        if(!(j&J_A)&&air>5&&lift>16)lift=16;
        height+=lift;lift-=2;
        if(height<=0){height=lift=0;air=0;grit(0x43,0x52);}else ++air;
    }
    z=height>>4;sub+=speed;world_x+=sub>>5;sub&=31;
    if(mark<MARK_COUNT){
        const Mark *m=&marks[mark];
        if(m->kind==YIELD && world_x+44>=m->x && speed<=12)granted=1;
        if(world_x>=m->x+3 && world_x<m->x+m->width-2){
            if(m->kind==GAP && z>=4)granted=1;
            if((m->kind==LOW && (!(j&J_DOWN)||air)) || (m->kind!=LOW&&!granted)){crash();return;}
        }
        if(world_x>=m->x+m->width){++mark;granted=0;save_ride(mark);}
    }
    if(world_x>=FINISH){save_ride_clear();chapter_state=TRANCE;timer=0;silence();tip(15);return;}
    uint8_t stage=ride_palette();
    if(stage!=palette_stage){set_bkg_palette(0,8,sunsets[stage]);palette_stage=stage;}
    if(!air && world_x>4032 && world_x<5968 && !(phase&3) &&
       deck_height[world_x-4032]>deck_height[world_x-4032+1] && !(j&J_LEFT) && speed<32)++speed;
    cues();if(world_x<5920)music(district());
}
static uint8_t pose(uint8_t j){
    if(chapter_state==CRASH)return timer<7?40:41;
    if(chapter_state==REWIND)return timer<9?41:42;
    if(chapter_state==TRANCE)return timer<32?BRAKE:timer<75?0:33;
    if(air)return air<=4?TUCK:OLLIE;
    if(j&J_LEFT)return BRAKE;
    if(j&J_DOWN)return TUCK;
    if((j&J_RIGHT)&&push_time>20)return push_time>=33?PUSH:push_time>=28?EXTEND:SETTLE;
    return COAST;
}
static void end_card(void){
    // Draw the chapter handoff in the sky above Max, keeping the waking shot visible.
    uint8_t row[20];memset(row,208,sizeof(row));VBK_REG=1;
    fill_bkg_rect(0,1,20,4,15);VBK_REG=0;fill_bkg_rect(0,1,20,4,208);
    const char *a="CHAPTER 2";for(uint8_t i=0;i<9;i++)row[i]=font_id(a[i]);set_bkg_tiles(2,2,9,1,row);
    a="MAX'S MIND";for(uint8_t i=0;i<10;i++)row[i]=font_id(a[i]);set_bkg_tiles(2,3,10,1,row);
    line(0,"START  INTO THE MIND");line(1,"B  TRACK LIST");
    move_win(7,128);SHOW_WIN;chapter_state=END;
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
            if(hit&(J_START|J_A))track=2;
            else if(hit&J_B){chapter_state=TITLE;menu_page=TRACK_LIST;}
            else vsync();
            if(!track)continue;
        }
        if(track){
            if(track==1)begin_ride();
            else if(track==2){
                mind_play(saves[active_slot].cleared==1);
                menu_page=mind_room==CONTACT?BUILD_END:MAIN_MENU;
                chapter_state=TITLE;
            }
            continue;
        }
        if(chapter_state==WAKE){
            ++timer;uint8_t p=timer<57?41:timer<89?42:timer<149?0:timer<165?32:33;
            draw_max(p,84,128,0);if(timer==60)chime(2);if(timer==198)end_card();continue;
        }
        if(chapter_state==FILM){
            if(timer){--timer;vsync();continue;}
            if(++frame==30){
                // Retire the raster only after the last complete picture, under a black palette.
                vsync();film_color_off();
                static const uint16_t dark[32]={0};
                set_bkg_palette(0,8,dark);plate(other_shots,other_pal);
                set_bkg_palette(7,1,sunsets[0]+28);font_load();set_sprite_palette(0,8,pal);SHOW_SPRITES;
                chapter_state=WAKE;timer=0;silence();continue;
            }
            paint_shot(&rise_shots[frame]);vsync();
            if(frame&1)LCDC_REG|=LCDCF_BG9C00;else LCDC_REG&=~LCDCF_BG9C00;
            if(frame==13){grit(0x64,0x93);chime(1);}
            timer=rise_shots[frame].ticks;continue;
        }
        if(chapter_state==PAUSED){
            if(hit&J_START){chapter_state=RIDE;move_win(7,136);cues();}
            else if(hit&J_B){chapter_state=TITLE;menu_page=MAIN_MENU;}
            vsync();continue;
        }
        if(chapter_state==RIDE){ride(j,hit);if(chapter_state==PAUSED){vsync();continue;}}
        else if(chapter_state==CRASH){
            ++timer;if((timer>=6 && hit&J_A)||timer>=35){target=marks[mark].x-70;chapter_state=REWIND;timer=0;tip(14);}
        }else if(chapter_state==REWIND){
            ++timer;if(world_x>target+2)world_x-=2;
            else {world_x=target;chapter_state=RIDE;sub=0;granted=0;}
        }else if(chapter_state==TRANCE){
            if(timer==55)tip(20);
            if(timer==0||timer==52||timer==102)chime(3-(timer/50));
            if(++timer==152){chapter_state=FILM;frame=0;plate(rise_shots,rise_pal);film_color_on();timer=rise_shots->ticks;continue;}
        }
        follow();draw_max(pose(j),world_x-camera,pavement()-z,(uint8_t)camera);
    }
}

const uint16_t mind_width[]={448,480,512,480,336,480,320,704,432,264,160};
