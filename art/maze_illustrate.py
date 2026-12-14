"""Native drawings for Max's Mind. Re-author with maze_rooms.py --author."""

from illustration import Plate, pens
import maze_map as m

I, S, M, O, L, B, G, R, V = range(9)  # ink, shade, wood, oak, light, blue, glass, rose, plaster


def boards(p, y, w=248):
    p.box(0, y, w - 1, 127, S)
    p.line(O, 0, y, w - 1, y)
    p.line(I, 0, y + 1, w - 1, y + 1)
    for row, start in enumerate((17, 55, 5, 38)):
        yy = y + 2 + row * 5
        p.line(M, 0, yy, w - 1, yy)
        for x in range(start, w, 67):
            p.line(I, x, yy, x - 2, yy + 4)
            p.line(M, x + 8, yy + 2, x + 20, yy + 2)


def door(p, x, y, opened=False, small=False, glass=False):
    """Shared lintel and casing. Turn the inset and the handle with the leaf."""
    w, h = (18, 26) if small else (30, 46)
    a = x - w // 2
    b = a + w - 1
    t = y - h
    p.box(a, t, b, y - 1, I)
    p.box(a + 1, t + 1, b - 1, t + 2, M)
    p.line(O, a + 1, t, b - 1, t)
    k = 2 if small else 3
    for j in (a + 1, b - k + 1):
        p.box(j, t + 3, j + k - 2, y - 2, M)
        p.line(O, j, t + 4, j, y - 5)
        p.line(O, j, t + 3, j + k - 2, t + 3)
        p.line(O, j, y - 4, j + k - 2, y - 4)
    p.line(M, a + 1, y - 1, b - 1, y - 1)
    a += k + 1
    b -= k + 1
    t += 4
    y -= 2
    if opened:
        b -= 5 if small else 8
    v = 2 if opened else 0
    p.poly(M, a, t, b, t + v, b, y - v, a, y)
    p.line(S, a, t, b, t + v)

    def panel(u, z, r, f):
        p.box(u, z, r, f, I)
        p.box(u + 1, z + 1, r - 1, f - 1, S)
        p.line(O, u + 1, f, r, f)
        if not small:
            p.line(M, r - 1, z + 2, r - 1, f - 1)

    mid = (t + y) // 2 + 1
    if glass:
        p.box(a, t, b, mid, I)
        p.box(a + 1, t + 1 + v, b - 1, mid - 1, B)
        for u in range(a + 2, b - 1, 4):
            p.line(G, u, t + 4 + v, u - 1, t + 5 + v)
        p.line(O, a, mid + 2, b, mid + 2)
    else:
        for top, base in [(t + 2 + v, mid - 2), (mid + 2, y - 2 - v)]:
            if opened and small:
                panel(a + 1, top, b - 1, base)
            else:
                center = (a + b) // 2
                panel(a + 1, top, center - 1, base)
                panel(center + 1, top, b - 1, base)
    if small:
        p.line(O, b - 1, mid, b, mid)
    else:
        p.box(b - 4, mid - 1, b, mid + 2, I)
        p.box(b - 3, mid, b - 1, mid + 1, O)
        for u in (t + 6, y - 7):
            p.line(S, a, u, a, u + 3)
    if small:
        p.line(O, b, mid, b, mid + 1)
    p.line(O, a, y, b, y - v)


def newel(p, x, y, h):
    t = y - h
    p.box(x - 2, t + 2, x + 2, y, I)
    p.line(M, x - 1, t + 2, x - 1, y - 1, width=2)
    p.line(O, x - 1, t + 2, x - 1, t + 5)
    p.box(x - 2, t + 1, x + 2, t + 2, M)
    p.line(O, x - 2, t + 1, x + 1, t + 1)
    p.oval(x - 2, t - 4, x + 2, t, M, I)
    p.line(O, x - 1, t - 3, x, t - 3)


def hall_clock(p):
    # Centerline x=87. Keep the face and pendulum clear of the balcony rails.
    p.box(77, 58, 97, 109, I)
    p.box(79, 74, 95, 106, M)
    p.box(81, 76, 93, 105, I)
    p.box(82, 77, 92, 103, I)
    p.line(M, 81, 78, 81, 101)
    p.line(M, 93, 78, 93, 101)
    for x in (78, 95):
        p.box(x, 77, x + 1, 104, M)
        p.line(O, x, 79, x, 100)
        p.line(O, x, 77, x + 1, 77)
        p.line(O, x, 103, x + 1, 103)
    for x in (84, 90):
        p.line(O, x, 78, x, 88)
        p.box(x - 1, 84, x, 87, O)
    p.line(O, 87, 78, 87, 97)
    p.oval(83, 93, 91, 101, O, I)
    p.oval(85, 94, 89, 98, L)
    p.line(O, 86, 98, 89, 96)
    p.dot(89, 99, O)
    p.box(76, 104, 98, 111, M, I)
    p.line(O, 77, 105, 97, 105)
    p.box(80, 107, 94, 109, S, I)
    p.box(75, 110, 99, 112, I)
    p.line(O, 76, 110, 98, 110)
    # Broken pediment with brass finials, scalloped shoulders and an arched dial.
    p.oval(76, 52, 98, 74, M, I)
    p.box(76, 62, 98, 75, M, I)
    p.oval(79, 55, 95, 71, I)
    p.box(76, 71, 98, 75, M, I)
    p.line(O, 77, 72, 97, 72)
    p.line(O, 79, 74, 95, 74)
    for x in (76, 98):
        p.line(I, x, 53, x, 70, width=2)
        p.line(O, x, 58, x, 69)
        p.oval(x - 1, 52, x + 1, 55, O, I)
        p.line(O, x - 1, 56, x + 1, 56)
    p.line(O, 78, 57, 82, 53, 92, 53, 96, 57)
    p.line(I, 80, 54, 83, 51, 91, 51, 94, 54)
    p.oval(84, 48, 90, 54, M, I)
    p.oval(86, 50, 88, 52, O)
    p.oval(78, 54, 96, 72, O, I)
    p.oval(79, 55, 95, 71, L, I)
    for u, v in (
        (87, 57),
        (90, 58),
        (92, 60),
        (93, 63),
        (92, 66),
        (90, 68),
        (87, 69),
        (84, 68),
        (82, 66),
        (81, 63),
        (82, 60),
        (84, 58),
    ):
        p.dot(u, v, I)
    p.line(I, 83, 60, 87, 63, 91, 59)
    p.box(86, 62, 88, 64, I)
    p.dot(87, 63, O)


