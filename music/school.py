"""03 · Eleven. A running bassline for the school. Three turns of the screw in the gym."""
from tracker import Bar, Song, pattern

# Pulse two carries the top line here. The answering synth on one drops
# out under the player's bursts, but its notes never displace a warning.
keys = {
    "Em": ("E2", "B2", "E3", "E3 B3 E4 G4"),
    "D":  ("D2", "A2", "D3", "D3 A3 D4 Gb4"),
    "C":  ("C3", "G3", "C4", "G3 C4 E4 G4"),
    "Am": ("A2", "E3", "A3", "A3 C4 E4 G4"),
    "G":  ("G2", "D3", "G3", "G3 B3 D4 G4"),
    "B":  ("B2", "Gb3","B3", "Gb3 B3 Eb4 Gb4"),
    "F":  ("F2", "C3", "F3", "F3 A3 C4 E4"),
    "Fs": ("Gb2","C3", "Gb3","Gb3 A3 C4 E4"),
    "Bb": ("Bb2","F3", "Bb3","F3 Bb3 D4 F4"),
}

# In the crowded halls let the wave kick (+) carry beat three.
# Save the double kick and the higher answers for the final push.
grooves = {
    "stalk": (".... ..2. .... ..1.", "+{r}:3 !{r}:3 _{o}:2 +{r}:4 .:2 _{v}:2", "K...s.......s..."),
    "push":  ("..2. .... ..3. .2..", "+{r}:2 !{r}:2 _{o}:2 !{v}:2 +{r}:4 .:2 /{v}:2", "k...s.......s..."),
    "turn":  (".... .3.. .... .2..", "+{r}:3 {v}:3 !{o}:2 +{r}:4 .:2 !{o}:2", "k...s.......s..m"),
    "cross": ("...2 ..3. ...2 ....", "+{r}:4 .:2 {v}:2 +{r}:3 . _{v}:4", "....s...k...s..."),
    "drive": (".... ..2. ..3. ....", "+{r}:3 !{r}:3 _{o}:2 +{r}:4 .:2 !{v}:2", "k...s.......s..."),
    "climb": ("..2. 3..2 ..3. 4...", "+{r}:2 /{o}:2 {r}:4 +{r}:2 /{o}:2 {v}:2 !{o}:2", "K...s...k...S..."),
    "floor": (".... .3.. .... .1..", "+{r}:3 .:3 !{o}:2 +{r}:4 {v}:2 !{r}:2", "K.......S.....m."),
    "blow":  ("...2 .... .... ..3.", "+{r}:3 .:3 {o}:2 +{r}:3 {v}:3 {o}:2", "K.....s.......s."),
    "hang":  (".... 3... .... ..1.", "{r}:5 .:3 {o}:3 .:3 /{v}:2", "K.......S......."),
    "lock":  ("..1. .... 3... ..2.", "{r}:5 . _{v}:2 !{o}:3 .:3 /{v}:2", "k.......s......."),
    "wait":  (".... ..2. .... ....", "_{r}:6 .:2 {v}:3 .:5", "V..............."),
}


def bar(chord, line, name="stalk", synth="s"):
    root, fifth, octave, chord = keys[chord]
    reply, bass, drums = grooves[name]
    answer = "p" if name in ("climb", "blow") else "f"
    return Bar(pattern(reply, chord), line, bass.format(r=root, v=fifth, o=octave),
               drums, answer + synth)


# A quiet pickup after the arrival film. The hard E downbeat belongs
# to the first movement, no matter how long the player reads the card.
ready = Song("THE_DOOR", 8, [
    Bar("", "E4:6 .:2 fB3:4 .:4", "_E2:7 .:3 _B2:5 .", "", "pw"),
    Bar(".:6 G3:4 .:6", ".:4 E4:4 .:2 G4:4 .:2", "_C3:6 .:2 _G2:6 .:2", "", "fw"),
    Bar(".:7 fC4:4 .:5", "Gb4:5 . A4:4 .:2 fB3:4",
        "B2:6 .:2 _Gb3:5 .:3", "v...............", "fw"),
])

# B, A and G come closer together on the way down to the long E.
# Leave a gap in the answer for the next pickup or an attack.
call = "!B4:3 tA4:2 tG4 ~E4:5 .:2 G4:2 tA4"
reply = "B4:5 . tD4:2 E4:5 .:3"
hall = Song("MAIN_HALL", (6, 7), [
    bar("Em", call),
    bar("Em", reply, "push"),
    bar("C", "G4:3 B4:3 ~C5:4 G4:3 E4:3"),
    bar("D", "A4:4 .:2 Gb4:4 .:4 tB4:2", "turn"),
    bar("Em", call, "push"),
    bar("G", "D5:4 .:2 B4:4 G4:3 .:3", "cross"),
    bar("Am", "A4:3 !G4:3 E4:4 C4:3 D4:3"),
    bar("B", "Eb4:4 .:2 Gb4:4 .:2 B3:4", "turn"),
    bar("C", "E4:4 G4:3 B4:3 C5:4 B4:2", "cross"),
    bar("D", "A4:6 .:2 D4:4 A4:4", "push"),
    bar("Em", "B4:6 .:2 G4:3 E4:3 D4:2"),
    bar("B", "Gb4:4 !Eb4:2 B3:4 .:2 Gb4:2 A4:2", "turn"),
])

