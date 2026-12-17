#pragma bank 134
#include "score.h"
#include "music.h"
#include "story_film.h"
#include "piggy.h"
#include "mind.h"
#include "campaign.h"
#include "pig_stage.h"
#include <string.h>

enum { WAFFLE_COUNT=3, WAFFLE_HP=3, FULL_HEALTH=WAFFLE_HP*WAFFLE_COUNT, PULSE_TICKS=10, PULSE_SPEED=5 };
enum { GYM_PULSE_TICKS=28, PROTECTION_TICKS=60, PUSH_RECOVERY=20, HIT_RECOVERY=30 };
enum { LUNGE_HIT=1, SWEEP_HIT, FALL_HIT, WAFFLE_HEAL, PUNCH_HIT, LANDING_HIT, BODY_HIT };
enum { BOSS_LEFT_MARK=17, BOSS_RIGHT_MARK=143, BOSS_FEET=118, ARENA_RIGHT=149,
       BODY_GAP=14, SAFE_GAP=22, LEAP_FRAMES=42, BOLT_TELL_FRAMES=42, FALL_TELL_FRAMES=40, PUNCH_TELL_FRAMES=46 };
enum { BOLT_ATTACK, CEILING_ATTACK, PUNCH_ATTACK };
enum { VINE_EXTEND, VINE_HOLD, VINE_RETRACT, VINE_HOLD_FRAMES=50 };
enum { PATROL, REAR, FRONT, SILL };

uint8_t pig_room, pig_health, pig_boss_phase, pig_boss_action, pig_boss_ticks, pig_phase_time;
uint8_t pig_boss_x, pig_boss_y, pig_boss_left, pig_vine_tip, pig_guard_contact;
uint8_t pig_y, pig_left, pig_pose, pig_invincible, pig_fx, pig_fx_ticks;
uint8_t pig_outro, pig_door_open;
uint8_t pig_beat, pig_wave, pig_cause, pig_freeze, pig_encounter_live;
uint16_t pig_x, pig_camera;
int16_t pig_sweep_x, pig_pulse_x;
uint8_t pig_pulse_y, pig_pulse_left, pig_pulse_live, pig_boss_hp, pig_drop_x, pig_drop_y, pig_drop_target, pig_crouch;
uint16_t pig_waffle_x;
uint8_t pig_waffle_y;
static uint8_t rafter, drops_left, next_attack;
static uint8_t punch_connected, vine_motion, leap_start;
/* Keep the former hit latch's one-byte footprint and startup timing. */
int8_t pig_exit_inset;
static uint8_t body_contact;
static int8_t wall_push;
PigEnemy pig_enemies[ENEMY_LIMIT];
uint8_t pig_strip;
uint8_t pig_dirty;

static int16_t fx, fy, vy;
static int8_t knock;
static uint8_t grounded, jump_buffer, cooldown, strike_gap, pulse_hits;
static uint8_t failure, paused, assist_room, damage_face;
static uint16_t walk_limit;
enum { RECOIL_AIR=16, RECOIL_PLANT=5 };
static uint8_t impact_height[ENEMY_LIMIT];

typedef struct {
    uint16_t first_x, second_x;
    uint8_t first_kind, second_kind, first_entry, second_entry;
} Encounter;

/* Leave room for the next tell after each fight. The three ambushes
   use the actual AV, Art and Club doorways, even after trimming bays. */
static const Encounter bouts[]={
    {155,0,SMALL,0,PATROL,PATROL}, {AV_DOOR+69,AV_DOOR,SMALL,SMALL,PATROL,REAR},
    {529,CLASS_DOOR,SMALL,SMALL,PATROL,FRONT},
    {161,0,GUARD,0,PATROL,PATROL}, {388,544,GUARD,SMALL,PATROL,SILL},
    {ART_DOOR+55,ART_DOOR,SMALL,SMALL,PATROL,REAR},
    {201,CLUB_DOOR,SMALL,SMALL,SILL,REAR},
    {382,458,SMALL,SMALL,PATROL,PATROL}, {620,0,GUARD,0,PATROL,PATROL},
    {864,965,GUARD,SMALL,PATROL,SILL}
};
static const uint8_t first_bout[]={0,3,6}, end_bout[]={3,6,10};

