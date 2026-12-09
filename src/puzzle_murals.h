#ifndef PUZZLE_MURALS_H
#define PUZZLE_MURALS_H
#include "game.h"
#include <string.h>
typedef struct {
    const uint8_t *patterns,*map;
    const uint16_t *inks;
    uint8_t count;
} Mural;
extern uint8_t mural_map[320];
extern uint16_t mural_inks[4];
/* Runs in the bank of the selected painting. The font starts at signed ID
   208 in VRAM bank 1; the mural packer enforces that boundary. */
static inline void mural_upload(const Mural *m){
    memcpy(mural_map,m->map,sizeof(mural_map));
    memcpy(mural_inks,m->inks,sizeof(mural_inks));
    VBK_REG=1;
    if(m->count>128){
        set_bkg_data(0,128,m->patterns);
        set_bkg_data(128,m->count-128,m->patterns+2048);
    }else set_bkg_data(0,m->count,m->patterns);
    VBK_REG=0;
}
void mural_group_0(uint8_t index) BANKED;
void mural_group_1(uint8_t index) BANKED;
void mural_group_2(uint8_t index) BANKED;
void mural_group_3(uint8_t index) BANKED;
#endif
