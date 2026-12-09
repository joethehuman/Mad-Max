#include "vecna.h"


/* The plate occupies signed BG tiles. Holly lives in unsigned sprite tiles
   72–113, beyond Max's alternating pose slots. */
uint8_t holly_props[HOLLY_TILES];

uint8_t holly_walk_pose(uint8_t phase) NONBANKED {
    static const uint8_t cycle[]={H_STEP,H_PASS,H_IDLE,H_PASS};
    return cycle[(phase>>2)&3u];
}
