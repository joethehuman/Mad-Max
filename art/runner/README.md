# Storm course artwork

The two active courses use the five cels of **Outbound skies** and **Return skies** in route order. **Empty opening** and **Ward opening** are 88×104 registered RGBA overlays. **Fracture faces** holds the 8-pixel rock sections that join at four depths. **Drifting shards** supplies two mover silhouettes, each compiled at eight offsets and reflected on selected platforms. **Storm surfaces** supplies the three crumble stages. **Rolling thunderheads** is the 64×104 animated storm from its high shelf to its ground gust, traced from the gameplay paintover. The same silhouette defines contact. Each sector composites the partially transparent edge over its own scenery. The older **Pursuit front** and **Descending storm** masters are retained as studies. Edit these native masters and run the project build. The packer checks exposed colors in every mixed opening and pursuit cell. Each column streams into an offscreen slot before it enters the viewport.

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
