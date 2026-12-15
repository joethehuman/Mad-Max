# Mad Max

A six-chapter *Stranger Things* fan game for Game Boy Color and ModRetro Chromatic, built for Emma. The cartridge opens with an illustrated 2½-second dedication. Press A or Start to skip it.

## RC2 local review

This candidate combines [chapter presentation](docs/RC2-A.md), [Piggy Back](docs/RC2-B.md) and [storm courses and puzzles](docs/RC2-C.md) on RC1. The three notes describe the individual passes. The entrance owns the window until Play, then the hall shows the two-row waffle meter on the first gameplay frame. Only First Run walks forward at the light.

The post-playtest build carries the headstones through the last cemetery gate and gives Eleven the same short haircut in both school films. In the Snow Ball, each attack leaves an opening. The last push sends Vecna up and out through his side of the gym before the original release film. `tools/piggy-course-check.py` plays both exits and checks the visible sprites.

Each track opens on its playable scene. Release the previous button and press A or Start to play. B returns to Track List, or to the title in developer mode. Resuming inside a level or retrying immediately skips the card. Build the checked-out candidate with `ASEPRITE=headless ./build.sh`. Verify the resulting `build/Mad Max.gbc` with the checks below.

## Archived RC1 package

[Mad Max v1.0-rc1](https://github.com/joethehuman/Mad-Max/releases/tag/v1.0-rc1) is the private candidate for physical Chromatic testing. It preserves the approved Batch 4 game at `3305e0d` byte for byte. Gameplay, art, films, sound, menus and progression are frozen. Reserve `v1.0.0` for the Christmas 2026 Edition after hardware approval.

[Verification and build identity](docs/Release-v1.0-rc1.md) · [Chromatic checklist](docs/Hardware-checklist.md) · [Controls](#chapters-and-controls)

**Play offline** by downloading the standalone HTML asset or opening `v1.0-rc1/play.html` in the unzipped complete package. Choose **Play with sound**. The player contains the verified cartridge and emulator. It keeps a separate RC1 tape store where the browser permits local-file storage. Keep the file in the same location and browser profile if you want to resume. Browser saves can disappear when site data is cleared.

**Play the ROM** by opening the supplied `.gbc` in a Game Boy Color emulator. For a local ModRetro preview from this checkout, pass the exact ROM path to `node preview.mjs`. Without an argument it uses the current build. The player snapshots the cartridge and prints its SHA-256.

**For print**, open `v1.0-rc1/Screenshots/index.html` in the complete package or `Screenshots/index.html` in the screenshots download. The six box options are spoiler-free. Booklet, cinema and personal images are grouped separately. Place the original PNGs at their 10:9 aspect ratio.

## The cassette

- **New Game** starts one of two independent tapes. On the slot screen, move down to Difficulty. Left and Right change the checked setting. New tapes start on Medium. Easy places four checkpoints near the fifths of each run, Medium places one near halfway, and Hard starts you at the beginning. After defeat, press A to retry or B to go back to the title.
- **Continue** starts the last played tape at its saved chapter checkpoint. When you last chose a completed track, it starts that replay again. **Track List** lets you switch tapes and choose a track. The header counts completed tracks. Select the current track to resume, or replay a completed track. Difficulty sits below the list and is saved per tape. Switching to Hard clears action checkpoints. House and school entrances and Holly’s puzzle progress still save separately. Press A once per page to advance dialogue. At an entrance, release the previous button and press A or Start to begin. Doorway hints stay up while Max is in front of the frame, with three pixels of leeway on each side. Stepping outside that area clears the hint immediately.
- **Track List:** all six titles are visible from the start. Chapter 1 is open on a blank tape. Each clear unlocks the next track. After Chapter 6, replay the whole tape in any order.
- **Developer mode:** on the title, press **Start + Select** together (browser: **Enter + Shift**), then choose any track. This uses a temporary third slot held only in working memory. Checkpoints and clears cannot write either player's battery save.

## Chapters and controls

Browser controls: arrows = D-pad; **Z** = A; **X** = B; **Enter** = Start; **Shift** = Select. In menus, Up/Down choose, A confirms and B goes back.

| Track | How to play |
|---|---|
| 01 · Mad Max | Hold Right to push. Every three clean landings raise your cruising speed, up to three increases. A clean landing also gives a short push while you hold Right. Release to coast or hold Left to brake. Tap A to pop over rubble and hold it for long gaps. Jump the orange cones and the broken planks. Roll across gravel to play it safe or jump it to keep your speed. Press B or Down to duck a swallow. |
| 02 · Max’s Mind | Walk with Left/Right. Use Up at a door or staircase and Down at an opening. Watch where you stand in relation to the clock on each floor. Doors stay ajar after you pass through them during a visit. In the school, find a way around the jammed gym doors to reach the Snow Ball. |
| 03 · Piggy Back | Move with Left/Right, jump with A and tap or hold B to fire. Crouch under a leaping Demodog with Down, then turn to shoot. A braced Demogorgon can deflect a head-on shot. Get above or behind it, or catch it skidding. Each waffle takes three hits. A pickup restores up to three points. At the Snow Ball, run under Vecna’s leap, jump his low vine, leave the lane under a falling vine and duck his long punch. Stay clear of his landing and his body. Face him and fire when he kneels after each attack, including each falling vine. Listen for two rising notes. A push reaches across the gym. It can also land while he stands idle, but breaks into sparks while he winds up, attacks or leaps. After losing to Vecna, A retries the ballroom at full health on Easy and Medium. Hard restarts the school. Leaving the chapter keeps the usual tape checkpoints. |
| 04 · First Run | Right runs. Release to coast or use Left to brake. Tap A to drop onto a short step, hold A to cross a long gap. Aim for where a moving rock will be when you land. Ride it forward before jumping off. Twin points mark a lift. Jump high from it to reach a roof. Spring off orange slabs as soon as they crack. Run to build your lead when you hear the storm. At the light, press A to walk in and A again to advance. |
| 05 · Vecna’s Mind | Up talks to Holly, opens the drawer or raises the telescope. At the clock, find three different signs in order. Left/Right chooses a wheel, Up/Down turns it and A tests your guess. Compare the last three rows. Each sign counts once. Select explains the counts and gives a hint. At the telescope, aim with Left/Right, zoom with Up/Down and turn the cap with A. When the rings brighten together, hold still. Press A after confirmation and again after Holly speaks. A also skips the cave close-up. B leaves the clock or lowers the telescope while aiming. In the cave, walk into a rock to push. B undoes a push, holding Select resets the board and Start backs out. Use Down to climb through the open shaft. |
| 06 · Final Run | The same controls carry you through a faster storm. Ease off over short landings and watch the next rock while riding the current one. The orange ledges break faster. At the light, Max stops beside Lucas. Press A once per line. |

## Building and testing

To reproduce RC1 on a Mac with the ModRetro toolchain installed, start at the root of a clone containing the tag. Use a fresh directory so that generated art, film caches and batteries from earlier work cannot affect verification.

```sh
(
set -eu
dest="$(mktemp -d)"
git rev-parse 'v1.0-rc1^{commit}'
git archive --format=tar -o "$dest/source.tar" v1.0-rc1
mkdir "$dest/source"
tar -xf "$dest/source.tar" -C "$dest/source"
cd "$dest/source"
ASEPRITE=headless ./build.sh
printf '%s  %s\n' '32c9a1def7c93d735f1b48f254c6809d637586cd8b1b62ea11b37d34b65d5439' 'build/Mad Max.gbc' | shasum -a 256 -c -
cmp 'build/Mad Max.gbc' build/web/mad-max/mad-max.gbc
)
```

RC1 used GBDK-2020 4.5.0, SDCC 4.5.1 #15267, Python 3.13.12, PyBoy 2.7.0, Pillow 12.3.0 and NumPy 2.5.5. The script looks under `~/Library/Application Support/modretro-chromatic/toolchain/.local` for `gbdk` and `pyboy-venv`. The headless path uses the project's cel exporter. Running `./build.sh` directly uses the local Aseprite application. Both paths read the editable masters. Use the headless path above for the release comparison.

The packed cartridge is `build/Mad Max.gbc`. Serve the development web export in `build/web/mad-max/` over HTTP. The standalone HTML in the release embeds this same ROM, Binjgb, settings and notices for direct offline use. The build checks the exact generated C file set in `tools/generated-c.list`, header, checksums, bank bounds, DMA alignment, film catalog, WRAM headroom and linked poses. If it reports stray files, keep your saves, move just `build/gen` aside and rerun the build. When generator inputs intentionally add or remove a translation unit, review and update the manifest from a clean build.

To verify an exact build, use the ModRetro PyBoy interpreter. The adjacent matching linker `.noi` and matching `build/gen/` graphics are required. Use separate evidence directories. Tests use private battery files; they do not edit your games or cartridges.

```sh
python tools/full_course_campaign.py 'build/Mad Max.gbc' /tmp/max-campaign --films
python tools/course_ride_play.py 'build/Mad Max.gbc' /tmp/max-ride
python tools/maze_play.py 'build/Mad Max.gbc' --detours --cold
python tools/maze_play.py 'build/Mad Max.gbc' --replay --shots /tmp/max-track-02
python tools/course_puzzles.py 'build/Mad Max.gbc' --chapter 5
python tools/shaft_solver.py
python tools/chapter_intro_play.py 'build/Mad Max.gbc'
python tools/piggy-course-check.py 'build/Mad Max.gbc' --captures /tmp/max-combat
python tools/storm_course_play.py 'build/Mad Max.gbc' --mechanics
python tools/storm_course_play.py 'build/Mad Max.gbc' --compare
python tools/course_save_check.py 'build/Mad Max.gbc'
```

The full-course replay follows a fresh tape through all six chapters, checks both credit cards and verifies a cold restart. It defaults to Hard on the first tape. Add `--mode medium --slot 2` or `--mode easy` to check the other settings. The `--films` check also compares every LCD refresh of each film with its encoded RGB555 artwork while sound emulation runs. The earlier V1 scripts and material in the review folder document earlier releases.

The focused LCD timing check uses SameBoy’s CGB core. With `SAMEBOY` pointing at a SameBoy 1.0.5 source tree built with `make lib` and `CGB_BOOT_ROM` pointing at its CGB boot ROM, run the following commands. The check enters the school cutscene with gameplay sprites still in hardware memory and counts palette writes during pixel drawing.

```sh
cc -O2 -I"$SAMEBOY/Core" tools/films/check_lcd.c "$SAMEBOY/build/lib/libsameboy.a" -lm -o build/check-film-lcd
build/check-film-lcd 'build/Mad Max.gbc' 'build/Mad Max.noi' "$CGB_BOOT_ROM"
```

## Editable sources

`src/game.c` routes the campaign. During the ride and the two runs, the VBlank handler samples held buttons and retains new presses until the next update. `src/skate.c` handles the board. `src/first_run.c` handles both runs. `src/motion_video.c` streams hidden tiles and `src/storm_video.c` commits the prepared storm map. See [Movement and video](MOVEMENT.md) for the timing and memory constraints.

The two-slot journal in `src/mind_save.c` alternates checksummed records per player in 8 KiB SRAM. `src/opening.c` owns the cassette screens. Max's approved [50-pose sheet](art/Max-FINAL-All-Poses.ase) is the playable character master. The editable opening plates are in `art/`, Chapter 2 in `art/mind/`, Eleven and the gym in `art/piggy/`, Vecna's rooms in `art/vecna/`, and the bedside/tape materials in `art/tape/`. The two storm courses share `src/first_run.c`; their geometry and skyline source are in art/storm_courses.py. The extended skate master is art/After School.aseprite. The Creel House and school layout lives in art/maze_map.py. The matching scenery is in art/Creel House and school.aseprite. Chapter 5’s walking scenery is in art/vecna/journey/, and its full-screen puzzle art is in art/holly_boards.py. The shaft uses the editable Shaft floor and Shaft pieces cels in that journey folder. The latter holds the rock, three standing and three pushing views of Max, two dust cels and the impact. Edit each complete pose as one image. The packer splits out the face and clothing details into one extra sprite per eight-pixel row. The packer and solver share `art/shaft_layout.py`.

### Gameplay art for tracks 1–3

The build reads the saved Aseprite masters directly. The optional commands below **replace the indicated cels**, so preserve manual work before running them. Run from the checkout root with the project Python environment.

| To redraw | Command | Editable masters in `art/` |
| --- | --- | --- |
| Hawkins and its props | `python art/after_school.py` | `After School.aseprite`, assembled from `ride/` and the route layers |
| Cemetery, house, school and return visits | `python art/maze_rooms.py --author` | `Creel House and school.aseprite` and the transparent differences in `Used thresholds.aseprite` |
| Three school wings, Eleven and Vecna’s floor poses | `python art/piggy/school_course.py` | `piggy/Main Hall.aseprite`, `Classrooms.aseprite`, `West Wing.aseprite` and `School fighters.aseprite` |
| The three arena states | `python art/dance.py` | `piggy/Snow Ball.aseprite` |
| Vecna’s combat poses and archived breakup | `python art/piggy/fight_motion.py` | Vecna layers in `piggy/School fighters.aseprite` and `piggy/Vines and recoil.aseprite` |

`art/school.py` draws both versions of Hawkins School. `art/piggy/school_layout.py` supplies the world coordinates for the full playable wings and their encounter landmarks. `art/dance.py` draws both gyms. After changing shared fixtures, redraw the relevant masters in **both** tracks. Edit enemies, vines, pinned Max and the powers directly in their Aseprite files. The character recipes preserve those hand-drawn cels.

A doorway and its reverse share one session flag. Each one-way descent has its own flag. The clock hall, the two balconies and the rafters share a plate. Keep the changed tiles of each opening separate so they can be applied in any order. The arena packs the stationary part of Max into the lower wall and draws the remaining colors as sprites. The binding meter, partial waffles and dialogue have reserved graphics slots.


The six chapter endings and the school arrival use [the V3 film masters](art/films/v3/README.md). Each film has a full-color 160 × 144 exposure sheet, an editable timed GIF and a list of poses selected for the cartridge. All seven films share identical tiles and scanline palettes across scenes so the complete game fits a 4 MiB cartridge. The player clears gameplay sprites, loads the first line’s palettes during vertical blanking and streams the remaining colors between scanlines. Short tile transfers use horizontal blanking to prepare the hidden video page. The remaining transfers finish in vertical blanking before the page is shown on its authored frame. Earlier film artwork remains in `art/films/`.

### The cassette and score

The title, reels, liner and credits use the saved `Campaign.aseprite`, `Reels.aseprite`, `Tape Liner.aseprite` and `End of Tape.aseprite` in `art/`. The dedication uses its own `Dedication.aseprite`. The original drawing recipes are `art/transport.lua` and `art/credits.lua`. Running a recipe overwrites editable work. In particular, the transport recipe expects the **original** opening artwork before the new layers were added. Use the current Aseprite files for regular edits.

- `tools/track_card.py` packs the title, slots and track pages. `src/track_card.c` changes selection and spindle positions on a hidden map, then switches maps at VBlank. Keep the six reel frames the same size.
- `tools/field_cards.py` builds the entrance cards and the dialogue, hint, puzzle, pause and retry strips. The card packer checks the 48-tile limit. Chapter 3 packs the waffle meter, boss health and compact pause and retry controls separately in `tools/piggy_hud.py`. Live puzzle symbols remain separate. Film lettering lives in `tools/films/film_type.py`.
- `src/opening_audio.c` and `src/reunion.c` share a five-note signature. `src/audio.c`, `src/mind_audio.c`, `src/piggy_audio.c`, `src/vecna.c` and `src/holly_puzzles.c` score the ride, house, school, ridge and puzzles. `src/tape_audio.c` carries the bedside melody through the opening in the rock and into the final run. The two runs share a beat and have different answers at the light.
- `src/picture_audio.c` cues the illustrations in LCD refreshes. The tape scene takes its cue points from the Chapter 5 master via `src/tape.c`. When retiming a shot, check the sound against the new exposures. The film records register writes before playback. Verify the recording fits and the display stays in sync with sound enabled.

On a cleared tape or in developer mode, Track 02 waits on the illustrated Snow Ball shot for a fresh A press. On first completion, that shot leads directly into the corridor. The replay check above verifies that the entire picture above the return strip stays unchanged.

## Open-source credits

- The film player adapts the CC0 GBDK-2020 high-color example. The build uses the SDK’s `png2hicolorgb` converter to prepare scanline palettes. [GBDK high-color example](https://github.com/gbdk-2020/gbdk-2020/tree/develop/gbdk-lib/examples/gb/hicolor) · [Converter credits](https://github.com/bbbbbr/png2hicolorgb)
- The earlier character studies in `art/portrait/` and `art/witnesses/` adapt artwork by The Pixel Nook. Both artist packs are licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). [GB Studio Character Pack](https://the-pixel-nook.itch.io/gb-studio-character-pack) · [Retro RPG character pack](https://the-pixel-nook.itch.io/retro-rpg-character-pack)
- The jump input buffer and grace period after stepping off a ledge adapt GBVM's platform controller to Max's fixed-point movement. The MIT notice is in `licenses/GBVM-MIT.txt`. [Upstream platform controller](https://github.com/chrismaltby/gbvm/blob/bd6f41cc5e05cbe6601dcc7f8e2db89bed527fe3/src/states/platform.c)
- The alternating records inside each save slot and the CRC-CCITT code adapt Moonwake's save writer. Max's save format stores progress, room and safe footing. The MIT notice is in `licenses/Moonwake-MIT.txt`. [Upstream save writer](https://github.com/sdiaoune/moonwake/blob/0f45f5c53b5d054cc27ccb7c6f022188a952ed8c/src/save.c)
- The local GB Studio/Binjgb player includes its notices in `web/`. The Walkman object recording, Listener encounters, cinema timing, clock replies, maps and score were written for this game.
