#ifndef MAX_HOLLY_BOARD_ART_H
#define MAX_HOLLY_BOARD_ART_H
#include "game.h"

void holly_lid_light(void) BANKED;
void holly_stones_light(void) BANKED;
void holly_lid_load(void) BANKED;
void holly_dial(uint8_t wheel, uint8_t value, uint8_t selected) BANKED;
void holly_last_try(const uint8_t *wheel, uint8_t exact, uint8_t misplaced) BANKED;
void holly_drawer_row(uint8_t row) BANKED;
void holly_stones_load(void) BANKED;
void holly_shaft_light(uint8_t bright) BANKED;
enum { SCOPE_LOAD=255 };
void holly_zoom_one(uint8_t page, uint8_t pan) BANKED;
void holly_confirm_view(uint8_t blocked) BANKED;
void holly_zoom_two(uint8_t page, uint8_t pan) BANKED;
void holly_zoom_three(uint8_t page, uint8_t pan) BANKED;
#endif
