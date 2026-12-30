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
| 2026-12-23 | A banned "Rp" hit "masterplan" | Substring match | whole-word match |
| 2026-12-27 | Speaker notes presented AI reviewers as independent people | The gate read the screen version, which has no notes, and never looked at claims | `claims.py` C1; the version with notes is gated |
| 2026-12-27 | "As directed by the Director" on a slide; only the user had said it | Same | `claims.py` C2, needs a quote |
| 2026-12-27 | A deck was still being revised after its event had passed | No event date in the goal | `event_date` |
| 2026-12-27 | "PASS round 6/4" | PASS was tested before the cap | ESCALATE, no receipt |
| 2026-12-27 | `--reset` with the agent's own reason | Any three words were accepted | `userlog.py`: the user must have typed them |
| 2026-12-27 | Two versions shipped with no number trace | A missing `sources` was one NOT CHECKED line, and the agent filtered it out | `no-sources` fails |
| 2026-12-27 | Approved slides changed without a word to the user | Nothing compared versions | `baseline`, `changed`, `locked` |
| 2026-12-27 | A target ("done by <month>") that no source holds | It has no digit, so no trace | human: "a target needs a source" |
| 2026-12-27 | Working files lost when the scratch folder was cleared, twice | Prose | `deck.py save` keeps source, log and receipt in the user's folder |
| 2026-12-27 | Token audit printed nothing | Folder names with spaces were not matched | `userlog.latest_log` |
| 2026-12-27 | Two labels touching on a slide whose words had not changed | `baseline.py` compared text only, so the finding became INFO | layout is part of the comparison |
| 2026-12-27 | A synced file no longer matched its receipt, though nobody had edited it | Some cloud drives add their own metadata to Office files after upload | human: compare with `baseline.py` before calling it an edit |
| 2026-12-30 | "Do not approve this storyline" counted as approval of "approve this storyline" | A substring match ignored the rest of the sentence | `userlog.why_not`: the whole sentence is read; no, condition, question or a later withdrawal refuses |
| 2026-12-30 | A yes typed in another project counted here | `userlog.py` read 60 days of every project | only the log of `CLAUDE_CODE_SESSION_ID`; unknown session refuses |
| 2026-12-30 | A yes given before the file was rewritten counted for the new version | Nothing tied the yes to a file | `deck.py approve ... <file shown>`: file time, and its sha256 for a text storyline |
| 2026-12-30 | `deck.py save` copied unrelated files that sat next to goal.json | It copied the whole folder | `keep` in goal.json; the rest is named, not copied |
