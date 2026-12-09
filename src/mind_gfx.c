#pragma bank 200
#include "mind_boards.h"
#include "puzzle_cells.h"
#include "puzzle_murals.h"
#include "vecna.h"
uint8_t mural_map[320];
uint16_t mural_inks[4];
#include <string.h>
/* Signed BG patterns occupy 9000-93ff. Max's unsigned OBJ slots stay in 8000. */
static const uint16_t inks[][4]={
 {RGB(3,3,8),RGB(7,8,13),RGB(11,14,20),RGB(16,18,24)},
 {RGB(4,4,10),RGB(11,9,17),RGB(19,15,23),RGB(26,22,29)},
 {RGB(4,6,10),RGB(9,12,17),RGB(15,18,20),RGB(22,25,24)},
 {RGB(3,5,8),RGB(11,12,14),RGB(18,19,16),RGB(27,25,19)},
 {RGB(4,6,10),RGB(8,13,20),RGB(13,22,27),RGB(25,30,30)},
 {RGB(5,5,9),RGB(10,12,17),RGB(24,18,9),RGB(31,29,17)},
 {RGB(4,3,8),RGB(13,8,14),RGB(23,13,16),RGB(30,20,17)},
 {RGB(3,3,7),RGB(11,12,16),RGB(22,26,27),RGB(31,31,30)}
};
static const uint16_t rock_inks[][4]={
 {RGB(2,3,6),RGB(4,7,11),RGB(7,11,17),RGB(11,16,20)},
 {RGB(3,4,7),RGB(6,8,12),RGB(11,13,16),RGB(16,17,17)},
 {RGB(4,4,7),RGB(8,8,12),RGB(13,10,14),RGB(17,14,16)},
 {RGB(3,4,6),RGB(10,9,9),RGB(17,14,11),RGB(25,20,15)},
 {RGB(2,4,8),RGB(6,11,16),RGB(11,18,23),RGB(20,26,28)},
 {RGB(4,4,6),RGB(13,11,10),RGB(22,16,10),RGB(31,24,13)},
 {RGB(4,3,5),RGB(11,6,9),RGB(18,8,11),RGB(24,12,12)},
 {RGB(3,3,7),RGB(11,12,16),RGB(22,26,27),RGB(31,31,30)}
};
void puzzle_scene(uint8_t theme) BANKED {
    static const uint16_t black[32]={0};
    uint8_t room=theme?8+vecna_room:mind_room;
    vsync(); set_bkg_palette(0,8,black); blanks(); flags(); SPRITES_8x8;
    mind_map_count=0; mind_mask=0;
    VBK_REG=0; set_bkg_data(0,PUZZLE_TILES,puzzle_cells);
    fill_bkg_rect(0,0,20,16,T_DARK); VBK_REG=1; fill_bkg_rect(0,0,20,16,0); VBK_REG=0;
    switch(room>>2){
        case 0:mural_group_0(room&3);break;
        case 1:mural_group_1(room&3);break;
        case 2:mural_group_2(room&3);break;
        default:mural_group_3(room&3);break;
    }
    set_sprite_palette(0,8,pal);font_load();move_win(7,128);
}
void puzzle_show(uint8_t theme) BANKED {
    puzzle_flush(); vsync(); set_bkg_palette(0,8,theme?rock_inks[0]:inks[0]);
    set_bkg_palette(0,1,mural_inks);
    SHOW_WIN; SHOW_BKG; SHOW_SPRITES;
}
void puzzle_flush(void) BANKED { if(mind_map_count) mind_still_frame(); }
void puzzle_tile(uint8_t x,uint8_t y,uint8_t tile,uint8_t ink) BANKED {
    MapWrite *w=mind_map_writes+mind_map_count;
    uint16_t addr=0x9800u+((uint16_t)y<<5)+x;
    if(tile==T_DARK && !ink){tile=mural_map[(uint16_t)y*20+x];ink=8;}
    w->lo=(uint8_t)addr;w->hi=addr>>8;w->tile=tile;w->attr=ink;
    if(++mind_map_count==PATCH_LIMIT) mind_still_frame();
}
