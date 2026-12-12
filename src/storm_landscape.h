#ifndef STORM_LANDSCAPE_H
#define STORM_LANDSCAPE_H
#include "game.h"

/* Sector files hold data only. Keep the ROM windows open just long
   enough to stream a hidden sky column or gather a storm silhouette. */
typedef struct {
    const uint8_t *sky,*inks,*opening,*door_inks;
} StormSky;
typedef struct {
    const uint8_t *bits,*inks;
    const uint16_t *offsets;
    uint16_t start;
} StormEdge;
enum { STORM_BODY_BANK=150, SKY_BANK=184, EDGE_BANK=168, SKY_WIDTH=23 };
extern const uint8_t rolling[];
void storm_sky(uint8_t key,uint16_t world,uint8_t door,uint8_t *pairs);
void storm_edge(uint8_t key,uint16_t world,uint8_t *mix,uint8_t *inks);
void storm_surfaces(void) BANKED;
#endif
