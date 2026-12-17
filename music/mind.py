"""02 · The hands of the clock. D minor, first in shadow and then in dance time."""
from tracker import Bar, Song, pattern

# A high D falls a third and a third, the mirror of Eb–G–Bb on the
# cassette. Raise the last note by a semitone in the house. It hangs
# against the bass until the dance turns that Ab into A natural.
glass = {
    "D":  ("D2",  "A2",  "D3 A3 D4 E4 F4"),
    "Db": ("Db2", "A2",  "E3 A3 Db4 E4 G4"),
    "C":  ("C2",  "G2",  "C3 G3 C4 D4 F4"),
    "Bb": ("Bb2", "F3",  "F3 Bb3 D4 F4 A4"),
    "G":  ("G2",  "D3",  "G3 Bb3 D4 F4 A4"),
    "A":  ("A2",  "E3",  "E3 A3 Db4 E4 G4"),
    "F":  ("F2",  "C3",  "F3 A3 C4 E4 G4"),
    "Ab": ("Ab2", "Eb3", "F3 Ab3 C4 D4 F4"),
    "E":  ("E2",  "Bb2", "G3 Bb3 D4 E4 G4"),
    "Ds": ("D2",  "A2",  "D3 A3 C4 E4 G4"),
}

# Slightly uneven walking pulse. The lowest voice is the pendulum. The
# other hand picks out shifting three- and five-note groups above it.
figures = {
    "fog":   ("..2. .3.. .2.. .4..", "_{r}:7 .:3 _{v}:4 .:2", "v..............."),
    "knock": ("1..2 ..3. 1..2 ..4.", "{r}:5 . _{v}:2 _{r}:5 .:3", "T.......t......."),
    "coil":  ("1.2. 3.4. 2.3. 1.2.", "{r}:6 _{v}:2 {r}:4 .:2 /{v}:2", "T.......t......."),
    "rise":  ("1.2. 3.4. 5.4. 2.3.", "{r}:3 .:3 _{v}:2 {r}:5 .:2 /{v}", "T...g...t...g..."),
    "hinge": ("1..2 ..3. .2.. 4.3.", "{r}:6 _{v}:2 _{r}:7 .", "T.......t.....v."),
    "chase": ("..2. .3.2 ..4. .2.3", "+{r}:3 . _{r}:2 /{v}:2 {r}:4 .:2 _{v}:2", "....T...k...t..."),
    "float": ("..1. ..3. ..2. ..4.", "{r}:6 _{v}:2 {r}:5 . _{v}:2", "k...g...k...g..."),
    "dance": ("..2. ...3 ..4. .2..", "+{r}:4 . _{v}:3 {r}:4 _{v}:4", "k...s.x.k...s..."),
    "turn":  ("..1. ...3 .4.. .2..", "+{r}:3 .:3 {v}:2 +{r}:4 .:2 _{v}:2", "....s...k...s.m."),
    "hush":  ("..2. ...3 .... .1..", "{r}:5 . _{v}:2 _{r}:6 .:2", "....g.......g..."),
}


def bar(chord, line, shape="coil", voices="wf"):
    low, fifth, notes = glass[chord]
    rhythm, bass, kit = figures[shape]
    return Bar(line, pattern(rhythm, notes), bass.format(r=low, v=fifth), kit, voices)


toll = "D5:5 fBb4:4 G4:5 .:2"
wrong = "D5:5 fBb4:4 Ab4:5 .:2"
grave = Song("WAKE", 10, [
    Bar("lD5:5 fBb4:4 lG4:5 .:2", ".:2 dD5:4 .:2 D4:3 dG4:5",
        "_D2:7 .:3 _A2:4 .:2", "v...............", "wf"),
    bar("Bb", ".:2 lF4:4 .:3 G4:4 fA4:3", "fog"),
    bar("G", "Bb4:6 .:2 G4:4 fD4:4", "knock"),
    bar("A", "E4:7 .:3 fDb4:4 .:2", "hinge"),
    bar("D", "A4:4 D5:4 .:3 hA4:5", "fog"),
    bar("C", "G4:5 .:2 F4:4 . E4:4", "knock"),
    bar("Bb", "D4:8 .:3 fF4:5", "fog"),
    bar("A", ".:3 G4:4 .:3 E4:6", "hinge"),
])

