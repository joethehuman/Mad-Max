#ifndef STORY_FILM_H
#define STORY_FILM_H
#include <gb/gb.h>
enum { STORY_CEMETERY, STORY_SNOW_BALL, STORY_RELEASE, STORY_CAPTURE,
       STORY_TAPE, STORY_REUNION, STORY_SCHOOL, STORY_COUNT };
/* A playback option, never a separate film or score. */
enum { STORY_SNOW_REPLAY=0x80 | STORY_SNOW_BALL };
/* A fresh edge can shorten only those original scenes that allowed it. */
uint8_t story_play(uint8_t scene, uint8_t skip_keys, uint8_t skip_after) BANKED;
extern volatile uint8_t story_active, story_cel, story_fade;
extern volatile uint16_t story_elapsed;
void picture_score(uint8_t scene,uint16_t length);
void tape_picture_audio(uint16_t tick) BANKED;
#endif
