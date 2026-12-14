# RC2-A presentation and integration

This branch starts at RC1 `2e052b7`. It keeps the two tape slots, the save layout, the cassette menus, dedication and music. Use the combined cartridge for the final hardware pass.

## Player flow

Each chapter opens on its actual starting view after any lead-in film. A fresh A or Start begins play. B goes to Track List, or to the title from the developer selector. The title and instructions clear together. A checkpoint inside a level and an immediate retry skip the introduction. Completed-track replay still returns to Track List. The Chapter 1 completion illustration and the Snow Ball return prompt are replay exits only.

The ride and maze backgrounds reach the bottom edge when the window closes. Maze entries within 24 pixels of a walkable end face the interior. Other entries retain the incoming facing. This rule uses only the landing and the room bounds. Door targets, hinges and collision spans remain unchanged.

## Shared rendering

- `tools/field_cards.py` builds the six cards with the existing lettering. Regenerate the card IDs and plates together. Do not carry over generated files, removed tutorial IDs or chapter labels embedded in film edits.
- `src/field_text.c` stages the title at map cell (1, 1) and controls at window line 120. Background bank 1 tiles 208–255 and palette 7 are shared with the existing strips. Tile 208 stays blank. The idle map queue holds at most 42 covered cells until their tile IDs and attributes are restored in one VBlank.
- Call `intro_stage(track)` on the loaded, stationary entrance at scroll zero before revealing it. Render the initial actors, then call `intro_wait()` before enabling movement or timers. Leave the idle queue alone during this hold. Consume the confirming press before reading gameplay edges. A zero return means exit. `src/campaign_flow.c` handles the menu destination.

## RC2-B coordination

Keep the first-hall `pig_intro()` call after the school arrival. Its first draw uses `tape_font_colors` for palette 7. The title number, slashes and PLAY share the gold ink used by the other chapter cards. On release it restores the actual room’s palette 7, so the health artwork can use its own inks. Leave the card indices alone when integrating the waffle HUD.

In `pig_draw()`, suppress both `window_text()` and the post-commit window move while `intro_active` is set. Keep `pig_dirty` on release and on each new room. RC2-B owns the health layout, combat and related checks. Keep `pig_end_wall()` darkening the complete field before unregistering the gym palette split. Check the title color with `tools/chapter_intro_play.py` and the health assertions with `tools/full_course_campaign.py`.

## RC2-C coordination

- `src/first_run.c` stages each storm entrance after the first render and restores palette 7 on release. Preserve the retry, saved-ledge and pending-film bypasses. Keep the outgoing window and world together until the film takes over. If the Lucas encounter changes the last line or its trigger, adapt `enter_opening()` in the campaign replay to match.
- `src/vecna.c` defers the first shelter hint until the title clears. Leave Holly’s current hint and puzzle state in charge after that. Changes to the controller routes belong in `tools/storm_course_play.py` and `tools/holly_journey_play.py`.
- If a control changes, update the corresponding instruction in `tools/field_cards.py`. Keep the single fresh-press gate at each entrance.

RC2-C at `e72e113` also touches `README.md`, `src/first_run.c`, `tools/field_cards.py`, `tools/full_course_campaign.py` and `tools/storm_course_play.py`. Keep its new board cards between `SAY_BLUR` and `SAY_CAVE`, the new movement driver and the Lucas stop. In the replay, Chapter 4 still advances twenty steps and Chapter 6 stays beside Lucas. Both tracks need the fresh entrance press before the driver starts.

## Checks after integration

Build with `./build.sh` and use the same ROM and linker symbols for the following checks.

```sh
python tools/full_course_campaign.py 'build/Mad Max.gbc' build/integrated --films
python tools/chapter_intro_play.py 'build/Mad Max.gbc'
python tools/maze_play.py 'build/Mad Max.gbc' --detours --cold
python tools/maze_play.py 'build/Mad Max.gbc' --replay
python tools/check_gameplay_vram.py 'build/Mad Max.gbc' build/rooms --detours
```

The campaign check exercises initial views and confirms both credits and a cold restart. The entrance check uses disposable replay tapes. Recheck the merged palette timing, instruction legibility and physical controls on a Chromatic before release.
