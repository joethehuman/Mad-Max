#ifndef MM_OPENING_AUDIO_H
#define MM_OPENING_AUDIO_H
#include "game.h"
enum {KEY_MOVE,KEY_OPEN,KEY_CLOSE,KEY_MODE,KEY_LOCKED,KEY_PLAY};
void dedication_music(uint8_t field);
void deck_start(void);
void deck_tick(void);
void deck_key(uint8_t kind);
#endif
