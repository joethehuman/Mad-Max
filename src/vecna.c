#pragma bank 107
#include "vecna.h"
#include "mind.h"
#include "campaign.h"
#include "journey_gfx.h"
#include "holly_puzzles.h"

uint8_t vecna_room, vecna_progress, vecna_stop, vecna_x, vecna_y, vecna_holly_x;
volatile uint8_t journey_ready;
static uint8_t partner_y, partner_pose, partner_left, last_keys, walk, scroll, current_view;
static uint8_t ridge_explained;
static uint8_t trail_x[19], trail_y[19], trail, idle_frame, last_hint;
static const uint8_t widths[]={160,240,240,208,240,240,208,160};
static const uint8_t floors[]={120,117,117,114,118,117,116,120};

static uint8_t close_to(uint8_t a,uint8_t b,uint8_t radius){
    return (a>b?a-b:b-a)<=radius;
}

void vecna_load_holly(void) BANKED {
    VBK_REG=1;
    set_sprite_data(0,holly_tile_count[0],holly_tiles);
    VBK_REG=0;
    set_sprite_palette(0,8,journey_obj_colors);
}

void stage_holly(int16_t x,uint8_t feet,uint8_t pose,uint8_t left) BANKED {
    uint8_t start=holly_offsets[pose], count=holly_offsets[pose+1]-start;
    const uint8_t *part=holly_parts+4u*start;
    uint8_t i=HOLLY_OAM;
    for (;count;--count,++i,part+=4) {
        int16_t px=x-4+(left?16-part[0]:part[0]);
        if(px<=0 || px>=168) hide_sprite(i);
        else move_sprite(i,(uint8_t)px,feet-15+part[1]);
        set_sprite_tile(i,part[2]);
        set_sprite_prop(i,part[3]|(left?S_FLIPX:0));
    }
    for (;i<40;++i) hide_sprite(i);
}

void journey_draw_max(uint8_t pose,uint8_t x,uint8_t y,uint8_t camera) BANKED {
    // The shared-palette copies follow the 50 original poses in the descriptor table.
    uint8_t index=pose<12?50+pose:(pose==38?67:62+pose-32);
    draw_max(index,x,y,camera);
    shown_pose=pose;
}

static void partner(void){
    stage_holly((int16_t)vecna_holly_x-scroll,partner_y,partner_pose,partner_left);
}
static void place_partner(uint8_t x){
    vecna_holly_x=x;partner_y=vecna_y;partner_left=mind_face;partner_pose=H_IDLE;trail=0;
    for(uint8_t i=0;i<sizeof(trail_x);++i){
        trail_x[i]=x+((int16_t)vecna_x-x)*i/(int16_t)sizeof(trail_x);
        trail_y[i]=vecna_y;
    }
}
/* Leave daylight between the two idle silhouettes at their closest approach. */
enum { SHELTER_TALK_SPACING=22 };
static uint8_t waiting_for_max(void){
    return vecna_room==JOURNEY_SHELTER && !(vecna_progress&J_TALKED);
}
static void follow(void){
    uint8_t next=trail_x[trail];
    if(next!=vecna_holly_x)partner_left=next<vecna_holly_x;
    vecna_holly_x=next;partner_y=trail_y[trail];partner_pose=holly_walk_pose(walk);
    trail_x[trail]=vecna_x;trail_y[trail]=vecna_y;
    if(++trail==sizeof(trail_x))trail=0;
}
static uint8_t camera_at(uint8_t x){
    uint8_t end=widths[vecna_room]-160;
    if(x<=80)return 0;
    return x-80>end?end:x-80;
}
static uint8_t shelf_view(uint8_t x){
    if(x<35)return 0;
    uint8_t stage=(x-35)/24;
    return stage>6?6:stage;
}
static uint8_t scenery_view(void){
    switch(vecna_room){
    case JOURNEY_SHELTER:return !!(vecna_progress&J_TALKED);
    case JOURNEY_HOUSE:return !!(vecna_progress&J_SCOPE);
    case JOURNEY_SHELF:return shelf_view(vecna_x);
    case JOURNEY_CAVE:return !!(vecna_progress&J_OPEN);
    default:return 0;
    }
}
static void load_plate(void){
    switch(vecna_room){
    case JOURNEY_SHELTER:journey_load_0(current_view);break;
    case JOURNEY_WOODS:journey_load_1(0);break;
    case JOURNEY_CREEK:journey_load_2(0);break;
    case JOURNEY_HOUSE:journey_load_3(current_view);break;
    case JOURNEY_SHELF:journey_load_4(current_view);break;
    case JOURNEY_BARRENS:journey_load_5(0);break;
    case JOURNEY_CAVE:journey_load_6(current_view);break;
    default:journey_load_7(0);break;
    }
}
static void light_plate(void){
    switch(vecna_room){
    case JOURNEY_SHELTER:journey_light_0();break;
    case JOURNEY_WOODS:journey_light_1();break;
    case JOURNEY_CREEK:journey_light_2();break;
    case JOURNEY_HOUSE:journey_light_3();break;
    case JOURNEY_SHELF:journey_light_4();break;
    case JOURNEY_BARRENS:journey_light_5();break;
    case JOURNEY_CAVE:journey_light_6();break;
    default:journey_light_7();break;
    }
}
enum { NO_HINT, HOLLY, WAIT_HOLLY, SHELTER_DOOR, PINE, FRONT_DOOR, DRAWER,
       SHELF_NO_GLASS, SCOPE_VIEW, TRAIL_AHEAD, CAVE_DOOR, ROCKS, SHAFT };
