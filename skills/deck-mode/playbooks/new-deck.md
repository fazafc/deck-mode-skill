### New deck

**You own the storyline and the final render. Delegate bulk only.**

1. **Frame.** One line each: audience, decision or message, slide ceiling, language, brand, density mode (reading or speaking), recurring format if any (`references/formats/`). Check `references/brands.md` and memory for a house format for this audience before choosing.
2. **Extract.** Pull facts from the sources into a table (`facts.md` or a list in the generator): fact, value, source location. Large sources go to a subagent per `worker.md`.
3. **Storyline.** Write action titles per `references/storyline.md`. Read them alone in order. Fix gaps before any layout.
4. **Layout map.** For each slide pick one layout from `references/storyline.md#layout-patterns`. Vary them. No two consecutive slides with the same layout unless they are a series.
5. **Slide 1 by hand.** Write the generator with the brand constants block. Build only slide 1. Run the gate (`render.sh`, `deck_lint.py`, `prose_lint.py`) and look at the PNG.
6. **Extend.** Add the rest of the slides to the same script. Rerun the gate after each 3 slides.
7. **Fact check.** Every number on every slide against the facts table. Missing facts stay marked.
8. **Final gate.** Full render, both lints clean of ERROR, every PNG viewed. Write the output to the user's folder, never over an existing file without a render shown first.

**Reply:** output path, storyline (titles in order), facts marked to confirm, generator script path, what the render could not show.
