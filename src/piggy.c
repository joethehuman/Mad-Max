#pragma bank 134
#include "story_film.h"
#include "piggy.h"
#include "mind.h"
#include "campaign.h"
#include <string.h>

enum { HEARTS=3, FULL_HEALTH=3*HEARTS, FIRE_BAR=947, PULSE_TICKS=10, PULSE_SPEED=5 };
enum { CUE_JUMP, CUE_SHOVE, CUE_FOCUS, CUE_CATCH, CUE_THROW, CUE_HIT,
       CUE_DAMAGE, CUE_TELL, CUE_BREAK, CUE_DOOR, CUE_CLANG, CUE_DEFEAT, CUE_WAFFLE, CUE_VINE_PUNCH };
enum { LUNGE_HIT=1, SWEEP_HIT, FALL_HIT, BAR_CLEAR, WAFFLE_HEAL, PUNCH_HIT, LANDING_HIT };
enum { SCHOOL_CONTROLS=1, WAFFLE_NOTICE=2, DOOR_NOTICE=4 };
enum { BOSS_LEFT_MARK=27, BOSS_RIGHT_MARK=132, BOSS_FEET=118, ARENA_RIGHT=149,
       LEAP_FRAMES=42, BOLT_TELL_FRAMES=42, FALL_TELL_FRAMES=40, PUNCH_TELL_FRAMES=46 };
enum { BOLT_ATTACK, CEILING_ATTACK, PUNCH_ATTACK };
enum { VINE_EXTEND, VINE_HOLD, VINE_RETRACT, VINE_HOLD_FRAMES=50 };
enum { PATROL, REAR, CLINGER };

uint8_t pig_room, pig_health, pig_boss_phase, pig_boss_action, pig_boss_ticks, pig_phase_time;
uint8_t pig_boss_x, pig_boss_y, pig_boss_left, pig_vine_tip, pig_guard_contact;
uint8_t pig_y, pig_left, pig_pose, pig_invincible, pig_fx, pig_fx_ticks;
uint8_t pig_barrier, pig_intro, pig_outro, pig_door_open;
uint8_t pig_beat, pig_wave, pig_cause, pig_freeze, pig_encounter_live;
uint16_t pig_x, pig_camera, pig_barrier_x;
int16_t pig_sweep_x, pig_pulse_x;
uint8_t pig_pulse_y, pig_pulse_left, pig_pulse_live, pig_boss_hp, pig_drop_x, pig_drop_y, pig_drop_target, pig_crouch;
uint16_t pig_waffle_x;
uint8_t pig_waffle_y;
static uint8_t rafter, drops_left, next_attack;
static uint8_t punch_connected, vine_motion, leap_start;
static int8_t wall_push;
PigEnemy pig_enemies[ENEMY_LIMIT];
char pig_lines[2][21];
uint8_t pig_role;
uint8_t pig_dirty;

static int16_t fx, fy, vy;
static int8_t knock;
static uint8_t grounded, jump_buffer, cooldown, strike_gap, pulse_hits;
static uint8_t notices;
static uint8_t failure, paused, assist_room, damage_face;
static uint16_t walk_limit;
static const char *captions[2];
enum { RECOIL_AIR=16, RECOIL_PLANT=5 };
static uint8_t impact_height[ENEMY_LIMIT];

typedef struct {
    uint16_t first_x, second_x;
    uint8_t first_kind, second_kind, second_entry;
} Encounter;

/* Positions are absolute feet on the painted hallway floor. Each new pair
   has an unused stretch of floor between its territory and the next pair. */
static const Encounter bouts[]={
    {146,0,SMALL,0,PATROL}, {435,352,SMALL,SMALL,REAR},
    {818,FIRE_BAR,SMALL,SMALL,CLINGER},
    {163,0,GUARD,0,PATROL}, {605,675,SMALL,GUARD,PATROL},
    {1142,1096,GUARD,SMALL,REAR},
    {166,124,SMALL,SMALL,REAR}, {483,566,GUARD,GUARD,PATROL},
    {926,963,GUARD,SMALL,PATROL}, {1381,1431,GUARD,SMALL,PATROL}
};
static const uint8_t first_bout[]={0,3,6}, end_bout[]={3,6,10};

