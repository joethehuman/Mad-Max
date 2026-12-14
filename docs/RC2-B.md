# RC2-B · Piggy Back

This branch starts at RC1 `2e052b7`. It changes Chapter 3, its editable artwork and checks. The campaign, school layout, enemy roster, score and battery format stay intact.

## What changed

- RC1 darkened the display on each room load, which hid the window. The tutorial dirtied it in the hall. At later doors both the old and new strip IDs were empty, so the renderer never re-enabled the window. Eleven still had nine points. Each load now clears stale text state, reloads the HUD tiles and invalidates its layout. The renderer publishes the map before moving and enabling the window.
- The right side shows three waffles. One hit takes a third, and a pickup restores up to three points. A full meter leaves the pickup in place. Pausing and failing add one row above the meters.
- Left-side red segments show Vecna's nine points in three groups. At six and three he recoils and starts the next phase. The red arc guards his body. A blocked pulse splits with a high ping, as it does on a braced Demogorgon. After a missed attack Vecna kneels, a target contracts over his chest and two notes rise. Hits give a short burst, recoil and immediate meter loss. Easy still allows a counter even after an attack connects.
- On the ground, pressing into the guarded body or being caught under a landing costs one point. After a hit Eleven has 60 protected updates and room to move. Holding inward alone cannot trigger a second body hit. A close counter is safe. The first six leap updates allow a clean crossing, and grounded Eleven can run under the airborne body. A jump into him can still hurt.

## Shared presentation handoff

RC2-A `2aa0892` replaces the RC1 timed school tutorial with a stationary intro. These are the integration points for that change.

1. Keep A's arrival film, `intro_stage(3)`, first draw and `intro_wait()` in `src/piggy.c`. Consume the confirming edge and set `pig_dirty=1` on release. Keep B's unconditional invalidation inside `pig_load()` for every door and retry. Keep A's darkening before the ballroom palette split is unregistered in `pig_end_wall()`.
2. In `pig_draw()`, skip **both** the `window_text()` call and the post-commit window move/show while `intro_active` is set. For example, take `layout = pig_dirty && !intro_active` and call `window_text()` only outside the intro. Keep the HUD after the ballroom and vine map changes. The arena replaces the pending map batch when the second binding breaks.
3. Remove the RC1 `STRIP_SCHOOL` branch in `src/piggy_hud.c` when A retires that ID. Keep the ordinary and paused layouts in the other branch. Remove the school card spacing check and the `cards` import in `tools/piggy_hud.py` at the same time. Preserve `long_key` for pause and retry. In `chapter_card(3)`, use accent 2 and rule 1, as in the other chapters. The old heart palette reversal no longer applies.
4. Keep A's intro acknowledgement in the chapter replay and its `health_check` in the campaign replay. Test the two-row HUD at WY 128 there, including `driver.check_hud()`. Replace the timed tutorial check with a first-frame check after the intro. Pause and retry use WY 120. Check the saved doors and immediate retries without an extra intro. Keep the revised Chapter 3 controls in the README and A's entrance instructions.

Bank 0 reserves OBJ tiles 0–7 for effects, 196–223 for the room labels, 224–235 for the boss meter and 236–255 for stopped-play controls. Bank 1 reserves 192–207 for waffles and leaves the shared cards at 208–255. Palette 7 holds dark blue, brown, gold and cream. The red segments use palette 1 with the existing vine and punch inks. The HUD and cues share ROM bank 144. The editable masters live in `art/piggy/` as `Health and bindings.aseprite`, `Vecna meter.aseprite` and `Guard and impact.aseprite`.

## Focused replay

Run with the project toolchain and the matching ROM and symbols. The default replay uses Hard. Captures enable comparison of LCD pixels against the RGB555 master cels.

```sh
ASEPRITE=headless ./build.sh
python -B tools/piggy-course-check.py 'build/Mad Max.gbc' --easy --captures build/piggy-easy
python -B tools/piggy-course-check.py 'build/Mad Max.gbc' --medium --captures build/piggy-medium
python -B tools/piggy-course-check.py 'build/Mad Max.gbc' --captures build/piggy-hard
```

All three passed in emulation. The test uses disposable tapes. A ballroom retry stays in the fight on Easy and Medium. Cold Continue from there returns to the west wing on Easy, the classroom on Medium and the first hall on Hard. The release film and the save into Chapter 4 were checked on this branch. Recheck the entrance, release and HUD on the combined build. Native Chromatic display, controls, sound and battery retention remain hardware checks.
