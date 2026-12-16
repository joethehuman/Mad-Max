# Cutscene masters

All seven performances come from Joe’s silent 1280 × 1152 reference, `cutscenes_v3_smooth (3).mp4`, SHA-256 `2a6faa4da3db075bd36da71ed9352bc0637097341a825e7813e228cf6d07b5ce`. The source supplies eight image pixels along each axis of one display pixel. The reel plays the chapter endings in order, with `school-arrival` between Chapter 2 and Chapter 3.

Each folder contains the following files.

- `rgb.png` holds the full-color artwork, eight 160 × 144 cels across, read left to right and then down. It is the color source for the cartridge.
- `motion.gif` gives the chronological exposure durations in milliseconds. Its indexed colors make it convenient to review and retime the performance.
- `edit.json` records the shot or action cues and their positions in the supplied video.
- `native.json` selects zero-based artwork indices and durations in LCD refreshes. Its caption ranges use inclusive indices into that selection. The cassette has additional score cues. The opening portrait, school doorway and reunion use eye landmarks to fit the limited colors around the eyelids and cheeks.
- In scenes with a `palette.json`, each pair gives a half-open range of source cel indices. For `source_cels`, the encoder keeps stationary pixels at a consistent displayed color while fitting the moving actors. For `moving_cels`, it compares adjacent drawings and favors a matching ink only where the original pixel is unchanged. This keeps Vecna’s gradual appearance and the storm lighting intact.

The film player can upload a fresh full-screen image in four LCD refreshes. Longer holds leave cartridge room for additional poses during movement. The gallery video uses one-second fades between films. In the game, the chapters are separated by play, the dialogue waits for A, and the reunion fades into the ending.

## Finishing layers and lettering

Each `finish.aseprite` has one frame per **original** cel. For master cel 118, edit frame 119 in Aseprite, even if the cartridge uses a different selection. The hidden original layer supplies a comparison on retouched frames. Turn it on to work against the original, then hide it when saving. Keep visible layers in normal RGBA at full opacity. The packer composites them onto the unchanged RGB atlas before it adds lettering and fits hardware palettes.

`native.json` uses two timing conventions. Interactive `captions` use inclusive **exposure** indices. A fresh A press while the text is visible acknowledges the page. Without one, the final drawing holds. Automatic `intertitles` use half-open **master cel** ranges in `start` and `end`. Voice labels never consume input. Chapter headings now belong to the playable entrances, including the first school hallway. The eight drawings of the Snow Ball doors in that cut replace the turn in the older master. The two views of the hospital cassette use the same label as the dedication.

The first film’s finishing layers anchor Max’s hands. Lucas’s reach uses the original drawings with small corrections at the wrist and fingers. Keep the 71 refreshes from master cel 67 through the cut to 84. Cels 72, 78 and 80 fill out the upward movement. Cel 81 holds at full extension instead of dipping back to 83. The bedside palette pass keeps green jacket inks off warm skin tones in the Chapter 5 cassette shot and Chapter 6 reunion before generating the final fade.

Edit `Eleven • natural crop and expression` in the school arrival and Chapter 3 finishing masters. Keep the short hair full over the temples, with the ears visible and the light broken up along the crown. The doorway portraits on master cels 0–45 use the expressions in `../03-school/arrival/key-01.png` through `key-03.png` and the third drawing of `transition-02.gif`, fitted to the current blink, speech and turn. Keep the leftmost 15 pixels clear of the portrait so she enters from behind the door. The Snow Ball insert and the walk retain their existing drawings.

Keep the base portraits and animated eye and speech layers intact. Toggle `Eleven • expression details` in the doorway or `Eleven • expression and neckline` in the gym to compare the small facial corrections with the original drawings. Check the ear and cheek through gym cels 25 and 31 and the shadow under the jaw through 54 and 56.

The doorway details use `native_ink` to select from colors already on screen. The gym fits the face and neck with the rest of the picture. Keep `Eleven • edge against the ponytail` above the corrections so its four `native_ink` pixels blend into Max’s red hair as she runs behind Eleven.

The doorway uses `eyes_xy` to keep the eyelids and pupils distinct, with one left and right eye position per exposure. The encoder keeps the hallway colors steady as she turns. The Snow Ball doors and the walk use the standard conversion, marked `null` in the landmark list. Keep the insert, atlases and exposure timing intact.

The seven timelines supply 508 campaign exposures including the 22 fade levels on the reunion. The packer adds one extra view for Track 02 replays. It replaces only the last two rows of the final drawing with the return control. It has no duration in the continuous campaign. For the bedside and cave cut, keep the press at field 266 and the first transfer back to the cave at 336 if the score is unchanged. The heel lift at master cel 250 shares the old pivot exposure with 244.

The Lua files one directory up are the original drawing recipes. A normal build reads the saved Aseprite layers. To regenerate a single master intentionally, run the following from the repository root after `tools/prepare.py` has written the font. This replaces that scene's finishing file, including any subsequent manual changes.

```sh
aseprite -b --script-param root="$PWD" --script-param scene=school-arrival \
  --script-param count=98 --script art/films/finish.lua
```

Use the frame count from that scene's `motion.gif`. The SHA-256 cel cache lives under `build/films/cels`. Its inputs are the composed RGB pixels, eye landmarks, conversion options, encoding code and converter binary. Shot-wide palette locks are applied after cel conversion. Removing `build/films` forces the entire conversion again.