static uint16_t distance(int16_t a,int16_t b) {return a>b?a-b:b-a;}

static void effect(uint8_t graphic,uint8_t length,uint8_t sound) {
    pig_fx=graphic; pig_fx_ticks=length; pig_cue(sound);
}

static void enter(uint8_t room) {
    static const uint16_t exit_center[]={FIRE_BAR,1304,1496};
    static const uint16_t snack_x[]={460,684,792};
    static const uint8_t snack_y[]={87,86,108};
    pig_room=room;
    walk_limit=room<=DIRECT?exit_center[room]:ARENA_RIGHT;
    pig_waffle_x=room<=DIRECT?snack_x[room]:0;
    pig_waffle_y=room<=DIRECT?snack_y[room]:0;
    pig_x=room==BALLROOM?26:24; fx=pig_x<<4;
    pig_camera=0; fy=GROUND<<4; vy=0; pig_y=GROUND;
    pig_pose=ELEVEN_STAND; pig_left=0; grounded=1;
    pig_boss_phase=pig_phase_time=pig_guard_contact=0; pig_boss_action=BOSS_WAIT; pig_boss_ticks=32;
    pig_boss_x=BOSS_RIGHT_MARK;pig_boss_y=BOSS_FEET;pig_boss_left=1;
    pig_sweep_x=pig_boss_x;pig_crouch=0;rafter=255;drops_left=0;pig_boss_hp=9;
    next_attack=BOLT_ATTACK;wall_push=0;punch_connected=0;
    leap_start=pig_vine_tip=pig_boss_x;vine_motion=VINE_EXTEND;
    if(room==BALLROOM)pig_health=FULL_HEALTH;
    pig_invincible=pig_freeze=pig_fx_ticks=jump_buffer=cooldown=knock=0;
    pig_outro=pig_door_open=pig_cause=failure=strike_gap=pig_pulse_live=0;
    pig_barrier=0; pig_barrier_x=FIRE_BAR; pig_encounter_live=0;
    pig_wave=room<BALLROOM?first_bout[room]:10;
    notices=room==HALL?SCHOOL_CONTROLS:0;
    memset(pig_enemies,0,sizeof(pig_enemies));
    memset(captions,0,sizeof(captions));
    chapter_state=SCHOOL_STATE;
    pig_load();
}

static void collect_waffle(void) {
    if(!pig_waffle_x || pig_health==FULL_HEALTH || !pig_health)return;
    if(distance(pig_x,pig_waffle_x)>12 || pig_y+3<pig_waffle_y ||
       pig_y-(pig_crouch?14:26)>pig_waffle_y+6)return;
    pig_waffle_x=0;
    pig_health+=3;
    if(pig_health>FULL_HEALTH)pig_health=FULL_HEALTH;
    pig_cause=WAFFLE_HEAL;notices|=WAFFLE_NOTICE;
    pig_cue(CUE_WAFFLE);
}

static void damage(uint8_t cause, uint8_t from_left) {
    if(pig_invincible || !pig_health)return;
    --pig_health;
    pig_freeze=3; pig_invincible=60;
    knock=from_left?1:-1; damage_face=pig_left;
    cooldown=8; pig_cause=cause;
    effect(CRACK,9,CUE_DAMAGE);
    if(!pig_health)failure=1;
}

