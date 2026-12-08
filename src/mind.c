#pragma bank 56
#include "mind.h"
#include "campaign.h"
#include "snowball.h"
#include <string.h>

uint8_t mind_room,mind_face,mind_modal,mind_tape,mind_y,mind_ground,mind_air,mind_age,mind_step,mind_caught;
uint8_t mind_use,mind_echo,mind_real,mind_hunter,mind_pose,mind_knocks,mind_mirrors,mind_reel,mind_duck;
uint8_t mind_rep0,mind_rep1,mind_loss,mind_loop,mind_len,mind_rec_pos,mind_changed,mind_last_keys;
uint16_t mind_flags,mind_x,mind_camera,mind_time,mind_mask,beast_x;
int16_t mind_vx;
static int16_t fx,fy,vy;
static uint8_t entry_y=116,safe_y;
static uint16_t safe_x;
static uint8_t grace,buffer,walk_clock,last,actions[180];
uint8_t mind_tape_action;
uint8_t mind_on_mark;
static uint8_t delayed_x[96],delayed_y[96],delayed_pose[96],delay_pos;

typedef struct {uint16_t l,r;uint8_t y;} Ledge;
static const Ledge gym_ledges[]={{145,173,100},{185,219,87},{235,289,77},{313,344,87},{375,441,94},{453,500,76}};
static const Ledge theater_ledges[]={{185,215,102},{227,262,92},{275,467,79}};
static const uint8_t walk_ticks[]={5,4,5,7,5,5,4,5};
static const uint8_t run_ticks[]={4,5,7,5,5,4,5};
static uint8_t movement_cel(uint8_t t,uint8_t fast){
    const uint8_t *ticks=fast?run_ticks:walk_ticks;
    uint8_t n=fast?7:8,base=fast?12:4;
    t%=fast?35:40;
    for(uint8_t i=0;i<n;i++){if(t<ticks[i])return base+i;t-=ticks[i];}
    return base;
}
void mind_reset_tape(void) BANKED {mind_tape=TAPE_STOP;mind_echo=mind_len=mind_loop=mind_rec_pos=mind_tape_action=0;}
void mind_tape_sample(uint8_t act) BANKED {
    mind_real=act;mind_echo=0;
    if(mind_tape==TAPE_REC){
        actions[mind_len++]=act;mind_tape_action|=act;
        if(mind_len==sizeof(actions)){
            if(mind_tape_action){mind_tape=TAPE_PLAY;mind_loop=0;mind_sound(0);}
            else {mind_reset_tape();mind_empty_note();}
        }
    }else if(mind_tape==TAPE_PLAY && mind_len){
        mind_echo=actions[mind_loop];if(++mind_loop==mind_len)mind_loop=0;
    }
}
static void tape_key(void){
    if(mind_tape==TAPE_REC){
        if(!mind_tape_action){mind_reset_tape();mind_empty_note();}
        else {mind_tape=TAPE_PLAY;mind_loop=0;}
    }else {mind_reset_tape();mind_tape=TAPE_REC;}
    mind_sound(0);
}
void mind_commit(void) BANKED {save_mind(mind_room==CONTACT?HATCH:mind_room,mind_room==CONTACT?174:safe_x,mind_room==CONTACT?116:safe_y);}
static uint16_t view_x(void){
    if(mind_room==CONTACT)return 0;
    uint16_t max=mind_width[mind_room]-160;
    if(mind_x<72)return 0;
    uint16_t cam=mind_x-72;return cam>max?max:cam;
}
static void render(void){
    uint16_t aim=view_x();
    if(mind_camera<aim){mind_camera+=aim-mind_camera>3?3:aim-mind_camera;}
    if(mind_camera>aim){mind_camera-=mind_camera-aim>3?3:mind_camera-aim;}
    mind_scroll(mind_camera,mind_mask);
    DISABLE_OAM_DMA; /* All actors and SCX become visible in the same VBlank. */
    if(mind_room==GYM||(mind_room==CLOCK && (mind_flags&VOICE))){
        static const uint8_t flap[]={0,0,1,2,2,3,1,0};
        static const uint8_t height[]={30,30,31,32,32,31,30,29};
        uint8_t beat=(mind_step>>2)&7;
        mind_monster(beast_x,(mind_hunter||beast_listens)?4:flap[beat],height[beat]);
    }
    if(mind_room==CONTACT){HIDE_SPRITES;mind_still_frame();return;}
    if(mind_room==THEATER)mind_project(delayed_x[delay_pos],delayed_y[delay_pos],delayed_pose[delay_pos]);
    draw_max(mind_pose,mind_x-mind_camera,mind_y,(uint8_t)mind_camera);SHOW_SPRITES;
}
void mind_enter(uint8_t room,uint16_t x) BANKED {
    mind_changed=1;
    if(mind_room==BOOTH&&room==THEATER&&x==429)entry_y=79;
    mind_room=room;mind_x=safe_x=x;fx=x*16;mind_y=safe_y=entry_y;fy=entry_y*16;entry_y=116;mind_ground=1;
    mind_vx=vy=0;buffer=grace=mind_duck=mind_air=mind_use=mind_hunter=mind_caught=0;
    mind_age=mind_step=mind_modal=mind_time=0;mind_mask=0;mind_pose=0;mind_face=0;mind_changed=1;mind_on_mark=0;
    memset(delayed_x,32,sizeof(delayed_x));memset(delayed_y,116,sizeof(delayed_y));memset(delayed_pose,0,sizeof(delayed_pose));delay_pos=0;
    mind_reset_tape();mind_puzzle_reset();mind_camera=view_x();
    mind_load(room,mind_camera,mind_mask);mind_hud(1);render();
    if(room!=CONTACT)mind_commit();
}
static uint8_t skating(void){return mind_room>=SPLICE&&mind_room<=ROOF;}
static uint8_t floor_at(uint16_t x){
    static const uint16_t gaps[]={172,188,415,435,611,627,130,150,205,223};
    uint8_t first,n;
    if(mind_room==AISLE){first=0;n=6;}
    else if(mind_room==ROOF){first=6;n=10;}else return 116;
    for(uint8_t i=first;i<n;i+=2)if(x>=gaps[i]&&x<=gaps[i+1])return 155;
    return 116;
}
static void move_x(uint8_t j){
    int8_t dir=(j&J_RIGHT)?1:(j&J_LEFT)?-1:0;
    int16_t target=dir*(mind_duck?10:23);
    if(skating()){
        if(j&J_LEFT)mind_vx=mind_vx>3?mind_vx-3:0;
        else if(j&J_RIGHT){if(mind_vx<34)++mind_vx;}
        else if(!(mind_step&7)&&mind_vx>0)--mind_vx;
    }else{
        if(mind_vx<target){mind_vx+=3;if(mind_vx>target)mind_vx=target;}
        if(mind_vx>target){mind_vx-=3;if(mind_vx<target)mind_vx=target;}
        if(dir)mind_face=dir<0;
    }
    int16_t old=fx;fx+=mind_vx;
    int16_t max=(mind_width[mind_room]-10)*16;
    if(fx<10*16){fx=10*16;mind_vx=0;}else if(fx>max){fx=max;mind_vx=0;}
    uint16_t x=fx>>4;
    uint16_t wall=0;
    if(mind_room==GRAVE && !(mind_mask&2))wall=244;
    if(mind_room==THEATER && mind_y<=84 && !(mind_mask&1))wall=343;
    if(mind_room==GYM && mind_y>99 && !mind_duck){
        if(mind_x<=178 && x>178)wall=182;
        if(mind_x>=345 && x<345)wall=341;
    }
    if(wall && ((old<(int16_t)wall*16&&fx>=(int16_t)(wall-4)*16 && mind_vx>0) ||
                (old>(int16_t)wall*16&&fx<=(int16_t)(wall+4)*16 && mind_vx<0))){
        fx=old;mind_vx=0;
    }
    mind_x=fx>>4;
}
static uint8_t near(uint16_t a,uint16_t b,uint8_t d){return a+d>=b&&b+d>=a;}
static void footwork(uint8_t j,uint8_t hit){
    uint8_t old_ground=mind_ground;
    uint8_t low_bench=mind_room==GYM && mind_y>99 && mind_x>178 && mind_x<345;
    mind_duck=(j&J_DOWN)||low_bench;
    move_x(j);
    /* Jump buffer and ledge grace rules adapted from GBVM platform.c (MIT).
       Convert the counters to our 1/16-pixel controller. */
    if(hit&J_A)buffer=7;else if(buffer)--buffer;
    if(mind_ground)grace=5;else if(grace)--grace;
    if(buffer && grace && !low_bench){
        vy=-58;mind_ground=grace=buffer=0;mind_air=1;mind_sound(7);
    }
    if(!(j&J_A)&&vy< -22&&mind_air>4)vy=-22;
    if(mind_room==GYM&&(mind_flags&LADDER)&&near(mind_x,462,8)&&(j&J_UP)&&mind_y>76){
        fy-=24;mind_y=fy>>4;mind_pose=36+((mind_step>>3)&3);mind_ground=0;vy=0;return;
    }
    int16_t old=fy;fy+=vy;vy+=3;if(vy>65)vy=65;
    uint8_t lowest=floor_at(mind_x);
    const Ledge *p=0;uint8_t count=0;
    if(mind_room==GYM){p=gym_ledges;count=sizeof(gym_ledges)/sizeof(*p);}
    if(mind_room==THEATER){p=theater_ledges;count=sizeof(theater_ledges)/sizeof(*p);}
    for(uint8_t i=0;i<count;i++){
        if(mind_x>=p[i].l && mind_x<=p[i].r && old<=(int16_t)p[i].y*16 && fy>=(int16_t)p[i].y*16 && vy>=0 && p[i].y<lowest)lowest=p[i].y;
    }
    mind_ground=0;
    /* A skate deck supports a crossing from above, not feet that have
       already dropped through a hole. Ordinary floors and one-way ledges
       in the puzzle rooms keep their original rules. */
    uint16_t surface=(uint16_t)lowest*16u;
    uint8_t board_room=mind_room==AISLE || mind_room==ROOF;
    if(fy>=(int16_t)surface && (!board_room || old<=(int16_t)surface)){fy=(int16_t)lowest*16;vy=0;mind_ground=1;mind_air=0;}
    else if(mind_air<250)++mind_air;
    mind_y=fy>>4;
    if(mind_ground && mind_y<=116){safe_x=mind_x;safe_y=mind_y;}
    if(!old_ground&&mind_ground && mind_age>5)mind_sound(7);
    if(mind_use)--mind_use;
    if(mind_vx)++walk_clock;
    if(skating())mind_pose=!mind_ground?48:mind_duck?47:(j&J_LEFT)?49:(j&J_RIGHT)?43+((walk_clock>>3)%4):43;
    else if(!mind_ground)mind_pose=vy<-28?20:vy<0?21:vy<24?22:23;
    else if(mind_use)mind_pose=32+((12-mind_use)>>2);
    else if(mind_duck)mind_pose=mind_vx?30:29;
    else if(mind_vx)mind_pose=movement_cel(walk_clock,(mind_vx>19 || mind_vx< -19));
    else mind_pose=(mind_step>>4)&3;
    if(mind_room==THEATER){
        delayed_x[delay_pos]=(uint8_t)(mind_x>>1);delayed_y[delay_pos]=mind_y;
        delayed_pose[delay_pos]=!mind_ground?2:mind_vx?((walk_clock>>3)&1):0;
        if(++delay_pos==96)delay_pos=0;
        mind_on_mark=delayed_x[delay_pos]>=182 && delayed_x[delay_pos]<=191 && delayed_y[delay_pos]==79;
    }
}
void mind_play(uint8_t resume) BANKED {
    chapter_state=9;silence();uint8_t room=GRAVE;uint16_t x=39;
    const SaveGame *s = &saves[active_slot];
    entry_y=116;mind_flags=0;
    if(resume==2){room=CONTACT;x=80;mind_flags=s->flags;}
    else if(resume){room=s->room;x=s->x;entry_y=s->y;mind_flags=s->flags;}
    mind_loss=0;mind_enter(room,x);last=joypad();
    for(;;){
        uint8_t j=joypad(),e=j&~last;last=j;mind_last_keys=j;
        if(mind_modal){
            if(mind_overlay(j,e))break;
            if(mind_modal==3)mind_music();
            vsync();continue;
        }
        if((e&(J_START|J_SELECT))&&mind_room!=CONTACT){mind_pause();continue;}
        if(mind_caught){
            if(--mind_caught==0){
                uint16_t start=mind_room==GYM?74:mind_room==CLOCK?210:mind_room==AISLE&&mind_x>380?370:26;
                uint8_t reason=mind_retry;
                mind_enter(mind_room,start);
                mind_retry_note(reason);
            }else{mind_pose=mind_caught>16?40:41;render();}
            continue;
        }
        ++mind_step;++mind_time;if(mind_age<250)++mind_age;
        if((e&J_B)&&(mind_flags&WALKMAN)&&mind_room<=CLOCK)tape_key();
        if(mind_modal)continue;
        mind_changed=0;
        if(mind_room!=CONTACT)footwork(j,e);
        mind_puzzle(j,e);
        if(mind_changed)continue;
        if(mind_room==CONTACT){
            if(mind_time>=RADIO_END){
                snowball_film(dev_mode ? 2 : saves[active_slot].cleared>=2);break;
            }
            snowball_radio(mind_time);
        }
        if(!mind_modal)mind_hud(0);
        if(mind_room!=CONTACT)mind_music();
        render();
    }
    mind_face=0;mind_modal=0;shadow_OAM[39].y=0;silence();
}
