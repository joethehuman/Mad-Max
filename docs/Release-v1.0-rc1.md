# Mad Max · v1.0-rc1

December 13, 2026 · Private candidate for Emma · Physical test pending

[GitHub pre-release](https://github.com/joethehuman/Mad-Max/releases/tag/v1.0-rc1) · [Reproduce the ROM](../README.md#building-and-testing) · [Play and controls](../README.md#chapters-and-controls) · [Chromatic checklist](Hardware-checklist.md)

Creative development is closed. This candidate preserves the approved Batch 4 cartridge byte for byte. The only subsequent source changes are documentation. Keep this tag and its assets intact. Reserve `v1.0.0` for the Christmas 2026 Edition after physical testing.

| Identity | Value |
| --- | --- |
| Integrated source | [v1.0-rc1](https://github.com/joethehuman/Mad-Max/tree/v1.0-rc1) on main. The package records the full merge commit in `Release.json`. |
| Approved game | `3305e0dc5f6090a5d36f2212ca29047e315d0f37` |
| Previous main | `6cba8e02a64c3ef622e81cb38aaa60a4f108416b` |
| ROM SHA-256 | `32c9a1def7c93d735f1b48f254c6809d637586cd8b1b62ea11b37d34b65d5439` |
| Cartridge | MAXMIND · CGB only · MBC5 + RAM + battery · 4,194,304 ROM bytes · 8,192 SRAM bytes |
| Checksums | Header `61` · global `F60B` |

## Release verification

- **Complete campaign.** SameBoy 1.0.5 replayed the approved Medium Tape 1 inputs from blank RAM, through the dedication, six consecutive tracks, seven films, reunion, credits and return to the title. The capture matched the approved picture and audio hashes. After firmware startup this covers 35,510 frames and 28,537,608 stereo sample frames at 48 kHz. PyBoy 2.7.0 independently completed Hard on a fresh Tape 2 with sound enabled, matched both credit cards and retained all six clears after restart. Tape 1 stayed empty.
- **Opening and tapes.** The dedication lasted 151 refreshes in PyBoy. A and Start both skipped it. Tests covered empty Continue, New Game, the occupied-tape Keep default, locks, changing difficulty, last-played Continue and switching tapes. Start + Select reached the temporary selector. Playing past a checkpoint there left all 8,192 battery bytes unchanged.
- **Retries and replay.** Both storm courses restored all four Easy anchors on cold Continue, the Medium midpoint on retry and cold Continue, and the entrance on Hard retry. Ballroom defeat restored three hearts in the ballroom on Easy and Medium and in the first hall on Hard. Cold Continue returned to the saved school entrance for each mode. Replaying the ride preserved later storm progress. Track 02’s replay-only Snow Ball picture held for A and returned to the list.
- **Battery.** Disposable data only. Prior v9 and dual v10 records loaded, including owed Track 02 and 05 endings. An interrupted migration recovered the previous record. Both current v12 slots recovered after simulated invalidation, partial payloads, a missing final signature and a checksum fault. Complete writes selected the new checkpoint. The other tape stayed intact. Older, retired puzzle layouts retain clears and restart in the supported rooms.
- **Picture and sound.** The normal campaign matched all 506 cinematic cels across 4,278 authored refreshes, allowing additional input holds. The 507th packed cel is specific to replay. The SameBoy route found no palette or CPU VRAM writes during pixel drawing and no film audio overflow. The separate school-arrival check saw all 1,823,584 palette writes outside drawing. All six chapters produced sound, with peaks below digital full scale.
- **Evidence reused.** The approved package passed all 50 file checksums. The identical cartridge already had six pause checks, crash, defeat, fall and pursuit retries, completed-tape navigation and a Binjgb campaign of 35,671 frames with 6,999 audio buffers. The RC1 standalone player separately passed embedded ROM and WebAssembly checks, launch by button and keyboard, audio output, movement, pause, menus, a separate tape store and cold Continue using Node with in-memory screen, audio and storage adapters.

## Cartridge limits

The clean ModRetro build checked the logo, mapper, checksums, fixed and switchable bank bounds, DMA alignment, seven film entries and 68 linked poses. There are 113 linked switchable code/data banks. The linker leaves 4,392 bytes between static WRAM and the stack top. Film packing leaves 101,438 bytes available and peaks at 1,760 machine cycles of DMA in one field.

| Track | Peak sprites on screen | Peak on one line |
| --- | ---: | ---: |
| 01 · Mad Max | 29 | 10 |
| 02 · Max’s Mind | 22 | 7 |
| 03 · Piggy Back | 40 | 10 |
| 04 · First Run | 23 | 8 |
| 05 · Vecna’s Mind | 34 | 10 |
| 06 · Final Run | 23 | 8 |

The figures count vertically active hardware sprites on the recorded Medium route, including offscreen X positions. Track 03 reaches both limits. No sampled line exceeded ten. All three school doors showed a complete centered Eleven pose on each difficulty. Recheck crowded scenes on the Chromatic.

## Handoff

The complete ZIP includes the exact ROM and checksum, offline player, source identity, verification and hardware notes, third-party notices and 33 original 160 × 144 PNGs. Open the gallery index for six spoiler-free box options. The booklet, cinematic and personal sections start closed. The separate player and screenshot ZIP contain the same material.

**Ready for physical testing.** The evidence covers scripted emulator routes and the player’s command-line harness. Browser policy, native screen timing, speaker and headphone output, physical contacts and battery retention still need direct testing. No personal saves or cartridges were used.
