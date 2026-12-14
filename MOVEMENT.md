# Movement and video

The road and the two storm courses use the native CGB renderer. A display refresh lasts 4,389 / 262,144 seconds. Use elapsed display time to compare speeds across builds. A physics step used to cost more than one refresh on some approaches.

## Input and movement

`action_start` samples the buttons already down. The VBlank handler keeps the latest held state and accumulates rising edges. The action loop consumes those edges once. Pause, death, exit and load leave that loop, so the press that selected a track or retried a jump cannot also launch Max. The clock for music restarts from the current display counter on resume.

Both controllers store horizontal velocity in 1/32 pixels per step. The board uses 1/64 pixels for vertical motion. Running uses 1/32. A jump request lives for eight steps including the press. Both jumps have a minimum rising impulse before release can shorten the arc. The runner can still jump on the step off a lip and the next five steps, or the step a slab falls and three more.

- The board starts at a cruising cap of 52 and can reach 58. A clean landing with Right gives up to six more units for 24 steps. The extra speed eases out. A short release keeps earned speed. Gravel cuts the push and costs one clean landing. An active ollie at the gate finishes before the first prompt.
- The runs cap velocity at 36 and 41. Their jump, acceleration and edge rules are shared. The top of a platform must be crossed from above. Check the feet against the current moving surface, including when Max stops or reverses. A moving slab carries the rider before personal movement, and carriage does not change the storm lead.
- The storm stores lead in sixteenths of a pixel. It starts at 108 pixels and warns at 88. The last check uses the displayed cloud outline at Max's height. A crumbling platform has its own deadline. It splits and sounds on contact. First Run opens the fracture after 10 updates and drops support after 21. Final Run opens it after 8 and drops it after 17. A departure is still possible for four updates starting with the drop. Pause freezes both clocks.

The numbered anchors are part of the save format. Preserve their meaning when editing `tools/prepare.py` and `art/storm_courses.py`. Keep the hazard layer in the editable road master aligned with the authored marks. Validate every other layer against the original if re-authoring it.

Both courses have a single route. Shuttles move 18 pixels either way in a 128-step cycle or 24 pixels either way in 160 steps. The longer cycle has its own clock so it does not jump at byte wrap. Lifts reach 16 pixels above and below the center in 128 steps. After the storm warning, its advance slows while Max has footing, especially on a carrier. The storm still closes if she stands still. Compare the old and new foot positions to the old and new surface heights, including at a reversal. Launch from the carried position. For a short landing in a valley, release A on the way up to leave room for the next jump.

## Transfer limits

| Resource | Contract |
| --- | --- |
| Pose | Two 32-tile slots. Write the inactive one before publishing OAM. Keep all parts within 40 hardware objects and 10 per line, including the wheel shadow and swallow. |
| Road | 24 reusable columns of 17 patterns each, split between VRAM banks. Gather the next column offscreen. Change all eight background palettes together on the camera commit. |
| Storm | 23 columns of skyline patterns cover a partially scrolled viewport plus space on both sides. Keep the spare columns accurate during a reversal. A departing moving slab must remove its old edge even if its new strip is outside the cache. |
| Map and cloud | Align the two 32×18 map planes in `scene_work` to 32 bytes. The planes and 21 mixed patterns take 1,488 of the 1,538 bytes before alignment. The cinema and road reuse this buffer at other times. |
| Storm VBlank | Up to four transfers, 93 blocks total. The map and leading edge take priority. Only send the next 46-block cloud cel when the rest of the list leaves space. Publish the camera with the finished list. |
| Pattern slots | Bank 0 contains both orientations of the shuttle at all eight offsets. Lift patterns can extend into bank 1 IDs 128–160 until the opening takes them over. The generator checks the last lift’s clearance and keeps its six map cells together. |

Hidden pattern uploads use single 16-byte CGB general DMA transfers at double speed. Poll STAT with interrupts masked around each trigger. Keep source and destination aligned, and restore both VRAM and ROM bank selections. The build checks the linked addresses. See [Pan Docs on VRAM access](https://raw.githubusercontent.com/gbdev/pandocs/master/src/Accessing_VRAM_and_OAM.md) and [CGB DMA](https://raw.githubusercontent.com/gbdev/pandocs/master/src/VDMA.md).

## Focused checks

Use the same local Python and ROM as in the [build guide](README.md#building-and-testing). Run the full campaign when changing the shared renderer or chapter handoffs. The following checks cover the road retries and last Easy checkpoint, the two types of moving terrain, phase windows, repeated versus adaptive inputs, and the linked movement art.

```sh
python tools/course_ride_play.py 'build/Mad Max.gbc' /tmp/max-board
python tools/storm_course_play.py 'build/Mad Max.gbc' --mechanics
python tools/storm_course_play.py 'build/Mad Max.gbc' --compare
python tools/storm_course_play.py 'build/Mad Max.gbc' --easy
python tools/check_gameplay_art.py 'build/Mad Max.gbc'
python tools/check_gameplay_vram.py 'build/Mad Max.gbc' /tmp/max-display
```

A successful route does not exercise all contact cases. Try an early and a last-moment takeoff, a late duck, turning back after a slab drops, braking on a shuttle, pausing under pressure and holding A across the final landing. Check the same cartridge image on a handheld before approving a release.
