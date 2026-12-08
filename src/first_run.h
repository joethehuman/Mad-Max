#ifndef FIRST_RUN_H
#define FIRST_RUN_H
#include "game.h"

enum { FIRST_RUN_EXIT, FIRST_RUN_OPENING_REACHED };

/* Chapter 3 calls this with 0 after Eleven's cue. The track list supplies the
   Snow Ball entry beat when launching First Run as its own playable track. */
uint8_t first_run_play(uint8_t snow_ball_intro) BANKED;

enum { FINAL_RUN_EXIT, FINAL_RUN_REUNION };
/* The reunion takes over the live tape cue on success. */
uint8_t final_run_play(void) BANKED;
uint8_t final_run_play_from_tape(void) BANKED;

#endif
