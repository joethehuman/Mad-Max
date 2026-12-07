#pragma bank 59
#include "mind.h"
#include <string.h>
/* Adapted from Moonwake's two-slot SRAM writer and CRC-CCITT routine.
   MIT, copyright 2026 sdiaoune. See licenses/Moonwake-MIT.txt. */
uint8_t mind_saved_room,mind_saved_y,mind_has_save;
uint16_t mind_saved_x;
static uint16_t sequence;
static uint8_t current_slot;
static const uint16_t nibble[]={0,0x1021,0x2042,0x3063,0x4084,0x50a5,0x60c6,0x70e7,0x8108,0x9129,0xa14a,0xb16b,0xc18c,0xd1ad,0xe1ce,0xf1ef};
static uint16_t crc(const uint8_t *p){
    uint16_t c=0xffff;
    for(uint8_t i=1;i<12;i++){c^=(uint16_t)p[i]<<8;c=(c<<4)^nibble[c>>12];c=(c<<4)^nibble[c>>12];}
    return c;
}
static uint16_t word(const uint8_t *p){return p[0]|((uint16_t)p[1]<<8);}
static void put(uint8_t *p,uint16_t v){p[0]=v;p[1]=v>>8;}
static uint8_t valid(const uint8_t *p){return p[0]=='M'&&p[1]=='X'&&p[2]==2&&p[5]<=HATCH&&word(p+6)<mind_width[p[5]]&&crc(p)==word(p+12);}
void save_load(void) BANKED {
    uint8_t slot[2][14];ENABLE_RAM;SWITCH_RAM(0);
    memcpy(slot[0],(const void *)0xa000,14);memcpy(slot[1],(const void *)0xa020,14);DISABLE_RAM;
    uint8_t a=valid(slot[0]),b=valid(slot[1]);mind_has_save=a||b;
    if(!mind_has_save){sequence=0;current_slot=0;mind_flags=0;return;}
    current_slot=b&&(!a||(int16_t)(word(slot[1]+3)-word(slot[0]+3))>0);
    const uint8_t *p=slot[current_slot];sequence=word(p+3);mind_saved_room=p[5];mind_saved_x=word(p+6);mind_saved_y=p[10]?p[10]:116;mind_flags=word(p+8);
}
void save_write(uint8_t room,uint16_t x,uint8_t y) BANKED {
    uint8_t p[14]={0};p[0]='M';p[1]='X';p[2]=2;put(p+3,++sequence);p[5]=room;put(p+6,x);put(p+8,mind_flags);p[10]=y;put(p+12,crc(p));
    current_slot^=1;ENABLE_RAM;SWITCH_RAM(0);
    volatile uint8_t *to=(volatile uint8_t *)(current_slot?0xa020:0xa000);
    to[0]=0;for(uint8_t i=1;i<14;i++)to[i]=p[i];to[0]=p[0];DISABLE_RAM;
    mind_saved_room=room;mind_saved_x=x;mind_saved_y=y;mind_has_save=1;
}
