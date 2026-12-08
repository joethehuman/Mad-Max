#pragma bank 126
#include "tape.h"

void silence(void);

/* One original cassette cue. Pitch and subdivisions are shared by all listening
   positions. The rounded wave stays active across cuts. Pulse harmonics come
   back as the wall opens, while the volume changes even on a held note. */
typedef struct { uint8_t length, lead, lower; } TapeNote;
enum { REST, A3, C4, D4, E4, G4, A4, B4, C5, D5, E5, G5 };
static const uint16_t pitch[] = {
    0, 1452, 1547, 1602, 1650, 1714, 1750, 1783, 1797, 1824, 1849, 1881
};
static const TapeNote phrase[] = {
    {18, E5, A3}, {10, D5, REST}, {13, C5, REST}, {9, A4, REST},
    {16, B4, G4}, {11, A4, REST}, {22, E4, REST}, {7, REST, REST},
    {16, G4, C4}, {10, A4, REST}, {16, C5, REST}, {10, D5, REST},
    {19, E5, D4}, {10, G5, REST}, {12, E5, REST}, {9, D5, REST},
    {14, C5, A3}, {15, A4, REST}, {28, E4, REST}, {7, REST, REST}
};
static const uint8_t rounded_wave[] = {
    0x89,0xbc,0xde,0xef,0xfe,0xed,0xcb,0x98,
    0x76,0x54,0x32,0x10,0x01,0x12,0x34,0x67
};
static const uint8_t wave_level[] = {0x40, 0x60, 0x40, 0x40, 0x20};
static const uint8_t harmony[] = {0x32, 0, 0x12, 0x32, 0x53};

static uint8_t index, remaining, note_live, voice;
volatile uint16_t tape_score_frame;

void tape_music_begin(void) BANKED {
    silence();
    NR30_REG = 0;
    for (uint8_t i = 0; i < sizeof(rounded_wave); ++i) AUD3WAVE[i] = rounded_wave[i];
    NR32_REG = 0;
    NR51_REG |= 0x44;
    NR30_REG = 0x80;
    index = remaining = note_live = 0;
    voice = 0xff;
    tape_score_frame = 0;
}

uint8_t tape_music_tick(uint8_t distance) BANKED {
    ++tape_score_frame;
    NR51_REG |= 0x44;
    if (voice != distance) {
        voice = distance;
        if (note_live) NR32_REG = wave_level[voice];
        if (voice == TAPE_MUSIC_ROCK) NR22_REG = 0;
    }
    if (remaining) {
        --remaining;
        return 0;
    }
    const TapeNote *note = phrase + index;
    if (++index == sizeof(phrase)/sizeof(*phrase)) index = 0;
    remaining = note->length - 1;
    note_live = note->lead != REST;
    if (!note_live) {
        NR32_REG = 0;
        return 0;
    }
    uint16_t frequency = pitch[note->lead];
    NR32_REG = wave_level[voice];
    NR33_REG = frequency;
    NR34_REG = 0x80 | (frequency >> 8);
    if (note->lower != REST && harmony[voice]) {
        frequency = pitch[note->lower];
        NR21_REG = voice < TAPE_MUSIC_STORM ? 0x80 : 0x40;
        NR22_REG = harmony[voice];
        NR23_REG = frequency;
        NR24_REG = 0x80 | (frequency >> 8);
    }
    return 1;
}

void tape_music_end(void) BANKED {
    NR30_REG = 0;
    NR32_REG = 0;
    NR51_REG &= (uint8_t)~0x44;
    silence();
}
