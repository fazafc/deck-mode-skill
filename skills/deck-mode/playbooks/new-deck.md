### New deck

**You own the storyline and the final render. Delegate bulk only.**

1. **Frame.** One line each: audience, decision or message, slide ceiling, language, brand, density mode (reading or speaking), recurring format if any (`references/formats/`). Check `references/brands.md` and memory for a house format for this audience before choosing.
2. **Goal file.** Write `goal.json` from step 1: file, audience, message, mode, `max_slides`, `must_contain` with every number and name the deck must carry, `sources` with the original documents, `deliverables` with every copy the user will get (for example the animated one).
3. **Extract.** Pull facts from the sources into a table (`facts.md` or a list in the generator): fact, value, source file, the exact words around it. Those words become `cited` in goal.json. Large sources go to a subagent per `worker.md`.
4. **Storyline.** Write action titles per `references/storyline.md`. Read them alone in order. Fix gaps before any layout.
4a. **Critic on the storyline**, before layout (`references/critic.md`). Then show titles and visuals to the user, and record their OK: `deck.py approve . storyline "<their words>" <file shown>`.
4b. **House style memory.** If the house style has `lessons.md`, `fingerprint.json` or `exemplars/`, read the lessons, open the exemplar sheet for the slide jobs you need, and add `"style_dir"` to goal.json (`playbooks/debrief.md`).
5. **Layout and visual map.** Name the exemplar each slide adapts, when a library exists. For each slide pick one layout from `references/storyline.md#layout-patterns` and its hero visual from `references/visuals.md` (chart, photo, icon row, diagram, big number). Vary them. No two consecutive slides with the same layout unless they are a series. A deck for showing follows `playbooks/visual.md`: fetch icons and photos with `scripts/fetch_assets.py`, draw with `scripts/visuals.py`, set `min_visual_ratio` in goal.json.
6. **One sample slide.** Write the generator with the brand constants block. Build the hardest slide, look at the PNG, show it, and record the OK: `deck.py approve . sample "<their words>" <file shown>`.
7. **Extend.** Add the rest of the slides to the same script. Rerun `gate.py` after each 3 slides. Mind the round cap: a repeat failure means rethink, not patch.
8. **Fact check.** Read the first rows of `<deck>.trace.md`: does each number mean the same in the source? Missing facts stay marked.
9. **Final gate.** `gate.py goal.json` prints PASS, the render it names viewed (sheet, plus single PNGs for anything off), then the critic per `references/critic.md`. End with `gate.py --verify goal.json`: it must say VALID. Save with `deck.py save <folder> goal.json "<name>"`.
10. **Token audit.** `token_audit.py --goal goal.json`; its TOKENS line goes in the reply, and each FLAG becomes a change for the next job.

**Reply:** output path, TOKENS line, storyline (titles in order), gate result and round count, critic findings applied or rejected, facts marked to confirm, generator script path, what the render could not show.
