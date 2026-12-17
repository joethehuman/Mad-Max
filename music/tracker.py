"""Compile the four hardware voices. No synthesis, samples or floating point on the GB.

A bar has 16 steps (12 for compound time). C4:3 takes three steps.
A dot leaves room for the previous envelope. A dash cuts a pulse.
Pitches are sounding pitches, including the wave bass. See README.md.
"""
from dataclasses import dataclass
from pathlib import Path
import re

# Pulse prefix -> duty in eighths of a cycle, hardware envelope, initial
# scoop in 1/256 of the wavelength, vibrato depth in period units.
VOICES = {
    "s": (4, 0x46,  0, 2),  # singing square
    "~": (4, 0x47,  9, 2),  # scoop into a held note
    "!": (4, 0x54,  4, 0),  # front edge
    "t": (4, 0x43,  0, 0),  # short
    "e": (4, 0x24,  0, 0),  # echo
    "w": (4, 0x37,  0, 1),  # warm
    "p": (2, 0x33,  0, 0),  # offbeat pluck
    "q": (2, 0x22,  0, 0),  # ghost
    "a": (2, 0x35,  0, 0),  # open arpeggio
    "r": (2, 0x45,  0, 0),  # reed
    "b": (2, 0x55,  6, 2),  # brass
    "f": (2, 0x27,  0, 1),  # far away
    "i": (1, 0x34,  0, 0),  # thin glass
    "h": (1, 0x25,  0, 0),  # harmonic
    "o": (4, 0x56,  0, 2),  # open lead
    "d": (2, 0x27,  0, 0),  # slightly detuned double
    "u": (1, 0x1d,  0, 0),  # swell into glass
    "l": (2, 0x1d,  0, 0),  # swell into a warm square
}
# Noise polynomial, envelope, length at 256 Hz, optional second
# polynomial. A deep snare attack opens up into a gated wash of noise.
KIT = {
    "K": (0x54, 0x53, 21, 0x65), "k": (0x63, 0x32, 15, 0),
    "S": (0x53, 0x44, 32, 0x24), "s": (0x45, 0x33, 22, 0x34),
    "c": (0x27, 0x32, 12, 0),    "g": (0x35, 0x21, 14, 0),
    "x": (0x12, 0x21, 10, 0),    "o": (0x22, 0x23, 26, 0),
    "t": (0x17, 0x22,  7, 0),    "T": (0x37, 0x22, 10, 0),
    "m": (0x43, 0x32, 21, 0x54), "M": (0x54, 0x42, 27, 0x65),
    "v": (0x54, 0x24, 53, 0),    "V": (0x55, 0x34, 51, 0x64),
}
NAMES = ("C", "Db", "D", "Eb", "E", "F", "Gb", "G", "Ab", "A", "Bb", "B")
NOTE = re.compile(r"([^A-G]?)([A-G]b?)([1-6])")


def period(name, wave=False):
    match = NOTE.fullmatch(name)
    if not match:
        raise ValueError(f"Invalid note {name!r}")
    prefix, pitch, octave = match.groups()
    midi = 12 * (int(octave) + 1) + NAMES.index(pitch)
    freq = 440 * 2 ** ((midi - 69) / 12)
    code = round(2048 - (65536 if wave else 131072) / freq)
    if not 0 < code < 2048:
        raise ValueError(f"{name} out of range")
    return prefix, code


def pattern(rhythm, notes):
    """Place each note in a chord on the written steps. 1 is its lowest voice."""
    notes = notes.split()
    if not re.fullmatch(r"[ .1-9-]+", rhythm):
        raise ValueError(f"Invalid arpeggio {rhythm!r}")
    return " ".join(notes[int(c) - 1] if c in "123456789" else c
                    for c in rhythm.replace(" ", ""))


