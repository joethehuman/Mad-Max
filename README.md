# Mad Max

A Game Boy Color cartridge for Emma. The illustrated dedication reads “Built for Emma by Dad.” It plays for about 2½ seconds. A or Start skips to the cassette title.

**New Game** starts Chapter 1 in an empty slot. **Continue** opens a slot and offers **Resume** or **Track List**. Use Up and Down to choose, A or Start to confirm, and B to go back. Selecting an occupied slot under New Game opens a separate erase prompt. Keep Save is the default. Erasing returns to the slot picker.

Chapter 1 saves after each obstacle. At the end, Start or A enters Chapter 2 and B opens the track list. Chapter 2 saves room entries, discoveries and safe footing. Finishing it saves completion and opens the end-of-side card after the cutscene. A cleared track can be replayed from its beginning while the campaign checkpoint stays available in Continue. Track 04 becomes available when Chapter 2 clears in this checkout. The First Run clear opens Track 05, and the Chapter 5 shaft scene enters Track 06 directly.

## Handheld controls

| Handheld | Browser | Action |
| --- | --- | --- |
| Left / Right | ← / → | Walk. On the board, Right pushes and Left brakes. Release to coast. |
| Up | ↑ | Inspect, enter, operate a fixture, or knock. Hold to keep operating a fixture. |
| Down | ↓ | Creep under the gym benches or tuck on the board. |
| A | Z | Jump or ollie. Hold for height. Confirm a radio frequency or close a note. |
| B | X | Start a recording. Operate a nearby object with Up, then press B again to loop its action. Press B during playback to replace the loop. |
| Start | Enter | Pause or resume either chapter. On the pause screen, B returns to the title with the last ride checkpoint or current safe footing saved. |

On the ride, tap A for a short grate and hold A to carry across a wide drain or roots. Hold Down until the board is past the low line. At striped cable covers, brake to roll over or ollie the whole cover at speed for a short boost. A after a fall gives a rolling retry at that obstacle. Continue matches a save from the original route to the corresponding stretch of the new one.

In Chapter 2 the tape holds about three seconds and starts looping automatically when full. Its recording belongs to the room. Room entries and lasting discoveries save automatically. Continue restores Max's last safe footing and her discoveries. A standing receiver in the gym and a projection booth at the Hawk can be investigated in either order. Each supplies something Max needs at the crossing. The gym has an optional route to the roof, and someone left a tape on the lower floor of the cinema.

## Final Run review

Build the Chapter 6 review cartridge with `CHAPTER_SIX_REVIEW=1 ASEPRITE=headless ./build.sh`. Open `build/Mad Max - Final Run Review.gbc` in the handheld preview. **New Game → Slot 1** starts on Chapter 5’s ladder. Hold **Down** to descend, walk right with **Right**, and press **A** at the boulders. Chapter 5’s closing scene carries the same cassette phrase into the storm.

Max runs automatically. Hold **A** for distance, hold **Down** or **B** to tuck, and use **Up** or **Down** to choose a lane before the fork. **Left** brakes. **Start** pauses. The tighter ridge jump gains ground and the longer covered line has three low sweeps. Watch the lower approach when the fork returns. After the fall animation, tap **A** for a quick retry or let the route retry on its own.

`final_run_play_from_tape()` continues the live cassette score after `tape_handoff()`. A Track 06 replay starts its own score. The chase writes the chapter clear as Max reaches Lucas and returns `FINAL_RUN_REUNION` after the clear beat with the opening still staged. The current review endpoint is the completion card. The hospital reunion film will use this handoff.

Run `tools/final_run_play.py` with the installed PyBoy Python, the exact ROM path, and `--out build/final-replay`. Its input replays start on the ladder, play both branches of the storm chase, check the reunion handoff and battery clear, and capture the framebuffer. The linker symbols must come from the same build.

## Project and art

The playable cartridge is in `build/Mad Max - Chapters 1 and 2.gbc`. The menu lives in `src/opening.c` and the battery journal in `src/mind_save.c`. Each player has two alternating, checksummed records in the 8 KiB SRAM bank. Legacy Chapter 2 records remain at their original offsets and are recognized as Slot 1. The other slot starts empty. Chapter 2 logic, room rendering, sound and saves are in `src/mind*.c`. The two chapters share the VBlank pose renderer in `src/game.c`. Chapter 2 stages the Listener and projected figures with the same OAM commit. The Listener uses two transparent objects per scanline, shares Max’s native hardware palettes and turns toward sounds. Room fixtures preload their patterns and swap tile IDs and palette attributes together at VBlank. The packer checks the transfer budget for each 22-column camera window.

