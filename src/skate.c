#pragma bank 149
#include "score.h"
#include "skate.h"
#include "tape.h"
#include "campaign.h"
#include "course.h"
#include "motion_video.h"
#include "music.h"
#include "score_ride.inc"

volatile uint8_t mark;
volatile uint16_t world_x,camera;
void road_light(uint8_t stage) BANKED;
void road_birds_init(void) BANKED;
uint8_t road_height(uint16_t x) BANKED;
void road_caption(uint8_t index) BANKED;

static uint16_t next_col;
static uint8_t sub,speed,phase,push_time,granted;
uint8_t z,air;
static uint8_t clean_jumps, jump_clear;
static uint8_t jump_buffer,tuck_time,neutral,braking,clean_boost;
uint8_t ride_anchor;

enum { HIT_LIP=21, SHORT_LANDING, HIT_OVERHEAD, HIT_RUBBLE };
static uint8_t rough_time,impact;
enum { PUSH_SPEED=52, FAST_SPEED=58, ROLL_SPEED=30, LOOK=43,
       POP=180, RELEASE=45, GRAVITY=7, DUCK=24, NEUTRAL_GRACE=6 };
static int16_t height,lift;
static uint8_t palette_stage,logged;

void skate_follow(void) BANKED {
    uint16_t target=world_x>FINISH?FINISH:world_x;
    camera=target>LOOK?target-LOOK:0;
    uint16_t left=camera>>3;
    /* The next column is one whole tile beyond the visible 21. Never
       compete with the battery journal on the same field. */
    if(logged){logged=0;return;}
    if(next_col<left){road_column(left+21);next_col=left;}
    else if(next_col>left){road_column(left);next_col=left;}
}
/* The shop sign, cones and headstones change the arrangement on the
   next downbeat. Checkpoint starts take the local verse immediately. */
static uint8_t district(void){
    return world_x<1840?MUSIC_CAMPUS:world_x<3930?MUSIC_RECORDS:world_x<6000?MUSIC_BRIDGE:MUSIC_HEADSTONES;
}
static uint8_t ride_palette(void){
    return world_x>>7;
}
static uint16_t checkpoint_x(uint8_t cleared){
    return cleared?marks[cleared-1].x+marks[cleared-1].width+16:34;
}
void begin_ride(uint8_t show_intro) BANKED {
    /* Keep the LCD scanning black while the hidden cache is refilled.
       The first camera commit reveals the road and rider together. */
    tape_dim_display();SPRITES_8x8;
    if(!course_assist) ride_anchor=0;
    mark=ride_anchor;
    world_x=pending_tracks[active_slot]==1 ? FINISH : checkpoint_x(mark);
    camera=world_x>LOOK?world_x-LOOK:0;next_col=camera>>3;
    logged=sub=speed=phase=air=z=granted=push_time=jump_buffer=0;
    rough_time=clean_jumps=jump_clear=0;
    tuck_time=neutral=braking=clean_boost=0;
    height=lift=0;palette_stage=ride_palette();
    for(uint8_t i=0;i<22;i++)road_column(next_col+i);
    road_birds_init();road_light(palette_stage);set_sprite_palette(0,8,pal);
    static const uint8_t contact[64]={
#include "contact.inc"
    };
    VBK_REG=0;set_sprite_data(64,4,contact);
    /* The rolling cache ends at 203. Keep the jointed near edge in the
       four slots between scenery and captions, even when a hint clears. */
#include "ride_curb.inc"
    uint8_t edge[32];
    for(uint8_t i=0;i<32;++i)edge[i]=204+(i&3);
    font_load();
    VBK_REG=1;set_bkg_data(204,4,curb);fill_bkg_rect(0,17,32,1,12);
    VBK_REG=0;set_bkg_tiles(0,17,32,1,edge);
    uint8_t opening=show_intro && world_x<72;
    if(opening){intro_stage(1);music_start(MUSIC_PUSH_OFF);}
    SHOW_BKG;
    draw_max(COAST,world_x-camera,pavement(),(uint8_t)camera);
    SHOW_SPRITES;chapter_state=RIDE;
    if(pending_tracks[active_slot]==1){chapter_state=TRANCE;timer=0;silence();road_caption(15);}
    else if(opening && !intro_wait()){chapter_state=TITLE;return;}
    else{
        music_start(district());
        action_start();
    }
}
static void wheels(uint8_t tone,uint8_t env){
    hold_noise=5;
    grit(tone,env);
}
static void crash(uint8_t reason){
    action_end();chapter_state=CRASH;timer=0;speed=jump_buffer=0;height=lift=0;
    impact=reason;
    if(impact!=HIT_OVERHEAD)z=air=0;
    wheels(0x64,0x72);
}
void skate_crash_tick(void) BANKED {
    /* Show the actual point of contact before the fall and retry card. */
    if(timer<32)++timer;
    if(timer==3){z=air=0;road_caption(impact);}
}
/* Clean landings keep their value after the third gear. The short
   push out of a landing eases back down into a sustainable roll, never
   stacking above a six-unit kick. Gravel or deliberate braking sheds
   speed. A thumb slipping off Right does not erase a good run. */
