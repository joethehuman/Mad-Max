# Cutscene masters

All seven performances come from Joe’s silent 1280 × 1152 reference, `cutscenes_v3_smooth (3).mp4`, SHA-256 `2a6faa4da3db075bd36da71ed9352bc0637097341a825e7813e228cf6d07b5ce`. The source supplies eight image pixels along each axis of one display pixel. The reel plays the chapter endings in order, with `school-arrival` between Chapter 2 and Chapter 3.

Each folder contains the following files.

- `rgb.png` holds the full-color artwork, eight 160 × 144 cels across, read left to right and then down. It is the color source for the cartridge.
- `motion.gif` gives the chronological exposure durations in milliseconds. Its indexed colors make it convenient to review and retime the performance.
- `edit.json` records the shot or action cues and their positions in the supplied video.
- `native.json` selects zero-based artwork indices and durations in LCD refreshes. Its caption ranges use inclusive indices into that selection. The cassette has additional score cues. The opening portrait and reunion use eye landmarks to fit the limited colors around the eyelids and cheeks.
- In scenes with a `palette.json`, each pair gives a half-open range of source cel indices. For `source_cels`, the encoder keeps stationary pixels at a consistent displayed color while fitting the moving actors. For `moving_cels`, it compares adjacent drawings and favors a matching ink only where the original pixel is unchanged. This keeps Vecna’s gradual appearance and the storm lighting intact.

The film player can upload a fresh full-screen image in four LCD refreshes. Longer holds leave cartridge room for additional poses during movement. The gallery video uses one-second fades between films. In the game, the chapters are separated by play, the dialogue waits for A, and the reunion fades into the ending.

## Finishing layers and lettering

Each `finish.aseprite` has one frame per **original** cel. For master cel 118, edit frame 119 in Aseprite, even if the cartridge uses a different selection. The hidden original layer supplies a comparison on retouched frames. Turn it on to work against the original, then hide it when saving. Keep visible layers in normal RGBA at full opacity. The packer composites them onto the unchanged RGB atlas before it adds lettering and fits hardware palettes.

`native.json` uses two timing conventions. Interactive `captions` use inclusive **exposure** indices. A fresh A press while the text is visible acknowledges the page. Without one, the final drawing holds. Automatic `intertitles` use half-open **master cel** ranges in `start` and `end`. Voice labels never consume input. Chapter headings now belong to the playable entrances, including the first school hallway. The eight drawings of the Snow Ball doors in that cut replace the turn in the older master. The two views of the hospital cassette use the same label as the dedication.

The first film’s finishing layers anchor Max’s hands. Lucas’s reach uses the original drawings with small corrections at the wrist and fingers. Keep the 71 refreshes from master cel 67 through the cut to 84. Cels 72, 78 and 80 fill out the upward movement. Cel 81 holds at full extension instead of dipping back to 83. The bedside palette pass keeps green jacket inks off warm skin tones in the Chapter 5 cassette shot and Chapter 6 reunion before generating the final fade.

Keep Eleven’s original face from the long-hair masters in `1fb785b`. Both `finish.aseprite` files retain those drawings, including the animated gym eyes and speech. `Eleven • short hair` crops the silhouette and restores the hallway, neckline, gym lights and passing ponytail uncovered by the cut. Above it, `Eleven • bangs and sideburns` replaces the remaining strands across the forehead, in front of the ear and below the chin with skin, shadow or background. The rear view uses `Eleven • short hair from behind` on the walk.

`Eleven • brow and skin tones` tapers the right eyebrow in the hallway and blends the ear, cheek and neck shadows in both scenes. Hide it to see `0d64737`. Hide `Eleven • bangs and sideburns` as well to see `0c7f8ab`. Preserve the light facial pixels, eyes, nose, mouth and first 15 doorway columns. When Max runs past, keep Eleven’s ear and cheek colors steady from gym cel 54 through 217. Check cels 126, 129 and 132 against 54 because the characters share palette entries there.

The packer fits the base drawing first, then applies the top layers listed in `native_ink` from bottom to top. With `refit_ink` enabled, each pass can use free palette entries. It decodes the result and rejects any RGB555 change outside that pass’s opaque pixels. Keep the layers separate so touching up one strand cannot change the colors of the rest of the haircut. Compare the same master cel in both ROMs, particularly gym cels 25, 31, 54 and 56 and the hallway turn on 31 through 41.

The seven timelines supply 508 campaign exposures including the 22 fade levels on the reunion. The packer adds one extra view for Track 02 replays. It replaces only the last two rows of the final drawing with the return control. It has no duration in the continuous campaign. For the bedside and cave cut, keep the press at field 266 and the first transfer back to the cave at 336 if the score is unchanged. The heel lift at master cel 250 shares the old pivot exposure with 244.

The Lua files one directory up are the original drawing recipes. A normal build reads the saved Aseprite layers. To regenerate a single master intentionally, run the following from the repository root after `tools/prepare.py` has written the font. This replaces that scene's finishing file, including any subsequent manual changes.

```sh
aseprite -b --script-param root="$PWD" --script-param scene=school-arrival \
  --script-param count=98 --script art/films/finish.lua
```

Use the frame count from that scene's `motion.gif`. The SHA-256 cel cache lives under `build/films/cels`. Its inputs are the composed RGB pixels, eye landmarks, conversion options, encoding code and converter binary. Shot-wide palette locks are applied after cel conversion. Removing `build/films` forces the entire conversion again.
