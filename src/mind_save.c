#pragma bank 59
#include "mind_maze.h"
#include "campaign.h"
#include "vecna.h"
#include "course.h"
#include <string.h>

/* The original Moonwake journal and CRC-CCITT routine are MIT licensed.
   See licenses/Moonwake-MIT.txt. Each player has their own pair of records.
   The two v2 records at A000/A020 stay readable and are never written. */
enum { LEGACY_CRC = 12, OLD_CRC = 15, FIRST_RUN_CRC = 16, VECNA_CRC = 18, RECORD_CRC = 19, DOOR_CRC = RECORD_CRC + sizeof(PigCheckpoint), SCENE_CRC = DOOR_CRC + 1, V10_MIRRORS = SCENE_CRC, MODE_OFFSET = V10_MIRRORS + 7, ANCHOR_OFFSET = MODE_OFFSET + 1, NEW_CRC = ANCHOR_OFFSET + 2, RECORD_SIZE = NEW_CRC + 2 };
SaveGame saves[SAVE_SLOTS+1];
PigCheckpoint pig_checkpoints[SAVE_SLOTS];
uint8_t pending_tracks[SAVE_SLOTS+1];
uint8_t dev_mode, campaign_resume, course_assist;
static uint8_t saved_assist[SAVE_SLOTS],storm_anchor[SAVE_SLOTS][2];
static void commit(uint8_t slot);
void course_set_assist(uint8_t mode) BANKED {
    course_assist=mode;
    if(dev_mode || active_slot>=SAVE_SLOTS || !saves[active_slot].occupied || saved_assist[active_slot]==mode)return;
    SaveGame *s=&saves[active_slot];
    uint8_t old=saved_assist[active_slot];saved_assist[active_slot]=mode;
    for(uint8_t i=0;i<2;++i){
        uint8_t reached=storm_anchor[active_slot][i];
        storm_anchor[active_slot][i]=mode==MODE_HARD?0:old==MODE_MEDIUM && reached?2:old==MODE_EASY && reached>=3?1:0;
    }
    if(mode==MODE_HARD){
        s->ride_mark=0;s->flags&=~(PIG_GYM_SAVE|PIG_SHORTCUT_SAVE);
        memset(&pig_checkpoints[active_slot],0,sizeof(PigCheckpoint));
    }else if(mode==MODE_MEDIUM){
        s->ride_mark=s->ride_mark>=24?24:0;
    }else if(old==MODE_MEDIUM && s->ride_mark){s->ride_mark=20;}
    commit(active_slot);
}
void course_select_assist(uint8_t slot) BANKED { course_assist=slot<SAVE_SLOTS?saved_assist[slot]:0; }
volatile uint8_t campaign_track;
uint8_t active_slot;
static uint16_t sequence[SAVE_SLOTS];
static uint8_t latest[SAVE_SLOTS];

/* CRC-CCITT, polynomial 0x1021. Fold one byte at a time so a journal
   commit can share a landing with scenery and pose transfers. If x is
   the input XOR the high byte with its upper nibble folded down, the
   update is (crc << 8) ^ (x << 12) ^ (x << 5) ^ x. Use byte shifts. */
static uint16_t crc(const uint8_t *p, uint8_t end) {
    uint8_t hi = 0xff, lo = 0xff;
    for (uint8_t i = 1; i < end; ++i) {
        uint8_t x = hi ^ *++p;
        x ^= x >> 4;
        hi = lo ^ (uint8_t)(x << 4) ^ (x >> 3);
        lo = x ^ (uint8_t)(x << 5);
    }
    return ((uint16_t)hi << 8) | lo;
}
static uint16_t word(const uint8_t *p) { return p[0] | ((uint16_t)p[1] << 8); }
static void put(uint8_t *p, uint16_t v) { p[0] = v; p[1] = v >> 8; }

