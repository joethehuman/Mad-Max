#pragma bank 107
#include "vecna.h"
#include "campaign.h"
#include "mind.h"
#include "tape.h"
#include <string.h>

enum { SPYGLASS=VECNA_ROOM_COUNT, DOOR_VIEW, WHEEL_VIEW, RIM_VIEW };
enum { FOOT=120, WHEEL_MATCH=2, SHAFT_THRESHOLD=122 };

uint8_t vecna_room, vecna_progress, vecna_stop, vecna_x, vecna_y, vecna_holly_x;
uint8_t vecna_view, vecna_cel, vecna_feedback;
static uint8_t walk, holly_y, holly_pose, holly_left, hint_level;
static uint8_t view_spot, locked, paused, last_keys, dark_entry;
static const char *message_top, *message_bottom, *paused_top, *paused_bottom;
static uint8_t optional_speech, spoken_at;
static uint16_t vecna_destination_inks[32];
extern const uint8_t *const vecna_live_maps[];
extern const uint8_t vecna_live_banks[];
void vecna_copy_live(uint8_t,uint8_t,uint16_t,const uint8_t *,uint8_t);
void vecna_read_inks(uint8_t,const uint16_t *,uint16_t *);

void vecna_load_plate(const MemoryPlate *plate, uint8_t cel, uint8_t dark);
void vecna_swap_plate(const MemoryPlate *plate, uint8_t from, uint8_t to);

static const uint8_t spawns[VECNA_ROOM_COUNT]={32,19,22,21,76,41};
static const char *const room_names[VECNA_ROOM_COUNT]={
    "THE CAVE", "HAWKINS HIGH / 1959", "THE PLAYGROUND",
    "CAVE OVERLOOKS", "THE SHAFT", "BOTTOM OF THE SHAFT"
};

static uint8_t near(uint8_t point,uint8_t radius) {
    return vecna_x+radius >= point && vecna_x <= point+radius;
}

static uint8_t floor_at(uint8_t x) {
    if (vecna_room!=VECNA_RIM || x<=42) return FOOT;
    if (x<50) return FOOT-(x-42);
    if (x<=105) return 112;
    if (x<116) return 112-((x-105)*3>>1);
    return 96;
}

static void say(const char *top, const char *bottom) {
    if (top==message_top && bottom==message_bottom) return;
    message_top=top; message_bottom=bottom;
    line(0,top); line(1,bottom);
}

static void feedback(uint8_t frames, const char *top, const char *bottom) {
    vecna_feedback=frames;optional_speech=0;
    say(top,bottom);
}

/* These transfers are driven by actual bytes, not per-room delays.
   Bank 107 owns scheduling; the small fixed-bank leaves are the only
   code which executes while a source bank is selected. */
static void stage_live_plate(uint8_t id,uint8_t cel) {
    const MemoryPlate *p=&vecna_plates[id];
    const uint8_t *tiles=p->patterns;
    uint16_t remaining=p->count;
    for(uint8_t block=0;remaining;++block) {
        uint8_t n=remaining>128?128:remaining;
        vecna_copy_live(p->bank,block>>1,block&1?0x8800:0x9000,tiles,n);
        tiles+=(uint16_t)n<<4; remaining-=n;
    }
    vecna_read_inks(p->bank,p->palettes,vecna_destination_inks);
    const uint8_t *native=vecna_live_maps[id]+((uint16_t)cel<<10);
    uint8_t map_bank=vecna_live_banks[id];
    vecna_copy_live(map_bank,0,0x9800,native,32);
    vecna_copy_live(map_bank,1,0x9800,native+512,32);
}

static void open_plate(uint8_t plate, uint8_t cel) {
    /* Present black rather than disconnecting the LCD. Pattern/map writes and
       the first line of dialogue must never become visible in isolation. */
    static const uint16_t black[32]={0};
    uint8_t cold=dark_entry;
    if (LY_REG<144 || LY_REG>148) vsync();
    HIDE_SPRITES; HIDE_WIN; set_bkg_palette(0,8,black);
    blanks(); flags();
    SPRITES_8x8;
    mind_map_count=0; mind_mask=0;
    stage_live_plate(plate,cel);
    /* In Chapter 5 the font/window and Holly patterns are never overwritten
       by a memory plate. Other chapters may have repurposed their slots. */
    if (cold) { font_load(); vecna_load_holly(); }
    dark_entry=0;
    message_top=message_bottom=0;
    vecna_cel=cel;
    move_win(7,128); SHOW_WIN; SHOW_BKG;
}

