#include "vecna.h"


uint8_t holly_walk_pose(uint8_t phase) NONBANKED {
    static const uint8_t cycle[]={H_STEP,H_PASS,H_IDLE,H_PASS};
    return cycle[(phase>>2)&3u];
}