static uint8_t record_end(const uint8_t *p) {
    switch (p[2]) {
    case 2: return LEGACY_CRC;
    case 3:
    case 4: return OLD_CRC;
    case 5:
        if (crc(p, VECNA_CRC) == word(p+VECNA_CRC)) return VECNA_CRC;
        /* The two chapter review branches wrote version 5 with different tails. */
        return crc(p, FIRST_RUN_CRC) == word(p+FIRST_RUN_CRC) ? FIRST_RUN_CRC : OLD_CRC;
    case 6: case 7: return RECORD_CRC;
    case 8: return DOOR_CRC;
    case 9: return SCENE_CRC;
    case 10: case 11: case 12: return NEW_CRC;
    }
    return 0;
}

/* Independently shipped v6 prototypes shared a CRC but disagreed about
   the tail order. The Chapter 5/6 layout always wrote literal 1 first;
   prefer that documented discriminator when both tails are plausible. */
static uint8_t flag_first(const uint8_t *p) {
    return p[2]==6 && p[15]==1 && p[16]<VECNA_ROOM_COUNT && p[17]<=63 && p[18]<VECNA_STOPS;
}

static uint8_t valid(const uint8_t *p, uint8_t slot, uint8_t legacy) {
    if (p[0] != 'M' || p[1] != 'X' || legacy != (p[2] == 2)) return 0;
    uint8_t end = record_end(p);
    if (!end || crc(p, end) != word(p + end)) return 0;
    if (!legacy && (p[11] != slot || p[12] > TRACK_COUNT ||
                    (p[2] == 3 ? p[13] >= sizeof(v3_ride_mark) : p[13] > MARK_COUNT) || p[14] > 1)) return 0;
    if ((p[2]==4 || p[2]==6 || (p[2]==5 && end!=OLD_CRC)) && p[13]>=sizeof(v4_ride_mark)) return 0;
    if (p[2]>=9 && p[DOOR_CRC] && (!p[14] || p[DOOR_CRC]>TRACK_COUNT || p[DOOR_CRC]!=p[12]+1)) return 0;
    if (p[2]>=8) {
        const uint8_t *door=p+RECORD_CRC;
        /* old chapter bits can survive the completed story; unknown future
           door IDs or invalid masks must fall back to the other journal. */
        if (door[0]>=PIG_ANCHOR_COUNT || (door[1]&0xf0) || (door[1]&7)>5 ||
            (!!door[0] != !!(door[1]&7)) ||
            (door[2]&0xf0) || (door[3]&0x80) || (door[4]&0xc0) ||
            (door[5]&0xf0) || (door[6]&0xe0)) return 0;
    }
    if (p[2] >= 10) {
        uint8_t mode=p[MODE_OFFSET],mark=p[13];
        uint8_t limit=p[2]<12?2:mode==MODE_EASY?4:mode==MODE_MEDIUM?1:0;
        if(mode>(p[2]<12?1:MODE_MEDIUM) || p[ANCHOR_OFFSET]>limit || p[ANCHOR_OFFSET+1]>limit || p[18]>1)return 0;
        if(mark && (!mode || (p[2]<12 ? mark!=11 && mark!=24 :
           !ride_checkpoint(mode,mark))))return 0;
        if (p[2] == 10) {  /* Last mirror board 7, last mine room 7, three footing positions. */
            return p[5] <= 7 && word(p+6) < 160 && p[15] < 8 && p[16] < 16 && p[17] <= 2;
        }
        /* Each puzzle is introduced after the preceding one. Progress can
           only be 0000, 0001, 0011, 0111 or 1111. */
        uint8_t progress = p[16];
        return p[5] < MAZE_ROOM_COUNT && p[5] != MAZE_CONTACT && word(p+6) < 256 &&
               p[15] < JOURNEY_ROOMS && progress < (J_OPEN << 1) &&
               !(progress & (progress + 1)) && p[17] <= JOURNEY_FEATURE;
    }
    if (!flag_first(p)) {
    if ((end == FIRST_RUN_CRC && p[15] > 1) || (end >= RECORD_CRC && p[18] > 1)) return 0;
    if (end >= VECNA_CRC && (p[15] >= VECNA_ROOM_COUNT || p[16] > 63 || p[17] >= VECNA_STOPS)) return 0;
    }
    return p[5] <= HATCH && word(p + 6) < mind_width[p[5]];
}

