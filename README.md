# Mad Max

A six-chapter *Stranger Things* fan game for Game Boy Color and ModRetro Chromatic, built for Emma. The cartridge opens with an illustrated 2½-second dedication. Press A or Start to skip it.

**Play:** open the supplied review cartridge in a Game Boy Color emulator. From a source checkout, build it and run `node preview.mjs` to play in the local ModRetro browser player. The player snapshots the exact cartridge and prints its SHA-256. To open a specific build, pass its path to the same command. No cartridge write is needed.

## The cassette

- **New Game** starts one of two independent tapes. Press Left or Right on the slot screen to choose **Normal** or **Easy**. Normal starts each action course at the beginning after defeat. Easy keeps two checkpoints per course. Both modes use the same obstacle placements and controls.
- **Continue** opens a tape. Its Resume screen also lets you switch difficulty with Left or Right. Choosing Normal clears that tape’s Easy checkpoints. Mirror positions, lit receivers and mine bridge positions persist in both modes. Older tapes keep their chapter unlocks and earned story scenes. The redesigned puzzle rooms start from a valid entrance on import. Replaying an earlier track keeps the tape’s furthest progress.
- **Track List:** all six titles are visible from the start. Chapter 1 is open on a blank tape. Each clear unlocks the next track. After Chapter 6, replay the whole tape in any order.
- **Developer mode:** on the title, press **Start + Select** together (browser: **Enter + Shift**), then choose any track. This uses a temporary third slot held only in working memory. Checkpoints and clears cannot write either player's battery save.

## Chapters and controls

Browser controls: arrows = D-pad; **Z** = A; **X** = B; **Enter** = Start; **Shift** = Select. In menus, Up/Down choose, A confirms and B goes back.

| Track | How to play |
|---|---|
| 01 · Mad Max | Hold Right on the ground to push, release to coast, Left to brake. Tap A for a short ollie or hold it to carry a gap. Hold B or Down to tuck. Gravel and raised seams scrub speed if you roll across them. Open holes and head strikes end the ride. |
| 02 · Max’s Mind | Walk with Left/Right. Press A or Up beside a mirror to turn it. Aim the beam at a ring to open an exit. A square or diamond opens the grille with the same mark. Targets stay lit when you redirect the beam. Use Up/Down on the ladder. The upper Trophy Gallery and lower Art Studio routes meet again before the Snow Ball. |
| 03 · Piggy Back | Steer Eleven with Left/Right, jump with A and strike at close range with B. Read a creature’s wind-up, retreat or vault a guard, and clear the seized fire door. Three hearts have to last through the approach and the fight with Vecna. |
| 04 · First Run | Hold Right to run. Use Left to slow or change direction. Tap or hold A to jump between rock ledges. A moving slab carries you, and a cracked one falls away after you land. Outrun the approaching storm and land inside the opening. |
| 05 · Vecna’s Mind | Walk to a gold wheel and press A. Lower the deck to climb it with Up/Down, or raise it to walk across. Follow the station names above each tunnel. Select opens the mine map. It marks Max’s location, the entrances to the winches under Cross and Drum, and whether each crossing is a bridge or a ladder. B or Select closes it. |
| 06 · Final Run | Use the same run and jump through a faster course. Lower shelves offer longer crossings back to the main route. Land on the last ledge and walk into the light. |

## Building and testing

Run `./build.sh` with the local ModRetro GBDK, PyBoy and Aseprite tools installed. `ASEPRITE=headless ./build.sh` uses the project's cel exporter for a noninteractive Mac session. Both paths rebuild editable masters, pack native art and link the same `build/Mad Max.gbc`; the offline browser export is in `build/web/mad-max/`. Serve that directory over HTTP. The linker checks the exact generated C file set in `tools/generated-c.list` before writing a ROM, then rejects an invalid header/checksum, overflowing ROM banks and insufficient stack headroom. If stray files are reported, keep your saves, move just `build/gen` aside and rerun `./build.sh`. When generator inputs intentionally add or remove a translation unit, review and update the manifest from a clean build.

To verify an exact build, use the ModRetro PyBoy interpreter. The adjacent matching linker `.noi` and matching `build/gen/` graphics are required. Use separate evidence directories. Tests use private battery files; they do not edit your games or cartridges.

```sh
python tools/full_course_campaign.py 'build/Mad Max.gbc' /tmp/max-campaign
python tools/course_ride_play.py 'build/Mad Max.gbc' /tmp/max-ride
python tools/course_puzzles.py 'build/Mad Max.gbc' --chapter 2 --wing art
python tools/course_puzzles.py 'build/Mad Max.gbc' --chapter 5
python tools/piggy-course-check.py 'build/Mad Max.gbc'
python tools/storm_course_play.py 'build/Mad Max.gbc' --alternate
python tools/course_save_check.py 'build/Mad Max.gbc'
```

The full-course replay follows a fresh tape through all six chapters and checks both credit cards on the emulator display. The earlier V1 scripts and material in the review folder document earlier releases.

## Editable sources

`src/game.c` routes the campaign. The two-slot journal in `src/mind_save.c` alternates checksummed records per player in 8 KiB SRAM. `src/opening.c` owns the cassette screens. Max's approved [50-pose sheet](art/Max-FINAL-All-Poses.ase) is the playable character master. The editable opening plates are in `art/`, Chapter 2 in `art/mind/`, Eleven and the gym in `art/piggy/`, Vecna's rooms in `art/vecna/`, and the bedside/tape materials in `art/tape/`. The two storm courses share `src/first_run.c`; their geometry and skyline source are in art/storm_courses.py. The extended skate master is art/After School.aseprite. The sixteen room illustrations are editable cels in art/Puzzle room murals.aseprite. Their gameplay fixtures come from art/puzzle_cells.py. Eleven and the school enemies have their own art/piggy/School fighters.aseprite master. Use Aseprite to edit saved art; avoid blindly regenerating hand-edited masters from old recipes.

The cemetery uses LCD-timed palette changes and sprite accents. Other scenes use the technique appropriate to their own art (including standard tile palettes); not every still or gameplay element uses scanline high color.

## Open-source credits

- The earlier character studies in `art/portrait/` and `art/witnesses/` adapt artwork by The Pixel Nook. Both artist packs are licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). [GB Studio Character Pack](https://the-pixel-nook.itch.io/gb-studio-character-pack) · [Retro RPG character pack](https://the-pixel-nook.itch.io/retro-rpg-character-pack)
- The jump input buffer and grace period after stepping off a ledge adapt GBVM's platform controller to Max's fixed-point movement. The MIT notice is in `licenses/GBVM-MIT.txt`. [Upstream platform controller](https://github.com/chrismaltby/gbvm/blob/bd6f41cc5e05cbe6601dcc7f8e2db89bed527fe3/src/states/platform.c)
- The alternating records inside each save slot and the CRC-CCITT code adapt Moonwake's save writer. Max's save format stores progress, room and safe footing. The MIT notice is in `licenses/Moonwake-MIT.txt`. [Upstream save writer](https://github.com/sdiaoune/moonwake/blob/0f45f5c53b5d054cc27ccb7c6f022188a952ed8c/src/save.c)
- The local GB Studio/Binjgb player includes its notices in `web/`. The Walkman object recording, Listener encounters, cinema timing, clock replies, maps and score were written for this game.
