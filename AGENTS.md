# Mad Max

## Project brief

Mad Max is a short Game Boy Color fan-story for Emma to play on her ModRetro Chromatic. Retell Max's Stranger Things arc through six distinct, polished chapters, not a shot-for-shot remake. Choose a few memorable screens and interactions over length. The emotional progression is ordinary afternoon, trapped, fight back, false escape, one last chance, reunion. Build one requested chapter or refinement at a time.

## Current baseline

The starting build is **Max's Mind · Refined**, the two-chapter cartridge. Start on cassette Side A for Chapter 1 and the handoff to Chapter 2, or on Side B to start at the cemetery. Side A teaches pushing, coasting, braking, ollies, and tucking through the ride. Side B uses the Walkman to record and loop short actions to work fixtures and distract the Listener. The gym and cinema can be explored in either order; their clues converge at the clock room. Preserve quick retries and the existing room, safe-footing, and discovery saves. Read README.md for controls and build details. On Joe's Desktop, the matching source is in the Mad Max - Max's Mind - Refined subfolder; older labs, earlier builds, and review passes are not the baseline.

## Chapters and cutscenes

1. **Mad Max:** Skate home from school through Hawkins. Keep it a believable normal afternoon before the turn. **Cutscene:** Vecna takes hold, Max rises, her friends visibly react, thunder and lightning break the scene, and Max wakes in the Upside Down.
2. **Max's Mind:** Solve a short chain of rooms where familiar places turn strange. Preserve the refined Walkman, Listener, and clue design. The story leads toward the Snow Ball. **Cutscene direction:** Vecna corners Max on the dance floor; Eleven arrives. Review the existing Side B ending before extending or replacing it.
3. **Piggy Back:** Play as Eleven in one punchy, readable close-range showdown with Vecna. **Cutscene:** Eleven buys Max an opening and tells her to run.
4. **First Run:** Run through Vecna's red storm toward the sound of “Running Up That Hill.” **Cutscene:** The apparent exit fails. Vecna still has her; don't make this look like the player missed an input.
5. **Vecna's Mind:** Solve a few puzzles that feel like Vecna's territory, not harder copies of Chapter 2. **Cutscene:** Lucas plays a tape for unconscious Max in the hospital. The music reaches her.
6. **Final Run:** A faster, more desperate return to the storm using moves the player already knows. Max escapes. **Cutscene:** Max wakes and holds Lucas in the hospital. Give the reunion room to breathe before ending.

## Art and movement

- MoonWake is the benchmark for deliberate lines and silhouettes; Shantae for expressive motion and readable poses. Judge the actual in-game frame at 160×144 and in motion, not just a zoomed still. Before review, clean stray pixels, uneven facial anatomy, accidental color spill, and heavy interior outlines.
- Use the approved player master at `art/Max-FINAL-All-Poses.ase` and its 50-pose map. Preserve Joe's teal jacket, yellow sleeve stripe, slate pants, and face work. Keep editable Aseprite masters. If using a reference, use a genuinely GBC-like underlay and refine the native pixels in the editor. Be clear about what was drawn in the editor, scripted, or generated. Don't replace approved art as a side effect of rebuilding.
- Aim for rich color across the game. Use a high-color technique where it earns its cost and passes timing tests; don't force it over a clean scrolling scene. Preserve whole-pose VBlank swaps and transparent Listener sprites; respect OAM and palette limits. Check foot anchors and camera motion before calling a build polished.

## Build, verify, and hand off

- Use the ModRetro Chromatic authoring, pixel-art, and debugging skills if available. Run `./build.sh` from the active source tree (Aseprite, ModRetro GBDK and its PyBoy environment). Use `node preview.mjs` for the local preview of the same ROM. Art Lua recipes can overwrite editable paintings; run them only when deliberately re-authoring.
- Replay the exact ROM: `tools/play.py` for Side A and the transition, and `tools/mindplay.py campaign` and `tools/mindplay.py reverse` with the toolchain Python for both Side B routes. Use `tools/flightcheck.py` through the Side B replay when touching the Listener or room effects. Check missed obstacles, quick retries, pause/resume, save/continue, fast animation during scrolling, and both endings. Check frames for missing tiles, mixed poses, palette glitches, bad anchors, and camera snaps. Never call an emulator replay a physical test.
- Give Joe the playable preview, ROM, editable source location, a short capture, controls, and what's actually verified. Preserve old versions and personal saves. Don't flash a cartridge or overwrite a save unless asked. Keep the fan game private, retain upstream notices, and don't publish third-party art, IP, or music without clearance.
