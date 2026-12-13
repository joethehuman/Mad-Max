#pragma bank 126
#include "score.h"
#include "tape.h"
#include "motion_video.h"

/* Pulse 1 quotes the three-note synth hook of Kate Bush's "Running Up
   That Hill" (B-flat, G, C). The answering phrases are for Max. The bars leave
   room for its tail and for Max's feet. Pulses ride over a round bass line.
   The noise channel belongs entirely to the physical world. */
enum { TIE, OFF, Ab2, Bb2, C3, Eb3, F3, G3, Ab3, Bb3, C4, Eb4, F4,
       G4, Ab4, Bb4, C5, Eb5, F5, G5 };
static const uint16_t pitch[] = {
    0,0,786,923,1046,1205,1297,1379,1417,1486,1547,1627,1673,
    1714,1732,1767,1798,1837,1860,1881
};
enum { CALL, AFTER, EMPTY, ANSWER, REACH, RETURN, LIFT, PEAK, SUSPEND, GATE,
       ROOM_REPLY, ROOM_HOME, ROOM_TAIL };
/* Sixteenth-note clock. Zero holds the last note; OFF deliberately takes a
   breath. The scoop and envelope are played by the cartridge at native rate. */
static const uint8_t line[][16] = {
    [CALL]       = {Bb4,0,0,G4,0,0,C4,0,0,0,0,0,OFF},
    [AFTER]      = {0,0,0,0,Eb4,0,0,F4,0,0,G4,0,0,0,OFF},
    [EMPTY]      = {OFF},
    [ANSWER]     = {Eb4,0,0,F4,0,0,G4,0,0,Bb4,0,0,G4,0,0,OFF},
    [REACH]      = {Ab4,0,0,0,G4,0,0,Eb4,0,0,F4,0,G4,0,0,0},
    [RETURN]     = {Bb4,0,0,G4,0,0,C5,0,0,0,0,0,G4,0,0,OFF},
    [LIFT]       = {C5,0,0,Eb5,0,0,F5,0,0,Eb5,0,0,C5,0,0,G4},
    [PEAK]       = {Eb5,0,F5,0,G5,0,0,0,0,0,F5,0,Eb5,0,0,OFF},
    [SUSPEND]    = {Bb4,0,0,G4,0,0,Bb4,0,0,0,0,0,0,0,0,0},
    [GATE]       = {G4,0,0,0,Bb4,0,0,0,G4,0,0,0,0,0,0,0},
    [ROOM_REPLY] = {Bb4,0,0,0,G4,0,0,0,Eb4,0,0,0,0,0,0,0},
    [ROOM_HOME]  = {G4,0,0,0,0,0,C4,0,0,0,0,0,0,0,0,0},
    [ROOM_TAIL]  = {C4,0,0,0,0,0,0,0,0,0,0,0,OFF}
};
static const uint8_t bars[][4] = {
    [TAPE_MUSIC_ROOM]    = {CALL, AFTER, CALL, EMPTY},
    [TAPE_MUSIC_ROCK]    = {CALL, EMPTY, CALL, EMPTY},
    [TAPE_MUSIC_OPENING] = {CALL, AFTER, RETURN, AFTER},
    [TAPE_FIRST]         = {CALL, EMPTY, CALL, AFTER},
    [TAPE_FIRST_ANSWER]  = {CALL, ANSWER, REACH, AFTER},
    [TAPE_FIRST_REACH]   = {RETURN, REACH, ANSWER, SUSPEND},
    [TAPE_FALSE_LIGHT]   = {SUSPEND, EMPTY, EMPTY, EMPTY},
    [TAPE_FINAL]         = {CALL, AFTER, RETURN, ANSWER},
    [TAPE_FINAL_ANSWER]  = {RETURN, ANSWER, LIFT, AFTER},
    [TAPE_FINAL_LIFT]    = {RETURN, LIFT, PEAK, REACH},
    [TAPE_FINAL_GATE]    = {GATE, EMPTY, EMPTY, EMPTY},
    [TAPE_HOSPITAL]      = {ROOM_REPLY, ROOM_HOME, ROOM_TAIL, EMPTY},
    [TAPE_HOSPITAL_FADE] = {EMPTY, EMPTY, EMPTY, EMPTY}
};
static uint8_t cell, bar, wait, place, phrase, bent_ticks, resolved;
static uint16_t destination;
volatile uint16_t tape_score_frame;

void tape_music_begin(void) BANKED {
    /* The film has already let the last cave notes decay before PLAY.
       Keep the transport click on its own scanline. */
    if(!story_recording)silence();
    cell = bar = wait = bent_ticks = resolved = 0;
    place = 255;
    tape_score_frame = 0;
}

static void lead(uint8_t n, uint8_t voice) {
    destination = pitch[n];
    uint8_t env = voice == TAPE_MUSIC_ROCK ? 0x27 :
                  voice == TAPE_MUSIC_ROOM ? 0x45 :
                  voice == TAPE_HOSPITAL ? 0x36 :
                  voice == TAPE_FINAL_LIFT ? 0x56 : 0x46;
    /* Begin a little under the destination. Write frequency alone on the
       second tick, leaving phase and the initial envelope uninterrupted. */
    uint16_t start = destination - (n >= C5 ? 8 : 18);
    APU_WRITE(NR10_REG, 0);
    APU_WRITE(NR11_REG, voice == TAPE_MUSIC_ROCK ? 0x40 : 0x80);
    APU_WRITE(NR12_REG, env);
    APU_WRITE(NR13_REG, start);
    APU_WRITE(NR14_REG, 0x80 | (start >> 8));
    bent_ticks = 2;
}
/* Put the first course on a heartbeat. In the homeward run, open the
   harmony upward and let the answer walk between those same roots.
   The noise channel stays free for landings, stone and pursuit. */
