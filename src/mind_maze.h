#ifndef MAD_MAX_MIND_MAZE_H
#define MAD_MAX_MIND_MAZE_H
#include "mind.h"
enum {
    MAZE_GRAVE, MAZE_HALL, MAZE_DINING, MAZE_KITCHEN, MAZE_WEST, MAZE_NURSERY,
    MAZE_ATTIC, MAZE_RAFTERS, MAZE_EAST, MAZE_PORTRAITS, MAZE_CONTACT,
    MAZE_PARLOR, MAZE_LIBRARY, MAZE_TRUNKS, MAZE_LOBBY, MAZE_SOUTH, MAZE_ART,
    MAZE_YARD, MAZE_WALK, MAZE_BAND, MAZE_STAGE, MAZE_DANCE, MAZE_LOCKERS,
    MAZE_BOOKS, MAZE_BOOTHS, MAZE_STORE, MAZE_ROOM_COUNT
};
enum { MZ_DOOR, MZ_STAIRS, MZ_DROP, MZ_BLOCKED, MZ_ARCH, MZ_BAR, MZ_CURTAIN };
typedef struct {uint8_t x, left, right, destination, arrival, kind, hinge; const char *label;} MazeDoor;
typedef struct {
    const char *name;
    uint8_t width, left, right, floor, stair_start, rise, first_door, count, group, plate;
} MazeRoom;
#endif
