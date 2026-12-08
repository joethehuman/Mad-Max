#ifndef MAX_VECNA_H
#define MAX_VECNA_H

#include "game.h"

enum { VECNA_TITLE, VECNA_THRESHOLD };
enum { VECNA_CAVE, VECNA_SCHOOL, VECNA_PLAYGROUND, VECNA_RIM, VECNA_LADDER, VECNA_MINE, VECNA_ROOM_COUNT };
enum { VECNA_CAVE_OPEN=1, VECNA_SCHOOL_OPEN=2, VECNA_WHEEL_OPEN=4, VECNA_SHAFT_OPEN=8,
       VECNA_DOOR_HELD=16, VECNA_WHEEL_HELD=32 };
enum { VECNA_STOPS=4 };

typedef struct {
    const uint8_t *patterns;
    const uint8_t *maps;
    const uint16_t *palettes;
    uint16_t count;
    uint8_t bank;
} MemoryPlate;
extern const MemoryPlate vecna_plates[];
extern const uint8_t holly_tiles[];
BANKREF_EXTERN(holly_tiles)

uint8_t vecna_play(uint8_t resume) BANKED;
void vecna_draw_threshold(void) BANKED;
void save_vecna(uint8_t room, uint8_t progress, uint8_t stop) BANKED;

#endif
