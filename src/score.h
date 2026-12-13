#ifndef MM_SCORE_H
#define MM_SCORE_H
#include "story_apu.h"

/* Pulse periods at A4 = 440 Hz. The 32-sample CGB voice reads the same
   period one octave lower. All four voices feed both speaker channels. */
enum {
    N_G2=711, N_Ab2=786, N_A2=856, N_Bb2=923, N_B2=986,
    N_C3=1046, N_Db3=1102, N_D3=1155, N_Eb3=1205, N_E3=1253, N_F3=1297,
    N_Gb3=1339, N_G3=1379, N_Ab3=1417, N_A3=1452, N_Bb3=1486, N_B3=1517,
    N_C4=1547, N_Db4=1575, N_D4=1602, N_Eb4=1627, N_E4=1650, N_F4=1673,
    N_Gb4=1694, N_G4=1714, N_Ab4=1732, N_A4=1750, N_Bb4=1767, N_B4=1783,
    N_C5=1798, N_Db5=1812, N_D5=1825, N_Eb5=1837, N_E5=1849, N_F5=1860,
    N_Gb5=1871, N_G5=1881, N_Ab5=1890, N_A5=1899, N_Bb5=1907, N_B5=1915,
    N_C6=1923, N_D6=1936, N_Eb6=1943, N_G6=1964
};

/* Pulse notes decay autonomously. Wave duration is in hardware length
   units at 256 Hz, including across a modal hold or a slow map transfer. */
void bell(uint16_t pitch, uint8_t envelope);
void pluck(uint16_t pitch, uint8_t envelope);
void round_note(uint16_t pitch, uint8_t length, uint8_t level);
enum { SOFT=0x60, FULL=0x40 };
void pause_sound(uint8_t resume);
void rest_bell(void);
void silence(void);
void grit(uint8_t period, uint8_t envelope);
#endif