static uint16_t distance(int16_t a,int16_t b) {return a>b?a-b:b-a;}

static void effect(uint8_t graphic,uint8_t length,uint8_t sound) {
    pig_fx=graphic; pig_fx_ticks=length; pig_cue(sound);
}

static void enter(uint8_t room) {
    static const uint16_t exit_center[]={CLASS_DOOR,GYM_DOOR,DANCE_DOOR};
    static const uint16_t snack_x[]={BENCH,DESK,TROPHIES};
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
    pig_sweep_x=PIG_NO_SWEEP;pig_crouch=0;rafter=255;drops_left=0;pig_boss_hp=9;
    next_attack=BOLT_ATTACK;wall_push=0;punch_connected=body_contact=0;
    leap_start=pig_vine_tip=pig_boss_x;vine_motion=VINE_EXTEND;
    if(room==HALL || room==BALLROOM)pig_beat=0;
    if(room==BALLROOM){
        pig_health=FULL_HEALTH;
        pig_drop_x=pig_drop_y=pig_drop_target=0;
    }
    pig_pulse_x=pig_pulse_y=pig_pulse_left=pulse_hits=0;
    pig_invincible=pig_freeze=pig_fx_ticks=jump_buffer=cooldown=knock=0;
    pig_outro=pig_door_open=pig_cause=failure=strike_gap=pig_pulse_live=0;
    pig_encounter_live=0;
    pig_wave=room<BALLROOM?first_bout[room]:10;
    memset(pig_enemies,0,sizeof(pig_enemies));
    pig_strip=PIG_NO_STRIP;
    chapter_state=SCHOOL_STATE;
    pig_load();
    pig_score_start();
}

static void collect_waffle(void) {
    if(!pig_waffle_x || pig_health==FULL_HEALTH || !pig_health)return;
    if(distance(pig_x,pig_waffle_x)>12 || pig_y+3<pig_waffle_y ||
       pig_y-(pig_crouch?14:26)>pig_waffle_y+6)return;
    pig_waffle_x=0;
    pig_health+=WAFFLE_HP;
    if(pig_health>FULL_HEALTH)pig_health=FULL_HEALTH;
    pig_cause=WAFFLE_HEAL;
    pig_cue(CUE_WAFFLE);
}

static void damage(uint8_t cause, uint8_t from_left) {
    if(pig_invincible || !pig_health)return;
    --pig_health;
    pig_freeze=3; pig_invincible=PROTECTION_TICKS;
    knock=from_left?1:-1; damage_face=pig_left;
    cooldown=8; pig_cause=cause;
    effect(CRACK,9,CUE_DAMAGE);
    if(!pig_health)failure=1;
}

/* A close counter and the first steps under a leap are safe. A deliberate
   run into a planted opponent costs one hit. Re-arm on a new approach,
   never just because the damage timer expired under a held direction. */
