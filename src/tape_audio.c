#pragma bank 126
#include "story_apu.h"
#include "tape.h"
#include "motion_video.h"

void silence(void);

/* Pulse 1 quotes the three-note synth hook of Kate Bush's "Running Up
   That Hill" (B-flat, G, C). The answering phrases are for Max. The bars leave
   room for its tail and for Max's feet. Pulse 2 plays a soft, short low beat.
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
static const uint8_t roots[] = {Ab2, Bb2, C3, C3};
static uint8_t cell, bar, wait, place, phrase, bent_ticks, resolved;
static uint16_t destination;
volatile uint16_t tape_score_frame;

void tape_music_begin(void) BANKED {
    silence();
    cell = bar = wait = bent_ticks = resolved = 0;
    place = 255;
    tape_score_frame = 0;
}

static uint8_t soft(uint8_t voice) {
    return voice <= TAPE_MUSIC_OPENING || voice == TAPE_HOSPITAL;
}
static void lead(uint8_t n, uint8_t voice) {
    destination = pitch[n];
    uint8_t env = voice == TAPE_MUSIC_ROCK ? 0x27 :
                  voice == TAPE_MUSIC_ROOM ? 0x45 :
                  voice == TAPE_HOSPITAL ? 0x36 :
                  voice == TAPE_FINAL_LIFT ? 0x67 : 0x56;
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
static void beat(uint8_t root, uint8_t env) {
    uint16_t f = pitch[root];
    APU_WRITE(NR21_REG, 0x80 | 39);
    APU_WRITE(NR22_REG, env);
    APU_WRITE(NR23_REG, f);
    APU_WRITE(NR24_REG, 0xc0 | (f >> 8));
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
    if (n == OFF) APU_WRITE(NR12_REG, 0);
    else if (n) {lead(n, voice);if(running)bent_ticks=3;}

    if (voice == TAPE_FALSE_LIGHT || voice == TAPE_FINAL_GATE) {
        if (!bar && !step) beat(voice == TAPE_FALSE_LIGHT ? Ab2 : G3, 0x33);
    } else if (voice == TAPE_HOSPITAL) {
        if (!step && !resolved && bar < 3) beat(bar ? C3 : G3, 0x22);
    } else if (voice != TAPE_HOSPITAL_FADE && voice != TAPE_MUSIC_ROCK) {
        uint8_t backbeat = !(step & 3);
        if (soft(voice)) backbeat = !(step & 7);
        if (voice == TAPE_FINAL_LIFT && step == 14) backbeat = 1;
        if (backbeat) beat(roots[bar], step & 3 ? 0x21 : step & 4 ? 0x22 : 0x32);
    }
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