static void move(uint8_t j,uint8_t e) {
    if(wall_push)jump_buffer=0;
    else if(e&J_A)jump_buffer=5;
    else if(jump_buffer)--jump_buffer;
    if(grounded && jump_buffer){
        vy=-57; grounded=jump_buffer=0; pig_cue(CUE_JUMP);
    }
    if(!(j&J_A) && vy < -25 && vy > -52)vy=-25;
    int8_t dir=(j&J_RIGHT)?1:(j&J_LEFT)?-1:0;
    pig_crouch=grounded && (j&J_DOWN) && pig_invincible<=51 && !wall_push;
    int8_t speed=pig_crouch?0:pig_room==BALLROOM?18:13;
    if(wall_push){
        dir=wall_push;speed=88;pig_left=damage_face;
    }else if(pig_invincible>51){dir=knock;speed=28;pig_left=damage_face;}
    else if(dir)pig_left=dir<0;
    fx+=dir*speed;
    int16_t limit=walk_limit<<4;
    if(pig_barrier)limit=(FIRE_BAR-13)<<4;
    /* A planted guard fills its visible shoulder width. Eleven can
       retreat, jump its body or pass once it commits and skids. */
    if(pig_room!=BALLROOM && pig_y>106 && !pig_invincible){
        for(uint8_t i=0;i<ENEMY_LIMIT;++i){
            const PigEnemy *a=&pig_enemies[i];
            if(!a->hp || a->kind!=GUARD || a->action!=WINDUP)continue;
            int16_t stop=(a->x+(a->left?-12:12))*16;
            if(a->left && dir>0 && (int16_t)pig_x<=a->x-11 && fx>stop)fx=stop;
            if(!a->left && dir<0 && (int16_t)pig_x>=a->x+11 && fx<stop)fx=stop;
        }
    }
    if(fx<10*16)fx=10*16;
    if(fx>limit)fx=limit;
    if(wall_push && (fx==10*16 || fx==limit))wall_push=0;
    pig_x=fx>>4;
    fy+=vy;
    if(vy<60)vy+=3;
    if(fy>=GROUND*16){fy=GROUND*16;vy=0;grounded=1;}
    pig_y=fy>>4;
    if(wall_push || pig_invincible>51)pig_pose=ELEVEN_HURT;
    else if(pig_crouch)pig_pose=ELEVEN_CROUCH;
    else if(pig_fx_ticks && pig_fx==SWISH)pig_pose=ELEVEN_SHOVE;
    else if(!grounded)pig_pose=ELEVEN_JUMP;
    else if(dir)pig_pose=(pig_beat&8)?ELEVEN_STEP:ELEVEN_STRIDE;
    else pig_pose=ELEVEN_STAND;
}

static void spawn(uint8_t slot,uint16_t x,uint8_t kind,uint8_t entry) {
    PigEnemy *a=&pig_enemies[slot];
    a->x=x; a->y=GROUND; a->kind=kind; a->hp=kind==GUARD?3:1; a->left=1; a->flash=0;
    a->action=entry==CLINGER?CLING:entry==REAR?DORMANT:CHARGE;
    a->timer=slot?14:0;
    if(entry==CLINGER)pig_barrier=1;
}

static void begin_bout(void) {
    if(pig_encounter_live || pig_wave>=end_bout[pig_room])return;
    const Encounter *w=&bouts[pig_wave];
    if(pig_x+100<w->first_x)return;
    memset(pig_enemies,0,sizeof(pig_enemies));
    spawn(0,w->first_x,w->first_kind,PATROL);
    if(w->second_x)spawn(1,w->second_x,w->second_kind,w->second_entry);
    pig_encounter_live=1;
}

/* A psychic hit lifts the feet, carries the body backward, then gives
   a surviving guard a planted beat to face Eleven before charging. */
static void recoil_tick(PigEnemy *a,uint8_t slot) {
    static const uint8_t lift[RECOIL_AIR]={4,8,11,14,16,17,18,18,18,17,15,13,10,7,4,0};
    uint8_t frame=RECOIL_AIR+RECOIL_PLANT-a->timer;
    if(frame<RECOIL_AIR){
        uint8_t carry=(impact_height[slot]*(RECOIL_AIR-1-frame))>>4;
        a->y=GROUND-lift[frame]-carry;
        int8_t speed=frame<4?3:frame<12?2:1;
        a->x+=a->left?speed:-speed;
        int16_t edge=pig_widths[pig_room]-10;
        if(a->x<10)a->x=10;
        if(a->x>edge)a->x=edge;
    }
    if(!--a->timer && a->hp){
        a->left=pig_x<a->x;
        a->action=CHARGE;
        a->timer=9;
    }
}

