#ifndef MOTION_VIDEO_H
#define MOTION_VIDEO_H
#include "game.h"

/* One rising edge per physical press, including taps completed while a
   scenery transfer or a cartridge journal commit was in progress. */
extern uint8_t action_hit;
void action_start(void);
void action_end(void);
uint8_t action_read(void);

/* Copy to an unused slot. Both addresses must be tile-aligned and stable
   until return. The CGB runs at double speed throughout gameplay. */
void stream_tiles(const uint8_t *source,uint16_t destination,uint8_t tiles);

extern const uint8_t *pattern_base;
void gather_tiles(const uint16_t *offsets,uint8_t *destination,uint8_t count);
#endif
