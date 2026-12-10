#pragma bank 60
#include "campaign.h"
#include "mind.h"
#include <string.h>
#include "control_icons.h"
#include "menu_details.inc"

enum { PAPER = 4, PENCIL, INK, BLUE_INK };
static const char *const tracks[TRACK_COUNT] = {
    "MAD MAX", "MAX'S MIND", "PIGGY BACK", "FIRST RUN", "VECNA'S MIND", "FINAL RUN"
};
static const char *const headings[] = {
    "", "", "NEW GAME", "CONTINUE", "", "TRACK LIST", "", "ERASE TAPE", "DEVELOPER", "TRACK LIST"
};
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
static const uint8_t details[]={
    0,0,0,0,0,0,0,0,0,0,0,0,0,0,255,255,
    255,255,0,0,0,0,0,0,0,0,0,0,0,0,0,0,
};
static uint8_t track_cursor(void) {
    uint8_t track = TRACK_COUNT;
    while (track > 1 && !playable(track)) --track;
    return track - 1;
}

/* Every text cell uses the same 1bpp ink inside a native CGB tile. Updating the
   tile attributes gives both the cursor and its label a high-contrast strip. */
static void print_at(uint8_t x, uint8_t y, uint8_t width, uint8_t palette, const char *s) {
    uint8_t ids[20];
    for(uint8_t i=0;i<width;++i){
        char c=*s?*s++:' ';
        const char *icons="abstlrud";
        const char *match=icons;
        while(*match && *match!=c)++match;
        ids[i]=*match?160+(match-icons):font_id(c);
    }
    VBK_REG = 1; fill_bkg_rect(x, y, width, 1, palette | 8);
    VBK_REG = 0; set_bkg_tiles(x, y, width, 1, ids);
}

static void edge(uint8_t x,uint8_t y,uint8_t w,uint8_t palette,uint8_t tile){
    VBK_REG=1;fill_bkg_rect(x,y,w,1,8|palette);
    VBK_REG=0;fill_bkg_rect(x,y,w,1,tile);
}
static void difficulty_label(void){
    print_at(1,15,18,PAPER,difficulty_focus()?"> DIFFICULTY":"  DIFFICULTY");
    edge(0,16,20,INK,208);
    uint8_t tiles[18];
    for(uint8_t i=0;i<18;i++)tiles[i]=172+i;
    VBK_REG=1;set_bkg_data(172,18,course_assist==MODE_EASY?mode_easy:course_assist==MODE_MEDIUM?mode_medium:mode_hard);
    fill_bkg_rect(1,16,18,1,INK|8);VBK_REG=0;set_bkg_tiles(1,16,18,1,tiles);
}
static void choice(uint8_t index) {
    if((listing() || opening_page==NEW_SLOT) && index==difficulty_item()){difficulty_label();return;}
    uint8_t selected = index == opening_cursor;
    uint8_t y, x = 1, width = 18, enabled = 1;
    const char *label;
    char track_label[] = "00                ";
    switch (opening_page) {
    case MAIN_MENU:
        x = 3; width = 14; y = 12 + 2*index;
        label = index==2 ? "TRACK LIST" : index ? "CONTINUE" : "NEW GAME";
        enabled = index!=1 || saves[0].occupied || saves[1].occupied;
        break;
    case NEW_SLOT: case CONTINUE_SLOT:
        y = 4 + 5*index; label = index ? "SLOT 2" : "SLOT 1";
        enabled = opening_page == NEW_SLOT || saves[index].occupied;
        break;
    case ERASE_SLOT:
        y = 8 + 3*index; label = index ? "ERASE SLOT" : "KEEP SAVE";
        break;
    case TRACK_PREVIEW: case DEV_TRACKS: case TRACK_LIST: {
        uint8_t track = index + 1;
        y = 3 + 2*index; enabled = opening_page==TRACK_PREVIEW ? track==1 : playable(track);
        track_label[1] = '0' + track;
        memcpy(track_label + 3, tracks[index], strlen(tracks[index]));
        track_label[16] = !built(track) ? '-' :
                          !enabled ? '#' : cleared(track) ? '*' : ' ';
        track_label[17] = 0; label = track_label;
        break;
    }
    default:
        y = 13; label = "TRACK LIST"; break;
    }
    uint8_t palette = selected ? (enabled ? INK : BLUE_INK) : (enabled ? PAPER : PENCIL);
    if (opening_page == MAIN_MENU)
        palette = selected ? PAPER : (enabled ? INK : BLUE_INK);
    char row[19];
    memset(row, ' ', width); row[width] = 0;
    row[0] = selected ? '>' : ' ';
    uint8_t offset = (opening_page == TRACK_LIST || opening_page==DEV_TRACKS || opening_page==TRACK_PREVIEW) ? 1 : (opening_page == MAIN_MENU ? 3 : 2);
    memcpy(row + offset, label, strlen(label));
    print_at(x,y,width,palette,row);
    uint8_t base=opening_page==MAIN_MENU?INK:PAPER;
    if(opening_page==MAIN_MENU && index==0){
        uint8_t ids[14];
        for(uint8_t i=0;i<14;++i)ids[i]=172+i;
        VBK_REG=1;set_bkg_data(172,14,sleeve_edge+(selected?224:0));
        set_bkg_tiles(x,y-1,14,1,sleeve_attr+(selected?14:0));
        VBK_REG=0;set_bkg_tiles(x,y-1,14,1,ids);
    }else edge(x,y-1,width,base,selected?168:208);
    edge(x,y+1,width,base,selected?169:208);
}

