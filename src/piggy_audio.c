#pragma bank 144
#include "piggy.h"
#include "mind.h"

static uint8_t sound_hold;
static const uint16_t pitch[]={850,1046,1155,1253,1339,1417,1486,1547,1602,1650,1694,1732,1750,1775,1798};
static void lead(uint8_t n, uint8_t env) {
    uint16_t f=pitch[n];
    NR10_REG=0;NR11_REG=0x40;NR12_REG=env;NR13_REG=f;NR14_REG=0x80|(f>>8);
}
static void bass(uint8_t n, uint8_t env) {
    uint16_t f=pitch[n];
    NR21_REG=0x80;NR22_REG=env;NR23_REG=f;NR24_REG=0x80|(f>>8);
}
void pig_cue(uint8_t cue) BANKED {
    /* Repeated waves must leave the opening, tell and impact audible. */
    if(cue==CUE_SHOVE && sound_hold)return;
    sound_hold=9;
    switch(cue) {
    case CUE_JUMP:lead(11,0x32);break;
    case CUE_SHOVE:grit(0x32,0x84);lead(7,0x63);break;
    case CUE_FOCUS:lead(12,0x73);break;
    case CUE_CATCH:lead(13,0x83);break;
    case CUE_THROW:grit(0x22,0x84);lead(10,0x72);break;
    case CUE_HIT:grit(0x43,0x93);bass(4,0x72);break;
    case CUE_DAMAGE:grit(0x64,0xa4);lead(2,0x83);break;
    case CUE_TELL:lead(3,0x54);break;
    case CUE_BREAK:chime(6);grit(0x54,0x83);break;
    case CUE_DOOR:chime(3);break;
    case CUE_DEFEAT:grit(0x54,0x95);bass(3,0x83);break;
    case CUE_WAFFLE:chime(7);lead(14,0x63);break;
    case CUE_VINE_PUNCH:grit(0x62,0xb3);bass(1,0x92);break;
    default:grit(0x17,0x83);lead(5,0x53);break;
    }
}

void pig_score(void) BANKED {
    static const uint8_t hall[]={7,0,0,6,0,0,9,0,3,0,0,0,5,0,0,0};
    static const uint8_t fight[]={5,0,8,0,4,0,3,0,6,0,8,0,4,0,10,0};
    static const uint8_t escape[]={7,0,9,0,12,0,10,0,7,0,8,0,9,0,6,0};
    uint8_t active=pig_encounter_live || pig_room==BALLROOM;
    uint8_t mask=active?7:15;
    uint8_t pulse=(pig_beat>>(active?3:4))&15;
    if(sound_hold)--sound_hold;
    if(pig_beat&mask)return;
    const uint8_t *phrase=pig_room==FIRST_RUN?escape:active?fight:hall;
    if(phrase[pulse] && !sound_hold)lead(phrase[pulse],active?0x44:0x33);
    if(!(pulse&3))bass(1+(pulse>>2),active?0x63:0x42);
}
