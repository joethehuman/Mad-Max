#ifndef STORM_LANDSCAPE_H
#define STORM_LANDSCAPE_H
#include "game.h"
void storm_first_tiles(void) BANKED;
void storm_last_tiles(void) BANKED;
uint8_t storm_last_gate_tile(uint8_t i) BANKED;
void storm_first_column(uint16_t col,uint8_t sector,uint8_t door,uint8_t *pairs) BANKED;
void storm_last_column(uint16_t col,uint8_t sector,uint8_t door,uint8_t *pairs) BANKED;
#endif
