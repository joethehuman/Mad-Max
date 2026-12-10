#ifndef STORM_LANDSCAPE_H
#define STORM_LANDSCAPE_H
#include "game.h"
void storm_sector_0(uint16_t col,uint8_t door,uint8_t edge,uint8_t *pairs) BANKED;
void storm_sector_1(uint16_t col,uint8_t door,uint8_t edge,uint8_t *pairs) BANKED;
void storm_sector_2(uint16_t col,uint8_t door,uint8_t edge,uint8_t *pairs) BANKED;
void storm_sector_3(uint16_t col,uint8_t door,uint8_t edge,uint8_t *pairs) BANKED;
void storm_sector_4(uint16_t col,uint8_t door,uint8_t edge,uint8_t *pairs) BANKED;
void storm_sector_5(uint16_t col,uint8_t door,uint8_t edge,uint8_t *pairs) BANKED;
void storm_sector_6(uint16_t col,uint8_t door,uint8_t edge,uint8_t *pairs) BANKED;
void storm_sector_7(uint16_t col,uint8_t door,uint8_t edge,uint8_t *pairs) BANKED;
void storm_sector_8(uint16_t col,uint8_t door,uint8_t edge,uint8_t *pairs) BANKED;
void storm_sector_9(uint16_t col,uint8_t door,uint8_t edge,uint8_t *pairs) BANKED;
void storm_edge_0(uint16_t world,uint8_t *attrs) BANKED;
void storm_edge_1(uint16_t world,uint8_t *attrs) BANKED;
void storm_edge_2(uint16_t world,uint8_t *attrs) BANKED;
void storm_edge_3(uint16_t world,uint8_t *attrs) BANKED;
void storm_edge_4(uint16_t world,uint8_t *attrs) BANKED;
void storm_edge_5(uint16_t world,uint8_t *attrs) BANKED;
void storm_edge_6(uint16_t world,uint8_t *attrs) BANKED;
void storm_edge_7(uint16_t world,uint8_t *attrs) BANKED;
void storm_edge_8(uint16_t world,uint8_t *attrs) BANKED;
void storm_edge_9(uint16_t world,uint8_t *attrs) BANKED;
void storm_roll(uint8_t age) BANKED;
void storm_surfaces(void) BANKED;
#endif