def rafters(p, x, used):
    """A foreshortened well cut through the continuous front of the beam."""
    # Far rim and the dark outside face of the joist, visible through the gap.
    p.poly(I, x - 10, 36, x + 9, 36, x + 15, 46, x + 12, 48, x - 13, 48, x - 15, 46)
    p.line(M, x - 10, 36, x + 9, 36)
    p.line(S, x - 9, 38, x + 8, 38, width=2)
    p.line(M, x - 8, 38, x - 8, 40)
    p.line(M, x + 7, 38, x + 7, 40)
    # Jagged nearer ends in silhouette, lit on the upper edges only.
    for side in (-1, 1):
        a = x - 1 if side == 1 else x

        def edge(n):
            return a + n * side

        p.line(M, edge(10), 37, edge(14), 43, width=2)
        p.line(O, edge(10), 37, edge(13), 42)
        p.poly(M, edge(15), 41, edge(8), 42, edge(12), 44, edge(9), 46, edge(13), 47, edge(15), 47)
        p.line(O, edge(15), 42, edge(7), 42, edge(11), 43)
        p.line(O, edge(15), 45, edge(10), 45)
        p.line(I, edge(14), 47, edge(12), 47)
    # The loose board tips down after use. Its broken end never spans the well.
    if used:
        p.poly(M, x - 10, 42, x - 7, 44, x - 5, 47, x - 8, 46)
        p.line(O, x - 10, 42, x - 6, 47)
    else:
        p.poly(M, x - 12, 42, x - 5, 39, x - 4, 41, x - 10, 44)
        p.line(O, x - 12, 42, x - 4, 39)
    # Two short splinters show the exposed thickness below the front lip.
    p.poly(I, x + 1, 47, x + 7, 45, x + 3, 52)
    p.line(M, x + 5, 46, x + 3, 50)
    p.line(I, x - 4, 47, x - 4, 49)


def lamp(p, x, y):
    # Small brass gas sconce with a bell shade.
    p.oval(x - 2, y + 4, x + 2, y + 10, I)
    p.line(O, x, y + 1, x, y + 7)
    p.line(I, x - 3, y + 6, x - 1, y + 8, x + 1, y + 8, x + 3, y + 6)
    p.box(x - 2, y + 3, x + 2, y + 4, O)
    p.box(x - 1, y + 1, x + 1, y + 4, L)
    p.line(O, x - 2, y + 5, x + 2, y + 5)
    p.line(I, x - 3, y + 5, x + 3, y + 5)
    p.dot(x, y + 7, O)


def hall(p, used):
    p.box(0, 0, 159, 127, S)
    # Recessed lancets frame the clock. No high-contrast texture behind Max.
    for x in (72, 96):
        p.oval(x, 13, x + 14, 35, I)
        p.box(x, 25, x + 14, 97, I)
        p.oval(x + 2, 16, x + 12, 35, B)
        p.box(x + 2, 26, x + 12, 95, B)
        # A leaded crossing near the crown, with one light-facing edge.
        p.line(I, x + 2, 22, x + 7, 17, x + 12, 22)
        p.line(I, x + 2, 22, x + 7, 27, x + 12, 22)
        p.line(G, x + 4, 22, x + 6, 20)
        p.line(G, x + 4, 28, x + 4, 33)
        p.line(G, x + 4, 51, x + 4, 54)
        p.line(M, x, 97, x + 14, 97)
        p.line(I, x + 7, 16, x + 7, 96)
        for y in (27, 34, 57, 68, 83):
            p.line(I, x, y, x + 14, y)
    # Roof trusses and principal posts
    p.box(0, 0, 159, 10, I)
    for x in range(-10, 170, 34):
        p.line(S, x, 0, x + 12, 12, x + 24, 0, width=4)
        p.line(M, x + 3, 0, x + 13, 10, x + 23, 0)
    p.box(0, 10, 159, 13, I)
    p.line(M, 0, 11, 159, 11)
    p.line(M, 0, 14, 71, 14)
    p.line(M, 112, 14, 159, 14)
    for x in (33, 65, 118, 147):
        p.poly(I, x - 10, 14, x + 10, 14, x + 3, 21, x + 2, 37, x - 2, 37, x - 3, 21)
        p.line(M, x - 7, 14, x, 21, x + 6, 15)
        p.line(M, x, 15, x, 37, width=2)
        p.line(O, x, 18, x, 21)
    for x in (52, 132):
        lamp(p, x, 21)
    for x in (43, 116):
        lamp(p, x, 88)
    # Balcony rails rest on their own short brackets.
    for a, b in ((0, 69), (104, 159)):
        p.box(a, 74, b, 79, I)
        p.line(O, a, 75, b, 75)
        p.line(M, a, 77, b, 77)
        for x in (a + 3, b - 3):
            p.poly(I, x - 6, 80, x + 6, 80, x, 87)
            p.line(M, x - 4, 80, x, 84, x + 4, 80)
        p.box(a, 66, b, 67, I)
        p.line(O, a, 65, b, 65)
        for x in range(a + 2, b - 1, 5):
            p.line(M, x, 68, x, 73)
            p.line(I, x + 1, 68, x + 1, 73)
            p.line(M, x - 1, 70, x, 70)
    for x in (70, 104):
        newel(p, x, 75, 13)
    for x in (0, 31, 121, 156):
        p.box(x, 80, x + 3, 112, I)
        p.line(M, x + 1, 81, x + 1, 112, width=2)
        p.line(O, x + 1, 82, x + 1, 89)
    p.line(M, 0, 108, 73, 108)
    p.line(M, 101, 108, 159, 108)
    boards(p, 113, 160)
    p.line(M, 71, 15, 71, 38)
    p.line(M, 112, 15, 112, 38)
    p.line(M, 97, 99, 111, 99)
    # Grand stairs seen head-on, with the treads receding behind the arch.
    p.oval(50, 82, 74, 106, I)
    p.box(50, 93, 74, 112, I)
    p.line(M, 49, 112, 49, 94, 50, 90, 54, 85, 58, 83, 66, 83, 70, 85, 74, 90)
    p.line(O, 50, 101, 50, 94, 52, 89, 57, 85, 66, 85, 71, 89)
    p.line(M, 53, 105, 57, 95, 67, 95, 71, 105)
    for j in range(6):
        x = 57 - j
        y = 96 + j * 3
        p.box(x, y, 124 - x, y + 1, S)
        p.line(O if j >= 3 else M, x, y, 124 - x, y)
    p.line(M, 50, 111, 57, 95)
    p.line(M, 74, 111, 67, 95)
    newel(p, 50, 112, 10)
    newel(p, 74, 112, 10)
    p.shade((72, 40, 110, 47), (S, I))
    p.shade((104, 32, 111, 39), (S, I))
    p.shade((104, 56, 111, 79), (S, I))
    p.layer('Clock and joinery')
    hall_clock(p)
    p.box(0, 44, 159, 48, I)
    p.line(O, 0, 45, 159, 45)
    p.line(M, 0, 47, 159, 47)
    for a, b in ((0, 31), (63, 101), (131, 159)):
        p.line(M, a, 42, b, 42)
    p.layer('Thresholds')
    for x, y in ((17, 45), (11, 75), (35, 75), (60, 75), (141, 75), (17, 113), (140, 113)):
        door(p, x, y, used, True, glass=x == 141)
    p.box(150, 48, 151, 63, I)
    p.shade((132, 48, 150, 63), (S, I), (G, O))
    for x in (48, 116):
        rafters(p, x, used)
    p.shade((104, 32, 111, 47), (S, I))


