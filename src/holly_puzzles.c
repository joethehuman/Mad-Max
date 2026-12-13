#pragma bank 228
#include "holly_puzzles.h"
#include "holly_board_art.h"
#include "mind.h"
#include "campaign.h"
#include "holly_reticle.h"
#include "tape.h"

volatile uint8_t holly_board;
static uint8_t previous_keys, repeat_key, repeat_delay;
static uint8_t notice_frames;
static uint16_t notice_start;

static void board_notice(uint8_t role,const char *first,const char *second,uint8_t frames) {
    field_card(role,first,second);
    notice_start=sys_time;
    notice_frames=frames;
}

static uint8_t notice_done(uint8_t input) {
    if(!notice_frames || (!input && (uint16_t)(sys_time-notice_start)<notice_frames))return 0;
    notice_frames=0;
    return 1;
}

static void open_board(void) {
    silence();
    tape_dim_display();
    SPRITES_8x8;
    mind_map_count = 0;
    font_load();
    move_win(7, 120);
    SHOW_BKG;
    SHOW_WIN;
    previous_keys = joypad();
    repeat_key = 0;
    repeat_delay = 0;
    notice_frames=0;
}
static uint8_t leave_board(uint8_t solved) {
    holly_board = HOLLY_BOARD_NONE;
    vsync();
    HIDE_SPRITES;
    return solved;
}
static uint8_t pressed(uint8_t keys) {
    uint8_t edges = keys & ~previous_keys;
    previous_keys = keys;
    return edges;
}
/* An entrance button held over the cut never repeats until a new edge. */
static uint8_t direction(uint8_t held, uint8_t edges, uint8_t interval) {
    const uint8_t pad = J_RIGHT | J_LEFT | J_UP | J_DOWN;
    uint8_t key = edges & pad;
    if (key) {
        repeat_key = key & (uint8_t)(-key);
        repeat_delay = 18;
        return repeat_key;
    }
    if (!(held & repeat_key)) {
        repeat_key = 0;
    } else if (!--repeat_delay) {
        repeat_delay = interval;
        return repeat_key;
    }
    return 0;
}
static void board_wait(void) {
    previous_keys=field_wait();
    repeat_key=0;
}
static void clock_wheels(const uint8_t *wheel, uint8_t selected) {
    for (uint8_t i = 0; i != 3; ++i) holly_dial(i, wheel[i], i == selected);
}
static uint8_t test_lock(const uint8_t *wheel) {
    static const uint8_t combination[] = {2, 0, 1};
    uint8_t exact = 0, symbols = 0, present = 0;
    for (uint8_t i = 0; i != 3; ++i) {
        if (wheel[i] == combination[i]) ++exact;
        present |= 1u << wheel[i];
    }
    /* A repeated symbol can match only one tumbler of this combination. */
    for (uint8_t i = 0; i != 3; ++i) if (present & (1u << i)) ++symbols;
    if(exact==3)return 1;
    holly_last_try(wheel,exact,symbols-exact);
    char in_place[]="0 IN PLACE", out_of_place[]="0 OUT OF PLACE";
    in_place[0]+=exact;
    out_of_place[0]+=symbols-exact;
    board_notice(FIELD_CLUE,in_place,out_of_place,120);
    return 0;
}
static void clue_key(void){
    uint8_t key[10];const char *s="      HELP";
    for(uint8_t i=0;i<10;++i)key[i]=font_id(s[i]);
    key[4]=242;set_win_tiles(10,0,10,1,key);
}
static void clock_controls(void){
    field_card(FIELD_ACTION,"lr PICK  ud TURN","a TEST    b BACK");
    clue_key();
}
uint8_t holly_clock(void) BANKED {
    uint8_t selected = 0, wheel[3] = {0, 0, 0};
    open_board();
    holly_lid_load();
    clock_wheels(wheel, selected);
    clock_controls();
    vsync();
    holly_lid_light();
    holly_board = HOLLY_BOARD_CLOCK;
    for (;;) {
        vsync();
        uint8_t keys = joypad(), edge = pressed(keys);
        if (edge & J_SELECT) {
            notice_frames=0;
            /* Read one real clue aloud, without naming a single correct slot. */
            field_prompt(FIELD_CLUE,"ROW 1 HAS ALL THREE","IN THE WRONG SPOTS.");
            board_wait();
            clock_controls();
            continue;
        }
        if (edge & J_B) return leave_board(0);
        if (edge & J_A) {
            if (test_lock(wheel)) break;
            grit(0x56, 0x52);
            continue;
        }
        uint8_t move = direction(keys, edge, 9);
        if(notice_done(move))clock_controls();
        if (!move) continue;
        if (move == J_LEFT) selected = selected ? selected - 1 : 2;
        if (move == J_RIGHT) selected = selected == 2 ? 0 : selected + 1;
        if (move == J_UP) wheel[selected] = (wheel[selected] + 1) & 3;
        if (move == J_DOWN) wheel[selected] = (wheel[selected] + 3) & 3;
        if (move == J_UP || move == J_DOWN) grit(0x17, 0x51);
        clock_wheels(wheel, selected);
    }
    mind_sound(3);
    for (uint8_t y = 0; y != 15; ++y) {
        holly_drawer_row(y);
        vsync();
    }
    field_prompt(FIELD_CLUE,"A BRASS TELESCOPE!","");
    field_acknowledge();
    field_prompt(FIELD_HOLLY,"TRY THE RIDGE BY","THE OLD PINE.");
    board_wait();
    return leave_board(1);
}

