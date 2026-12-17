"""01 · After school. The four places on the long road each get a verse."""
from tracker import Bar, Song, pattern

# The first four bars on the cassette are in C minor. Step out into its
# relative major at the school. The upper part sings across the backbeat.
chords = {
    #             bass   fifth octave    three keys and a high answer
    "Eb":        ("Eb2", "Bb2", "Eb3",  "G3 Bb3 Eb4 G4"),
    "Ab":        ("Ab2", "Eb3", "Ab3",  "C4 Eb4 G4 Bb4"),
    "Cm":        ("C3",  "G3",  "C4",   "G3 C4 Eb4 G4"),
    "Bb":        ("Bb2", "F3",  "Bb3",  "F3 Bb3 D4 F4"),
    "Gm":        ("G2",  "D3",  "G3",   "G3 Bb3 D4 F4"),
    "Fm":        ("F2",  "C3",  "F3",   "Ab3 C4 Eb4 F4"),
    "G":         ("G2",  "D3",  "G3",   "G3 B3 D4 G4"),
    "Db":        ("Db3", "Ab3", "Db4",  "Ab3 C4 Db4 F4"),
    "Abm":       ("Ab2", "Eb3", "Ab3",  "Ab3 B3 Eb4 Ab4"),
}

# Each accompaniment has its own bass phrasing. Tuck a few answering
# notes between the long notes of the melody. The wheels can cut any drum.
parts = {
    "push": ("..2. .1.. ..3. ..2.", "+{r}:3 .:2 /{v} {o}:2 +{r}:3 _{v}:2 . {o}:2", "k...s.x.....s.x."),
    "flip": ("..1. .3.. .2.3 ..4.", "+{r}:2 . _{o} .:2 {v}:2 +{r}:2 . {o}:2 . /{v} .", "k...s...k...s.o."),
    "keys": ("..1. 23.2 ..1. 32.4", "+{r}:3 . {o}:2 !{v}:2 +{r}:3 . {o}:2 !{v}:2", "K...s.x.k...s..x"),
    "break":("..3. .2.. 4.32 .1..", "+{r}:4 .:2 {v}:2 {o}:4 .:2 _{v}:2", "k...s.....x.s.mM"),
    "span": ("1.2. 3.2. 1.2. 4.3.", "+{r}:2 !{r}:2 {o}:2 !{r}:2 +{r}:2 !{v}:2 {o}:2 !{v}:2", "K...s.x.K...s.x."),
    "air":  (".1.2 .3.4 .3.2 .3.2", "+{r}:3 .:3 {v}:2 +{o}:3 . {r}:3 .", "K...s.o.k...s..x"),
    "rail": ("..1. ..2. ..3. ....", "+{r}:4 .:2 _{v}:2 {o}:3 .:2 _{v}:3", "k...s...k...s..."),
    "dusk": ("..2. ..3. .... .1..", "{r}:6 _{v}:2 {r}:4 .:2 _{o}:2", "k...g...k.....g."),
    "toll": (".... .1.. ..2. ....", "{r}:7 . {v}:5 .:3", "T.......t......."),
}


def bar(harmony, tune, part="push", voice="sp"):
    r, v, o, keys = chords[harmony]
    pattern2, bass, kit = parts[part]
    return Bar(tune, pattern(pattern2, keys), bass.format(r=r, v=v, o=o), kit, voice)


# One bar of rim clicks, followed by an offbeat synth pickup if Max waits.
card = Song("PUSH_OFF", 7, [
    Bar("", ".:6 pBb3:2 .:2 pEb4:2 .:2 pF4:2", "Eb3:4 .:4 Bb2:4 .:4", "t...t...t...t.t."),
    bar("Ab", ".:6 eC5:4 eBb4:4 .:2", "dusk", "eq"),
    bar("Bb", ".:8 wF4:4 tEb4:2 tF4:2", "rail", "wq"),
], loop=1)

# The hook vaults up on the last eighth of beat two. Its offbeat tail
# changes the second time, then turns around to quote the dedication.
hook = "G4:3 tBb4:3 ~C5:4 Bb4:2 G4:3 tF4"
answer = "Eb4:5 . F4:2 G4:4 .:2 tEb4:2"
campus = Song("CAMPUS", 7, [
    bar("Eb", hook),
    bar("Ab", answer, "flip"),
    bar("Cm", "G4:3 Bb4:3 C5:4 Eb5:3 tD5:3"),
    bar("Bb", "Bb4:6 .:2 F4:3 . tEb4:2 tF4:2", "break"),
    bar("Eb", hook),
    bar("Ab", "Eb4:4 .:2 G4:3 Bb4:3 C5:4"),
    bar("Fm", "Ab4:3 tG4:3 F4:4 .:2 C4:2 Eb4:2", "flip"),
    bar("Bb", "D4:6 .:2 rF4:3 tG4:3 tBb4:2", "break"),
    bar("Eb", "Eb4:2 G4:2 Bb4:3 G4:3 ~C5:4 Bb4:2"),
    bar("Gm", "G4:4 .:2 tD4:2 Bb3:4 .:2 D4:2", "flip"),
    bar("Ab", "Eb4:5 . G4:2 C5:4 Bb4:2 G4:2"),
    bar("Bb", "F4:6 .:4 D4:2 Eb4:2 F4:2", "break"),
])

