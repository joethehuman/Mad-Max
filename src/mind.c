#pragma bank 56
#include "mind_boards.h"
#include "campaign.h"
#include "snowball.h"

uint8_t mind_room,mind_face,mind_y,mind_step;
uint16_t mind_flags,mind_x,mind_mask;
static uint8_t last_keys,hud_mode,walk,stair,stair_goal,reach;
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
static uint8_t at_stairs(void){return mind_room&&mind_x>=18&&mind_x<=34;}
static void hud(uint8_t force){
    uint8_t next=0;
    if(!mind_room)next=1;
    else if(stair||at_stairs())next=2;
    else if(school_stand()!=255)next=3;
    else if(mind_x>132 && school_exit())next=4;
    if(!force && next==hud_mode)return;
    hud_mode=next;
    line(0,names[mind_room]);
    switch(next){
        case 1:line(0,"LUCAS. THE SNOW BALL");line(1,"I CAN HIDE THERE.");break;
        case 2:line(1,"UP / DOWN  CLIMB");break;
        case 3:line(1,"UP   TURN THE MIRROR");break;
        case 4:line(1,mind_room==TICKETS?(mind_y==56?"TROPHY GALLERY    >":"ART STUDIO        >"):"DOOR OPEN         >");break;
        default:line(1,mind_room==TICKETS?"TWO WINGS / TWO DOORS":"FOLLOW THE LIGHT");
    }
}
static void enter(uint8_t r,uint8_t x,uint8_t y){
    if(r==TROPHIES)mind_flags&=(uint16_t)~1u;
    if(r==ART_ROOM)mind_flags|=1;
    mind_room=r;mind_x=x;mind_y=y;stair=walk=reach=0;
    school_load();hud(1);draw_max(0,x,y,0);puzzle_show(0);school_save();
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
        if(!stair && (e&J_UP) && stand!=255){school_turn(stand);reach=9;}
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
