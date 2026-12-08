#pragma bank 134
#include "piggy.h"
#include "mind.h"
#include "campaign.h"
#include <string.h>

enum { INTRO_NONE, INTRO_HEARD_VECNA, INTRO_SEARCH };
enum { NO_OBJECT = 255, FULL_HEALTH = 5, GYM_HEALTH = 4, BOSS_X = 112, HALL_SHORTCUT = 209, WEST_DOOR = 1719 };
enum { LUNGE_HIT = 1, DEBRIS_HIT, ROOT_HIT, SWEEP_HIT, CHAIR_HIT, BLOCKED, EMPTY_SHOVE, CATCH_LATE, GAP_HIT, GAP_RETURN, FIGHT_GATE };
enum { CUE_JUMP, CUE_SHOVE, CUE_FOCUS, CUE_CATCH, CUE_THROW, CUE_HIT, CUE_DAMAGE, CUE_TELL, CUE_BREAK, CUE_DOOR, CUE_CLANG };

uint8_t pig_room, pig_health, pig_boss_phase, pig_boss_action, pig_boss_ticks, pig_phase_time;
uint8_t pig_y, pig_left, pig_pose, pig_invincible, pig_focus, pig_fx, pig_fx_ticks;
uint8_t pig_barrier, pig_intro, pig_outro, pig_door_open, pig_shortcut, pig_healed;
uint8_t pig_beat, pig_wave, pig_cleared_waves, pig_cause, pig_held, pig_freeze, pig_ribbon;
uint16_t pig_x, pig_camera, pig_barrier_x;
int16_t pig_sweep_x;
PigEnemy pig_enemies[ENEMY_LIMIT];
PigObject pig_objects[OBJECT_LIMIT];

static int16_t fx, fy, vy;
static uint16_t safe_catwalk_x;
static int8_t knock;
static uint8_t grounded, jump_buffer, grace, cooldown, hold_time, failed_catch, hearts_at_entry;
static uint8_t failure, paused, message_time, wave_live, wave_beat, wave_delay, sweep_again, storm_done;
static uint8_t cleared[LOBBY], reach_gym, ribbon_reason;
enum { WAVE_CLEARED, AID_USED, STAIR_UNLATCHED };
static uint16_t room_frames, retry_x;
char pig_lines[3][21];
uint8_t pig_dirty;
static const char *captions[3];


typedef struct { uint16_t x; uint8_t first, second, third, chair; } Encounter;
/* Enemy recipes give each room a different cadence. A blank slot is 0. */
enum { DOG = 1, BRUTE, THROWER };
static const Encounter hall_waves[] = {
    {102,DOG,0,0,0}, {317,DOG,DOG,0,0}, {561,DOG,0,DOG,0}, {789,DOG,DOG,0,1}
};
static const Encounter class_waves[] = {
    {122,DOG,0,0,1}, {316,DOG,THROWER,0,1}, {538,DOG,THROWER,0,0},
    {762,DOG,0,THROWER,0}, {978,DOG,THROWER,DOG,1},
    {1244,DOG,THROWER,0,1}, {1511,THROWER,DOG,DOG,0}
};
static const Encounter direct_waves[] = {
    {112,BRUTE,0,0,1}, {337,BRUTE,DOG,0,0}, {563,BRUTE,THROWER,0,1},
    {797,BRUTE,DOG,0,0}, {1025,BRUTE,THROWER,DOG,1}, {1250,BRUTE,DOG,0,1}
};
static const Encounter locker_waves[] = {
    {106,DOG,0,DOG,0}, {323,DOG,THROWER,0,1}, {554,DOG,0,DOG,1}, {797,DOG,THROWER,0,1}
};
static const Encounter catwalk_waves[] = {
    {128,DOG,THROWER,0,1}, {357,BRUTE,0,0,1}, {637,BRUTE,THROWER,0,1},
    {1057,DOG,THROWER,0,1}, {1307,BRUTE,THROWER,DOG,1}
};
static const Encounter *const waves[] = { hall_waves, class_waves, direct_waves, locker_waves, catwalk_waves };
static const uint8_t wave_count[] = {4,7,6,4,5};
/* The response arrives once the first group falls. Early lessons leave the
   lane open. Later groups change the direction of pressure at each gate. */
static const uint8_t response[][7][3] = {
    {{0,0,0},{0,0,0},{DOG,THROWER,0},{THROWER,0,DOG}},
    {{0,0,0},{THROWER,0,DOG},{DOG,THROWER,DOG},{DOG,THROWER,0},{THROWER,DOG,DOG},{THROWER,0,DOG},{DOG,THROWER,0}},
    {{BRUTE,0,0},{DOG,THROWER,DOG},{BRUTE,0,DOG},{BRUTE,THROWER,0},{BRUTE,THROWER,DOG},{BRUTE,THROWER,0}},
    {{0,0,0},{THROWER,0,DOG},{DOG,THROWER,DOG},{THROWER,0,DOG}},
    {{THROWER,0,DOG},{BRUTE,0,DOG},{DOG,THROWER,DOG},{THROWER,0,DOG},{DOG,THROWER,0}}
};
static const uint8_t final_pressure[][7][3] = {
    {{0,0,0},{0,0,0},{0,0,0},{DOG,0,DOG}},
    /* Teach the third cue once mid-classroom. Later gates resolve after their
       counterattack so the school doesn't repeat the same long reinforcement. */
    {{0,0,0},{0,0,0},{0,0,0},{THROWER,DOG,DOG},{0,0,0},{0,0,0},{0,0,0}},
    {{0,0,0},{BRUTE,0,DOG},{0,0,0},{BRUTE,0,DOG},{0,0,0},{0,0,0}},
    {{0,0,0},{0,0,0},{0,0,0},{DOG,THROWER,0}},
    {{0,0,0},{0,0,0},{BRUTE,THROWER,0},{0,0,0},{0,0,0}}
};

