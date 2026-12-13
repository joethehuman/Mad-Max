"""One cave, shared by the ROM packer, the controller replay and the push solver.

# cliff, . path, @ Max, o loose rock, * rock over the ladder. The outer wall
keeps every possible one-square push within the map.
"""
BOARD = (
    "##########",
    "#..@###.##",
    "#o..#.*.##",
    "#..#.##o##",
    "#.o..o...#",
    "#.#.o..###",
    "##########",
)
WIDTH = len(BOARD[0])
CELLS = "".join(BOARD)
START = CELLS.index("@")
SHAFT = CELLS.index("*")
ROCKS = tuple(i for i,c in enumerate(CELLS) if c in "o*")
FLOOR = frozenset(i for i,c in enumerate(CELLS) if c != "#")
DIRECTIONS = dict(L=-1, R=1, U=-WIDTH, D=WIDTH)

# Four CGB inks per cell. Index zero on a sprite is transparent.
TERRAIN = (
    "161426 28243c 423854 655470",  # broken slate
    "161426 302941 564762 906f78",  # lit edge
    "161426 302640 574c6c 837594",  # stone faces
    "28243c 463d59 655972 84738a",  # passage
    "161426 59383a 996043 d69b65",  # timber and rungs
    "161426 302640 54415a 84626e",  # recess
    "161426 382933 66443d 9e674c",  # ladder in shadow
    "171b2c 46445c 8c8190 fff2d1",  # field text
)
PIECES = (
    "000000 291a2b b97845 f6d592",  # upper facets
    "000000 291a2b 8a4a3c d99258",  # weight
    "000000 282038 984030 d87840",  # ponytail
    "000000 282038 278eb5 384860",  # jacket and jeans
    "000000 f8c098 d88868 f0e8d8",  # face
    "000000 6b4354 d69b65 f6d499",  # dust and grit
    "000000 e4c345 f8c098 f0e8d8",  # sleeve stripes, hands and shoes
    "000000 411e38 d34751 ffe09d",  # knock
)