static uint8_t ring(uint8_t oam, const uint8_t *parts, uint8_t n,
                    uint8_t x, uint8_t y, uint8_t palette) {
    while (n--) {
        move_sprite(oam, x + parts[0] + 8, y + parts[1] + 16);
        set_sprite_tile(oam, parts[2]);
        parts += 3;
        set_sprite_prop(oam++, palette);
    }
    return oam;
}
enum { BRASS, AMBER, LIT, NEAR };
enum { AIM=1, MAGNIFICATION=2, ROTATION=4, FOCUSED=7 };
static uint8_t focus(uint8_t pan, uint8_t zoom, uint8_t angle) {
    return (pan>=5 && pan<=7 ? AIM : 0) |
           (zoom==1 ? MAGNIFICATION : 0) | (angle==1 ? ROTATION : 0);
}
static void turn_cap(uint8_t angle, uint8_t pan, uint8_t match) {
    static const int8_t needle_x[] = {18, 24, -18, -24};
    static const int8_t needle_y[] = {-24, 18, 24, -18};
    static const int8_t port_x[] = {32, -32, -32, 32};
    static const int8_t port_y[] = {32, 32, -32, -32};
    uint8_t oam;
    uint8_t center = match & AIM ? LIT : pan==4 || pan==8 ? NEAR : BRASS;
    DISABLE_OAM_DMA;
    oam = ring(0, fork_parts, FORK_PARTS, 74 - 16, 48 - 16, center);
    oam = ring(oam, needle_parts, NEEDLE_PARTS, 74 + needle_x[angle] - 8, 48 + needle_y[angle] - 8, match & MAGNIFICATION ? LIT : BRASS);
    ring(oam, port_parts, PORT_PARTS, 74 + port_x[angle] - 8, 48 + port_y[angle] - 8, match & ROTATION ? LIT : AMBER);
    ENABLE_OAM_DMA;
}
static void change_view(uint8_t zoom, uint8_t pan, uint8_t angle, uint8_t match) {
    uint8_t page = SCY_REG ? 0 : 16;
    if (zoom == 0) holly_zoom_one(page, pan);
    else if (zoom == 1) holly_zoom_two(page, pan);
    else holly_zoom_three(page, pan);
    /* Publish all sight sprites with the matching map in the same VBlank.
       Font and reticle tiles stay at the same addresses in either mode. */
    turn_cap(angle,pan,match);
    vsync();
    if (zoom == 2) LCDC_REG |= LCDCF_BG8000;
    else LCDC_REG &= ~LCDCF_BG8000;
    SCY_REG = page << 3;
}
/* Three engraved diamonds give a non-colour cue, one for each dial. */
static const uint8_t diamonds[]={
    0,0, 16,16, 40,40, 68,68, 40,40, 16,16, 0,0, 0,0,
    16,16, 56,56, 124,124, 254,254, 124,124, 56,56, 16,16, 0,0
};
static void sight_marks(uint8_t match) {
    uint8_t row[14];
    const char *label=match==FOCUSED?"IN FOCUS":"   FOCUS";
    for(uint8_t i=0;i<8;++i)row[i]=font_id(label[i]);
    for(uint8_t i=0;i<3;++i){
        row[8+2*i]=208;row[9+2*i]=(match&(1u<<i))?247:246;
    }
    set_win_tiles(6,0,14,1,row);
}
uint8_t holly_scope(uint8_t aligned) BANKED {
    static const uint16_t reticle_colors[] = {
        RGB(0,0,0), RGB(3,4,6), RGB(21,16,10), RGB(31,28,16),
        RGB(0,0,0), RGB(3,4,6), RGB(17,12,10), RGB(31,18,10),
        RGB(0,0,0), RGB(1,9,12), RGB(6,26,26), RGB(25,31,29),
        RGB(0,0,0), RGB(8,5,4), RGB(30,21,7), RGB(31,31,25)
    };
    uint8_t pan = 10, zoom = 0, angle = 0, steady = 0;
    open_board();
    set_sprite_palette(0, 4, reticle_colors);
    VBK_REG=1;set_bkg_data(246,2,diamonds);VBK_REG=0;
    set_sprite_data(0, sizeof(sight_patterns)/16u, sight_patterns);
    uint8_t match=0;
    if (aligned) {
        holly_zoom_one(SCOPE_LOAD,0);
        holly_zoom_two(SCOPE_LOAD,0);
        holly_zoom_three(SCOPE_LOAD,0);
        holly_zoom_one(0,pan);
        field_card(FIELD_ACTION,"lr AIM  ud ZOOM 1X","a TURN CAP  b LOWER");
        sight_marks(0);
    } else {
        holly_confirm_view(1);
        board_notice(FIELD_CLUE,"BRANCHES BLOCK IT.","TRY THE PINE.",40);
    }
    turn_cap(angle,pan,0);
    vsync();
    set_bkg_palette(0, 8, scope_colors);
    SHOW_SPRITES;
    holly_board = HOLLY_BOARD_SCOPE;
    if(!aligned){
        while(!notice_done(pressed(joypad())))vsync();
        return leave_board(0);
    }
    for (;;) {
        vsync();
        uint8_t keys = joypad(), edge = pressed(keys);
        if (edge & J_B) return leave_board(0);
        uint8_t move = direction(keys, edge, 6);
        uint8_t old_zoom = zoom, old_pan = pan;
        if (move == J_RIGHT && pan > 0) --pan;
        if (move == J_LEFT && pan < 12) ++pan;
        if (move == J_UP && zoom < 2) ++zoom;
        if (move == J_DOWN && zoom > 0) --zoom;
        if (edge & J_A) {
            angle = (angle + 1) & 3;
            grit(0x19, 0x42);
        }
        if (old_pan!=pan || old_zoom!=zoom || (edge&J_A)) {
            uint8_t next=focus(pan,zoom,angle);
            if (old_zoom!=zoom) grit(0x32, 0x32);
            if (old_pan!=pan || old_zoom!=zoom) change_view(zoom,pan,angle,next);
            else { turn_cap(angle,pan,next); vsync(); }
            if (old_zoom!=zoom) {
                uint8_t digit=font_id('1'+zoom);
                set_win_tiles(16,1,1,1,&digit);
            }
            if (next & ~match) chime(next==FOCUSED?7:4);
            match=next;
            sight_marks(match);
            steady=0;
        }
        /* A turns once on its edge. Holding the cap in place is steady too. */
        if (match==FOCUSED && !(keys & (J_LEFT|J_RIGHT|J_UP|J_DOWN))) {
            if (++steady == 24) break;
        } else steady = 0;
    }
    mind_sound(3);
    if (pan!=6) change_view(1,6,angle,match);
    field_prompt(FIELD_HOLLY,"A CAVE BELOW","THE WHITE LEDGE!");
    sight_marks(FOCUSED);
    board_wait();
    tape_dim_display();
    holly_confirm_view(0);
    vsync();
    set_bkg_palette(0, 8, scope_colors);
    /* Show the discovered cave once Holly's line has been dismissed. */
    for(uint8_t frame=0;frame<48;++frame)vsync();
    return leave_board(1);
}

