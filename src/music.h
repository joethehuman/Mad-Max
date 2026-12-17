#ifndef MAD_MAX_MUSIC_H
#define MAD_MAX_MUSIC_H

#include "game.h"
#include "score_ids.h"

typedef struct {
    uint16_t first, second, bass;
    uint8_t gate, drum;
} MusicRow;

/* A request takes effect at the next bar. Use music_start for a hard
   picture cut, a fresh entrance or a retry. A sound effect owns the
   indicated channel until its guard expires, even during a pitch bend. */
extern uint8_t music_request;
extern uint8_t hold_first, hold_second, hold_noise;
void music_start(uint8_t cue) BANKED;
void music_tick(void) BANKED;
void music_resync(void) BANKED;

#endif
