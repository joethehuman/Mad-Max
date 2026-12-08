#ifndef MAX_MIND_H
#define MAX_MIND_H
#include "game.h"
/* Actual contact holds: speaker, reply, then the lingering interrupted words. */
enum { RADIO_REPLY=64, RADIO_CUT=168, RADIO_END=248 };
enum {GRAVE,CROSS,GYM,THEATER,BOOTH,CLOCK,SPLICE,AISLE,ROOF,HATCH,CONTACT};
enum {WALKMAN=1,GATE=2,RADIO=4,AERIAL=8,LADDER=16,BEAM=32,BONUS=64,VOICE=128,RIGHT_PIPE=256,ESCAPED=512,FINISHED=1024,BALCONY=2048,SPLICED=4096};
enum {TAPE_STOP,TAPE_REC,TAPE_PLAY};
enum {LEVER=1,BALL=2,ROPE=4,POWER=8,PIPE_L=16,PIPE_R=32};
typedef struct {uint8_t x,y,tile,attr;} PatchCell;
typedef struct {uint8_t bit,count;const PatchCell *cells;} Fixture;
typedef struct {uint8_t cols,first,patchbank,count;const uint8_t *chunks[3];const uint16_t *colors;const Fixture *fixtures;
    const uint8_t *patterns;uint8_t tile_count,first_tile;
} Room;
enum { PATCH_LIMIT=60 };
typedef struct {uint8_t lo,hi,tile,attr;} MapWrite;
extern MapWrite mind_map_writes[PATCH_LIMIT];
extern volatile uint8_t mind_map_count;
void mind_still_frame(void);
extern volatile uint8_t mind_map_peak, mind_vblank_overrun;
void commit_actor_frame(uint8_t scroll);
extern const Room rooms[];
extern const uint8_t listener_tiles[];
extern uint8_t beast_left,beast_listens,mind_ball_frame;
extern const uint8_t ball_tiles[],ball_attr[];
extern const uint16_t mind_width[];
extern volatile uint8_t chapter_state,shown_pose,shown_x,shown_y;
extern uint8_t mind_on_mark,mind_tape_action,mind_retry;
extern uint8_t mind_face,mind_room,mind_tape,mind_modal,mind_y,mind_ground,mind_air,mind_age,mind_step,mind_caught;
extern uint8_t mind_use,mind_echo,mind_real,mind_hunter,mind_pose,mind_knocks,mind_mirrors,mind_reel,mind_duck;
extern uint8_t mind_rep0,mind_rep1,mind_loss;
extern uint16_t mind_flags,mind_x,mind_camera,mind_time,mind_mask,beast_x;
extern int16_t mind_vx;
void silence(void);void chime(uint8_t);void grit(uint8_t,uint8_t);
void line(uint8_t,const char *);void font_load(void);void blanks(void);void flags(void);
void draw_max(uint8_t,uint8_t,uint8_t,uint8_t);
extern uint8_t mind_loop,mind_len,mind_rec_pos,mind_changed,mind_last_keys;
uint8_t mind_overlay(uint8_t,uint8_t) BANKED;
void mind_play(uint8_t resume) BANKED;
void mind_enter(uint8_t room,uint16_t x) BANKED;
void mind_commit(void) BANKED;
void mind_load(uint8_t room,uint16_t cam,uint16_t mask) BANKED;
void mind_scroll(uint16_t cam,uint16_t mask) BANKED;
void mind_monster(uint16_t world,uint8_t frame,uint8_t top) BANKED;
void mind_project(uint8_t x,uint8_t feet,uint8_t pose) BANKED;
void mind_puzzle(uint8_t keys,uint8_t pressed) BANKED;
void mind_puzzle_reset(void) BANKED;
void mind_hud(uint8_t force) BANKED;
void mind_empty_note(void) BANKED;
void mind_retry_note(uint8_t reason) BANKED;
void mind_pause(void) BANKED;
void mind_note(const char *a,const char *b,const char *c) BANKED;
void mind_reset_tape(void) BANKED;
void mind_tape_sample(uint8_t bits) BANKED;
void mind_music(void) BANKED;
void mind_sound(uint8_t cue) BANKED;
#endif