def foreground(p, r):
    """Two more rows of floor beneath the removable instruction strip."""
    room = m.rooms[r]
    edge = room.width - 1
    p.layer('Foreground')
    p.box(0, 128, edge, 143, S)
    if r == m.GRAVE:
        # The second course of paving sits in shadow at the grass line.
        for x in range(-7, edge + 4, 37):
            p.line(I, x, 128, x - 3, 137)
            p.line(M, x + 2, 128, x + 11, 128)
        p.box(0, 138, edge, 143, I)
        for x in (9, 37, 66, 77, 124, 145, 181, 190, 230):
            p.line(I, x - 3, 135, x, 138, x + 2, 134 - x % 3)
            p.line(I, x, 138, x + 4, 136)
            p.line(S, x + 4, 140, x + 9, 140)
    elif r == m.GYM:
        # Continue the stripe and the broken reflections of the dance lights.
        from dance import F, G, S as gold

        p.box(0, 128, edge, 143, G)
        p.line(F, 79, 128, 79, 143)
        for y in (132, 141):
            p.line(F, 0, y, edge, y)
        for x in (39, 119):
            p.line(gold, x - 1, 129, x + 1, 129)
            p.line(gold, x - 2, 135, x + 1, 135)
            p.dot(x, 138, gold)
            p.line(F, x + 14, 133, x + 14, 140)
            p.line(F, x - 23, 128, x - 23, 131)
    elif r >= m.LOBBY:
        p.line(I, 0, 128, edge, 128)
        for x in range(0, room.width + 8, 32):
            p.line(I, x - 1, 129, x - 5, 142)
        p.line(I, 0, 143, edge, 143)
    elif room.rise:
        for x in range(4, room.width, 16):
            if room.feet(x) < 104:
                p.line(I, x, 128, x, 137)
                p.line(M, x + 1, 128, x + 1, 137)
        for x in range(0, room.width, 4):
            if room.feet(x) == 114:
                for y in (129, 134):
                    p.line(M, x, y, x + 3, y)
        p.box(0, 138, edge, 143, I)
        p.line(M, 0, 139, edge, 139)
        p.box(0, 140, edge, 141, S)
    else:
        for x in range(38, room.width, 67):
            p.line(I, x - 1, 128, x - 2, 129)
        for y, start in ((130, 21), (135, 51), (140, 9)):
            p.line(M, 0, y, edge, y)
            for x in range(start, room.width, 67):
                p.line(I, x, y, x - 2, y + 4)
                p.line(M, x + 8, y + 2, x + 20, y + 2)


def paint(r, used=False):
    p = Plate((256, 144), pens(f'maze-{r}'))
    if r == m.FOYER:
        hall(p, used)
    elif r == m.GRAVE:
        cemetery(p, used)
    elif r < m.LOBBY:
        woodwork(p, r)
        if r == m.PARLOR:
            p.shade((64, 80, 167, 103), (M, S))
        p.layer('Room furnishings')
        rooms = {
            m.DINING: dining,
            m.KITCHEN: kitchen,
            m.ATTIC: attic,
            m.PORTRAIT: portrait,
            m.NURSERY: nursery,
            m.PARLOR: parlor,
            m.LIBRARY: house_library,
            m.TRUNK: trunks,
        }
        rooms[r](p)
        p.layer('Thresholds')
        for d in m.rooms[r].doors:
            if d.style == 'door':
                door(p, d.x, m.rooms[r].feet(d.x), used)
            else:
                opening(p, r, d.x, used)
    else:
        from school import school

        school(p, r, used)
    foreground(p, r)
    return p


def woodwork(p, r):
    """One continuous wall and baseboard across the entire scroll."""
    room = m.rooms[r]
    p.box(0, 0, 247, 127, S)
    p.box(0, 0, 247, 5, I)
    p.line(M, 0, 1, 247, 1)
    p.line(M, 0, 6, 247, 6)
    p.line(I, 0, 7, 247, 7)
    if r not in (m.ATTIC, m.TRUNK, m.NURSERY):
        # Console brackets support the crown, leaving the actor lane clear.
        for x in (14,) if room.rise else (14, 227):
            p.poly(I, x - 14, 8, x + 15, 8, x + 6, 14, x + 4, 28, x - 3, 28, x - 5, 15)
            p.box(x - 3, 14, x + 3, 29, M)
            p.box(x - 2, 16, x + 1, 30, S)
            p.line(O, x - 5, 13, x + 5, 13)
            p.line(M, x - 9, 9, x + 9, 9)
            p.line(I, x - 6, 30, x + 6, 30)
            p.line(M, x - 4, 31, x + 4, 31)
    if not room.rise:
        y = room.floor
        p.box(0, y - 24, 247, y - 1, I)
        p.line(M, 0, y - 25, 247, y - 25)
        p.line(M, 0, y - 22, 247, y - 22)
        for u in range(-6, 248, 16):
            p.box(u, y - 20, u + 13, y - 5, S)
            p.line(M, u + 1, y - 6, u + 12, y - 6)
            p.line(M, u + 12, y - 16, u + 12, y - 6)
        p.line(M, 0, y - 3, 247, y - 3)
        boards(p, y)
    else:
        # The course climbs one tread per four world pixels.
        for x in range(248):
            f = room.feet(x)
            p.line(I, x, f, x, 127)
            p.line(M, x, f + 1, x, f + 2)
            p.line(S, x, f + 4, x, 127)
            p.dot(x, f, O)
            if x % 4 == 0 and x > 0 and f != room.feet(x - 1):
                p.line(I, x, f + 1, x, room.feet(x - 1))
            if x % 16 == 4 and f < 104:
                p.line(I, x, f + 7, x, 127)
                p.line(M, x + 1, f + 7, x + 1, 127)
        # A continuous stringer above the boxed panelling.
        for x in range(248):
            f = room.feet(x)
            if f < 108:
                p.line(I, x, f + 4, x, f + 5)
                p.dot(x, f + 6, M)
        for x in range(0, 248, 4):
            f = room.feet(x)
            if f == 114:
                p.line(M, x, 119, x + 3, 119)
                p.line(M, x, 124, x + 3, 124)


