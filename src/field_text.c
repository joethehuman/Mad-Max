#pragma bank 182
#include "mind.h"

/* Four adjacent tape-icon glyph slots are available on gameplay cards.
   font_load restores the original icons when entering the tape interface. */
#include "field_tabs.inc"
void field_tag(uint8_t role) BANKED {
    static const uint8_t tab[]={251,252,253,254};
    VBK_REG=1;set_bkg_data(251,4,tabs+(uint16_t)role*64);VBK_REG=0;
    set_win_tiles(0,0,4,1,tab);
}

/* Text pointers belong to the calling scene's ROM bank. */
void field_card(uint8_t role,const char *first,const char *second) NONBANKED {
    VBK_REG=0;fill_win_rect(0,0,20,1,208);
    line(1,first);line(2,second);field_tag(role);
    move_win(7,*second?120:128);SHOW_WIN;
}
