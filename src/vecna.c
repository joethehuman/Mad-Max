#pragma bank 107
#include "score.h"
#include "vecna.h"
#include "mind.h"
#include "campaign.h"
#include "journey_gfx.h"
#include "holly_puzzles.h"
#include "music.h"
#include "score_journey.inc"

uint8_t vecna_room, vecna_progress, vecna_stop, vecna_x, vecna_y, vecna_holly_x;
volatile uint8_t journey_ready;
uint8_t journey_crossing;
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
static void light_plate(uint8_t fade){
    switch(vecna_room){
    case JOURNEY_SHELTER:journey_light_0(fade);break;
    case JOURNEY_WOODS:journey_light_1(fade);break;
    case JOURNEY_CREEK:journey_light_2(fade);break;
    case JOURNEY_HOUSE:journey_light_3(fade);break;
    case JOURNEY_SHELF:journey_light_4(fade);break;
    case JOURNEY_BARRENS:journey_light_5(fade);break;
    case JOURNEY_CAVE:journey_light_6(fade);break;
    default:journey_light_7(fade);break;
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
        if(!(vecna_progress&J_SCOPE))return SHELF_NO_GLASS;
        return SCOPE_VIEW;
    case JOURNEY_BARRENS:if(at_door(201,219))return CAVE_DOOR;break;
    case JOURNEY_CAVE:
        if(vecna_progress&J_OPEN)return at_door(131,165)?SHAFT:NO_HINT;
        if(close_to(vecna_x,153,20))return ROCKS;
        break;
    }
    return NO_HINT;
}
static const uint8_t prompts[]={0,STRIP_UP_TALK_TO_HOLLY,0,STRIP_UP_WOODLAND_PATH,
    STRIP_UP_RIDGE_PATH,STRIP_UP_ENTER_HOUSE,STRIP_UP_OPEN_DRAWER,0,
    STRIP_UP_USE_TELESCOPE,0,STRIP_UP_ENTER_CAVE,STRIP_UP_INSPECT_STONES,STRIP_DOWN_CLIMB_DOWN};
static void hud(uint8_t request){
    if(field_pending)return;
    uint8_t h=hint();
    if(!prompts[h]){
        if(last_hint==SHELTER_DOOR || last_hint==PINE || last_hint==FRONT_DOOR ||
                last_hint==CAVE_DOOR || last_hint==SHAFT)field_dismiss();
        else field_linger_hint();
    }else if(request || h!=last_hint)field_hint(prompts[h]);
    last_hint=h;
}
/* Holly joins on the next downbeat. Crossing the creek and looking
   back from the ridge keep the walking phrase in time. */