/* Both enemies may pursue; space the committed attacks so a player can turn. */
static void enemy_tick(void) {
    if(!pig_encounter_live)return;
    uint8_t busy=0;
    if(strike_gap)--strike_gap;
    for(uint8_t n=0;n<ENEMY_LIMIT;++n){
        PigEnemy *a=&pig_enemies[n];
        if(a->flash)--a->flash;
        if(a->action==STAGGER && a->timer){
            recoil_tick(a,n);
            busy=1;
            continue;
        }
        if(!a->hp)continue;
        busy=1;
        int16_t gap=(int16_t)pig_x-a->x;
        uint16_t dist=distance(a->x,pig_x);
        if(a->timer)--a->timer;
        if(a->action==DORMANT){
            if(gap>=18){
                a->action=EMERGE;a->timer=12;a->left=0;a->y=112;
                pig_cue(CUE_TELL);
            }
            continue;
        }
        if(a->action==EMERGE){
            if(!(a->timer&1))++a->x;
            a->y=GROUND-(a->timer*2/3);
            if(!a->timer)a->action=CHARGE;
            continue;
        }
        if(a->action==CLING)continue;
        switch(a->action){
        case CHARGE:
        case APPROACH:{
            a->left=gap<0;
            uint8_t dog=a->kind==SMALL;
            uint8_t visible=a->x>=(int16_t)pig_camera+5 && a->x<(int16_t)pig_camera+154;
            if(visible && dist<=(dog?62:47) && !a->timer && !strike_gap){
                a->action=WINDUP;a->timer=dog?16:25;
                strike_gap=dog?40:46;pig_cue(CUE_TELL);
            }else if(dist>18){
                int8_t stride=(dog || a->action==CHARGE || dist>72)?2:1;
                a->x+=a->left?-stride:stride;
            }
            break;
        }
        case WINDUP:
            if(!a->timer){a->action=ATTACK;a->timer=a->kind==GUARD?17:28;}
            break;
        case ATTACK:
            if(a->kind==SMALL){
                static const uint8_t pounce[]={0,4,8,13,18,21,24,25,26,26,26,26,26,26,26,26,26,26,26,25,24,22,19,16,12,8,5,2};
                a->y=GROUND-pounce[a->timer];
            }
            int8_t speed=a->kind==SMALL?4:3;
            a->x+=a->left?-speed:speed;
            if(a->x<10)a->x=10;
            if(a->x>=(int16_t)pig_widths[pig_room]-9)a->x=pig_widths[pig_room]-10;
            if(distance(a->x,pig_x)<=11){
                uint8_t bite=a->y-(a->kind==SMALL?7:12);
                if(bite+4>=pig_y-(pig_crouch?17:31) && bite<=pig_y+2)
                    damage(LUNGE_HIT,!a->left);
            }
            if(!a->timer){a->y=GROUND;a->action=RECOVER;a->timer=a->kind==GUARD?33:22;}
            break;
        case RECOVER:
            if(!a->timer){a->action=APPROACH;a->timer=6;}
            break;
        }
    }
    if(!busy){pig_encounter_live=0;++pig_wave;}
}

static void rescue(void) {
    pig_pose=ELEVEN_STAND;pig_left=0;
    pig_boss_phase=4;pig_boss_action=BOSS_DOWN;pig_boss_ticks=RELEASE_END;
    pig_door_open=pig_outro=1; pig_cue(CUE_BREAK);
    save_piggy(0,1);
}

/* The ripple moves independently of Eleven once it leaves her palm.
   A target can be struck only once by each wave, including at point blank. */
static void cast_pulse(void) {
    pig_pulse_left=pig_left;
    pig_pulse_x=pig_x+(pig_left?-7:7);
    pig_pulse_y=pig_y-(pig_crouch?9:16);
    pig_pulse_live=PULSE_TICKS+1;
    pulse_hits=0;cooldown=20;
    effect(SWISH,7,CUE_SHOVE);pig_pose=pig_crouch?ELEVEN_CROUCH:ELEVEN_SHOVE;
}

