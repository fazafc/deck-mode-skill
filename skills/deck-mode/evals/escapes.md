# Escapes

A fault that a person found after the gate said PASS. This table decides what to build next: an escape is worth more than an idea.

For each new one: add the row, add a case to `selftest.py` that fails, then fix the script until it holds. If no script can catch it, write "human" and name the question to ask.

| Date | What got through | Why the gate missed it | Now caught by |
|---|---|---|---|
| 2026-12-21 | PASS in round 1 with text over text on two slides and text running out of a card | `deck_lint` estimates height, nobody measured the page | `render_check` R1, R2. Replayed on that file: 3 of 3 found; six later-approved versions: 0 false alarms |
| 2026-12-21 | A deck was edited after its last gate run and called done on lint and a look | Nothing tied the PASS to the file | receipt, `gate.py --verify` |
| 2026-12-21 | The animated copy went to the user, the gate had only seen the plain one | One file per goal | `deliverables` |
| 2026-12-21 | Years on a slide did not match the source document | "Trace every number" was prose | `number_trace` with that document in `sources` |
| 2026-12-21 | The agent added a promise ("a new weekly report") that the user had not agreed to | A new promise breaks no rule | `open` in goal.json, printed until the user decides. The agent must declare it: human |
| 2026-12-19 | Claims too big for the speaker's role | Needs judgment | human: "who signs this?", asked by the critic |
| 2026-12-22 | First version of `number_trace` passed "40 projects" because a CV had an item 40 | A matching value is not a matching meaning | `number-value-only`, needs a quote that the script finds in the file |
