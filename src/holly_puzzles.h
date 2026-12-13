#ifndef MAX_HOLLY_PUZZLES_H
#define MAX_HOLLY_PUZZLES_H
#include "game.h"

enum { HOLLY_BOARD_NONE, HOLLY_BOARD_CLOCK, HOLLY_BOARD_SCOPE, HOLLY_BOARD_ROCKS };
extern volatile uint8_t holly_board;
enum { MORE_DIALOGUE, LAST_PAGE };
uint8_t holly_wait(uint8_t last_page) BANKED;
void journey_music(void) BANKED;
uint8_t holly_clock(void) BANKED;
uint8_t holly_scope(uint8_t aligned) BANKED;
uint8_t holly_rocks(void) BANKED;
#endif
