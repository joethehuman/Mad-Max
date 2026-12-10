void EDGE_COLUMN(uint16_t world,uint8_t *attrs) BANKED {
    uint8_t col=world&31;
#if HAS_SEAM
    if(world-SECTOR_START<7)col=32+(uint8_t)(world-SECTOR_START);
#endif
    uint16_t first=(uint16_t)col*MIX_COUNT;
    const uint8_t *src=edge_bits+first*16;
    for(uint8_t i=0;i<sizeof(mix_runs);i+=3){
        uint8_t count=mix_runs[i+2];
        VBK_REG=mix_runs[i];set_bkg_data(mix_runs[i+1],count,src);
        src+=(uint16_t)count*16;
    }
    VBK_REG=0;
    for(uint8_t i=0;i<MIX_COUNT;++i)attrs[i]=edge_inks[first+i];
}