The eleven rooms, the Listener and the campaign cassette are editable Aseprite files. Lua scripts provide the drawing recipes. Scenery layers, movable fixtures and their alternate cels live in `art/mind/`. The opening masters are `art/Dedication.aseprite`, `art/Campaign.aseprite` and `art/Tape Liner.aseprite`. Their drawing recipe is `art/opening.lua`. Python exports and encodes the art into tile columns and CGB palettes. The approved Max sheet, anchors and 50-pose map come from the supplied art. Max's reversed poses use the hardware flip.

Chapter 1's Hawkins route is in `art/Hawkins.aseprite`. The closing scene in `art/The Fourth Chime.aseprite` keeps Max’s editable layers separate from the cemetery and its foreground. She rises 22 pixels and holds at the height shown in Joe's **Mad Max – Levitation Study** cartridge for two seconds. The tile encoder carries the original inks through the rise by drawing colors that exceed an 8 × 8 background tile’s palette with transparent sprite tiles. The three kids look up as Max rises, and Lucas reaches toward her with his left hand. The chapter replay checks every displayed frame and compares the held scene with the approved reaction artwork. The wake painting is in `art/Side B.aseprite`.

Run `./build.sh` from this directory on this Mac. It exports the saved Aseprite art and compiles the ROM and web copy with the installed ModRetro GBDK toolchain. For a headless Mac session, `ASEPRITE=headless ./build.sh` exports the current RGBA masters from their editable cels and uses the same ModRetro compiler. To change the art, edit the Aseprite files and rebuild. To regenerate rooms from their drawing recipe, run the Aseprite CLI with `-b --script-param root="$PWD" --script art/mind/rooms.lua`. Regeneration replaces the corresponding room paintings. The transparent five-cel Listener has its own recipe, `art/mind/listener.lua`, with the same Aseprite invocation.

Run `node preview.mjs` for a local ModRetro handheld preview. To play an exact review ROM, pass its path as the argument to `node preview.mjs`. The player takes a private copy of those bytes and reports their SHA-256. It can open an existing cartridge without compiling. Cartridge writes on hardware are a separate operation.

## Open-source credits

- The earlier character studies in `art/portrait/` and `art/witnesses/` adapt artwork by The Pixel Nook. Both artist packs are licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). [GB Studio Character Pack](https://the-pixel-nook.itch.io/gb-studio-character-pack) · [Retro RPG character pack](https://the-pixel-nook.itch.io/retro-rpg-character-pack)
- The jump input buffer and grace period after stepping off a ledge adapt GBVM's platform controller to Max's fixed-point movement. The MIT notice is in `licenses/GBVM-MIT.txt`. [Upstream platform controller](https://github.com/chrismaltby/gbvm/blob/bd6f41cc5e05cbe6601dcc7f8e2db89bed527fe3/src/states/platform.c)
- The alternating records inside each save slot and the CRC-CCITT code adapt Moonwake's save writer. Max's save format stores progress, room and safe footing. The MIT notice is in `licenses/Moonwake-MIT.txt`. [Upstream save writer](https://github.com/sdiaoune/moonwake/blob/0f45f5c53b5d054cc27ccb7c6f022188a952ed8c/src/save.c)
- The local GB Studio/Binjgb player includes its notices in `web/`. The Walkman object recording, Listener encounters, cinema timing, clock replies, maps and score were written for this game.

## Emulator evidence

The earlier prototype captures live in `review/`. Fresh runs write their ROM-hashed reports, contact sheets and video to `build/replays/`. `Opening.mp4` records the dedication, title, slot choice and push-off from the actual emulator framebuffer.

With the ModRetro toolchain's PyBoy Python, run `tools/openingplay.py` for both dedication skip buttons, the timeout, two independent slots, legacy saves, an interrupted write and replay without progress loss. Run `tools/mindplay.py campaign` for the gym-first route and `tools/mindplay.py reverse` for cinema first. Both routes start at cold boot and skate through Chapter 1. The inputs exercise the recorder, a failed encounter, retry, pause/resume, cold battery resume, the original knock and its counterfeit, and both escapes. The checks compare Max's live object tiles, positions and LCD pixels against her atlas while scenery scrolls. In the gym and clock room, `tools/flightcheck.py` independently composites the native room painting, fixtures, transparent Listener cel and approved Max pixels. It compares the full 160-pixel width of the flight path with the LCD, including newly revealed scenery, Max crossing in front, and active pipe effects. The replays check for map writes running past VBlank, font corruption and changes to the chapter-ending illustration. `tools/play.py` verifies the Side A ride, film and handoff into the playable cemetery. The replays use temporary cartridge copies with private battery files.

These are controller replays with known solutions and deliberate misses. First-time discovery time and difficulty need a player session. Display contrast, speaker balance, input feel and battery retention on a physical Chromatic still need hardware play.
