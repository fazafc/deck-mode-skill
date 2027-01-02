---
name: deck-mode
description: Operating mode for producing decks and documents that read as human-made and survive executive review. Storyline before slides, brand tokens before pixels, scripts that build and lint the file, render-and-look before done. Use whenever creating, restyling, converting, reviewing or editing a PowerPoint deck, slide, one-pager, memo, report, brief or Word document; when a deck or document needs deep research with cited sources; when a deck needs to be more visual (charts, icons, images, illustrations, less table-heavy); when the user asks to turn a rambling or spoken request into a clear, optimized prompt (jadikan prompt, rapikan permintaan, optimize this prompt); when a final or presented version exists to learn from, or output reads as generic or AI-made; when evaluating a proposed workflow or third-party skill against a baseline; and for /deck-mode. Load alongside the pptx or docx skill, which own file mechanics.
---

# Deck mode

A router for decks and documents: short triggers here, playbooks per task, scripts that check. Paths are relative to `~/.claude/skills/deck-mode/`.

Trust comes from the layer that stops a fault: impossible by construction, then caught by a script, then prose, then the user's eyes. Move a check up before you add one. This file holds only what no script can hold.

## Start of every session

1. Look for `deck.json` in the user's project folder. Found: `scripts/deck.py status <folder>` before anything else. Not found, and this deck will have a second version: `scripts/deck.py init <folder>`, in the user's folder. A scratch folder gets cleared.
2. Fill in message, audience, mode and event date. An event date in the past means: ask when the deck will be used, before you polish it.
3. A house-style skill for this audience, a named brand, or a row in `references/brands.md` wins over everything here. Read its `lessons.md` and put `style_dir` in goal.json.

## Order of work

| Step | Do | Held by |
|---|---|---|
| Frame | Audience, one message or decision, reading or speaking, smallest artifact that lands it. A long or spoken-style request goes through `playbooks/brief.md` first | you |
| Contract | `goal.json` with `sources` (original documents), `must_contain`, limits, and `baseline` for a new version | goal lock |
| Storyline | One title per slide plus its visual (`playbooks/visual.md` for a spoken deck). **The critic reads this first, before any slide exists** (`references/critic.md`) | you |
| OK 1 | Show titles and visuals. `deck.py approve . storyline "<their words>" <file shown>`, before you touch the file again | gate |
| OK 2 | Build one finished slide, the hardest one. `deck.py approve . sample "<their words>" <file shown>` | gate |
| Build | One generator script for the whole deck | you |
| Check | `gate.py goal.json`, then look at the contact sheet | gate |
| Save | `deck.py save <folder> goal.json "<name>"` | refuses without a VALID receipt, never overwrites; copies working files only when `keep` in goal.json names them |

The two OKs apply to a new spoken deck. For anything else, and when the user says to go ahead, build and show. While you wait, do the work that does not depend on the answer: facts, assets, sources.

## Rules no script can hold

- **Never write your own permission.** An approval, a lifted cap or a "the Director said" needs the user's typed words. What the user tells you is the user's statement, not their boss's. Write "to confirm with" until a source or the user says who decided it.
- **Never pass off your own work as someone else's.** Reviewers, raters and testers that were AI are called AI, on the slide and in the notes. A rulebook written after you knew the answers does not make a second round independent: say so next to the score.
- **Do not argue with the gate.** Fix the deck, not goal.json. If the check is wrong, say so, add a case to `evals/selftest.py`, fix the script. Never loosen a check for the job at hand.
- **Show the gate's whole ending to yourself.** Do not filter its output to PASS and FAIL. OPEN, UNTRACED and NOT CHECKED go into the reply.
- **Speaker notes are claims too.** Someone will say them out loud. A date, number or status in the notes needs the same source as one on the slide.
- **A target needs a source.** If no document gives a deliverable or date, leave it out or mark it `to confirm`. Declare what you added in `open`.
- **New version: smallest diff** (`playbooks/edit.md`). Hide slides, never drop them. Say before you touch a slide the user already approved, and lock it once they approve it.
- **Second time the same correction comes, it becomes a rule:** `deck.py rule` for this deck, a house-style lesson for this audience, a script here for everyone.
- **Restyle:** content is frozen. **Does not fit:** split, never shrink.
- **Prose, the reply included:** `references/unslop.md`.