static void accompany(uint8_t voice,uint8_t step){
    static const uint16_t low[]={N_Ab3,N_Bb3,N_C4,N_C4};
    static const uint16_t fifth[]={N_Eb4,N_F4,N_G4,N_G4};
    static const uint16_t high[]={N_Ab4,N_Bb4,N_C5,N_C5};
    static const uint16_t turns[][4]={
        {N_Eb4,N_C4,N_Ab4,N_Eb4},{N_F4,N_D4,N_Bb4,N_F4},
        {N_G4,N_Eb4,N_C5,N_G4},{N_Eb4,N_G4,N_C5,N_G4}
    };
    if(voice==TAPE_FALSE_LIGHT || voice==TAPE_FINAL_GATE){
        if(!bar){
            if(!step)round_note(voice==TAPE_FALSE_LIGHT?N_Ab3:N_Eb4,239,FULL);
            if(step==5)pluck(voice==TAPE_FALSE_LIGHT?N_D4:N_Eb4,0x37);
            if(step==10)round_note(voice==TAPE_FALSE_LIGHT?N_D4:N_C4,221,SOFT);
        }
        return;
    }
    if(voice==TAPE_MUSIC_ROCK || voice==TAPE_HOSPITAL_FADE)return;
    if(voice==TAPE_HOSPITAL){
        if(resolved)return;
        if(!step)round_note(bar==0?N_Eb4:bar==1?N_Ab3:N_C4,232,SOFT);
        if(step==7)pluck(bar==0?N_Eb4:bar==1?N_G4:bar==2?N_Eb4:N_C4,0x36);
        return;
    }
    if(voice<=TAPE_MUSIC_OPENING){
        /* Glass, stone, and finally a clear path through the opening. */
        if((step&7)==1)round_note(low[bar],step==1?165:93,SOFT);
        if(voice==TAPE_MUSIC_OPENING && (step&7)==7)
            pluck(turns[bar][step>>2],0x23);
        return;
    }
    uint8_t home=voice>=TAPE_FINAL;
    if(!step)round_note(low[bar],home?181:146,FULL);
    else if(step==8)round_note(low[bar],home?128:92,FULL);
    else if(step==6 || step==14)round_note(fifth[bar],home?67:42,SOFT);
    else if(home && (step==4 || step==12))round_note(high[bar],46,SOFT);
    if(home){
        if((step&3)==2)pluck(turns[bar][step>>2],voice==TAPE_FINAL_LIFT?0x34:0x24);
        else if((step==5 || step==11) && voice!=TAPE_FINAL)pluck(fifth[bar],0x22);
    }else{
        if((step&7)==4)pluck(low[bar],0x32);
        if((step&7)==7 && voice!=TAPE_FIRST)pluck(turns[bar][step>>2],0x23);
        if(step==2 && voice==TAPE_FIRST_REACH)pluck(fifth[bar],0x23);
    }
}

uint8_t tape_music_tick(uint8_t voice) BANKED {
    uint8_t running=(voice>=TAPE_FIRST && voice<=TAPE_FIRST_REACH) ||
                    (voice>=TAPE_FINAL && voice<=TAPE_FINAL_LIFT);
    uint8_t elapsed=running?action_fields:1;
    tape_score_frame+=elapsed;
    if (place != voice) {
        /* Run sections change at bar lines. The two landings and reunion
           instead cue to picture. Entering the cave or Final Run leaves the
           running tape precisely on its current subdivision. */
        if (voice == TAPE_FALSE_LIGHT || voice == TAPE_FINAL_GATE || voice == TAPE_HOSPITAL)
            cell = bar = wait = resolved = 0;
        place = voice;
    }
    if (bent_ticks>elapsed) bent_ticks-=elapsed;
    else if (bent_ticks) {
        bent_ticks=0;
        APU_WRITE(NR13_REG, destination);
        APU_WRITE(NR14_REG, destination >> 8);
    }
    if (wait>=elapsed) { wait-=elapsed; return 0; }
    uint8_t step = cell;
    /* Both runs keep the same pulse. The earlier renderer stretched
       30 updates into 40.4/42.2 fields. Keep the uneven subdivision,
       cue the orchestration at bar lines and the exits to picture. */
    uint8_t length=running ? (step&1 ? 11:9) : (step&1 ? 8:7);
    uint8_t used=elapsed-wait;
    wait=length-(used<=length?used:1);
    if (!step) phrase = bars[voice][bar];
    if (voice == TAPE_HOSPITAL_FADE || resolved) phrase = EMPTY;
    uint8_t n = line[phrase][step];
    if (n == OFF) rest_bell();
    else if (n) {lead(n, voice);if(running)bent_ticks=3;}

    accompany(voice,step);
    cell = (step + 1) & 15;
    if (!cell) {
        bar = (bar + 1) & 3;
        if (voice == TAPE_HOSPITAL && !bar) resolved = 1;
    }
    return n > OFF;
}

void tape_music_end(void) BANKED {
    silence();
}