static uint8_t trail_cue(void){
    if(!(vecna_progress&J_TALKED))return MUSIC_SHELTER;
    if(vecna_room==JOURNEY_CAVE && (vecna_progress&J_OPEN))return MUSIC_LADDER;
    if(vecna_progress&J_SIGHT)return MUSIC_LEDGE;
    if(vecna_progress&J_SCOPE)return MUSIC_LENS;
    if(vecna_room==JOURNEY_HOUSE)return MUSIC_HENRYS_HOUSE;
    return MUSIC_TWO_SHADOWS;
}
void journey_music(void) BANKED {
    music_request=trail_cue();
    music_tick();
}
static uint8_t at_opening;
static void frame(uint8_t moving){
    uint8_t pose;
    if(!at_opening)hud(0);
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
    DISABLE_OAM_DMA;partner();
    journey_draw_max(pose,vecna_x-scroll,vecna_y,scroll);
}
static void repaint(void){
    uint8_t walking=journey_ready && vecna_room!=JOURNEY_BOTTOM;
    journey_ready=0;
    tape_dim_display();
    if(walking)journey_music();
    field_dismiss();mind_map_count=0;mind_mask=0;SPRITES_8x8;
    current_view=scenery_view();
    journey_crossing=walking;
    load_plate();
    journey_crossing=0;
    if(walking)journey_music();
    font_load();vecna_load_holly();
    if(walking)music_tick();
    move_win(7,128);last_hint=NO_HINT;
    frame(0);
    if(walking)music_tick();
    if(at_opening)intro_stage(5);
    vsync();light_plate(0);SHOW_BKG;SHOW_SPRITES;
    last_keys=joypad();journey_ready=1;
    /* The threshold belongs to Lucas's cassette. */
    if(!walking && vecna_room!=JOURNEY_BOTTOM)music_start(trail_cue());
}
static void checkpoint(uint8_t port){
    vecna_stop=port;save_vecna(vecna_room,vecna_progress,port);
}
static const uint8_t feature_x[]={130,101,187,154,119,206,153,120};
static void enter(uint8_t room,uint8_t port){
    if(journey_ready){
        /* Use the outgoing plate's half-light inks. Reading an active LCD
           palette byte can return FF if mode 3 starts during the read.
           Commit the inks before a downbeat can use up VBlank. */
        vsync();light_plate(1);journey_music();
        vsync();journey_music();
    }
    vecna_room=room;vecna_y=floors[room];walk=idle_frame=0;
    vecna_x=port==JOURNEY_FEATURE?feature_x[room]:(port==JOURNEY_RIGHT?widths[room]-19:21);
    if(room==JOURNEY_SHELTER&&port==JOURNEY_LEFT)vecna_x=32;
    mind_face=port==JOURNEY_RIGHT;
    uint8_t holly=(room==JOURNEY_SHELTER && !(vecna_progress&J_TALKED))?56:
        (mind_face?vecna_x+14:vecna_x-15);
    place_partner(holly);repaint();checkpoint(port);
}
static void ascend(uint8_t room){
    HIDE_WIN;
    uint8_t target=feature_x[vecna_room];
    for(uint8_t step=0;step<12;++step){
        journey_music();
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
        field_strip(STRIP_SAY_CREEK);
        holly_wait(MORE_DIALOGUE);
        field_strip(STRIP_SAY_BOX);
        last_keys=holly_wait(LAST_PAGE);last_hint=NO_HINT;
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
            field_strip(STRIP_SAY_BLUR);
            last_keys=holly_wait(LAST_PAGE);last_hint=NO_HINT;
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
void vecna_prepare_threshold(void) BANKED {
    chapter_state=12;vecna_progress=J_TALKED|J_SCOPE|J_SIGHT|J_OPEN;
    vecna_room=JOURNEY_BOTTOM;vecna_x=121;vecna_y=120;mind_face=0;
    place_partner(100);
}
void vecna_draw_threshold(void) BANKED {repaint();}
/* Only the two actors are drawn during the descent. Restore OBJ rendering
   each VBlank, then let the cave floor occlude them below the shaft lip. */
static void shaft_vblank(void) NONBANKED { SHOW_SPRITES; }
static void shaft_lip(void) NONBANKED { HIDE_SPRITES; }

static void holly_step_to(uint8_t target){
    partner_left=vecna_holly_x>target;
    vecna_holly_x+=partner_left?-1:1;
    partner_pose=holly_walk_pose(walk);
}

/* Touch each rung as the weight shifts. Max's heavier steps give way
   to Holly's lighter ones. Let the wood ring as they leave the frame. */
static void rung(uint8_t depth,uint8_t holly){
    if((depth&7)!=2 || depth>=32)return;
    if(depth&8)grit(holly?0x36:0x44,0x11);
    else grit(holly?0x44:0x54,0x21);
    if(depth==2)round_note(holly?N_G4:N_C4,101,SOFT);
    if(depth==18)round_note(holly?N_Eb4:N_G3,128,SOFT);
}

static void descend(void){
    const uint8_t shaft=feature_x[JOURNEY_CAVE], floor=floors[JOURNEY_CAVE];
    const uint8_t old_stat=STAT_REG, old_lyc=LYC_REG, old_ie=IE_REG;
    uint8_t waiting=vecna_holly_x;
    if(close_to(waiting,shaft,22))
        waiting=vecna_holly_x>vecna_x?shaft+22:shaft-22;

    field_dismiss();
    while(vecna_x!=shaft || vecna_holly_x!=waiting){
        uint8_t pose=0;
        if(vecna_x!=shaft){
            mind_face=vecna_x>shaft;
            vecna_x+=mind_face?-1:1;
            pose=4+((walk>>2)&7);
        }
        if(vecna_holly_x!=waiting)holly_step_to(waiting);
        else {partner_pose=H_IDLE;partner_left=vecna_holly_x>shaft;}
        ++walk;
        scroll=camera_at(vecna_x);
        DISABLE_OAM_DMA;partner();journey_draw_max(pose,vecna_x-scroll,vecna_y,scroll);
    }
    partner_left=waiting>shaft;partner_pose=H_IDLE;
    __critical {
        LYC_REG=floor;STAT_REG=STATF_LYC;IF_REG&=~LCD_IFLAG;
        add_LCD(shaft_lip);add_VBL(shaft_vblank);IE_REG|=LCD_IFLAG;
    }
    for(uint8_t depth=0;depth<=36;++depth){
        rung(depth,0);vecna_y=floor+depth;
        DISABLE_OAM_DMA;partner();journey_draw_max((depth&8)?38:36,shaft-scroll,vecna_y,scroll);
        vsync();
    }
    DISABLE_OAM_DMA;
    for(uint8_t i=0;i<HOLLY_OAM;++i)hide_sprite(i);
    pluck(N_Eb4,0x25);
    while(vecna_holly_x!=shaft){
        DISABLE_OAM_DMA;holly_step_to(shaft);++walk;partner();commit_actor_frame(scroll);
    }
    for(uint8_t depth=0;depth<=32;++depth){
        rung(depth,1);partner_y=floor+depth;partner_pose=(depth&8)?H_CLIMB_ALT:H_CLIMB;
        DISABLE_OAM_DMA;partner();commit_actor_frame(scroll);vsync();
    }
    DISABLE_OAM_DMA;
    for(uint8_t i=HOLLY_OAM;i<40;++i)hide_sprite(i);
    commit_actor_frame(scroll);
    __critical {
        remove_LCD(shaft_lip);remove_VBL(shaft_vblank);
        IE_REG=old_ie;STAT_REG=old_stat;LYC_REG=old_lyc;
    }
    for(uint8_t i=0;i<10;++i)vsync();
    vecna_prepare_threshold();
}
uint8_t vecna_play(uint8_t resume) BANKED {
    chapter_state=12;silence();journey_ready=ridge_explained=0;
    const SaveGame *s=saves+active_slot;
    uint8_t room=resume?s->vecna_room:JOURNEY_SHELTER, port=resume?s->vecna_stop:JOURNEY_LEFT;
    vecna_progress=resume?s->vecna_progress:0;
    if(room>=JOURNEY_ROOMS || port>JOURNEY_FEATURE){room=JOURNEY_SHELTER;port=JOURNEY_LEFT;vecna_progress=0;}
    if(room==JOURNEY_BOTTOM){vecna_prepare_threshold();save_track_clear(VECNA_TRACK);return VECNA_THRESHOLD;}
    at_opening=room==JOURNEY_SHELTER && port==JOURNEY_LEFT && !vecna_progress;
    enter(room,port);
    if(at_opening){
        at_opening=0;
        if(!intro_wait()){journey_ready=0;return VECNA_TITLE;}
        hud(1);last_keys=joypad();
    }
    for(;;){
        if(field_pending){
            /* A held on arrival belongs to the preceding action. */
            last_keys=holly_wait(LAST_PAGE);continue;
        }
        uint8_t k=joypad(),e=k&~last_keys;last_keys=k;
        if(e&J_START){
            pause_sound(0);field_strip(STRIP_PAUSE_5);
            do{vsync();k=joypad();e=k&~last_keys;last_keys=k;}while(!(e&(J_START|J_B)));
            if(e&J_B){journey_ready=0;return VECNA_TITLE;}
            pause_sound(1);HIDE_WIN;last_hint=NO_HINT;continue;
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