static void pulse_tick(void) {
    if(!pig_pulse_live)return;
    if(!--pig_pulse_live)return;
    pig_pulse_x+=pig_pulse_left?-PULSE_SPEED:PULSE_SPEED;
    if(pig_room==BALLROOM){
        uint8_t palm_contact=pig_pulse_live==PULSE_TICKS && distance(pig_x,pig_boss_x)<=8;
        if((distance(pig_pulse_x,pig_boss_x)>9 && !palm_contact) ||
           pig_pulse_y+5<pig_boss_y-30 || pig_pulse_y>pig_boss_y+4)return;
        pig_pulse_live=0;
        if(pig_boss_action!=BOSS_OPEN){
            if(!pig_phase_time){
                pig_guard_contact=1;pig_phase_time=4;pig_cue(CUE_CLANG);
            }
            return;
        }
        --pig_boss_hp;pig_guard_contact=0;pig_phase_time=9;pig_freeze=3;
        if(!pig_boss_hp){rescue();return;}
        pig_cue(CUE_HIT);
        if(pig_boss_hp==6 || pig_boss_hp==3){
            ++pig_boss_phase;
            pig_boss_action=BOSS_REEL;pig_boss_ticks=24;
            pig_cue(CUE_BREAK);
        }
        return;
    }
    for(uint8_t i=0;i<ENEMY_LIMIT;++i){
        PigEnemy *a=&pig_enemies[i];
        if(!a->hp || (pulse_hits&(1u<<i)) || a->action==DORMANT)continue;
        /* A monster touching the casting hand can be inside the first ripple. */
        if(distance(pig_pulse_x,a->x)>10 &&
           !(pig_pulse_live==PULSE_TICKS && distance(pig_x,a->x)<=8))continue;
        uint8_t feet=a->action==CLING?108:a->y;
        uint8_t tall=a->kind==GUARD?30:19;
        if(pig_pulse_y+7<feet-tall || pig_pulse_y>feet+2)continue;
        pulse_hits|=1u<<i;
        if(a->action==CLING){pig_barrier=0;pig_cause=BAR_CLEAR;notices|=DOOR_NOTICE;}
        impact_height[i]=GROUND-feet;
        --a->hp;a->action=STAGGER;a->left=!pig_pulse_left;
        a->timer=RECOIL_AIR+RECOIL_PLANT;a->flash=8;
        pig_freeze=3;pig_cue(a->hp?CUE_HIT:CUE_DEFEAT);
    }
}

static void boss_opening(void) {
    pig_boss_action=BOSS_OPEN;pig_boss_ticks=94;
    pig_cue(CUE_FOCUS);
}

static void drop_tell(void) {
    /* Six overhead anchor points line up with the actual falling vines.
       Lock the warning to one lane, then let the player sidestep its tip. */
    uint8_t lane=(pig_x-8)/24;
    if(lane>5)lane=5;
    if(lane==rafter){
        if(lane==0 || (lane<5 && !pig_left))++lane;
        else --lane;
    }
    rafter=lane;pig_drop_target=20+24*lane;
    pig_drop_x=pig_drop_target;pig_drop_y=20;
    pig_boss_action=FALL_TELL;pig_boss_ticks=FALL_TELL_FRAMES;pig_cue(CUE_TELL);
}

static void begin_attack(void) {
    pig_boss_left=pig_boss_x>80;
    switch(next_attack){
    case BOLT_ATTACK:
        pig_boss_action=SWEEP_TELL;pig_boss_ticks=BOLT_TELL_FRAMES;
        pig_cue(CUE_TELL);next_attack=CEILING_ATTACK;
        break;
    case CEILING_ATTACK:
        drops_left=pig_boss_hp<=3?2:1;drop_tell();next_attack=PUNCH_ATTACK;
        break;
    case PUNCH_ATTACK:
        pig_boss_action=PUNCH_TELL;pig_boss_ticks=PUNCH_TELL_FRAMES;
        pig_cue(CUE_TELL);next_attack=BOLT_ATTACK;
        break;
    }
}

