#pragma bank 228
#include "holly_puzzles.h"
#include "holly_board_art.h"
#include "mind.h"
#include "campaign.h"
#include "holly_reticle.h"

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
    vsync();
    blanks();
    DISPLAY_OFF;
    flags();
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
    DISPLAY_ON;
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
static void view(uint8_t zoom, uint8_t load, uint8_t pan) {
    if (zoom == 0) holly_zoom_one(load, pan);
    else if (zoom == 1) holly_zoom_two(load, pan);
    else holly_zoom_three(load, pan);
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
        row[8+2*i]=208;row[9+2*i]=(match&(1u<<i))?250:249;
    }
    set_win_tiles(6,0,14,1,row);
}
static void scope_controls(uint8_t zoom) {
    char text[] = "lr AIM  ud ZOOM 1X";
    text[16] += zoom;
    field_card(FIELD_ACTION,text,"a TURN CAP  b LOWER");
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
    set_bkg_palette(0, 8, scope_colors);
    set_sprite_palette(0, 4, reticle_colors);
    VBK_REG=1;set_bkg_data(249,2,diamonds);VBK_REG=0;
    set_sprite_data(0, sizeof(sight_patterns)/16u, sight_patterns);
    view(zoom, 1, aligned ? pan : 13);
    turn_cap(angle,pan,0);
    uint8_t match=0;
    if (aligned) {scope_controls(zoom);sight_marks(0);}
    else {
        board_notice(FIELD_CLUE,"BRANCHES BLOCK IT.","TRY THE PINE.",40);
    }
    SHOW_SPRITES;
    DISPLAY_ON;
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
        if (old_zoom != zoom) {
            grit(0x32, 0x32);
            DISPLAY_OFF;
            view(zoom, 1, pan);
            scope_controls(zoom);
            DISPLAY_ON;
        } else if (old_pan != pan) {
            view(zoom, 0, pan);
        }
        if(old_pan!=pan || old_zoom!=zoom || (edge&J_A)){
            uint8_t next=focus(pan,zoom,angle);
            if(next & ~match)chime(next==FOCUSED?7:4);
            match=next;
            turn_cap(angle,pan,match);
            sight_marks(match);
            steady=0;
        }
        /* A turns once on its edge. Holding the cap in place is steady too. */
        if (match==FOCUSED && !(keys & (J_LEFT|J_RIGHT|J_UP|J_DOWN))) {
            if (++steady == 24) break;
        } else steady = 0;
    }
    mind_sound(3);
    view(1, 0, 6);
    field_prompt(FIELD_HOLLY,"A CAVE BELOW","THE WHITE LEDGE!");
    sight_marks(FOCUSED);
    board_wait();
    HIDE_SPRITES;HIDE_WIN;
    DISPLAY_OFF;holly_confirm_view(1,0);DISPLAY_ON;
    /* Show the discovered cave once Holly's line has been dismissed. */
    for(uint8_t frame=0;frame<48;++frame)vsync();
    return leave_board(1);
}

/* Bits are open floor squares on the eight by seven cave diagram. */
static const uint8_t cave_floor[] = {0x00, 0x16, 0x3e, 0x32, 0x6e, 0x7a, 0x00};
enum { CAP_START = 37, UNDO_COUNT = 64 };
static const int8_t delta[] = {-1,1,-8,8};
static uint8_t player_cell, stones[3], history[UNDO_COUNT], head, count;

static void stone_controls(void) {
    field_card(FIELD_ACTION,"udlr  MOVE","b UNDO    s BACK");
}
static void stone_message(const char *message) {
    board_notice(FIELD_CLUE,message,"",60);
}

static uint8_t free_floor(uint8_t cell) {
    return cell < 56 && (cave_floor[cell >> 3] & (1u << (cell & 7)));
}
static uint8_t stone_at(uint8_t cell) {
    for (uint8_t n = 0; n != 3; ++n) if (stones[n] == cell) return n;
    return 3;
}
static void draw_cell(uint8_t cell) {
    uint8_t tile;
    if (!free_floor(cell)) tile = STONE_WALL + ((cell ^ (cell >> 3)) & 1);
    else if (stone_at(cell) == 2) tile = STONE_CAP;
    else if (stone_at(cell) < 2) tile = STONE_BOULDER;
    else if (cell == CAP_START) tile = STONE_HOLE;
    else if (player_cell == cell) tile = STONE_PLAYER;
    else tile = STONE_FLOOR;
    holly_stone_draw(cell, tile);
}
static void undo_push(void) {
    if (!count) {
        stone_message("NOTHING TO UNDO");
        return;
    }
    uint8_t prev = player_cell;
    head = (head - 1) & (UNDO_COUNT - 1);
    --count;
    uint8_t record = history[head], stone = record >> 2;
    int8_t step = delta[record & 3];
    uint8_t old_stone = stones[stone];
    stones[stone] -= step;
    player_cell = stones[stone] - step;
    draw_cell(prev);
    draw_cell(old_stone);
    draw_cell(stones[stone]);
    draw_cell(player_cell);
    grit(0x23, 0x42);
    stone_message("PUSH UNDONE");
}
static void stone_step(uint8_t dir) {
    int8_t step = delta[dir];
    uint8_t old = player_cell, next = old + step;
    if (!free_floor(next)) return;
    uint8_t stone = stone_at(next);
    if (stone < 3) {
        uint8_t dest = next + step;
        if (stone_at(dest) < 3) {
            grit(0x64, 0x61);
            stone_message("A ROCK BLOCKS IT");
            return;
        }
        if (!free_floor(dest)) {
            grit(0x64, 0x61);
            stone_message("THE WALL BLOCKS IT");
            return;
        }
        history[head] = (stone << 2) | dir;
        head = (head + 1) & (UNDO_COUNT - 1);
        if (count < UNDO_COUNT) ++count;
        stones[stone] = dest;
        draw_cell(dest);
        grit(0x46, 0x63);
    }
    player_cell = next;
    draw_cell(old);
    draw_cell(next);
}
uint8_t holly_rocks(void) BANKED {
    player_cell = 12; stones[0] = 19; stones[1] = 45; stones[2] = CAP_START;
    head = count = 0;
    open_board();
    holly_stones_load();
    for (uint8_t cell = 0; cell != 56; ++cell) draw_cell(cell);
    DISPLAY_ON;
    holly_board = HOLLY_BOARD_ROCKS;
    board_notice(FIELD_GOAL,"UNCOVER THE SHAFT","",FIELD_TUTORIAL_FRAMES);
    while (stones[2] == CAP_START) {
        vsync();
        uint8_t keys = joypad(), edge = pressed(keys);
        if (edge & J_START) return leave_board(0);
        if (edge & J_B) { undo_push(); continue; }
        uint8_t move=direction(keys, edge, 11);
        if(notice_done(move))stone_controls();
        switch (move) {
            case J_LEFT: stone_step(0); break;
            case J_RIGHT: stone_step(1); break;
            case J_UP: stone_step(2); break;
            case J_DOWN: stone_step(3); break;
        }
    }
    mind_sound(3);
    board_notice(FIELD_GOAL,"SHAFT OPEN","",90);
    while(!notice_done(0))vsync();
    return leave_board(1);
}
