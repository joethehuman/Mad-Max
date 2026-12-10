#pragma bank 134
#include "piggy.h"
#include "mind.h"
#include "campaign.h"
#include <string.h>

enum { HEARTS=3, FULL_HEALTH=3*HEARTS, BOSS_X=112, FIRE_BAR=947, PULSE_TICKS=10, PULSE_SPEED=5 };
enum { CUE_JUMP, CUE_SHOVE, CUE_FOCUS, CUE_CATCH, CUE_THROW, CUE_HIT,
       CUE_DAMAGE, CUE_TELL, CUE_BREAK, CUE_DOOR, CUE_CLANG, CUE_DEFEAT, CUE_WAFFLE };
enum { LUNGE_HIT=1, SWEEP_HIT, FALL_HIT, BAR_CLEAR, WAFFLE_HEAL };
enum { PATROL, REAR, CLINGER };

uint8_t pig_room, pig_health, pig_boss_phase, pig_boss_action, pig_boss_ticks, pig_phase_time;
uint8_t pig_y, pig_left, pig_pose, pig_invincible, pig_fx, pig_fx_ticks;
uint8_t pig_barrier, pig_intro, pig_outro, pig_door_open;
uint8_t pig_beat, pig_wave, pig_cause, pig_freeze, pig_encounter_live;
uint16_t pig_x, pig_camera, pig_barrier_x;
int16_t pig_sweep_x, pig_pulse_x;
uint8_t pig_pulse_y, pig_pulse_left, pig_pulse_live, pig_boss_hp, pig_drop_x, pig_drop_y, pig_drop_target, pig_crouch;
uint16_t pig_waffle_x;
uint8_t pig_waffle_y;
static uint8_t rafter, drops_left, drop_origin;
PigEnemy pig_enemies[ENEMY_LIMIT];
char pig_lines[3][21];
uint8_t pig_dirty;

static int16_t fx, fy, vy;
static int8_t knock;
static uint8_t grounded, jump_buffer, cooldown, strike_gap, message_time, pulse_hits;
static uint8_t failure, paused, assist_room, damage_face;
static uint16_t room_frames, walk_limit;
static const char *captions[3];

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
static const char *const room_names[]={
    "SCHOOL HALL", "CLASSROOMS", "GYM CORRIDOR", "", "", "", "SNOW BALL"
};

static uint16_t distance(int16_t a,int16_t b) {return a>b?a-b:b-a;}

static void effect(uint8_t graphic,uint8_t length,uint8_t sound) {
    pig_fx=graphic; pig_fx_ticks=length; pig_cue(sound);
}

static void enter(uint8_t room) {
    static const uint16_t exit_center[]={FIRE_BAR,1304,1496};
    static const uint16_t snack_x[]={460,684,792};
    static const uint8_t snack_y[]={87,86,108};
    pig_room=room;
    walk_limit=room<=DIRECT?exit_center[room]:BOSS_X-11;
    pig_waffle_x=room<=DIRECT?snack_x[room]:0;
    pig_waffle_y=room<=DIRECT?snack_y[room]:0;
    pig_x=room==BALLROOM?26:24; fx=pig_x<<4;
    pig_camera=0; fy=GROUND<<4; vy=0; pig_y=GROUND;
    pig_pose=ELEVEN_STAND; pig_left=0; grounded=1;
    pig_boss_phase=pig_phase_time=0; pig_boss_action=BOSS_WAIT; pig_boss_ticks=32;
    pig_sweep_x=BOSS_X; pig_crouch=0;rafter=0;drops_left=0;pig_boss_hp=9;
    if(room==BALLROOM)pig_health=FULL_HEALTH;
    pig_invincible=pig_freeze=pig_fx_ticks=jump_buffer=cooldown=knock=0;
    pig_outro=pig_door_open=pig_cause=message_time=failure=strike_gap=pig_pulse_live=0;
    pig_barrier=0; pig_barrier_x=FIRE_BAR; pig_encounter_live=0;
    pig_wave=room<BALLROOM?first_bout[room]:10;
    room_frames=0;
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
    pig_cause=WAFFLE_HEAL;message_time=54;
    pig_cue(CUE_WAFFLE);
}

static void damage(uint8_t cause, uint8_t from_left) {
    if(pig_invincible || !pig_health)return;
    --pig_health;
    pig_freeze=3; pig_invincible=60;
    knock=from_left?1:-1; damage_face=pig_left;
    cooldown=8; pig_cause=cause; message_time=30;
    effect(CRACK,9,CUE_DAMAGE);
    if(!pig_health)failure=1;
}

