#ifndef MAD_MAX_BOARDS_H
#define MAD_MAX_BOARDS_H
#include "mind.h"
#include "campaign.h"
#include "puzzle_ids.h"
enum { FOYER=1, TICKETS, TROPHIES, ART_ROOM, PHOTOS, BACKSTAGE, DANCE_GYM, BOARD_COUNT=7 };
enum { PIT_MOUTH, TRESTLE, ORE, HAUL, TIPPLE, CROSSING, DRUM, DEEP_SHAFT, MINE_ROOMS };
enum { TOP_NEAR, TOP_FAR, FOOT_PORT };
extern uint8_t mirror_record[SAVE_SLOTS+1][BOARD_COUNT];
extern uint8_t school_faces[BOARD_COUNT];
extern uint8_t school_latches[BOARD_COUNT];
void puzzle_scene(uint8_t theme) BANKED;
void puzzle_show(uint8_t theme) BANKED;
void puzzle_tile(uint8_t x,uint8_t y,uint8_t tile,uint8_t ink) BANKED;
void puzzle_flush(void) BANKED;
void school_load(void) BANKED;
void school_turn(uint8_t i) BANKED;
uint8_t school_stand(void) BANKED;
uint8_t school_blocked(uint8_t x,uint8_t feet) BANKED;
uint8_t school_exit(void) BANKED;
void school_restore(uint8_t resume) BANKED;
void school_save(void) BANKED;
#endif
