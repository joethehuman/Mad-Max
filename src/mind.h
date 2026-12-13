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
extern const uint16_t mind_width[];
extern volatile uint8_t chapter_state,shown_pose,shown_x,shown_y;
extern uint8_t mind_face,mind_room,mind_y,mind_step;
extern uint16_t mind_flags,mind_x,mind_mask;
void silence(void);void chime(uint8_t);void grit(uint8_t,uint8_t);
#include "field_card_ids.h"
void field_strip(uint8_t card) BANKED;
extern uint8_t field_typeset;
enum FieldRole { FIELD_ACTION, FIELD_CLUE, FIELD_PAUSE, FIELD_RETRY, FIELD_MAX,
    FIELD_HOLLY, FIELD_ELEVEN, FIELD_VECNA, FIELD_LUCAS, FIELD_CASE, FIELD_GOAL, FIELD_VOICE };
void field_fade(void) BANKED;
extern uint8_t field_pending;
enum { DOOR_MARGIN = 3, FIELD_TUTORIAL_FRAMES = 180 };
static inline uint8_t door_frame_distance(uint8_t x,uint8_t left,uint8_t right) {
    if(x<left)return left-x;
    return x>right?x-right:0;
}
void field_hint(uint8_t role,const char *text) NONBANKED;
void field_linger_hint(void) BANKED;
void field_prompt(uint8_t role,const char *first,const char *second) NONBANKED;
void field_dismiss(void) NONBANKED;
uint8_t field_acknowledge(void) BANKED;
uint8_t field_wait(void) BANKED;
void field_tag(uint8_t role) BANKED;
void field_card(uint8_t role,const char *first,const char *second) NONBANKED;
void line(uint8_t,const char *);void font_load(void);void blanks(void);void flags(void);
void draw_max(uint8_t,uint8_t,uint8_t,uint8_t);
void mind_play(uint8_t resume) BANKED;
void mind_music(void) BANKED;
void mind_sound(uint8_t cue) BANKED;
#endif
