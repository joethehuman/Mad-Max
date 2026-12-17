"""05 · The hands of the clock, light through glass, heavy stones."""
from tracker import Bar, Song, pattern

# 120 fields to a bar. The escapement alternates every half second, even
# as the pitches of the little five-note wheel turn underneath it.
gears = {
    "Gm": ("G2", "D3", "G3 Bb3 D4 G4"),
    "Eb": ("Eb2", "Bb2", "G3 Bb3 D4 Eb4"),
    "D":  ("D2", "A2", "Gb3 A3 C4 D4"),
    "Cm": ("C3", "G3", "G3 C4 Eb4 G4"),
    "Ab": ("Ab2", "Eb3", "Ab3 C4 Eb4 G4"),
    "F":  ("F2", "C3", "A3 C4 F4 G4"),
    "Bb": ("Bb2", "F3", "F3 Bb3 D4 F4"),
    "Dm": ("D2", "A2", "A3 C4 D4 F4"),
    "G":  ("G2", "D3", "G3 B3 D4 F4"),
}
turns = {
    "wind": ("..1. .2.. 4..3 ..2.", "_{r}:6 .:2 _{v}:4 .:4"),
    "back": ("..4. .3.. 2..3 ..1.", "_{r}:4 .:4 {v}:3 .:5"),
    "rest": (".... ..1. ..2. ....", "{r}:5 .:11"),
    "fast": ("1.2. 3.4. 3.2. 1.3.", "_{r}:6 .:2 _{v}:6 .:2"),
}


def turn(key, line, figure="wind", voice="w"):
    root, fifth, chord = gears[key]
    rhythm, low = turns[figure]
    return Bar(line, pattern(rhythm, chord), low.format(r=root, v=fifth),
               "T...t...T...t...", voice + "q")


toll = "iD5:4 .:2 fBb4:4 .:2 lG4:4"
clock = Song("CLOCK", (7, 8), [
    turn("Gm", toll),
    turn("Eb", ".:4 G4:3 A4:3 Bb4:4 .:2", "back"),
    turn("Cm", "C5:4 .:2 Bb4:4 G4:3 Eb4:3"),
    turn("D", "Gb4:4 .:4 fD4:3 .:5", "rest"),
    turn("Gm", toll),
    turn("Bb", ".:4 D4:3 F4:3 Bb4:4 .:2", "back"),
    turn("Ab", "C5:4 .:2 Ab4:3 G4:3 Eb4:4"),
    turn("D", "D4:4 .:6 fGb4:4 .:2", "rest"),
    turn("Eb", "G4:4 .:4 hD5:2 hEb5:4 .:2", "back"),
    turn("F", "A4:4 .:4 hC5:4 .:4", "wind"),
    turn("Dm", "D5:4 .:2 C5:4 A4:3 F4:3", "fast"),
    turn("Gm", "G4:5 .:3 fD4:3 .:5", "back"),
    turn("Cm", "Eb4:4 .:2 G4:4 .:2 C5:4", "fast"),
    turn("Ab", "Bb4:4 Ab4:4 G4:4 .:4", "wind"),
    turn("D", "A4:4 .:2 Gb4:4 Eb4:3 D4:3", "fast"),
    turn("D", ".:8 iGb4:4 fA4:4", "rest"),
    turn("Gm", "uD5:4 .:4 fBb4:4 .:4", "rest"),
    turn("Dm", "lA4:4 .:4 lD4:4 .:4", "back"),
    turn("Eb", "lG4:4 .:4 fD4:4 .:4", "rest"),
    turn("Bb", "F4:4 D4:4 Bb3:4 .:4", "back"),
    turn("Cm", "Eb4:4 .:2 C4:4 .:2 G3:4"),
    turn("Ab", "Ab3:4 .:4 C4:4 Eb4:4", "back"),
    turn("D", "Gb4:4 .:2 A4:4 .:2 C5:4", "fast"),
    turn("D", "D5:4 .:4 hA4:4 hC5:4", "rest"),
])

# The high voice now trails the melody by one dotted eighth. A thin
# echo leaves space for the cap turn and the clean fifth on alignment.
def prism(line, echo, bass, drums=""):
    return Bar(line, echo, bass, drums, "uh")