/* Called at VBlank, after the first complete HUD (and OAM for a room)
   is staged. The input which launched the transfer stays spent; normal
   controls resume from the physical pad after one complete visible field. */
static void reveal(uint8_t actors) {
    set_bkg_palette(0,8,vecna_destination_inks);
    if (actors) SHOW_SPRITES;
    /* One completed destination field. Keep the initiating command spent;
       the ordinary poll after this field reads the actual pad, not a button
       pressed and released during the transfer. This also lets the player
       see STAND BACK before the shaft motion begins. */
    vsync();
    /* Give world-changing commands a fresh edge on this displayed
       destination. B is safe Back in a scope, but in a room it can
       command Holly and checkpoint a puzzle flag. L/R are physical
       travel in a room; only in the spyglass do they select a tooth. */
    uint8_t edge_mask=J_A|J_UP|J_START;
    if (!vecna_view) edge_mask|=J_B;
    else if (vecna_view==SPYGLASS) edge_mask|=J_LEFT|J_RIGHT;
    last_keys=(last_keys&~edge_mask)|(joypad()&edge_mask);
}

static void swap(uint8_t plate, uint8_t cel) {
    if (cel==vecna_cel) return;
    vecna_swap_plate(&vecna_plates[plate],vecna_cel,cel);
    vecna_cel=cel;
}

static uint8_t overlook(void) {
    if (near(29,9)) return 1;
    if (near(77,10)) return 2;
    if (near(130,10)) return 3;
    return 0;
}

static uint8_t at_holly(void) {
    return near(vecna_holly_x,26);
}

/* Only actual, usable fixtures can interrupt a revisitable line of speech.
   Room-local IDs distinguish two lookouts or views without duplicating text. */
static uint8_t actionable(void) {
    switch(vecna_room){
    case VECNA_CAVE:
        if(near(75,11))return 1;
        return (vecna_progress&VECNA_CAVE_OPEN) && near(133,12)?2:0;
    case VECNA_SCHOOL:
        if(vecna_x<12)return 1;
        if(near(19,8))return 2;
        if(near(99,11))return 3;
        return (vecna_progress&VECNA_SCHOOL_OPEN) && near(138,11)?4:0;
    case VECNA_PLAYGROUND:
        if(vecna_x<12)return 1;
        if(near(77,13))return 2;
        return near(131,12)?3:0;
    case VECNA_RIM:
        if(vecna_x<12)return 1;
        if((vecna_progress&VECNA_SHAFT_OPEN) && near(99,11))return 2;
        return overlook()?overlook()+2:0;
    case VECNA_MINE:
        return vecna_x<27?1:0;
    default:return 0;
    }
}

static void instructions(void) {
    if (vecna_feedback) return;
    if (vecna_view) {
        if (vecna_view==SPYGLASS)
            say("VECNA WAS HENRY.","L/R AIM  A OK B BACK");
        else say("A CHECK      B BACK","SOLID EDGE IS REAL");
        return;
    }
    const char *action=at_holly()?"B  TALK TO HOLLY":"LEFT / RIGHT  WALK";
    if (vecna_room==VECNA_CAVE) {
        if (near(75,11)) action="A  HENRY'S SPYGLASS";
        else if (near(133,12) && (vecna_progress&VECNA_CAVE_OPEN)) action="A  ENTER MEMORY";
    } else if (vecna_room==VECNA_SCHOOL) {
        if (vecna_x<12) action="A  BACK TO CAVE";
        else if (near(19,8)) action="A  CLASSROOM VIEW";
        else if (near(99,11)) action="A  HALLWAY VIEW";
        else if (near(138,11) && (vecna_progress&VECNA_SCHOOL_OPEN)) action="A  THROUGH THE WALL";
        else if (at_holly() && !(vecna_progress&VECNA_DOOR_HELD)) action="B  ASK HOLLY";
    } else if (vecna_room==VECNA_PLAYGROUND) {
        if (vecna_x<12) action="A  BACK TO SCHOOL";
        else if (near(77,13)) action=(vecna_progress&VECNA_WHEEL_OPEN)?"A  ENTER THE CENTER":"A  TURN THE WHEEL";
        else if (near(131,12)) action="A  CHECK THE VIEW";
        else if (at_holly() && !(vecna_progress&VECNA_WHEEL_HELD)) action="B  ASK HOLLY";
    } else if (vecna_room==VECNA_RIM) {
        if (vecna_x<12) action="A  TO PLAYGROUND";
        else if (near(99,11) && (vecna_progress&VECNA_SHAFT_OPEN)) action="A  DOWN THE SHAFT";
        else if (overlook()) action="A  LOOK FROM HERE";
    } else if (vecna_room==VECNA_LADDER) {
        action=vecna_y==28?"A BACK / DOWN CLIMB":"UP / DOWN  CLIMB";
    } else if (near(130,18)) action="THE RAILS STOP HERE";
    else if (vecna_x<27) action="A  BACK TO LADDER";
    /* The name belongs to the present lookout, not a pop-up over a later resume. */
    const char *place=room_names[vecna_room];
    if(vecna_room==VECNA_CAVE && near(75,11))place="VECNA WAS HENRY.";
    if(vecna_room==VECNA_CAVE && near(133,12) && (vecna_progress&VECNA_CAVE_OPEN))place="HENRY'S MEMORY";
    say(place,action);
}

