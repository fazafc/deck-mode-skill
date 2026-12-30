# deck-mode

A Claude skill for making PowerPoint decks and Word documents that hold up in an executive review. It also researches the facts a deck needs, with cited sources, turns a rambling request into a clear prompt, and makes decks visual: native charts, icons and openly licensed photos. It sets the order of work: storyline first, then brand tokens, then a script that builds the file, then a render and two linters before the work counts as done.

## Inspired by poteto-mode

This skill is a port of [poteto-mode](https://github.com/cursor/plugins/blob/main/pstack/skills/poteto-mode/SKILL.md) by Lauren Tan ([@poteto](https://github.com/poteto)), part of the pstack plugin for Cursor. poteto-mode is an operating mode for coding agents: a short router file of triggers, a library of principles read on demand, one playbook per task type, and a worker file that every subagent reads first. deck-mode keeps that shape and points it at decks and documents instead of code.

| poteto-mode | deck-mode |
|---|---|
| Non-negotiable triggers | Audience and message first, storyline before slides, brand before pixels, a source for every number |
| ~25 principle skills | One `principles.md`: one slide one message, answer first, data as is, native and editable, prove it rendered, exhaust the design space |
| Code playbooks (bug fix, feature, refactor) | `new-deck`, `document`, `restyle`, `convert`, `edit`, `review`, `bakeoff` |
| `worker.md` for subagents | Same idea: each worker builds its own slides in its own generator file |
| `unslop` rules | Same rule ids, extended to Indonesian, plus deck rules (no "Option A" on a slide, titles state a finding) |
| Build the lever, prove it works | `render.sh`, `deck_lint.py`, `prose_lint.py` |

One deliberate change: poteto-mode says never block on the human. deck-mode shows a render before it overwrites a file or finalizes a restyle, because people reviewing executive material want to see a slide before the rest is built.

## Also adopted

deck-mode borrows specific ideas from other skills listed in [awesome-claude-skills](https://github.com/travisvn/awesome-claude-skills). Each is rewritten for decks, not copied.

| Source | Idea taken | Where it lives |
|---|---|---|
| [frontend-slides](https://github.com/zarazhangrui/frontend-slides) by Zara Zhang | Reading vs speaking density modes, "split, don't shrink", a safe / bold / wildcard preview mix, a PPTX extractor | `references/storyline.md`, `playbooks/bakeoff.md`, `scripts/extract_pptx.py`, `deck_lint.py --mode` |
| [internal-comms](https://github.com/anthropics/skills/tree/main/skills/internal-comms) by Anthropic | One format file per recurring kind of message | `references/formats/` |
| [superpowers](https://github.com/obra/superpowers) by Jesse Vincent: verification-before-completion | A table of claims and the evidence each one needs | `gate.py --verify` and the "Reply" section of `SKILL.md` |
| superpowers: brainstorming | Triage what you know before asking anything | "Asking" in `SKILL.md` |
| [brand-guidelines](https://github.com/anthropics/skills/tree/main/skills/brand-guidelines) by Anthropic | A brand as its own small skill that deck-mode defers to | `references/brands.md` |
| [skill-creator](https://github.com/anthropics/skills/tree/main/skills/skill-creator) by Anthropic | Trigger tests and output tests for the skill itself | `evals/` |

## Two front doors

- **brief:** paste a messy, spoken-style request in any language. You get back a structured prompt (goal, context, inputs, task, constraints, output, done-when, assumptions) and a table showing where each thing you said went. Facts you gave are kept word for word; anything the skill had to assume is marked. Uses the four questions from poteto's `sharpen`.
- **research:** for a deck or document that needs outside facts. The question is split into sub-questions, sources are ranked in three tiers (official and primary first), every number gets a row in `facts.json` with its source and date, and `facts.py` refuses to pass a weak number on to a slide.

- **visual:** for decks that will be shown on a screen. Each slide gets one hero visual picked from its title (trend → line chart, ranking → sorted bar, gap to target → progress bar, parallel ideas → icon row, steps → process flow, a real place or product → its photo). Lint rule V7 and the gate key `min_visual_ratio` catch decks that are only tables and bullets.

Icons and photos need `pip install cairosvg` (and `brew install cairo` on macOS). Image credits come from Openverse; check each license before external publication.

- **debrief (learning):** the strongest feedback is the version that was actually presented. `learn.py diff draft.pptx final.pptx` shows what changed and proposes lessons; you confirm which to keep; a lesson seen twice becomes a rule. Presented decks also build a style fingerprint and an exemplar library, so the next deck is measured against how you really present, not against generic consulting rules. In a first test the fingerprint showed generated decks used 9 to 18 word titles where the presented decks used about 5.

Lessons, fingerprints and exemplars are private brand material: they live in your house-style folder, not in this repository.

- **token budget:** most of a job's cost is the context re-read on every call, not the words written (one measured session: 55% context re-read, 30% cache writes, 15% output). The skill keeps one deck per fresh session, batches steps, runs the gate and lint with `--quiet`, opens the contact sheet before single slide images, uses subagents only for heavy parallel work, and ends every job with `token_audit.py --goal goal.json`. In a test, a 4-slide deck built in a fresh context cost about half of what 30 minutes of a long session cost. Output-compression skills such as caveman measured about 8.5% savings in an independent benchmark, so they are not the first lever here.

## How a job runs

deck-mode follows the worker, goal, loop and orchestrator pattern used for autonomous agents, sized for document work:

1. **Goal.** Before building, write `goal.json`: audience, message, density mode, slide limit, and every fact the deck must carry. That file is the definition of done.
2. **Loop.** Build with a script, run `gate.py goal.json`, fix what it lists, rerun. A failure that repeats means the plan is wrong, not the details. After 4 rounds the gate stops and you get a short escalation brief with one decision to make.
3. **Critic.** On the storyline before any slide is built, and once more when the gate passes, a fresh agent that sees only the audience and the slide text scores the storyline on six questions (`references/critic.md`). Its findings are advice, not a gate.
4. **Lead.** For large jobs the lead session splits the deck between workers, each with its own goal file, then merges and runs the gate on the whole.

Nothing is sent or overwritten without a render shown first.

## Approvals and privacy

A deck with more than one version keeps its memory in `deck.json`, in your own folder: approved storyline, locked slides, rules, versions.

- An approval counts only when you typed it, in the current session, as a plain yes. "Do not approve this" is not a yes, and neither is a yes with a condition, a question, or a later "wait".
- The yes is tied to the file you saw. Save that file again before the approval is recorded, and the skill asks again.
- `userlog.py` opens only the log of the running session (`CLAUDE_CODE_SESSION_ID`). When it cannot tell which session that is, it refuses. Nothing is sent anywhere.
- `deck.py save` copies the deck, its goal, receipt, gate log and number trace, plus the files you list under `keep` in `goal.json`. Everything else in the folder stays where it is.

The check reads a word list in English and Indonesian, so unusual phrasing can slip through, and `deck.json` is a plain file that an agent could edit. It guards against misreading, not against a hostile agent.

## Install

```bash
git clone <this repo> && cp -R deck-mode-skill/skills/deck-mode ~/.claude/skills/
```

The skill loads by itself for deck and document requests, or with `/deck-mode`. It works alongside Anthropic's `pptx` and `docx` skills, which own the file mechanics.

## Scripts

| Command | Does |
|---|---|
| `scripts/render.sh <file> [outdir] [dpi]` | .pptx, .docx or .pdf to PDF, one PNG per page, and a contact sheet. Needs LibreOffice and poppler (`pdftoppm`) |
| `scripts/deck_lint.py deck.pptx [--mode reading\|speaking]` | Off-slide shapes, text overflow measured with the installed font files, auto-grow boxes, table growth, small text, topic titles, leftover placeholders, workflow text, accent bars under titles, shadows, gradients, palette size, a LibreOffice shadow mismatch and dead space at the bottom. Exit 1 on ERROR |
| `scripts/prose_lint.py <file>` | Unslop rules for .pptx, .docx, .md and .txt, English and Indonesian. Exit 1 on ERROR |
| `scripts/gate.py goal.json` | The acceptance gate. Runs both linters, the facts the goal requires, slide or page limits, a content check for restyles, and the render. Prints PASS, FAIL or ESCALATE, and counts fix rounds (4 by default) |
| `scripts/deck.py` | Project memory in your folder: approvals, locks, rules, and a save command that never overwrites |
| `scripts/userlog.py "<quote>"` | Did the user type this in the current session; `--approval` asks for a plain yes |
| `scripts/claims.py deck.pptx` | Borrowed authority: AI reviewers shown as people, "approved by" without a quote |
| `scripts/baseline.py old.pptx new.pptx` | Same, changed, new and lost slides |
| `scripts/visuals.py` | Helpers for generators: native editable charts (bar, line, donut, waterfall), big number, progress bar, icon row, process flow, timeline, cropped photo with credit |
| `scripts/fetch_assets.py` | Icons from the Iconify API (Lucide, Tabler, Phosphor, Material Symbols) as brand-colored PNG; photos and illustrations from Openverse, filtered to licenses that allow commercial use and changes, with a contact sheet and `credits.json` |
| `scripts/learn.py` | Debrief: compares your draft with the version that was presented, proposes lessons, saves the ones you confirm, and checks new decks against them |
| `scripts/fingerprint.py` | Measures the decks you really presented and flags a new deck that drifts from them (title length, words per slide, visuals, tables, layout repetition) |
| `scripts/exemplars.py` | A private library of presented slides, tagged by job, with why they work, as a contact sheet to adapt from |
| `scripts/token_audit.py` | Token audit per job from Claude Code's local session logs (like ccusage, de-duplicated per request): calls, average context, cost split, subagents, biggest tool results, images, with flags that name the fix |
| `scripts/blast.py "<old value>" <files>` | After a fact changed: where the old value still stands, in notes, chart data, hidden slides and other files. Adapted from pstack's `blast-radius` |
| `scripts/facts.py facts.json [--goal goal.json] [--footer]` | Checks research rows (source, date, source tier, quote length) and hands checked numbers to the gate |
| `scripts/extract_pptx.py deck.pptx <outdir>` | Text, tables, notes and images to JSON and markdown, for restyle diffs and conversions |
| `evals/check_output.py <case> <file>` | Grades one eval output: both linters plus the facts the brief must keep |

Requirements: Python 3 with `python-pptx`, `python-docx` and Pillow.

## Add your own house style

Best: make a small separate skill for your house style (its own SKILL.md that names the audience, points at a DESIGN.md and reference build code, and holds your private recurring formats). deck-mode defers to it. Keeping it separate means deck-mode stays shareable and your brand stays private.

Quick: put a row in `skills/deck-mode/references/brands.md` that points at a DESIGN.md with your colors, fonts, grid and components. A brand file overrides the skill's visual bans.

## License

MIT. Includes material adapted from pstack (MIT, Lauren Tan), frontend-slides (MIT, Zara Zhang) and superpowers (MIT, Jesse Vincent). See [LICENSE](LICENSE). Ideas from Anthropic's skills are credited above; no text from them is copied.
