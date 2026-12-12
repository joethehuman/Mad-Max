#pragma bank 149
#include "skate.h"
#include "tape.h"
#include "campaign.h"
#include "course.h"
#include "motion_video.h"

volatile uint8_t mark;
volatile uint16_t world_x,camera;
void road_light(uint8_t stage) BANKED;
void road_birds_init(void) BANKED;
uint8_t road_bird_step(uint16_t encounter,uint16_t rider,uint8_t feet,uint8_t tucked) BANKED;
uint8_t road_height(uint16_t x) BANKED;
void road_caption(uint8_t index) BANKED;

void music(uint8_t area);
static uint16_t next_col;
static uint8_t sub,speed,phase,push_time,granted;
uint8_t z,air;
static uint8_t clean_jumps, jump_clear;
static uint8_t jump_buffer;
uint8_t ride_anchor;

enum { HIT_LIP=21, SHORT_LANDING, HIT_OVERHEAD, HIT_RUBBLE };
static uint8_t rough_time;
enum { PUSH_SPEED=52, FAST_SPEED=58, ROLL_SPEED=28 };
static int16_t height,lift;
static uint8_t palette_stage,logged;

void skate_follow(void) BANKED {
    uint16_t wanted=world_x>54?world_x-54:0;
    camera=wanted;
    uint16_t left=camera>>3;
    /* The next column is one whole tile beyond the visible 21. Never
       compete with the battery journal on the same field. */
    if(logged){logged=0;return;}
    if(next_col<left){road_column(left+21);next_col=left;}
    else if(next_col>left){road_column(left);next_col=left;}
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
void begin_ride(uint8_t show_tutorial) BANKED {
    /* Keep the LCD scanning black while the hidden cache is refilled.
       The first camera commit reveals the road and rider together. */
    tape_dim_display();SPRITES_8x8;
    if(!course_assist) ride_anchor=0;
    mark=ride_anchor;
    world_x=pending_tracks[active_slot]==1 ? FINISH : checkpoint_x(mark);
    camera=world_x>54?world_x-54:0;next_col=camera>>3;
    logged=sub=speed=phase=air=z=granted=push_time=jump_buffer=0;
    rough_time=clean_jumps=jump_clear=0;
    height=lift=0;palette_stage=ride_palette();
    for(uint8_t i=0;i<22;i++)road_column(next_col+i);
    road_birds_init();road_light(palette_stage);set_sprite_palette(0,8,pal);
    static const uint8_t contact[64]={
#include "contact.inc"
    };
    VBK_REG=0;set_sprite_data(64,4,contact);
    font_load();VBK_REG=1;fill_bkg_rect(0,17,32,1,8);VBK_REG=0;fill_bkg_rect(0,17,32,1,208);
    ride_tutorial=show_tutorial && world_x<72;
    if(ride_tutorial)road_caption(0);
    SHOW_BKG;
    draw_max(COAST,world_x-camera,pavement(),(uint8_t)camera);
    SHOW_SPRITES;chapter_state=RIDE;
    if(pending_tracks[active_slot]==1){chapter_state=TRANCE;timer=0;silence();road_caption(15);}
    else chime(8);
    ride_tutorial_start=sys_time;
    if(chapter_state==RIDE)action_start();
}
static void crash(uint8_t reason){
    ride_tutorial=0;
    action_end();chapter_state=CRASH;timer=0;speed=z=air=jump_buffer=0;height=lift=0;
    grit(0x64,0xa2);road_caption(reason);
}
void ride(uint8_t j,uint8_t hit) BANKED {
    if(ride_tutorial && (uint16_t)(sys_time-ride_tutorial_start)>=FIELD_TUTORIAL_FRAMES){
        ride_tutorial=0; HIDE_WIN;
    }
    if(hit&J_START){action_end();jump_buffer=0;ride_tutorial=0;chapter_state=PAUSED;road_caption(12);silence();return;}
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
            if(ride_checkpoint(course_assist,mark)){ride_anchor=mark;save_ride(mark);logged=1;}
        }
    }
    if(world_x>=FINISH){action_end();ride_tutorial=0;save_ride_clear();chapter_state=TRANCE;timer=0;silence();road_caption(15);return;}
    uint8_t stage=ride_palette();
    if(stage!=palette_stage){road_light(stage);palette_stage=stage;}
    if(!air && before>=4032 && world_x<=5968 && before!=world_x && !(j&J_LEFT)){
        uint8_t from=road_height(before),to=road_height(world_x);
        if(to>from && speed>1)--speed;
        if(to<from && speed<FAST_SPEED)++speed;
    }
    if(world_x<FINISH-150)music(district());
}
uint8_t skate_pose(uint8_t j) BANKED {
    if(chapter_state==CRASH)return timer<7?40:41;
    if(chapter_state==TRANCE)return timer<21?BRAKE:timer<51?0:33;
    if(air)return air<=4?TUCK:OLLIE;
    if(j&(J_DOWN|J_B))return TUCK;
    if(j&J_LEFT)return BRAKE;
    if((j&J_RIGHT)&&push_time>14)return push_time>=25?PUSH:push_time>=20?EXTEND:SETTLE;
    return COAST;
}