typedef struct { uint16_t x; uint8_t span; } Roots;
static const Roots roots[][7] = {
    {{280,16},{522,16},{748,15},{0,0}},
    {{275,16},{493,20},{719,19},{927,20},{1193,18},{1451,21},{0,0}},
    {{266,20},{478,21},{732,20},{947,20},{1183,21},{0,0}},
    {{276,16},{516,20},{754,19},{0,0}},
    {{305,18},{565,20},{827,21},{996,24},{1239,26},{1481,28},{0,0}}
};
static const char *const room_names[] = {
    "HAWKINS MIDDLE", "CLASSROOMS", "WEST WING", "LOCKER ROOM", "GYM CATWALK", "GYM DOORS", "SNOW BALL", "04 / FIRST RUN"
};

static uint16_t distance(int16_t a, int16_t b) { return a>b ? a-b : b-a; }
static uint8_t facing(int16_t x) { return pig_left ? x<=pig_x+5 : x>=pig_x-5; }

static void clear_objects(void) {
    memset(pig_objects,0,sizeof(pig_objects));
    pig_held=NO_OBJECT;
    hold_time=pig_focus=failed_catch=0;
}

static void cue_effect(uint8_t tile, uint8_t ticks, uint8_t sound) {
    pig_fx=tile; pig_fx_ticks=ticks;
    pig_cue(sound);
}

static void hint(uint8_t cause, uint8_t ticks) { pig_cause=cause; message_time=ticks; }

static void spawn_object(int16_t x, uint8_t y, int8_t speed, uint8_t state, uint8_t chair) {
    for (uint8_t i=0;i<OBJECT_LIMIT;++i) {
        PigObject *o=pig_objects+i;
        if (o->state) continue;
        o->x=x; o->y=y; o->vx=speed; o->state=state; o->chair=chair;
        o->life=state==HOSTILE ? 150 : 0;
        return;
    }
}

static void enter(uint8_t room, uint16_t x) {
    pig_room=room; pig_x=retry_x=x; fx=x*16;
    pig_y=GROUND; fy=GROUND*16; vy=0; safe_catwalk_x=x;
    pig_pose=ELEVEN_STAND; pig_left=0; grounded=1;
    hearts_at_entry=pig_health;
    pig_boss_phase=pig_phase_time=pig_boss_ticks=0;
    pig_boss_action=BOSS_WAIT; pig_boss_ticks=60; sweep_again=0;
    pig_sweep_x=BOSS_X; pig_cleared_waves=room<LOBBY ? cleared[room] : 0;
    pig_barrier=pig_wave=wave_live=wave_delay=wave_beat=0;
    pig_barrier_x=0;
    pig_invincible=pig_freeze=pig_ribbon=pig_fx_ticks=0;
    grace=jump_buffer=knock=cooldown=0;
    pig_outro=pig_door_open=pig_cause=message_time=failure=storm_done=0;
    room_frames=0;
    memset(pig_enemies,0,sizeof(pig_enemies));
    clear_objects();
    if (room==CLASSROOM && !(pig_cleared_waves&1)) spawn_object(68,113,0,LOOSE,1);
    pig_camera=x>72 ? x-72 : 0;
    uint16_t last=pig_widths[room]-160;
    if(pig_camera>last)pig_camera=last;
    chapter_state=room==FIRST_RUN ? FIRST_RUN_STATE : SCHOOL_STATE;
    memset(captions,0,sizeof(captions));
    pig_load();
}

/* Only safe, authored doorways can be reconstructed. Sprite positions,
   live projectiles and partly-finished encounters never reach a battery. */
typedef struct { uint8_t room; uint16_t x; } SafeDoor;
static const SafeDoor anchors[PIG_ANCHOR_COUNT]={
    {HALL,24}, {HALL,24}, {HALL,955}, {HALL,HALL_SHORTCUT},
    {CLASSROOM,26}, {CLASSROOM,WEST_DOOR}, {CLASSROOM,1803}, {DIRECT,26},
    {DIRECT,1411}, {LOCKERS,26}, {LOCKERS,987}, {CATWALK,26},
    {CATWALK,765}, {CATWALK,1603}, {LOBBY,99}
};

static void safe_checkpoint(void) {
    if(dev_mode || saves[active_slot].cleared!=2 || !pig_health)return;
    PigCheckpoint point;
    point.anchor=PIG_GYM;
    if(pig_room<LOBBY){
        for(point.anchor=1; point.anchor<PIG_GYM; ++point.anchor){
            if(anchors[point.anchor].room==pig_room && anchors[point.anchor].x==retry_x)break;
        }
        if(point.anchor==PIG_GYM)return; /* Never infer a checkpoint past a new door. */
    }
    point.vitals=(pig_room==BALLROOM?GYM_HEALTH:pig_health)|(pig_healed?8:0);
    memcpy(point.waves,cleared,sizeof(cleared));
    save_pig_checkpoint(&point);
}

/* Keep fresh starts and cold Continues read-only until a real transition. */
static void travel(uint8_t room, uint16_t x) { enter(room,x); safe_checkpoint(); }

