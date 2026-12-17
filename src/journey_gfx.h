#ifndef MAX_JOURNEY_GFX_H
#define MAX_JOURNEY_GFX_H
#include "mind.h"
#include "tape.h"
extern uint8_t journey_crossing;
void journey_sky_shift(uint8_t old_view, uint8_t new_view, uint8_t scroll) BANKED;
#define DECLARE_PLATE(n) void journey_load_##n(uint8_t view) BANKED; void journey_light_##n(uint8_t fade) BANKED;
DECLARE_PLATE(0) DECLARE_PLATE(1) DECLARE_PLATE(2) DECLARE_PLATE(3)
DECLARE_PLATE(4) DECLARE_PLATE(5) DECLARE_PLATE(6) DECLARE_PLATE(7)
#endif
