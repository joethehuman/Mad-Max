#pragma bank 228
#include "score.h"
#include "music.h"
#include "score_puzzles.inc"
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

static void board_notice(uint8_t card, uint8_t frames) {
    field_strip(card);
    notice_start=sys_time;
    notice_frames=frames;
}

static uint8_t notice_done(uint8_t input) {
    if(!notice_frames || (!input && (uint16_t)(sys_time-notice_start)<notice_frames))return 0;
    notice_frames=0;
    return 1;
}

/* A turn of the cap or a shove gets the channel immediately. */
static void dial(uint8_t noise,uint8_t level,uint16_t pitch){
    hold_second=8;hold_noise=4;
    grit(noise,level);pluck(pitch,0x32);
}
static void discovery(void){
    music_start(MUSIC_FOUND);
    mind_sound(3);
    music_tick();
}

uint8_t holly_wait(uint8_t last_page) BANKED {
    uint8_t last=joypad();
    for(;;){
        vsync();
        uint8_t keys=joypad();
        if(holly_board)music_tick();
        else journey_music();
        if(keys & ~last & J_A){
            hold_noise=4;grit(0x24,0x12);
            if(last_page)field_dismiss();
            return keys;
        }
        last=keys;
    }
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
    music_tick();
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
    previous_keys=holly_wait(LAST_PAGE);
    repeat_key=0;
}
static void clock_wheels(const uint8_t *wheel, uint8_t selected) {
    for (uint8_t i = 0; i != 3; ++i) holly_dial(i, wheel[i], i == selected);
}
static uint8_t test_lock(const uint8_t *wheel, ClockTry *history, uint8_t *count) {
    static const uint8_t combination[] = {2, 4, 5};
    uint8_t exact = 0, symbols = 0, present = 0;
    for (uint8_t i = 0; i != 3; ++i) {
        if (wheel[i] == combination[i]) ++exact;
        present |= 1u << wheel[i];
    }
    if (exact == 3) return 1;
    /* Distinct answer, but a repeated test is legal. Each sign scores once. */
    for (uint8_t i = 0; i != 3; ++i) if (present & (1u << combination[i])) ++symbols;
    /* Re-reading the same result must not evict useful evidence. */
    if (!*count || history->wheel[0]!=wheel[0] || history->wheel[1]!=wheel[1] || history->wheel[2]!=wheel[2]) {
        if (*count < CLOCK_ROWS) ++*count;
        for (uint8_t i = *count-1; i; --i) history[i] = history[i-1];
        for (uint8_t i = 0; i != 3; ++i) history->wheel[i] = wheel[i];
        history->exact = exact;
        history->misplaced = symbols-exact;
        holly_history(history,*count);
    }
    board_notice(STRIP_TRY_0_0+4*exact+(symbols-exact),120);
    return 0;
}
uint8_t holly_clock(void) BANKED {
    ClockTry history[CLOCK_ROWS];
    uint8_t count = 0, selected = 0, wheel[3] = {0, 1, 2};
    open_board();
    holly_lid_load();
    clock_wheels(wheel, selected);
    field_strip(STRIP_DIALS);
    vsync();
    holly_lid_light();
    holly_board = HOLLY_BOARD_CLOCK;
    music_start(MUSIC_CLOCK);
    for (;;) {
        if (mind_map_count) mind_still_frame();
        else vsync();
        uint8_t keys = joypad(), edge = pressed(keys);
        if (edge & J_SELECT) {
            notice_frames=0;
            field_strip(STRIP_SAY_DIALS);
            holly_wait(MORE_DIALOGUE);
            field_strip(STRIP_SAY_TEST);
            board_wait();
            field_strip(STRIP_DIALS);
            continue;
        }
        if (edge & J_B) return leave_board(0);
        if (edge & J_A) {
            if (test_lock(wheel,history,&count)) break;
            hold_first=8;hold_noise=5;
            grit(0x56,0x42);bell(N_C3,0x32);
            continue;
        }
        uint8_t move = direction(keys, edge, 9);
        if(notice_done(move))field_strip(STRIP_DIALS);
        if (!move) continue;
        if (move == J_LEFT) selected = selected ? selected - 1 : 2;
        if (move == J_RIGHT) selected = selected == 2 ? 0 : selected + 1;
        if (move == J_UP) wheel[selected] = wheel[selected]==CLOCK_SIGNS-1 ? 0 : wheel[selected]+1;
        if (move == J_DOWN) wheel[selected] = wheel[selected] ? wheel[selected]-1 : CLOCK_SIGNS-1;
        if (move == J_UP || move == J_DOWN) {
            dial(0x17,0x31,move==J_UP?N_Bb4:N_G4);
        } else {hold_noise=4;grit(0x15,0x21);}
        clock_wheels(wheel, selected);
    }
    discovery();
    for (uint8_t y = 0; y != 15; ++y) {
        holly_drawer_row(y);
        mind_still_frame();
        music_tick();
    }
    field_strip(STRIP_SAY_GLASS);
    holly_wait(MORE_DIALOGUE);
    field_strip(STRIP_SAY_RIDGE);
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
/* One physical sighting cap. Both small rings move rigidly around the
   central saddle. The three sights always share one finish. */
static uint8_t focused(uint8_t pan,uint8_t zoom,uint8_t angle) {
    return pan>=5 && pan<=7 && zoom==1 && angle==1;
}
static void turn_cap(uint8_t angle,uint8_t locked) {
    static const int8_t needle_x[] = {18, 24, -18, -24};
    static const int8_t needle_y[] = {-24, 18, 24, -18};
    static const int8_t port_x[] = {30, -30, -30, 30};
    static const int8_t port_y[] = {30, 30, -30, -30};
    uint8_t oam;
    DISABLE_OAM_DMA;
    oam=ring(0,fork_parts,FORK_PARTS,80-16,56-16,locked);
    oam=ring(oam,needle_parts,NEEDLE_PARTS,80+needle_x[angle]-8,56+needle_y[angle]-8,locked);
    ring(oam,port_parts,PORT_PARTS,80+port_x[angle]-8,56+port_y[angle]-8,locked);
    ENABLE_OAM_DMA;
}
static void change_view(uint8_t zoom,uint8_t pan,uint8_t angle,uint8_t locked) {
    uint8_t page = SCY_REG ? 0 : 16;
    if (zoom == 0) holly_zoom_one(page, pan);
    else if (zoom == 1) holly_zoom_two(page, pan);
    else holly_zoom_three(page, pan);
    /* Publish all sight sprites with the matching map in the same VBlank.
       Font and reticle tiles stay at the same addresses in either mode. */
    turn_cap(angle,locked);
    vsync();
    if (zoom == 2) LCDC_REG |= LCDCF_BG8000;
    else LCDC_REG &= ~LCDCF_BG8000;
    SCY_REG = page << 3;
}
uint8_t holly_scope(uint8_t aligned) BANKED {
    static const uint16_t reticle_colors[] = {
        RGB(0,0,0), RGB(4,3,5), RGB(24,16,8), RGB(30,22,13),
        RGB(0,0,0), RGB(9,5,4), RGB(31,29,20), RGB(31,31,26)
    };
    uint8_t pan = 10, zoom = 0, angle = 0, steady = 0;
    open_board();
    set_sprite_palette(0, 2, reticle_colors);
    set_sprite_data(0, sizeof(sight_patterns)/16u, sight_patterns);
    uint8_t match=0;
    if (aligned) {
        holly_zoom_one(SCOPE_LOAD,0);
        holly_zoom_two(SCOPE_LOAD,0);
        holly_zoom_three(SCOPE_LOAD,0);
        holly_zoom_one(0,pan);
        field_strip(STRIP_ZOOM_1);
    } else {
        holly_confirm_view(1);
        board_notice(STRIP_BRANCHES,40);
    }
    turn_cap(angle,0);
    vsync();
    set_bkg_palette(0, 8, scope_colors);
    SHOW_SPRITES;
    holly_board = HOLLY_BOARD_SCOPE;
    music_start(MUSIC_TELESCOPE);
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
            dial(0x19,0x31,N_C4);
        }
        if (old_pan!=pan || old_zoom!=zoom || (edge&J_A)) {
            uint8_t next=focused(pan,zoom,angle);
            if (old_zoom!=zoom)dial(0x32,0x22,zoom>old_zoom?N_G4:N_Eb4);
            if (old_pan!=pan || old_zoom!=zoom) change_view(zoom,pan,angle,next);
            else { turn_cap(angle,next); vsync(); }
            if(old_zoom!=zoom || next!=match){
                if(next){
                    hold_first=hold_second=16;
                    pluck(N_C4,0x45);bell(N_G4,0x44);
                }
                field_strip(next?STRIP_FOCUS:STRIP_ZOOM_1+zoom);
                match=next;
            }
            steady=0;
        }
        /* A turns once on its edge. Holding the cap in place is steady too. */
        if (match && !(keys & (J_LEFT|J_RIGHT|J_UP|J_DOWN))) {
            if (++steady == 45) break;
        } else steady = 0;
    }
    discovery();
    /* Keep the actual sighting, even at either end of the focus band.
       Each page samples a new A edge, including after the last cap turn. */
    field_strip(STRIP_SAY_FOCUS);
    holly_wait(MORE_DIALOGUE);
    field_strip(STRIP_SAY_CAVE);
    board_wait();
    tape_dim_display();music_tick();
    holly_confirm_view(0);
    vsync();
    set_bkg_palette(0, 8, scope_colors);
    music_tick();
    /* Show the discovered cave once Holly's line has been dismissed. */
    uint8_t last=joypad();
    for(uint8_t frame=0;frame<150;++frame){
        vsync();music_tick();
        uint8_t keys=joypad();
        if(keys & ~last & J_A)break;
        last=keys;
    }
    return leave_board(1);
}