static void damage(uint8_t cause, uint8_t from_left) {
    if (pig_invincible || !pig_health) return;
    --pig_health;
    pig_freeze=5;
    pig_invincible=94;
    knock=from_left ? 1 : -1;
    if(!grounded) {vy=-22;}
    if (pig_held!=NO_OBJECT) {
        PigObject *o=pig_objects+pig_held;
        o->state=o->chair ? LOOSE : 0; o->y=113; o->vx=0;
        pig_held=NO_OBJECT;
    }
    pig_focus=hold_time=0; cooldown=20;
    hint(cause,122); cue_effect(CRACK,18,CUE_DAMAGE);
    if (!pig_health) failure=1;
}

/* safe_catwalk_x is the last genuinely supported foot, never the far
   side of a pit crossed below deck. Leave about half a second to react
   even if the player keeps holding the movement that caused the fall. */
static void catwalk_rescue(void) {
    uint16_t x=safe_catwalk_x;
    const Roots *pit=roots[CATWALK];
    for(;pit->span;++pit){
        uint16_t right=pit->x+pit->span;
        if(x<pit->x && pit->x-x<48u) { x=pit->x-48u; break; }
        if(x>=right && x-right<48u) { x=right+48u; break; }
    }
    /* Walking back off a newly crossed bridge must not advance Eleven
       into an encounter she hasn't reached. Bound the refuge itself:
       the normal wave detector stays live on this and every later tick.
       Intervals match start_wave(), including the rear entrance. */
    for(uint8_t i=0;i<wave_count[CATWALK];++i){
        if((cleared[CATWALK] & (1u<<i)) || (wave_live && i==pig_wave))continue;
        uint16_t edge=catwalk_waves[i].x, end=edge+144u;
        if(x>=edge && x<end){
            if(safe_catwalk_x<edge)x=edge-1u;
            else if(safe_catwalk_x>=end)x=end;
        }
    }
    if(pig_barrier && x>pig_barrier_x-8u)x=pig_barrier_x-8u;
    /* A preceding combat hit protects the heart, not the explanation.
       No fresh damage sound, knockback, or extended grace on this path. */
    if(pig_invincible)hint(GAP_RETURN,122);
    else damage(GAP_HIT,0);
    pig_x=safe_catwalk_x=x; fx=x*16; fy=GROUND*16;
    vy=0; grounded=1; knock=0; jump_buffer=grace=0;
}

static void move(uint8_t j, uint8_t e) {
    if (e&J_A) jump_buffer=6;
    else if(jump_buffer) --jump_buffer;
    if (grounded) grace=4;
    else if(grace) --grace;
    if (grace && jump_buffer) {
        vy=-61; grounded=grace=jump_buffer=0; pig_cue(CUE_JUMP);
    }
    if (!(j&J_A) && vy < -25 && vy > -52) vy=-25;
    int8_t dir=(j&J_RIGHT)?1:(j&J_LEFT)?-1:0;
    if(dir) pig_left=dir<0;
    int8_t speed=pig_room==FIRST_RUN ? 32 : pig_held!=NO_OBJECT ? 12 : 22;
    if(pig_invincible>81){dir=knock;speed=26;}
    fx+=dir*speed;
    int16_t min=(pig_room==BALLROOM && pig_boss_phase>=2 && !pig_door_open ? 27 : 10)*16;
    int16_t max=(pig_room==BALLROOM && !pig_door_open ? 97 : pig_widths[pig_room]-10)*16;
    if (pig_barrier && fx>((int16_t)pig_barrier_x-8)*16)
        max=((int16_t)pig_barrier_x-8)*16;
    if (fx<min) fx=min;
    if (fx>max) fx=max;
    pig_x=fx>>4;
    int16_t old_feet=fy;
    fy+=vy;
    if(vy<64) vy+=3;
    uint8_t gap=0;
    if(pig_room==CATWALK){
        const Roots *root=roots[CATWALK];
        for(;root->span;++root){
            if(pig_x>=root->x && pig_x<root->x+root->span){gap=1;break;}
        }
    }
    if(!gap && fy>=GROUND*16 && (pig_room!=CATWALK || old_feet<=GROUND*16)) {
        fy=GROUND*16; vy=0; grounded=1;
        if(pig_room==CATWALK)safe_catwalk_x=pig_x;
    }else if(pig_room==CATWALK)grounded=0;
    /* Evaluate from the actual foot position before narrowing to screen Y.
       Do not keep direction and a signed word compare live together here. */
    if(pig_room==CATWALK && (uint16_t)fy>=139u*16u)catwalk_rescue();
    pig_y=fy>>4;
    if (pig_room<CATWALK && pig_y>109) {
        const Roots *root=roots[pig_room];
        for (; root->span; ++root) {
            if (pig_x>=root->x && pig_x<root->x+root->span) {
                damage(ROOT_HIT,dir<0); break;
            }
        }
    }
    if (pig_invincible>81) pig_pose=ELEVEN_HURT;
    else if (pig_held!=NO_OBJECT) pig_pose=ELEVEN_HOLD;
    else if (pig_fx_ticks>=4 && pig_fx==SWISH) pig_pose=ELEVEN_SHOVE;
    else if (pig_focus) pig_pose=ELEVEN_FOCUS;
    else if(!grounded) pig_pose=ELEVEN_JUMP;
    else if(dir) pig_pose=(pig_beat>>2)&1 ? ELEVEN_STEP : ELEVEN_STRIDE;
    else pig_pose=ELEVEN_STAND;
}