/* The authored companion tile sheet is co-banked with this cold loader.
   Leave the hot gait selector and cross-bank memory-plate reads in ROM0. */
void vecna_load_holly(void) BANKED {
    set_sprite_data(HOLLY_TILE,HOLLY_TILES,holly_tiles);
    memcpy(holly_props,holly_attrs,HOLLY_TILES);
}

static void pose_holly(void) {
    uint8_t entry=HOLLY_OAM;
    uint8_t tile=holly_pose*HOLLY_PARTS;
    uint8_t facing=holly_left?S_FLIPX:0;
    for (uint8_t row=0;row<3;++row) {
        for (uint8_t col=0;col<2;++col,++entry,++tile) {
            move_sprite(entry,vecna_holly_x+8+(holly_left?1-col:col)*8-8,holly_y-8+row*8);
            set_sprite_tile(entry,HOLLY_TILE+tile);
            set_sprite_prop(entry,holly_props[tile]|facing);
        }
    }
}

static void partner_goal(void) {
    uint8_t goal=56;
    holly_pose=H_IDLE; holly_left=0;
    switch (vecna_room) {
    case VECNA_SCHOOL:
        goal=59;
        if (vecna_progress&VECNA_DOOR_HELD) goal=32;
        if ((vecna_progress&VECNA_DOOR_HELD) && vecna_holly_x==goal) holly_pose=H_DOOR;
        break;
    case VECNA_PLAYGROUND:
        goal=(vecna_progress&VECNA_WHEEL_HELD)?45:32;
        if ((vecna_progress&VECNA_WHEEL_HELD) && vecna_holly_x==goal) holly_pose=H_BRAKE;
        break;
    case VECNA_RIM:
        goal=54;
        if (vecna_progress&VECNA_SHAFT_OPEN) goal=109;
        break;
    case VECNA_LADDER:
        vecna_holly_x=83; holly_y=vecna_y>52?vecna_y-24:28;
        holly_pose=(holly_y&4u)?H_CLIMB_ALT:H_CLIMB;
        return;
    case VECNA_MINE:
        goal=vecna_x>43?vecna_x-22:24;
        break;
    }
    if (vecna_holly_x != goal) {
        if (vecna_holly_x>goal) { --vecna_holly_x; holly_left=1; }
        else ++vecna_holly_x;
        holly_pose=holly_walk_pose(holly_left?255-vecna_holly_x:vecna_holly_x);
    }
    holly_y=floor_at(vecna_holly_x);
}

static void render(uint8_t pose) {
    instructions();
    DISABLE_OAM_DMA;
    pose_holly();
    if (vecna_room==VECNA_LADDER) {
        // The shaft rail is on Max's right in both directions. Use her
        // authored hang/pull cels, keyed to rung distance, not to time.
        uint8_t face = mind_face;
        mind_face = 0;
        draw_max((vecna_y & 4u) ? 38 : 36,vecna_x,vecna_y,0);
        mind_face = face;
    } else draw_max(pose,vecna_x,vecna_y,0);
}

static uint8_t room_cel(void) {
    switch (vecna_room) {
    case VECNA_CAVE: return !!(vecna_progress&VECNA_CAVE_OPEN);
    case VECNA_SCHOOL:
        if (vecna_progress&VECNA_SCHOOL_OPEN) return 2;
        return !!(vecna_progress&VECNA_DOOR_HELD);
    case VECNA_PLAYGROUND: return (vecna_progress&VECNA_WHEEL_OPEN)?4:vecna_stop;
    case VECNA_RIM: return (vecna_progress&VECNA_SHAFT_OPEN)?3:0;
    default: return 0;
    }
}