static void cross_floor(void) {
    /* A leap from the punch anchor also covers the short distance back to
       the normal takeoff mark. The first 17 ticks absorb that extra run. */
    static const uint8_t rise[]={
        0,5,10,15,19,23,27,31,34,37,40,43,45,47,49,50,52,53,53,54,54,54
    };
    uint8_t elapsed=LEAP_FRAMES-pig_boss_ticks;
    uint8_t advance=2*elapsed+(elapsed>>1);
    if(leap_start==10 || leap_start==ARENA_RIGHT)advance+=elapsed<17?elapsed:17;
    pig_boss_x=pig_boss_left?leap_start-advance:leap_start+advance;
    pig_boss_y=BOSS_FEET-rise[elapsed<=LEAP_FRAMES/2?elapsed:pig_boss_ticks];
    /* The first six ticks let a close counterattacker slip under the leap.
       Only an airborne Eleven can meet his chest and tucked knees. */
    if(elapsed>6 && !grounded && distance(pig_boss_x,pig_x)<=8 &&
       pig_y-25<=pig_boss_y-4 && pig_y-3>=pig_boss_y-23)
        damage(LANDING_HIT,pig_x>=pig_boss_x);
    if(!pig_boss_ticks){
        if(distance(pig_boss_x,pig_x)<=12 && pig_y>106)
            damage(LANDING_HIT,pig_x>=pig_boss_x);
        pig_boss_left=pig_boss_x>80;
        pig_boss_action=BOSS_WAIT;pig_boss_ticks=20;
        pig_cue(CUE_HIT);
    }
}

static uint8_t shoe_y(void) {
    /* The tucked jump cel ends on row 25 of 32; all other soles end on 31. */
    return pig_y-(pig_pose==ELEVEN_JUMP?7:1);
}

static void punch(void) {
    int8_t direction=pig_boss_left?-1:1;
    int16_t tip=pig_vine_tip;
    if(vine_motion==VINE_EXTEND){
        tip+=direction*4;
        if(tip<=0 || tip>=159){
            tip=direction<0?0:159;
            vine_motion=VINE_HOLD;pig_boss_ticks=VINE_HOLD_FRAMES;
        }
    }else if(vine_motion==VINE_HOLD){
        if(!pig_boss_ticks)vine_motion=VINE_RETRACT;
    }else{
        tip-=direction*8;
        if((direction<0 && tip>=pig_boss_x) || (direction>0 && tip<=pig_boss_x)){
            pig_vine_tip=pig_boss_x;boss_opening();return;
        }
    }
    pig_vine_tip=tip;
    /* The stalk spans y=90..97. The grounded crouch begins at y=98.
       On descent, the tucked shoe must meet the stalk before a hit registers. */
    uint8_t left=pig_boss_left?pig_vine_tip:pig_boss_x;
    uint8_t right=pig_boss_left?pig_boss_x:pig_vine_tip;
    if(!punch_connected && !pig_invincible && !pig_crouch && shoe_y()>=90 &&
       pig_x+4>=left && pig_x-4<=right){
        damage(PUNCH_HIT,!pig_boss_left);
        wall_push=direction;punch_connected=1;
    }
}

static void boss_tick(void) {
    if(pig_phase_time)--pig_phase_time;
    if(pig_boss_ticks)--pig_boss_ticks;
    switch(pig_boss_action){
    case BOSS_WAIT:
        if(!pig_boss_ticks)begin_attack();
        break;
    case SWEEP_TELL:
        if(!pig_boss_ticks){
            pig_boss_action=SWEEP;
            pig_sweep_x=pig_boss_x+(pig_boss_left?-12:12);
            pig_cue(CUE_THROW);
        }
        break;
    case SWEEP:
        pig_sweep_x+=pig_boss_left?-2:2;
        if(distance(pig_sweep_x,pig_x)<=8 && shoe_y()>=110-((pig_beat>>2)&1))
            damage(SWEEP_HIT,!pig_boss_left);
        if(pig_sweep_x < -8 || pig_sweep_x>168)boss_opening();
        break;
    case FALL_TELL:
        if(!pig_boss_ticks){pig_boss_action=CEILING_FALL;pig_cue(CUE_THROW);}
        break;
    case CEILING_FALL:
        pig_drop_y+=3;
        if(distance(pig_drop_x,pig_x)<=8 && pig_drop_y>=pig_y-(pig_crouch?14:27) &&
           pig_drop_y<=pig_y+4)damage(FALL_HIT,pig_x>=pig_drop_x);
        if(pig_drop_y>=122){
            if(drops_left){--drops_left;drop_tell();}
            else boss_opening();
        }
        break;
    case PUNCH_TELL:
        if(pig_boss_left && pig_boss_x<ARENA_RIGHT)++pig_boss_x;
        if(!pig_boss_left && pig_boss_x>10)--pig_boss_x;
        if(!pig_boss_ticks){
            punch_connected=0;vine_motion=VINE_EXTEND;pig_vine_tip=pig_boss_x;
            pig_boss_action=WALL_PUNCH;pig_cue(CUE_VINE_PUNCH);
        }
        break;
    case WALL_PUNCH:
        punch();break;
    case BOSS_OPEN:
    case BOSS_REEL:
        if(!pig_boss_ticks){
            pig_boss_left=pig_boss_x>80;
            leap_start=pig_boss_x;
            pig_boss_action=LEAP_TELL;pig_boss_ticks=30;pig_cue(CUE_TELL);
        }
        break;
    case LEAP_TELL:
        if(!pig_boss_ticks){pig_boss_action=BOSS_LEAP;pig_boss_ticks=LEAP_FRAMES;pig_cue(CUE_JUMP);}
        break;
    case BOSS_LEAP:
        cross_floor();break;
    }
}

