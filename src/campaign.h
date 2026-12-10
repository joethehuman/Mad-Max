#ifndef MAX_CAMPAIGN_H
#define MAX_CAMPAIGN_H
#include "game.h"

enum { SAVE_SLOTS = 2, TRACK_COUNT = 6, FIRST_RUN_TRACK = 4, VECNA_TRACK = 5, FINAL_RUN_TRACK = 6 };
typedef struct {
    uint8_t occupied, cleared, ride_mark, room, y;
    uint16_t x, flags;
    uint8_t vecna_room, vecna_progress, vecna_stop, first_run_clear;
} SaveGame;
extern SaveGame saves[SAVE_SLOTS+1];
/* Only first play incurs a debt. A public track clears after its coda. */
extern uint8_t pending_tracks[SAVE_SLOTS+1];
void save_seen(uint8_t track) BANKED;
uint8_t campaign_play_from(uint8_t track) BANKED;
enum { MODE_HARD, MODE_EASY, MODE_MEDIUM };
/* Mode values 0 and 1 are also the original on-cartridge assist flag. */
static inline uint8_t ride_checkpoint(uint8_t mode,uint8_t mark){
    if(mode==MODE_MEDIUM)return mark==24;
    return mode==MODE_EASY && (mark==9 || mark==20 || mark==30 || mark==42);
}
extern uint8_t course_assist;
uint8_t course_get_anchor(uint8_t track) BANKED;
void course_save_anchor(uint8_t track,uint8_t anchor) BANKED;
void course_set_assist(uint8_t mode) BANKED;
void course_select_assist(uint8_t slot) BANKED;
extern uint8_t active_slot, dev_mode, campaign_resume;
extern volatile uint8_t campaign_track;
enum { PIG_GYM_SAVE = 8192, PIG_SHORTCUT_SAVE = 16384 };
/* Safe-door record: frozen IDs for v8 compatibility, not arbitrary coordinates.
   Scripts keep the original 13-byte SaveGame prefix/stride for all chapters. */
enum { PIG_NO_ANCHOR, PIG_HALL_START, PIG_HALL_FAR, PIG_HALL_STAIRS,
       PIG_CLASS_START, PIG_CLASS_WEST, PIG_CLASS_EAST, PIG_WEST_START,
       PIG_WEST_FAR, PIG_LOCKER_START, PIG_LOCKER_FAR, PIG_CAT_START,
       PIG_CAT_STAIRS, PIG_CAT_FAR, PIG_GYM, PIG_ANCHOR_COUNT };
typedef struct { uint8_t anchor, vitals, waves[5]; } PigCheckpoint;
extern PigCheckpoint pig_checkpoints[SAVE_SLOTS];
void save_pig_checkpoint(const PigCheckpoint *point) BANKED;
void save_piggy(uint16_t flags, uint8_t complete) BANKED;
void dev_slot(uint8_t track) BANKED;

void saves_load(void) BANKED;
uint8_t last_played_slot(void) BANKED;
uint8_t resume_track(void) BANKED;
void remember_play(uint8_t track) BANKED;
uint8_t save_create(uint8_t slot) BANKED;
void save_erase(uint8_t slot) BANKED;
void save_ride(uint8_t next_mark) BANKED;
void save_ride_clear(void) BANKED;
void save_first_run_clear(void) BANKED;
uint8_t save_track_clear(uint8_t track) BANKED;
void save_mind(uint8_t room, uint16_t x, uint8_t y) BANKED;

enum { DEDICATION, MAIN_MENU, NEW_SLOT, CONTINUE_SLOT, TRACK_LIST=5, ERASE_SLOT=7, DEV_TRACKS, TRACK_PREVIEW };
extern uint8_t opening_page,opening_cursor;
void track_card(uint8_t fresh) BANKED;
void opening_dedication(void) BANKED;
uint8_t opening_menu(uint8_t first_page) BANKED;
void opening_background(const Shot *shot, const uint16_t *colors);
uint8_t font_id(char c);
#endif
