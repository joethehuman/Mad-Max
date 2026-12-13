#ifndef STORM_LANDSCAPE_H
#define STORM_LANDSCAPE_H
#include "game.h"

/* Each storm map is independently addressable, including the six
   preceding columns sampled when the pursuit straddles the page break. */
typedef struct {
    const uint16_t *cells, *opening;
    uint16_t start;
} StormSky;
enum { STORM_BODY_BANK=150, SKY_BANK=176, STORM_ART=184, SKY_WIDTH=23 };
extern const uint8_t rolling[];
void storm_sky(uint8_t key,uint16_t world,uint8_t door,uint8_t *pairs);
void storm_edge(uint8_t key,uint16_t world,uint8_t *mix);
void storm_surfaces(void) BANKED;
#endif