static const char *summary(uint8_t slot) {
    const SaveGame *s = &saves[slot];
    if (!s->occupied) return "EMPTY";
    static const char *const progress[7]={"01 / MAD MAX","02 / MAX'S MIND","03 / PIGGY BACK","04 / FIRST RUN","05 / VECNA'S MIND","06 / FINAL RUN","06 / COMPLETE"};
    return progress[s->cleared<=6?s->cleared:0];
}

static void footer(void) {
    if(difficulty_focus()){print_at(1,17,18,BLUE_INK,"lr CHANGE   b BACK");return;}
    const char *message;
    switch (opening_page) {
    case MAIN_MENU: return;
    case NEW_SLOT:
        message = saves[opening_cursor].occupied ? "a MANAGE    b BACK" : "a START     b BACK"; break;
    case CONTINUE_SLOT:
        message = saves[opening_cursor].occupied ? "a OPEN      b BACK" : "EMPTY       b BACK"; break;
    case TRACK_PREVIEW: case DEV_TRACKS: case TRACK_LIST: {
        uint8_t track = opening_cursor + 1;
        if (opening_page==TRACK_PREVIEW) message=track==1 ? "a NEW GAME  b BACK" : "LOCKED      b BACK";
        else if (!playable(track)) message = "LOCKED      b BACK";
        else if (opening_page==DEV_TRACKS) message="a TEST  NO SAVES";
        else if (cleared(track)) message = "a REPLAY    b BACK";
        else message = "a PLAY      b BACK";
        break;
    }
    case ERASE_SLOT: message = "a SELECT    b KEEP"; break;
    default: message = "a OPEN      b BACK"; break;
    }
    print_at(1,17,18,BLUE_INK,message);
}

static uint8_t choice_count(void) {
    if(opening_page==MAIN_MENU || opening_page==NEW_SLOT)return 3;
    return listing()?TRACK_COUNT+1:2;
}
static void install_icons(void){
    VBK_REG=1;set_bkg_data(160,8,control_icons);set_bkg_data(168,2,details);VBK_REG=0;
}
static void open_page(uint8_t page, uint8_t cursor) {
    opening_page = page; opening_cursor = cursor;
    if (page == MAIN_MENU) {
        opening_background(title_shots,title_pal);install_icons();
        edge(0,16,20,INK,208);edge(0,17,20,INK,208);
    }
    else {
        opening_background(liner_shots,liner_pal);install_icons();
        if(listing()){
            char count[]="00/06 COMPLETE";
            if(page==TRACK_LIST)count[1]+=selected_save()->cleared;
            print_at(1,1,15,PAPER,count);
        }else print_at(2,1,13,PAPER,headings[page]);
        if (page==TRACK_LIST || page==ERASE_SLOT) print_at(16,1,2,PAPER,active_slot ? "S2" : "S1");
        if (page == NEW_SLOT || page == CONTINUE_SLOT) {
            for (uint8_t i = 0; i < SAVE_SLOTS; ++i) print_at(2,6+5*i,17,PAPER,summary(i));

        } else if (page == ERASE_SLOT) {
            print_at(2,4,16,PAPER,active_slot ? "ERASE SLOT 2?" : "ERASE SLOT 1?");
            print_at(2,6,17,PAPER,"LOSE ALL PROGRESS");

        }
    }
    for (uint8_t i = 0; i < choice_count(); ++i) choice(i);
    choice(opening_cursor);
    footer(); DISPLAY_ON;
    last_keys = joypad();
}

void opening_dedication(void) BANKED {
    opening_page = DEDICATION;
    opening_background(dedication_shots, dedication_pal);
    DISPLAY_ON;
    for (uint8_t elapsed = 0; elapsed < 150; ++elapsed) {
        vsync();
        if (joypad() & (J_A | J_START)) break;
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
            uint8_t slot = saves[active_slot].occupied ? active_slot : (saves[1].occupied ? 1 : 0);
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
    for (;;) {
        vsync();
        uint8_t keys=joypad(), hit=keys & ~last_keys;
        last_keys=keys;
        if (opening_page==MAIN_MENU && (keys&(J_START|J_SELECT))==(J_START|J_SELECT) && (hit&(J_START|J_SELECT))) {
            dev_slot(1);course_assist=MODE_MEDIUM;open_page(DEV_TRACKS,0);
        } else if(difficulty_focus() && (hit&(J_LEFT|J_RIGHT|J_A))){
            uint8_t mode=(course_assist+((hit&J_LEFT)?2:1))%3;
            if(opening_page==TRACK_LIST)course_set_assist(mode);else course_assist=mode;
            difficulty_label();
        } else if (hit & J_B) back();
        else if (hit & (J_A | J_START)) {
            if(difficulty_focus())continue;
            uint8_t track=choose();
            if (track) { chime(5); return track; }
        } else if (hit & (J_UP | J_DOWN | J_SELECT)) {
            uint8_t count=choice_count(), old=opening_cursor;
            if (hit & J_UP) opening_cursor=old ? old-1 : count-1;
            else opening_cursor=old+1 == count ? 0 : old+1;
            if (old != opening_cursor) { choice(old); choice(opening_cursor); footer(); }
        }
    }
}