def stairs(p, a, b, r):
    # Slender spindles leave the entire line of treads visible.
    f = m.rooms[r].feet
    for x in range(a + 8, b, 8):
        y = f(x)
        p.line(I, x - 1, y - 18, x - 1, y - 1, width=3)
        p.line(M, x, y - 17, x, y - 2)
        p.box(x - 1, y - 11, x + 1, y - 9, M)
        p.line(O, x, y - 11, x, y - 10)
    p.line(I, a, f(a) - 17, b, f(b) - 17, width=4)
    p.line(M, a, f(a) - 18, b, f(b) - 18, width=2)
    p.line(O, a, f(a) - 19, b, f(b) - 19)
    for x in (a, b):
        newel(p, x, f(x) - 1, 20)


def sash(p, a, t, w, h, moon=False):
    """Moonlight above a distant tree line, divided by the sash."""
    r = a + w - 1
    b = t + h - 1
    p.box(a, t, r, b, I)
    p.box(a + 2, t + 2, r - 2, b - 3, B)
    if moon:
        p.oval(a + 6, t + 6, a + 17, t + 17, G)
        p.oval(a + 9, t + 4, a + 18, t + 14, B)
    for x, high in [(a + 5, 13), (a + 12, 9), (r - 10, 16), (r - 5, 12)]:
        p.poly(I, x - 5, b - 3, x, b - high, x + 4, b - 3)
    p.line(G, a + 3, t + 3, a + 3, b - 9)
    for x in range(a + 12, r - 4, 12):
        p.line(I, x, t + 1, x, b - 1, width=2)
    for y in range(t + 16, b - 5, 15):
        p.line(I, a + 1, y, r - 1, y, width=2)
    p.line(B, a, b - 1, r, b - 1)


def curtain(p, a, t, b, side):
    p.poly(
        R,
        a,
        t,
        a + side * 18,
        t,
        a + side * 15,
        t + 11,
        a + side * 7,
        t + 25,
        a + side * 10,
        b,
        a,
        b,
        edge=I,
    )
    p.line(I, a + side * 7, t + 1, a + side * 7, t + 12, a + side * 4, t + 24)
    p.line(S, a + side * 13, t + 2, a + side * 11, t + 12, a + side * 6, t + 22)
    p.line(I, a + side * 4, t + 26, a + side * 6, b - 2)
    p.line(O, a, t + 25, a + side * 7, t + 25, width=2)


def chest(p, x, y, w, h):
    p.box(x + 1, y - h - 2, x + w - 2, y - 1, I)
    p.box(x, y - h, x + w - 1, y - 1, M, I)
    p.line(O, x + 2, y - h - 1, x + w - 3, y - h - 1)
    p.line(I, x, y - h + 4, x + w - 1, y - h + 4)
    p.line(S, x + 1, y - 3, x + w - 2, y - 3, width=2)
    for u in (x + 4, x + w - 6):
        p.line(I, u, y - h, u, y - 1, width=2)
        p.line(O, u, y - h + 1, u, y - h + 2)
        p.line(O, u, y - 3, u + 1, y - 3)
    mid = x + w // 2
    p.box(mid - 2, y - h + 3, mid + 2, y - h + 7, O, I)
    p.dot(mid, y - h + 5, I)


def dining(p):
    sash(p, 88, 16, 72, 64)
    for x, sign in ((76, 1), (171, -1)):
        curtain(p, x, 16, 79, sign)
    p.line(I, 76, 14, 171, 14, width=3)
    p.line(O, 76, 13, 171, 13)
    for x in (52, 188):
        lamp(p, x, 44)
    p.shade((88, 16, 95, 79), (G, B), (O, I))
    p.shade((152, 16, 159, 79), (O, I))
    # A pair of carved chairs around the long oak table.
    for x in (63, 184):
        p.box(x - 7, 72, x + 7, 92, M, I)
        p.box(x - 5, 74, x + 5, 89, S, I)
        p.oval(x - 4, 78, x + 4, 86, M)
        p.line(O, x - 5, 72, x + 5, 72)
        for u in (x - 7, x + 6):
            p.line(I, u, 71, u, 107, width=2)
            p.line(O, u, 76, u, 92)
        p.box(x - 8, 91, x + 8, 94, I)
        p.line(M, x - 7, 91, x + 7, 91)
    for x in (83, 164):
        p.box(x - 3, 89, x + 3, 107, M, I)
        p.oval(x - 4, 92, x + 4, 99, M, I)
        p.line(O, x - 2, 94, x - 2, 96)
        p.line(I, x - 4, 107, x + 4, 107)
    p.box(74, 84, 173, 91, M, I)
    p.line(O, 74, 84, 173, 84)
    p.line(S, 75, 89, 172, 89)
    for x in (93, 151):
        p.box(x - 6, 82, x + 6, 84, O, I)
        p.line(O, x - 3, 82, x + 3, 82)
        p.poly(O, x - 5, 85, x + 5, 85, x, 95, edge=I)
        p.line(M, x - 2, 87, x, 90, x + 2, 87)
    for x in (108, 137):
        p.line(O, x - 2, 83, x + 2, 83)
        p.line(O, x, 80, x, 83)
        p.box(x - 2, 78, x + 2, 80, O, I)
    # Restrained brass chandelier, five distinct flames.
    p.line(I, 124, 7, 124, 31, width=2)
    p.oval(121, 30, 127, 36, O, I)
    p.line(I, 124, 34, 124, 48, width=3)
    p.line(O, 124, 35, 124, 47)
    for x, y in ((106, 36), (115, 41), (133, 41), (142, 36)):
        p.line(I, x, y, x, y + 7, 124, 48, width=3)
        p.line(O, x, y, x, y + 6, 124, 47)
        p.line(O, x - 2, y + 1, x + 2, y + 1)
        p.box(x - 1, y - 3, x + 1, y, L)
        p.line(L, x, y - 5, x, y - 4)
    p.oval(121, 46, 127, 52, O, I)
    p.shade((96, 16, 151, 55), (G, B))
    p.shade((88, 72, 159, 79), (O, B))