static void move(uint8_t j,uint8_t e) {
    if(e&J_A)jump_buffer=5;
    else if(jump_buffer)--jump_buffer;
    if(grounded && jump_buffer){
        vy=-57; grounded=jump_buffer=0; pig_cue(CUE_JUMP);
    }
    if(!(j&J_A) && vy < -25 && vy > -52)vy=-25;
    int8_t dir=(j&J_RIGHT)?1:(j&J_LEFT)?-1:0;
    pig_crouch=grounded && (j&J_DOWN) && pig_invincible<=51;
    int8_t speed=pig_crouch?0:pig_room==BALLROOM?18:13;
    if(pig_invincible>51){dir=knock;speed=28;pig_left=damage_face;}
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
    pig_x=fx>>4;
    fy+=vy;
    if(vy<60)vy+=3;
    if(fy>=GROUND*16){fy=GROUND*16;vy=0;grounded=1;}
    pig_y=fy>>4;
    if(pig_invincible>51)pig_pose=ELEVEN_HURT;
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

/* Both enemies may pursue; space the committed attacks so a player can turn. */
static void enemy_tick(void) {
    if(!pig_encounter_live)return;
    uint8_t busy=0;
    if(strike_gap)--strike_gap;
    for(uint8_t n=0;n<ENEMY_LIMIT;++n){
        PigEnemy *a=&pig_enemies[n];
        if(a->flash)--a->flash;
        if(!a->hp){
            if(a->timer){
                if(a->y<GROUND)++a->y;
                if(a->timer>8 && a->action==STAGGER)a->x+=a->left?1:-1;
                --a->timer;busy=1;
            }
            continue;
        }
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
        case STAGGER:
            if(a->timer>13 && a->x>10 && a->x<pig_widths[pig_room]-10)a->x+=a->left?1:-1;
            if(!a->timer){a->action=APPROACH;a->timer=5;}
            break;
        case RECOVER:
            if(!a->timer){a->action=APPROACH;a->timer=6;}
            break;
        }
    }
    if(!busy){pig_encounter_live=0;++pig_wave;}
}

static void rescue(void) {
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
        if(distance(pig_pulse_x,BOSS_X)>9 || pig_pulse_y<85)return;
        pig_pulse_live=0;
        if(pig_boss_action!=BOSS_OPEN){
            if(!pig_phase_time){
                pig_phase_time=4;pig_cue(CUE_CLANG);
            }
            return;
        }
        --pig_boss_hp;pig_phase_time=9;pig_freeze=3;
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
        if(a->action==CLING){pig_barrier=0;pig_cause=BAR_CLEAR;message_time=45;}
        --a->hp;a->action=STAGGER;a->left=!pig_pulse_left;
        a->timer=a->hp?22:18;a->flash=8;
        pig_freeze=2;pig_cue(a->hp?CUE_HIT:CUE_DEFEAT);
    }
}

static void boss_opening(void) {
    pig_boss_action=BOSS_OPEN;pig_boss_ticks=112;
    pig_cue(CUE_FOCUS);
}

static void drop_tell(void) {
    /* Each ceiling bay has its own broken fixture and landing lane. */
    static const uint8_t rafters[]={16,132,64};
    static const uint8_t lanes[]={36,96,60};
    drop_origin=rafters[rafter];pig_drop_target=lanes[rafter];
    pig_drop_x=drop_origin;pig_drop_y=20;
    if(++rafter==3)rafter=0;
    pig_boss_action=FALL_TELL;pig_boss_ticks=44;pig_cue(CUE_TELL);
}

static void boss_tick(void) {
    if(pig_phase_time)--pig_phase_time;
    if(pig_boss_ticks)--pig_boss_ticks;
    switch(pig_boss_action){
    case BOSS_WAIT:
        if(!pig_boss_ticks){
            drops_left=1;
            if(pig_boss_phase==1){drop_tell();break;}
            pig_boss_action=SWEEP_TELL;pig_boss_ticks=42;pig_cue(CUE_TELL);
        }
        break;
    case SWEEP_TELL:
        if(!pig_boss_ticks){pig_boss_action=SWEEP;pig_sweep_x=BOSS_X-7;pig_cue(CUE_THROW);}
        break;
    case SWEEP:
        pig_sweep_x-=2;
        if(distance(pig_sweep_x,pig_x)<=7 && pig_y>105){
            damage(SWEEP_HIT,0);
        }
        if(pig_sweep_x < -10){
            if(pig_boss_phase==2)drop_tell();
            else boss_opening();
        }
        break;
    case FALL_TELL:
        if(!pig_boss_ticks){pig_boss_action=CEILING_FALL;pig_cue(CUE_THROW);}
        break;
    case CEILING_FALL:
        pig_drop_y+=3;
        pig_drop_x=drop_origin+((int16_t)pig_drop_target-drop_origin)*(pig_drop_y-20)/100;
        if(distance(pig_drop_x,pig_x)<=10 && pig_drop_y>=pig_y-27 && pig_drop_y<=pig_y+7){
            damage(FALL_HIT,pig_x>=pig_drop_x);
        }
        if(pig_drop_y>=126){
            if(drops_left){--drops_left;drop_tell();}
            else boss_opening();
        }
        break;
    case BOSS_OPEN:
    case BOSS_REEL:
        if(!pig_boss_ticks){pig_boss_action=BOSS_WAIT;pig_boss_ticks=24;}
        break;
    }
}

