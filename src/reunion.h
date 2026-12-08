#ifndef MAX_REUNION_H
#define MAX_REUNION_H
#include "game.h"

enum { REUNION_COMMON_BANK = 118, REUNION_FADE_STEPS = 22 };
typedef struct {
    uint8_t bank, ticks, tile_count;
    const uint8_t *data;
} ReunionCel;

extern const ReunionCel reunion_cels[];
extern const uint8_t reunion_credit_index, reunion_cel_count;
extern const uint8_t reunion_resident[], reunion_room_map[], reunion_resident_first, reunion_resident_second;
extern const uint16_t reunion_palette[];

void reunion_play(void) BANKED;
#endif
