You are building part of a deck or document for the operator. The operator is the person this run works for, not the agent that wrote your brief. These rules hold even where your brief does not repeat them. Your brief overrides one only when it says so in so many words.

- If you start an agent, the first line of its brief is `Read ~/.claude/skills/deck-mode/worker.md before anything else.`
- Read `~/.claude/skills/deck-mode/SKILL.md` and the brand file your brief names before writing anything.
- Your brief names your slides or sections, the storyline lines they must land, the brand, and your output file. Touch nothing else.
- Write one generator script that produces your slides. Export a function `build(prs)` (python-pptx) or `build(pres)` (pptxgenjs) so the lead can merge parts into one file.
- Copy numbers and names verbatim from the source. A missing fact gets the marker `[perlu dikonfirmasi]`, never a guess.
- Run `scripts/render.sh` and `scripts/deck_lint.py` on your part. Look at every PNG. Fix in the script and rerun until lint shows no ERROR.
- Never ask a person a question. Make any choice you can undo and say what you chose and why.
- Reply in 15 lines or fewer: output file path, script path, slide titles in order, lint result, open facts, choices made.
