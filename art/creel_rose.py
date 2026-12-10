"""The side-facing rose in the Creel door glass and on Henry's clock."""
BUD = (
    "......##..",
    "....##.##.",
    "..###...#.",
    "..##.##.##",
    "..###.####",
    "...######.",
    "....####..",
    ".....##...",
)
STEM = (
    ".....#....",
    ".##.##....",
    "..####....",
    "...##.....",
    "...##.....",
    "..##......",
)


def rose(draw, x, y, petals, stem):
    for dy, row in enumerate(BUD + STEM):
        for dx, cell in enumerate(row):
            if cell == "#":
                draw.point((x + dx, y + dy), fill=petals if dy < len(BUD) else stem)
