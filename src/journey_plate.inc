#include "music.h"
/* Included beside each scene's tiles, so VRAM transfers can read ROMX directly. */
void JOURNEY_LOAD(uint8_t view) BANKED {
    const uint8_t *src=patterns;
    uint16_t count=JOURNEY_PATTERNS;
    uint16_t start=(uint16_t)view*JOURNEY_COLS*16u;
    for(uint8_t bank=0; count; ++bank){
        VBK_REG=bank;
        uint8_t part=count>128u?128u:(uint8_t)count;
        tape_copy_tile_block(0x9000,src,part);src+=(uint16_t)part*16u;count-=part;
        if(journey_crossing)music_tick();
        if(count){
            part=count>128u?128u:(uint8_t)count;
            tape_copy_tile_block(0x8800,src,part);src+=(uint16_t)part*16u;count-=part;
            if(journey_crossing)music_tick();
        }
    }
    VBK_REG=0;set_bkg_tiles(0,0,JOURNEY_COLS,16,terrain+start);
    if(journey_crossing)music_tick();
    VBK_REG=1;set_bkg_tiles(0,0,JOURNEY_COLS,16,inks+start);VBK_REG=0;
    VBK_REG=1;fill_bkg_rect(0,16,32,2,8);VBK_REG=0;fill_bkg_rect(0,16,32,2,208);
}
void JOURNEY_LIGHT(uint8_t fade) BANKED {
    set_bkg_palette(0,8,fade ? dimmed : colors);
}
#ifdef JOURNEY_PARALLAX
/* All seven peak positions are resident in VRAM. Only update changed map
   cells. The foreground pine stays still while the distant ridge shifts. */
void journey_sky_shift(uint8_t old_view, uint8_t new_view, uint8_t scroll) BANKED {
    uint16_t old=(uint16_t)old_view*JOURNEY_COLS*16u, newpos=(uint16_t)new_view*JOURNEY_COLS*16u;
    for(uint8_t y=4;y<13;++y){
        for(uint8_t x=4;x<28;++x){
            uint16_t pos=(uint16_t)y*JOURNEY_COLS+x;
            uint8_t id=terrain[newpos+pos], attr=inks[newpos+pos];
            if(id!=terrain[old+pos] || attr!=inks[old+pos]){
                MapWrite *w=mind_map_writes+mind_map_count;
                uint16_t addr=0x9800u+(uint16_t)y*32u+x;
                w->lo=addr;w->hi=addr>>8;w->tile=id;w->attr=attr;
                if(++mind_map_count==PATCH_LIMIT)commit_actor_frame(scroll);
            }
        }
    }
}
#endif
