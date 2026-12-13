#pragma bank 60
#include "opening_audio.h"
#include "score.h"
#include "campaign.h"

/* The little rising signature from the dedication returns on the
   cassette and at the end. The three voices enter one at a time. */
void dedication_music(uint8_t field){
    switch(field){
        case 4: grit(0x26,0x21);break;
        case 7: round_note(N_Eb4,211,SOFT); break;
        case 9: bell(N_Eb4,0x46);break;
        case 26: pluck(N_G4,0x37);break;
        case 43: bell(N_Bb4,0x45);break;
        case 56: round_note(N_Ab3,217,SOFT);break;
        case 60: pluck(N_G4,0x35);break;
        case 77: bell(N_C5,0x46);break;
        case 85: pluck(N_Eb4,0x34);break;
        case 104: round_note(N_Bb3,153,SOFT);break;
        case 113: bell(N_Bb4,0x34);break;
        case 124: pluck(N_G4,0x24);break;
    }
}

// Sixteen bars. Alternate answers on the second pass before the pickup.
enum { REST, C, D, Eb, F, G, Ab, Bb, c, d, eb, f, g };
static const uint16_t tone[]={0,N_C4,N_D4,N_Eb4,N_F4,N_G4,N_Ab4,N_Bb4,N_C5,N_D5,N_Eb5,N_F5,N_G5};
static const uint8_t melody[][16]={
    {Eb,0,G,0,Bb,0,0,G,0,0,c,0,0,0,Bb,0},
    {G,0,0,0,Eb,0,0,0,0,0,F,0,Eb,0,0,0},
    {D,0,0,Eb,0,0,G,0,0,0,Bb,0,0,D,0,0},
    {F,0,0,0,0,0,D,0,0,0,0,0,0,C,D,0},
    {Eb,0,G,0,Bb,0,0,G,0,0,c,0,0,Bb,0,G},
    {Ab,0,0,0,G,0,0,Eb,0,0,c,0,0,0,0,0},
    {Bb,0,0,0,G,0,0,D,0,0,F,0,0,Eb,0,0},
    {C,0,0,0,0,0,0,0,0,0,0,0,0,0,G,0},
    {c,0,0,0,Bb,0,0,G,0,0,Eb,0,0,F,0,G},
    {Ab,0,0,c,0,0,Eb,0,0,0,0,0,0,0,0,0},
    {Bb,0,0,G,0,0,Bb,0,0,d,0,0,Bb,0,0,0},
    {F,0,0,0,0,0,0,0,0,0,0,D,0,C,D,0}
};
static const uint8_t verse[16]={0,1,2,3,4,5,6,7,8,9,10,11,0,5,6,7};
static const uint16_t roots[8]={N_C4,N_Ab3,N_Eb4,N_Bb3,N_C4,N_Ab3,N_Bb3,N_C4};
static const uint16_t fifths[8]={N_G4,N_Eb4,N_Bb4,N_F4,N_G4,N_Eb4,N_F4,N_G4};
static const uint8_t answer[8][4]={
    {C,G,Eb,G},{C,Eb,Ab,Eb},{Eb,Bb,G,Bb},{D,F,Bb,F},
    {G,Eb,C,Eb},{Ab,Eb,C,Eb},{F,Bb,D,F},{Eb,G,c,G}
};
static uint8_t step,wait,key_tail;

void deck_start(void){step=wait=key_tail=0;}
void deck_tick(void){
    if(key_tail)--key_tail;
    if(wait){--wait;return;}
    wait=7;
    uint8_t bar=step>>4, chord=bar&7, i=step&15;
    uint8_t n=melody[verse[bar]][i];
    if(n)bell(tone[n],(i&1)?0x33:0x45);
    if(!key_tail && (i&3)==2)pluck(tone[answer[chord][i>>2]],0x23);
    switch(i){
        case 0:round_note(roots[chord],183,FULL);break;
        case 6:round_note(fifths[chord],55,SOFT);break;
        case 8:round_note(roots[chord],95,FULL);break;
        case 11:round_note(fifths[chord],114,SOFT);break;
    }
    if(!key_tail && bar && chord!=7){
        if((i&7)==4)grit(0x42,0x21);
        else if((i&3)==2 && (bar&3))grit(0x21,0x11);
    }
    ++step;
}

void deck_key(uint8_t kind){
    /* Leave a gap in the answering part for the switch or button.
       A locked choice has one low click. All remain edge-triggered. */
    key_tail=10;
    switch(kind){
        case KEY_MOVE: pluck(opening_cursor&1?N_G4:N_Bb4,0x32);break;
        case KEY_OPEN: pluck(N_C5,0x43);grit(0x27,0x21);break;
        case KEY_CLOSE:pluck(N_Eb4,0x33);grit(0x34,0x21);break;
        case KEY_MODE: pluck(course_assist==MODE_HARD?N_C5:
                             course_assist==MODE_EASY?N_Eb4:N_G4,0x43);break;
        case KEY_LOCKED:pluck(N_C3,0x32);grit(0x56,0x31);break;
        case KEY_PLAY:grit(0x36,0x42);pluck(N_G4,0x43);break;
    }
}
