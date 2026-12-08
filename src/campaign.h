#ifndef MAX_CAMPAIGN_H
#define MAX_CAMPAIGN_H
#include "game.h"

enum { SAVE_SLOTS = 2, TRACK_COUNT = 6, PLAYABLE_TRACKS = 2, FIRST_RUN_TRACK = 4, VECNA_TRACK = 5, FINAL_RUN_TRACK = 6 };
typedef struct {
    uint8_t occupied, cleared, ride_mark, room, y;
    uint16_t x, flags;
    uint8_t vecna_room, vecna_progress, vecna_stop, first_run_clear;
} SaveGame;
extern SaveGame saves[SAVE_SLOTS];
extern uint8_t active_slot;

void saves_load(void) BANKED;
uint8_t save_create(uint8_t slot) BANKED;
void save_erase(uint8_t slot) BANKED;
void save_ride(uint8_t next_mark) BANKED;
void save_ride_clear(void) BANKED;
void save_first_run_clear(void) BANKED;
uint8_t save_track_clear(uint8_t track) BANKED;
#ifdef CHAPTER_SIX_REVIEW
uint8_t save_final_review(uint8_t slot) BANKED;
#endif
void save_mind(uint8_t room, uint16_t x, uint8_t y) BANKED;

enum { DEDICATION, MAIN_MENU, NEW_SLOT, CONTINUE_SLOT, SLOT_MENU, TRACK_LIST, BUILD_END, ERASE_SLOT };
void opening_dedication(void) BANKED;
uint8_t opening_menu(uint8_t first_page) BANKED;
void opening_background(const Shot *shot, const uint16_t *colors);
uint8_t font_id(char c);
#endif
