# Mad Max music

The dedication sings E♭, G, B♭, G, C. The score keeps coming back to those notes. Its other recurring sound is the clock. It falls from D through B♭ to G. Inside the house, the last note rises a semitone.

| Track | Editable music | What changes in play |
| --- | --- | --- |
| 01 · Mad Max | [ride.py](ride.py) | A count-in at the school gives way to a syncopated lead. Keys take over at the record shop, the bass jumps octaves on the bridge, and the backbeat drains away near the graves. Each speaker at the gate gets a separate held phrase. |
| 02 · Max’s Mind | [mind.py](mind.py) | The clock starts in the cemetery. The lower house, rafters and school reshape it on the next downbeat. A slow dance comes into focus as Max reaches the band room. |
| 03 · Piggy Back | [school.py](school.py) | Eleven’s falling answer runs through three wings. A half-time break opens the fight. The part climbs as the bindings break. The second pulse carries the tune so the first can signal an opening. |
| 04 · First Run | [tape_audio.c](../src/tape_audio.c) | The original storm arrangement and the false ending keep their own timing. |
| 05 · Vecna’s Mind | [journey.py](journey.py) and [puzzles.py](puzzles.py) | Holly completes Max’s phrase in 6/8. The clock ticks at 30-field intervals. Notes echo in the telescope, then the stones settle into groups of 3, 3 and 2. The tune thins to a few notes at the ladder. |
| 06 · Final Run | [tape_audio.c](../src/tape_audio.c) | Lucas’s cassette leads into the original second run. The reunion and credits answer the dedication. |

[Picture cues](../src/picture_audio.c) follow the film exposures. Time there is in displayed fields. Space the attacks in increasing order and let the envelopes decay over a held caption. The hospital tape has its own cue sheet in [tape.c](../src/tape.c).

## Writing a bar

The four columns of a `Bar` are pulse 1, pulse 2, wave and noise. The optional `voices` string selects the two default pulse sounds. A `Song` supplies the step length in display fields, its bars, the meter (16 or 12 steps) and the zero-based bar to repeat from. With a pair of step lengths, even steps use the first and odd steps use the second.

- `G4:3 Bb4 C5:4 .:8` plays three notes in sixteen steps. An omitted count means one step. Flats use a lowercase b. A dot leaves the envelope alone. A dash cuts a pulse. Leave an entire column empty to write no events there.
- `~G4` bends up to the note. `dG4` is a slightly flat double. `lG4:4` and `uG4:4` swell into square and glass sounds. Both need a second step for the release. The patches, drum sounds and pitch conversion live in [tracker.py](tracker.py).
- Wave pitches are written at sounding pitch. `+C3` starts one octave high for one display field. `_C3` is soft, `!C3` is short and `/C3` is both. The wave length counter releases the note automatically.
- Noise uses one character per step. `K... s.x. k... S..x` is one bar. A wheel, attack or moving stone can take the channel, including during a snare tail.

## Building and checking

Run `ASEPRITE=headless ./build.sh` from the project root with the ModRetro toolchain. For a score-only edit after a complete build, `./link.sh` regenerates the tables and repacks the game. Both commands check all four voices, the cue addresses, tempos and loop points against the packed ROM and its matching linker symbols. Generated files stay in `build/gen`.

[The player](../src/music.c) advances in the foreground. Use `music_start` for an entrance or retry and set `music_request` for a change at the next bar. Call `music_tick` through long transfers, dialogue and hit stops. Pause resets the elapsed clock while retaining the phrase. A sound effect takes a pulse or noise channel by setting its hold counter before the next tick. The runner code and film register playback use separate clocks.

For a listening pass, follow the [campaign checks](../README.md#building-and-testing) with sound enabled. Also wait on cards and puzzle boards, try an alternate doorway, pause across a bar, restart at a checkpoint and listen for the A–E opening under repeated attacks. Check the ride into the first film, the dance into the school, and the descent into the tape in a continuous game.
