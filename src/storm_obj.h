#ifndef STORM_OBJ_H
#define STORM_OBJ_H
#include <stdint.h>
/* This direct call executes in mapped ROM bank 111, including the
   fixed-bank reveal helper called by that course. */
void storm_draw_max(uint8_t pose,uint8_t x,uint8_t y,uint8_t scroll);
#endif
