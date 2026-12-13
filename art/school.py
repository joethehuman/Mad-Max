"""Hawkins School. Shared architecture, metalwork and fixtures for both routes."""

import maze_map as m
from illustration import Plate, pens
from lettering import lettering

I, S, T, G, W, L, O, R = range(8)  # ink, shadow, teal, sea glass, plaster, cream, oak, red


def interior(p, y=108):
    w = p.size[0] - 1
    p.box(0, 0, w, y, W)
    p.box(0, 0, w, 9, S)
    p.line(I, 0, 10, w, 10, width=2)
    p.line(W, 0, 8, w, 8)
    p.line(S, 0, 13, w, 13)
    p.box(0, 64, w, y - 4, T)
    p.line(I, 0, 64, w, 64)
    p.line(G, 0, 65, w, 65)
    p.line(S, 0, y - 5, w, y - 5)
    p.box(0, y - 4, w, y - 1, I)
    p.line(S, 0, y - 3, w, y - 3)
    p.line(S, 0, y - 16, w, y - 16)
    if y == 120:
        for u in range(8, w + 1, 48):
            p.line(S, u, 67, u, y - 17)
        p.line(S, 0, 68, w, 68)
    floor(p, y)


def floor(p, y):
    w = p.size[0] - 1
    p.box(0, y, w, p.size[1] - 1, S)
    p.line(W, 0, y, w, y)
    p.line(I, 0, y + 1, w, y + 1)
    for u in range(0, w + 1, 32):
        p.line(I, u + 3, y + 2, u + 1, y + 7)
        p.line(I, u + 18, y + 9, u + 15, y + 18)
        p.line(W, u + 7, y + 4, u + 15, y + 4)
    p.line(I, 0, y + 8, w, y + 8)


def tube(p, x):
    for j in (x - 12, x + 12):
        p.line(I, j, 5, j, 16)
    p.box(x - 17, 15, x + 16, 19, I)
    p.box(x - 15, 17, x + 14, 19, L)
    p.line(S, x - 15, 20, x + 14, 20)


def star(p, x, y):
    p.stamp(
        x - 5,
        y - 4,
        [L, O, I],
        (
            '.....0.....',
            '.....0.....',
            '....001....',
            '00000011111',
            '.100001111.',
            '...00111...',
            '...01111...',
            '..001.111..',
            '..01...11..',
            '.0.......1.',
        ),
    )


def pennant(p, x, y):
    p.poly(I, x, y, x + 23, y + 7, x, y + 15)
    p.poly(R, x + 1, y + 1, x + 20, y + 7, x + 1, y + 13)
    p.line(W, x + 2, y + 1, x + 2, y + 13)
    p.line(W, x + 5, y + 4, x + 5, y + 10, width=2)
    p.line(W, x + 9, y + 4, x + 9, y + 10, width=2)
    p.line(W, x + 7, y + 7, x + 8, y + 7)


