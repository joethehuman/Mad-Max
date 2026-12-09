#pragma bank 56
#include "mind_boards.h"
#include "campaign.h"
#include "snowball.h"

uint8_t mind_room,mind_face,mind_y,mind_step;
uint16_t mind_flags,mind_x,mind_mask;
static uint8_t last_keys,hud_mode,walk,stair,stair_goal,reach,notice_time;
static const char *const names[]={"CEMETERY","DANCE FOYER","TICKET HALL","TROPHY GALLERY","ART STUDIO","PHOTO BOOTH","BACKSTAGE","SNOW BALL GYM"};
static uint8_t previous_room(void){
    switch(mind_room){
        case FOYER:return GRAVE;
        case TICKETS:return FOYER;
        case TROPHIES:case ART_ROOM:return TICKETS;
        case PHOTOS:return (mind_flags&1)?ART_ROOM:TROPHIES;
        case BACKSTAGE:return PHOTOS;
        default:return BACKSTAGE;
    }
}
static uint8_t at_stairs(void){return mind_room>FOYER&&mind_x>=18&&mind_x<=34;}
static const char *goal(void){
    uint8_t lit=school_latches[mind_room-1];
    if(mind_room==TICKETS){
        if((lit&5)==5)return "EITHER EXIT IS OPEN";
        if(lit&1)return "UPPER EXIT OPEN   >";
        if(lit&4)return "LOWER EXIT OPEN   >";
        return "ONE RING PER EXIT";
    }
    if(lit&4)return "EXIT SHUTTER OPEN >";
    if(mind_room>TICKETS && !(lit&1))return "SQUARE OPENS BARS";
    if(mind_room>=BACKSTAGE && !(lit&2))return "DIAMOND OPENS BARS";
    return "LIGHT THE EXIT RING";
}
enum { WALKING, IN_GRAVE, ON_STAIRS, AT_STAND, AT_EXIT, AT_BARS, CAUGHT_LIGHT };
static void hud(uint8_t force){
    uint8_t next=WALKING;
    if(!mind_room)next=IN_GRAVE;
    else if(notice_time)next=CAUGHT_LIGHT;
    else if(stair||at_stairs())next=ON_STAIRS;
    else if(school_stand()!=255)next=AT_STAND;
    else if(mind_x>129 && school_exit())next=AT_EXIT;
    else if(school_blocked((uint8_t)mind_x+1,mind_y))next=AT_BARS;
    if(!force && next==hud_mode)return;
    hud_mode=next;
    line(0,names[mind_room]);
    switch(next){
        case IN_GRAVE:line(0,"LUCAS. THE SNOW BALL");line(1,"I CAN HIDE THERE.");break;
        case ON_STAIRS:line(1,"UP / DOWN  CLIMB");break;
        case AT_STAND:line(0,goal());line(1,"A  TURN MIRROR");break;
        case AT_EXIT:line(1,mind_room==TICKETS?(mind_y==56?"TROPHY GALLERY    >":"ART STUDIO        >"):"DOOR OPEN         >");break;
        case AT_BARS:line(0,"BARS SHUT");line(1,goal());break;
        case CAUGHT_LIGHT:line(0,"TARGET STAYS LIT");line(1,goal());break;
        default:line(1,goal());break;
    }
}
static void enter(uint8_t r,uint8_t x,uint8_t y){
    if(r==TROPHIES)mind_flags&=(uint16_t)~1u;
    if(r==ART_ROOM)mind_flags|=1;
    /* Older tapes may resume on the Foyer's former upstairs walkway. */
    mind_room=r;mind_x=x;mind_y=r==FOYER?104:y;stair=walk=reach=notice_time=0;
    school_load();
    while(mind_x>8 && school_blocked((uint8_t)mind_x,mind_y))--mind_x;
    hud(1);draw_max(0,mind_x,mind_y,0);puzzle_show(0);school_save();
    last_keys=joypad();
}
static uint8_t pause(void){
    line(0,"START  RESUME");line(1,"B  BACK TO TITLE");
    for(;;){
        vsync();uint8_t key=joypad(),edge=key&~last_keys;last_keys=key;
        if(edge&J_B)return 1;
        if(edge&J_START){hud(1);return 0;}
    }
}
void mind_play(uint8_t resume) BANKED {
    chapter_state=9;silence();mind_flags=0;mind_face=0;mind_step=0;
    const SaveGame *s=saves+active_slot;
    if(resume==2){mind_room=CONTACT;snowball_film(dev_mode?2:s->cleared>=2);return;}
    school_restore(resume);
    uint8_t r=resume?s->room:0;
    uint8_t y=resume?s->y:112;
    uint8_t x=resume?(uint8_t)s->x:28;
    if(r>DANCE_GYM){r=0;x=28;}
    if(!r)y=112;
    else if(y!=56&&y!=80&&y!=104)y=104;
    if(resume)mind_flags=s->flags&1;
    enter(r,x,y);
    for(;;){
        uint8_t k=joypad(),e=k&~last_keys;last_keys=k;
        if(e&(J_START|J_SELECT)){if(pause())break;continue;}
        ++mind_step;
        uint8_t moving=0,pose=(mind_step>>4)&3;
        uint8_t stand=school_stand();
        if(notice_time)--notice_time;
        if(!stair && (e&(J_A|J_UP)) && stand!=255){
            uint8_t old=school_latches[mind_room-1];
            school_turn(stand);reach=9;
            notice_time=old!=school_latches[mind_room-1]?72:0;
            hud(1);
        }
        else if(!stair && at_stairs()){
            if((k&J_UP)&&mind_y>56){stair=1;stair_goal=mind_y-24;}
            if((k&J_DOWN)&&mind_y<104){stair=1;stair_goal=mind_y+24;}
        }
        if(stair){
            mind_x=28;mind_face=0;
            if(mind_y<stair_goal)++mind_y;else --mind_y;
            if(mind_y==stair_goal)stair=0;
            pose=36+((mind_y>>2)&1)*2;
        }else if(k&(J_LEFT|J_RIGHT)){
            int8_t delta=(k&J_RIGHT)?1:-1;
            mind_face=delta<0;
            if(delta<0&&mind_x<=8&&mind_room){
                uint8_t old=mind_room,prev=previous_room();
                enter(prev,143,!prev?112:prev==TICKETS&&old==TROPHIES?56:104);continue;
            }
            uint8_t target=(uint8_t)(mind_x+delta);
            if(target>=8&&target<=151&&!school_blocked(target,mind_y)){mind_x=target;moving=1;}
            if(delta>0&&mind_x>=148){
                uint8_t dest=school_exit();
                if(dest==CONTACT){mind_flags|=FINISHED;school_save();mind_room=CONTACT;snowball_film(dev_mode?2:s->cleared>=2);break;}
                if(dest){enter(dest,13,104);continue;}
            }
        }
        if(moving){pose=4+((++walk>>2)&7);reach=0;}
        else if(reach&&!stair){pose=32+(9-reach)/3;--reach;}
        hud(0);mind_music();draw_max(pose,mind_x,mind_y,0);
    }
    mind_face=0;silence();
}
