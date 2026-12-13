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
    "0d1020 27445a 5ce2d2 e3ffdb",  # ladder
    "161426 333958 6596ad a6ded6",  # mineral veins
    "161426 2f263c 714650 cc8365",  # garnet seams
    "171b2c 46445c 8c8190 fff2d1",  # field text
)
PIECES = (
    "000000 291a2b c87a42 ffdf8b",  # upper facets
    "000000 291a2b 8e4737 e89a50",  # weight
    "000000 211528 b33d2d ff8541",  # hair
    "000000 211528 3992bb ffc68d",  # jacket
    "000000 211528 c5634d ffe0a6",  # face
    "000000 6b4354 eca065 fff6cb",  # dust
    "000000 135572 5be3dc fffadf",  # gleam
    "000000 411e38 d34751 ffe09d",  # knock
)
