# Mad Max · Max’s Mind · Refined

A two-chapter Game Boy Color cartridge for Emma. Press Start on **Side B** to begin in the cemetery. Up or Down selects **Side A** to ride home from school first. Start at the end of Side A takes Max into the second chapter.

## Playing Side B

| Handheld | Browser | Action |
| --- | --- | --- |
| Left / Right | ← / → | Walk. On the board, Right pushes and Left brakes. Release to coast. |
| Up | ↑ | Inspect, enter, operate a fixture, or knock. Hold to keep operating a fixture. |
| Down | ↓ | Creep under the gym benches or tuck on the board. |
| A | Z | Jump or ollie. Hold for height. Confirm a radio frequency or close a note. |
| B | X | Start a recording. Operate a nearby object with Up, then press B again to loop its action. Press B during playback to replace the loop. |
| Start | Enter | Pause or resume. On the pause screen, B saves and returns to the cassette title. |

The tape holds about three seconds and starts looping automatically when full. Its recording belongs to the room. Room entries and lasting discoveries save automatically. Continue restores Max's last safe footing and her discoveries. A standing receiver in the gym and a projection booth at the Hawk can be investigated in either order. Each supplies something Max needs at the crossing. The gym has an optional route to the roof, and someone left a tape on the lower floor of the cinema.

## Project and art

The playable cartridge is in `build/Mad Max - Chapters 1 and 2.gbc`. This standalone refinement keeps its ROM, web preview and save directory separate from the previous two-chapter build. Chapter 2 logic, room rendering, sound and saves are in `src/mind*.c`. The two chapters share the VBlank pose renderer in `src/game.c`. Chapter 2 stages the Listener and projected figures with the same OAM commit. The Listener uses two transparent objects per scanline, shares Max’s native hardware palettes and turns toward sounds. Room fixtures preload their patterns and swap tile IDs and palette attributes together at VBlank. The packer checks the transfer budget for each 22-column camera window.

The eleven rooms, the Listener and the campaign cassette are editable Aseprite files. The artwork was drawn by Lua scripts executed in the installed Aseprite application. Scenery layers, movable fixtures and their alternate cels live in `art/mind/`. The title is `art/Campaign.aseprite`. Python exports and encodes the art into tile columns and CGB palettes. The approved Max sheet, anchors and 50-pose map come from the supplied art. Max's reversed poses use the hardware flip.

Run `./build.sh` from this directory on this Mac. It exports the saved Aseprite art and compiles the ROM and web copy with the installed ModRetro GBDK toolchain. To change the art, edit the Aseprite files and rebuild. To regenerate rooms from their drawing recipe, run the Aseprite CLI with `-b --script-param root="$PWD" --script art/mind/rooms.lua`. Regeneration replaces the corresponding room paintings. The transparent five-cel Listener has its own recipe, `art/mind/listener.lua`, with the same Aseprite invocation.

Run `node preview.mjs` for a local ModRetro handheld preview. It compares the web ROM with the standalone cartridge before serving it. Cartridge writes on hardware are a separate operation.

## Open-source credits

- The jump input buffer and grace period after stepping off a ledge adapt GBVM's platform controller to Max's fixed-point movement. The MIT notice is in `licenses/GBVM-MIT.txt`. [Upstream platform controller](https://github.com/chrismaltby/gbvm/blob/bd6f41cc5e05cbe6601dcc7f8e2db89bed527fe3/src/states/platform.c)
- The alternating battery-save slots and CRC-CCITT code adapt Moonwake's save writer. Max's save format stores progress, room and safe footing. The MIT notice is in `licenses/Moonwake-MIT.txt`. [Upstream save writer](https://github.com/sdiaoune/moonwake/blob/0f45f5c53b5d054cc27ccb7c6f022188a952ed8c/src/save.c)
- The local GB Studio/Binjgb player includes its notices in `web/`. The Walkman object recording, Listener encounters, cinema timing, clock replies, maps and score were written for this game.

## Emulator evidence

The captures, contact sheets and ROM-hashed reports are in `review/`. `Maxs Mind.mp4` contains footage and audio from the final Side B cartridge, including the ending. `Listener comparison.mp4` shows the same controller sequence in the previous and refined cartridges, side by side at 3× integer scale.

With the ModRetro toolchain's PyBoy Python, run `tools/mindplay.py campaign` for the gym-first route and `tools/mindplay.py reverse` for cinema first. The inputs exercise the recorder, a failed encounter, retry, pause/resume, cold battery resume, the original knock and its counterfeit, and both escapes. The checks compare Max's live object tiles, positions and LCD pixels against her atlas while scenery scrolls. In the gym and clock room, `tools/flightcheck.py` independently composites the native room painting, fixtures, transparent Listener cel and approved Max pixels. It compares the full 160-pixel width of the flight path with the LCD, including newly revealed scenery, Max crossing in front, and active pipe effects. The replays check for map writes running past VBlank, font corruption and changes to the chapter-ending illustration. `tools/play.py` verifies the Side A ride, film and handoff into the playable cemetery. The replays use temporary cartridge copies with private battery files.

These are controller replays with known solutions and deliberate misses. First-time discovery time and difficulty need a player session. Display contrast, speaker balance, input feel and battery retention on a physical Chromatic still need hardware play.