static uint8_t at_door(uint8_t left,uint8_t right){
    return door_frame_distance(vecna_x,left,right)<=DOOR_MARGIN;
}
static uint8_t hint(void){
    switch(vecna_room){
    case JOURNEY_SHELTER:
        if(!(vecna_progress&J_TALKED))return close_to(vecna_x,56,26)?HOLLY:WAIT_HOLLY;
        if(at_door(115,144))return SHELTER_DOOR;
        break;
    case JOURNEY_WOODS:if(at_door(95,130))return PINE;break;
    case JOURNEY_CREEK:if(at_door(176,200))return FRONT_DOOR;break;
    case JOURNEY_HOUSE:if(close_to(vecna_x,154,20))return (vecna_progress&J_SCOPE)?NO_HINT:DRAWER;break;
    case JOURNEY_SHELF:
        if(vecna_progress&J_SIGHT)return TRAIL_AHEAD;
        return (vecna_progress&J_SCOPE)?SCOPE_VIEW:SHELF_NO_GLASS;
    case JOURNEY_BARRENS:if(at_door(201,219))return CAVE_DOOR;break;
    case JOURNEY_CAVE:
        if(vecna_progress&J_OPEN)return at_door(131,165)?SHAFT:NO_HINT;
        if(close_to(vecna_x,153,20))return ROCKS;
        break;
    }
    return NO_HINT;
}
static const char *const prompts[]={"","u  TALK TO HOLLY","","u  WOODLAND PATH",
    "u  RIDGE PATH","u  ENTER HOUSE","u OPEN DRAWER","",
    "u USE TELESCOPE","","u  ENTER CAVE","u  INSPECT STONES","d CLIMB DOWN"};
static void hud(uint8_t request){
    if(field_pending)return;
    uint8_t h=hint();
    if(!*prompts[h]){
        if(last_hint==SHELTER_DOOR || last_hint==PINE || last_hint==FRONT_DOOR ||
                last_hint==CAVE_DOOR || last_hint==SHAFT)field_dismiss();
        else field_linger_hint();
    }else if(request || h!=last_hint)field_hint(FIELD_ACTION,prompts[h]);
    last_hint=h;
}
/* Holly's four-bar question leaves space around the walking and the objects.
   A low reply enters beyond the sighting shelf. The boards have their own
   close mechanical sounds and freeze the walking pulse. */