static void show_room(void) {
    vecna_view=0; vecna_feedback=0;
    open_plate(vecna_room,room_cel());
    set_sprite_palette(0,8,pal);

}

/* With the incoming CAVE plate all BG patterns are in VRAM bank 0.
   Stage its font (bank 1), two actors, and window while still dimmed;
   reveal all three layers at the plate loader's final VBlank. */
static void match_cave_entry(void) {
    tape_dim_display(); SPRITES_8x8;
    mind_map_count=0; mind_mask=0; vecna_view=vecna_feedback=vecna_cel=0;
    message_top=message_bottom=0;
    move_win(7,128);
    set_sprite_palette(0,8,pal);
    partner_goal(); render(0);
    vecna_load_plate(&vecna_plates[VECNA_CAVE],0,1);
    SHOW_BKG; SHOW_WIN; SHOW_SPRITES;
    /* The old loader exposed its font, then stale OAM, during these
       three LCD intervals. Display the finished room in those same slots. */
    vsync(); vsync(); vsync();
    dark_entry=0;
}

static void checkpoint(void) {
    save_vecna(vecna_room,vecna_progress,vecna_stop);
}

static void enter(uint8_t room, uint8_t x) {
    uint8_t previous=vecna_room;
    vecna_room=room; vecna_x=x; vecna_y=room==VECNA_LADDER?(previous==VECNA_MINE?116:28):floor_at(x);
    mind_face=previous>room;
    hint_level=walk=0;
    switch (room) {
    case VECNA_CAVE: vecna_holly_x=56; break;
    case VECNA_SCHOOL: vecna_holly_x=(vecna_progress&VECNA_DOOR_HELD)?32:59; break;
    case VECNA_PLAYGROUND: vecna_holly_x=(vecna_progress&VECNA_WHEEL_HELD)?45:32; break;
    case VECNA_RIM: vecna_holly_x=(vecna_progress&VECNA_SHAFT_OPEN)?109:54; break;
    case VECNA_LADDER: vecna_holly_x=83; break;
    default: vecna_holly_x=24; break;
    }
    checkpoint();
    if (dark_entry==2) match_cave_entry();
    else {
        show_room(); partner_goal();
        /* render chooses the approved rail-side pull/hang pose,
           even on the very first fully presented ladder image. */
        render(0); reveal(1);
    }
}

static void hint(void) {
    if (!at_holly() || vecna_room==VECNA_LADDER) return;
    if (vecna_room==VECNA_SCHOOL && !(vecna_progress&VECNA_DOOR_HELD)) {
        vecna_progress|=VECNA_DOOR_HELD;
        swap(VECNA_SCHOOL,room_cel());
        checkpoint();
        feedback(135,"I'LL HOLD THE DOOR.","LOOK AT THAT LINTEL.");
        return;
    }
    if (vecna_room==VECNA_PLAYGROUND && !(vecna_progress&VECNA_WHEEL_HELD)) {
        vecna_progress|=VECNA_WHEEL_HELD;
        checkpoint();
        feedback(135,"IT HAS FOUR STOPS.","I'LL HOLD THE BRAKE.");
        return;
    }
    static const char *const hints[VECNA_ROOM_COUNT][4]={
        {"HOLLY: LET'S GET OUT","SEE THAT ROCK TOOTH?","HENRY'S SPYGLASS","HAS THAT SAME TOOTH."},
        {"THE LINTEL IS CUT","LIKE OUR DOORFRAME.","TRY THE CLASSROOM.","I'LL KEEP HOLDING."},
        {"SEE THE STEPS IN","THE TOP OF THE GATE?","TURN IT ONE STOP.","LOOK FROM THE SWING."},
        {"SAME TOOTH AS","THE STONE INSIDE.","FIND A LEDGE THAT","SHOWS BOTH SIDES."},
        {"","","",""},
        {"THE TRACK STOPS.","THERE'S A WALL HERE.","CHECK THE BOULDERS.","I'LL WAIT HERE."},
    };
    uint8_t offset=hint_level?2:0;
    feedback(155,hints[vecna_room][offset],hints[vecna_room][offset+1]);
    hint_level^=1;
    optional_speech=1;spoken_at=actionable();
}

static void look(uint8_t plate, uint8_t cel) {
    vecna_view=plate;
    view_spot=cel;
    vecna_feedback=locked=0;
    open_plate(plate,cel);
    instructions();
    vsync();
    reveal(0);
}

