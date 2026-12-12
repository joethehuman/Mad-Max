#ifndef SKATE_H
#define SKATE_H
#include "mind.h"

enum {TITLE,RIDE,PAUSED,CRASH,TRANCE=5,FILM,WAKE,END};
enum {COAST=43,PUSH,EXTEND,SETTLE,TUCK,OLLIE,BRAKE};
enum { BIRD_AWAY, BIRD_HIT, BIRD_PASSING, BIRD_SWEEP };
uint8_t road_bird_step(uint16_t encounter,uint16_t rider,uint8_t feet,uint8_t tucked) BANKED;
extern volatile uint8_t mark;
extern volatile uint16_t world_x,camera;
extern uint8_t z,air,ride_anchor;
extern uint16_t timer;
uint8_t road_height(uint16_t x) BANKED;
uint8_t pavement(void);
void road_column(uint16_t col);
void begin_ride(uint8_t show_tutorial) BANKED;
void ride(uint8_t buttons,uint8_t hits) BANKED;
uint8_t skate_pose(uint8_t buttons) BANKED;
void skate_follow(void) BANKED;
void skate_crash_tick(void) BANKED;

#endif