# The sign outside the record store. Give the keys the hook's syncopation,
# take the lead up to the other side of the octave and let it come back down.
shops = Song("RECORDS", 7, [
    bar("Ab", "~Eb5:6 tC5:2 Bb4:3 G4:3 Ab4:2", "keys"),
    bar("Bb", "F4:4 .:2 G4:2 Bb4:6 tF4:2", "flip"),
    bar("Gm", "G4:3 !Bb4:3 ~D5:6 Bb4:2 G4:2", "keys"),
    bar("Cm", "C5:6 .:2 pEb4:2 pG4:2 rBb4:2 rC5:2", "break"),
    bar("Ab", "Eb5:3 tD5:3 C5:4 .:2 Bb4:2 C5:2", "keys"),
    bar("Fm", "~Ab4:6 .:2 C4:3 Eb4:3 F4:2", "flip"),
    bar("Bb", "F4:3 !Bb4:3 C5:4 D5:2 F5:4", "keys"),
    bar("Bb", "D5:4 .:2 Bb4:3 .:3 tG4:2 tF4:2", "break"),
    bar("Eb", hook, "keys"),
    bar("Ab", answer, "flip"),
    bar("Cm", "G4:3 Bb4:3 C5:4 Eb5:3 D5:3", "keys"),
    bar("Bb", "Bb4:5 .:3 rF4:3 rG4:3 rBb4:2", "break"),
])

# Broken planks. Hold the notes across the gaps against the double octaves.
bridge = Song("BRIDGE", 7, [
    bar("Cm", "!Eb5:3 C5:3 ~G4:7 .:3", "span", "op"),
    bar("Ab", "Ab4:4 G4:2 Eb4:4 .:2 rG4:2 rAb4:2", "air"),
    bar("Eb", "Bb4:6 G4:4 F4:2 Eb4:4", "span", "sp"),
    bar("Bb", ".:2 !F4:3 G4:3 ~D4:6 F4:2", "air"),
    bar("Cm", "!Eb4:3 !G4:3 Bb4:2 ~C5:6 .:2", "span"),
    bar("Ab", "Eb5:4 tD5:2 C5:3 .:3 Bb4:2 G4:2", "air"),
    bar("Fm", "~Ab4:6 .:2 G4:3 F4:3 Eb4:2", "span"),
    bar("G", "D4:4 .:2 B3:4 tD4:2 F4:2 G4:2", "break"),
    bar("Cm", "~C5:6 G4:4 .:2 Bb4:2 C5:2", "air"),
    bar("Bb", "D5:4 .:2 Bb4:4 F4:3 .:3", "span"),
    bar("Ab", "C5:6 Eb4:4 .:2 G4:2 Ab4:2", "air"),
    bar("G", "B4:4 G4:4 D4:4 .:2 B3:2", "break"),
])

# The gate. The C in the refrain flattens to B natural. The last two
# bars leave the clock ticking instead of returning to the backbeat.
graves = Song("HEADSTONES", 7, [
    bar("Cm", hook, "rail", "wa"),
    bar("Ab", answer, "rail", "wa"),
    bar("Cm", "G4:3 Bb4:3 C5:5 .:3 Bb4:2", "dusk", "wf"),
    bar("G", "B4:6 .:2 G4:4 fD4:4", "dusk", "wf"),
    bar("Ab", "C5:4 Bb4:3 G4:4 .:2 eEb4:3", "dusk", "wf"),
    bar("Abm", "B4:4 Ab4:3 Eb4:6 .:3", "toll", "wf"),
    bar("Gm", "D4:4 Bb3:3 G3:5 .:4", "toll", "wf"),
    bar("Db", ".:2 F4:4 Eb4:4 Db4:4 .:2", "toll", "wf"),
    bar("Cm", "G4:3 Bb4:3 ~C5:6 .:4", "toll", "wf"),
    bar("G", "B4:6 .:4 eD4:3 .:3", "toll", "wf"),
    bar("Abm", "Ab4:6 .:4 Eb4:6", "toll", "wf"),
    bar("Gm", "D4:5 Bb3:5 G3:6", "toll", "wf"),
], loop=4)

# Two player-paced lines at the gate. Reset the chord when the speaker
# changes. If the reader waits, keep just the far end of each answer.
voice = Song("AT_THE_GATE", 9, [
    Bar("G4:4 .:2 fBb4:4 .:6", ".:3 Eb4:4 .:5 hG4:4", "C3:7 .:3 _G3:5 .", "v...............", "wf"),
    Bar("fG4:5 .:11", ".:5 G3:4 .:7", "_Ab2:6 .:10", "T.......t.......", "wf"),
    Bar(".:5 hD4:4 .:7", "D3:5 .:5 fAb3:6", "_G2:7 .:9", "T.......t.......", "wf"),
    Bar("Eb4:4 .:4 hG4:4 .:4", ".:4 G3:4 .:8", "_C3:6 .:4 _G2:4 .:2", "T.......t.......", "wf"),
], loop=1)

answering = Song("MAXINE", 9, [
    Bar("D4:5 Bb3:4 Ab3:5 .:2", ".:3 D5:3 .:3 Bb4:3 Ab4:4", "B2:6 .:2 Bb2:6 .:2", "V.......t.......", "wf"),
    Bar("G3:5 .:11", ".:5 D4:4 .:7", "_G2:6 .:10", "T.......t.......", "wf"),
    Bar(".:5 hD4:4 .:7", "D3:5 .:5 fAb3:6", "_Ab2:7 .:9", "T.......t.......", "wf"),
    Bar("B3:4 .:4 hD4:4 .:4", ".:4 G3:4 .:8", "_G2:6 .:4 _B2:4 .:2", "T.......t.......", "wf"),
], loop=1)

songs = (card, campus, shops, bridge, graves, voice, answering)
