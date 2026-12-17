"""05 · A second pair of footsteps. Two voices, two groups of three beats."""
from tracker import Bar, Song, pattern

# Keep a common high G over the changing landscape. The remembered
# melody has the same Eb, G, Bb and C as the title, in a lilting 6/8.
chords = {
    "Cm": ("C3",  "G3",  "C4",  "G3 C4 Eb4 G4 Bb4"),
    "Ab": ("Ab2", "Eb3", "Ab3", "Ab3 C4 Eb4 G4 Bb4"),
    "Eb": ("Eb2", "Bb2", "Eb3", "G3 Bb3 Eb4 F4 G4"),
    "Fm": ("F2",  "C3",  "F3",  "Ab3 C4 Eb4 F4 Ab4"),
    "Bb": ("Bb2", "F3",  "Bb3", "F3 Bb3 D4 F4 G4"),
    "Gm": ("G2",  "D3",  "G3",  "G3 Bb3 D4 F4 G4"),
    "G":  ("G2",  "D3",  "G3",  "G3 B3 D4 F4 G4"),
    "D":  ("D2",  "A2",  "D3",  "A3 D4 E4 F4 A4"),
    "Db": ("Db3", "Ab3", "Db4", "Ab3 Db4 Eb4 F4 Ab4"),
}
feels = {
    "call": (".... 2... ..3.", "_{r}:6 .:2 _{v}:4", ""),
    "walk": ("..1. 2... .3..", "{r}:5 . _{v}:4 .:2", "g.....g....."),
    "pair": ("..2. 3... 4.3.", "{r}:4 _{v}:2 _{o}:4 .:2", "k.....g....."),
    "moon": ("..2. 3..4 ..5.", "{r}:5 . _{o}:5 .", "v..........."),
    "dim":  ("..1. .2.. .3..", "_{r}:6 {v}:3 .:3", "T.....t....."),
    "step": ("..1. .3.. .2..", "{r}:3 _{o}:3 {r}:4 .:2", "k.....T....."),
}


def bar(chord, tune, shape="walk", voices="wf"):
    root, fifth, octave, keys = chords[chord]
    reply, low, drums = feels[shape]
    return Bar(tune, pattern(reply, keys), low.format(r=root, v=fifth, o=octave), drums, voices)


# The same starting G falls to C for Max and rises to C for Holly.
question = "lG4:3 Eb4:3 lC4:4 .:2"
answer = "G4:3 Bb4:2 C5:4 .:3"
shelter = Song("SHELTER", 10, [
    bar("Cm", question, "call"),
    bar("Ab", ".:2 Eb4:4 G4:3 fF4:3", "call"),
    bar("Eb", "Eb4:4 Bb3:2 G3:4 .:2", "call"),
    bar("Bb", ".:2 D4:4 .:2 fF4:4", "moon"),
    bar("Cm", question, "call"),
    bar("Ab", "Eb4:4 .:2 C4:3 fEb4:3", "moon"),
    bar("Fm", "F4:4 Eb4:2 C4:4 .:2", "call"),
    bar("Gm", "D4:5 .:3 eBb3:4", "call"),
], meter=12)

# Step into the gap Max leaves at the end of each line. Let the companion
# finish it. The little voice joins only once Holly has answered.
together = Song("TWO_SHADOWS", 9, [
    Bar(question, ".:7 fG4:2 iBb4:2 aC5", "C3:6 _G3:4 .:2", "k.....g.....", "wa"),
    bar("Ab", ".:2 C5:3 . G4:2 F4:2 Eb4:2", "walk"),
    bar("Eb", answer, "pair", "wp"),
    bar("Bb", "Bb4:4 G4:2 F4:3 D4:3", "walk"),
    bar("Gm", "D4:4 F4:2 ~G4:4 .:2", "moon"),
    bar("Ab", "C5:3 Bb4:3 G4:4 .:2", "pair", "wf"),
    bar("Fm", "F4:4 Ab4:2 C5:4 eAb4:2", "walk"),
    bar("Bb", "Bb4:6 .:2 fF4:2 fG4:2", "walk"),
    Bar("Eb4:2 G4:2 Bb4:3 .:5", ".:7 fG4:2 aC5:3", "Eb2:5 . _Bb2:6", "k.....g.....", "wf"),
    bar("Gm", "Bb4:4 G4:2 D4:4 .:2", "moon"),
    bar("Ab", "C4:3 Eb4:3 G4:3 Bb4:3", "walk", "wa"),
    bar("Cm", "C5:5 .:3 fG4:4", "pair", "wp"),
    bar("Fm", "Ab4:3 G4:3 Eb4:3 C4:3", "walk"),
    bar("Eb", "G4:4 .:2 Bb3:3 Eb4:3", "moon"),
    bar("Bb", "F4:3 D4:3 Bb3:4 .:2", "walk"),
    bar("Gm", "D4:4 F4:2 G4:4 eD4:2", "pair"),
], meter=12)

