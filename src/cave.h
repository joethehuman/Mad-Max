#ifndef MAX_CAVE_H
#define MAX_CAVE_H
#include "game.h"

void cave_play(uint8_t from_opening) BANKED;
void cave_handoff_to_vecna(uint8_t replay) BANKED;

typedef struct {
    uint8_t bank;
    const uint8_t *patterns;
    const uint8_t *maps;
    const uint16_t *colors;
} CaveArt;

void cave_load_patterns(const CaveArt *art) NONBANKED;
void cave_load_rows(const CaveArt *art, uint8_t frame, uint8_t high,
                    uint8_t row, uint8_t rows) NONBANKED;
#endif