static void boss_space(int8_t dir) {
    if(pig_boss_action==BOSS_LEAP){body_contact=0;return;}
    int8_t inward=pig_boss_left?1:-1;
    if(dir!=inward && !pig_invincible)body_contact=0;
    uint8_t solid=pig_boss_action!=BOSS_OPEN && pig_boss_action!=BOSS_REEL &&
                  pig_boss_action!=LEAP_TELL && !pig_invincible && !body_contact;
    /* A landing can leave Eleven on the short side of a corner. Move her
       back onto the stage in small steps, even during invulnerability. */
    uint8_t gap=solid?BODY_GAP:SAFE_GAP;
    if(pig_boss_left){
        int16_t edge=(pig_boss_x-gap)*16;
        if(fx<=edge)return;
        int16_t slide=(pig_x-4)*16;
        fx=slide>edge?slide:edge;
    }else{
        int16_t edge=(pig_boss_x+gap)*16;
        if(fx>=edge)return;
        int16_t slide=(pig_x+4)*16;
        fx=slide<edge?slide:edge;
    }
    if(solid && dir==inward && (grounded || pig_y>=98)){
        body_contact=1;
        damage(BODY_HIT,!pig_boss_left);
    }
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
    int8_t speed=pig_crouch?0:pig_room==BALLROOM?18:17;
    if(wall_push){
        dir=wall_push;speed=88;pig_left=damage_face;
    }else if(pig_invincible>51){dir=knock;speed=28;pig_left=damage_face;}
    else if(dir)pig_left=dir<0;
    fx+=dir*speed;
    int16_t limit=walk_limit<<4;
    /* A planted guard fills its visible shoulder width. Eleven can
       retreat, jump its body or pass once it commits and skids. */
    if(pig_room!=BALLROOM && pig_y>106 && !pig_invincible){
        for(uint8_t i=0;i<ENEMY_LIMIT;++i){
            const PigEnemy *a=&pig_enemies[i];
            if(!a->hp || a->kind!=GUARD ||
               (a->action!=WINDUP && a->action!=APPROACH && a->action!=CHARGE))continue;
            int16_t stop=(a->x+(a->left?-22:22))*16;
            if(a->left && dir>0 && (int16_t)pig_x<=a->x-21 && fx>stop)fx=stop;
            if(!a->left && dir<0 && (int16_t)pig_x>=a->x+21 && fx<stop)fx=stop;
        }
    }
    if(pig_room==BALLROOM)boss_space(dir);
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
    else if(!grounded)pig_pose=ELEVEN_JUMP;
    else if(pig_fx_ticks && pig_fx==SWISH)pig_pose=ELEVEN_SHOVE;
    else if(dir)pig_pose=(pig_beat&8)?ELEVEN_STEP:ELEVEN_STRIDE;
    /* Keep the arm out while a long push is still travelling. Otherwise
       a planted Eleven can flash back to idle just before the final hit. */
    else if(pig_room==BALLROOM && pig_pulse_live && pig_pulse_left==pig_left && pig_fx==SWISH)
        pig_pose=ELEVEN_SHOVE;
    else pig_pose=ELEVEN_STAND;
}

static void spawn(uint8_t slot,uint16_t x,uint8_t kind,uint8_t entry) {
    PigEnemy *a=&pig_enemies[slot];
    a->x=x; a->y=GROUND; a->kind=kind; a->hp=kind==GUARD?3:1; a->left=entry!=REAR; a->flash=0;
    a->action=(entry==REAR || entry==FRONT)?DORMANT:CHARGE;
    a->timer=slot?14:0;
    if(entry==SILL){
        a->action=PERCH;a->timer=0;
        a->y=pig_room==CLASSROOM?80:81;
    }
}