static void leave_view(void) {
    show_room();
    render(0); reveal(1);
}

static void open_shaft(void) {
    vecna_view=0;
    open_plate(VECNA_RIM,0);

    feedback(30,"THE GROUND MOVES","STAND BACK");
    for (uint8_t frame=0;frame<27;++frame) {
        if (frame==4 || frame==11 || frame==20) {
            swap(VECNA_RIM,frame==4?1:frame==11?2:3);
            grit(0x46,0x83);
        }
        SCY_REG=(frame&2) && frame<20;
        render(0);
        if (!frame) reveal(1);
    }
    SCY_REG=0;
    vecna_feedback=0;
    feedback(120,"THE MINE SHAFT","A WAY THROUGH.");
    chime(7);
}

static void confirm_view(uint8_t flag, uint8_t cel) {
    if (vecna_progress&flag) { leave_view(); return; }
    swap(vecna_view,cel);
    vecna_progress|=flag;
    checkpoint();
    chime(7);
    locked=40;
    feedback(40,"THE EDGES MATCH",vecna_view==SPYGLASS?"HENRY'S MEMORY OPENS":" ");
}

static void check_view(void) {
    switch (vecna_view) {
    case SPYGLASS:
        if (vecna_cel>=3 && vecna_cel<=5) confirm_view(VECNA_CAVE_OPEN,4);
        else feedback(135,"THE TOOTH IS APART",vecna_cel<3?"AIM A LITTLE RIGHT":"AIM A LITTLE LEFT");
        break;
    case DOOR_VIEW:
        if (!view_spot) feedback(135,"THE LINTEL IS LEFT","TRY ACROSS THE HALL");
        else if (!(vecna_progress&VECNA_DOOR_HELD))
            feedback(135,"THE DOOR SWINGS","B  ASK HOLLY FIRST");
        else confirm_view(VECNA_SCHOOL_OPEN,2);
        break;
    case WHEEL_VIEW:
        if (vecna_stop==WHEEL_MATCH) confirm_view(VECNA_WHEEL_OPEN,4);
        else feedback(135,vecna_stop<WHEEL_MATCH?"RAIL LEFT OF GATE":"RAIL RIGHT OF GATE",
                      vecna_stop<WHEEL_MATCH?"TURN THE WHEEL":"NEXT STOP WRAPS");
        break;
    case RIM_VIEW:
        if (view_spot==1) confirm_view(VECNA_SHAFT_OPEN,3);
        else if (!view_spot) feedback(135,"THE TOOTH SITS LOW","TRY HIGHER GROUND");
        else feedback(135,"SHOULDER OUT OF VIEW","TRY THE LOWER SHELF");
        break;
    }
}

static void use_view(uint8_t hit) {
    if (locked) {
        if (--locked==0) {
            if (vecna_view==RIM_VIEW) open_shaft();
            else leave_view();
        }
        return;
    }
    if (hit&J_B) { leave_view(); return; }
    if (vecna_view==SPYGLASS) {
        uint8_t cel=vecna_cel;
        if ((hit&J_LEFT) && cel) --cel;
        if ((hit&J_RIGHT) && cel<7) ++cel;
        if (cel!=vecna_cel) {
            vecna_feedback=0;
            swap(SPYGLASS,cel);
            instructions();
        }
    }
    if (hit&(J_A|J_UP)) check_view();
}

static void turn_wheel(void) {
    if (!(vecna_progress&VECNA_WHEEL_HELD)) {
        feedback(145,"IT ROLLS BACK","ASK HOLLY TO HOLD IT");
        return;
    }
    // The brake releases for one detent. Holly braces again at the new stop.
    holly_pose=H_IDLE;
    render(34);
    vecna_stop=(vecna_stop+1)&3;
    swap(VECNA_PLAYGROUND,vecna_stop);
    checkpoint();
    grit(0x43,0x72);
    feedback(95,"THE BRAKE CATCHES","CHECK THE VIEW");
}

