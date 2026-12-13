# Storm course artwork

Edit the layered 1× Aseprite files here, then rebuild from the repository root.

* **Outbound skies** and **Return skies** are single, continuous 80-pixel-tall panoramas. Each reaches past the threshold by 24 columns to cover the moving camera and prefetch. Each course has two map pages. Its five musical districts are independent of the page boundary. A landmark appears once at its world position.
* **Empty opening** and **Ward opening** are 88×104 RGBA overlays, registered 16 pixels before the last landing. Their top 80 rows share the skyline. The last three rows sit over the void. Every opaque pixel in the assembled image must fit the native palettes.
* **Fracture faces** has twenty 8×32 sections, A through T. The joins and the sequence for each landing live in `JOINS` and `OUTCROPS` in `art/storm_courses.py`. Spaces separate stone formations. The top row is the contact line. **Drifting shards** cel 1 supplies the sideways carrier (expand columns 1, 2, 3, 2, 3, 4). The first three columns of cel 2 mirror to make the two deep points on the vertical lift. Cels 3–5 of **Storm surfaces** hold the fine, contact and open fracture stages.
* **Rolling thunderheads** is the chasing storm. Its 64×104 alpha silhouette defines contact. Preserve it in all twelve cels. Animate the 46 fully covered cells only. Fourteen partial cells slide over the skyline and seven trail over the void. The rolling body, sky and lightning palettes share inks 1–3. Keep those inks identical so the rim can cross the core of a bolt without changing uncovered sky pixels.

The two skies share one atlas in banks 184–190. Each map in banks 176–179 stores ten cells per column. Six columns of overlap precede the page break at column 512 so the storm can sample the previous skyline. Each cell stores a 10-bit tile number, 3-bit source bank and 3-bit palette. The cartridge check validates those addresses after linking. The renderer streams the next column into a hidden slot and masks the leading edge in work RAM before the usual VBlank transfers.

**Pursuit front** and **Descending storm** are earlier studies.

## Earlier runner art

These are 1×, editable RGBA Aseprite masters. The build maps the individual
palette colors to exact Game Boy Color indices; it never rescales these images.

* **True door Lucas** is the true Final Run door. Its locked base preserves
  the old painted frame. A separate registered room-repair layer replaces
  only the original figure; the pencil layer carries the offered hand,
  high-top curls and light band of his varsity jacket. Keep the false exit
  distinct. Do not change the door, bed rail or window to redraw the actor.
* **Debris pair** registers the old 8×8 left fragment against an editable
  right-hand facet. Only that second half compiles to the unused, already
  resident OBJ tile 87. Tile 73 must stay blank while the previous scene's
  last hardware OBJ list retires. The two render references select that same
  chip; neither hazard behavior nor tile-transfer length changes.
* **Clock case** registers the grandfather clock with a transparent exterior.
  Ink zero on its face and within the pendulum case is intentionally **opaque**.
  Whole interior tiles keep the historic warm palette. A tile that intersects
  the outer contour borrows its underlying cloud palette to preserve every
  visible sky texel. The fine pencil layer is a small edge highlight rather
  than a change to the face or outline. Both courses share the same master.

Do not flatten or replace these with a resampled image. The old procedural
landmarks still serve the historical resident-slot allocator; they aren't the
new authored foreground. Neither OBJ layout nor gameplay coordinates changed.
