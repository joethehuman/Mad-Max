#ifndef MAX_HOLLY_BOARD_ART_H
#define MAX_HOLLY_BOARD_ART_H
#include "game.h"

enum { STONE_WALL, STONE_WALL_ALT, STONE_FLOOR, STONE_BOULDER, STONE_CAP, STONE_HOLE, STONE_PLAYER };
void holly_lid_load(void) BANKED;
void holly_dial(uint8_t wheel, uint8_t value, uint8_t selected) BANKED;
void holly_last_try(const uint8_t *wheel, uint8_t exact, uint8_t misplaced) BANKED;
void holly_drawer_row(uint8_t row) BANKED;
void holly_stones_load(void) BANKED;
void holly_stone_draw(uint8_t cell, uint8_t tile) BANKED;
void holly_zoom_one(uint8_t load, uint8_t pan) BANKED;
void holly_confirm_view(uint8_t load, uint8_t pan) BANKED;
void holly_zoom_two(uint8_t load, uint8_t pan) BANKED;
void holly_zoom_three(uint8_t load, uint8_t pan) BANKED;
#endif
