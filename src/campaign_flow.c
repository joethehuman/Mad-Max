#pragma bank 59
#include "mind.h"
#include "campaign.h"
#include "piggy.h"
#include "first_run.h"
#include "cave.h"
#include "vecna.h"
#include "tape.h"
#include "reunion.h"

/* Only an explicitly selected, earned outgoing track restores its coda.
   Replaying a different earlier track cannot settle the current debt. */
uint8_t campaign_play_from(uint8_t track) BANKED {
    intro_back=0;
    uint8_t from_previous=0;
    uint8_t replay=!dev_mode && track<=saves[active_slot].cleared;
    for(;;){
        uint8_t owed=!dev_mode && pending_tracks[active_slot]==track;
        uint8_t done=0;
        campaign_track=track;
        switch(track){
        case 2:
            mind_play(owed ? 2 : !replay && saves[active_slot].cleared==1);
            done=mind_room==CONTACT;
            break;
        case 3:
            done=piggy_play(owed ? PIG_RELEASE : from_previous ? PIG_FROM_MIND : campaign_resume ? PIG_CONTINUE : PIG_FROM_TRACK);
            break;
        case 4:
            chapter_state=10;
            done=first_run_play(owed ? 2 : !from_previous)==FIRST_RUN_OPENING_REACHED;
            if(done)cave_handoff_to_vecna(replay);
            break;
        case 5:
            if(owed){vecna_prepare_threshold();done=1;}
            else done=vecna_play(!replay && saves[active_slot].cleared==4)==VECNA_THRESHOLD;
            if(done)tape_handoff();
            break;
        case 6:
            chapter_state=13;
            done=(owed?final_run_coda():from_previous?final_run_play_from_tape():final_run_play())==FINAL_RUN_REUNION;
            if(done){chapter_state=14;reunion_play();}
            break;
        }
        campaign_resume=0;
        if(done && !replay && !dev_mode)save_seen(track);
        if(!done || track==6 || replay || dev_mode){
            if(track==5 && done)tape_music_end();
            return intro_back || (replay && done) ? TRACK_LIST : MAIN_MENU;
        }
        ++track;from_previous=1;
    }
}
