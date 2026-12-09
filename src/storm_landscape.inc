/* Shared loader. Portal and skyline tile numbers address the local atlas. */
void LOAD(void) BANKED {
    VBK_REG=0;
    set_bkg_data(0,128,storm_pixels);
    set_bkg_data(128,128,storm_pixels+2048);
    VBK_REG=1;
    set_bkg_data(0,STORM_TILE_COUNT-256>128?128:STORM_TILE_COUNT-256,storm_pixels+4096);
#if STORM_TILE_COUNT > 384
    set_bkg_data(128,STORM_TILE_COUNT-384,storm_pixels+6144);
#endif
    VBK_REG=0;
}
void COLUMN(uint16_t col,uint8_t sector,uint8_t door,uint8_t *pairs) BANKED {
    const uint16_t *sky=storm_scenery + ((uint16_t)sector*32+(col&31))*10;
    const uint16_t *light=door<11 ? storm_doors + door*13u : 0;
    for(uint8_t y=0;y<18;++y){
        uint16_t t=0;
        uint8_t ink=3;
        if(y<10){t=*sky++; ink=y<5 ? 0 : 1;}
        if(light && y<13){
            uint16_t illuminated=*light++;
            if(illuminated&511){t=illuminated;ink=6;}
        }
        *pairs++=(uint8_t)t;
        *pairs++=ink | (t&256 ? 8 : 0) | ((t>>4)&0x60);
    }
}