static uint8_t journey_beat, journey_wait;
static void journey_music(void){
    static const uint16_t notes[]={1627,0,0,1547,0,0,1714,0,1673,0,0,0,1547,0,0,0};
    if(journey_wait){--journey_wait;return;}
    journey_wait=vecna_room==JOURNEY_HOUSE?20:25;
    uint16_t f=notes[journey_beat];
    if(f){
        NR21_REG=0x80;NR22_REG=0x34;NR23_REG=f;NR24_REG=0x80|(f>>8);
    }
    if(vecna_progress&J_SIGHT && journey_beat==10){
        NR10_REG=0;NR11_REG=0x80;NR12_REG=0x25;NR13_REG=(uint8_t)1205;NR14_REG=0x84;
    }
    journey_beat=(journey_beat+1)&15;
}
static void frame(uint8_t moving){
    uint8_t pose;
    hud(0);
    scroll=camera_at(vecna_x);
    if(vecna_room==JOURNEY_SHELF && current_view!=shelf_view(vecna_x)){
        uint8_t next=shelf_view(vecna_x);
        journey_sky_shift(current_view,next,scroll);
        current_view=next;
    }
    if(waiting_for_max())partner_left=vecna_x<vecna_holly_x;
    if(moving){
        if(vecna_progress&J_TALKED)follow();
        pose=4+((walk++>>2)&7);
    }else{
        partner_pose=H_IDLE;
        pose=(idle_frame++>>4)&3;
    }
    DISABLE_OAM_DMA;partner();journey_draw_max(pose,vecna_x-scroll,vecna_y,scroll);
}
static void repaint(void){
    journey_ready=0;
    tape_dim_display();field_dismiss();mind_map_count=0;mind_mask=0;SPRITES_8x8;
    current_view=scenery_view();load_plate();
    font_load();vecna_load_holly();
    move_win(7,128);last_hint=NO_HINT;
    frame(0);vsync();light_plate();SHOW_BKG;SHOW_SPRITES;
    last_keys=joypad();journey_ready=1;
}
static void checkpoint(uint8_t port){
    vecna_stop=port;save_vecna(vecna_room,vecna_progress,port);
}
static const uint8_t feature_x[]={130,101,187,154,119,206,153,120};
static void enter(uint8_t room,uint8_t port){
    if(journey_ready)field_fade();
    vecna_room=room;vecna_y=floors[room];walk=idle_frame=0;
    vecna_x=port==JOURNEY_FEATURE?feature_x[room]:(port==JOURNEY_RIGHT?widths[room]-19:21);
    if(room==JOURNEY_SHELTER&&port==JOURNEY_LEFT)vecna_x=32;
    mind_face=port==JOURNEY_RIGHT;
    uint8_t holly=(room==JOURNEY_SHELTER && !(vecna_progress&J_TALKED))?56:
        (mind_face?vecna_x+14:vecna_x-15);
    place_partner(holly);repaint();checkpoint(port);
}
static void dialogue(uint8_t role,const char *first,const char *second){
    field_prompt(role,first,second);
    last_keys=field_wait();last_hint=NO_HINT;
}
static void ascend(uint8_t room){
    HIDE_WIN;
    uint8_t target=feature_x[vecna_room];
    for(uint8_t step=0;step<12;++step){
        if(vecna_x<target){++vecna_x;mind_face=0;}
        else if(vecna_x>target){--vecna_x;mind_face=1;}
        if(!(step&1))--vecna_y;
        scroll=camera_at(vecna_x);
        partner();journey_draw_max(4+(step>>1),vecna_x-scroll,vecna_y,scroll);
    }
    enter(room,JOURNEY_LEFT);
}
static void interact(void){
    switch(hint()){
    case HOLLY:
        mind_face=vecna_x>vecna_holly_x;
        frame(0);
        field_prompt(FIELD_HOLLY,"HENRY'S HOUSE IS","PAST THE CREEK.");
        field_acknowledge();
        dialogue(FIELD_HOLLY,"I FOUND A LOCKBOX","INSIDE HIS CLOCK.");
        vecna_progress|=J_TALKED;checkpoint(JOURNEY_LEFT);place_partner(vecna_holly_x);
        partner_left=!mind_face;repaint();break;
    case SHELTER_DOOR:ascend(JOURNEY_WOODS);break;
    case PINE:ascend(JOURNEY_SHELF);break;
    case FRONT_DOOR:ascend(JOURNEY_HOUSE);break;
    case DRAWER:
        journey_ready=0;
        if(holly_clock()){vecna_progress|=J_SCOPE;checkpoint(JOURNEY_FEATURE);}
        repaint();
        break;
    case SHELF_NO_GLASS:
        if(!ridge_explained){
            ridge_explained=1;
            dialogue(FIELD_MAX,"IT'S TOO BLURRY.","I NEED A TELESCOPE.");
        }
        break;
    case SCOPE_VIEW:
        journey_ready=0;
        if(holly_scope(shelf_view(vecna_x)==3)){vecna_progress|=J_SIGHT;checkpoint(JOURNEY_FEATURE);}
        repaint();
        break;
    case CAVE_DOOR:ascend(JOURNEY_CAVE);break;
    case ROCKS:
        journey_ready=0;
        if(holly_rocks()){vecna_progress|=J_OPEN;checkpoint(JOURNEY_FEATURE);}
        repaint();break;
    }
}
static uint8_t edge(uint8_t right){
    switch(vecna_room){
    case JOURNEY_WOODS:
        if(right)enter(JOURNEY_CREEK,JOURNEY_LEFT);else enter(JOURNEY_SHELTER,JOURNEY_FEATURE);
        return 1;
    case JOURNEY_CREEK:if(!right){enter(JOURNEY_WOODS,JOURNEY_RIGHT);return 1;}break;
    case JOURNEY_HOUSE:if(!right){enter(JOURNEY_CREEK,JOURNEY_FEATURE);return 1;}break;
    case JOURNEY_SHELF:
        if(!right){enter(JOURNEY_WOODS,JOURNEY_FEATURE);return 1;}
        if(vecna_progress&J_SIGHT){enter(JOURNEY_BARRENS,JOURNEY_LEFT);return 1;}
        break;
    case JOURNEY_BARRENS:if(!right){enter(JOURNEY_SHELF,JOURNEY_RIGHT);return 1;}break;
    case JOURNEY_CAVE:if(!right){enter(JOURNEY_BARRENS,JOURNEY_FEATURE);return 1;}break;
    }
    return 0;
}
static void bottom(void){
    vecna_room=JOURNEY_BOTTOM;vecna_x=121;vecna_y=120;mind_face=0;
    place_partner(100);repaint();
}
void vecna_draw_threshold(void) BANKED {chapter_state=12;vecna_progress=15;bottom();}
static void descend(void){
    vecna_x=153;scroll=camera_at(vecna_x);HIDE_WIN;mind_face=0;
    partner_pose=H_IDLE;
    for(uint8_t i=0;i<31;++i){
        if(i<=15)vecna_y=floors[JOURNEY_CAVE]+i;
        if(i>6){partner_pose=(i&4)?H_CLIMB_ALT:H_CLIMB;vecna_holly_x=137+(i-6)/2;partner_y=floors[JOURNEY_CAVE]+(i-6)/2;}
        DISABLE_OAM_DMA;partner();journey_draw_max((i&4)?38:36,vecna_x-scroll,vecna_y,scroll);
    }
    bottom();
}
uint8_t vecna_play(uint8_t resume) BANKED {
    chapter_state=12;silence();journey_beat=journey_wait=ridge_explained=0;
    const SaveGame *s=saves+active_slot;
    uint8_t room=resume?s->vecna_room:JOURNEY_SHELTER, port=resume?s->vecna_stop:JOURNEY_LEFT;
    vecna_progress=resume?s->vecna_progress:0;
    if(room>=JOURNEY_ROOMS || port>JOURNEY_FEATURE){room=JOURNEY_SHELTER;port=JOURNEY_LEFT;vecna_progress=0;}
    if(room==JOURNEY_BOTTOM){bottom();save_track_clear(VECNA_TRACK);return VECNA_THRESHOLD;}
    enter(room,port);
    for(;;){
        if(field_pending){
            /* A held on arrival belongs to the preceding action. */
            last_keys=field_wait();continue;
        }
        uint8_t k=joypad(),e=k&~last_keys;last_keys=k;
        if(e&J_START){
            field_card(FIELD_PAUSE,"s  RESUME","b  BACK TO TITLE");
            do{vsync();k=joypad();e=k&~last_keys;last_keys=k;}while(!(e&(J_START|J_B)));
            if(e&J_B){journey_ready=0;return VECNA_TITLE;}
            HIDE_WIN;last_hint=NO_HINT;continue;
        }
        if((e&J_DOWN)&&hint()==SHAFT){
            descend();save_track_clear(VECNA_TRACK);journey_ready=0;return VECNA_THRESHOLD;
        }
        if(e&J_SELECT){hud(1);continue;}
        if(e&J_UP){interact();continue;}
        uint8_t moving=0;
        if(k&(J_LEFT|J_RIGHT)){
            uint8_t right=!!(k&J_RIGHT);mind_face=!right;
            if((right&&vecna_x>=widths[vecna_room]-8)||(!right&&vecna_x<=8)){
                if(edge(right))continue;
            }else if(!waiting_for_max() || right!=(vecna_x<vecna_holly_x) ||
                     !close_to(vecna_x,vecna_holly_x,SHELTER_TALK_SPACING)){
                vecna_x+=right?1:-1;moving=1;
            }
        }
        journey_music();frame(moving);
    }
}
