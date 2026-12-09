#pragma bank 59
#include "mind_maze.h"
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
    uint8_t step=phase++ & 15;
    wait=mind_room==MAZE_DANCE?16:mind_room>=MAZE_LOBBY?19:22;
    /* The same case ticks at all three heights of the clock hall. */
    if((mind_room==MAZE_HALL || mind_room==MAZE_WEST ||
        mind_room==MAZE_RAFTERS || mind_room==MAZE_EAST)
       && !(step&3) && !ring)grit((step&4)?0x17:0x27,0x31);
    uint16_t f=phrase[step];
    if(f&&!ring){NR21_REG=0x80;NR22_REG=0x33;NR23_REG=f;NR24_REG=0x80|(f>>8);}
}
