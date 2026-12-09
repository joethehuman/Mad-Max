#pragma bank 59
#include "mind_boards.h"
/* A sparse school motif leaves the relay click and the latch tone audible. */
static uint8_t phase,wait,ring;
void mind_sound(uint8_t cue) BANKED {
    ring=12;
    if(cue==3)chime(8);
    else grit(0x13,0x41);
}
void mind_music(void) BANKED {
    static const uint16_t phrase[]={1602,0,1417,0,0,1253,0,0,1547,0,1339,0,0,1155,0,0};
    if(ring)--ring;
    if(wait){--wait;return;}
    wait=mind_room==DANCE_GYM?16:22;
    uint16_t f=phrase[phase++ & 15];
    if(f&&!ring){NR21_REG=0x80;NR22_REG=0x33;NR23_REG=f;NR24_REG=0x80|(f>>8);}
}