#include "holly_stone_layout.h"

enum { UNDO_COUNT=64, RESET_HOLD=32 };
enum { PIECE=0, FRONT=4, SIDE=8, BACK=12, BRACED=12,
       DUST=28, GRIT, KNOCK, DETAILS };
/* One effect plus one detail tile per line leaves space for four pieces. */
enum { EFFECT_OAM=0, FACE_OAM=1, CLOTHES_OAM=2, BODY_OAM=3, ROCK_OAM=7 };
enum { WALK, PUSH, BLOCK, FINISH };
static const int8_t delta[]={-1,1,-COLUMNS,COLUMNS};
static uint8_t player_cell, stones[STONES], history[UNDO_COUNT], head, count;
static uint8_t motion, ticks, facing, moving_rock;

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
    four_tiles(ROCK_OAM+4*index,PIECE,0,x,y,0);
}
static void draw_walker(int8_t offset) {
    uint8_t x,y,flip=facing==1?S_FLIPX:0;
    position(player_cell,offset,&x,&y);
    uint8_t pose=facing==3?FRONT:facing==2?BACK:SIDE;
    if(ticks && (motion==PUSH || motion==FINISH || (motion==BLOCK && moving_rock<STONES)))pose+=BRACED;
    four_tiles(BODY_OAM,pose,2,x,y,flip);
    uint8_t accent=(pose-FRONT)>>1;
    uint8_t face=detail_x[accent],clothes=detail_x[accent+1];
    piece(FACE_OAM,DETAILS+accent,4|flip,x+(flip?8-face:face),y);
    piece(CLOTHES_OAM,DETAILS+accent+1,6|flip,x+(flip?8-clothes:clothes),y+8);
}
static void place_pieces(void) {
    DISABLE_OAM_DMA;
    for(uint8_t i=0;i<STONES;++i)draw_rock(i,0);
    draw_walker(0);
    hide_sprite(EFFECT_OAM);
    ENABLE_OAM_DMA;
}
static void reset_stones(void) {
    player_cell=START_CELL;facing=3;
    for(uint8_t i=0;i<STONES;++i)stones[i]=stone_start[i];
    head=count=ticks=repeat_key=0;
    motion=WALK;
    place_pieces();
    board_notice(STRIP_STONES,0);
}
static void undo_push(void) {
    if(!count){board_notice(STRIP_NOTHING,42);return;}
    head=(head-1)&(UNDO_COUNT-1);
    --count;
    uint8_t record=history[head],stone=record>>2;
    facing=record&3;
    stones[stone]-=delta[facing];
    player_cell=stones[stone]-delta[facing];
    ticks=repeat_key=0;motion=WALK;
    place_pieces();
    hold_noise=5;hold_first=hold_second=12;
    grit(0x23,0x42);pluck(N_G3,0x43);bell(N_Eb4,0x43);
    board_notice(STRIP_UNDONE,40);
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
        hold_first=8;hold_noise=6;
        grit(0x44,0x42);bell(N_C3,0x32);
        board_notice(cave_floor[dest]?STRIP_BLOCKED:STRIP_WALL,40);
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
    hold_noise=6;grit(0x45,0x32);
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
        if(!ticks){hold_first=8;hold_noise=6;grit(0x62,0x42);bell(N_G2,0x32);}
    }
    ENABLE_OAM_DMA;
}
static void open_shaft(void) {
    uint8_t x=cell_x[SHAFT],y=cell_y[SHAFT];
    field_strip(STRIP_SHAFT);
    for(uint8_t i=0;i<76;++i){
        vsync();
        if(i==0){round_note(N_C4,192,FULL);pluck(N_Eb4,0x44);}
        if(i==8)bell(N_G4,0x44);
        if(i==16)pluck(N_Bb4,0x45);
        if(i==24){bell(N_C5,0x56);pluck(N_Eb4,0x36);}
        /* Loose grit falls between the rails, then a smaller trickle. */
        DISABLE_OAM_DMA;
        if(i<12)piece(EFFECT_OAM,i<6?DUST:GRIT,5,x+4,y-2+i);
        else if(i>=17 && i<26)piece(EFFECT_OAM,GRIT,5,x+3,y+i-17);
        else hide_sprite(EFFECT_OAM);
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
    music_start(MUSIC_STONES);
    for(;;){
        vsync();
        uint8_t keys=joypad(),edge=pressed(keys);
        if(motion!=FINISH){
            if(edge&J_START)return leave_board(0);
            if(edge&J_B){queued=reset=0;undo_push();continue;}
            if(keys&J_SELECT){
                if(!reset){queued=repeat_key=0;board_notice(STRIP_HOLD,0);}
                if(reset<RESET_HOLD && ++reset==RESET_HOLD){
                    reset_stones();hold_noise=6;grit(0x34,0x43);board_notice(STRIP_RESET,36);
                }
            }else if(reset){
                if(reset<RESET_HOLD)board_notice(STRIP_HOLD,60);
                reset=0;
            }else{
                uint8_t move=direction(keys,edge,10);
                if(move)queued=move;
                if(notice_done(move))board_notice(STRIP_STONES,0);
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
