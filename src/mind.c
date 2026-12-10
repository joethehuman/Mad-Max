#pragma bank 56
#include "mind_maze.h"
#include "campaign.h"
#include "snowball.h"
#include "maze_layout.h"
#include "tape.h"

uint8_t mind_room,mind_face,mind_y,mind_step;
uint16_t mind_flags,mind_x,mind_mask;
uint16_t maze_room_colors[28];
static uint8_t last_keys,walk_phase,room_view,prompt_id;
enum { OUT_OF_TRANCE=1, REMEMBER_DANCE=2, THOUGHT_GRAVE=1, THOUGHT_DANCE, THOUGHT_JAM, THOUGHT_LOCKER };

static uint8_t floor_at(const MazeRoom *r,uint8_t x){
    if(mind_room==MAZE_ATTIC && x>=84 && x<=184){
        if(x<116)return 114-3*((x-84)>>2);
        if(x<=148)return 90;
        uint8_t climbed=3*((x-148)>>2);
        return climbed>=26?64:90-climbed;
    }
    if(x<=r->stair_start)return r->floor;
    uint8_t climbed=((x-r->stair_start)>>2)<<1;
    return r->floor-(climbed<r->rise?climbed:r->rise);
}
static uint8_t camera_at(const MazeRoom *r,uint8_t x){
    if(x<=80)return 0;
    uint8_t scroll=x-80,limit=r->width-160;
    return scroll<limit?scroll:limit;
}
static void actor(uint8_t pose){
    draw_max(pose,(uint8_t)mind_x-room_view,mind_y,room_view);
}
static uint8_t nearby(uint8_t previous_x){
    const MazeRoom *r=rooms+mind_room;
    uint8_t nearest=255,best=255,retained=255;
    for(uint8_t i=r->first_door;i<r->first_door+r->count;++i){
        /* The porch spawn is on the open side of its wide double frame. */
        int16_t center=doors[i].x;
        uint8_t radius=19;
        if(mind_room==MAZE_GRAVE){center-=8;radius=24;}
        int16_t dx=(int16_t)mind_x-center;
        uint8_t distance=dx<0?-dx:dx;
        if(distance>radius)continue;
        /* A door just crossed takes priority even where two hotspots overlap. */
        if(previous_x<center-radius || previous_x>center+radius)return i;
        if(i==prompt_id)retained=i;
        if(distance<best){best=distance;nearest=i;}
    }
    return retained!=255?retained:nearest;
}
static void command(const char *key,const char *name){
    char text[21];uint8_t i=0;
    while(*key && i<20)text[i++]=*key++;
    while(*name && i<20)text[i++]=*name++;
    text[i]=0;field_hint(FIELD_ACTION,text);
}
static void hud(uint8_t at,uint8_t redraw){
    if(field_pending)return;
    if(at==255)field_linger_hint();
    else if(redraw || at!=prompt_id){
        const MazeDoor *d=doors+at;
        if(d->kind==MZ_BLOCKED)field_hint(FIELD_CLUE,d->label);
        else command(d->kind==MZ_DROP?"d ":"u ",d->label);
    }
    prompt_id=at;
}
static void speak(uint8_t kind){
    switch(kind){
        case THOUGHT_GRAVE:field_prompt(FIELD_MAX,"HE'S STILL HERE.","I NEED A WAY OUT.");break;
        case THOUGHT_DANCE:field_prompt(FIELD_MAX,"THE SNOW BALL...","LUCAS WAS HERE.");break;
        case THOUGHT_JAM:field_prompt(FIELD_MAX,"I CAN SEE THE STARS.","BLEACHERS BLOCK IT.");break;
        default:field_prompt(FIELD_MAX,"NO HANDLE HERE.","A PUSH BAR INSIDE.");break;
    }
}
static void upload(uint8_t group,uint8_t plate){
    switch(group){
        case 0:maze_plate_0(plate);break;case 1:maze_plate_1(plate);break;
        case 2:maze_plate_2(plate);break;case 3:maze_plate_3(plate);break;
        case 4:maze_plate_4(plate);break;case 5:maze_plate_5(plate);break;
        case 6:maze_plate_6(plate);break;case 7:maze_plate_7(plate);break;
        case 8:maze_plate_8(plate);break;case 9:maze_plate_9(plate);break;
        case 10:maze_plate_10(plate);break;default:maze_plate_11(plate);break;
    }
}
static void save_room(void){
    if(!dev_mode && saves[active_slot].cleared==1)save_mind(mind_room,mind_x,mind_y);
}
static void enter(uint8_t room,uint8_t x,uint8_t fresh){
    static const uint16_t hud_ink[]={RGB(3,4,7),RGB(9,12,15),RGB(18,22,23),RGB(29,29,25)};
    const MazeRoom *r=rooms+room;
    mind_room=room;mind_x=x<r->left?r->left:x>r->right?r->right:x;
    mind_y=floor_at(r,(uint8_t)mind_x);room_view=camera_at(r,(uint8_t)mind_x);
    walk_phase=0;prompt_id=255;
    field_dismiss();
    if(fresh){
        tape_dim_display();SPRITES_8x8;
        mind_map_count=0;mind_mask=0;
        upload(r->group,r->plate);font_load();move_win(7,128);set_sprite_palette(0,8,pal);
        SCX_REG=room_view;hud(nearby(mind_x),1);SHOW_BKG;DISPLAY_ON;
        actor(0);
        /* Reveal the new map, scroll position and Max on the same field. */
        uint16_t dusk[28];
        for(uint8_t i=0;i<28;++i)dusk[i]=(maze_room_colors[i]&0x7bde)>>1;
        vsync();set_bkg_palette(0,7,dusk);SHOW_SPRITES;
        vsync();set_bkg_palette(0,7,maze_room_colors);set_bkg_palette(7,1,hud_ink);
    }else{hud(nearby(mind_x),1);actor(0);}
    save_room();last_keys=joypad();
}
static uint8_t pause_maze(void){
    field_card(FIELD_PAUSE,"s  RESUME","b  BACK TO TITLE");
    for(;;){
        vsync();uint8_t k=joypad(),edge=k&~last_keys;last_keys=k;
        if(edge&J_B){save_room();return 1;}
        if(edge&J_START){HIDE_WIN;hud(nearby(mind_x),1);return 0;}
    }
}
static uint8_t use_exit(uint8_t index,uint8_t edge){
    if(index==255)return 0;
    const MazeDoor *d=doors+index;
    if(!(edge&(d->kind==MZ_DROP?J_DOWN:J_UP)))return 0;
    if(d->kind==MZ_BLOCKED){
        grit(0x54,0x53);
        speak(mind_room==MAZE_LOBBY?THOUGHT_JAM:THOUGHT_LOCKER);return 1;
    }
    uint8_t same_hall=0;
    if(d->kind==MZ_DROP){
        uint8_t landing=mind_room==MAZE_RAFTERS?rooms[d->destination].floor:mind_y+9;
        same_hall=(mind_room==MAZE_RAFTERS);
        for(uint8_t speed=0;mind_y<landing;){
            if(speed<7)++speed;
            mind_y+=1+(speed>>1);if(mind_y>landing)mind_y=landing;
            actor(38);
        }
        mind_sound(5);
    }else{
        HIDE_WIN;
        for(uint8_t step=0;step<10;++step){
            if(mind_x<d->x)++mind_x;
            else if(mind_x>d->x)--mind_x;
            if((step&1)==0)--mind_y;
            actor(4+((step>>1)&7));
        }
    }
    if(!same_hall)field_fade();
    enter(d->destination,d->arrival,!same_hall);return 1;
}
void mind_play(uint8_t resume) BANKED {
    const SaveGame *s=saves+active_slot;
    chapter_state=9;silence();mind_flags=0;mind_face=0;mind_step=0;
    if(resume==2){mind_room=CONTACT;snowball_film(dev_mode?2:s->cleared>=2);return;}
    uint8_t room=resume?s->room:MAZE_GRAVE,x=resume?(uint8_t)s->x:24;
    if(room>=MAZE_ROOM_COUNT || room==CONTACT){room=MAZE_GRAVE;x=24;}
    if(resume)mind_flags=s->flags&(OUT_OF_TRANCE|REMEMBER_DANCE);
    enter(room,x,1);
    for(;;){
        uint8_t k=joypad(),e=k&~last_keys;last_keys=k;
        if(field_pending){
            if(e&J_A){field_dismiss();hud(nearby(mind_x),1);}
            mind_music();actor((++mind_step>>4)&3);continue;
        }
        if(e&(J_START|J_SELECT)){if(pause_maze())break;continue;}
        const MazeRoom *r=rooms+mind_room;
        if(use_exit(prompt_id,e))continue;
        uint8_t pose=(++mind_step>>4)&3;
        uint8_t previous_x=(uint8_t)mind_x;
        if(k&(J_RIGHT|J_LEFT)){
            mind_face=(k&J_LEFT)!=0;
            if(mind_face){if(mind_x>r->left)--mind_x;}
            else if(mind_x<r->right)++mind_x;
            if(mind_x!=previous_x){
                pose=4+((++walk_phase>>2)&7);mind_y=floor_at(r,(uint8_t)mind_x);
                room_view=camera_at(r,(uint8_t)mind_x);
            }
        }
        if(mind_room==MAZE_GRAVE && mind_x>=48 && !(mind_flags&OUT_OF_TRANCE)){
            mind_flags|=OUT_OF_TRANCE;speak(THOUGHT_GRAVE);
        }else if(mind_room==MAZE_LOBBY && mind_x>=98 && !(mind_flags&REMEMBER_DANCE)){
            mind_flags|=REMEMBER_DANCE;speak(THOUGHT_DANCE);
        }else if(mind_room==MAZE_DANCE && mind_x>=94){
            mind_face=0;actor(0);mind_flags|=FINISHED;save_room();mind_room=CONTACT;
            snowball_film(dev_mode?2:s->cleared>=2);break;
        }
        hud(nearby(previous_x),0);mind_music();actor(pose);
    }
    mind_face=0;silence();
}
