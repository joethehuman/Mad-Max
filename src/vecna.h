#ifndef MAX_VECNA_H
#define MAX_VECNA_H

#include "game.h"

enum { VECNA_TITLE, VECNA_THRESHOLD };
enum { VECNA_CAVE, VECNA_SCHOOL, VECNA_PLAYGROUND, VECNA_RIM, VECNA_LADDER, VECNA_MINE, VECNA_ROOM_COUNT };
enum { VECNA_CAVE_OPEN=1, VECNA_SCHOOL_OPEN=2, VECNA_WHEEL_OPEN=4, VECNA_SHAFT_OPEN=8,
       VECNA_DOOR_HELD=16, VECNA_WHEEL_HELD=32 };
enum { VECNA_STOPS=4 };
/* New journal fields are independent of the historical mine room IDs above. */
enum { JOURNEY_SHELTER, JOURNEY_WOODS, JOURNEY_CREEK, JOURNEY_HOUSE, JOURNEY_SHELF,
       JOURNEY_BARRENS, JOURNEY_CAVE, JOURNEY_BOTTOM, JOURNEY_ROOMS };
enum { J_TALKED=1, J_SCOPE=2, J_SIGHT=4, J_OPEN=8 };
enum { JOURNEY_LEFT, JOURNEY_RIGHT, JOURNEY_FEATURE };

typedef struct {
    const uint8_t *patterns;
    const uint8_t *maps;
    const uint16_t *palettes;
    uint16_t count;
    uint8_t bank;
} MemoryPlate;
extern const MemoryPlate vecna_plates[];
enum { H_IDLE, H_DOOR, H_BRAKE, H_CLIMB, H_STEP, H_PASS, H_CLIMB_ALT, HOLLY_CELS };
enum { HOLLY_OAM=24 };
extern uint8_t vecna_room;
extern const uint8_t holly_tiles[], holly_tile_count[], holly_parts[], holly_offsets[];
extern const uint16_t journey_obj_colors[];
void vecna_load_holly(void) BANKED;
void stage_holly(int16_t x, uint8_t feet, uint8_t pose, uint8_t left) BANKED;
void journey_draw_max(uint8_t pose, uint8_t x, uint8_t y, uint8_t scroll) BANKED;
uint8_t holly_walk_pose(uint8_t phase) NONBANKED;
BANKREF_EXTERN(holly_tiles)

uint8_t vecna_play(uint8_t resume) BANKED;
void vecna_prepare_threshold(void) BANKED;
void vecna_draw_threshold(void) BANKED;
void save_vecna(uint8_t room, uint8_t progress, uint8_t stop) BANKED;

#endif