def kitchen(p):
    sash(p, 152, 16, 40, 32)
    p.line(I, 151, 48, 192, 48, width=2)
    for u in (44, 102):
        p.line(I, u, 34, u, 43, width=2)
    p.line(I, 37, 39, 111, 39, width=3)
    p.line(O, 38, 39, 110, 39)
    for u, r, h in ((45, 7, 11), (62, 7, 8), (77, 5, 10), (90, 5, 7), (103, 5, 12)):
        v = 41 + h
        p.line(I, u, 41, u, v, width=2)
        p.dot(u, 41, O)
        p.oval(u - r, v, u + r, v + 2 * r, I)
        p.oval(u - r + 1, v + 1, u + r - 1, v + 2 * r - 1, M)
        p.oval(u - r + 2, v + 2, u + r - 2, v + 2 * r - 2, S)
        p.line(O, u - r + 2, v + 3, u - r + 3, v + 2)
    # Stone counter with two recessed doors and a copper kettle.
    p.box(35, 90, 110, 113, I)
    for u in (37, 55, 73, 91):
        p.box(u, 91, u + 15, 111, M)
        p.box(u + 2, 96, u + 13, 109, S, I)
        p.line(O, u + 6, 93, u + 9, 93)
    p.box(33, 86, 112, 90, I)
    p.line(O, 34, 87, 111, 87, width=2)
    p.oval(46, 69, 60, 84, I)
    p.oval(48, 71, 58, 80, S)
    p.poly(M, 45, 82, 40, 76, 43, 76, 49, 79, edge=I)
    p.oval(44, 75, 62, 86, M, I)
    p.line(O, 47, 81, 49, 78, 54, 78)
    p.line(I, 47, 75, 59, 75, width=2)
    p.line(O, 51, 74, 54, 74)
    for x, h in ((66, 10), (75, 14), (84, 8)):
        p.box(x, 86 - h, x + 7, 85, M, I)
        p.line(O, x, 86 - h, x + 7, 86 - h)
    # The cabinetry is behind the stair stringer, not laid over the treads.
    for x in range(76, 115):
        p.box(x, m.rooms[m.KITCHEN].feet(x), x, 114, 255)
    p.shade((168, 40, 175, 47), (B, I))
    stairs(p, 76, 172, m.KITCHEN)


def attic(p):
    for x in (0, 73, 157, 234):
        p.box(x, 0, x + 6, m.rooms[m.ATTIC].feet(x) - 1, I)
        p.line(M, x + 5, 8, x + 5, m.rooms[m.ATTIC].feet(x) - 1)
        p.line(I, x + 4, 33, x + 34, 5, width=6)
        p.line(M, x + 8, 33, x + 36, 6)
    p.line(I, 0, 7, 247, 7, width=5)
    for x in (28, 50, 71, 138, 195, 218):
        p.line(I, x, 7, x, m.rooms[m.ATTIC].feet(x) - 1)
    p.shade((96, 8, 127, 39), (M, I))
    p.oval(97, 10, 126, 39, B, I)
    p.oval(100, 13, 123, 36, G, I)
    p.line(I, 111, 12, 111, 37, width=2)
    p.line(I, 99, 24, 124, 24, width=2)
    p.line(B, 102, 20, 105, 16)
    p.line(B, 118, 32, 121, 28)
    chest(p, 36, 114, 34, 17)
    p.box(47, 97, 63, 102, R, I)
    p.box(48, 100, 55, 109, R)
    p.line(I, 48, 101, 48, 110, 55, 110, 55, 100)
    p.line(O, 50, 104, 50, 108)
    p.shade((48, 96, 63, 111), (M, S))
    stairs(p, 84, 116, m.ATTIC)
    stairs(p, 148, 184, m.ATTIC)


def portrait(p):
    # Four people, with independent profiles and period collars.
    for i, (x, y) in enumerate(((36, 40), (76, 22), (116, 10), (157, 10))):
        w = 32 if i == 3 else 28
        h = 36 if i == 3 else 32
        p.box(x + 2, y + 2, x + w + 1, y + h + 2, I)
        p.box(x, y, x + w - 1, y + h, M, I)
        p.frame(x + 2, y + 2, x + w - 3, y + h - 2, O)
        p.box(x + 3, y + 3, x + w - 4, y + h - 3, I)
        cx = x + w // 2
        cy = y + 14
        z = 1 if i in (0, 2) else -1
        p.oval(cx - 6, cy - 8, cx + 6, cy + 6, S)
        p.oval(cx - 4, cy - 5, cx + 4, cy + 5, M)
        p.poly(
            O,
            cx + z,
            cy - 5,
            cx + 4 * z,
            cy - 3,
            cx + 6 * z,
            cy + 1,
            cx + 4 * z,
            cy + 1,
            cx + 3 * z,
            cy + 5,
            cx,
            cy + 5,
            cx - 2 * z,
            cy + 2,
        )
        p.line(I, cx + 2 * z, cy - 1, cx + 3 * z, cy - 1)
        if i == 0:
            # Short hair, a small Eton collar.
            p.line(S, cx - 2, cy - 5, cx + 3, cy - 4, width=2)
            p.line(M, cx - 3, cy - 5, cx - 1, cy - 6)
        if i == 2:
            # Turned head, hair pinned up and one pearl.
            p.oval(cx - 8, cy - 7, cx - 3, cy - 2, S)
            p.line(M, cx - 6, cy - 5, cx - 3, cy - 5)
            p.dot(cx - 4, cy + 2, O)
        if i in (1, 3):
            p.poly(
                S,
                cx + z,
                cy - 5,
                cx - 4 * z,
                cy,
                cx - 3 * z,
                cy + 8,
                cx - 7 * z,
                cy + 9,
                cx - 7 * z,
                cy - 4,
                cx,
                cy - 8,
            )
        p.poly(S, cx - 9, y + h - 4, cx - 8, cy + 9, cx, cy + 4, cx + 8, cy + 9, cx + 9, y + h - 4)
        p.poly(M, cx - 5, cy + 6, cx, cy + 8, cx + 5, cy + 6, cx, cy + 12)
        p.line(O, cx, cy + 7, cx + 3 * z, cy + 6)
        if i == 0:
            p.poly(O, cx - 4, cy + 6, cx - 1, cy + 7, cx - 2, cy + 9)
            p.poly(O, cx + 4, cy + 6, cx + 1, cy + 7, cx + 2, cy + 9)
        elif i == 1:
            # Ribbon in the little girl's bob.
            p.poly(M, cx + 2, cy - 6, cx + 7, cy - 8, cx + 7, cy - 4)
            p.poly(M, cx + 6, cy - 6, cx + 1, cy - 8, cx + 1, cy - 4)
            p.dot(cx + 4, cy - 6, O)
            p.line(M, cx + 3, cy + 1, cx + 3, cy + 4, cx + 5, cy + 5)
        elif i == 3:
            # A side part, moustache, raised collar and narrow tie.
            p.line(M, cx - 4, cy - 7, cx + 1, cy - 6, cx + 5, cy - 3)
            p.line(S, cx - 4, cy + 2, cx - 1, cy + 2, cx, cy + 3)
            p.poly(I, cx + 4, cy - 1, cx + 9, cy, cx + 8, cy + 8, cx + 4, cy + 6)
            p.poly(O, cx - 4, cy + 6, cx, cy + 7, cx + 4, cy + 6, cx, cy + 13)
            p.line(I, cx, cy + 8, cx, cy + 17)
            p.line(M, cx + 1, cy + 9, cx + 1, cy + 16)
    lamp(p, 204, 36)
    stairs(p, 40, 128, m.PORTRAIT)


