### Edit existing deck

**Smallest diff. Everything you did not name stays byte-identical where possible.**

1. Copy the file to the scratch folder. Never edit the original in place.
2. Render the original (`scripts/render.sh`) as baseline. Extract text.
3. Make the change. Small text edits: python-pptx on the copy. Structural edits (duplicate, reorder, delete slides): the pptx skill's unpack, `add_slide.py`, `clean.py` path.
   A changed number, name or date: `scripts/blast.py "<old value>" <new version> <memo, sheet or other files that carry it>`. It also reads notes, chart data and hidden slides. Fix each hit or say why it stays, then recalculate totals and shares that used the old value.
4. Render again. Compare changed slides with baseline. Confirm unchanged slides render the same.
5. `deck_lint.py` on the changed slides only (`--slides 3,4`). Pre-existing issues on other slides go in one line of the reply, not fixed unless asked.
6. Show the render of the changed slides before writing back to the user's path.

**Reply:** slides changed, what changed on each, pre-existing issues seen.