static uint8_t cruising(void){return PUSH_SPEED+2*(clean_jumps/3);}
static void accelerate(uint8_t j){
    if(j&J_LEFT){
        speed=speed>4?speed-4:0;
        push_time=clean_boost=neutral=0;
        if(braking<16)++braking;
        if(!speed)clean_jumps=0;
        else if(braking==8 && clean_jumps>=3)clean_jumps-=3;
        return;
    }
    braking=0;
    if(j&J_RIGHT){
        neutral=0;
        if(!air && !tuck_time){
            if(!push_time){
                push_time=34;
                if(!rough_time && !clean_boost)wheels(0x23,0x21);
            }
            uint8_t cap=cruising();
            uint8_t step=rough_time?1:3;
            if(speed<cap)speed=cap-speed<step?cap:speed+step;
            else if(speed>cap && !clean_boost && !(phase&1))--speed;
        }
    }else if(!air){
        if(neutral<90)++neutral;
        if(neutral>NEUTRAL_GRACE && speed)--speed;
        if(neutral==24 && clean_jumps>=3)clean_jumps-=3;
        if(!speed)clean_jumps=0;
    }
    if(push_time)--push_time;
}
static void land(uint8_t j){
    height=lift=0;air=0;
    if(jump_clear && !(j&J_LEFT)){
        if(clean_jumps<9)++clean_jumps;
        if((j&J_RIGHT) && !braking){
            uint8_t cap=cruising();
            speed=(speed>cap?cap:speed)+6;
            clean_boost=24;
        }
        /* The rear wheels answer the first contact four fields later.
           Keep the push, takeoff and landing at distinct pitches. */
        wheels(0x43,0x41);
    }else wheels(0x43,0x32);
    jump_clear=0;
}
void ride(uint8_t j,uint8_t hit) BANKED {
    if(hit&J_START){
        action_end();jump_buffer=0;chapter_state=PAUSED;road_caption(12);pause_sound(0);return;
    }
    uint16_t before=world_x;
    ++phase;
    if(rough_time)--rough_time;
    if(clean_boost && --clean_boost==20 && !air && !(j&J_LEFT))wheels(0x34,0x31);
    if(tuck_time)--tuck_time;
    if(!air && (hit&(J_DOWN|J_B)))tuck_time=DUCK;
    if((j&(J_DOWN|J_B)) && tuck_time<6)tuck_time=6;
    if(hit&J_A)jump_buffer=8;
    /* A fresh jump after letting go of Duck always cancels its tail. */
    if(jump_buffer && !(j&(J_B|J_DOWN)))tuck_time=0;
    accelerate(j);
    if(jump_buffer && !air && !tuck_time){
        jump_buffer=0;lift=POP;height=0;air=1;wheels(0x24,0x32);
    }
    if(jump_buffer)--jump_buffer;
    if(air){
        /* 1/64 vertical precision. A short pop clears a single stone.
           Holding through the rise carries both wheels over the bridge. */
        if(!(j&J_A)&&air>3&&lift>RELEASE)lift=RELEASE;
        height+=lift;lift-=GRAVITY;
        if(height<=0)land(j);else ++air;
    }
    z=height>>6;sub+=speed;world_x+=sub>>5;sub&=31;
    if(mark<MARK_COUNT){
        const Mark *m=&marks[mark];
        uint16_t far=m->x+m->width;
        uint8_t bird=road_bird_step(m->kind==BIRD?m->x:0,world_x,pavement()-z,!air && tuck_time);
        if(bird==BIRD_HIT){crash(HIT_OVERHEAD);return;}
        if(bird==BIRD_SWEEP && !air && !tuck_time && clean_boost<17)wheels(0x35,0x32);
        if(bird==BIRD_PASSING && tuck_time<2)tuck_time=2;
        if((m->kind==RUBBLE || m->kind==CONES) && world_x>=m->x && world_x<far && z<5){
            crash(HIT_RUBBLE);return;
        }
        /* The board needs ground under its trucks on landing. A clipped far
           rim is survivable only after the front truck has found pavement.
           Accept the first two pixels of a rising ollie while the board
           centre is still above the near plank. */
        if(m->kind==GAP && world_x+3>=m->x && world_x<far+3 && z<3 && !granted
           && !(air && lift>0 && world_x<m->x)){
            if(air && lift<0 && world_x+3>=far){
                granted=1;clean_boost=0;speed=(speed*3u)>>2;rough_time=18;wheels(0x47,0x53);
            }else{crash(world_x<m->x+4?HIT_LIP:SHORT_LANDING);return;}
        }
        if(m->kind==ROUGH && world_x>=m->x && world_x<far && z<4){
            if(!granted){
                wheels(0x47,0x53);rough_time=32;granted=1;clean_boost=0;
                if(clean_jumps)--clean_jumps;
            }
            if(speed>ROLL_SPEED)speed=(speed-ROLL_SPEED>7)?speed-7:ROLL_SPEED;
        }
        if(world_x>=far+(m->kind==GAP?3:0)){
            if(air && !granted && !(j&J_LEFT) &&
               (m->kind==ROUGH || m->kind==RUBBLE || m->kind==CONES || m->kind==GAP))jump_clear=1;
            ++mark;granted=0;
            if(ride_checkpoint(course_assist,mark)){ride_anchor=mark;save_ride(mark);logged=1;}
        }
    }
    if(world_x>=FINISH){
        /* Stop the camera at the gate. A final ollie still has its
           normal arc and eases forward by at most 63 screen pixels.
           Never select a lighting stage beyond the last painted one. */
        if(air){if(speed)--speed;return;}
        action_end();save_ride_clear();
        chapter_state=TRANCE;timer=0;silence();road_caption(15);return;
    }
    uint8_t stage=ride_palette();
    if(stage!=palette_stage){road_light(stage);palette_stage=stage;}
    if(!air && before>=4032 && world_x<=5968 && before!=world_x && !(j&J_LEFT)){
        uint8_t from=road_height(before),to=road_height(world_x);
        if(to>from && speed>1)--speed;
        if(to<from && speed<FAST_SPEED)++speed;
    }
    music_request=district();
    /* Let the beat die away on the last fast roll. If Max brakes
       outside the gate, the clock keeps her company. */
    if(world_x<FINISH-96 || speed<ROLL_SPEED)music_tick();
}
uint8_t skate_pose(uint8_t j) BANKED {
    if(chapter_state==CRASH){
        if(impact==HIT_OVERHEAD && timer<3)return z?OLLIE:COAST;
        return timer<8?40:41;
    }
    if(chapter_state==TRANCE)return timer<21?BRAKE:timer<51?0:33;
    if(air)return air<=4?TUCK:OLLIE;
    if(tuck_time)return TUCK;
    if(j&J_LEFT)return BRAKE;
    if((j&J_RIGHT)&&push_time>16)return push_time>=28?PUSH:push_time>=22?EXTEND:SETTLE;
    return COAST;
}
