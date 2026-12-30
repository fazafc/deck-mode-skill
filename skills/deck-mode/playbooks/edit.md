### Edit existing deck

**Smallest diff. Everything you did not name stays byte-identical where possible.**

1. Copy the file to the scratch folder. Never edit the original in place.
2. Put the original in goal.json as `baseline`, and every slide you will touch in `changed` with the reason. A slide locked in `deck.json` needs the user's words. The gate then refuses a lost slide or a change you did not declare, and keeps old findings on untouched slides as INFO.
   Gate the file with notes and hidden slides (the speaker version) as `file`; the screen version goes in `deliverables`.
3. Make the change. Small text edits: python-pptx on the copy. Structural edits (duplicate, reorder, delete slides): the pptx skill's unpack, `add_slide.py`, `clean.py` path.
   A changed number, name or date: `scripts/blast.py "<old value>" <new version> <memo, sheet or other files that carry it>`. It also reads notes, chart data and hidden slides. Fix each hit or say why it stays, then recalculate totals and shares that used the old value.
4. Render again. Compare changed slides with baseline. Confirm unchanged slides render the same.
5. `deck_lint.py` on the changed slides only (`--slides 3,4`). Pre-existing issues on other slides go in one line of the reply, not fixed unless asked.
6. `scripts/deck.py save` writes the next version. It never overwrites. List the generator and other working files in `keep` in goal.json, or they stay behind.

**Reply:** slides changed, what changed on each, pre-existing issues seen.