#include "holly_stone_layout.h"

enum { UNDO_COUNT=64, RESET_HOLD=32 };
enum { PIECE=0, COVER=4, FRONT=8, SIDE=12, BACK=16,
       BRACED=12, FACE=32, PROFILE, DUST, GLEAM, KNOCK };
/* The face, dust and impact star must be in front of the larger pieces. */
enum { EFFECT_OAM=0, FACE_OAM=2, BODY_OAM=3, ROCK_OAM=7 };
enum { WALK, PUSH, BLOCK, FINISH };
static const int8_t delta[]={-1,1,-COLUMNS,COLUMNS};
static uint8_t player_cell, stones[STONES], history[UNDO_COUNT], head, count;
static uint8_t motion, ticks, facing, moving_rock;

static void stone_card(const char *message, uint8_t frames) {
    const char *actions="  BACK    RESET";
    uint8_t icons[15];
    for(uint8_t i=0;i<15;++i)icons[i]=font_id(actions[i]);
    icons[0]=241;icons[8]=242;
    board_notice(frames?FIELD_CLUE:FIELD_GOAL,message,"udlr PUSH   b UNDO",frames);
    set_win_tiles(5,0,15,1,icons); /* Start BACK, Select RESET */
}
static void stone_controls(void) {
    stone_card("UNCOVER THE SHAFT",0);
}
static uint8_t stone_at(uint8_t cell) {
    for(uint8_t n=0;n<STONES;++n)if(stones[n]==cell)return n;
    return STONES;
}
static void piece(uint8_t i,uint8_t tile,uint8_t ink,uint8_t x,uint8_t y) {
    set_sprite_tile(i,tile);
    set_sprite_prop(i,ink);
    move_sprite(i,x+8,y+16);
}
static void four_tiles(uint8_t i,uint8_t tile,uint8_t ink,uint8_t x,uint8_t y,uint8_t flip) {
    uint8_t first=flip?1:0;
    ink|=flip;
    piece(i,tile+first,ink,x,y);
    piece(i+1,tile+1-first,ink,x+8,y);
    piece(i+2,tile+2+first,ink+1,x,y+8);
    piece(i+3,tile+3-first,ink+1,x+8,y+8);
}
static void position(uint8_t cell,int8_t offset,uint8_t *x,uint8_t *y) {
    *x=cell_x[cell];*y=cell_y[cell];
    if(facing==0)*x-=offset;
    if(facing==1)*x+=offset;
    if(facing==2)*y-=offset;
    if(facing==3)*y+=offset;
}
static void draw_rock(uint8_t index,int8_t offset) {
    uint8_t x,y,cell=stones[index];
    position(cell,offset,&x,&y);
    four_tiles(ROCK_OAM+4*index,cell==SHAFT?COVER:PIECE,0,x,y,0);
}
static void draw_walker(int8_t offset) {
    uint8_t x,y,flip=facing==1?S_FLIPX:0;
    position(player_cell,offset,&x,&y);
    uint8_t pose=facing==3?FRONT:facing==2?BACK:SIDE;
    if(ticks && (motion==PUSH || motion==FINISH || (motion==BLOCK && moving_rock<STONES)))pose+=BRACED;
    four_tiles(BODY_OAM,pose,2,x,y,flip);
    if(facing==2)hide_sprite(FACE_OAM);
    else piece(FACE_OAM,facing<2?PROFILE:FACE,4|flip,x+(facing==0?2:flip?6:4),y+2);
}
static void place_pieces(void) {
    DISABLE_OAM_DMA;
    for(uint8_t i=0;i<STONES;++i)draw_rock(i,0);
    draw_walker(0);
    hide_sprite(EFFECT_OAM);hide_sprite(EFFECT_OAM+1);
    ENABLE_OAM_DMA;
}
static void reset_stones(void) {
    player_cell=START_CELL;facing=3;
    for(uint8_t i=0;i<STONES;++i)stones[i]=stone_start[i];
    head=count=ticks=repeat_key=0;
    motion=WALK;
    place_pieces();
    stone_controls();
}
static void undo_push(void) {
    if(!count){stone_card("NOTHING TO UNDO",42);return;}
    head=(head-1)&(UNDO_COUNT-1);
    --count;
    uint8_t record=history[head],stone=record>>2;
    facing=record&3;
    stones[stone]-=delta[facing];
    player_cell=stones[stone]-delta[facing];
    ticks=repeat_key=0;motion=WALK;
    place_pieces();
    grit(0x23,0x42);chime(3);
    stone_card("PUSH UNDONE",40);
}
static void stone_step(uint8_t dir) {
    facing=dir;
    int8_t step=delta[dir];
    uint8_t next=player_cell+step;
    if(!cave_floor[next]){
        repeat_key=0;
        motion=BLOCK;ticks=4;moving_rock=STONES;
        return;
    }
    moving_rock=stone_at(next);
    if(moving_rock==STONES){
        player_cell=next;motion=WALK;ticks=4;
        return;
    }
    uint8_t dest=next+step;
    if(!cave_floor[dest] || stone_at(dest)!=STONES){
        /* One knock per attempted shove, even when the pad stays down. */
        repeat_key=0;
        motion=BLOCK;ticks=4;
        grit(0x14,0x94);
        stone_card(cave_floor[dest]?"ROCK IN THE WAY":"AGAINST THE WALL",40);
        return;
    }
    history[head]=(moving_rock<<2)|dir;
    head=(head+1)&(UNDO_COUNT-1);
    if(count<UNDO_COUNT)++count;
    stones[moving_rock]=dest;
    /* Stop on solid ground when the last stone slides off the ladder. */
    motion=next==SHAFT?FINISH:PUSH;
    if(motion==PUSH)player_cell=next;
    ticks=7;
    grit(0x45,0x73);
}
static void animate_move(void) {
    static const int8_t slide[]={0,-1,-3,-6,-10,-14,-16};
    static const int8_t lean[]={0,1,2,3,4,3,1};
    uint8_t x,y;
    --ticks;
    DISABLE_OAM_DMA;
    hide_sprite(EFFECT_OAM);
    if(motion==WALK)draw_walker(-4*ticks);
    else if(motion==BLOCK){
        draw_walker(lean[ticks]);
        if(ticks && moving_rock<STONES){
            position(player_cell,10,&x,&y);
            piece(EFFECT_OAM,KNOCK,7,x+4,y+4);
        }
    }else{
        draw_rock(moving_rock,slide[ticks]);
        draw_walker(motion==FINISH?lean[ticks]:slide[ticks]+(lean[ticks]>>1));
        if(ticks && ticks<5){
            position(stones[moving_rock],slide[ticks]-7,&x,&y);
            piece(EFFECT_OAM,DUST,5,x+4,y+7);
        }
        if(!ticks)grit(0x62,0x92);
    }
    ENABLE_OAM_DMA;
}
static void open_shaft(void) {
    uint8_t x=cell_x[SHAFT],y=cell_y[SHAFT];
    field_card(FIELD_GOAL,"SHAFT OPEN","");
    move_win(7,120);
    for(uint8_t i=0;i<76;++i){
        vsync();
        if(i==0){holly_shaft_light(1);chime(4);}
        if(i==8)chime(7);
        if(i==16){holly_shaft_light(0);chime(10);}
        DISABLE_OAM_DMA;
        if(i<24){
            uint8_t rise=i>>1;
            piece(EFFECT_OAM,GLEAM,6,x-2,y+8-rise);
            piece(EFFECT_OAM+1,GLEAM,6,x+10,y+4-rise);
        }else{hide_sprite(EFFECT_OAM);hide_sprite(EFFECT_OAM+1);}
        ENABLE_OAM_DMA;
    }
}