static void begin_bout(void) {
    if(pig_encounter_live || pig_wave>=end_bout[pig_room])return;
    const Encounter *w=&bouts[pig_wave];
    if(pig_x+100<w->first_x)return;
    memset(pig_enemies,0,sizeof(pig_enemies));
    spawn(0,w->first_x,w->first_kind,w->first_entry);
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
            /* The classroom ends the hall. Step out as the door comes
               into view. Rear ambushes still wait for Eleven to pass. */
            if(gap>=(a->left?-76:18)){
                a->action=EMERGE;a->timer=12;a->y=112;
                pig_cue(CUE_TELL);
            }
            continue;
        }
        if(a->action==EMERGE){
            if(!(a->timer&1))a->x+=a->left?-1:1;
            a->y=GROUND-(a->timer*2/3);
            if(!a->timer)a->action=CHARGE;
            continue;
        }
        if(a->action==PERCH){
            /* Give a visible sill dog time to coil before it dives. A long
               chase can leave the window behind Eleven. Pursue on foot
               in that case so she never has to hunt an offscreen dog. */
            if(a->x+12<(int16_t)pig_camera && !a->timer){
                a->action=APPROACH;a->timer=12;a->y=GROUND;a->left=0;continue;
            }
            if(gap < -82 && !a->timer)continue;
            if(!a->timer){
                if(strike_gap)continue;
                a->left=gap<0;
                a->timer=course_assist==MODE_HARD?24:course_assist==MODE_EASY?42:32;
                strike_gap=a->timer+38;pig_cue(CUE_TELL);
            }else if(a->timer==1){
                a->action=DIVE;a->timer=36;pig_cue(CUE_THROW);
            }
            continue;
        }
        switch(a->action){
        case CHARGE:
        case APPROACH:{
            a->left=gap<0;
            uint8_t dog=a->kind==SMALL;
            uint8_t visible=a->x>=(int16_t)pig_camera+5 && a->x<(int16_t)pig_camera+154;
            if(visible && dist<=(dog?62:47) && !a->timer && !strike_gap){
                a->action=WINDUP;a->timer=dog?21:33;
                if(course_assist==MODE_EASY)a->timer+=7;
                if(course_assist==MODE_HARD)a->timer-=5;
                strike_gap=a->timer+(dog?36:32);pig_cue(CUE_TELL);
            }else if(dist>(dog?20:34)){
                int8_t stride=dist>72?3:(dog || a->action==CHARGE)?2:1;
                a->x+=a->left?-stride:stride;
            }
            break;
        }
        case WINDUP:
            if(!a->timer){a->action=ATTACK;a->timer=a->kind==GUARD?19:28;}
            break;
        case DIVE:
        case ATTACK:
            if(a->action==DIVE){
                uint8_t t=a->timer;
                a->y=t>=10?94-((t-10)>>1):GROUND-(t*3);
            }else if(a->kind==SMALL){
                static const uint8_t pounce[]={0,4,8,13,18,21,24,25,26,26,26,26,26,26,26,26,26,26,26,25,24,22,19,16,12,8,5,2};
                a->y=GROUND-pounce[a->timer];
            }
            int8_t speed=a->action==DIVE?3:4;
            a->x+=a->left?-speed:speed;
            if(a->x<10)a->x=10;
            if(a->x>=(int16_t)pig_widths[pig_room]-9)a->x=pig_widths[pig_room]-10;
            if(distance(a->x,pig_x)<=11){
                uint8_t bite=a->y-(a->kind==SMALL?7:12);
                if(bite+4>=pig_y-(pig_crouch?17:31) && bite<=pig_y+2)
                    damage(LUNGE_HIT,!a->left);
            }
            if(!a->timer){a->y=GROUND;a->action=RECOVER;a->timer=a->kind==GUARD?54:30;}
            break;
        case RECOVER:
            if(!a->timer || dist>60){a->action=APPROACH;a->timer=6;}
            break;
        }
    }
    if(!busy){pig_encounter_live=0;++pig_wave;}
}

/* Measure from the near side of the screen. Keep the signed center moving
   past the edge so the outstretched hand is the last thing to disappear. */
static void final_push(void) {
    static const struct { int8_t inset; uint8_t feet; } path[EXIT_CLEAR+1]={
        {16,118},{16,118},{16,118},{16,118},{16,118},{16,118},
        {16,115},{16,112},{15,109},{15,106},{14,104},{14,102},
        {13,100},{13, 98},{12, 96},{11, 95},{10, 94},{ 9, 93},
        /* Shoulder hits the wall, bounces and hangs for a beat. */
        { 7, 92},{ 7, 92},{ 8, 92},{ 9, 92},{10, 93},{10, 93},{10, 93},
        /* The wall gives. Continue up and out of the gym. */
        { 9, 91},{ 8, 89},{ 7, 87},{ 5, 85},{ 3, 84},{ 1, 83},
        {-1, 82},{-3, 81},{-6, 80},{-9, 79},{-12,78},{-15,77}
    };
    uint8_t t=DEFEAT_END-pig_boss_ticks;
    if(t<=EXIT_CLEAR){
        pig_exit_inset=path[t].inset;
        pig_boss_y=path[t].feet;
    }
    if(t==WALL_IMPACT)pig_cue(CUE_BREAK);
    if(t==WALL_BREAK)pig_cue(CUE_DEFEAT);
    if(pig_y<GROUND)pig_y=pig_y>GROUND-3?GROUND:pig_y+3;
    if(t<6)pig_pose=ELEVEN_FOCUS;
    else if(t<EXIT_CLEAR+4)pig_pose=ELEVEN_SHOVE;
    else pig_pose=t<EXIT_CLEAR+10?ELEVEN_FOCUS:ELEVEN_STAND;
}

