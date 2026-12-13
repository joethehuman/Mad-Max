#include "game.h"
#include "score.h"
#include "motion_video.h"

static const uint16_t pitch[]={0,N_C3,N_D3,N_E3,N_Gb3,N_Ab3,N_Bb3,N_C4,
    N_D4,N_E4,N_Gb4,N_Ab4,N_A4,N_B4,N_C5,N_D5,N_E5,N_Gb5};
static uint8_t beat,wait,phrase;

/* A zero envelope disconnects a DAC, causing a step in the output.
   Keep the DACs biased instead. Trigger a silent note with a length of
   1/256 second, too short for its rising envelope to sound. */
void rest_bell(void){
    APU_WRITE(NR11_REG,0x3f);
    APU_WRITE(NR12_REG,0x08);
    APU_WRITE(NR14_REG,0xc0);
}
void silence(void){
    rest_bell();
    APU_WRITE(NR21_REG,0x3f);
    APU_WRITE(NR22_REG,0x08);
    APU_WRITE(NR24_REG,0xc0);
    APU_WRITE(NR32_REG,0);
    APU_WRITE(NR41_REG,0x3f);
    APU_WRITE(NR42_REG,0x08);
    APU_WRITE(NR44_REG,0xc0);
}
void audio_init(void){
    /* Rounded attack with second and third partials for a small speaker.
       Only program wave RAM at boot, with the channel disconnected. */
    static const uint8_t reed[]={
        0x00,0x24,0x68,0xab,0xbc,0xcd,0xde,0xef,
        0xff,0xee,0xdd,0xcc,0xbb,0xa8,0x64,0x20
    };
    NR52_REG=0x80;NR50_REG=0;NR51_REG=0;NR30_REG=0;
    for(uint8_t i=0;i<16;i++)((volatile uint8_t *)0xff30)[i]=reed[i];
    /* Route both channels now. Leave the wave DAC disconnected until
       opening_dedication has drawn the first frame. */
    NR51_REG=0xff;
}
void round_note(uint16_t hz,uint8_t length,uint8_t level){
    APU_WRITE(NR31_REG,0-length);
    APU_WRITE(NR32_REG,level);
    APU_WRITE(NR33_REG,hz);
    APU_WRITE(NR34_REG,0xc0|(hz>>8));
}
void bell(uint16_t hz,uint8_t env){
    APU_WRITE(NR10_REG,0);
    APU_WRITE(NR11_REG,0x80);
    APU_WRITE(NR12_REG,env);
    APU_WRITE(NR13_REG,hz);
    APU_WRITE(NR14_REG,0x80|(hz>>8));
}
void pluck(uint16_t hz,uint8_t env){
    APU_WRITE(NR21_REG,0x40);
    APU_WRITE(NR22_REG,env);
    APU_WRITE(NR23_REG,hz);
    APU_WRITE(NR24_REG,0x80|(hz>>8));
}
void grit(uint8_t reg,uint8_t level){
    APU_WRITE(NR41_REG,0x28);
    APU_WRITE(NR42_REG,level);
    APU_WRITE(NR43_REG,reg);
    APU_WRITE(NR44_REG,0xc0);
}
void chime(uint8_t n){pluck(pitch[n],0x45);bell(pitch[n+6],0x44);}

void music(uint8_t area){
    /* Keep the original three districts, skating tempo and answering
       phrases. The bass moves while the hook rests. Wheels own noise. */
    static const uint8_t hooks[][16]={
        {8,0,11,0,13,11,0,8,7,0,0,5,0,7,0,0},
        {11,13,0,14,0,13,11,0,8,0,11,0,7,0,0,0},
        {8,0,0,0,7,0,5,0,6,0,0,0,0,0,0,0},
        {13,0,11,0,8,0,7,0,5,0,7,0,8,0,0,0}
    };
    static const uint16_t harmony[4][4]={
        {N_E4,N_E4,N_Ab3,N_C4},{N_E4,N_Ab3,N_Bb3,N_C4},
        {N_D4,N_Ab3,N_G3,N_G3},{N_E4,N_D4,N_Ab3,N_C4}
    };
    uint8_t elapsed=action_fields;
    if(wait>=elapsed){wait-=elapsed;return;}
    uint8_t length=area==2?23:area==1?17+(beat&1):17;
    uint8_t used=elapsed-wait;
    wait=length-(used<=length?used:1);
    uint8_t section=(phrase&3)==3 && area!=2?3:area;
    uint8_t n=hooks[section][beat];
    if(n)bell(pitch[n],area==2?0x34:0x45);
    uint16_t root=harmony[section][beat>>2];
    if(!(beat&3))round_note(root,area==2?183:113,FULL);
    if((beat&3)==2 && area!=2)round_note(root,46,SOFT);
    if((beat&3)==1 && area!=2)pluck(root,0x33);
    if((beat&7)==6 && area!=2)pluck(beat==6?N_B4:N_E4,0x22);
    if(area==2 && (beat&7)==3)pluck(N_D4,0x23);
    beat=(beat+1)&15;
    if(!beat)++phrase;
}

void pause_sound(uint8_t resume){
    silence();
    grit(0x34,0x21);
    pluck(resume?N_G4:N_C4,0x43);
}
