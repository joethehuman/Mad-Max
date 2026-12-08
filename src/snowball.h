#ifndef MAX_SNOWBALL_H
#define MAX_SNOWBALL_H

#include "game.h"

typedef struct {
    uint8_t ticks, light, count;
    const uint8_t *objects;
} SnowFrame;

typedef struct {
    uint8_t bank;
    uint16_t address, size;
    const uint8_t *data;
} SnowUpload;

extern const SnowFrame snow_frames[];
extern const uint8_t snow_frame_count;
extern const SnowUpload snow_uploads[];
extern const uint8_t snow_gym_map[], snow_gym_attr[], snow_title_map[], snow_title_attr[];
extern const uint16_t snow_bg_pal[], snow_obj_pal[];

void snowball_film(void) BANKED;
void snowball_radio(uint8_t frame) BANKED;

#endif