static void rescue(void) {
    pig_left=!pig_boss_left;
    pig_fx_ticks=pig_invincible=pig_crouch=0;
    pig_boss_phase=4;pig_boss_action=BOSS_DOWN;pig_boss_ticks=DEFEAT_END;
    pig_outro=1; pig_cue(CUE_HIT);
    final_push();
    save_piggy(0,1);
}

static uint8_t ready_to_cast(void) {
    if(wall_push)return 0;
    /* A long gym shot must finish travelling even when B is held. */
    if(pig_room==BALLROOM)return !cooldown && !pig_pulse_live;
    return !cooldown || (!pig_pulse_live && pig_left!=pig_pulse_left);
}

/* The ripple moves independently of Eleven once it leaves her palm.
   A target can be struck only once by each wave, including at point blank. */
static void cast_pulse(void) {
    pig_guard_contact=0;
    pig_pulse_left=pig_left;
    pig_pulse_x=pig_x+(pig_left?-7:7);
    pig_pulse_y=pig_y-(pig_crouch?9:16);
    /* In the gym a duck or a knockback can leave the whole floor between
       them. Give the wave time to cross it at its usual speed. */
    pig_pulse_live=pig_room==BALLROOM?GYM_PULSE_TICKS+1:PULSE_TICKS+1;
    pulse_hits=0;cooldown=PUSH_RECOVERY;
    effect(SWISH,7,CUE_SHOVE);
    if(grounded && !pig_crouch)pig_pose=ELEVEN_SHOVE;
}

/* Retain the impact coordinates until the fragments fade or Eleven
   casts again. A braced school guard and the boss give the same answer. */
static void deflect(void) {
    pig_pulse_live=0;pig_guard_contact=10;
    pig_cue(CUE_DEFLECT);
}

static void pulse_tick(void) {
    if(!pig_pulse_live)return;
    if(!--pig_pulse_live)return;
    pig_pulse_x+=pig_pulse_left?-PULSE_SPEED:PULSE_SPEED;
    if(pig_room==BALLROOM){
        if(pig_pulse_x < -8 || pig_pulse_x>168){pig_pulse_live=0;return;}
        uint8_t palm_contact=pig_pulse_live==GYM_PULSE_TICKS && distance(pig_x,pig_boss_x)<=8;
        if((distance(pig_pulse_x,pig_boss_x)>10 && !palm_contact) ||
           pig_pulse_y+5<pig_boss_y-30 || pig_pulse_y>pig_boss_y+4)return;
        /* Test the pose the player saw as the wave arrived. During a
           windup, attack or leap it breaks into two sparks at his body. */
        if(pig_boss_action!=BOSS_OPEN && pig_boss_action!=BOSS_WAIT){
            if(cooldown<6)cooldown=6;
            deflect();return;
        }
        pig_pulse_live=0;
        /* Space consecutive hits by half a second, measured from contact.
           A missed shot still gets the normal, quicker follow-up. */
        cooldown=HIT_RECOVERY;
        --pig_boss_hp;pig_phase_time=9;pig_freeze=3;
        if(!pig_boss_hp){rescue();return;}
        if(pig_boss_hp==6 || pig_boss_hp==3){
            ++pig_boss_phase;
            drops_left=0;
            pig_boss_action=BOSS_REEL;pig_boss_ticks=24;
            pig_cue(CUE_BREAK);
        }else pig_cue(CUE_STRIKE);
        return;
    }
    for(uint8_t i=0;i<ENEMY_LIMIT;++i){
        PigEnemy *a=&pig_enemies[i];
        if(!a->hp || (pulse_hits&(1u<<i)) || a->action==DORMANT)continue;
        /* A monster touching the casting hand can be inside the first ripple. */
        if(distance(pig_pulse_x,a->x)>10 &&
           !(pig_pulse_live==PULSE_TICKS && distance(pig_x,a->x)<=8))continue;
        uint8_t feet=a->y;
        uint8_t tall=a->kind==GUARD?30:19;
        if(pig_pulse_y+7<feet-tall || pig_pulse_y>feet+2)continue;
        /* A first hit makes the big one brace. Clear its rush and turn
           for the exposed back, jump a wave over its arms, or wait for
           the skid. After that clean counter the last hit is free. */
        if(a->kind==GUARD && course_assist!=MODE_EASY &&
           (a->hp==2 || (a->hp==3 && course_assist==MODE_HARD)) &&
           a->action!=RECOVER && a->left!=pig_pulse_left &&
           pig_pulse_y>=96){
            a->flash=8;deflect();return;
        }
        pulse_hits|=1u<<i;
        impact_height[i]=GROUND-feet;
        --a->hp;a->action=STAGGER;a->left=!pig_pulse_left;
        a->timer=RECOIL_AIR+RECOIL_PLANT;a->flash=8;
        pig_freeze=3;pig_cue(a->hp?CUE_HIT:CUE_DEFEAT);
    }
}