static void spawn_wave(const uint8_t *type, uint16_t edge) {
    memset(pig_enemies,0,sizeof(pig_enemies));
    for(uint8_t n=0;n<ENEMY_LIMIT;++n) {
        if(!type[n]) continue;
        PigEnemy *a=pig_enemies+n;
        a->kind=type[n]==DOG ? SMALL : type[n]==BRUTE ? GUARD : CASTER;
        if (wave_beat && n==0 && a->kind!=CASTER) {
            a->x=pig_x>edge+37 ? (int16_t)edge-30 : edge+89;
        } else if (n==2 && a->kind==SMALL) {
            a->x=(int16_t)edge-29;
        } else a->x=edge+(n==0?67:n==1?121:112);
        a->y=a->kind==CASTER?91:GROUND; a->left=a->x>pig_x;
        a->hp=a->kind==SMALL ? 3 : a->kind==GUARD ? 6 : 3;
        a->action=APPROACH; a->timer=24+n*29; a->flash=0;
    }
}

static void start_wave(void) {
    if (pig_room>=LOBBY || wave_live) return;
    const Encounter *list=waves[pig_room];
    for (uint8_t i=0;i<wave_count[pig_room];++i) {
        if(cleared[pig_room]&(1u<<i)) continue;
        const Encounter *w=list+i;
        if(pig_x<w->x || pig_x>=w->x+144) continue;
        uint8_t type[ENEMY_LIMIT]={w->first,w->second,w->third};
        pig_barrier_x=w->x+144;
        pig_barrier=1; pig_wave=i; wave_live=1; wave_beat=0;
        for(uint8_t n=0;n<OBJECT_LIMIT;++n){
            if(pig_objects[n].state==LOOSE && distance(pig_objects[n].x,w->x)>112)
                pig_objects[n].state=0;
        }
        spawn_wave(type,w->x);
        if(w->chair) spawn_object(w->x+27,113,0,LOOSE,1);
        break;
    }
}

static void strike_enemy(PigEnemy *a, uint8_t force) {
    a->hp = a->hp>force ? a->hp-force : 0;
    a->flash=15; a->action=STAGGER; a->timer=29;
    if(!a->hp) a->timer=16;
    if(a->kind!=CASTER){
        a->x+=a->x<pig_x ? -6 : 6;
        if(a->x<(int16_t)waves[pig_room][pig_wave].x-66) a->x+=8;
        if(a->x>(int16_t)pig_barrier_x-14) a->x-=8;
    }
    pig_freeze=3; pig_cue(CUE_HIT);
}

static void enemy_tick(void) {
    if(!wave_live) return;
    uint8_t busy=0;
    uint16_t start=waves[pig_room][pig_wave].x;
    if(wave_delay) {
        if(--wave_delay==0)spawn_wave(wave_beat==1?response[pig_room][pig_wave]:final_pressure[pig_room][pig_wave],start);
        return;
    }
    for(uint8_t n=0;n<ENEMY_LIMIT;++n) {
        PigEnemy *a=pig_enemies+n;
        if(a->flash)--a->flash;
        if(!a->hp) {if(a->timer) {--a->timer;busy=1;} continue;}
        busy=1;
        uint16_t dist=distance(a->x,pig_x);
        int8_t dir=a->left?-1:1;
        if(a->timer) --a->timer;
        switch(a->action) {
        case APPROACH:
            a->left=a->x>pig_x;
            if(a->kind!=CASTER && dist>32 && !(pig_beat&(a->kind==GUARD?1:0))) a->x+=a->left?-1:1;
            if(!a->timer && dist<(a->kind==CASTER?140:a->kind==GUARD?100:65)) {
                a->action=WINDUP; a->timer=a->kind==GUARD?44:a->kind==CASTER?39:33;
                if(dist<96)pig_cue(CUE_TELL);
            }
            break;
        case WINDUP:
            if(a->timer)break;
            a->action=ATTACK;
            a->timer=a->kind==GUARD?23:a->kind==SMALL?18:14;
            if(a->kind==CASTER) spawn_object(a->x+dir*6,101,dir*2,HOSTILE,0);
            break;
        case ATTACK:
            if(a->kind!=CASTER) {
                a->x+=dir*(a->kind==GUARD?4:3);
                if(a->x<(int16_t)start-68) a->x=start-68;
                if(a->x>(int16_t)pig_barrier_x-14) a->x=pig_barrier_x-14;
                if(distance(a->x,pig_x)<14 && pig_y>102) damage(LUNGE_HIT,!a->left);
            }
            if(a->timer)break;
            a->action=RECOVER; a->timer=a->kind==GUARD?62:44;
            break;
        case STAGGER:
        case RECOVER:
            if(a->timer)break;
            a->action=APPROACH; a->timer=a->kind==CASTER?65:32;
            break;
        }
    }
    if(busy)return;
    const uint8_t *follow=wave_beat==0?response[pig_room][pig_wave]:final_pressure[pig_room][pig_wave];
    if(wave_beat<2 && follow[0]){
        ++wave_beat; wave_delay=49; pig_ribbon=49;
        pig_cue(CUE_TELL);
        for(uint8_t i=0;i<OBJECT_LIMIT;++i)
            if(pig_objects[i].state==HOSTILE) pig_objects[i].state=0;
        return;
    }
    wave_live=pig_barrier=0;
    cleared[pig_room]|=1u<<pig_wave;
    pig_cleared_waves=cleared[pig_room];
    pig_ribbon=39; ribbon_reason=WAVE_CLEARED;
    for(uint8_t i=0;i<OBJECT_LIMIT;++i)
        if(pig_objects[i].state==HOSTILE) pig_objects[i].state=0;
    pig_cue(CUE_DOOR);
}

