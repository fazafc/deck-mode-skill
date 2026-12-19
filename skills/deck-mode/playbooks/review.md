### Review

**You own the verdict. Change nothing.**

1. Render, and run `scripts/extract_pptx.py` for the text. Decide which density mode the deck is, from its use.
2. Read titles alone in order. Write the storyline as the deck states it. Flag gaps, topic titles, and slides that prove no title.
3. Run `deck_lint.py` and `prose_lint.py`. Keep only findings a reader would notice.
4. Look at the contact sheet, then single PNGs of suspect slides, for visual bans (`references/visual-bans.md`) and brand drift.
5. Check every number against its source if a source was given.

**Reply:** verdict in one line, then a table: slide, problem, fix, severity (blocks the meeting, weakens it, polish). Top 5 at most unless asked. Offer to apply the fixes.
