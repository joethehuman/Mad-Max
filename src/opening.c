#pragma bank 60
#include "campaign.h"
#include "mind.h"
#include "opening_audio.h"

uint8_t opening_page, opening_cursor;
static uint8_t last_keys, direct_list, new_from_preview;

static const SaveGame *selected_save(void) { return &saves[active_slot]; }
static uint8_t next_track(void) { return selected_save()->cleared + 1; }
static uint8_t built(uint8_t track) {return track>=1 && track<=TRACK_COUNT;}
static uint8_t cleared(uint8_t track) {return !dev_mode && track < next_track();}
static uint8_t playable(uint8_t track) {return built(track) && (dev_mode || track<=next_track());}
static uint8_t listing(void){return opening_page==TRACK_LIST || opening_page==DEV_TRACKS || opening_page==TRACK_PREVIEW;}
static uint8_t difficulty_item(void){return opening_page==NEW_SLOT?2:TRACK_COUNT;}
static uint8_t difficulty_focus(void){return (listing() || opening_page==NEW_SLOT) && opening_cursor==difficulty_item();}
static uint8_t track_cursor(void) {
    uint8_t track = TRACK_COUNT;
    while (track > 1 && !playable(track)) --track;
    return track - 1;
}

static uint8_t choice_count(void) {
    if(opening_page==MAIN_MENU || opening_page==NEW_SLOT)return 3;
    return listing()?TRACK_COUNT+1:2;
}
static void open_page(uint8_t page, uint8_t cursor) {
    opening_page = page; opening_cursor = cursor;
    track_card(1);
    last_keys = joypad();
}

void opening_dedication(void) BANKED {
    opening_page = DEDICATION;
    dedication_background();
    /* Let the boot mixer settle before connecting the wave DAC. Doing
       this next to the routing write leaves a click in one ear. */
    NR30_REG=0x80;
    for (uint8_t elapsed = 0; elapsed < 150; ++elapsed) {
        vsync();
        if(elapsed<6)NR50_REG=(elapsed+1)*17;
        if (joypad() & (J_A | J_START)) {NR50_REG=0x66;break;}
        dedication_music(elapsed);
    }
}

static void back(void) {
    switch (opening_page) {
    case NEW_SLOT:
        if (new_from_preview) open_page(TRACK_PREVIEW,0);
        else open_page(MAIN_MENU,0);
        break;
    case CONTINUE_SLOT: open_page(MAIN_MENU,direct_list?2:1); break;
    case TRACK_PREVIEW: open_page(MAIN_MENU,2); break;
    case DEV_TRACKS: dev_mode=0; active_slot=0; open_page(MAIN_MENU,0); break;
    case TRACK_LIST:
        open_page(CONTINUE_SLOT,active_slot);
        break;
    case ERASE_SLOT: open_page(NEW_SLOT,active_slot); break;
    }
}

static uint8_t choose(void) {
    switch (opening_page) {
    case MAIN_MENU:
        new_from_preview=0;
        direct_list=opening_cursor==2;
        if (direct_list && !saves[0].occupied && !saves[1].occupied) {course_assist=MODE_MEDIUM;open_page(TRACK_PREVIEW,0);break;}
        if (opening_cursor) {
            if (!saves[0].occupied && !saves[1].occupied) break;
            uint8_t slot=last_played_slot();
            if(!direct_list){
                active_slot=slot;course_select_assist(slot);
                uint8_t track=resume_track();
                campaign_resume=!cleared(track);
                return track;
            }
            open_page(CONTINUE_SLOT,slot);
        } else {course_assist=MODE_MEDIUM;open_page(NEW_SLOT,saves[0].occupied && !saves[1].occupied);}
        break;
    case NEW_SLOT:
        if (save_create(opening_cursor)) return 1;
        active_slot = opening_cursor; open_page(ERASE_SLOT,0); break;
    case CONTINUE_SLOT:
        if (saves[opening_cursor].occupied) {
            active_slot = opening_cursor; course_select_assist(active_slot); open_page(TRACK_LIST,track_cursor());
        }
        break;
    case TRACK_PREVIEW:
        if (!opening_cursor) {new_from_preview=1;open_page(NEW_SLOT,0);}
        break;
    case DEV_TRACKS: case TRACK_LIST:
        if (playable(opening_cursor+1)) {
            const uint8_t track=opening_cursor+1;
            if (opening_page==DEV_TRACKS) dev_slot(track);
            // The newest track opens its saved checkpoint regardless of which
            // menu reached it. Replays always begin at the start of the track.
            else if (!cleared(track)) campaign_resume=1;
            return track;
        }
        break;
    case ERASE_SLOT:
        if (opening_cursor) save_erase(active_slot);
        open_page(NEW_SLOT,active_slot); break;
    }
    return 0;
}

uint8_t opening_menu(uint8_t first_page) BANKED {
    mind_face=0; silence(); campaign_resume=0;
    direct_list=new_from_preview=0;
    if (dev_mode) {active_slot=0;dev_mode=0;first_page=MAIN_MENU;}
    uint8_t cursor=0;
    if (first_page==MAIN_MENU) cursor=saves[0].occupied || saves[1].occupied;
    if (first_page==TRACK_LIST) cursor=track_cursor();
    open_page(first_page,cursor);
    deck_start();
    uint8_t sampled=sys_time;
    for (;;) {
        if(sampled==(uint8_t)sys_time) vsync();
        sampled=sys_time;
        deck_tick();
        uint8_t keys=joypad(), hit=keys & ~last_keys;
        last_keys=keys;
        if (opening_page==MAIN_MENU && (keys&(J_START|J_SELECT))==(J_START|J_SELECT) && (hit&(J_START|J_SELECT))) {
            deck_key(KEY_OPEN);dev_slot(1);course_assist=MODE_MEDIUM;open_page(DEV_TRACKS,0);
        } else if(difficulty_focus() && (hit&(J_LEFT|J_RIGHT|J_A))){
            uint8_t mode=(course_assist+((hit&J_LEFT)?2:1))%3;
            if(opening_page==TRACK_LIST)course_set_assist(mode);else course_assist=mode;
            deck_key(KEY_MODE);track_card(0);
        } else if (hit & J_B) {
            if(opening_page!=MAIN_MENU)deck_key(KEY_CLOSE);
            back();
        }
        else if (hit & (J_A | J_START)) {
            if(difficulty_focus())continue;
            uint8_t was=opening_page;
            uint8_t track=choose();
            if (track) { remember_play(track); deck_key(KEY_PLAY); return track; }
            deck_key(was==opening_page?KEY_LOCKED:KEY_OPEN);
        } else if (hit & (J_UP | J_DOWN | J_SELECT)) {
            uint8_t count=choice_count(), old=opening_cursor;
            if (hit & J_UP) opening_cursor=old ? old-1 : count-1;
            else opening_cursor=old+1 == count ? 0 : old+1;
            if(old!=opening_cursor){deck_key(KEY_MOVE);track_card(0);}
        } else if(opening_page==MAIN_MENU)track_card(2);
    }
}
