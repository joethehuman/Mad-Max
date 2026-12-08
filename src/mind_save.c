#pragma bank 59
#include "mind.h"
#include "campaign.h"
#include "vecna.h"
#include "course.h"
#include <string.h>

/* The original Moonwake journal and CRC-CCITT routine are MIT licensed.
   See licenses/Moonwake-MIT.txt. Each player has their own pair of records.
   The two v2 records at A000/A020 stay readable and are never written. */
enum { LEGACY_CRC = 12, OLD_CRC = 15, FIRST_RUN_CRC = 16, VECNA_CRC = 18, RECORD_CRC = 19, DOOR_CRC = RECORD_CRC + sizeof(PigCheckpoint), SCENE_CRC = DOOR_CRC + 1, RECORD_SIZE = SCENE_CRC + 2 };
SaveGame saves[SAVE_SLOTS+1];
PigCheckpoint pig_checkpoints[SAVE_SLOTS];
uint8_t pending_tracks[SAVE_SLOTS+1];
uint8_t dev_mode, campaign_resume;
volatile uint8_t campaign_track;
uint8_t active_slot;
static uint16_t sequence[SAVE_SLOTS];
static uint8_t latest[SAVE_SLOTS];
static const uint16_t nibble[] = {
    0,0x1021,0x2042,0x3063,0x4084,0x50a5,0x60c6,0x70e7,
    0x8108,0x9129,0xa14a,0xb16b,0xc18c,0xd1ad,0xe1ce,0xf1ef
};

static uint16_t crc(const uint8_t *p, uint8_t end) {
    uint16_t c = 0xffff;
    for (uint8_t i = 1; i < end; ++i) {
        c ^= (uint16_t)p[i] << 8;
        c = (c << 4) ^ nibble[c >> 12];
        c = (c << 4) ^ nibble[c >> 12];
    }
    return c;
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
    if (p[2]==9 && p[DOOR_CRC] && (!p[14] || p[DOOR_CRC]>TRACK_COUNT || p[DOOR_CRC]!=p[12]+1)) return 0;
    if (p[2]>=8) {
        const uint8_t *door=p+RECORD_CRC;
        /* old chapter bits can survive the completed story; unknown future
           door IDs or invalid masks must fall back to the other journal. */
        if (door[0]>=PIG_ANCHOR_COUNT || (door[1]&0xf0) || (door[1]&7)>5 ||
            (!!door[0] != !!(door[1]&7)) ||
            (door[2]&0xf0) || (door[3]&0x80) || (door[4]&0xc0) ||
            (door[5]&0xf0) || (door[6]&0xe0)) return 0;
    }
    if (!flag_first(p)) {
    if ((end == FIRST_RUN_CRC && p[15] > 1) || (end >= RECORD_CRC && p[18] > 1)) return 0;
    if (end >= VECNA_CRC && (p[15] >= VECNA_ROOM_COUNT || p[16] > 63 || p[17] >= VECNA_STOPS)) return 0;
    }
    return p[5] <= HATCH && word(p + 6) < mind_width[p[5]];
}

static uint8_t read_pair(uint8_t slot, uint8_t legacy) {
    const uint8_t *base = (const uint8_t *)(legacy ? 0xa000u : 0xa040u + slot * 64u);
    uint8_t records[2][RECORD_SIZE];
    ENABLE_RAM; SWITCH_RAM(0);
    memcpy(records[0], base, RECORD_SIZE);
    memcpy(records[1], base + 32, RECORD_SIZE);
    DISABLE_RAM;
    uint8_t a = valid(records[0], slot, legacy), b = valid(records[1], slot, legacy);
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
    pending_tracks[slot] = end==SCENE_CRC ? p[DOOR_CRC] : 0;
    if (end >= DOOR_CRC) memcpy(&pig_checkpoints[slot],p+RECORD_CRC,sizeof(PigCheckpoint));
    if (!legacy) { latest[slot] = copy; sequence[slot] = word(p+3); }
    return 1;
}

void saves_load(void) BANKED {
    for (uint8_t slot = 0; slot < SAVE_SLOTS; ++slot) {
        if (!read_pair(slot, 0) && slot == 0) read_pair(0, 1);
    }
}

static void commit(uint8_t slot) {
    if (slot >= SAVE_SLOTS || dev_mode) return;
    const SaveGame *s = &saves[slot];
    uint8_t p[RECORD_SIZE];
    p[0] = 'M'; p[1] = 'X'; p[2] = 9; put(p+3, ++sequence[slot]);
    p[5] = s->room; put(p+6, s->x); put(p+8, s->flags); p[10] = s->y;
    p[11] = slot; p[12] = s->cleared; p[13] = s->ride_mark; p[14] = s->occupied;
    p[15] = s->vecna_room; p[16] = s->vecna_progress; p[17] = s->vecna_stop; p[18] = s->first_run_clear;
    memcpy(p+RECORD_CRC, &pig_checkpoints[slot], sizeof(PigCheckpoint));
    p[DOOR_CRC]=pending_tracks[slot];
    put(p+SCENE_CRC, crc(p, SCENE_CRC));
    latest[slot] ^= 1;
    volatile uint8_t *dest = (volatile uint8_t *)(0xa040u + slot * 64u + latest[slot] * 32u);
    ENABLE_RAM; SWITCH_RAM(0);
    dest[0] = 0;
    for (uint8_t i = 1; i < RECORD_SIZE; ++i) dest[i] = p[i];
    dest[0] = p[0];  /* A power cut before this byte leaves the previous copy current. */
    DISABLE_RAM;
}

uint8_t save_create(uint8_t slot) BANKED {
    if (slot >= SAVE_SLOTS || saves[slot].occupied) return 0;
    active_slot = slot;
    pending_tracks[slot]=0;
    SaveGame *s = &saves[slot];
    memset(s, 0, sizeof(*s));
    memset(&pig_checkpoints[slot],0,sizeof(PigCheckpoint));
    s->occupied = 1; s->room = GRAVE; s->x = 39; s->y = 116;
    commit(slot);
    return 1;
}

void save_erase(uint8_t slot) BANKED {
    /* A newer, valid empty record also supersedes an imported legacy save. */
    pending_tracks[slot]=0;
    memset(&saves[slot], 0, sizeof(SaveGame));
    memset(&pig_checkpoints[slot],0,sizeof(PigCheckpoint));
    commit(slot);
}

void save_ride(uint8_t next_mark) BANKED {
    SaveGame *s = &saves[active_slot];
    if (s->cleared || next_mark <= s->ride_mark) return;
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
    s->occupied=1; s->room=GRAVE; s->x=39; s->y=116; s->cleared=track-1;
}