# Henry's house borrows the shape of the toll from Track 02, now in
# threes. It changes meter as the clock fills the display.
henry = Song("HENRYS_HOUSE", 10, [
    Bar("uD5:4 Bb4:4 Ab4:4", "D3:4 Bb3:4 Ab3:4", "_D2:6 _F2:6", "T.....t.....", "wf"),
    bar("Gm", "lG4:4 .:2 D4:4 .:2", "dim"),
    bar("D", "F4:4 E4:2 D4:4 .:2", "dim"),
    bar("G", "B3:5 .:3 fD4:4", "dim"),
], meter=12)

# Coming back across the creek with the telescope. The opening of the
# question turns upwards and the fifth widens to a sixth.
ridge = Song("LENS", 8, [
    Bar("G4:3 Bb4:3 lEb5:6", ".:2 Bb3:2 Eb4:2 .:3 fBb4:3",
        "Eb2:5 . _Bb2:6", "g.....g.....", "wf"),
    bar("Bb", "D5:4 Bb4:2 G4:2 F4:4", "moon"),
    bar("Ab", "C5:4 G4:2 Eb4:4 .:2", "pair", "wp"),
    bar("Eb", ".:2 G4:3 Bb4:3 C5:4", "walk"),
    bar("Fm", "Ab4:3 F4:3 C4:4 Eb4:2", "moon"),
    bar("Cm", "G4:3 C5:3 fEb5:5 .", "pair", "wp"),
    bar("Ab", "C5:4 Bb4:2 G4:3 Eb4:3", "moon"),
    bar("Bb", "F4:5 .:3 fD4:2 fF4:2", "walk"),
    bar("Eb", answer, "pair"),
    bar("Gm", "D5:3 Bb4:3 G4:3 D4:3", "walk"),
    bar("Fm", "F4:4 Ab4:2 C5:4 Bb4:2", "moon"),
    bar("Bb", "G4:4 F4:2 D4:3 F4:3", "walk"),
], meter=12)

# On the way into the cave the two footsteps fall in together.
# Leave the ends of the bars open before the stone rhythm takes over.
ledge = Song("LEDGE", 9, [
    bar("Cm", "G4:3 Eb4:3 C4:4 .:2", "step"),
    bar("Ab", "Eb4:4 .:2 G4:4 fAb4:2", "walk"),
    bar("Fm", "C5:4 Bb4:2 Ab4:4 F4:2", "step", "wp"),
    bar("G", "G4:4 .:2 D4:3 B3:3", "dim"),
    bar("Db", "F4:3 Eb4:3 Db4:4 .:2", "step"),
    bar("Cm", "Eb4:4 .:2 G3:3 Bb3:3", "step"),
    bar("Ab", "C4:4 Eb4:2 G4:4 Eb4:2", "walk"),
    bar("G", "D4:3 B3:3 G3:4 .:2", "dim"),
], meter=12)

# Leave the rungs and the tape room to sound. If the player lingers,
# the melody dissolves into the first two notes from the shelter.
ladder = Song("LADDER", 11, [
    Bar("G4:4 .:2 fEb4:4 .:2", ".:5 G3:5 .:2", "_C3:5 .:7", "", "wf"),
    Bar("C4:5 .:7", ".:6 fC4:4 .:2", "_Ab2:5 .:7", "", "wf"),
    Bar(".:4 fEb4:4 .:4", "Bb3:5 .:7", "_G2:6 .:6", "", "wf"),
    Bar("D4:5 .:7", ".:6 fG3:4 .:2", "_Bb2:5 .:7", "", "wf"),
], meter=12)

songs = (shelter, together, henry, ridge, ledge, ladder)
