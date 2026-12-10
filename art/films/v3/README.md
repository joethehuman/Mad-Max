# Cutscene masters

All seven performances come from Joe’s silent 1280 × 1152 reference, `cutscenes_v3_smooth (3).mp4`, SHA-256 `2a6faa4da3db075bd36da71ed9352bc0637097341a825e7813e228cf6d07b5ce`. The source supplies eight image pixels along each axis of one display pixel. The reel plays the chapter endings in order, with `school-arrival` between Chapter 2 and Chapter 3.

Each folder contains the following files.

- `rgb.png` holds the full-color artwork, eight 160 × 144 cels across, read left to right and then down. It is the color source for the cartridge.
- `motion.gif` gives the chronological exposure durations in milliseconds. Its indexed colors make it convenient to review and retime the performance.
- `edit.json` records the shot or action cues and their positions in the supplied video.
- `native.json` selects zero-based artwork indices and durations in LCD refreshes. Its caption ranges use inclusive indices into that selection. The cassette has additional score cues. The opening portrait and reunion have eye landmarks to fit the limited colors around the eyelids and cheeks.
- In scenes with a `palette.json`, each pair gives a half-open range of source cel indices. The encoder keeps stationary pixels at a consistent displayed color while fitting the moving actors.

The film player can upload a fresh full-screen image in four LCD refreshes. Longer holds leave cartridge room for additional poses during movement. The gallery video uses one-second fades between films. In the game, the chapters are separated by play, the dialogue waits for A, and the reunion fades into the ending.
