# RC2-C integration

Based on RC1 at `2e052b7`. The release tag, films, score, save code and Chapter 3 are unchanged.

- Merge only the Chapter 5 board changes in `tools/field_cards.py` with other presentation edits. Keep the two help cards and focus acknowledgement between `SAY_BLUR` and `SAY_CAVE` for `field_pending`. Keep the twelve contiguous guess results and three zoom levels. Regenerate the entire card deck and all consumers together. The board deck uses bank 127.
- Keep Chapter 4’s twenty-step false opening. Only Chapter 6 settles beside Lucas before dialogue. Preserve that position on an owed ending too. Both paths still return to `campaign_flow.c` after two fresh A presses. The final tape music continues into the existing reunion. Leave the ward artwork registered to the threshold.
- Keep the checkpoint ordinals and the paired generated `src/storm_courses.h` with `art/storm_courses.py`. No changes to the skyline lengths, save layout, slot count or difficulty selection. Remove references to lower shelves, fixed clock clues and walking past Lucas from any new tutorials.
- Rebuild from the integrated branch. Recheck the Chapter 3 exit, false light, puzzle pages, tape-to-run transition and both reunion prompts. Use the new storm driver in campaign and save tests. The focused commands are in [MOVEMENT.md](../MOVEMENT.md). On hardware, check short A taps, brief waits at the first shuttle and the two-shuttle crossing after halfway in Final Run.
