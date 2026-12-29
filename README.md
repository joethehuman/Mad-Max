# Mad Max

I made this six-track Game Boy Color adventure for Emma. Skate home through Hawkins, find a way through Max’s memories and make a run for the music. Two sides of a cassette hold two separate saves.

An unofficial *Stranger Things* fan game.

## [Christmas 2026 edition · v1.0.1](https://github.com/joethehuman/Mad-Max/releases/tag/v1.0.1)

**[Download the game and manual](https://github.com/joethehuman/Mad-Max/releases/download/v1.0.1/mad-max-v1.0.1.zip)** · [Read the illustrated manual](docs/Mad-Max-Manual.pdf) (20 pages) · [Download PDF](https://github.com/joethehuman/Mad-Max/releases/download/v1.0.1/Mad-Max-Manual.pdf)

The game is free. Unzip the download and open `Play.html` in a browser, or open the `.gbc` file in a Game Boy Color emulator. You can also play on compatible hardware such as the ModRetro Chromatic.

[Offline player](https://github.com/joethehuman/Mad-Max/releases/download/v1.0.1/mad-max-v1.0.1-offline.html) · [Cartridge ROM](https://github.com/joethehuman/Mad-Max/releases/download/v1.0.1/mad-max-v1.0.1.gbc) · [Editable source](https://github.com/joethehuman/Mad-Max/releases/download/v1.0.1/mad-max-v1.0.1-source.zip) · [Checksums](https://github.com/joethehuman/Mad-Max/releases/download/v1.0.1/SHA256SUMS.txt) · [Licenses and credits](https://github.com/joethehuman/Mad-Max/releases/download/v1.0.1/LICENSES.txt)

Choose **Play with sound**. Use the arrows to move, Z for A, X for B, Enter for Start and Shift for Select. Keep the HTML file in the same location and browser profile to resume. Browser storage can be cleared or disabled. The player keeps the original save key.

The cassette dedication opens the game. Press A or Start to skip to the title. Choose **New Game** for a fresh tape. On each track, release the previous button and press A or Start to play. B returns to Track List. Resuming or retrying within a level skips the card.

[The cassette](#the-cassette) · [Tracks and controls](#tracks-and-controls) · [Build from source](#building-and-testing) · [The closing cassette’s history](https://github.com/joethehuman/Mad-Max/commit/98f0cbfd3cd7ec1b2d8c76293312eac564d42883)

The [original cartridge tag](https://github.com/joethehuman/Mad-Max/tree/v1.0.0) preserves the exact Christmas source. The v1.0.1 source adds the manual, license and updated build instructions. Both versions build the same ROM, byte for byte.

### Earlier candidates

- [RC5](https://github.com/joethehuman/Mad-Max/releases/tag/v1.0-rc5) added [17 hand-drawn rock piles](art/ride/Rubble.png) to Track 01. Its source and ROM match the Christmas edition.
- [RC4](https://github.com/joethehuman/Mad-Max/releases/tag/v1.0-rc4) updated the score for Tracks 01, 02, 03 and 05 and their cutscenes. Both storm runs kept their original arrangements.
- [RC3](https://github.com/joethehuman/Mad-Max/releases/tag/v1.0-rc3) updated Eleven’s two films in Piggy Back.
- [RC2](https://github.com/joethehuman/Mad-Max/releases/tag/v1.0-rc2) combined [track presentation](docs/RC2-A.md), [Piggy Back](docs/RC2-B.md) and [storm courses and puzzles](docs/RC2-C.md).
- [RC1](https://github.com/joethehuman/Mad-Max/releases/tag/v1.0-rc1) preserved the approved Batch 4 game at `3305e0d`. See its [verification notes](docs/Release-v1.0-rc1.md) and [Chromatic checklist](docs/Hardware-checklist.md).

## The cassette

- **New Game** starts an independent save on **Side A** or **Side B**. Move down to Difficulty and press Left or Right to change the setting. Both sides start on Medium. Easy places four checkpoints near the fifths of each run, Medium places one near halfway, and Hard starts you at the beginning. After defeat, press A to retry or B to go back to the title.
- **Continue** resumes the last side you played at its saved track checkpoint. When you last chose a completed track, it starts that replay again. **Track List** lets you switch sides and choose a track. The header counts completed tracks. Select the current track to resume, or replay a completed track. Difficulty sits below the list and is saved per side. Switching to Hard clears action checkpoints. House and school entrances and Holly’s puzzle progress still save separately. Press A once per page to advance dialogue. At an entrance, release the previous button and press A or Start to begin. Doorway hints stay up while Max is in front of the frame, with three pixels of leeway on each side. Stepping outside that area clears the hint immediately.
- **Track List** shows all six titles from the start. Track 01 is open on a blank side. Each clear unlocks the next track. After Track 06, replay the tracks in any order.
- **Developer mode:** on the title, press **Start + Select** together (browser: **Enter + Shift**), then choose any track. This uses a temporary third slot held only in working memory. Checkpoints and clears cannot write either player's battery save.

## Tracks and controls

Browser controls: arrows = D-pad; **Z** = A; **X** = B; **Enter** = Start; **Shift** = Select. In menus, Up/Down choose, A confirms and B goes back.

| Track | How to play |
|---|---|
| 01 · Mad Max | Hold Right to push. Every three clean landings raise your cruising speed, up to three increases. A clean landing also gives a short push while you hold Right. Release to coast or hold Left to brake. Tap A to pop over rubble and hold it for long gaps. Jump the orange cones and the broken planks. Roll across gravel to play it safe or jump it to keep your speed. Press B or Down to duck a swallow. |
| 02 · Max’s Mind | Walk with Left/Right. Use Up at a door or staircase and Down at an opening. Watch where you stand in relation to the clock on each floor. Doors stay ajar after you pass through them during a visit. In the school, find a way around the jammed gym doors to reach the Snow Ball. |
| 03 · Piggy Back | Move with Left/Right, jump with A and tap or hold B to fire. Crouch under a leaping Demodog with Down, then turn to shoot. A braced Demogorgon can deflect a head-on shot. Get above or behind it, or catch it skidding. Each waffle takes three hits. A pickup restores up to three points. At the Snow Ball, run under Vecna’s leap, jump his low vine, leave the lane under a falling vine and duck his long punch. Stay clear of his landing and his body. Face him and fire when he kneels after each attack, including each falling vine. Listen for two rising notes. A push reaches across the gym. It can also land while he stands idle, but breaks into sparks while he winds up, attacks or leaps. After losing to Vecna, A retries the ballroom at full health on Easy and Medium. Hard restarts the school. Leaving the track keeps your usual checkpoints. |
| 04 · First Run | Right runs. Release to coast or use Left to brake. Tap A to drop onto a short step, hold A to cross a long gap. Aim for where a moving rock will be when you land. Ride it forward before jumping off. Twin points mark a lift. Jump high from it to reach a roof. Spring off orange slabs as soon as they crack. Run to build your lead when you hear the storm. At the light, press A to walk in and A again to advance. |
| 05 · Vecna’s Mind | Up talks to Holly, opens the drawer or raises the telescope. At the clock, find three different signs in order. Left/Right chooses a wheel, Up/Down turns it and A tests your guess. Compare the last three rows. Each sign counts once. Select explains the counts and gives a hint. At the telescope, aim with Left/Right, zoom with Up/Down and turn the cap with A. When the rings brighten together, hold still. Press A after confirmation and again after Holly speaks. A also skips the cave close-up. B leaves the clock or lowers the telescope while aiming. In the cave, walk into a rock to push. B undoes a push, holding Select resets the board and Start backs out. Use Down to climb through the open shaft. |
| 06 · Final Run | The same controls carry you through a faster storm. Ease off over short landings and watch the next rock while riding the current one. The orange ledges break faster. At the light, Max stops beside Lucas. Press A once per line. |

## Building and testing

Start in a fresh checkout or extract the **Editable source** ZIP above. The Christmas build used GBDK-2020 4.5.0 with SDCC 4.5.1 #15267, Python 3.13.12, PyBoy 2.7.0, Pillow 12.3.0 and NumPy 2.5.5. The film packer needs the `png2hicolorgb` tool in `gbdk/bin`.

If you have the ModRetro toolchain in its default location on macOS, go straight to the build step. Otherwise, create the following layout outside the source directory. Substitute the location of your unpacked [GBDK-2020 4.5.0](https://github.com/gbdk-2020/gbdk-2020/releases/tag/4.5.0) distribution.

```sh
export MODRETRO_TOOLCHAIN="$HOME/gbc-tools"
mkdir -p "$MODRETRO_TOOLCHAIN"
ln -s /path/to/gbdk "$MODRETRO_TOOLCHAIN/gbdk"
python3.13 -m venv "$MODRETRO_TOOLCHAIN/pyboy-venv"
"$MODRETRO_TOOLCHAIN/pyboy-venv/bin/python" -m pip install pyboy==2.7.0 Pillow==12.3.0 numpy==2.5.5
```

Build from the repository root. The headless exporter reads the editable Aseprite masters without a desktop session. To use the Aseprite application instead, set `ASEPRITE` to its executable path.

```sh
ASEPRITE=headless ./build.sh
printf '%s  %s\n' fb39b5e4fd9f8a90d0caeba9f6e48d1d9b8bce445f8a8049503f9e113eb6a37b 'build/Mad Max.gbc' | shasum -a 256 -c -
cmp 'build/Mad Max.gbc' build/web/mad-max/mad-max.gbc
```

For a local preview with the ModRetro plugin, pass the exact ROM path to `node preview.mjs`. The player snapshots the cartridge and prints its SHA-256.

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

The full-course replay follows a fresh save through all six tracks, checks both credit cards and verifies a cold restart. It defaults to Hard on Side A. Add `--mode medium --slot 2` or `--mode easy` to check the other settings. The `--films` check also compares every LCD refresh of each film with its encoded RGB555 artwork while sound emulation runs. The earlier V1 scripts and material in the review folder document earlier releases.

The focused LCD timing check uses SameBoy’s CGB core. With `SAMEBOY` pointing at a SameBoy 1.0.5 source tree built with `make lib` and `CGB_BOOT_ROM` pointing at its CGB boot ROM, run the following commands. The check enters the school cutscene with gameplay sprites still in hardware memory and counts palette writes during pixel drawing.

```sh
cc -O2 -I"$SAMEBOY/Core" tools/films/check_lcd.c "$SAMEBOY/build/lib/libsameboy.a" -lm -o build/check-film-lcd
build/check-film-lcd 'build/Mad Max.gbc' 'build/Mad Max.noi' "$CGB_BOOT_ROM"
```

## Editable sources

`src/game.c` routes the campaign. During the ride and the two runs, the VBlank handler samples held buttons and retains new presses until the next update. `src/skate.c` handles the board. `src/first_run.c` handles both runs. `src/motion_video.c` streams hidden tiles and `src/storm_video.c` commits the prepared storm map. See [Movement and video](MOVEMENT.md) for the timing and memory constraints.

The two-slot journal in `src/mind_save.c` alternates checksummed records per player in 8 KiB SRAM. `src/opening.c` owns the cassette screens. Max's approved [50-pose sheet](art/Max-FINAL-All-Poses.ase) is the playable character master. The editable opening plates are in `art/`, Track 02 in `art/mind/`, Eleven and the gym in `art/piggy/`, Vecna's rooms in `art/vecna/`, and the bedside/tape materials in `art/tape/`. The two storm courses share `src/first_run.c`; their geometry and skyline source are in art/storm_courses.py. The extended skate master is art/After School.aseprite. The Creel House and school layout lives in art/maze_map.py. The matching scenery is in art/Creel House and school.aseprite. Track 05’s walking scenery is in art/vecna/journey/, and its full-screen puzzle art is in art/holly_boards.py. The shaft uses the editable Shaft floor and Shaft pieces cels in that journey folder. The latter holds the rock, three standing and three pushing views of Max, two dust cels and the impact. Edit each complete pose as one image. The packer splits out the face and clothing details into one extra sprite per eight-pixel row. The packer and solver share `art/shaft_layout.py`.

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


The six track endings and the school arrival use [the V3 film masters](art/films/v3/README.md). Each film has a full-color 160 × 144 exposure sheet, an editable timed GIF and a list of poses selected for the cartridge. All seven films share identical tiles and scanline palettes across scenes so the complete game fits a 4 MiB cartridge. The player clears gameplay sprites, loads the first line’s palettes during vertical blanking and streams the remaining colors between scanlines. Short tile transfers use horizontal blanking to prepare the hidden video page. The remaining transfers finish in vertical blanking before the page is shown on its authored frame. Earlier film artwork remains in `art/films/`.

### The cassette and score

The title, reels, liner and credits use the saved `Campaign.aseprite`, `Reels.aseprite`, `Tape Liner.aseprite` and `End of Tape.aseprite` in `art/`. The dedication uses its own `Dedication.aseprite`. The original drawing recipes are `art/transport.lua` and `art/credits.lua`. Running a recipe overwrites editable work. In particular, the transport recipe expects the **original** opening artwork before the new layers were added. Use the current Aseprite files for regular edits.

- `tools/track_card.py` packs the title, slots and track pages. `src/track_card.c` changes selection and spindle positions on a hidden map, then switches maps at VBlank. Keep the six reel frames the same size.
- `tools/field_cards.py` builds the entrance cards and the dialogue, hint, puzzle, pause and retry strips. The card packer checks the 48-tile limit. Track 03 packs the waffle meter, boss health and compact pause and retry controls separately in `tools/piggy_hud.py`. Live puzzle symbols remain separate. Film lettering lives in `tools/films/film_type.py`.
- `src/opening_audio.c` and `src/reunion.c` share a five-note signature. The [editable score](music/README.md) covers the ride, house, school, ridge and puzzles. `src/music.c` plays those parts on the four cartridge voices. `src/tape_audio.c` carries the bedside melody through the opening in the rock and into the final run. The two runs share a beat and have different answers at the light.
- `src/picture_audio.c` cues the illustrations in LCD refreshes. The tape scene takes its cue points from the Track 05 master via `src/tape.c`. When retiming a shot, check the sound against the new exposures. The film records register writes before playback. Verify the recording fits and the display stays in sync with sound enabled.

On a cleared side or in developer mode, Track 02 waits on the illustrated Snow Ball shot for a fresh A press. On first completion, that shot leads directly into the corridor. The replay check above verifies that the entire picture above the return strip stays unchanged.

## Open-source credits

- The film player adapts the CC0 GBDK-2020 high-color example. The build uses the SDK’s `png2hicolorgb` converter to prepare scanline palettes. [GBDK high-color example](https://github.com/gbdk-2020/gbdk-2020/tree/develop/gbdk-lib/examples/gb/hicolor) · [Converter credits](https://github.com/bbbbbr/png2hicolorgb)
- The earlier character studies in `art/portrait/` and `art/witnesses/` adapt artwork by The Pixel Nook. Both artist packs are licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). [GB Studio Character Pack](https://the-pixel-nook.itch.io/gb-studio-character-pack) · [Retro RPG character pack](https://the-pixel-nook.itch.io/retro-rpg-character-pack)
- The jump input buffer and grace period after stepping off a ledge adapt GBVM's platform controller to Max's fixed-point movement. The MIT notice is in `licenses/GBVM-MIT.txt`. [Upstream platform controller](https://github.com/chrismaltby/gbvm/blob/bd6f41cc5e05cbe6601dcc7f8e2db89bed527fe3/src/states/platform.c)
- The alternating records inside each save slot and the CRC-CCITT code adapt Moonwake's save writer. Max's save format stores progress, room and safe footing. The MIT notice is in `licenses/Moonwake-MIT.txt`. [Upstream save writer](https://github.com/sdiaoune/moonwake/blob/0f45f5c53b5d054cc27ccb7c6f022188a952ed8c/src/save.c)
- The local GB Studio/Binjgb player includes its notices in `web/`. The Walkman object recording, Listener encounters, cinema timing, clock replies, maps and score were written for this game.

## Making your own version

The game is source-available. My original contributions, including code, artwork, music and the manual, are available under [Elastic License 2.0](LICENSE) to the extent I control those rights. You can change or remove the personal dedications in your own version. Keep required notices intact and mark your changes.

See [permissions and credits](NOTICE.md) for the original artists, software licenses and limits on third-party material. No franchise rights or official endorsement are included.