static uint8_t interact(void) {
    switch (vecna_room) {
    case VECNA_CAVE:
        if (near(75,11)) look(SPYGLASS,(vecna_progress&VECNA_CAVE_OPEN)?4:0);
        else if (near(133,12) && (vecna_progress&VECNA_CAVE_OPEN)) enter(VECNA_SCHOOL,21);
        break;
    case VECNA_SCHOOL:
        if (vecna_x<12) enter(VECNA_CAVE,128);
        else if (near(19,8)) look(DOOR_VIEW,1);
        else if (near(99,11)) look(DOOR_VIEW,0);
        else if (near(138,11) && (vecna_progress&VECNA_SCHOOL_OPEN)) enter(VECNA_PLAYGROUND,24);
        break;
    case VECNA_PLAYGROUND:
        if (vecna_x<12) enter(VECNA_SCHOOL,138);
        else if (near(77,13)) {
            if (vecna_progress&VECNA_WHEEL_OPEN) enter(VECNA_RIM,22);
            else turn_wheel();
        } else if (near(131,12)) look(WHEEL_VIEW,vecna_stop);
        break;
    case VECNA_RIM:
        if (vecna_x<12) enter(VECNA_PLAYGROUND,77);
        else if (near(99,11) && (vecna_progress&VECNA_SHAFT_OPEN)) enter(VECNA_LADDER,76);
        else if (overlook()) look(RIM_VIEW,overlook()-1);
        break;
    case VECNA_LADDER:
        if (vecna_y==28) enter(VECNA_RIM,99);
        break;
    case VECNA_MINE:
        if (vecna_x<27) enter(VECNA_LADDER,76);
        else if (near(130,11)) return 1;
        break;
    }
    return 0;
}

static void stage_threshold(void) {
    vecna_x=SHAFT_THRESHOLD; vecna_y=FOOT;
    vecna_holly_x=100; holly_y=FOOT; holly_pose=H_IDLE; holly_left=0;
    mind_face=0;
    render(32);
}

void vecna_draw_threshold(void) BANKED {
    chapter_state=12;
    vecna_room=VECNA_MINE; dark_entry=1;
    show_room();
    stage_threshold(); reveal(1);
}

static uint8_t leave_shaft(void) {
    save_track_clear(VECNA_TRACK);
    stage_threshold();
    return VECNA_THRESHOLD;
}

uint8_t vecna_play(uint8_t resume) BANKED {
    dark_entry=chapter_state==11 ? 2 : 1;
    chapter_state=12; silence();
    const SaveGame *saved=&saves[active_slot];
    uint8_t room=resume?saved->vecna_room:VECNA_CAVE;
    vecna_progress=resume?saved->vecna_progress:0;
    vecna_stop=resume?saved->vecna_stop:0;
    vecna_room=room;
    paused=locked=0;
    enter(room,spawns[room]);
    last_keys=joypad();
    for (;;) {
        uint8_t keys=joypad(),hit=keys&~last_keys;
        last_keys=keys;
        if (paused) {
            if (hit&J_START) {
                paused=0;
                if(vecna_feedback) say(paused_top,paused_bottom);
                else instructions();
            }
            else if (hit&J_B) return VECNA_TITLE;
            vsync();
            continue;
        }
        if (hit&J_START) {
            paused=1;
            paused_top=message_top;paused_bottom=message_bottom;
            say("START  RESUME",!dev_mode && active_slot<SAVE_SLOTS && saves[active_slot].cleared==VECNA_TRACK-1
                ?"B TITLE / KEEP SAVE":"B BACK TO TITLE");
            vsync();
            continue;
        }
        if (vecna_feedback && !--vecna_feedback) instructions();
        if (vecna_view) { use_view(hit); vsync(); continue; }
        if ((hit&J_B) && at_holly()) hint();
        if (hit&(J_A|(vecna_room==VECNA_LADDER?0:J_UP))) {
            uint8_t room_from=vecna_room;
            if (interact()) return leave_shaft();
            if (vecna_view || room_from!=vecna_room) continue;
        }
        if (vecna_room==VECNA_LADDER) {
            if (keys&J_DOWN) ++vecna_y;
            else if ((keys&J_UP) && vecna_y>28) --vecna_y;
            if (vecna_y>=120) { enter(VECNA_MINE,41); continue; }
            partner_goal();
            render(0);
            continue;
        }
        uint8_t moving=0;
        if ((keys&J_LEFT) && vecna_x>8) { --vecna_x; mind_face=1; moving=1; }
        else if ((keys&J_RIGHT) && vecna_x<151) { ++vecna_x; mind_face=0; moving=1; }
        if (vecna_room == VECNA_MINE && vecna_x >= SHAFT_THRESHOLD)
            return leave_shaft();
        vecna_y=floor_at(vecna_x);
        partner_goal();
        if (moving) {
            ++walk;
            if(vecna_feedback && optional_speech) {
                uint8_t fixture=actionable();
                if(fixture && fixture!=spoken_at) vecna_feedback=0;
            }
        }
        render(moving?4+((walk>>2)&7):0);
    }
}