# An answering climb in the same meter follows Eleven past the desks.
classroom = Song("DESKS", (6, 7), [
    bar("C", "E4:2 G4:2 B4:3 ~D5:5 .:4", "lock", "r"),
    bar("G", "B4:6 .:2 fG4:3 D4:3 E4:2", "lock", "r"),
    bar("Am", "C5:3 B4:3 G4:3 A4:5 .:2", "cross", "r"),
    bar("Em", "G4:3 !Gb4:3 ~E4:6 .:2 B3:2", "hang"),
    bar("C", "E4:2 G4:2 B4:3 D5:3 wC5:4 .:2", "drive"),
    bar("D", "A4:3 !D5:3 Gb4:4 .:3 G4:3", "push"),
    bar("B", "Gb4:3 Eb4:3 B3:4 .:2 D4:2 Eb4:2", "cross"),
    bar("Em", "~E4:6 G4:3 A4:3 !B4:4", "turn"),
    bar("Am", "C5:4 wE5:3 D5:3 C5:4 .:2", "drive"),
    bar("G", "D5:5 . B4:4 A4:3 G4:3", "cross"),
    bar("Fs", "A4:3 C5:3 Gb4:4 .:4 C5:2", "push"),
    bar("B", "B4:6 .:2 Gb4:4 Eb4:2 B3:2", "turn"),
])

wing = Song("WEST_WING", (6, 7), [
    bar("Em", call, "drive"),
    bar("C", "G4:3 E4:3 C4:5 .:3 eG4:2", "push"),
    bar("G", "~B4:6 eD5:2 G4:4 B4:4", "drive"),
    bar("D", "A4:3 !Gb4:3 D4:5 .:5", "turn"),
    bar("Am", "~C5:5 . A4:3 G4:3 E4:4", "cross"),
    bar("C", "B4:3 C5:3 D5:4 wE5:4 .:2", "drive"),
    bar("B", "B4:3 Gb4:3 Eb4:4 .:3 B3:3"),
    bar("B", "Gb4:5 . A4:2 !B4:4 .:2 D5:2", "turn"),
    bar("Em", "~E5:5 D5:3 B4:4 eG4:4", "drive"),
    bar("D", "Gb4:3 A4:3 D5:4 .:6", "cross"),
    bar("C", "G4:4 .:2 E4:5 .:2 tC4:3", "push"),
    bar("B", "B3:3 D4:3 Eb4:4 Gb4:3 .:3", "turn"),
    bar("Em", call, "push"),
    bar("Em", reply, "hang"),
    bar("F", "A4:3 G4:3 ~F4:6 .:4", "wait", "r"),
    bar("B", "Eb4:6 .:2 B3:4 Gb4:2 A4:2", "lock", "r"),
])

# Rebuild the same falling figure in half time under Vecna. Leave the
# A4–E5 pair to the opening cue. In the last phase, turn upward instead
# and aim for the Ab/C harmony just outside the gym.
bound = Song("BOUND", 6, [
    bar("Em", "bB3:4 .:2 E4:3 G4:4 Gb4:3", "wait", "r"),
    bar("F", "F4:5 .:3 C4:3 .:2 fA3:3", "floor", "r"),
    bar("Em", "E4:4 G4:3 B4:5 .:2 G4:2", "blow", "s"),
    bar("B", "Gb4:3 Eb4:3 B3:5 .:2 Gb4:3", "lock", "r"),
    bar("C", "E4:3 G4:3 B4:4 C5:3 G4:3", "floor", "r"),
    bar("Bb", "D4:3 F4:3 Bb4:4 .:2 F4:4", "floor", "r"),
    bar("Fs", "A4:3 Gb4:3 C4:4 Gb4:3 A4:3", "blow"),
    bar("B", "Gb4:4 .:2 Eb4:4 .:2 B3:4", "hang", "r"),
])

broken = Song("BINDINGS", 6, [
    bar("Am", "bC5:6 .:2 tB4:2 G4:4 E4:2", "blow"),
    bar("Em", "~G4:5 .:2 tE4 B3:4 E4:2 G4:2", "push"),
    bar("F", "!A4:4 G4:2 lF4:4 .:2 C4:2 F4:2", "blow", "r"),
    bar("B", "Gb4:4 Eb4:3 B3:4 .:3 G4:2", "turn"),
    bar("C", "G4:3 B4:3 C5:4 .:2 G4:4", "blow", "r"),
    bar("D", "!A4:5 D4:3 Gb4:3 A4:3 D4:2", "push"),
    bar("Em", call, "blow"),
    bar("Em", reply, "turn"),
])

free = Song("FINAL_PUSH", 6, [
    bar("C", "oE4:2 G4:2 B4:3 ~C5:7 tB4:2", "climb"),
    bar("D", "oGb4:2 A4:2 ~D5:6 .:2 C5:2 A4:2", "climb"),
    bar("Em", "~B4:6 G4:4 .:2 E4:2 G4:2", "blow"),
    bar("B", "!Gb4:3 Eb4:3 B3:4 .:2 Gb4:2 A4:2", "turn"),
    bar("Em", call, "climb"),
    bar("C", "E4:3 G4:3 C5:4 B4:3 G4:3", "push"),
    bar("Am", "C5:4 B4:2 G4:3 A4:5 E4:2", "blow"),
    bar("B", "Gb4:4 B4:3 Eb4:5 .:2 B3:2", "turn"),
])

songs = (ready, hall, classroom, wing, bound, broken, free)