def nursery(p):
    # A quieter paper repeat, a star mobile and a patchwork quilt.
    for y in (14, 33, 52, 71):
        for x in range(9 + (y // 22 % 2) * 12, 248, 24):
            if (48 < x < 110 and y >= 32) or (y >= 56 and not 40 < x < 204):
                continue
            p.stamp(x, y, [V], ('.0.', '000', '.0.'))
    sash(p, 120, 16, 48, 64, True)
    p.box(117, 80, 170, 82, I)
    p.line(O, 118, 80, 169, 80)
    p.line(I, 114, 13, 173, 13, width=2)
    for x in (112, 168):
        p.box(x, 15, x + 7, 74, M, I)
        p.line(O, x + 2, 17, x + 2, 69)
        p.line(I, x + 5, 16, x + 5, 73)
        p.line(O, x, 45, x + 7, 45, width=2)
    p.shade((128, 72, 135, 79), (B, I))
    # Moonlit rug and cradle.
    p.poly(I, 57, 110, 147, 110, 158, 119, 45, 119)
    p.poly(M, 58, 111, 146, 111, 154, 117, 50, 117)
    p.poly(S, 63, 112, 140, 112, 144, 115, 59, 115)
    p.line(I, 61, 106, 69, 109, 129, 109, 137, 106, width=2)
    p.box(67, 75, 131, 103, I)
    p.box(69, 77, 129, 99, S)
    p.box(71, 80, 127, 88, M)
    p.line(O, 72, 80, 126, 80)
    for x in range(71, 130, 5):
        p.box(x, 86, x + 2, 99, I)
        p.line(M, x, 86, x, 98)
    p.box(66, 84, 132, 87, M, I)
    p.line(O, 68, 85, 130, 85)
    for x in (67, 131):
        newel(p, x, 108, 32)
    # Folded blanket and sleeping bear
    p.box(95, 83, 111, 96, R, I)
    p.line(O, 97, 93, 109, 93)
    p.line(S, 107, 85, 107, 92)
    for x in (79, 87):
        p.oval(x - 2, 70, x + 2, 74, O, I)
    p.oval(77, 71, 89, 81, O, I)
    p.line(I, 80, 75, 81, 75)
    p.line(I, 85, 75, 86, 75)
    p.line(I, 82, 78, 84, 78)
    p.oval(77, 79, 83, 84, O, I)
    p.shade((96, 80, 111, 103), (M, S))
    # Ribbon-hung stars.
    p.line(I, 79, 8, 79, 31)
    p.line(O, 56, 38, 79, 29, 102, 38)
    for x, h in ((56, 53), (79, 47), (102, 56)):
        p.line(I, x, 38 if x != 79 else 30, x, h)
        p.stamp(
            x - 3,
            h - 3,
            [O, L],
            ('...0...', '...0...', '0011100', '.01110.', '..111..', '.00.00.', '.0...0.'),
        )
    p.box(177, 89, 201, 107, M, I)
    p.frame(179, 91, 199, 98, I)
    p.line(O, 187, 94, 191, 94)
    p.line(I, 188, 78, 188, 87, width=3)
    p.line(I, 181, 88, 195, 88)
    p.poly(O, 181, 68, 195, 68, 199, 79, 177, 79, edge=I)
    p.line(M, 193, 69, 196, 78, width=2)


def parlor(p):
    # A sunset reflected in the tall stained-glass window.
    p.box(64, 16, 167, 79, I)
    for x in range(65, 161, 17):
        p.box(x + 1, 19, x + 15, 76, M)
        p.box(x + 1, 34, x + 15, 56, O)
        p.line(I, x + 1, 33, x + 15, 33)
        p.line(I, x + 1, 50, x + 15, 50)
        p.line(I, x + 1, 65, x + 15, 65)
        p.line(S, x + 1, 27, x + 8, 20, x + 15, 27)
    p.line(I, 53, 14, 178, 14, width=2)
    for x, sign in ((56, 1), (175, -1)):
        curtain(p, x, 16, 79, sign)
    # Rolled arms, turned feet and a small center cushion.
    p.box(73, 76, 153, 102, I)
    p.oval(73, 66, 107, 87, R, I)
    p.oval(116, 66, 153, 87, R, I)
    p.oval(90, 63, 135, 88, R, I)
    p.box(74, 74, 152, 90, R)
    p.line(O, 79, 69, 88, 67, 96, 69, 105, 65, 119, 65, 129, 69, 141, 67, 147, 69)
    for x in (76, 147):
        p.box(x, 97, x + 4, 107, M, I)
        p.line(O, x + 1, 103, x + 2, 103)
    for u in (87, 100, 113, 126, 139):
        p.oval(u - 1, 77, u + 1, 79, S)
    p.box(72, 89, 154, 97, R, I)
    p.line(O, 73, 90, 153, 90)
    for x in (73, 153):
        p.box(x - 5, 86, x + 5, 100, R, I)
        p.oval(x - 7, 80, x + 7, 92, R, I)
        p.oval(x - 4, 82, x + 4, 90, S)
        p.oval(x - 2, 84, x + 2, 88, R)
        p.line(O, x - 3, 81, x + 2, 81)
    lamp(p, 188, 52)
    for x in (68, 84, 136, 152):
        p.poly(I, x, 66, x + 5, 52 + (x % 5), x + 10, 66)
    p.shade((56, 16, 175, 79), (M, S))
    p.shade((64, 72, 167, 103), (M, S))
    for x in (76, 147):
        p.box(x, 98, x + 4, 107, S, I)
        p.line(O, x + 1, 103, x + 2, 103)


def house_library(p):
    # Books are grouped in small colour families with breathing room between stacks.
    for index, a in enumerate((35, 77, 119, 161)):
        p.box(a, 12, a + 39, 103, I)
        p.line(O, a, 13, a + 39, 13)
        p.box(a + 1, 15, a + 2, 99, M)
        for n, y in enumerate((32, 50, 68, 86, 104)):
            p.line(M, a + 1, y, a + 38, y, width=2)
            x = a + 5
            for j, h in enumerate((11, 14, 12, 12, 10, 9, 14)):
                height = h - ((index + n * 2 + j) % 3)
                c = (S, M, M, S, O, M, S)[(j + index + n) % 7]
                if j == 5:
                    p.poly(c, x, y - height, x + 2, y - height, x + 5, y - 1, x + 3, y - 1)
                    x += 2
                else:
                    p.box(x, y - height, x + 2, y - 1, c)
                    if j % 3 == 0:
                        p.line(M if c != M else S, x, y - height + 3, x + 2, y - height + 3)
                x += 4
    for x in range(35, 203):
        if 152 <= x <= 192:
            p.box(x, 50, x, 69, S)
        p.box(x, m.rooms[m.LIBRARY].feet(x), x, 114, 255)
    stairs(p, 64, 152, m.LIBRARY)
    # Top return beyond the flight, seen against the books.
    p.line(I, 152, 51, 191, 51, width=3)
    p.line(O, 152, 50, 191, 50)
    for x in (160, 168, 176, 184):
        p.line(I, x, 52, x, 69, width=3)
        p.line(M, x, 53, x, 69)
    newel(p, 191, 69, 20)


def trunks(p):
    for a in (38, 116, 190):
        p.line(I, a, 6, a, 83, width=5)
        p.line(M, a + 2, 6, a + 2, 83)
        p.line(I, a, 36, a + 34, 5, width=6)
        p.line(M, a, 40, a + 36, 7)
    chest(p, 45, 108, 49, 25)
    chest(p, 53, 81, 36, 16)
    chest(p, 100, 108, 35, 17)
    # One open trunk among the closed luggage.
    p.box(140, 69, 172, 96, M, I)
    p.box(143, 72, 169, 90, S, I)
    chest(p, 137, 108, 39, 16)
    p.line(I, 137, 93, 175, 93, width=3)
    lamp(p, 84, 32)


def opening(p, r, x, used):
    # A dark shaft with a foreshortened sill. No false return ladder.
    y = m.rooms[r].feet(x)
    a = x - 15
    b = x + 14
    if r == m.PARLOR:
        p.box(a, 42, b, y - 3, M, I)
        p.box(a + 2, 45, b - 2, y - 5, I)
        p.box(a + 4, 46, b - 4, 72, O)
        p.line(I, x, 46, x, 73, width=2)
        p.line(I, a + 4, 57, b - 4, 57, width=2)
        p.line(M, a + 1, 74, b - 1, 74, width=2)
        p.line(O, a, 74, b, 74)
        # Outside, rails recede below the sill.
        p.line(M, a + 3, 89, a + 9, 95, a + 9, 103)
        p.line(M, b - 3, 89, b - 9, 95, b - 9, 103)
        for dx in (4, 8):
            p.line(S, a + dx, 90 + dx, a + dx, 102)
            p.line(S, b - dx, 90 + dx, b - dx, 102)
    if r == m.TRUNK:
        p.poly(I, a - 1, y - 2, a + 3, y - 18, b - 3, y - 18, b + 1, y - 2)
        p.box(a + 1, y - 31, b - 1, y - 18, M, I)
        p.box(a + 4, y - 28, b - 4, y - 20, S, I)
        p.line(O, a + 3, y - 30, b - 3, y - 30)
        p.line(M, a + 6, y - 17, a + 8, y - 8)
        p.line(M, b - 6, y - 17, b - 8, y - 8)
    if r == m.LIBRARY:
        for u in (a + 2, b - 2):
            newel(p, u, y - 5, 17)
        for u in range(0, 2):
            d = 1 - 2 * u
            xx = x - d * 13
            p.line(I, xx, y - 20, xx + 8 * d, y - 10, width=3)
            p.line(O, xx, y - 20, xx + 8 * d, y - 10)
            p.line(M, xx + 5 * d, y - 13, xx + 5 * d, y - 2)
    p.poly(I, a - 2, y + 5, a + 3, y - 7, b - 3, y - 7, b + 2, y + 5)
    for u in (a, b):
        d = 1 if u == a else -1
        p.line(M, u + 3 * d, y - 7, u - 2 * d, y + 5, width=2)
        p.line(O, u + 3 * d, y - 7, u - 2 * d, y + 4)
    # The lower risers retreat into shadow. The chute is smooth.
    if r != m.TRUNK:
        for j in range(3):
            p.line(S if j < 2 else M, a + 6 - j, y - 6 + j * 4, b - 6 + j, y - 6 + j * 4)
    p.line(I, a - 2, y + 6, b + 2, y + 6)
    p.line(O, a - 1, y + 7, b + 1, y + 7)
    if r == m.TRUNK:
        u = x - 6
        # Slips further down the brass lip once the chute has been used.
        h = 4 if used else 0
        p.poly(
            R,
            u,
            y - 15 + h,
            u + 10,
            y - 15 + h,
            u + 9,
            y - 8 + h,
            u + 12,
            y - 4 + h,
            u + 1,
            y - 4 + h,
            edge=I,
        )
        p.line(O, u + 3, y - 14 + h, u + 4, y - 6 + h)
        p.shade((192, 88, 207, 111), (M, S))
    elif used:
        p.line(M, a + 3, y - 2, x, y + 3, width=2)
        p.line(O, a + 3, y - 3, x, y + 2)


def cemetery(p, used):
    """Moon, trees and ironwork carry the last silhouettes of the skate home."""
    p.box(0, 0, 247, 127, B)
    p.oval(62, 12, 81, 31, L)
    p.oval(68, 9, 84, 26, B)
    for x, y, w in ((1, 16, 27), (29, 29, 24), (83, 36, 31), (125, 17, 23), (92, 8, 24)):
        p.poly(G, x, y, x + 6, y - 1, x + 9, y - 3, x + w - 6, y - 3, x + w - 4, y - 1, x + w, y)
    # Long, stepped banks of distant branches and masonry.
    p.poly(
        S,
        0,
        59,
        19,
        56,
        33,
        59,
        47,
        57,
        60,
        61,
        87,
        64,
        98,
        61,
        114,
        63,
        133,
        58,
        164,
        57,
        168,
        114,
        0,
        114,
    )
    for x, h in ((3, 59), (18, 42), (32, 48), (59, 28), (104, 33), (119, 46), (145, 54), (158, 31)):
        p.poly(
            S,
            x - 11,
            73,
            x - 8,
            69,
            x - 5,
            84 - h,
            x - 3,
            80 - h,
            x,
            74 - h,
            x + 7,
            77 - h,
            x + 8,
            82 - h,
            x + 11,
            88 - h,
            x + 13,
            72,
        )
    p.line(B, 24, 72, 60, 72)
    p.line(B, 77, 69, 96, 69)
    p.layer('Ironwork and headstones')
    # A twisted ash on the left frames the initial view.
    p.poly(
        I,
        0,
        108,
        9,
        95,
        12,
        74,
        10,
        54,
        0,
        35,
        0,
        28,
        13,
        45,
        17,
        37,
        15,
        20,
        18,
        6,
        20,
        19,
        21,
        36,
        29,
        29,
        36,
        15,
        34,
        29,
        51,
        21,
        35,
        33,
        20,
        50,
        18,
        62,
        28,
        55,
        46,
        48,
        36,
        55,
        30,
        57,
        19,
        70,
        20,
        92,
        28,
        109,
    )
    for branch in (
        (3, 36, 3, 20, 9, 9),
        (18, 30, 27, 22, 29, 5),
        (25, 24, 39, 6, 45, 4),
        (22, 48, 43, 38, 52, 38, 57, 34),
        (38, 54, 50, 46, 57, 45),
        (32, 31, 49, 17, 55, 17),
        (19, 21, 12, 16, 10, 9),
    ):
        p.line(I, *branch)
    p.line(B, 19, 81, 17, 70, 17, 50, 20, 41)
    for x in range(3, 161, 7):
        p.line(I, x, 79, x, 109)
        p.line(I, x - 1, 80, x, 78, x + 1, 80)
    for y in (83, 94):
        p.line(I, 0, y, 162, y)
    for x, h, w in (
        (6, 20, 6),
        (33, 24, 8),
        (52, 15, 5),
        (76, 34, 10),
        (102, 18, 7),
        (126, 26, 9),
        (145, 17, 5),
    ):
        y = 110 - h
        p.oval(x - w, y, x + w, y + 2 * w, S, I)
        p.box(x - w, y + w, x + w, 109, S, I)
        p.line(S, x - w + 1, y + w, x + w - 1, y + w)
        p.line(B, x - w + 1, y + w, x - w + 2, y + 4, x - 1, y + 2)
        p.line(B, x - w + 1, y + w, x - w + 1, 104)
        p.line(I, x - 3, y + 7, x + 3, y + 7)
        if w >= 8:
            p.line(B, x - 4, y + 12, x + 4, y + 12)
            p.line(B, x - 2, y + 15, x + 2, y + 15)
            p.line(I, x, y + 4, x, y + 10)
        p.box(x - w - 2, 106, x + w + 2, 111, I)
        p.line(B, x - w, 107, x + w, 107)
    # Porch, steep gable and the same clockwork transom as the cemetery gate.
    p.layer('Creel porch')
    p.box(160, 42, 247, 113, S)
    p.poly(I, 155, 45, 178, 7, 247, 7, 247, 49, 155, 49)
    for y in (16, 23, 30, 37):
        p.line(S, 181, y, 247, y)
    p.poly(S, 183, 45, 216, 1, 247, 42, 247, 45)
    p.line(I, 180, 45, 216, 0, 249, 41, width=6)
    p.line(O, 183, 46, 216, 4, 248, 44, width=2)
    p.shade((208, 0, 223, 7), (S, I))
    p.line(M, 188, 46, 216, 10, 246, 45, width=2)
    p.oval(207, 17, 225, 40, I)
    p.box(207, 26, 225, 45, I)
    p.oval(209, 20, 223, 36, M)
    p.box(209, 27, 223, 41, M)
    for x in (213, 219):
        p.line(I, x, 21, x, 41)
    p.line(I, 209, 29, 223, 29, width=2)
    p.line(O, 204, 43, 228, 43)
    p.box(152, 47, 247, 52, I)
    p.line(O, 152, 48, 247, 48)
    p.line(M, 152, 50, 247, 50)
    p.box(166, 61, 185, 89, I)
    p.box(168, 63, 183, 86, B)
    p.line(I, 175, 62, 175, 87, width=2)
    p.line(I, 167, 76, 184, 76, width=2)
    p.line(G, 170, 65, 170, 72)
    p.line(B, 165, 86, 185, 86)
    p.line(I, 164, 90, 187, 90)
    for u in range(164, 199, 5):
        p.line(I, u, 95, u, 108, width=2)
    p.line(I, 160, 94, 200, 94, width=3)
    p.line(M, 160, 93, 200, 93)
    for x in (158, 193, 239):
        p.poly(I, x - 6, 52, x + 9, 52, x + 3, 64, x + 3, 109, x - 3, 109, x - 3, 65)
        p.line(M, x - 1, 55, x - 1, 109, width=2)
        for y in (56, 61, 96, 102):
            p.box(x - 4, y, x + 4, y + 2, I)
            p.line(O, x - 3, y, x + 3, y)
    p.box(154, 107, 247, 113, I)
    p.line(M, 155, 107, 247, 107)
    for y in range(106, 114, 3):
        p.line(O, 198 - (y - 106) // 2, y, 234 + (y - 106) // 2, y, width=2)
    p.box(0, 114, 247, 127, I)
    p.line(M, 0, 114, 247, 114)
    p.box(0, 117, 247, 125, S)
    for x in range(13, 248, 37):
        p.line(I, x, 117, x - 3, 125)
    p.layer('Thresholds')
    p.oval(200, 49, 231, 69, I)
    p.box(200, 56, 231, 61, I)
    p.oval(203, 51, 228, 65, O)
    p.line(I, 206, 53, 216, 60, 225, 53)
    p.line(I, 216, 51, 216, 59)
    p.box(200, 60, 231, 105, I)
    door(p, 216, 106, used)
    p.shade((201, 61, 230, 105), (M, O), (O, M))
    p.box(203, 61, 228, 62, M)


def author_masters(room_ids, master, overlays):
    from PIL import Image, ImageChops
    from illustration import save_layers
    from piggy.paint import save

    scenes = []
    patches = []
    for r in room_ids:
        scene = paint(r)
        used = paint(r, True).composite()
        original = scene.composite()
        delta = ImageChops.difference(original.convert('RGB'), used.convert('RGB'))
        r1, g1, b1 = delta.split()
        mask = ImageChops.lighter(r1, ImageChops.lighter(g1, b1)).point(lambda n: 255 if n else 0)
        patch = Image.new('RGBA', used.size)
        patch.paste(used, (0, 0), mask)
        patches.append(patch)
        scenes.append(scene)
    save_layers(master, scenes)
    save(overlays, [('Turned leaves and used openings', patches)], scenes[0].size)
