#ifndef MAD_MAX_TAPE_H
#define MAD_MAX_TAPE_H
#include "game.h"

enum { TAPE_MUSIC_ROOM, TAPE_MUSIC_ROCK, TAPE_MUSIC_OPENING, TAPE_MUSIC_STORM, TAPE_MUSIC_NEAR };

typedef struct {
    uint16_t count;
    const uint8_t *patterns, *tiles, *attrs;
    const uint16_t *colors;
} TapePlate;
extern const TapePlate bedside_plate, boulders_plate;

/* Hide the old shot during a color LCD transfer without blanking the panel. */
void tape_dim_display(void) NONBANKED;
/* Transfer 1–128 aligned patterns. The caller holds the source ROM bank. */
void tape_copy_tile_block(uint16_t address, const uint8_t *data, uint8_t count) NONBANKED;

/* Called directly from the lit Chapter 5 threshold. Leaves the cassette playing. */
void tape_handoff(void) BANKED;
void tape_music_begin(void) BANKED;
uint8_t tape_music_tick(uint8_t distance) BANKED;
void tape_music_end(void) BANKED;

#endif