static void safe_marker(void) {
    if(!course_assist || pig_room==BALLROOM || (course_assist==MODE_MEDIUM && pig_room!=CLASSROOM))return;
    assist_room=pig_room;
    PigCheckpoint p;
    memset(&p,0,sizeof(p));
    p.anchor=pig_room==CLASSROOM?PIG_CLASS_START:PIG_WEST_START;
    p.vitals=HEARTS; /* The battery format records full hearts. */
    save_pig_checkpoint(&p);
}

static void camera_follow(void) {
    uint16_t max=pig_widths[pig_room]-160;
    uint16_t desired=pig_x>63?pig_x-63:0;
    pig_camera=desired>max?max:desired;
}

static void school_text(uint8_t role,const char *first,const char *second) {
    if(role!=pig_role){pig_role=role;pig_dirty=1;}
    const char *labels[]={first,second};
    for(uint8_t i=0;i<2;++i){
        if(captions[i]==labels[i])continue;
        captions[i]=labels[i];strcpy(pig_lines[i],labels[i]);pig_dirty=1;
    }
}

static uint8_t school_prompt(uint8_t role,const char *text) {
    field_prompt(role,text,"");
    pig_dirty=1;
    pig_draw();
    uint8_t keys=field_wait();
    pig_dirty=1;
    return keys;
}

static uint8_t read_notices(uint8_t last) {
    if(notices&SCHOOL_CONTROLS)last=school_prompt(FIELD_ACTION,"a JUMP    b PUSH");
    if(notices&WAFFLE_NOTICE)last=school_prompt(FIELD_ELEVEN,"EGGO!");
    if(notices&DOOR_NOTICE)last=school_prompt(FIELD_ACTION,"FIRE DOOR OPEN");
    notices=0;
    return last;
}

/* Display the actual open-door gym, native Eleven and approved Max cameo.
   No combat setup, chapter-start, journal, checkpoint, score or boss tick.
   This is called only when Ch4 begins independently, never after a live or
   pending Ch3 handoff, and never for the already-earned Ch4 closing film. */
void piggy_release_recap(void) BANKED {
    if (story_play(STORY_RELEASE, J_A | J_START | J_RIGHT, 76)) {
        pig_outro=0;
        return;
    }
    uint8_t last;
    pig_room=BALLROOM;pig_camera=0;pig_x=62;pig_left=pig_intro=0;
    pig_pose=ELEVEN_STAND;
    pig_health=RECAP_NO_HEARTS;pig_door_open=pig_outro=1;
    pig_boss_phase=4;pig_boss_action=BOSS_DOWN;
    pig_load();
    memset(captions,0,sizeof(captions));
    school_text(FIELD_ACTION,"","");
    pig_dirty=7;
    last=joypad();
    /* Faster cold loads buy two visible exit fields without moving the
       original automatic course handoff; late fresh edges remain immediate. */
    for(uint8_t tick=0;tick<125;++tick){
        uint8_t keys=joypad();
        if(tick>=76 && ((keys&~last)&(J_A|J_START|J_RIGHT)))break;
        last=keys;
        pig_boss_ticks=RELEASE_END-RELEASE_LAND-tick;
        if(!tick)last=school_prompt(FIELD_ELEVEN,"MAX. RUN!");
        else pig_draw();
    }
    pig_outro=0;
}

