#pragma bank 59
#include "mind_maze.h"
#include "score.h"
#include "skate.h"
#include "music.h"
#include "score_mind.inc"

static uint8_t room_cue(void){
    uint8_t r=chapter_state==END?MAZE_GRAVE:mind_room;
    if(r==MAZE_GRAVE)return MUSIC_WAKE;
    if(r==MAZE_BAND || r==MAZE_STAGE || r==MAZE_DANCE)return MUSIC_LAST_DANCE;
    if(r>=MAZE_LOBBY)return MUSIC_GYM_DOORS;
    if(r==MAZE_NURSERY || r==MAZE_ATTIC || r==MAZE_RAFTERS ||
       r==MAZE_EAST || r==MAZE_TRUNKS)return MUSIC_RAFTERS;
    return MUSIC_PENDULUM;
}

void mind_score_start(void) BANKED {
    music_start(room_cue());
}

void mind_sound(uint8_t cue) BANKED {
    if(cue==3){
        hold_first=hold_second=15;
        pluck(N_Eb4,0x46);bell(N_Bb4,0x55);
    }else{
        hold_noise=6;
        grit(0x13,0x31);
    }
}

/* The clock remembers its place on both sides of a door. The nursery,
   upper landing and music wing change parts on the next downbeat. */
void mind_music(void) BANKED {
    music_request=room_cue();
    music_tick();
}
