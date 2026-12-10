#ifndef LAST_BELL_H
#define LAST_BELL_H
#include <gb/gb.h>
#include <gb/cgb.h>
#include <stdint.h>
typedef struct {uint8_t bank,count,ax,ay; const uint8_t *part,*tile;} Pose;
typedef struct {uint8_t bank,ticks; const uint8_t *data;} Shot;
extern const Pose poses[50];
extern const uint16_t pal[],title_pal[],rise_pal[],other_pal[],dedication_pal[],liner_pal[];
extern const uint16_t rise_accents[],rise_objects[];
extern const uint8_t rise_count;
extern const Shot title_shots[],rise_shots[],other_shots[],dedication_shots[],liner_shots[];
typedef struct { const uint8_t *cells; const uint16_t *offsets; } RoadBlock;
extern const RoadBlock *const road_banks[];
extern const uint16_t tape_font_colors[];
extern const char glyphs[];
extern const uint8_t font[];
#endif