uint8_t piggy_play(uint8_t entry) BANKED {
    uint8_t start=HALL;
    assist_room=HALL;
    if(entry==PIG_CONTINUE && course_assist && !dev_mode && saves[active_slot].cleared==2){
        uint8_t anchor=pig_checkpoints[active_slot].anchor;
        if(anchor>=PIG_WEST_START || (saves[active_slot].flags&PIG_GYM_SAVE))start=course_assist==MODE_MEDIUM?CLASSROOM:DIRECT;
        else if(anchor>=PIG_CLASS_START)start=CLASSROOM;
        assist_room=start;
    }
    if(entry==PIG_RELEASE)start=BALLROOM;
    pig_health=FULL_HEALTH;paused=pig_beat=0;
    pig_intro=start==HALL && entry!=PIG_RELEASE;
    if (pig_intro && story_play(STORY_SCHOOL, J_A | J_START, 24)) pig_intro=0;
    enter(start);
    if(entry==PIG_RELEASE){
        pig_door_open=pig_outro=1;pig_boss_phase=4;
        pig_boss_action=BOSS_DOWN;pig_boss_ticks=RELEASE_END;
    }
    uint8_t last=joypad();
    for(;;){
        if(pig_intro){
            last=school_prompt(FIELD_ELEVEN,"MAX?");
            pig_intro=0;
        }
        if(!paused && !failure && !pig_outro)last=read_notices(last);
        uint8_t j=joypad(), e=j&~last;
        last=j;
        if(pig_outro){
            if (story_play(STORY_RELEASE, 0, 0)) { silence(); return 1; }
            /* Give Max a clear landing and an unobstructed run to the right. */
            if(pig_x>100 && pig_boss_ticks>RELEASE_END-RELEASE_LAND){
                pig_x-=pig_x==101?1:2;
                pig_left=1;pig_pose=(pig_boss_ticks&4)?ELEVEN_STEP:ELEVEN_STRIDE;
            }else{
                pig_left=0;pig_pose=ELEVEN_STAND;
            }
            if(!--pig_boss_ticks){silence();return 1;}
            if(pig_boss_ticks==RELEASE_END-RELEASE_LAND)last=school_prompt(FIELD_ELEVEN,"MAX. RUN!");
        }else if(failure){
            if(e&J_A){pig_health=FULL_HEALTH;enter(course_assist?assist_room:HALL);continue;}
            if(e&J_B)return 0;
        }else if(paused){
            if(e&J_B)return 0;
            if(e&J_START)paused=0;
        }else if(e&J_START){paused=1;silence();}
        else if(pig_freeze)--pig_freeze;
        /* The previous draw presented Eleven at the center of the doorway. */
        else if(pig_room<=DIRECT && pig_x==walk_limit && grounded && pig_wave>=end_bout[pig_room]){
            enter(pig_room==DIRECT?BALLROOM:pig_room+1);
            safe_marker();
        }
        else{
            ++pig_beat;
            if(pig_fx_ticks)--pig_fx_ticks;
            if(pig_invincible)--pig_invincible;
            if(cooldown)--cooldown;
            move(j,e);
            if(pig_room!=BALLROOM)begin_bout();
            if((j&J_B) && !cooldown && !wall_push)cast_pulse();
            pulse_tick();
            if(!pig_outro){
                if(pig_room==BALLROOM)boss_tick();
                else{
                    enemy_tick();
                    collect_waffle();
                }
            }
            camera_follow();
            pig_score();
        }
        if(paused)school_text(FIELD_PAUSE,"s  RESUME","b  RETURN TO TITLE");
        else if(failure)school_text(FIELD_RETRY,"ELEVEN FELL","a CONTINUE    b QUIT");
        else if(!pig_outro && pig_room==BALLROOM && pig_boss_action==BOSS_OPEN)school_text(FIELD_ACTION,"b  PUSH VECNA","");
        else if(!pig_outro && pig_x==walk_limit && pig_encounter_live)school_text(FIELD_ACTION,"CLEAR THE HALL","");
        else school_text(FIELD_ACTION,"","");
        pig_draw();
    }
}