sky = Song("TELESCOPE", 10, [
    prism("G4:3 C5:3 D5:3 G5:3", ".:3 G4:3 C5:3 D5:3", "_C3:6 _G3:6", "v..........."),
    prism("Eb5:4 .:2 fC5:4 .:2", "G5:3 Eb5:3 .:3 C5:3", "Ab2:5 . _Eb3:5 ."),
    prism("Bb4:3 D5:3 Eb5:3 F5:3", ".:3 Bb4:3 D5:3 Eb5:3", "_Eb3:6 _Bb3:6"),
    prism("D5:5 .:3 fBb4:4", "F5:3 D5:3 .:6", "Bb2:6 .:2 _F3:4"),
    prism("wG4:3 Bb4:3 C5:3 Eb5:3", ".:3 G4:3 Bb4:3 C5:3", "_Ab2:6 _Eb3:6", "v..........."),
    prism("G5:4 .:2 fD5:4 .:2", "Eb5:3 G5:3 .:3 D5:3", "G2:6 _D3:6"),
    prism("C5:3 G4:3 Ab4:4 .:2", ".:3 C5:3 G4:3 Ab4:3", "_F2:6 _C3:6"),
    prism("Bb4:4 .:2 fF4:3 fD4:3", ".:3 Bb4:3 .:3 F4:3", "Bb2:5 . _F3:4 .:2"),
    prism("wEb4:3 G4:3 Bb4:3 C5:3", ".:3 Eb4:3 G4:3 Bb4:3", "_Eb3:6 _Bb3:6", "v..........."),
    prism("D5:4 .:2 G5:4 .:2", "C5:3 D5:3 .:3 G5:3", "G2:5 . _D3:5 ."),
    prism("F5:3 Eb5:3 C5:4 .:2", ".:3 F5:3 Eb5:3 C5:3", "_Ab2:6 _Eb3:6"),
    prism("Bb4:5 .:3 wG4:4", ".:3 Bb4:3 .:6", "Eb3:5 . _Bb2:5 ."),
    prism("C5:3 F5:3 Eb5:3 C5:3", ".:3 C5:3 F5:3 Eb5:3", "_F2:6 _C3:6", "v..........."),
    prism("wG4:3 Bb4:3 D5:3 F5:3", "C5:3 G4:3 Bb4:3 D5:3", "G2:6 _D3:6"),
    prism("Eb5:3 C5:3 Bb4:3 G4:3", "F5:3 Eb5:3 C5:3 Bb4:3", "_Ab2:6 _Eb3:6"),
    prism("wF4:3 D4:3 G4:4 .:2", "G4:3 F4:3 D4:3 G4:3", "Bb2:5 . _G2:4 .:2"),
], meter=12)

# Stone impacts take pulse one. Pulse two and the low 3+3+2 ostinato
# keep moving even on an unbroken string of successful pushes.
def pull(key, line, shape=0):
    root, fifth, chord = gears[key]
    reply, low, drums = [
        ("..1. .2.. ..4. .3..", "{r}:3 !{r}:3 _{v}:2 {r}:3 !{r}:3 /{v}:2", "k.....g.k.....g."),
        ("1..2 ..3. 2..3 ..4.", "{r}:3 _{v}:3 !{r}:2 {r}:4 .:2 /{v}:2", "k..g..m.......g."),
        ("...2 .... ..3. ....", "{r}:4 .:4 _{v}:4 .:4", "v.......m......."),
    ][shape]
    return Bar(pattern(reply, chord), line, low.format(r=root, v=fifth), drums, "qw")


heave = "G4:3 Eb4:3 C4:4 .:3 fG3:3"
stones = Song("STONES", 8, [
    pull("Cm", heave),
    pull("Cm", ".:3 G3:3 C4:2 Eb4:3 D4:3 C4:2", 1),
    pull("Ab", "Eb4:3 G4:3 Ab4:4 .:3 Eb4:3"),
    pull("G", "D4:4 .:2 B3:4 .:2 fG3:4", 2),
    pull("Cm", heave),
    pull("Eb", ".:3 Bb3:3 D4:2 Eb4:3 F4:3 G4:2", 1),
    pull("F", "A4:3 G4:3 F4:4 C4:3 D4:3"),
    pull("G", "D4:4 .:2 F4:4 .:2 B3:4", 2),
    pull("Ab", "C4:3 Eb4:3 G4:4 .:2 Eb4:4", 1),
    pull("Bb", "F4:3 D4:3 Bb3:4 .:3 F3:3"),
    pull("Cm", "Eb4:3 G4:3 C5:5 G4:3 Eb4:2", 1),
    pull("Gm", "D4:4 .:4 G3:4 .:4", 2),
    pull("Cm", heave),
    pull("Ab", "Eb4:3 C4:3 Ab3:4 .:3 C4:3", 1),
    pull("G", "B3:3 D4:3 G4:3 Ab4:3 G4:4"),
    pull("G", "D4:4 .:2 B3:4 .:2 G3:4", 2),
])

# Both discoveries share an answer. Leave the first two pulses open
# until the bright E-flat and B-flat of the confirmation have decayed.
found = Song("FOUND", 9, [
    Bar(".:4 G4:2 Bb4:2 Eb5:4", ".:6 Eb4:3 G4:3", "Eb3:6 _Bb3:6", "", "wf"),
    Bar("D5:4 .:2 Bb4:4 .:2", ".:2 F4:4 .:2 D4:4", "_Bb2:6 _F3:6", "", "wf"),
    Bar("G4:3 Eb4:3 C4:4 .:2", ".:6 G4:2 Bb4:2 C5:2", "C3:6 _G3:6", "", "wf"),
    Bar("Ab4:4 G4:2 Eb4:4 .:2", ".:4 C4:4 .:2 G4:2", "_Ab2:6 _Eb3:6", "", "wf"),
    Bar("F4:4 Ab4:2 C5:4 .:2", ".:2 C4:3 F4:3 .:4", "_F2:6 _C3:6", "", "wf"),
    Bar("Bb4:4 G4:2 Eb4:4 .:2", ".:4 D4:4 .:2 Bb3:2", "_G2:6 _D3:6", "", "wf"),
    Bar("C4:3 Eb4:3 G4:4 .:2", ".:6 Ab4:3 Bb4:3", "Ab2:6 _Eb3:6", "", "wf"),
    Bar("F4:4 D4:2 Bb3:4 .:2", ".:4 F4:4 .:2 D4:2", "_Bb2:6 _F3:6", "", "wf"),
], meter=12)

songs = (clock, sky, stones, found)