def window(p, x, y, w, h, evening=False):
    """A recessed frame and high track, opening onto the same distant treeline."""
    end = x + w - 1
    bottom = y + h - 1
    p.box(x, y, end, bottom, I)
    p.box(x + 2, y + 2, end - 2, bottom - 3, G if evening else L)
    # One skyline crosses the whole bank of windows. Keep it continuous
    # behind the mullions and let the treetops clear the short transom.
    c = T if evening else W
    high = (12, 10, 7, 6, 8, 10, 14, 12, 7, 5, 4, 5, 8, 7, 11, 13)
    offset = (x // 8) % len(high)
    if evening and h == 56:
        offset = 5 if x in (168, 744) else 15
    ridge = []
    for j, u in enumerate(range(x + 2, end - 2, 5)):
        rise = high[(offset + j) % len(high)]
        top = bottom - (rise // 2 + 2 if h < 32 else rise * 2 // 3 + 7)
        ridge.extend((u, top, min(u + 2, end - 2), top))
    p.poly(c, x + 2, bottom - 3, *ridge, end - 2, top, end - 2, bottom - 3)
    if w == 64 and h == 56 and x in (312, 744):
        # The water tower from the road, far beyond the playing field.
        u = x + 40
        p.poly(c, u - 6, y + 21, u, y + 18, u + 5, y + 21, u + 5, y + 28, u - 6, y + 28)
        p.line(c, u - 5, y + 28, u - 6, y + 45)
        p.line(c, u + 4, y + 28, u + 6, y + 45)
        p.line(c, u, y + 29, u, y + 45)
        p.line(c, u - 5, y + 30, u + 5, y + 37)
        p.line(c, u + 4, y + 30, u - 5, y + 37)
    if h >= 32:
        p.line(S, x + 3, bottom - 10, end - 2, bottom - 10, width=2)
        for u in range(x + 6, end - 7, 8):
            p.box(u, bottom - 7, u + 4, bottom - 4, S)
    panes = (w + 7) // 16
    for j in range(1, panes):
        xx = x + w * j // panes
        p.line(I, xx, y, xx, bottom, width=2)
    p.line(I, x, y + 11, end, y + 11, width=2)
    if h < 32:
        p.line(I, x, bottom - 2, end, bottom - 2)
    if h >= 32:
        p.line(I, x, bottom - 8, end, bottom - 8)
    for j in range(0, panes, 2):
        xx = x + w * j // panes + 4
        p.line(S if evening else W, xx + 5, y + 3, xx, y + 8)
        p.line(S if evening else W, xx + 8, y + 3, xx + 5, y + 6)
    p.line(T if evening else S, x, bottom - 1, end, bottom - 1)


def notices(p, x, t, w=48, calendar=False):
    p.box(x, t, x + w - 1, t + 31, O, I)
    p.frame(x + 1, t + 1, x + w - 2, t + 30, W)
    if calendar:
        p.box(x + 5, t + 6, x + 25, t + 26, I)
        p.box(x + 4, t + 5, x + 24, t + 25, L)
        p.line(I, x + 4, t + 10, x + 24, t + 10)
        p.dot(x + 14, t + 6, I)
        p.line(W, x + 9, t + 8, x + 19, t + 8)
        for u in (9, 14, 19):
            p.line(W, x + u, t + 12, x + u, t + 24)
        for v in (16, 20):
            p.line(W, x + 5, t + v, x + 23, t + v)
        p.box(x + 15, t + 17, x + 17, t + 19, O)
        notes = [(29, 6, 13, 8), (32, 16, 11, 11)]
    else:
        notes = [(4, 6, 11, 13), (17, 11, 10, 16), (w - 16, 4, 11, 13), (w - 18, 20, 13, 7)]
    for a, b, c, d in notes:
        u, v = x + a, t + b
        p.box(u + 1, v + 1, u + c, v + d, I)
        p.box(u, v, u + c - 1, v + d - 1, L)
        p.dot(u + c // 2, v + 1, I)
        p.line(W, u + 2, v + 4, u + c - 3, v + 4)
        if d > 10:
            p.line(W, u + 2, v + 6, u + c - 5, v + 6)


def lockers(p, x, n, y=108):
    # The same 16px powder-blue unit in the bay and the main corridor.
    p.box(x, y - 60, x + n * 16 - 1, y - 2, I)
    for j in range(n):
        u = x + 16 * j
        p.box(u + 1, y - 58, u + 14, y - 5, T)
        p.line(G, u + 1, y - 58, u + 13, y - 58)
        p.line(G, u + 1, y - 57, u + 1, y - 7)
        p.line(S, u + 14, max(64, y - 57), u + 14, y - 5)
        for h in (53, 51, 49, 12, 10):
            p.line(I, u + 5, y - h, u + 10, y - h)
        p.box(u + 3, y - 34, u + 6, y - 28, I)
        p.line(G, u + 4, y - 33, u + 5, y - 33)
        p.line(G, u + 4, y - 30, u + 4, y - 29)


def entrance(p, x, y=108, used=False, no_handle=False, push=False):
    """A narrow wired-glass light distinguishes a usable school door."""
    a = x - 15
    b = x + 14
    t = y - 46
    p.box(a, t, b, y - 1, I)
    p.line(S, a, t - 1, b, t - 1)
    p.line(W, a + 2, t + 1, b - 2, t + 1)
    for u in (a + 1, b - 2):
        p.box(u, t + 2, u + 1, y - 2, S)
        p.line(G, u, t + 3, u, y - 6)
    a += 4
    b -= 4
    t += 4
    y -= 2
    cut = 3 if used else 0
    if used:
        b -= 8
    p.poly(S, a, t, b, t + cut, b, y - cut, a, y)
    p.line(G, a, t, b, t + cut)
    p.line(G, b, t + cut, b, y - cut)
    p.box(a + 3, t + 4 + cut, b - 3, t + 17, I)
    p.box(a + 4, t + 5 + cut, b - 4, t + 16, T)
    for u in range(a + 6, b - 3, 6):
        p.line(G, u, t + 7 + cut, u - 2, t + 9 + cut)
        p.line(G, u + 1, t + 9 + cut, u - 2, t + 12 + cut)
    p.line(I, a, y - 5, b, y - 5 - cut)
    p.line(T, a, y - 4, b, y - 4 - cut, width=4)
    p.shade((x - 15, 104, x + 14, 107), (G, T))
    if push:
        p.box(a + 1, t + 21, b - 1, t + 25, I)
        p.line(G, a + 2, t + 22, b - 2, t + 22, width=2)
    elif no_handle:
        p.box(a + 2, t + 21, b - 2, t + 24, I)
        p.line(T, a + 3, t + 22, b - 3, t + 22)
        p.frame(x - 3, t + 20, x + 2, t + 25, G)
        p.box(x - 4, t + 23, x + 3, t + 29, T, I)
        p.line(G, x - 1, t + 25, x - 1, t + 27)
    else:
        p.box(b - 4, t + 20, b - 2, t + 26, I)
        p.line(G, b - 7, t + 21, b - 3, t + 21, width=2)


def trophy(p, x, y):
    # Gold cup and low plinth centred in the case.
    for d in (-1, 1):
        p.line(W, x + d * 6, y + 3, x + d * 10, y + 3, x + d * 10, y + 7, x + d * 5, y + 11, width=2)
        p.dot(x + d * 10, y + 3, L)
    p.poly(
        W,
        x - 6,
        y,
        x + 6,
        y,
        x + 5,
        y + 8,
        x + 1,
        y + 12,
        x + 1,
        y + 16,
        x - 1,
        y + 16,
        x - 1,
        y + 12,
        x - 5,
        y + 8,
    )
    p.line(L, x - 7, y, x + 7, y, width=2)
    p.line(L, x - 4, y + 3, x - 3, y + 7)
    p.line(W, x - 4, y + 16, x + 4, y + 16)
    p.box(x - 7, y + 17, x + 7, y + 20, I)
    p.line(L, x - 3, y + 18, x + 3, y + 18)


def showcase(p, a, t, n):
    b = a + 32 * n - 1
    p.box(a, t, b, t + 39, S, I)
    p.frame(a + 2, t + 2, b - 2, t + 35, W)
    p.line(L, a + 3, t + 3, b - 3, t + 3)
    p.line(I, a, t + 32, b, t + 32, width=2)
    for j in range(n):
        u = a + 16 + 32 * j
        trophy(p, u, t + 10)
        if j:
            p.line(I, u - 16, t + 1, u - 16, t + 36, width=2)
    p.line(W, a + 1, t + 37, b - 1, t + 37)


def gym_doors(p):
    # Chain between the double push bars of the jammed entrance.
    p.box(131, 54, 172, 107, I)
    p.box(132, 55, 171, 106, S)
    for x in (134, 153):
        p.box(x, 57, x + 16, 106, R, I)
        p.box(x + 3, 60, x + 13, 79, I)
        p.box(x + 4, 61, x + 12, 78, S)
        p.line(W, x + 6, 63, x + 4, 65)
        p.line(W, x + 10, 63, x + 5, 68)
        p.box(x + 2, 84, x + 14, 88, I)
        p.line(W, x + 3, 85, x + 13, 85)
        p.line(S, x + 1, 101, x + 15, 101, width=4)
    p.line(I, 143, 87, 151, 92, 160, 87, width=3)
    p.line(W, 143, 86, 151, 91, 160, 86)
    p.box(148, 90, 155, 97, W, I)
    p.line(I, 151, 93, 151, 95)
    p.line(W, 136, 58, 148, 58)
    p.line(W, 155, 58, 167, 58)
    p.shade((131, 56, 135, 107), (R, S))
    p.shade((168, 56, 172, 107), (R, S))


def arch(p, x):
    # The open arch reveals the same glass and brick as the courtyard.
    a = x - 15
    b = x + 14
    p.oval(a, 50, b, 81, I)
    p.box(a, 65, b, 107, I)
    p.oval(a + 2, 53, b - 2, 80, W)
    p.box(a + 2, 65, b - 2, 107, W)
    p.oval(a + 4, 55, b - 4, 78, I)
    p.box(a + 4, 68, b - 4, 107, I)
    p.box(a + 5, 63, b - 5, 107, I)
    p.oval(a + 6, 57, b - 6, 73, W)
    p.box(a + 6, 65, b - 6, 105, W)
    p.line(S, a + 6, 74, b - 6, 74, width=3)
    p.box(a + 6, 77, b - 6, 90, T)
    p.line(I, a + 6, 86, b - 6, 86)
    p.line(I, x, 77, x, 86)
    p.box(a + 6, 91, b - 6, 99, S)
    p.poly(W, x - 3, 94, x + 3, 94, b - 3, 107, a + 3, 107)
    p.line(I, a + 6, 94, x - 4, 96, x - 8, 104)
    p.line(I, b - 6, 94, x + 4, 96, x + 8, 104)
    p.line(I, a + 6, 93, a + 6, 104)
    p.line(I, b - 6, 93, b - 6, 104)
    p.shade((a, 64, b, 95), (G, T))


def lobby(p):
    tube(p, 44)
    tube(p, 200)
    showcase(p, 40, 22, 2)
    showcase(p, 176, 56, 1)
    for x in (5, 113, 189, 217):
        pennant(p, x, 29)
    gym_doors(p)
    p.line(I, 152, 15, 152, 36)
    star(p, 152, 40)


def south(p):
    tube(p, 48)
    tube(p, 189)
    lockers(p, 40, 3)
    notices(p, 88, 24)
    window(p, 144, 24, 56, 40)
    p.box(149, 76, 195, 101, S, I)
    p.line(G, 149, 76, 195, 76)
    for x in range(151, 194, 5):
        p.line(I, x, 78, x, 99, width=3)
        p.line(T, x, 78, x, 98)
    p.line(I, 153, 101, 153, 106, width=2)
    p.line(I, 191, 101, 191, 106, width=2)


def locker_bay(p):
    tube(p, 72)
    tube(p, 185)
    window(p, 48, 24, 80, 24)
    lockers(p, 48, 5)
    lockers(p, 168, 2)
    pennant(p, 138, 28)


def art_room(p):
    tube(p, 49)
    tube(p, 143)
    window(p, 40, 24, 64, 40)
    window(p, 144, 24, 56, 40)
    for j, (x, y) in enumerate(((62, 55), (89, 63), (167, 55))):
        p.line(I, x, y - 5, x, y + 34, width=2)
        p.line(I, x, y + 17, x - 11, 107, width=2)
        p.line(I, x, y + 17, x + 11, 107, width=2)
        p.box(x - 11, y, x + 11, y + 27, W, I)
        p.box(x - 9, y + 2, x + 9, y + 25, G)
        p.oval(x + 2, y + 5, x + 6, y + 9, W)
        if j == 0:
            p.poly(T, x - 9, y + 16, x - 2, y + 10, x + 9, y + 20, x + 9, y + 25, x - 9, y + 25)
            p.poly(I, x - 9, y + 19, x - 1, y + 21, x + 9, y + 15, x + 9, y + 25, x - 9, y + 25)
            p.line(W, x - 4, y + 13, x - 2, y + 11, x + 1, y + 14)
        elif j == 1:
            p.poly(
                T, x - 9, y + 17, x - 5, y + 15, x + 2, y + 17, x + 9, y + 15, x + 9, y + 25, x - 9, y + 25
            )
            p.line(G, x - 6, y + 20, x + 2, y + 20)
            p.poly(I, x - 4, y + 18, x - 2, y + 13, x - 2, y + 18)
            p.line(I, x - 7, y + 19, x + 1, y + 19)
        else:
            p.line(T, x - 8, y + 22, x + 8, y + 22, width=6)
            for u, h in ((x - 4, 8), (x + 2, 13)):
                p.poly(I, u - 4, y + 21, u, y + h, u + 4, y + 21)
                p.line(I, u, y + 19, u, y + 23)
        p.line(I, x - 12, y + 27, x + 12, y + 27, width=2)
    p.shade((40, 56, 199, 63), (S, I), (L, W))
    arch(p, 228)


def school(p, r, used):
    if r == m.GYM:
        from dance import gym

        gym(p)
        return
    interior(p)
    p.layer('Fixtures')
    rooms = {
        m.LOBBY: lobby,
        m.SOUTH: south,
        m.ART: art_room,
        m.LOCKER: locker_bay,
        m.YARD: yard,
        m.WALK: lambda sc: yard(sc, True),
        m.BAND: band,
        m.STAGE: backstage,
        m.BOOKS: books,
        m.BOOTH: booths,
        m.STORE: instrument_store,
    }
    rooms[r](p)
    stars = {m.YARD: 85, m.WALK: 121, m.BAND: 25, m.STORE: 20, m.LOCKER: 219}
    if r in stars:
        star(p, stars[r], 50)
    p.layer('Thresholds')
    for d in m.rooms[r].doors:
        if d.style == 'door':
            entrance(p, d.x, used=used)
        if d.style == 'bar':
            entrance(p, d.x, push=True)
        if d.style == 'blocked' and r == m.LOCKER:
            entrance(p, d.x, no_handle=True)


def tree(p, x, y, k=1):
    p.poly(
        I,
        x - 4 * k,
        y,
        x - 2 * k,
        y - 9 * k,
        x - 3 * k,
        y - 24 * k,
        x + 2 * k,
        y - 24 * k,
        x + 3 * k,
        y - 4 * k,
        x + 6 * k,
        y,
    )
    p.line(I, x, y - 9 * k, x - 10 * k, y - 23 * k, width=3 * k)
    p.line(I, x, y - 14 * k, x + 9 * k, y - 24 * k, width=3 * k)
    p.poly(
        T,
        *[
            c
            for a, b in (
                (-16, 24),
                (-16, 30),
                (-13, 34),
                (-10, 35),
                (-9, 40),
                (-5, 41),
                (-3, 44),
                (3, 44),
                (6, 40),
                (10, 40),
                (13, 37),
                (13, 34),
                (17, 31),
                (18, 25),
                (15, 22),
                (9, 23),
                (6, 20),
                (0, 22),
                (-5, 19),
                (-9, 23),
                (-13, 22),
            )
            for c in (x + a * k, y - b * k)
        ],
    )
    p.poly(
        G,
        x - 14 * k,
        y - 28 * k,
        x - 12 * k,
        y - 33 * k,
        x - 8 * k,
        y - 34 * k,
        x - 7 * k,
        y - 38 * k,
        x - 3 * k,
        y - 39 * k,
        x - 7 * k,
        y - 32 * k,
        x - 11 * k,
        y - 31 * k,
    )
    p.line(G, x - 3 * k, y - 41 * k, x, y - 42 * k, x + 3 * k, y - 41 * k, width=k)


def vestibule(p, a, b, x, vent=False):
    """Project the brick bay beyond the windows and the fence."""
    p.box(a, 40, b, 107, O, I)
    p.box(a, 61, b, 107, T, I)
    p.line(G, a + 1, 65, b - 1, 65)
    p.line(I, a + 1, 103, b - 1, 103)
    # Stepped coping and two cast stone end caps.
    p.box(a - 2, 38, b + 2, 41, I)
    p.line(W, a, 39, b, 39)
    p.box(a, 56, b, 60, S, I)
    p.line(W, a + 1, 57, b - 1, 57)
    for side, d in ((a, 1), (b, -1)):
        p.line(I, side + 3 * d, 42, side + 3 * d, 57)
        p.line(W, side + d, 43, side + d, 53)
        p.line(I, side + 2 * d, 66, side + 2 * d, 103)
        p.line(G, side + d, 66, side + d, 102)
        p.line(I, side + 5 * d, 46, side + 9 * d, 46)
        p.line(I, side + 6 * d, 52, side + 11 * d, 52)
        p.line(I, side, 104, side + 5 * d, 104, width=2)
    if vent:
        p.box(x - 7, 45, x + 7, 54, I)
        for y in (46, 49, 52):
            p.line(W, x - 6, y, x + 6, y)
    else:
        # The same paper star as the interior decorations hangs from the lintel.
        p.box(x - 7, 42, x + 7, 56, W, I)
        p.line(I, x, 42, x, 45)


def yard(p, covered=False):
    # Continuous exterior, including the view between the walkway supports.
    p.box(0, 0, 247, 107, W)
    for x, y in () if covered else ((15, 18), (103, 27)):
        p.poly(L, x, y, x + 7, y - 2, x + 11, y - 5, x + 24, y - 5, x + 30, y - 2, x + 40, y)
    p.box(0, 48, 247, 95, O)
    p.line(I, 0, 47, 247, 47, width=2)
    p.line(W, 0, 49, 247, 49)
    for x in range(0, 248, 40):
        p.box(x + 3, 56, x + 35, 79, I)
        p.box(x + 5, 58, x + 33, 76, W)
        for u in (x + 14, x + 24):
            p.line(I, u, 58, u, 78)
        p.line(I, x + 3, 65, x + 34, 65)
        p.line(I, x + 2, 79, x + 36, 79)
        p.line(W, x + 2, 80, x + 36, 80, width=2)
        p.line(I, x + 38, 50, x + 38, 94)
        for xx, y in ((x + 12, 85), (x + 5, 88), (x + 27, 91)):
            p.line(W, xx, y, xx + 4, y)
    p.box(0, 96, 247, 107, T)
    p.line(G, 0, 97, 247, 97)
    floor(p, 108)
    if not covered:
        p.line(I, 164, 14, 164, 102, width=2)
        p.poly(I, 166, 17, 174, 16, 184, 20, 191, 19, 191, 32, 184, 33, 174, 29, 166, 30)
        p.line(R, 167, 21, 174, 20, 184, 24, 189, 23, width=2)
        p.line(R, 167, 25, 174, 24, 184, 28, 189, 27, width=2)
        p.oval(163, 12, 166, 15, I)
        tree(p, 49, 99)
        tree(p, 226, 95, 2)
        p.shade((32, 48, 63, 79), (G, W))
    for a, b in ((34, 96 if covered else 63), (144 if covered else 104, 209)):
        p.line(I, a, 85, b, 85)
        p.line(I, a, 99, b, 99)
        for u in range(a + 1, b, 6):
            p.line(I, u, 83, u, 107)
            p.dot(u + 1, 84, I)
    if covered:
        p.box(0, 0, 247, 23, S)
        for x in range(-5, 255, 14):
            p.line(I, x, 0, x + 11, 23)
        p.line(I, 0, 20, 247, 20, width=4)
        for x in (52, 191):
            p.line(I, x - 18, 22, x, 39, x + 18, 22, width=5)
            p.box(x - 4, 22, x + 4, 107, I)
            p.box(x - 2, 24, x + 1, 105, W)
            p.line(I, x + 1, 24, x + 1, 105)
        for x in (84, 157):
            tube(p, x)
        vestibule(p, 96, 143, 121)
        vestibule(p, 208, 247, 228, True)
        arch(p, 19)
    else:
        vestibule(p, 64, 103, 85)
        arch(p, 19)
        arch(p, 225)


def stand(p, x, y):
    p.line(I, x, y - 27, x, y - 5, width=2)
    p.line(I, x - 8, y, x, y - 5, x + 9, y)
    p.poly(I, x - 7, y - 32, x + 9, y - 32, x + 7, y - 23, x - 9, y - 23)
    p.line(S, x - 5, y - 30, x + 7, y - 30)
    p.line(S, x - 7, y - 24, x + 6, y - 24)


def band(p):
    tube(p, 52)
    tube(p, 188)
    notices(p, 96, 24, 56, calendar=True)
    pennant(p, 61, 33)
    pennant(p, 166, 33)
    for x in (125, 153, 181):
        stand(p, x, 106)
    # Drum head, rim, side lugs, tripod cymbal.
    p.line(I, 46, 106, 57, 89, 79, 106, width=2)
    p.oval(45, 65, 85, 104, S, I)
    p.oval(53, 65, 90, 104, T, I)
    p.oval(56, 68, 87, 101, G, I)
    p.oval(68, 81, 75, 88, T)
    for h in (72, 78, 91, 97):
        p.line(I, 50 - ((h - 72) % 5), h, 56, h)
    p.line(I, 102, 69, 102, 102, width=2)
    p.line(I, 94, 107, 102, 101, 111, 107)
    p.oval(91, 70, 113, 74, G, I)
    p.oval(100, 68, 104, 71, I)


def flightcase(p, x, y, w):
    p.box(x, y - 18, x + w - 1, y - 2, I)
    p.box(x + 2, y - 16, x + w - 3, y - 4, S)
    p.line(T, x + 1, y - 13, x + w - 2, y - 13)
    for u in (x + 2, x + w - 6):
        p.box(u, y - 2, u + 2, y - 1, I)
        p.box(u, y - 15, u + 2, y - 12, G)
        p.line(G, u, y - 5, u + 2, y - 5)
    p.line(I, x + w // 2 - 3, y - 10, x + w // 2 + 3, y - 10, width=2)


def backstage(p):
    p.box(0, 0, 247, 18, I)
    for u in range(0, 240, 24):
        p.line(S, u, 1, u + 12, 16, u + 24, 1, width=3)
    p.line(S, 0, 15, 247, 15, width=2)
    p.box(136, 19, 247, 107, R)
    for x in range(138, 247, 12):
        p.line(S, x + 1, 22, x, 106, width=4)
        p.line(I, x + 4, 21, x + 3, 107, width=2)
    for x, y in ((24, 38), (65, 52), (89, 36), (120, 42), (163, 42)):
        p.line(I, x, 16, x, y - 3)
        if x < 136:
            star(p, x, y)
        else:
            p.stamp(x - 3, y - 3, [W], ('...0...', '...0...', '0000000', '.00000.', '..000..', '.00.00.'))
    flightcase(p, 48, 108, 40)
    flightcase(p, 53, 90, 30)
    # Follow the folds down to the ties. Avoid a rectangular cutout in the fabric.
    p.poly(I, 222, 28, 224, 28, 231, 63, 237, 80, 232, 105, 232, 107, 213, 107, 208, 81, 215, 63)
    for x, d in ((209, 1), (236, -1)):
        p.poly(R, x, 37, x + 10 * d, 31, x + 7 * d, 56, x + 1 * d, 80, x + 5 * d, 107, x, 107)
        p.line(S, x + 6 * d, 36, x + 5 * d, 54, x, 78, width=2)
        p.line(I, x + 11 * d, 31, x + 8 * d, 56, x + 2 * d, 80, x + 6 * d, 107)
        p.line(W, x - 3 * d, 80, x + 3 * d, 80, width=2)
        p.line(S, x, 83, x + 2 * d, 107, width=2)
    # A scalloped pelmet unifies the curtain along the same rod.
    for x in (136, 165, 194, 223):
        p.poly(R, x, 19, x + 29, 19, x + 28, 26, x + 22, 33, x + 13, 36, x + 4, 32, x, 25)
        p.line(I, x, 22, x + 4, 31, x + 11, 35, x + 18, 35, x + 25, 31, x + 29, 22, width=2)
        p.line(S, x + 3, 23, x + 9, 30, x + 17, 31, x + 25, 26, width=2)
    p.poly(W, 220, 101, 225, 101, 234, 107, 211, 107)
    p.line(W, 216, 98, 229, 98)
    p.line(W, 219, 96, 226, 96)


def books(p):
    tube(p, 74)
    tube(p, 184)
    # Recessed bookcase and a low reading desk.
    p.box(48, 26, 119, 106, I)
    for y in (43, 61, 79, 97):
        p.line(W, 49, y, 118, y)
        for k in range(15):
            u = 53 + 4 * k + (4 if k >= 8 else 0)
            h = 9 + (k * 2 + y) % 6
            c = (S, T, G, T, S)[(k + y) % 5]
            p.box(u, y - h, u + 2, y - 1, c)
            if k % 3:
                p.line(I, u, y - h + 2, u + 2, y - h + 2)
    p.shade((48, 24, 119, 103), (G, W))
    p.line(W, 84, 27, 84, 104, width=2)
    window(p, 128, 24, 72, 48, True)
    for u in (136, 189):
        p.line(I, u, 88, u, 107, width=3)
    p.box(129, 84, 196, 91, S, I)
    p.line(G, 129, 84, 196, 84)
    p.box(137, 79, 154, 83, S, I)
    p.line(G, 139, 81, 153, 81)


def booths(p):
    tube(p, 72)
    tube(p, 176)
    for x in (44, 100, 156):
        p.box(x, 32, x + 47, 89, S, I)
        p.box(x + 2, 34, x + 45, 87, T, I)
        p.line(G, x + 4, 36, x + 42, 36)
        p.box(x + 11, 37, x + 36, 40, G, I)
        p.line(I, x + 3, 75, x + 44, 75)
        p.line(S, x + 4, 73, x + 43, 73)
        p.line(S, x + 6, 86, x + 14, 76)
        p.line(S, x + 41, 86, x + 32, 76)
        for u in (x + 4, x + 39):
            p.box(u, 38, u + 4, 72, S)
            p.line(I, u, 38, u, 72)
        if x == 100:
            p.box(x + 17, 45, x + 31, 56, S, I)
            p.line(T, x + 19, 49, x + 29, 49)
            p.line(T, x + 19, 52, x + 24, 52)
        stand(p, x + 18, 83)
        if x != 100:
            p.line(I, x + 33, 52, x + 33, 80)
            p.oval(x + 31, 48, x + 35, 55, I)
        p.line(I, x, 90, x + 47, 90, width=2)
        p.line(G, x + 5, 50, x + 13, 42)
        p.line(G, x + 9, 50, x + 15, 44)
        if x != 100:
            p.line(I, x + 29, 81, x + 33, 77, x + 37, 81)
        p.shade((x, 32, x + 47, 63), (G, W))


def instrument_store(p):
    tube(p, 59)
    tube(p, 193)
    notices(p, 96, 24)
    pennant(p, 49, 32)
    lockers(p, 144, 2)
    flightcase(p, 44, 108, 48)
    flightcase(p, 52, 90, 34)
    stand(p, 191, 106)
    # Upright guitar case with a pair of catches.
    p.box(92, 56, 98, 88, S, I)
    p.oval(87, 79, 103, 94, S, I)
    p.oval(85, 88, 105, 106, S, I)
    p.line(T, 93, 58, 93, 82)
    p.line(G, 89, 94, 89, 98)
    p.line(G, 101, 94, 101, 98)


def hall_door(p, x, label, closed=False):
    """Consistent double doors. The opening stays centered on the encounter."""
    a = x - 21
    b = x + 20
    p.box(a, 62, b, 119, I)
    p.line(S, a, 61, b, 61)
    p.line(W, a + 2, 63, b - 2, 63)
    for j, d in ((a, 1), (b, -1)):
        p.line(S, j + d, 64, j + d, 118, width=3)
        p.line(G, j + 2 * d, 65, j + 2 * d, 114)
        if closed:
            continue
        p.poly(S, j + 4 * d, 66, j + 13 * d, 71, j + 13 * d, 111, j + 4 * d, 118)
        p.line(G, j + 4 * d, 66, j + 13 * d, 71, j + 13 * d, 111)
        x0 = j + 6 * d
        x1 = j + 11 * d
        p.poly(I, x0, 71, x1, 74, x1, 89, x0, 88)
        p.poly(T, x0 + d, 73, x1 - d, 75, x1 - d, 87, x0 + d, 86)
        p.line(G, x0 + d, 81, x1 - d, 78)
        p.line(I, x1 - d, 93, x1 - d, 99, width=2)
        p.line(G, x1 - d, 94, x0 + d, 95, width=2)
        p.line(T, j + 5 * d, 113, j + 12 * d, 108, width=4)
    if closed:
        for j in (x - 17, x):
            p.box(j, 66, j + 16, 117, S, I)
            p.box(j + 4, 71, j + 12, 89, T, I)
            p.line(G, j + 5, 77, j + 9, 73)
            p.line(G, j + 6, 80, j + 11, 75)
            p.box(j + 2, 95, j + 14, 99, I)
            p.line(T, j + 3, 96, j + 13, 96)
            p.box(j + 1, 112, j + 15, 116, T)
    p.box(a + 3, 118, b - 3, 119, G)
    # Recessed enamel plate with dark top and bottom lips.
    w = max(30, 6 * len(label) + 6)
    u = x - w // 2
    p.box(u, 44, u + w - 1, 59, I)
    p.box(u + 1, 45, u + w - 2, 57, L)
    p.line(W, u + 1, 57, u + w - 2, 57)
    lettering(p.draw, label, x - 3 * len(label), 48, I, proportional=False)


def slat_seat(p, x):
    # The Eggo lands on the leading edge of the seat, at y=94.
    a = x - 28
    for u in (a + 4, a + 47):
        p.box(u, 79, u + 3, 117, I)
        p.line(S, u + 1, 82, u + 1, 112)
        p.line(I, u - 2, 117, u + 5, 117, width=2)
    for y in (78, 84, 94):
        p.box(a, y, a + 55, y + 4, I)
        p.line(G, a + 1, y + 1, a + 54, y + 1)
        p.line(S, a + 1, y + 2, a + 54, y + 2, width=2)
    p.line(I, a + 6, 103, a + 47, 103, width=2)
    p.shade((a, 78, a + 55, 99), (G, O), (S, O))


def blackboard(p, x, geometry=True):
    p.box(x, 32, x + 95, 78, I)
    p.box(x + 2, 34, x + 93, 75, T)
    p.frame(x + 3, 35, x + 92, 74, S)
    p.line(G, x + 2, 33, x + 93, 33)
    p.line(I, x + 46, 35, x + 46, 74, width=2)
    if geometry:
        p.oval(x + 12, 42, x + 37, 67, None, G)
        p.line(G, x + 12, 54, x + 37, 54, x + 25, 43, x + 25, 66)
        p.line(G, x + 55, 65, x + 82, 44, x + 82, 65, x + 55, 65)
        p.line(G, x + 78, 65, x + 78, 61, x + 82, 61)
    else:
        for a, b in ((14, 50), (27, 60), (58, 61), (74, 46)):
            p.oval(x + a - 4, b - 4, x + a + 4, b + 4, None, G)
        p.line(G, x + 18, 52, x + 23, 57)
        p.line(G, x + 30, 58, x + 40, 48)
        p.line(G, x + 58, 57, x + 58, 45, x + 70, 45)
        p.line(G, x + 62, 60, x + 78, 60, x + 78, 54)
    p.line(G, x + 1, 77, x + 94, 77)
    p.line(I, x + 72, 74, x + 82, 74, width=3)
    p.line(G, x + 18, 75, x + 23, 75)


def desk(p, x):
    a = x - 36
    for u in (a + 3, a + 63):
        p.box(u, 94, u + 4, 118, I)
    p.box(a + 3, 95, a + 67, 109, I)
    p.box(a + 6, 97, a + 64, 106, O)
    p.line(S, a + 6, 98, a + 64, 98, width=2)
    for u in (a + 11, a + 59):
        p.line(S, u, 102, u + 1, 102)
    p.box(a, 93, a + 71, 97, I)
    p.line(O, a + 1, 94, a + 70, 94)
    p.line(S, a + 1, 95, a + 70, 95)
    for y, d in ((89, 1), (85, 3)):
        p.box(a + 6 + d, y, a + 21 + d, y + 3, I)
        p.line(O if y == 89 else T, a + 8 + d, y + 1, a + 19 + d, y + 1)
        p.line(S, a + 7 + d, y + 1, a + 7 + d, y + 2)


def ledge(p, x, w, west=False):
    # The sill is a physical landing for the perched Demodog.
    window(p, x, 24, w, 56, west)
    p.line(I, x - 2, 80, x + w + 1, 80, width=4)
    p.line(G, x - 1, 81 if west else 80, x + w, 81 if west else 80)


def clock(p, x):
    p.oval(x - 12, 26, x + 12, 50, S, I)
    p.oval(x - 10, 28, x + 10, 48, L, I)
    for u, v in ((x, 30), (x - 8, 38), (x + 8, 38), (x, 46)):
        p.dot(u, v, S)
    p.line(I, x + 4, 34, x, 38, x - 5, 38)


def pennants(p, x):
    for u in (x, x + 24, x + 48):
        pennant(p, u, 31)


def wing(kind, width):
    from piggy.school_layout import LANDMARKS

    m = LANDMARKS[kind]
    p = Plate((width, 144), pens('combat-' + kind))
    interior(p, 120)
    p.layer('Fluorescents')
    for x in range(56, width - 8, 128):
        tube(p, x)
    p.layer('Classroom fixtures')
    if kind == 'hall':
        for x, n in ((0, 4), (152, 5), (288, 2), (432, 5), (568, 3)):
            lockers(p, x, n, 120)
        for x in (88, 384, 520):
            notices(p, x, 24, calendar=x == 384)
        for x in (8, 160, 440):
            pennants(p, x)
        clock(p, 304)
        pennant(p, 580, 31)
        window(p, 328, 24, 48, 40)
        slat_seat(p, m['BENCH'])
        doors = [('AV_DOOR', 'AV'), ('CLASS_DOOR', 'CLASSROOM')]
    elif kind == 'class':
        for x in (16, 200, 392):
            blackboard(p, x, x != 200)
        for x in (128, 312, 504, 736):
            ledge(p, x, 64)
        # A different lesson in each bay. The wall map faces the art room.
        p.box(584, 32, 679, 76, I)
        p.box(586, 34, 677, 74, G)
        p.line(S, 631, 34, 631, 73)
        p.line(S, 586, 55, 677, 55)
        p.poly(T, 590, 41, 615, 38, 622, 42, 617, 46, 612, 47, 608, 53, 612, 56, 604, 54, 597, 47, 594, 46)
        p.poly(T, 609, 55, 621, 56, 625, 60, 615, 71, 613, 67, 613, 64, 608, 61)
        p.poly(
            T,
            634,
            46,
            638,
            40,
            657,
            37,
            673,
            42,
            671,
            46,
            662,
            45,
            659,
            52,
            654,
            51,
            651,
            55,
            648,
            49,
            641,
            48,
            635,
            49,
        )
        p.poly(T, 633, 50, 642, 50, 648, 56, 641, 66, 638, 58, 631, 55)
        p.poly(T, 655, 62, 665, 58, 671, 65, 662, 67)
        p.line(I, 583, 32, 680, 32, width=2)
        p.line(S, 585, 76, 678, 76)
        p.line(I, 632, 79, 632, 84)
        for x in (76, m['DESK'], 628):
            desk(p, x)
        doors = [('ART_DOOR', 'ART'), ('GYM_DOOR', 'GYM')]
    else:
        for x in (0, 288, 664, 816):
            lockers(p, x, 4, 120)
        for x in (8, 296, 664, 816):
            pennants(p, x)
        for x in (168, 376, 744, 920):
            ledge(p, x, 64, True)
        for x in (240, 544):
            notices(p, x, 24, calendar=x == 240)
        showcase(p, m['TROPHIES'] - 48, 56, 3)
        clock(p, 504)
        hall_door(p, 622, 'EQUIP', True)
        doors = [('CLUB_DOOR', 'CLUB'), ('DANCE_DOOR', 'SNOW BALL')]
    p.layer('Thresholds')
    for key, label in doors:
        hall_door(p, m[key], label)
    return p
