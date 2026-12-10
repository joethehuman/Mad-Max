#ifndef STORY_APU_H
#define STORY_APU_H
#include <gb/gb.h>
extern uint8_t story_recording;
void story_log_register(uint8_t reg, uint8_t value) NONBANKED;
/* The native composer can emit directly to the APU or prepare the same
   ordered writes ahead of cycle-timed palette playback. */
#define APU_WRITE(reg, value) do { \
    uint8_t apu_value = (uint8_t)(value); \
    if (story_recording) story_log_register((uint8_t)(uint16_t)&(reg), apu_value); \
    else (reg) = apu_value; \
} while (0)
#endif
