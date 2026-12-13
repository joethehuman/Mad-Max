#ifndef STORM_LANDSCAPE_H
#define STORM_LANDSCAPE_H
#include "game.h"

/* Each storm district is independently addressable, including the six
   preceding columns sampled when the pursuit straddles two districts. */
typedef struct {
    const uint8_t *patterns;
    const uint16_t *cells, *opening;
    uint16_t start;
} StormSky;
enum { STORM_BODY_BANK=150, SKY_BANK=184, SKY_WIDTH=23 };
extern const uint8_t rolling[];
void storm_sky(uint8_t key,uint16_t world,uint8_t door,uint8_t *pairs);
void storm_edge(uint8_t key,uint16_t world,uint8_t *mix);
void storm_surfaces(void) BANKED;
#endif
