#include "holly_puzzles.h"
#include "music.h"
/* A signed BG tileset wraps from $97ff to $8800 between tiles 127 and 128.
   The sprite patterns at $8000 and the font in VRAM1 at tile 208 stay intact. */
static void upload_patterns(void) {
#if BOARD_TILE_COUNT < 1 || BOARD_TILE_COUNT > 464
#error Board patterns overlap the UI font or contain no tiles
#endif
    VBK_REG = 0;
    set_bkg_data(0, BOARD_TILE_COUNT > 128 ? 128 : BOARD_TILE_COUNT, board_patterns);
#if BOARD_TILE_COUNT > 128
    set_bkg_data(128, BOARD_TILE_COUNT > 256 ? 128 : BOARD_TILE_COUNT - 128,
                 board_patterns + 2048);
#endif
#if BOARD_TILE_COUNT > 256
    /* Only the final sighting keeps playing across a board transfer. */
    if(holly_board==HOLLY_BOARD_SCOPE)music_tick();
    VBK_REG = 1;
    set_bkg_data(0, BOARD_TILE_COUNT > 384 ? 128 : BOARD_TILE_COUNT - 256,
                 board_patterns + 4096);
#endif
#if BOARD_TILE_COUNT > 384
    set_bkg_data(128, BOARD_TILE_COUNT - 384, board_patterns + 6144);
#endif
    VBK_REG = 0;
}
static void put_tiles(uint8_t x, uint8_t y, uint8_t w, uint8_t h,
                      const uint8_t *tiles, const uint8_t *inks) {
    VBK_REG = 1;
    set_bkg_tiles(x, y, w, h, inks);
    VBK_REG = 0;
    set_bkg_tiles(x, y, w, h, tiles);
}