static void safe_marker(void) {
    if(!course_assist || pig_room==BALLROOM)return;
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

static const char *release_line(void) {
    return pig_boss_ticks<=RELEASE_END-RELEASE_LAND && pig_boss_ticks>RELEASE_END-RELEASE_RUN
        ? "ELEVEN: MAX. RUN!" : "";
}

/* Display the actual open-door gym, native Eleven and approved Max cameo.
   No combat setup, chapter-start, journal, checkpoint, score or boss tick.
   This is called only when Ch4 begins independently, never after a live or
   pending Ch3 handoff, and never for the already-earned Ch4 closing film. */
void piggy_release_recap(void) BANKED {
    uint8_t last;
    pig_room=BALLROOM;pig_camera=0;pig_x=62;pig_left=pig_intro=0;
    pig_health=RECAP_NO_HEARTS;pig_door_open=pig_outro=1;
    pig_boss_phase=4;pig_boss_action=BOSS_DOWN;
    pig_load();
    strcpy(pig_lines[0],"SNOW BALL");
    pig_lines[2][0]=0;
    pig_dirty=7;
    last=joypad();
    /* Faster cold loads buy two visible exit fields without moving the
       original automatic course handoff; late fresh edges remain immediate. */
    for(uint8_t tick=0;tick<125;++tick){
        uint8_t keys=joypad();
        if(tick>=76 && ((keys&~last)&(J_A|J_START|J_RIGHT)))break;
        last=keys;
        pig_boss_ticks=RELEASE_END-RELEASE_LAND-tick;
        if(!tick || tick==RELEASE_RUN-RELEASE_LAND){
            strcpy(pig_lines[1],release_line());pig_dirty|=2;
        }
        pig_draw();
    }
    pig_outro=0;
}

static const char *caption(void) {
    if(paused)return "START  RESUME";
    if(failure)return assist_room?"A  RETRY THIS WING":"A  RETRY FROM HALL";
    if(pig_intro)return "ELEVEN: MAX?";
    if(pig_outro)return release_line();
    if(message_time){
        if(pig_cause==WAFFLE_HEAL)return "EGGO!";
        if(pig_cause==BAR_CLEAR)return "FIRE DOOR OPEN";
    }
    if(pig_room==BALLROOM){
        if(pig_boss_action==FALL_TELL || pig_boss_action==CEILING_FALL)return "WATCH THE RAFTERS";
        if(pig_boss_action==BOSS_OPEN)return pig_x<57?"CLOSE IN AND PUSH":"PUSH VECNA";
        return "REACH MAX";
    }
    if(pig_x==walk_limit && pig_encounter_live)return "CLEAR THE HALL";
    if(pig_room==HALL && pig_wave==0 && pig_encounter_live)return "DOWN TO CROUCH";
    if(pig_room==HALL && pig_x<144)return "A JUMP   B PUSH";
    return "";
}

uint8_t piggy_play(uint8_t entry) BANKED {
    uint8_t start=HALL;
    assist_room=HALL;
    if(entry==PIG_CONTINUE && course_assist && !dev_mode && saves[active_slot].cleared==2){
        uint8_t anchor=pig_checkpoints[active_slot].anchor;
        if(anchor>=PIG_WEST_START || (saves[active_slot].flags&PIG_GYM_SAVE))start=DIRECT;
        else if(anchor>=PIG_CLASS_START)start=CLASSROOM;
        assist_room=start;
    }
    if(entry==PIG_RELEASE)start=BALLROOM;
    pig_health=FULL_HEALTH;paused=pig_beat=0;
    pig_intro=start==HALL && entry!=PIG_RELEASE;
    enter(start);
    if(entry==PIG_RELEASE){
        pig_door_open=pig_outro=1;pig_boss_phase=4;
        pig_boss_action=BOSS_DOWN;pig_boss_ticks=RELEASE_END;
    }
    uint8_t last=joypad();
    for(;;){
        uint8_t j=joypad(), e=j&~last;
        last=j;
        if(pig_intro){
            if(++room_frames>115 || (room_frames>24 && e&(J_A|J_START))){pig_intro=0;room_frames=0;}
            ++pig_beat;
        }else if(pig_outro){
            if(!--pig_boss_ticks){silence();return 1;}
        }else if(failure){
            if(e&J_A){pig_health=FULL_HEALTH;enter(course_assist?assist_room:HALL);continue;}
            if(e&J_START)return 0;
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
            if(message_time)--message_time;
            if(cooldown)--cooldown;
            move(j,e);
            if(pig_room!=BALLROOM)begin_bout();
            if((j&J_B) && !cooldown)cast_pulse();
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
        const char *labels[]={room_names[pig_room],caption(),
            paused?"B  RETURN TO TITLE":failure?"START  TO TITLE":pig_intro?"HER VOICE. THE GYM.":pig_room==BALLROOM && !pig_outro?"VECNA":""};
        for(uint8_t i=0;i<3;++i){
            if(captions[i]==labels[i])continue;
            captions[i]=labels[i];
            strcpy(pig_lines[i],labels[i]);pig_dirty|=1u<<i;
        }
        pig_draw();
    }
}