static void boss_counter(void) {
    ++pig_boss_phase;
    pig_boss_action=BOSS_REEL; pig_boss_ticks=117;
    pig_phase_time=117; pig_ribbon=88;
    pig_freeze=7; pig_cue(CUE_BREAK);
    clear_objects();
    if(pig_boss_phase==4) {
        pig_door_open=1;
        pig_boss_action=BOSS_DOWN;
        pig_outro=1;
        pig_boss_ticks=RELEASE_END;
        save_piggy(0,1); /* Accepted final counter, not the end of its presentation. */
    }
}

static void shove(void) {
    uint8_t contact=0;
    cue_effect(SWISH,11,CUE_SHOVE);
    if(pig_room==BALLROOM) {
        if(facing(BOSS_X) && distance(pig_x,BOSS_X)<=63) {
            if(pig_boss_action==BOSS_OPEN && !sweep_again) boss_counter();
            else { hint(BLOCKED,56); pig_cue(CUE_CLANG); }
            return;
        }
    } else if(wave_live) {
        for(uint8_t n=0;n<ENEMY_LIMIT;++n) {
            PigEnemy *a=pig_enemies+n;
            if(!a->hp || !facing(a->x) || distance(pig_x,a->x)>62 || distance(pig_y,a->y)>22)continue;
            contact=1;
            uint8_t front=a->left ? pig_x<a->x : pig_x>a->x;
            if ((a->kind==GUARD && front && a->action!=RECOVER && a->action!=STAGGER)
                || (a->action==ATTACK && a->kind!=CASTER)) {
                a->flash=6; hint(BLOCKED,55); pig_cue(CUE_CLANG);
            } else {
                strike_enemy(a,a->action==RECOVER || a->kind==SMALL ? 2 : 1);
            }
        }
    }
    if(!contact && (wave_live || pig_room==BALLROOM)) hint(EMPTY_SHOVE,55);
}

static void power(uint8_t j, uint8_t e) {
    if(e&J_B) {
        hold_time=1; failed_catch=0;
        if(!cooldown) cue_effect(AURA,6,CUE_FOCUS);
    }
    if(j&J_B) {
        if(hold_time<250) ++hold_time;
        if (cooldown || pig_held!=NO_OBJECT) return;
        pig_focus=1;
        if(hold_time<7)return;
        uint8_t best=NO_OBJECT, score=255;
        for(uint8_t i=0;i<OBJECT_LIMIT;++i) {
            PigObject *o=pig_objects+i;
            if(o->state!=LOOSE && o->state!=HOSTILE) continue;
            uint16_t gap=distance(pig_x,o->x);
            if(!facing(o->x) || gap>(o->state==HOSTILE?48:43) || distance(pig_y-15,o->y)>25)continue;
            uint8_t rank=gap+(o->state==LOOSE ? 50 : 0);
            if(rank<score){best=i;score=rank;}
        }
        if(best==NO_OBJECT)return;
        pig_held=best; pig_objects[best].state=HELD;
        cue_effect(STAR,12,CUE_CATCH);
        return;
    }
    pig_focus=0;
    if(!hold_time) return;
    if(pig_held!=NO_OBJECT) {
        PigObject *o=pig_objects+pig_held;
        o->state=THROWN; o->vx=pig_left?-5:5; o->life=44;
        o->x=(int16_t)pig_x+(pig_left?-8:8);
        pig_held=NO_OBJECT; cooldown=16;
        cue_effect(SWISH,10,CUE_THROW);
    }else if(hold_time<12 && !cooldown && pig_invincible<=81) {
        cooldown=34; shove();
    }else if(!failed_catch && hold_time>=12 && !cooldown && (wave_live || pig_room==BALLROOM)) {
        hint(CATCH_LATE,57);
    }
    hold_time=0;
}

static void objects_tick(void) {
    for(uint8_t i=0;i<OBJECT_LIMIT;++i) {
        PigObject *o=pig_objects+i;
        if(o->state==HELD) {
            o->x=(int16_t)pig_x+(pig_left?-17:17);
            o->y=pig_y-20-((pig_beat>>2)&1);
            continue;
        }
        if(o->state!=THROWN && o->state!=HOSTILE) continue;
        o->x+=o->vx;
        if(o->life) --o->life;
        if(!o->life || o->x<3 || o->x>=(int16_t)pig_widths[pig_room]-4) {
            if(o->chair && o->state==THROWN && pig_room!=BALLROOM && o->x>3 && o->x<(int16_t)pig_barrier_x-9){
                o->state=LOOSE; o->y=113;
            }else o->state=0;
            continue;
        }
        if(o->state==HOSTILE) {
            if(distance(o->x,pig_x)<9 && o->y+9>=pig_y-24 && o->y-6<=pig_y) {
                failed_catch=1;
                damage(o->chair?CHAIR_HIT:DEBRIS_HIT,o->vx>0);
                o->state=0;
            }
            continue;
        }
        if (pig_room==BALLROOM && distance(o->x,BOSS_X)<9 && distance(o->y,99)<25) {
            if(pig_boss_action==BOSS_OPEN && sweep_again) boss_counter();
            else {hint(BLOCKED,58); pig_cue(CUE_CLANG);}
            o->state=0; continue;
        }
        for(uint8_t n=0;n<ENEMY_LIMIT;++n) {
            PigEnemy *a=pig_enemies+n;
            if(a->hp && distance(a->x,o->x)<12 && distance(a->y-13,o->y)<26) {
                strike_enemy(a,3);
                if(o->chair && pig_room!=BALLROOM) {
                    o->state=LOOSE; o->y=113; o->x-=o->vx*3;
                } else o->state=0;
                break;
            }
        }
    }
}

