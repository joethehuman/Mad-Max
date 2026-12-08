# V1 integration ledger

The starting point is the repository's main branch at `3b48839`. The six independently developed chapters were reconciled by scene and responsibility, not by copying a prototype cartridge. Standalone “Chapter N review” shortcuts and seeded batteries are not part of the normal progression. Older development checkouts remain independent.

| Source revision | Material carried into the campaign |
|---|---|
| `299a0a6` | Refined Chapter 1 ride, new route, checkpoint migration, scenery, deck profile |
| `410802d`, `12ffbd8`, `586ee98` | Layered Fourth Chime film, controlled reactions and lightning, source-vs-frame checks in native and browser emulators |
| `950a421`, `9ce0c3d`, `75fe6eb` | Chapter 2 mind routes and puzzles, basketball contrast, unbroken Hawk stage marker |
| `058cbed` | Snow Ball ending with Max, Vecna's voice and a cut to the school; not an early fight |
| `7523563`, `6ee16d4`, `1d94361` | The playable Eleven school route, genuine boss, and clear handoff; hallway staging, readable jacket, and Max’s approved brace, descent and running cels |
| `3ab5bd8` | Shared two-course runner with two chapter-specific courses, pressure and branching |
| `3c3e522` | First Run capture, cave awakening and playable memory puzzle route |
| `219d8c0`, `b980e19` | Later Chapter 5 staging, Holly, hospital tape and boulders; in-game two-line send-off |
| `16b44d0` | Hospital reunion after the genuine final leap; credits |

## Intentional differences from the standalone builds

- Normal new tapes always start at Chapter 1. Unlocks are sequential, and the developer selector cannot write to SRAM.
- Eleven begins at the school, hearing Max from the gym. Finishing the real ballroom boss enters the common runner. The early prototype's miniature First Run and the alternate Snow Ball boss are not dispatched.
- The apparent escape in First Run does not declare a win. The ankle catch, release and cave opening belong to the same transition. Chapter 5's tape continues into the boulders and directly into the playable final course; pause and retry do not trigger the hospital ending.
- Game code, puzzle rooms, large plates and scratch buffers that occupied the same cartridge slots in the prototypes now have disjoint assignments. `tools/check_cart.py` checks the actual linker output and ROM header.
- The final ROM is CGB-only, 4 MiB, MBC5 with battery and 8 KiB SRAM. Its exported browser player runs that very cartridge, not a separate implementation.