static void prepare_leap(void) {
    pig_boss_left=pig_boss_x>80;
    leap_start=pig_boss_x;
    pig_boss_action=LEAP_TELL;
    pig_boss_ticks=course_assist==MODE_HARD?25:30;
    pig_cue(CUE_TELL);
}

static void boss_opening(void) {
    /* Recover after every attack, even if it caught Eleven. Each drop
       in a volley gets its own kneel and rising two-note cue. */
    pig_boss_action=BOSS_OPEN;
    pig_boss_ticks=course_assist==MODE_EASY?72:course_assist==MODE_MEDIUM?64:58;
    pig_cue(CUE_FOCUS);
}

static uint8_t tell_length(uint8_t normal){
    if(course_assist==MODE_HARD)return normal-7;
    return course_assist==MODE_EASY?normal+8:normal;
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
    pig_drop_x=pig_drop_target;pig_drop_y=12;
    pig_boss_action=FALL_TELL;pig_boss_ticks=tell_length(FALL_TELL_FRAMES);pig_cue(CUE_TELL);
}

static void begin_attack(void) {
    pig_boss_left=pig_boss_x>80;
    switch(next_attack){
    case BOLT_ATTACK:
        pig_boss_action=SWEEP_TELL;pig_boss_ticks=tell_length(BOLT_TELL_FRAMES);
        pig_cue(CUE_TELL);next_attack=CEILING_ATTACK;
        break;
    case CEILING_ATTACK:
        drops_left=(pig_boss_hp<=3 || (course_assist==MODE_HARD && pig_boss_hp<=6))?2:1;
        drop_tell();next_attack=PUNCH_ATTACK;
        break;
    case PUNCH_ATTACK:
        pig_boss_action=PUNCH_TELL;pig_boss_ticks=tell_length(PUNCH_TELL_FRAMES);
        pig_cue(CUE_TELL);next_attack=BOLT_ATTACK;
        break;
    }
}

static void cross_floor(void) {
    /* Land close enough to the corners that a stationary player cannot
       camp behind him. Blend the short extra run from a punch into takeoff. */
    static const uint8_t rise[]={
        0,5,10,15,19,23,27,31,34,37,40,43,45,47,49,50,52,53,53,54,54,54
    };
    uint8_t elapsed=LEAP_FRAMES-pig_boss_ticks;
    uint8_t advance=3*elapsed;
    uint8_t extra=pig_boss_left?leap_start-BOSS_RIGHT_MARK:BOSS_LEFT_MARK-leap_start;
    advance+=elapsed<extra?elapsed:extra;
    pig_boss_x=pig_boss_left?leap_start-advance:leap_start+advance;
    pig_boss_y=BOSS_FEET-rise[elapsed<=LEAP_FRAMES/2?elapsed:pig_boss_ticks];
    /* The first six ticks let a close counterattacker slip under the leap.
       Only an airborne Eleven can meet his chest and tucked knees. */
    if(pig_boss_ticks){
        if(elapsed>6 && !grounded && distance(pig_boss_x,pig_x)<=8 &&
           pig_y-25<=pig_boss_y-4 && pig_y-7>=pig_boss_y-23)
            damage(LANDING_HIT,pig_x>=pig_boss_x);
        return;
    }
    /* Use the landing pose, including the space between a tucked shoe
       and the old ground-only test. Always knock toward open floor. */
    pig_boss_left=pig_boss_x>80;
    pig_boss_action=BOSS_WAIT;pig_boss_ticks=20;
    if(!pig_invincible && distance(pig_boss_x,pig_x)<BODY_GAP && (grounded || pig_y>=98)){
        body_contact=1;
        damage(LANDING_HIT,!pig_boss_left);
    }else pig_cue(CUE_HIT);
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
        if((direction<0 && tip>=PUNCH_ROOT) || (direction>0 && tip<=PUNCH_ROOT)){
            pig_vine_tip=PUNCH_ROOT;boss_opening();return;
        }
    }
    pig_vine_tip=tip;
    /* The stalk spans y=93..97. The grounded crouch begins at y=98.
       On descent, the tucked shoe must meet the stalk before a hit registers. */
    uint8_t left=pig_boss_left?pig_vine_tip:PUNCH_ROOT;
    uint8_t right=pig_boss_left?PUNCH_ROOT:pig_vine_tip;
    if(!punch_connected && !pig_invincible && !pig_crouch && shoe_y()>=93 &&
       pig_x+4>=left && pig_x-4<=right){
        damage(PUNCH_HIT,!pig_boss_left);
        wall_push=direction;punch_connected=1;
    }
}

