#ifndef MAD_MAX_PIGGY_H
#define MAD_MAX_PIGGY_H

#include "game.h"

enum { CUE_JUMP, CUE_SHOVE, CUE_FOCUS, CUE_CATCH, CUE_THROW, CUE_HIT,
       CUE_DAMAGE, CUE_TELL, CUE_BREAK, CUE_DOOR, CUE_DEFLECT, CUE_DEFEAT, CUE_WAFFLE, CUE_VINE_PUNCH,
       CUE_STRIKE };
enum { PIG_FROM_MIND, PIG_FROM_TRACK, PIG_CONTINUE, PIG_FIRST_RUN, PIG_RELEASE };
enum { HALL, CLASSROOM, DIRECT, LOCKERS, CATWALK, LOBBY, BALLROOM, FIRST_RUN };
enum { GROUND = 120, SCHOOL_STATE = 10, FIRST_RUN_STATE = 11 };
enum { SMALL, CASTER, GUARD };
enum { APPROACH, WINDUP, ATTACK, RECOVER, STAGGER, CHARGE, EMERGE, DORMANT, PERCH, DIVE };
enum { BOSS_WAIT, SWEEP_TELL, SWEEP, FALL_TELL, BOSS_OPEN, BOSS_REEL, BOSS_DOWN, CEILING_FALL,
       LEAP_TELL, BOSS_LEAP, PUNCH_TELL, WALL_PUNCH };
enum {
    ELEVEN_STAND, ELEVEN_STEP, ELEVEN_STRIDE, ELEVEN_JUMP, ELEVEN_FOCUS, ELEVEN_SHOVE, ELEVEN_CROUCH, ELEVEN_HURT,
    SMALL_STAND, SMALL_STEP, SMALL_COIL, SMALL_LUNGE, SMALL_REST,
    CASTER_STAND, CASTER_TELL, CASTER_CAST, CASTER_REST,
    GUARD_STAND, GUARD_STEP, GUARD_BRACE, GUARD_LUNGE, GUARD_REST,
    VECNA_STAND, VECNA_LOW, VECNA_HIGH, VECNA_CAST, VECNA_KNEEL, VECNA_HURT,
    MAX_BOUND, MAX_FREE, CHAIR, DEBRIS, RUNE, AURA, SWISH, CRACK, STAR, BINDING,
    CLAW, SPIKES, GLINT, VINE, MAX_STEP, DOOR_EYES
};
enum { ELEVEN_INK, DEMO_INK, GUARD_INK, VECNA_INK, MAX_INK, PSYCHIC_INK, HAZARD_INK, ITEM_INK };
enum { ENEMY_LIMIT = 2 };
typedef struct {
    int16_t x;
    uint8_t y, hp, kind, action, timer, left, flash;
} PigEnemy;

extern uint8_t pig_room, pig_health, pig_boss_phase, pig_boss_action, pig_boss_ticks, pig_phase_time;
extern uint8_t pig_boss_x, pig_boss_y, pig_boss_left, pig_vine_tip, pig_guard_contact;
extern uint8_t pig_y, pig_left, pig_pose, pig_invincible, pig_fx, pig_fx_ticks;
extern uint8_t pig_outro, pig_door_open;
extern uint8_t pig_beat, pig_wave, pig_cause, pig_freeze, pig_encounter_live;
extern uint16_t pig_x, pig_camera;
extern int16_t pig_sweep_x, pig_pulse_x;
extern int8_t pig_exit_inset;
extern uint8_t pig_pulse_y, pig_pulse_left, pig_pulse_live, pig_boss_hp, pig_drop_x, pig_drop_y, pig_drop_target, pig_crouch;
extern uint16_t pig_waffle_x;
extern uint8_t pig_waffle_y;
extern PigEnemy pig_enemies[ENEMY_LIMIT];

typedef struct {
    uint8_t room;
    uint16_t width;
    const uint16_t *colors;
    const uint8_t *tiles, *columns;
    uint16_t tile_count;
    const uint8_t *variants;
} PigScene;
extern const PigScene pig_scenes[];
extern const uint16_t pig_widths[];
enum { PIG_NO_STRIP=255, PIG_NO_SWEEP=-16 };
extern uint8_t pig_strip;
extern uint8_t pig_dirty;

enum { WALL_IMPACT=18, WALL_BREAK=25, EXIT_CLEAR=36, DEFEAT_END=62 };
/* Story clock (frames since release), shared by gameplay and an independently
   selected First Run. Max falls, receives the line on her feet, then leaves. */
enum { RELEASE_END=232, RELEASE_LAND=32, RELEASE_RUN=112, RECAP_NO_HUD=255 };
void piggy_release_recap(void) BANKED;
uint8_t piggy_play(uint8_t entry) BANKED;
void pig_end_wall(void) BANKED;
void pig_load(void) BANKED;
uint8_t pig_intro(void) BANKED;
void pig_draw(void) BANKED;
void pig_hud_load(void) BANKED;
void pig_hud_draw(uint8_t old_health,uint8_t old_boss) BANKED;
void pig_cue(uint8_t cue) BANKED;
void pig_score_start(void) BANKED;
void pig_score(void) BANKED;

/* Launch knuckles on the 32-pixel punch cel. */
#define PUNCH_ROOT (pig_boss_left ? pig_boss_x - 13 : pig_boss_x + 14)

#endif
