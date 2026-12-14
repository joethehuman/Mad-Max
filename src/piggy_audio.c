#pragma bank 144
#include "piggy.h"
#include "mind.h"
#include "score.h"

static uint8_t sound_hold,answer,focus;
/* Reserve pulse 1 for attacks, tells and catches. A held B can brush
   across the accompaniment without restarting the melody or the bass. */
static void strike(uint16_t pitch,uint8_t env,uint8_t sweep){
    NR10_REG=sweep;NR11_REG=0x80;NR12_REG=env;
    NR13_REG=pitch;NR14_REG=0x80|(pitch>>8);
}
void pig_cue(uint8_t cue) BANKED {
    if((cue==CUE_SHOVE || cue==CUE_JUMP) && sound_hold)return;
    sound_hold=9;focus=0;
    switch(cue){
    case CUE_JUMP:strike(N_Ab4,0x32,0x36);break;
    case CUE_SHOVE:
        grit(0x32,0x32);strike(N_C4,0x31,0x1c);
        sound_hold=14;break;
    case CUE_FOCUS:
        /* Rising two-note opening. A real hit can cut the answer short. */
        bell(N_A4,0x52);sound_hold=14;focus=1;break;
    case CUE_DEFLECT:
        grit(0x14,0x32);strike(N_E5,0x42,0x29);break;
    case CUE_STRIKE:
        grit(0x53,0x73);strike(N_E3,0x73,0x1c);sound_hold=12;break;
    case CUE_CATCH:bell(N_B4,0x54);break;
    case CUE_THROW:grit(0x22,0x52);strike(N_Gb4,0x52,0x1d);break;
    case CUE_HIT:grit(0x43,0x53);strike(N_Gb3,0x52,0x1c);break;
    case CUE_DAMAGE:grit(0x64,0x73);strike(N_D3,0x64,0x2d);sound_hold=14;break;
    case CUE_TELL:bell(N_E3,0x65);sound_hold=14;break;
    case CUE_BREAK:bell(N_A4,0x55);grit(0x54,0x53);break;
    case CUE_DOOR:bell(N_E4,0x45);break;
    case CUE_DEFEAT:grit(0x54,0x64);strike(N_E3,0x54,0x2d);break;
    case CUE_WAFFLE:bell(N_C5,0x55);break;
    case CUE_VINE_PUNCH:grit(0x62,0x73);strike(N_C3,0x62,0x1c);break;
    default:grit(0x17,0x43);bell(N_Ab3,0x43);break;
    }
}

void pig_score(void) BANKED {
    /* The house theme turns into a driving, syncopated gym figure.
       Keep the beat through a flurry of throws, even in the ballroom. */
    static const uint16_t hall[]={N_C4,0,0,N_Bb3,0,0,N_E4,0,N_E3,0,0,0,N_Ab3,0,0,0};
    static const uint16_t fight[][16]={
        {N_Ab3,0,N_D4,0,N_Gb3,0,N_E3,0,N_Bb3,0,N_D4,0,N_Gb3,0,N_Gb4,0},
        {N_Ab3,0,N_D4,0,0,N_Gb3,N_E3,0,N_Bb3,0,0,N_D4,0,N_B3,N_Ab3,0},
        {N_E4,0,0,N_D4,0,N_B3,0,0,N_Gb4,0,N_E4,0,0,N_D4,0,0},
        {N_B3,0,0,N_A3,0,N_Ab3,N_E3,0,N_Gb3,0,0,0,0,N_B3,0,N_D4}
    };
    static const uint16_t bass[][4]={
        {N_C4,N_D4,N_E4,N_Gb4},{N_Ab3,N_D4,N_E4,N_B3},
        {N_E4,N_B3,N_Gb4,N_D4},{N_E4,N_Ab3,N_Gb3,N_B3}
    };
    uint8_t active=pig_encounter_live || pig_room==BALLROOM;
    if(sound_hold && --sound_hold==7 && focus && pig_boss_action==BOSS_OPEN)
        bell(N_E5,0x43);
    if(pig_beat&(active?7:15))return;
    uint8_t i=(pig_beat>>(active?3:4))&15;
    if(!i)answer=(answer+1)&3;
    uint16_t n=active?fight[answer][i]:hall[i];
    if(n)pluck(n,active?0x44:0x34);
    uint16_t root=bass[active?answer:0][i>>2];
    if(!(i&3))round_note(root,active?99:209,FULL);
    if(active && (i&3)==3)round_note(root,30,SOFT);
}