static void boss_tick(void) {
    if(pig_phase_time)--pig_phase_time;
    if(pig_boss_ticks)--pig_boss_ticks;
    /* The bolt keeps rolling to the edge after passing Eleven. She can
       already counter once it is behind her and cannot catch her again. */
    if(pig_sweep_x!=PIG_NO_SWEEP){
        pig_sweep_x+=pig_boss_left?-2:2;
        if(pig_sweep_x < -8 || pig_sweep_x>168)pig_sweep_x=PIG_NO_SWEEP;
    }
    switch(pig_boss_action){
    case BOSS_WAIT:
        if(!pig_boss_ticks && !pig_phase_time)begin_attack();
        break;
    case SWEEP_TELL:
        if(!pig_boss_ticks){
            pig_boss_action=SWEEP;
            pig_sweep_x=pig_boss_x+(pig_boss_left?-12:12);
            pig_cue(CUE_THROW);
        }
        break;
    case SWEEP:
        if(distance(pig_sweep_x,pig_x)<=8 && shoe_y()>=110-((pig_beat>>2)&1))
            damage(SWEEP_HIT,!pig_boss_left);
        if(pig_boss_left ? pig_sweep_x<(int16_t)pig_x-8 : pig_sweep_x>(int16_t)pig_x+8)
            boss_opening();
        break;
    case FALL_TELL:
        if(pig_boss_ticks<32)pig_drop_y=20-(pig_boss_ticks>>2);
        if(!pig_boss_ticks){pig_boss_action=CEILING_FALL;pig_cue(CUE_THROW);}
        break;
    case CEILING_FALL:
        pig_drop_y+=3;
        if(distance(pig_drop_x,pig_x)<=8 && pig_drop_y>=pig_y-(pig_crouch?14:27) &&
           pig_drop_y<=pig_y+4)damage(FALL_HIT,pig_x>=pig_drop_x);
        if(pig_drop_y>=122)boss_opening();
        break;
    case PUNCH_TELL:
        if(pig_boss_left && pig_boss_x<ARENA_RIGHT)++pig_boss_x;
        if(!pig_boss_left && pig_boss_x>10)--pig_boss_x;
        if(!pig_boss_ticks){
            punch_connected=0;vine_motion=VINE_EXTEND;pig_vine_tip=PUNCH_ROOT;
            pig_boss_action=WALL_PUNCH;pig_cue(CUE_VINE_PUNCH);
        }
        break;
    case WALL_PUNCH:
        punch();break;
    case BOSS_OPEN:
    case BOSS_REEL:
        /* Let even a last-tick strike finish before the leap cue.
           Its eight ticks fit within the existing shot cooldown. */
        if(!pig_boss_ticks && !pig_phase_time){
            if(drops_left){--drops_left;drop_tell();}
            else prepare_leap();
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
    p.vitals=WAFFLE_COUNT; /* The journal counts whole icons, not individual hits. */
    save_pig_checkpoint(&p);
}

static void camera_follow(void) {
    uint16_t max=pig_widths[pig_room]-160;
    uint16_t desired=pig_x>68?pig_x-68:0;
    pig_camera=desired>max?max:desired;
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
    pig_room=BALLROOM;pig_camera=0;pig_x=62;pig_left=0;
    pig_pose=ELEVEN_STAND;
    pig_health=RECAP_NO_HUD;pig_door_open=pig_outro=1;
    pig_boss_phase=4;pig_boss_action=BOSS_DOWN;
    pig_load();
    pig_strip=PIG_NO_STRIP;
    last=joypad();
    /* Faster cold loads buy two visible exit fields without moving the
       original automatic course handoff; late fresh edges remain immediate. */
    for(uint8_t tick=0;tick<125;++tick){
        uint8_t keys=joypad();
        if(tick>=76 && ((keys&~last)&(J_A|J_START|J_RIGHT)))break;
        last=keys;
        pig_boss_ticks=RELEASE_END-RELEASE_LAND-tick;
        pig_draw();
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
    if(start==HALL)story_play(STORY_SCHOOL, 0, 0);
    enter(start);
    if(start==HALL){
        music_start(MUSIC_THE_DOOR);
        if(!pig_intro()){silence();return 0;}
        pig_score_start();
    }
    pig_dirty=1;
    if(entry==PIG_RELEASE){
        pig_door_open=pig_outro=1;pig_boss_phase=4;
        pig_boss_action=BOSS_DOWN;pig_boss_ticks=RELEASE_END;
    }
    uint8_t last=joypad();
    for(;;){
        uint8_t j=joypad(), e=j&~last;
        last=j;
        if(pig_outro && !pig_door_open && pig_boss_ticks>1){
            --pig_boss_ticks;
            final_push();
        }else if(pig_outro){
            if(!pig_door_open){
                pig_end_wall();
                pig_door_open=1;pig_boss_ticks=RELEASE_END;
            }
            if (story_play(STORY_RELEASE, 0, 0)) { silence(); return 1; }
            /* Give Max a clear landing and an unobstructed run to the right. */
            if(pig_x>100 && pig_boss_ticks>RELEASE_END-RELEASE_LAND){
                pig_x-=pig_x==101?1:2;
                pig_left=1;pig_pose=(pig_boss_ticks&4)?ELEVEN_STEP:ELEVEN_STRIDE;
            }else{
                pig_left=0;pig_pose=ELEVEN_STAND;
            }
            if(!--pig_boss_ticks){silence();return 1;}
        }else if(failure){
            if(e&J_A){
                /* The ballroom is a retry point only while this fight is live.
                   Continue still uses the last saved school door. */
                uint8_t retry=course_assist?(pig_room==BALLROOM?BALLROOM:assist_room):HALL;
                pig_end_wall();
                pig_health=FULL_HEALTH;
                enter(retry);
                last=joypad();
                continue;
            }
            if(e&J_B){pig_end_wall();return 0;}
        }else if(paused){
            if(e&J_B){pig_end_wall();return 0;}
            if(e&J_START){pause_sound(1);paused=0;}
        }else if(e&J_START){paused=1;pause_sound(0);}
        else if(pig_freeze){
            if(e&J_A)jump_buffer=5;
            --pig_freeze;
            music_tick();
        }
        /* The previous draw presented Eleven at the center of the doorway. */
        else if(pig_room<=DIRECT && pig_x==walk_limit && grounded && pig_wave>=end_bout[pig_room]){
            enter(pig_room==DIRECT?BALLROOM:pig_room+1);
            safe_marker();
        }
        else{
            ++pig_beat;
            if(pig_fx_ticks)--pig_fx_ticks;
            if(pig_guard_contact)--pig_guard_contact;
            if(pig_invincible)--pig_invincible;
            if(cooldown)--cooldown;
            move(j,e);
            if(pig_room!=BALLROOM)begin_bout();
            if((j&J_B) && ready_to_cast())cast_pulse();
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
        uint8_t strip=paused?STRIP_PAUSE_3:failure?STRIP_RETRY_ELEVEN:PIG_NO_STRIP;
        if(strip!=pig_strip){pig_strip=strip;pig_dirty=1;}
        pig_draw();
    }
}
