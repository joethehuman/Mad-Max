#pragma bank 59
#include "mind_maze.h"
#include "score.h"
#include "skate.h"

static uint8_t phase,wait,ring;
void mind_score_start(void) BANKED {
    phase=ring=0;
    wait=12;
}
void mind_sound(uint8_t cue) BANKED {
    ring=15;
    if(cue==3)chime(8);
    else grit(0x13,0x31);
}

/* A clock runs under the two descending tritones. Beyond the house
   its pulse is taken up by the dance band, two rooms away. */
void mind_music(void) BANKED {
    static const uint16_t house[][8]={
        {N_D4,0,N_Ab3,0,0,N_E3,0,0},{N_C4,0,N_Gb3,0,0,N_D3,0,0},
        {N_D4,0,0,N_Ab3,0,N_A3,0,N_E3},{0,N_C4,0,0,N_B3,0,0,0}
    };
    static const uint16_t school[][8]={
        {N_D4,0,N_F4,0,0,N_A4,0,0},{N_G4,0,N_F4,0,0,N_C4,0,0},
        {N_D4,0,0,N_F4,0,N_G4,0,N_A4},{0,N_E4,0,0,N_D4,0,0,0}
    };
    static const uint8_t verses[]={0,1,0,3,2,1,2,3};
    static const uint16_t cellar[]={N_D4,N_C4,N_B3,N_A3,N_D4,N_C4,N_G3,N_A3};
    static const uint16_t dance[]={N_D4,N_C4,N_Bb3,N_A3,N_D4,N_F4,N_C4,N_D4};
    if(ring)--ring;
    if(wait){--wait;return;}
    /* The first bar can begin on the cemetery card. Crossing into the
       playable graveyard leaves it running, even on a quick A press. */
    uint8_t room=chapter_state==END?MAZE_GRAVE:mind_room;
    uint8_t back=room>=MAZE_LOBBY;
    uint8_t step=phase&7,bar=(phase++>>3)&7;
    wait=room==MAZE_DANCE?16:back?19:22;
    if((room==MAZE_HALL || room==MAZE_WEST ||
        room==MAZE_RAFTERS || room==MAZE_EAST)
        && !(step&3) && !ring)grit((step&4)?0x17:0x27,0x21);
    uint16_t root=back?dance[bar]:cellar[bar];
    if(!step)round_note(root,228,SOFT);
    if(step==4 && (back || (bar&1)))round_note(root,143,SOFT);
    if(ring)return;
    uint16_t f=back?school[verses[bar]][step]:house[verses[bar]][step];
    if(f)pluck(f,back?0x35:0x36);
    if(step==6 && (bar&1))bell(back?N_A4:N_Eb4,0x25);
    if(step==3 && back && !(bar&1))bell(root,0x25);
}
