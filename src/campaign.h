#ifndef MAX_CAMPAIGN_H
#define MAX_CAMPAIGN_H
#include "game.h"

enum { SAVE_SLOTS = 2, TRACK_COUNT = 6, PLAYABLE_TRACKS = 4 };
typedef struct {
    uint8_t occupied, cleared, ride_mark, room, y;
    uint16_t x, flags;
} SaveGame;
extern SaveGame saves[SAVE_SLOTS];
extern uint8_t active_slot;

void saves_load(void) BANKED;
uint8_t save_create(uint8_t slot) BANKED;
void save_erase(uint8_t slot) BANKED;
void save_ride(uint8_t next_mark) BANKED;
void save_ride_clear(void) BANKED;
void save_mind(uint8_t room, uint16_t x, uint8_t y) BANKED;
enum { PIG_GYM_SAVE = 8192, PIG_SHORTCUT_SAVE = 16384 };
void save_piggy(uint16_t flags, uint8_t complete) BANKED;
extern uint8_t resume_track;

enum { DEDICATION, MAIN_MENU, NEW_SLOT, CONTINUE_SLOT, SLOT_MENU, TRACK_LIST, BUILD_END, ERASE_SLOT };
void opening_dedication(void) BANKED;
uint8_t opening_menu(uint8_t first_page) BANKED;
void opening_background(const Shot *shot, const uint16_t *colors);
uint8_t font_id(char c);
#endif