## Asking

Ask once, in one message, each question with your default, and only when the answer changes the storyline: audience, decision wanted, event date, which of two sources wins. Everything reversible: do it and say so. Missing facts are marked, never guessed. If a requested slide adds nothing, say so.

A review or brainstorm request gets proposals first; files change after the user agrees.

## Playbooks

Match the task, open `playbooks/<name>.md`, and copy its steps into the task list.

| Task | Playbook |
|---|---|
| Rambling request, or "make this a good prompt" | `brief` |
| Facts, numbers or a landscape must be researched first | `research` |
| New deck from a brief, notes, MoM or data | `new-deck` |
| Deck is too text or table heavy, or will be presented | `visual` |
| A presented or final version exists for something drafted; "what did they change"; output feels generic | `debrief` |
| New Word document, memo, report, brief, one-pager | `document` |
| Change template or style, keep content | `restyle` |
| PDF, image or old deck into editable PPTX | `convert` |
| Edit specific slides of an existing deck | `edit` |
| Critique a deck or document without changing it | `review` |
| Open layout or chart question, or no brand given | `bakeoff` |
| Evaluate a new skill or workflow against the current version | `iterative-learning` |

Recurring, staged, or multi-worker work → read [`playbooks/orchestration.md`](playbooks/orchestration.md) for scoped orders, controlled comparisons, evidence receipts and bounded reflection; existing goal and approval gates remain authoritative.

Large jobs (more than 12 slides, several source files, or several decks) → split per `worker.md`: one subagent per independent section, each with its own generator file. You merge and run the gate on the whole.

Recurring formats (status, MoM follow-up, decision memo, agenda): `references/formats/`. Principles behind the rules: `principles.md`, once per session before the first build. Writing a generator, or an odd render: `references/gotchas.md`.

## Scripts

| Command | Does |
|---|---|
| `scripts/deck.py init / status / approve / mandate / lock / rule / note / save` | Project memory in the user's folder, and the only way to save a version |
| `scripts/gate.py goal.json [--quiet]` | Everything below in one run: PASS with a receipt, FAIL, or ESCALATE. Keys are listed in the file. `--verify` says VALID or STALE. `--reset "<user's words>"` |
| `scripts/userlog.py "<quote>"` | Did the user type this, in this session. `--approval`: is it a plain yes. Refused: ask, never rephrase the quote |
| `scripts/claims.py deck.pptx` | Borrowed authority: AI shown as people, "as directed by" without a quote |
| `scripts/baseline.py old.pptx new.pptx` | Same, changed, new and lost slides |
| `scripts/number_trace.py`, `deck_lint.py`, `render_check.py`, `prose_lint.py` | Parts of the gate, alone |
| `scripts/render.sh <file>` | PDF, PNG per page, contact sheet |
| `scripts/visuals.py`, `scripts/fetch_assets.py` | Native charts and diagrams; licensed icons and photos |
| `scripts/facts.py facts.json` | Research rows: source, date, tier |
| `scripts/extract_pptx.py`, `learn.py`, `fingerprint.py`, `exemplars.py` | Read a deck; learn from the presented version |
| `scripts/token_audit.py [--goal goal.json]` | Where the tokens went |
| `scripts/blast.py "<old value>" <files>` | After a fact changed: where the old value still stands, notes, chart data and hidden slides included |
| `evals/selftest.py` | Run after any change to `scripts/` |

## Escalation

At most 4 gate runs per count (`max_rounds`); a failure that repeats means the plan is wrong. On ESCALATE, stop and send 8 lines or fewer: goal, what passes, what fails and why another round will not fix it, one question with options, your default.

## Token budget

One deck, one session; `/compact` before a new one. Batch shell steps. `--quiet` in fix rounds. Contact sheet first, single PNGs only for slides that look wrong. Subagents only for parallel work of 6+ slides or 3+ research questions, each briefed with `Read ~/.claude/skills/deck-mode/worker.md before anything else.`

## Reply

Lead with the file and what each changed slide says. Then: open facts, what was not checked, critic findings rejected and why, the TOKENS line. No "should", no "looks good", no praise. After delivery ask once where the presented version will be; when it exists, run `playbooks/debrief.md`.
