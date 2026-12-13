"""Count both pushes and footfalls, and check recovery without Undo."""
from collections import Counter, defaultdict, deque
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "art"))
from shaft_layout import START, SHAFT, ROCKS, FLOOR, WIDTH, DIRECTIONS

INITIAL = (START, frozenset(ROCKS))


def moves(state):
    player, rocks = state
    for key, step in DIRECTIONS.items():
        cell = player + step
        if cell not in FLOOR:
            continue
        if cell not in rocks:
            yield key.lower(), (cell, rocks)
        elif cell + step in FLOOR - rocks:
            yield key, (player if cell == SHAFT else cell, rocks - {cell} | {cell + step})


def solve():
    """One graph of reachable states. Count a walk as zero on the way back."""
    parents = defaultdict(list)
    paths = {INITIAL: ""}
    states = [INITIAL]
    finishes = deque()
    actors = 0
    first = set()
    for state in states:
        player, rocks = state
        # Two sprites across per piece. Include the moving piece on both
        # source and destination rows, plus Max's detail overlay and one effect.
        rows = Counter(i // WIDTH for i in (*rocks, player))
        actors = max(actors, max(rows.values()))
        if SHAFT not in rocks:
            finishes.append(state)
            continue
        for key, nxt in moves(state):
            cost = int(key.isupper())
            if key in "UDud":
                crossing = rows.copy()
                step = DIRECTIONS[key.upper()]
                crossing[(player + step) // WIDTH] += 1
                if cost:
                    crossing[(player + 2*step) // WIDTH] += 1
                actors = max(actors, max(crossing.values()))
            if cost and rocks == INITIAL[1]:
                first.add((nxt[0], key))
            parents[nxt].append((state, cost))
            if nxt not in paths:
                paths[nxt] = paths[state] + key
                states.append(nxt)
    assert finishes, "No route to the ladder"
    route = min((paths[t] for t in finishes), key=lambda s: (len(s), sum(c.isupper() for c in s)))
    distance = dict.fromkeys(finishes, 0)
    while finishes:
        after = finishes.popleft()
        for before, cost in parents[after]:
            length = distance[after] + cost
            if length < distance.get(before, float("inf")):
                distance[before] = length
                (finishes.append if cost else finishes.appendleft)(before)
    assert len(states) == len(distance), "Reachable dead end"
    assert actors * 2 + 2 <= 10, "Sprite scanline budget exceeded"
    assert len(first) >= 2 and distance[INITIAL] > 7
    assert all(abs(p - SHAFT) not in (1, WIDTH)
               for p, rocks in states if rocks == INITIAL[1])
    return dict(states=len(states), initial_pushes=sorted(first),
                minimum_pushes=distance[INITIAL], worst_remaining=max(distance.values()),
                fewest_steps=len(route), route=route, max_pieces_on_row=actors)


if __name__ == "__main__":
    print(solve())