static void boss_tick(void) {
    if(pig_boss_action==BOSS_DOWN) return;
    if(pig_boss_ticks) --pig_boss_ticks;
    switch(pig_boss_action) {
    case BOSS_WAIT:
    case BOSS_REEL:
        if(pig_boss_ticks)break;
        sweep_again=pig_boss_phase==1 || (pig_boss_phase>=2 && !sweep_again);
        /* From the third binding onward, the attacks alternate. */
        pig_boss_action=sweep_again?CHAIR_TELL:SWEEP_TELL;
        pig_boss_ticks=sweep_again?46:40;
        pig_cue(CUE_TELL);
        break;
    case SWEEP_TELL:
        if(pig_boss_ticks)break;
        pig_boss_action=SWEEP; pig_boss_ticks=29; pig_sweep_x=BOSS_X-7;
        pig_cue(CUE_SHOVE);
        break;
    case SWEEP:
        pig_sweep_x-=4;
        if(pig_y>107 && (int16_t)pig_x>=pig_sweep_x-6 && (int16_t)pig_x<=pig_sweep_x+18)
            damage(SWEEP_HIT,0);
        if(!pig_boss_ticks) {pig_boss_action=BOSS_OPEN; pig_boss_ticks=77;}
        break;
    case CHAIR_TELL:
        if(pig_boss_ticks)break;
        spawn_object(BOSS_X-13,99,-2,HOSTILE,1);
        pig_boss_action=BOSS_OPEN; pig_boss_ticks=108;
        pig_cue(CUE_THROW);
        break;
    case BOSS_OPEN:
        if(!pig_boss_ticks) {
            pig_boss_action=BOSS_WAIT; pig_boss_ticks=35;
            clear_objects();
        }
        break;
    }
}

static void checkpoint(void) {
    reach_gym=1;
    save_piggy(PIG_GYM_SAVE|(pig_shortcut?PIG_SHORTCUT_SAVE:0),0);
}

static uint8_t door_for(uint16_t x,uint16_t center){return distance(x,center)<17;}

static uint8_t at_combat_door(uint16_t far) {
    return door_for(pig_x,far) || (pig_room!=HALL && door_for(pig_x,27)) ||
           (pig_room==HALL && door_for(pig_x,HALL_SHORTCUT)) ||
           (pig_room==CLASSROOM && door_for(pig_x,WEST_DOOR)) ||
           (pig_room==CATWALK && door_for(pig_x,765));
}

static uint8_t doors(uint8_t e) {
    uint16_t far=pig_widths[pig_room]-29;
    if(!(e&J_UP))return 0;
    if(pig_room==LOCKERS && door_for(pig_x,440) && !pig_healed) {
        pig_healed=1; pig_health=FULL_HEALTH; pig_ribbon=100; ribbon_reason=AID_USED; pig_cue(CUE_BREAK); return 0;
    }
    if(wave_live){
        /* Up away from a doorway is not a blocked telekinetic attack. */
        if(at_combat_door(far))hint(FIGHT_GATE,65);
        return 0;
    }
    if(pig_room==HALL && door_for(pig_x,HALL_SHORTCUT)) {
        if(pig_shortcut){travel(CATWALK,765);return 1;}
        pig_cue(CUE_CLANG);return 0;
    }
    if(pig_room==CLASSROOM && door_for(pig_x,WEST_DOOR)) {travel(DIRECT,26);return 1;}
    if(pig_room==CATWALK && door_for(pig_x,765)) {
        pig_shortcut=1;save_piggy(PIG_SHORTCUT_SAVE,0);
        travel(HALL,HALL_SHORTCUT);pig_ribbon=107;ribbon_reason=STAIR_UNLATCHED;pig_cue(CUE_DOOR);
        return 1;
    }
    if(pig_room==LOBBY && door_for(pig_x,99)) {
        if(!reach_gym)checkpoint();
        travel(BALLROOM,37);return 1;
    }
    if(pig_room==LOBBY) {
        if(door_for(pig_x,27)){travel(DIRECT,pig_widths[DIRECT]-29);pig_left=1;return 1;}
        if(door_for(pig_x,169)){travel(CATWALK,pig_widths[CATWALK]-29);pig_left=1;return 1;}
        return 0;
    }
    if(pig_room<LOBBY && door_for(pig_x,27) && pig_room!=HALL) {
        static const uint8_t previous[]={HALL,HALL,CLASSROOM,CLASSROOM,LOCKERS};
        static const uint16_t previous_x[]={0,955,WEST_DOOR,1803,987};
        uint8_t r=pig_room;
        travel(previous[r],previous_x[r]); pig_left=1;return 1;
    }
    if(pig_room<LOBBY && door_for(pig_x,far)) {
        if(pig_room==DIRECT || pig_room==CATWALK) {
            travel(LOBBY,pig_room==DIRECT?47:145);checkpoint();
        }else {
            static const uint8_t next[]={CLASSROOM,LOCKERS,LOBBY,CATWALK,LOBBY};
            travel(next[pig_room],26);
        }
        return 1;
    }
    return 0;
}

