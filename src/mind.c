#pragma bank 56
#include "score.h"
#include "music.h"
#include "mind_maze.h"
#include "campaign.h"
#include "story_film.h"
#include "skate.h"
#include "maze_layout.h"
#include "tape.h"

uint8_t mind_room,mind_face,mind_y,mind_step;
uint8_t maze_crossing;
uint16_t mind_flags,mind_x,mind_mask;
uint16_t maze_room_colors[28];
/* Session-only. Opposite faces of one door share a hinge. The journal
   continues to store exactly the room, landing and story flags it did before. */
uint8_t maze_ajar[MAZE_HINGES];
static uint8_t last_keys,walk_phase,room_view,prompt_id;
enum { OUT_OF_TRANCE=1, REMEMBER_DANCE=2, THOUGHT_GRAVE=1, THOUGHT_DANCE };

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
static uint8_t nearby(void){
    const MazeRoom *r=rooms+mind_room;
    uint8_t nearest=255,best=DOOR_MARGIN+1;
    for(uint8_t i=r->first_door;i<r->first_door+r->count;++i){
        uint8_t distance=door_frame_distance((uint8_t)mind_x,doors[i].left,doors[i].right);
        if(distance<best){best=distance;nearest=i;}
    }
    return nearest;
}
static void hud(uint8_t at,uint8_t redraw){
    if(field_pending || (!redraw && at==prompt_id))return;
    if(at==255)HIDE_WIN;
    else field_strip(doors[at].card);
    prompt_id=at;
}
static void speak(uint8_t kind){
    switch(kind){
        case THOUGHT_GRAVE:field_strip(STRIP_SAY_GRAVE);break;
        case THOUGHT_DANCE:field_strip(STRIP_SAY_DANCE);break;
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
/* Both fades use the authored room inks. Reading a live palette byte
   across the start of pixel transfer can return FF on CGB hardware. */
static void half_light(void){
    uint16_t dusk[28],actor_inks[32];
    for(uint8_t i=0;i<28;++i)dusk[i]=(maze_room_colors[i]&0x7bde)>>1;
    for(uint8_t i=0;i<32;++i)actor_inks[i]=(pal[i]&0x7bde)>>1;
    vsync();set_bkg_palette(0,7,dusk);set_sprite_palette(0,8,actor_inks);
}
static void enter(uint8_t room,uint8_t x,uint8_t fresh,uint8_t opening){
    const MazeRoom *r=rooms+room;
    mind_room=room;mind_x=x<r->left?r->left:x>r->right?r->right:x;
    /* Only the walkable span matters, including on the narrow balconies.
       Keep the walking direction in the interior, regardless of exits. */
    if(mind_x-r->left<=24)mind_face=0;
    else if(r->right-mind_x<=24)mind_face=1;
    mind_y=floor_at(r,(uint8_t)mind_x);room_view=camera_at(r,(uint8_t)mind_x);
    walk_phase=0;prompt_id=255;
    field_dismiss();
    if(fresh){
        tape_dim_display();SPRITES_8x8;
        mind_map_count=0;mind_mask=0;
        if(maze_crossing)mind_music();
        upload(r->group,r->plate);
        if(maze_crossing)music_tick();
        font_load();move_win(7,128);
        SCX_REG=room_view;
        if(opening)intro_stage(2);else hud(nearby(),1);
        SHOW_BKG;DISPLAY_ON;
        actor(0);
        if(maze_crossing)music_tick();
        /* Reveal the new map, scroll position and Max on the same field. */
        half_light();
        set_bkg_palette(7,1,tape_font_colors);
        SHOW_SPRITES;
        vsync();set_bkg_palette(0,7,maze_room_colors);set_sprite_palette(0,8,pal);
    }else{hud(nearby(),1);actor(0);}
    save_room();last_keys=joypad();
}
static uint8_t pause_maze(void){
    pause_sound(0);field_strip(STRIP_PAUSE_2);
    for(;;){
        vsync();uint8_t k=joypad(),edge=k&~last_keys;last_keys=k;
        if(edge&J_B){save_room();return 1;}
        if(edge&J_START){pause_sound(1);HIDE_WIN;hud(nearby(),1);return 0;}
    }
}
static uint8_t use_exit(uint8_t index,uint8_t edge){
    if(index==255)return 0;
    const MazeDoor *d=doors+index;
    if(!(edge&(d->kind==MZ_DROP?J_DOWN:J_UP)))return 0;
    if(d->kind==MZ_BLOCKED){
        hold_noise=9;grit(0x54,0x53);
        return 1;
    }
    if(d->hinge)maze_ajar[d->hinge]=1;
    uint8_t same_hall=0;
    if(d->kind==MZ_DROP){
        uint8_t landing=mind_room==MAZE_RAFTERS?rooms[d->destination].floor:mind_y+9;
        same_hall=(mind_room==MAZE_RAFTERS);
        /* On the shared clock plate, step over the gap before dropping.
           A press on the edge of the prompt must not teleport Max sideways. */
        if(same_hall){
            mind_face=mind_x>d->x;
            while(mind_x!=d->x){
                mind_x+=mind_face?-1:1;
                music_tick();actor(4+((++walk_phase>>2)&7));
            }
        }
        for(uint8_t speed=0;mind_y<landing;){
            if(speed<7)++speed;
            mind_y+=1+(speed>>1);if(mind_y>landing)mind_y=landing;
            music_tick();actor(38);
        }
        mind_sound(5);
    }else{
        HIDE_WIN;
        for(uint8_t step=0;step<10;++step){
            if(mind_x<d->x)++mind_x;
            else if(mind_x>d->x)--mind_x;
            if((step&1)==0)--mind_y;
            music_tick();actor(4+((step>>1)&7));
        }
    }
    music_tick();
    if(!same_hall)half_light();
    maze_crossing=1;
    enter(d->destination,d->arrival,!same_hall,0);
    maze_crossing=0;
    return 1;
}
void mind_play(uint8_t resume) BANKED {
    const SaveGame *s=saves+active_slot;
    uint8_t film=dev_mode || s->cleared>=2?STORY_SNOW_REPLAY:STORY_SNOW_BALL;
    uint8_t fresh=chapter_state!=END;
    if(fresh)silence();
    chapter_state=9;mind_flags=0;mind_face=0;mind_step=0;
    if(resume==2){mind_room=CONTACT;story_play(film,0,0);return;}
    uint8_t room=resume?s->room:MAZE_GRAVE,x=resume?(uint8_t)s->x:24;
    if(room>=MAZE_ROOM_COUNT || room==CONTACT){room=MAZE_GRAVE;x=24;}
    if(resume)mind_flags=s->flags&(OUT_OF_TRANCE|REMEMBER_DANCE);
    for(uint8_t i=0;i<MAZE_HINGES;++i)maze_ajar[i]=0;
    uint8_t opening=room==MAZE_GRAVE && !mind_flags && x<=28;
    enter(room,x,1,opening);
    if(fresh)mind_score_start();
    if(opening){
        if(!intro_wait()){silence();return;}
        last_keys=joypad();
    }
    for(;;){
        uint8_t k=joypad(),e=k&~last_keys;last_keys=k;
        if(field_pending){
            if(e&J_A){field_dismiss();hud(nearby(),1);}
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
        }else if(mind_room==MAZE_LOBBY && mind_x>=58 && !(mind_flags&REMEMBER_DANCE)){
            mind_flags|=REMEMBER_DANCE;speak(THOUGHT_DANCE);
        }else if(mind_room==MAZE_DANCE && mind_x>=94){
            /* Carry the last stride into the cut without flashing idle. */
            mind_face=0;actor(pose);mind_flags|=FINISHED;save_room();mind_room=CONTACT;
            story_play(film,0,0);break;
        }
        hud(nearby(),0);mind_music();actor(pose);
    }
    mind_face=0;silence();
}