static uint8_t read_pair(uint8_t slot, uint8_t journal) {
    uint8_t legacy=journal==2;
    /* Modern versions alternate in the same 64-byte pair. A power cut during
       migration must leave the last valid older record recoverable. */
    const uint8_t *base = (const uint8_t *)(journal==10 ? 0xa100u + slot*128u : legacy ? 0xa000u : 0xa040u + slot * 64u);
    uint8_t records[2][RECORD_SIZE];
    ENABLE_RAM; SWITCH_RAM(0);
    uint8_t size=journal==10?RECORD_SIZE:SCENE_CRC+2;
    memcpy(records[0], base, size);
    memcpy(records[1], base + (journal==10?64:32), size);
    DISABLE_RAM;
    uint8_t a = ((records[0][2]>=10)==(journal==10)) && valid(records[0],slot,legacy);
    uint8_t b = ((records[1][2]>=10)==(journal==10)) && valid(records[1],slot,legacy);
    if (!a && !b) return 0;
    uint8_t copy = b && (!a || (int16_t)(word(records[1]+3) - word(records[0]+3)) > 0);
    const uint8_t *p = records[copy];
    SaveGame *s = &saves[slot];
    s->occupied = legacy ? 1 : p[14];
    s->room = p[5]; s->x = word(p+6); s->flags = word(p+8); s->y = p[10] ? p[10] : 116;
    s->cleared = legacy ? ((s->flags & FINISHED) ? 2 : 1) : p[12];
    s->ride_mark = legacy ? 0 : p[13];
    uint8_t end = record_end(p);
    if (end >= VECNA_CRC) {
        s->vecna_room = p[15]; s->vecna_progress = p[16]; s->vecna_stop = p[17];
    }
    s->first_run_clear = end == FIRST_RUN_CRC ? p[15] : end >= RECORD_CRC ? p[18] : 0;
    if (flag_first(p)) {s->first_run_clear=p[15];s->vecna_room=p[16];s->vecna_progress=p[17];s->vecna_stop=p[18];}
    if (p[2] == 3) s->ride_mark = v3_ride_mark[p[13]];
    else if ((p[2] == 4 || p[2] == 6 || (p[2] == 5 && end != OLD_CRC)) && p[13] < sizeof(v4_ride_mark)) s->ride_mark = v4_ride_mark[p[13]];
    if (p[2]<9 && s->first_run_clear && s->cleared == 2) s->cleared = FIRST_RUN_TRACK;
    pending_tracks[slot] = end>=SCENE_CRC ? p[DOOR_CRC] : 0;
    if(journal==10){
        memcpy(&pig_checkpoints[slot],p+RECORD_CRC,sizeof(PigCheckpoint));
        saved_assist[slot]=p[MODE_OFFSET];
        memcpy(storm_anchor[slot],p+ANCHOR_OFFSET,2);
        if(p[2]<12 && saved_assist[slot]){
            s->ride_mark=s->ride_mark==24?20:s->ride_mark==11?9:0;
            for(uint8_t i=0;i<2;++i)if(storm_anchor[slot][i]==2)storm_anchor[slot][i]=3;
        }
    } else {
        s->ride_mark=0;
    }
    if (p[2] < 11) {
        /* The old optical boards and mine routes have no equivalents.
           Keep earned tracks, owed films, combat flags and action checkpoints. */
        s->room=GRAVE; s->x=28; s->y=112;
        s->flags &= PIG_GYM_SAVE | PIG_SHORTCUT_SAVE;
        s->vecna_room=JOURNEY_SHELTER; s->vecna_progress=0; s->vecna_stop=JOURNEY_LEFT;
    }
    if (!legacy) { latest[slot] = copy; sequence[slot] = word(p+3); }
    return 1;
}

/* A single battery byte follows both journal pairs. The low nibble holds
   slot + replay track (0 follows campaign progress), the high its complement.
   One write commits the selection independently of either tape's checkpoint. */
