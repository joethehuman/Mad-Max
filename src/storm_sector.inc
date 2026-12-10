/* A 24-column circular tile cache keeps both sides of sector seams visible.
   The ring is two columns wider than the renderer's full overscan. */
void SECTOR_COLUMN(uint16_t world,uint8_t door,uint8_t edge,uint8_t *pairs) BANKED {
    uint8_t col=world&31;
    if(edge){
#if SEAM_WIDTH
        if(world-SECTOR_START<SEAM_WIDTH)col=32+(uint8_t)(world-SECTOR_START);
#endif
        uint8_t slot=185+8*(world&1);
        VBK_REG=1;set_bkg_data(slot,8,edge_bits+(uint16_t)col*128);VBK_REG=0;
        for(uint8_t y=0;y<8;++y)pairs[y]=edge_inks[(uint16_t)col*8+y]|8;
        return;
    }
    uint8_t ring=world%24u, bank=ring>=12, slot=bank?(ring-12)*10:128+ring*10;
    const uint8_t *bits=sky_bits+160u*col,*inks=sky_inks+10u*col;
    uint8_t height=10;
#ifdef WITH_OPENING
    if(door<11){
        height=13;bits=door_bits+208u*door;inks=door_inks+13u*door;
        VBK_REG=1;set_bkg_data(128+3*door,3,bits+160);
    }
#endif
    VBK_REG=bank;set_bkg_data(slot,10,bits);VBK_REG=0;
    for(uint8_t y=0;y<18;++y){
        if(y<10){*pairs++=slot+y;*pairs++=inks[y]|(bank?8:0);}
        else if(y<height){*pairs++=128+3*door+y-10;*pairs++=inks[y]|8;}
        else {*pairs++=0;*pairs++=3;}
    }
}
