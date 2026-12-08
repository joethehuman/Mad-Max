#pragma bank 59
#include "mind.h"
static const uint16_t notes[]={0,1046,1155,1253,1339,1417,1486,1547,1602,1650,1694,1732,1750,1775,1798};
static uint8_t phase,cooldown,busy;
static void pulse(uint8_t n,uint8_t envelope){
    uint16_t f=notes[n];NR21_REG=0x80;NR22_REG=envelope;NR23_REG=f;NR24_REG=0x80|(f>>8);
}
void mind_sound(uint8_t cue) BANKED {
    busy=12;
    switch(cue){
    case 0:grit(0x25,0x41);pulse(9,0x52);break; // tape key
    case 1:pulse(3,0x82);grit(0x56,0x53);break; // ball
    case 2:pulse(9,0x72);grit(0x48,0xa2);break; // struck plate and Lucas's answer
    case 9:pulse(2,0x92);grit(0x68,0xa3);break; // clock's hollow imitation
    case 3:chime(8);break;
    case 4:grit(0x74,0xb3);pulse(1,0xa3);break;
    case 5:chime(4);break;
    case 6:pulse(12,0x71);grit(0x12,0x41);break;
    case 8:grit(0x13,0x41);break; // footlight relay
    default:grit(0x35,0x32);
    }
}
void mind_music(void) BANKED {
    static const uint8_t lost[]={8,0,5,0,0,3,0,0,7,0,0,4,0,0,2,0};
    static const uint8_t run[]={3,8,0,7,5,0,3,0,4,9,0,8,7,0,5,0};
    static const uint8_t friends[]={8,10,12,0,10,0,8,7,0,8,0,0,5,0,0,0};
    if(busy)--busy;
    if(cooldown){--cooldown;return;}
    uint8_t skating=mind_room>=SPLICE&&mind_room<=ROOF;
    cooldown=skating?10:mind_room==CONTACT?17:21;
    uint8_t n=(mind_room==CONTACT||mind_modal==3?friends:skating?run:lost)[phase&15];
    if(n&&!busy && (mind_room!=CLOCK || !mind_knocks))pulse(n,skating?0x42:0x33);
    ++phase;
}