house = Song("PENDULUM", 9, [
    Bar(wrong, "D3:2 dD5:3 A3:3 D4:3 dAb4:3 E4:2",
        "D2:5 . _A2:2 _D2:5 .:3", "T.......t.......", "wa"),
    bar("D", ".:3 eAb4:3 A4:5 .:3 fE4:2"),
    bar("C", "lG4:5 .:3 lD4:5 .:3", "coil"),
    bar("Bb", "lF4:4 .:2 eD4:4 .:2 lA4:4", "hinge"),
    bar("D", "D5:5 fBb4:4 A4:5 .:2", "knock", "wa"),
    bar("Db", ".:3 E4:4 .:2 fDb4:5 .:2", "rise"),
    bar("C", ".:5 G4:4 fF4:3 D4:4"),
    bar("G", "Bb3:7 .:4 fD4:5", "hinge"),
    bar("Bb", "F4:4 .:2 A4:3 .:2 Bb4:5", "rise"),
    bar("Ab", ".:3 fBb4:3 Ab4:5 D4:5", "knock"),
    bar("Ds", "E4:5 .:3 C4:5 .:3"),
    bar("D", "A3:6 .:2 fD4:6 .:2", "hinge"),
    bar("G", toll, "rise"),
    bar("E", "Bb4:4 .:2 G4:5 fE4:5"),
    bar("A", "E4:5 fDb4:4 A3:5 .:2", "knock"),
    bar("A", ".:5 fE4:4 .:3 iDb5:4", "hinge"),
])

# A quicker version overhead. Let the high line run out in the rafters
# so that the fall back to the clock is audible.
rafters = Song("RAFTERS", 8, [
    bar("D", "A4:3 D5:4 .:3 Bb4:3 Ab4:3", "rise"),
    bar("C", "G4:6 .:2 D4:4 fE4:4", "chase"),
    bar("Bb", "F4:4 .:2 A4:4 .:2 Bb4:4", "rise"),
    bar("A", "Db5:5 .:4 A4:4 .:3", "chase"),
    bar("G", toll, "chase", "wp"),
    bar("Ab", wrong, "hinge"),
    bar("D", ".:6 fA4:3 .:3 hF4:4", "coil"),
    bar("A", "E4:6 .:3 fDb4:4 .:3", "hinge"),
    bar("D", "D4:3 E4:3 F4:3 A4:3 D5:4", "chase", "wp"),
    bar("Bb", "C5:5 . Bb4:5 .:3 A4:2", "rise"),
    bar("G", "G4:4 .:2 D4:5 .:3 hBb4:2", "coil"),
    bar("A", "Db5:8 .:4 eE4:4", "hinge"),
])

# In the lobby that top note finally finds A. A slower dance bass,
# major sevenths and an answering high phrase emerge through the doors.
memory = "~A4:5 C5:2 D5:5 .:2 A4:2"
floor = "Bb4:4 .:2 A4:3 G4:3 F4:4"
lobby = Song("GYM_DOORS", 9, [
    Bar(memory, ".:2 dA4:3 F4:4 dD5:4 A3:3", "D2:6 _A2:2 D2:5 . _A2:2",
        "k...g...k...g...", "wf"),
    bar("Bb", floor, "float", "wf"),
    bar("F", "lA4:6 .:2 F4:3 E4:3 F4:2", "float", "wa"),
    bar("C", "G4:6 .:3 eD4:3 F4:2 G4:2", "turn", "wf"),
    bar("D", memory, "dance", "wp"),
    bar("Bb", "fF5:4 E5:2 D5:4 .:3 fC5:3", "float"),
    bar("G", "Bb4:4 A4:3 G4:5 .:2 F4:2", "dance", "wp"),
    bar("A", "lE4:6 .:2 lA4:4 eG4:4", "turn", "wf"),
    bar("Bb", "D4:3 F4:3 A4:4 .:2 D5:4", "float"),
    bar("C", "C5:4 G4:5 .:3 eE4:4", "dance", "wp"),
    bar("D", "F4:3 A4:3 C5:4 A4:3 F4:3", "float"),
    bar("D", "E4:6 .:2 D4:4 eA3:4", "turn"),
    bar("G", toll, "float", "wa"),
    bar("Bb", "F4:6 .:2 G4:4 A4:4", "float"),
    bar("A", "A4:5 fE4:3 Db4:4 E4:4", "dance", "wp"),
    bar("A", "G4:5 .:3 eE4:4 .:2 A3:2", "turn", "wp"),
])

# Leave the backbeat in the band room. The melody plays on for an
# empty floor, like the first notes in the film before the lights go.
ball = Song("LAST_DANCE", 8, [
    bar("F", "~C5:4 A4:3 F4:3 G4:3 A4:3", "dance", "wp"),
    bar("Bb", "~D5:6 .:2 C5:3 Bb4:3 eA4:2", "dance", "wp"),
    bar("D", memory, "float"),
    bar("C", "fE5:4 D5:2 C5:5 .:2 G4:3", "hush"),
    bar("Bb", floor, "hush"),
    bar("G", "D5:4 Bb4:3 G4:5 .:2 fA4:2", "float"),
    bar("A", "Db5:6 .:2 A4:4 G4:2 E4:2", "hush"),
    bar("D", "D4:6 .:3 eA4:3 fD5:4", "hush"),
])

songs = (grave, house, rafters, lobby, ball)