#define LAST_PLAY (*(volatile uint8_t *)0xa200u)
static uint8_t played;
uint8_t last_played_slot(void) BANKED {
    uint8_t slot=(played>>3)&1;
    if(((played^(played>>4))&15)==15 && (played&7)<=TRACK_COUNT && saves[slot].occupied)return slot;
    return saves[0].occupied?0:1;
}
uint8_t resume_track(void) BANKED {
    uint8_t replay=played&7;
    if(((played^(played>>4))&15)==15 && ((played>>3)&1)==active_slot &&
       replay && replay<=saves[active_slot].cleared)return replay;
    uint8_t next=saves[active_slot].cleared+1;
    return next>TRACK_COUNT?TRACK_COUNT:next;
}
void remember_play(uint8_t track) BANKED {
    if(dev_mode || active_slot>=SAVE_SLOTS)return;
    uint8_t low=(active_slot<<3)|(track<=saves[active_slot].cleared?track:0);
    uint8_t stamp=low|((15-low)<<4);
    if(stamp==played)return;
    ENABLE_RAM; SWITCH_RAM(0); LAST_PLAY=stamp; DISABLE_RAM;
    played=stamp;
}
void saves_load(void) BANKED {
    ENABLE_RAM; SWITCH_RAM(0); played=LAST_PLAY; DISABLE_RAM;
    for (uint8_t slot = 0; slot < SAVE_SLOTS; ++slot) {
        if (!read_pair(slot, 10) && !read_pair(slot, 9) && slot == 0) read_pair(0, 2);
    }
}

static void commit(uint8_t slot) {
    if (slot >= SAVE_SLOTS || dev_mode) return;
    const SaveGame *s = &saves[slot];
    uint8_t p[RECORD_SIZE];
    p[0] = 'M'; p[1] = 'X'; p[2] = 12; put(p+3, ++sequence[slot]);
    p[5] = s->room; put(p+6, s->x); put(p+8, s->flags); p[10] = s->y;
    p[11] = slot; p[12] = s->cleared; p[13] = s->ride_mark; p[14] = s->occupied;
    p[15] = s->vecna_room; p[16] = s->vecna_progress; p[17] = s->vecna_stop; p[18] = s->first_run_clear;
    memcpy(p+RECORD_CRC, &pig_checkpoints[slot], sizeof(PigCheckpoint));
    p[DOOR_CRC]=pending_tracks[slot];
    memset(p+V10_MIRRORS, 0, MODE_OFFSET-V10_MIRRORS);
    p[MODE_OFFSET]=saved_assist[slot];
    memcpy(p+ANCHOR_OFFSET,storm_anchor[slot],2);
    put(p+NEW_CRC, crc(p, NEW_CRC));
    latest[slot] ^= 1;
    volatile uint8_t *dest = (volatile uint8_t *)(0xa100u + slot * 128u + latest[slot] * 64u);
    ENABLE_RAM; SWITCH_RAM(0);
    dest[0] = 0;
    for (uint8_t i = 1; i < RECORD_SIZE; ++i) dest[i] = p[i];
    dest[0] = p[0];  /* A power cut before this byte leaves the previous copy current. */
    DISABLE_RAM;
}

uint8_t course_get_anchor(uint8_t track) BANKED {
    if(!course_assist || dev_mode || active_slot>=SAVE_SLOTS ||
       (track!=4 && track!=6) || saves[active_slot].cleared!=track-1 || pending_tracks[active_slot])return 0;
    return storm_anchor[active_slot][track==6];
}
void course_save_anchor(uint8_t track,uint8_t anchor) BANKED {
    if(!course_assist || dev_mode || active_slot>=SAVE_SLOTS ||
       (track!=4 && track!=6) || saves[active_slot].cleared!=track-1 || pending_tracks[active_slot] ||
       !anchor || anchor>(course_assist==MODE_EASY?4:1) || anchor<=storm_anchor[active_slot][track==6])return;
    storm_anchor[active_slot][track==6]=anchor;commit(active_slot);
}
uint8_t save_create(uint8_t slot) BANKED {
    if (slot >= SAVE_SLOTS || saves[slot].occupied) return 0;
    active_slot = slot;
    pending_tracks[slot]=0;
    SaveGame *s = &saves[slot];
    memset(s, 0, sizeof(*s));
    memset(&pig_checkpoints[slot],0,sizeof(PigCheckpoint));
    memset(storm_anchor[slot],0,2);saved_assist[slot]=course_assist;
    s->occupied = 1; s->room = GRAVE; s->x = 28; s->y = 112;
    commit(slot);
    return 1;
}