def part(line, size, default=None, speed=None):
    result = [0] * size
    step = 0
    for token in line.split():
        name, _, count = token.partition(":")
        n = int(count or 1)
        if n < 1 or step + n > size:
            raise ValueError(f"Bad duration in {line!r} at {token}, step {step}/{size}")
        if name == "-":
            if speed:
                raise ValueError("Use the wave note length to close a bass gate")
            result[step] = 1
        elif name != ".":
            voice, freq = period(name, wave=bool(speed))
            if speed:
                # Normal and soft bass use almost the entire written gate.
                # + adds a short pitched kick. ! leaves a gap between repeated
                # accents. A soft note marked with / is a short pickup.
                if voice not in ("", "+", "!", "_", "/"):
                    raise ValueError(f"Unknown bass attack {voice!r}")
                length = sum(speed[(step + i) % 2] for i in range(n))
                gate = min(250, round(length * (2.55 if voice in ("!", "/") else 3.97)))
                result[step] = (freq | (0x8000 if voice in ("_", "/") else 0)
                                | (0x4000 if voice == "+" else 0), gate)
            else:
                patch = voice or default
                if patch == "d":
                    freq -= max(1, round((2048 - freq) / 200))
                idx = list(VOICES).index(patch) + 1
                result[step] = (idx << 11) | freq
                # The first step swells in volume. Widen the pulse at its
                # crest, then let a falling envelope do the rest.
                if patch in ("u", "l"):
                    if n < 2:
                        raise ValueError("A swelling note needs two steps")
                    release = "a" if patch == "u" else "w"
                    idx = list(VOICES).index(release) + 1
                    result[step + 1] = (idx << 11) | freq
        step += n
    if step and step != size:
        raise ValueError(f"Expected {size} steps, got {step} in {line!r}")
    return result


@dataclass(frozen=True)
class Bar:
    lead: str
    reply: str
    bass: str
    drums: str = ""
    voices: str = "sp"


class Song:
    def __init__(self, name, speed, bars, *, meter=16, loop=0):
        self.name = name
        self.speed = (speed, speed) if isinstance(speed, int) else speed
        self.meter, self.loop, self.bars = meter, loop, bars
        if not (0 <= loop < len(bars) <= 255 and meter in (12, 16)
                and len(self.speed) == 2 and all(5 <= n <= 20 for n in self.speed)):
            raise ValueError(f"Bad clock or loop in {name}")

    def rows(self):
        for i, bar in enumerate(self.bars):
            try:
                if len(bar.voices) != 2 or any(c not in VOICES for c in bar.voices):
                    raise ValueError(f"Bad pulse voices {bar.voices!r}")
                a = part(bar.lead, self.meter, bar.voices[0])
                b = part(bar.reply, self.meter, bar.voices[1])
                c = part(bar.bass, self.meter, speed=self.speed)
                kit = bar.drums.replace(" ", "") or "." * self.meter
                if len(kit) != self.meter:
                    raise ValueError(f"Expected {self.meter} drum steps in {kit!r}")
                for one, two, low, noise in zip(a, b, c, kit, strict=True):
                    wave, gate = low or (0, 0)
                    drum = 0 if noise == "." else list(KIT).index(noise) + 1
                    yield one, two, wave, gate, drum
            except (ValueError, IndexError) as err:
                raise ValueError(f"{self.name} bar {i+1}: {err}") from err


def write_score(groups, dest: Path):
    if len(VOICES) > 31 or len(KIT) > 255:
        raise ValueError("Instrument index does not fit in a row")
    ids, declarations, index = [], [], []
    for group, songs in groups.items():
        data = [f"/* Written by music/compile.py from {group}.py */", f"BANKREF({group}_score)"]
        declarations.append(f"BANKREF_EXTERN({group}_score)")
        for song in songs:
            name = song.name
            if name in ids or len(ids) == 256 or not re.fullmatch(r"[A-Z][A-Z_0-9]*", name):
                raise ValueError(f"Invalid or repeated cue {name}")
            ids.append(name)
            ident = "notes_" + name
            declarations.append(f"extern const MusicRow {ident}[];")
            even, odd = song.speed
            index.append(f"    {{{ident}, BANK({group}_score), {song.meter}, "
                         f"{len(song.bars)}, {song.loop}, {even}, {odd}}},")
            data.append(f"const MusicRow {ident}[] = {{")
            for i, row in enumerate(song.rows()):
                if i % song.meter == 0:
                    data.append(f"    /* {i // song.meter + 1} */")
                data.append("    {0x%04x,0x%04x,0x%04x,%d,%d}," % row)
            data.append("};")
        (dest / f"score_{group}.inc").write_text("\n".join(data) + "\n")
    (dest / "score_ids.h").write_text("enum { " + ", ".join("MUSIC_" + name for name in ids) + " };\n")
    tables = [*declarations, "static const MusicCue cues[] = {", *index, "};",
              "static const Voice sounds[] = { {0,0,0,0},"]
    for duty, env, scoop, depth in VOICES.values():
        tables.append(f"    {{{[1, 2, 4].index(duty)*64},{env},{scoop},{depth}}},")
    tables.extend(["};", "static const Drum kit[] = { {0,0,0,0},"])
    for poly, env, length, tail in KIT.values():
        tables.append(f"    {{{poly},{env},{64-length},{tail}}},")
    (dest / "score_index.inc").write_text("\n".join(tables + ["};\n"]))
    print(f"Music: {len(ids)} cues, {sum(len(s.bars) for v in groups.values() for s in v)} bars")
