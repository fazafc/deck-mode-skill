### Debrief: learn from the version that was presented

**You own the lesson. A lesson the user did not confirm is not saved. A lesson seen twice becomes a rule.**

Run it whenever a final version exists for something you drafted: the user sends the presented deck, a file appears with a date prefix, "(presented)", "final" or "vFinal", or the user says what the Director changed. At the end of every delivery, ask once: "Kalau sudah dipresentasikan, versi finalnya di mana?" Without the final, nothing is learned.

1. **Find the pair.** Draft = what you built. Final = what was presented. If several drafts exist, use the last one you delivered.
2. **Diff.** `scripts/learn.py diff draft.pptx final.pptx --out <folder>/debrief`. Read `report.md`: the measures table, which final slide came from which draft slide, and the candidate lessons.
3. **Look.** Render both (`render.sh`) and compare the contact sheets. The numbers show what changed; the pictures show why. Add candidates the script cannot see (a photo swapped for a real one, a chart redrawn, a tone change) by hand, in the same format.
4. **Confirm with the user.** First ask whether the final was shown on a screen or sent as a pre-read; density and visual lessons from one do not bind the other, so tag their checks with `"mode"`. Then show the candidates as a short list, each with its evidence. Ask which to keep, and what the Director said if they know. Never accept a candidate on your own: a change can be a one-off for that audience.
5. **Save.** `scripts/learn.py accept candidates.json --ids C1,C3 --style <house-style dir>`. It writes `lessons.json` and `lessons.md` in the house-style folder. A measurable lesson seen a second time is marked `rule`: move it into the house style's DESIGN.md, a token or a lint rule, and say so.
6. **Feed the library.** The best presented slides go into the exemplar library: `scripts/exemplars.py add final.pptx --slides 3,7 --why "..." --tags ... --lib <house-style dir>/exemplars`. Refresh the fingerprint with the new final: `scripts/fingerprint.py build <all presented decks> --out <house-style dir>/fingerprint.json`.

Using what was learned, on every new deck for that house style:

- Read `lessons.md` before the storyline.
- Open the exemplar sheet (`exemplars.py sheet --lib ... --tag <slide job>`) before the layout map, and name the exemplar each slide adapts.
- Put `"style_dir": "<house-style dir>"` in goal.json. The gate then fails on drift from presented decks and on missed lessons, and the generic sentence-title rule gives way to the fingerprint.

**Reply:** the pair compared, the measures that moved, the candidates with evidence, and the question of which to keep.