void save_erase(uint8_t slot) BANKED {
    /* A newer, valid empty record also supersedes an imported legacy save. */
    pending_tracks[slot]=0;
    memset(&saves[slot], 0, sizeof(SaveGame));
    memset(storm_anchor[slot],0,2);saved_assist[slot]=0;
    memset(&pig_checkpoints[slot],0,sizeof(PigCheckpoint));
    commit(slot);
}

void save_ride(uint8_t next_mark) BANKED {
    SaveGame *s = &saves[active_slot];
    if (!ride_checkpoint(course_assist,next_mark) || s->cleared || next_mark <= s->ride_mark) return;
    s->ride_mark = next_mark;
    commit(active_slot);
}

void save_ride_clear(void) BANKED {
    SaveGame *s = &saves[active_slot];
    if (s->cleared || dev_mode || pending_tracks[active_slot]) return;
    pending_tracks[active_slot]=1;
    commit(active_slot);
}

void save_mind(uint8_t room, uint16_t x, uint8_t y) BANKED {
    SaveGame *s = &saves[active_slot];
    if (s->cleared != 1) return;  /* A completed track is replayed off the saved tape. */
    s->room = room; s->x = x; s->y = y; s->flags = mind_flags;
    if (mind_flags & FINISHED) pending_tracks[active_slot]=2;
    commit(active_slot);
}

void save_first_run_clear(void) BANKED {
    SaveGame *s = &saves[active_slot];
    if (!s->occupied || s->first_run_clear) return;
    s->first_run_clear = 1;
    commit(active_slot);
}

uint8_t save_track_clear(uint8_t track) BANKED {
    SaveGame *s = &saves[active_slot];
    if (dev_mode || !s->occupied || !track || track > TRACK_COUNT || pending_tracks[active_slot]) return 0;
    if (s->cleared != track - 1) return 0;
    pending_tracks[active_slot] = track;
    commit(active_slot);
    return 1;
}

/* Pay only this exact debt; past replays and the RAM-only developer slot never write. */
void save_seen(uint8_t track) BANKED {
    if (dev_mode || active_slot>=SAVE_SLOTS || pending_tracks[active_slot]!=track) return;
    pending_tracks[active_slot]=0;
    saves[active_slot].cleared=track;
    if(track==4||track==6)storm_anchor[active_slot][track==6]=0;
    commit(active_slot);
}

void save_vecna(uint8_t room, uint8_t progress, uint8_t stop) BANKED {
    SaveGame *s = &saves[active_slot];
    if (!s->occupied || s->cleared != VECNA_TRACK - 1) return;
    if (room == s->vecna_room && progress == s->vecna_progress && stop == s->vecna_stop) return;
    s->vecna_room = room; s->vecna_progress = progress; s->vecna_stop = stop;
    commit(active_slot);
}


void save_piggy(uint16_t flags, uint8_t complete) BANKED {
    SaveGame *s = &saves[active_slot];
    if (s->cleared != 2) return;
    uint16_t next = s->flags | (flags & (PIG_GYM_SAVE | PIG_SHORTCUT_SAVE));
    if (next == s->flags && !complete) return;
    s->flags = next;
    if (complete) pending_tracks[active_slot]=3;
    commit(active_slot);
}

void save_pig_checkpoint(const PigCheckpoint *point) BANKED {
    if (dev_mode || active_slot>=SAVE_SLOTS || saves[active_slot].cleared!=2) return;
    PigCheckpoint *stored=&pig_checkpoints[active_slot];
    if (!memcmp(stored,point,sizeof(*point))) return;
    memcpy(stored,point,sizeof(*point));
    commit(active_slot);
}

/* A third, RAM-only tape. It has neither an SRAM address nor a write path. */
void dev_slot(uint8_t track) BANKED {
    active_slot=SAVE_SLOTS; dev_mode=1;
    SaveGame *s=&saves[SAVE_SLOTS];
    memset(s,0,sizeof(*s));
    s->occupied=1; s->room=GRAVE; s->x=28; s->y=112; s->cleared=track-1;
}