static void camera_follow(void) {
    uint16_t max=pig_widths[pig_room]-160;
    uint16_t desired=pig_x>72?pig_x-72:0;
    if(desired>max)desired=max;
    if(pig_camera<desired) pig_camera+=desired-pig_camera>3?3:desired-pig_camera;
    if(pig_camera>desired) pig_camera-=pig_camera-desired>3?3:pig_camera-desired;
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

static const char *first_caption(void) {
    if(paused) return "START RESUME";
    if(failure)return reach_gym?"A RETRY: GYM DOORS":"A RETRY: LAST DOOR";
    if(storm_done)return "A  TRACK LIST";
    if(pig_intro)return pig_intro==INTRO_HEARD_VECNA ? "ELEVEN: THAT VOICE." : "ELEVEN: MAX?";
    if(pig_outro)return release_line();
    if(message_time) {
        static const char *const messages[]={
            "", "THE LUNGE HIT", "DEBRIS HIT", "THE ROOTS HIT", "THE SWEEP HIT", "THE CHAIR HIT",
            "GUARD HELD", "SHOVE MISSED", "NOTHING CAUGHT", "THE CATWALK GAVE WAY", "BACK ON THE CATWALK", "THE GATE IS HELD"
        };
        return messages[pig_cause];
    }
    if(pig_room==FIRST_RUN)return "MAX / RIGHT TO RUN";
    if(pig_room==BALLROOM) {
        if(pig_phase_time){
            static const char *const progress[]={"","ONE BINDING BROKE","TWO BINDINGS BROKE","LAST BINDING WEAK"};
            return progress[pig_boss_phase];
        }
        if(pig_boss_action==SWEEP_TELL || pig_boss_action==SWEEP)return "FLOOR SWEEP";
        if(pig_boss_action==CHAIR_TELL)return "CHAIR RISING";
        if(pig_boss_action==BOSS_OPEN)return "VECNA IS OPEN";
        return "FREE MAX";
    }
    if(pig_room==LOCKERS && door_for(pig_x,440))return pig_healed?"FIRST AID USED":"UP  FIRST AID";
    if(wave_live && at_combat_door(pig_widths[pig_room]-29))return "THE GATE IS HELD";
    if(pig_room==HALL && door_for(pig_x,HALL_SHORTCUT))return pig_shortcut?"UP  STAFF STAIRS":"STAIRS LOCKED";
    if(pig_room==CLASSROOM && door_for(pig_x,WEST_DOOR))return "UP  WEST WING";
    if(pig_room==CATWALK && door_for(pig_x,765))return "UP  STAFF STAIRS";
    if(pig_room==LOBBY) {
        if(door_for(pig_x,27))return "UP  WEST WING";
        if(door_for(pig_x,169))return "UP  CATWALK";
        if(door_for(pig_x,99))return "UP  SNOW BALL";
        return "GYM CHECKPOINT";
    }
    if(wave_live) {
        if(wave_delay)return "MORE ARE COMING";
        if(pig_room==HALL && pig_wave==0)return "B TAP TO SHOVE";
        if(pig_room==CLASSROOM && !pig_wave)return "B HOLD THE CHAIR";
        return "";  // The gate and enemies already show what is blocking Eleven.
    }
    if(pig_room<LOBBY && door_for(pig_x,pig_widths[pig_room]-29)) {
        static const char *const outward[]={"UP  CLASSROOMS","UP  LOCKER ROOM","UP  GYM DOORS","UP  GYM CATWALK","UP  GYM DOORS"};
        return outward[pig_room];
    }
    if(pig_room>HALL && pig_room<LOBBY && door_for(pig_x,27))return "UP  GO BACK";
    if(pig_ribbon){
        static const char *const ribbons[]={"PATH CLEAR","FIRST AID USED","STAIRS UNLATCHED"};
        return ribbons[ribbon_reason];
    }
    if(pig_room==CLASSROOM && pig_x>(WEST_DOOR-62))return "WEST WING / LOCKERS";
    return "";
}

/* A held chair remains carried after a B release consumed by Pause.
   No RELEASE instruction until a real gameplay B press arms it again. */
static const char *throw_caption(void) {
    return hold_time?"RELEASE B TO THROW":"PRESS B THEN RELEASE";
}

static const char *second_caption(void) {
    if(paused) return dev_mode || saves[active_slot].cleared!=2 ? "B  RETURN TO TITLE" : "B SAVE AT LAST DOOR";
    if(failure)return "START  TO TITLE";
    if(storm_done)return "FIRST RUN CONTINUES";
    if(pig_intro)return pig_intro==INTRO_HEARD_VECNA ? "IT'S FROM THE GYM." : "I'LL CHECK THE GYM.";
    if(pig_outro)return "  ";
    if(message_time) {
        static const char *const fixes[]={
            "", "JUMP OR TAP B EARLY", "FACE IT AND HOLD B", "A JUMP THE ROOTS", "A JUMP THE FLOOR",
            "FACE IT AND HOLD B", "WAIT FOR RECOVERY", "FACE IT / STEP IN", "HOLD AS IT COMES IN", "HOLD A OVER THE GAP", "HOLD A OVER THE GAP", "CLEAR THE ROOM FIRST"
        };
        if(pig_room==BALLROOM && pig_cause==BLOCKED && !sweep_again)return "JUMP THEN TAP B";
        return fixes[pig_cause];
    }
    if(pig_room==BALLROOM) {
        if(pig_phase_time)
            return pig_boss_phase==1?"WATCH HIS HIGH HAND":pig_boss_phase==2?"VINES CLOSE THE LEFT":"ONE MORE COUNTER";
        if(pig_boss_action==SWEEP_TELL || pig_boss_action==SWEEP)return "A JUMP";
        if(pig_boss_action==CHAIR_TELL)return "B HOLD TO CATCH";
        if(pig_boss_action==BOSS_OPEN)
            return pig_held!=NO_OBJECT?throw_caption():sweep_again?"B HOLD TO CATCH":"TAP B WITHIN REACH";
        return "WATCH HIS HANDS";
    }
    if(wave_live && at_combat_door(pig_widths[pig_room]-29))return "CLEAR THE ROOM FIRST";
    if(pig_room==HALL && pig_x<102)return "A JUMP / B SHOVE";
    if(wave_delay)return "WATCH BOTH SIDES";
    if(pig_room==HALL && door_for(pig_x,HALL_SHORTCUT) && !pig_shortcut)return "LATCH ON FAR SIDE";
    if(pig_held!=NO_OBJECT)return throw_caption();
    if(pig_room==CLASSROOM) {
        if(pig_x<99 || (wave_live && !pig_wave))return "B HOLD TO LIFT";
        if(pig_x>(WEST_DOOR-62) && !wave_live)return "HARD / FIRST AID";
        if(wave_live)return "HOLD B CATCH DEBRIS";
    }
    if(pig_room==DIRECT && wave_live)return "THROW OR EVADE";
    if(pig_room==CATWALK && door_for(pig_x,765))return "UNLATCH FROM HERE";
    if(pig_room==CATWALK && pig_x<125)return "A JUMP THE GAPS";
    if(pig_room==LOBBY && !door_for(pig_x,99))return "SNOW BALL AHEAD";
    if(pig_room==FIRST_RUN)return "A JUMP";
    return "";
}

uint8_t piggy_play(uint8_t entry) BANKED {
    memset(cleared,0,sizeof(cleared));
    const SaveGame *s=&saves[active_slot];
    uint8_t live=!dev_mode && active_slot<SAVE_SLOTS && s->cleared==2;
    const PigCheckpoint *point=live ? &pig_checkpoints[active_slot] : 0;
    uint8_t anchor=point ? point->anchor : PIG_NO_ANCHOR;
    pig_shortcut=live && (s->flags&PIG_SHORTCUT_SAVE)!=0;
    reach_gym=live && (s->flags&PIG_GYM_SAVE)!=0;
    pig_intro=entry!=PIG_FIRST_RUN && !reach_gym && !anchor
        ? (entry==PIG_FROM_MIND ? INTRO_HEARD_VECNA : INTRO_SEARCH) : INTRO_NONE;
    pig_health=FULL_HEALTH; pig_beat=paused=pig_healed=0;
    uint8_t starting_room;
    uint16_t starting_x=24;
    if(entry==PIG_RELEASE){starting_room=BALLROOM;starting_x=62;pig_intro=0;}
    else if (entry==PIG_FIRST_RUN) starting_room=FIRST_RUN;
    else if(anchor) {
        starting_room=anchors[anchor].room; starting_x=anchors[anchor].x;
        pig_health=point->vitals&7; pig_healed=!!(point->vitals&8);
        memcpy(cleared,point->waves,sizeof(cleared));
    } else if(reach_gym){starting_room=LOBBY;starting_x=99;pig_health=GYM_HEALTH;}
    else starting_room=HALL;
    enter(starting_room,starting_x);
    if(entry==PIG_RELEASE){
        /* pig_load keeps the new room dark until this tableau's OAM and HUD arrive. */
        pig_boss_phase=4;pig_door_open=1;pig_outro=1;
        pig_boss_action=BOSS_DOWN;pig_boss_ticks=RELEASE_END;
    }
    uint8_t last=joypad();
    for (;;) {
        uint8_t j=joypad(), e=j&~last;
        last=j;
        if(pig_intro) {
            if((room_frames>75 && (e&(J_A|J_START))) || room_frames>=132){
                pig_intro=0;room_frames=0;continue;
            }
            ++room_frames; ++pig_beat;
        } else if(pig_outro) {
            if(pig_boss_ticks) --pig_boss_ticks;
            if(pig_boss_ticks<=177 && pig_boss_ticks>=143 && !(pig_boss_ticks&1)) ++pig_outro;
            if(!pig_boss_ticks){
                silence(); return 1;
            }
        } else if(storm_done) {
            if(e&(J_A|J_START|J_B)) return 1;
        } else if(failure) {
            if(e&J_A) {
                pig_health=reach_gym?GYM_HEALTH:hearts_at_entry;
                if(pig_health<2)pig_health=2;
                if(reach_gym)enter(LOBBY,99);else enter(pig_room,retry_x);
                continue;
            }
            if(e&J_START)return 0;
        } else if(paused) {
            /* A B-up swallowed by pause disarms a throw or shove, not the
               carried chair. Holding B throughout keeps the original release. */
            if(!(j&J_B))hold_time=pig_focus=0;
            if(e&J_B){safe_checkpoint();return 0;}
            if(e&J_START)paused=0;
        } else if(e&J_START) {
            paused=1;
            if(!(j&J_B))hold_time=pig_focus=0;
            silence();
        } else if(pig_freeze) --pig_freeze;
        else {
            ++room_frames; ++pig_beat;
            if(pig_invincible)--pig_invincible;
            if(pig_phase_time)--pig_phase_time;
            if(pig_fx_ticks)--pig_fx_ticks;
            if(message_time)--message_time;
            if(pig_ribbon)--pig_ribbon;
            if(cooldown)--cooldown;
            move(j,e);
            if (pig_room==FIRST_RUN) {
                if(pig_x>=pig_widths[FIRST_RUN]-24)storm_done=1;
            }else {
                if(doors(e))continue;
                start_wave();
                power(j,e);
                objects_tick();
                enemy_tick();
                if(pig_room==BALLROOM)boss_tick();
            }
            camera_follow();
            pig_score();
        }
        const char *labels[]={room_names[pig_room],first_caption(),second_caption()};
        for(uint8_t i=0;i<3;++i){
            if(captions[i]==labels[i])continue;
            captions[i]=labels[i];
            memset(pig_lines[i],0,sizeof(pig_lines[i]));
            strncpy(pig_lines[i],labels[i],20);
            pig_dirty|=1u<<i;
        }
        pig_draw();
    }
}
