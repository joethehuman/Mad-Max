#include "holly_atlas.inc"
void SCOPE_VIEW(uint8_t load, uint8_t pan) BANKED {
    uint16_t offset = (uint16_t)pan * 300u;
    if (load) upload_patterns();
    put_tiles(0, 0, 20, 15, scope_maps + offset, scope_attrs + offset);
}
