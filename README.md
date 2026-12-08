# Mad Max

A six-chapter *Stranger Things* fan game for Game Boy Color and ModRetro Chromatic, built for Emma. The cartridge opens with an illustrated 2½-second dedication. Press A or Start to skip it.

**Play:** open the supplied review cartridge in a Game Boy Color emulator. From a source checkout, build it and run `node preview.mjs` to play in the local ModRetro browser player. The player snapshots the exact cartridge and prints its SHA-256. To open a specific build, pass its path to the same command. No cartridge write is needed.

## The cassette

- **New Game:** choose one of two independent battery-backed tape slots. Replacing a tape requires a separate confirmation; *Keep Save* is the default.
- **Continue:** choose a tape to resume or replay a chapter. Progress is saved at chapter-specific checkpoints. Piggy Back saves Eleven’s safe doorway, health and finished encounters; resuming near the Snow Ball returns to the gym door, not a live boss attack. A cleared track can be replayed without changing the furthest checkpoint.
- **Track List:** all six titles are visible from the start. Chapter 1 is open on a blank tape. Each clear unlocks the next track. After Chapter 6, replay the whole tape in any order.
- **Developer mode:** on the title, press **Start + Select** together (browser: **Enter + Shift**), then choose any track. This uses a temporary third slot held only in working memory. Checkpoints and clears cannot write either player's battery save.

## Chapters and controls

Browser controls: arrows = D-pad; **Z** = A; **X** = B; **Enter** = Start; **Shift** = Select. In menus, Up/Down choose, A confirms and B goes back.

| Track | How to play |
|---|---|
| 01 · Mad Max | Right pushes the board, release to coast, Left brakes, A ollies, Down tucks. Brake or ollie the striped cables. Following the possession scene, A or Start enters Chapter 2. |
| 02 · Max’s Mind | Move with Left/Right; use Up at objects, Down to creep, A to jump. B records a short action and B plays it back in a loop. Look and listen for what the Listener follows. The gym and cinema can be investigated in either order. |
| 03 · Piggy Back | Eleven starts **outside** the ballroom. Fight through the school to the gym. A jumps. Tap B for a psychic shove, or hold B to catch an incoming object and release to throw it. Read each boss tell; attack during an opening. |
| 04 · First Run | Max runs automatically. A jumps; hold for more height. Down or B ducks. Left slows the run but costs distance from the pursuing storm. Pick a path at a fork. An apparent escape leads to the cave, not a failure screen. |
| 05 · Vecna’s Mind | Explore the cave and match views of Vecna’s memories. Use A/Up to inspect, D-pad to adjust a view, B to step back or ask Holly for help when alongside her. On the ladder, Up/Down climb. |
| 06 · Final Run | The same stride, jump, duck and route grammar as First Run, now with harder combinations and a final leap. A real clear reaches Lucas in the hospital, then credits. |

## Building and testing

Run `./build.sh` with the local ModRetro GBDK, PyBoy and Aseprite tools installed. `ASEPRITE=headless ./build.sh` uses the project's cel exporter for a noninteractive Mac session. Both paths rebuild editable masters, pack native art and link the same `build/Mad Max.gbc`; the offline browser export is in `build/web/mad-max/`. Serve that directory over HTTP. The linker checks the exact generated C file set in `tools/generated-c.list` before writing a ROM, then rejects an invalid header/checksum, overflowing ROM banks and insufficient stack headroom. If stray files are reported, keep your saves, move just `build/gen` aside and rerun `./build.sh`. When generator inputs intentionally add or remove a translation unit, review and update the manifest from a clean build.

To verify an exact build, use the ModRetro PyBoy interpreter. The adjacent matching linker `.noi` and matching `build/gen/` graphics are required. Use separate evidence directories. Tests use private battery files; they do not edit your games or cartridges.

```sh
python tools/gameplay-replay.py . 'build/Mad Max.gbc' /tmp/max-campaign
python tools/gameplay-replay.py . 'build/Mad Max.gbc' /tmp/max-alternate --alternate-routes
python tools/gameplay-replay.py . 'build/Mad Max.gbc' /tmp/max-developer --dev-only --expect-title-track-list --last-gap-probe
python tools/battery-check.py 'build/Mad Max.gbc'
python tools/piggy-save-check.py 'build/Mad Max.gbc'
node tools/web-shell-test.cjs 'build/Mad Max.gbc'
node tools/gameplay-wasm-smoke.cjs . 'build/Mad Max.gbc'
node tools/chime-browser.cjs 'build/Mad Max.gbc'
python tools/tapeplay.py  # synthetic late-game battery; checks tape and storm seam
python tools/reunionplay.py  # synthetic late-game battery; checks hospital and credits
```

The full controller replay is the campaign acceptance test. Individual chapter scripts and checked-in material in `review/` originated with the isolated chapter prototypes; their seeded menus and end cards are not the V1 campaign contract. Timing, controls, contrast and speaker balance on physical Chromatic hardware still need a human playtest.

## Editable sources

`src/game.c` routes the campaign. The two-slot journal in `src/mind_save.c` alternates checksummed records per player in 8 KiB SRAM. `src/opening.c` owns the cassette screens. Max's approved [50-pose sheet](art/Max-FINAL-All-Poses.ase) is the playable character master. The editable opening plates are in `art/`, Chapter 2 in `art/mind/`, Eleven and the gym in `art/piggy/`, Vecna's rooms in `art/vecna/`, and the bedside/tape materials in `art/tape/`. The two storm courses share `src/first_run.c`; their scenery and hazard layouts are in `art/first_run.py` and `art/final_run.py`. Use Aseprite to edit saved art; avoid blindly regenerating hand-edited masters from old recipes.

The cemetery uses LCD-timed palette changes and sprite accents. Other scenes use the technique appropriate to their own art (including standard tile palettes); not every still or gameplay element uses scanline high color.

## Open-source credits

- The earlier character studies in `art/portrait/` and `art/witnesses/` adapt artwork by The Pixel Nook. Both artist packs are licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). [GB Studio Character Pack](https://the-pixel-nook.itch.io/gb-studio-character-pack) · [Retro RPG character pack](https://the-pixel-nook.itch.io/retro-rpg-character-pack)
- The jump input buffer and grace period after stepping off a ledge adapt GBVM's platform controller to Max's fixed-point movement. The MIT notice is in `licenses/GBVM-MIT.txt`. [Upstream platform controller](https://github.com/chrismaltby/gbvm/blob/bd6f41cc5e05cbe6601dcc7f8e2db89bed527fe3/src/states/platform.c)
- The alternating records inside each save slot and the CRC-CCITT code adapt Moonwake's save writer. Max's save format stores progress, room and safe footing. The MIT notice is in `licenses/Moonwake-MIT.txt`. [Upstream save writer](https://github.com/sdiaoune/moonwake/blob/0f45f5c53b5d054cc27ccb7c6f022188a952ed8c/src/save.c)
- The local GB Studio/Binjgb player includes its notices in `web/`. The Walkman object recording, Listener encounters, cinema timing, clock replies, maps and score were written for this game.
