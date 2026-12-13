# Holly’s route

The layered Aseprite masters in this directory are the build inputs. Work at 1×. Keep silhouettes readable before adding facets, join the light along a single plane, and leave quiet space behind the two walking poses. The last 16 screen lines belong to the caption strip. Only the first 128 lines of a walking scene are packed.

| Master | Width | Feet at y | Frame order |
| --- | --: | --: | --- |
| Shelter | 160 | 120 | Gate closed, open |
| Forked pine | 240 | 117 | Ridge stairs |
| Plank creek | 240 | 117 | Crossing and front porch |
| Clock drawer | 208 | 114 | Drawer closed, open |
| Sighting shelf | 240 | 118 | Seven positions of the saddle, west to east |
| White ledge | 240 | 117 | Approach to the cave |
| Cave rim | 208 | 116 | Covered, open with the ladder visible down to y=115 |
| Under shaft | 160 | 120 | Sprite fallback for the tape handoff |

Use the seven background palettes for each scene in `art/gameplay-palettes.json`. A tile must fit one whole palette. `tools/pack_journey.py` shares flipped patterns across all frames of each master. Keep their combined count at or below 464.

On the shelf, keep the foreground pines fixed. The fourth frame must show both peaks clear of the branches. Only columns 4–27 and rows 4–12 (zero-based tiles) can change during a step. The packer checks the tile numbers and attributes together. Keep the saddle, the sunlit spire and the pale ledge recognizable in the telescope.

The puzzle boards have their own packing rules in `art/holly_boards.py`. The passage, edge shadows and timber in **Shaft floor** register to the board in `art/shaft_layout.py`. The moving pieces and Max’s layered poses are in **Shaft pieces**. Preserve their coordinates. The historical `paint.py` study predates the native masters and overwrites them if run in place.