uint8_t holly_rocks(void) BANKED {
    uint8_t queued=0,reset=0;
    open_board();
    holly_stones_load();
    reset_stones();
    vsync();
    holly_stones_light();
    SHOW_SPRITES;
    holly_board=HOLLY_BOARD_ROCKS;
    for(;;){
        vsync();
        uint8_t keys=joypad(),edge=pressed(keys);
        if(motion!=FINISH){
            if(edge&J_START)return leave_board(0);
            if(edge&J_B){queued=reset=0;undo_push();continue;}
            if(keys&J_SELECT){
                if(!reset){queued=repeat_key=0;stone_card("HOLD TO RESET",0);}
                if(reset<RESET_HOLD && ++reset==RESET_HOLD){
                    reset_stones();grit(0x34,0x63);stone_card("STARTING OVER",36);
                }
            }else if(reset){
                if(reset<RESET_HOLD)stone_card("HOLD t TO RESET",60);
                reset=0;
            }else{
                uint8_t move=direction(keys,edge,10);
                if(move)queued=move;
                if(notice_done(move))stone_controls();
            }
            if(!ticks && queued){
                stone_step(queued==J_LEFT?0:queued==J_RIGHT?1:queued==J_UP?2:3);
                queued=0;
            }
        }
        if(ticks)animate_move();
        if(!ticks && motion==FINISH)break;
    }
    open_shaft();
    return leave_board(1);
}
