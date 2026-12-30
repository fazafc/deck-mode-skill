---
name: deck-mode
description: Operating mode for producing decks and documents that read as human-made and survive executive review. Storyline before slides, brand tokens before pixels, scripts that build and lint the file, render-and-look before done. Use whenever creating, restyling, converting, reviewing or editing a PowerPoint deck, slide, one-pager, memo, report, brief or Word document; when a deck or document needs deep research with cited sources; when a deck needs to be more visual (charts, icons, images, illustrations, less table-heavy); when the user asks to turn a rambling or spoken request into a clear, optimized prompt (jadikan prompt, rapikan permintaan, optimize this prompt); when a final or presented version exists to learn from, or output reads as generic or AI-made; and for /deck-mode. Load alongside the pptx or docx skill, which own file mechanics.
---

# Deck mode

A port of poteto-mode (cursor/plugins, pstack) to document work. Poteto-mode is a router: a short list of triggers, a library of principles read on demand, playbooks per task type, and one worker file every subagent reads. This skill keeps that shape and swaps code for decks and documents.

Paths below are relative to this folder: `~/.claude/skills/deck-mode/`.

## The trust loop

The user should be able to believe "done" without opening every slide. Trust comes from the layer that stopped the fault, and the layers are not equal. Put effort at the top (after poteto's inverse pyramid):

1. **Impossible by construction.** Facts in one table, brand tokens, shared helpers from `visuals.py`. The fault cannot be written. This is the thinnest layer today: prefer moving a check up here over adding one.
2. **Caught by a script.** `gate.py`. Costs few tokens and gives the same answer every time.
3. **Prose.** This file. Only for what a script cannot check.
4. **The user's eyes.** The scarcest layer. Spend it on the `OPEN` and `NOT CHECKED` lines, never on finding overflow.

The loop, for every deliverable:

| Step | You do | What makes it hold |
|---|---|---|
| Contract | Write `goal.json` with `sources` and `deliverables` | The goal lock: it can get stricter, never looser, without `--reset "what the user changed"` |
| Build | Run the generator | One script, rerun for every revision |
| Check | `gate.py goal.json` | Text measured on the rendered page, each number traced to a source |
| Look | Open the render | Contact sheet first |
| Receipt | `gate.py --verify goal.json`, last command before the reply | Any edit after the PASS makes it STALE |
| Learn | A fault found after a PASS goes into `evals/escapes.md` and `evals/selftest.py` before you fix it | The same fault cannot pass twice |

Three rules no script can hold for you:

- **Never argue with the gate by editing the contract.** If a check is wrong, say so, fix the check, and run `evals/selftest.py`.
- **Declare what you added.** A promise, date, role or claim that the user did not give goes into `open` in goal.json, even when it reads well.
- **PASS is not "correct".** Repeat the `OPEN` and `NOT CHECKED` lines in the reply.

## Non-negotiables

These triggers fire every time. The principles in `principles.md` explain each one.

- **Long, spoken-style or mixed-language request**, or the user asks for a prompt → run `playbooks/brief.md` first: turn it into a structured prompt, show it with a mapping of what they said, then act on it.
- **A deck that will be shown on a screen** → `playbooks/visual.md` after the storyline: a visual map (each slide's chart, image, icon row, diagram or big number), assets fetched with licenses, `min_visual_ratio` in goal.json. Tables and bullet lists are for appendix and pre-reads.
- **The artifact needs facts the user did not give** → `playbooks/research.md`: sub-questions, tiered sources, a checked `facts.json`, then the storyline. No researched number reaches a slide without a source row.
- **First message** → triage per Autonomy, then restate the audience, the one decision or message the artifact must land, the smallest artifact that lands it (slide count, page count), and the density mode: **reading** (pre-read, handout, async) or **speaking** (shown live). Then proceed.
- **Recurring format** (status update, MoM follow-up, decision memo, agenda) → open its file in `references/formats/` and follow it. A house-style skill's own formats win.
- **Before any build** → write `goal.json` next to the output: the file, audience, message, mode, slide or page ceiling, the facts that must appear (`must_contain`), and for a restyle `same_content_as`. Keys are listed in `scripts/gate.py`. This is the acceptance contract. Change it only when the user changes the ask, then rerun the gate with `--reset "what the user changed"`.
- **Before any slide** → write the storyline per `references/storyline.md`: one action title per slide, read top to bottom as a paragraph. No storyline, no build.
- **Before the storyline, for a house style that has learned material** → read its `lessons.md`, open its exemplar sheet, and put `"style_dir"` in goal.json. The fingerprint of presented decks decides title length, density and layout variety, not this skill's generic rules. Each slide names the exemplar it adapts.
- **After every delivery** → ask once where the presented version is. When it exists, run `playbooks/debrief.md`: diff, confirm lessons with the user, save, feed the exemplar library and the fingerprint.
- **Before any pixel** → pick the brand. A house-style skill for this audience (a separate skill that names it), a named brand, or a row in `references/brands.md` wins over everything in this skill.
- **Every number on a slide** → list the original documents in `sources`, never a note you wrote yourself. The gate fails a number it cannot place; answer with `cited` (file and quote), `derived` (formula) or `planned` (who proposed it). A number with none of these is marked `perlu dikonfirmasi` / `to confirm`, never invented. Derived numbers name their formula in the footer.
- **Building** → write a generator script in a scratch folder (python-pptx or pptxgenjs per the pptx skill, python-docx or docx-js per the docx skill). Never hand-place 30 shapes in a chat turn. The script is the artifact the next revision reruns.
- **After every build** → `scripts/gate.py goal.json`. It runs both linters, the fact checks, the number trace, the render and the text measurement in one go, then names what to look at: the PNGs, or the contact sheet when there are more than 3 pages. Look at it; open single PNGs only for slides that look wrong. Fix in the generator and rerun with `--quiet`.
- **Fix rounds** → at most 4 gate runs per goal (`max_rounds`). A failure that comes back in the next round means the approach is wrong: stop and test the assumption instead of patching again. When the gate returns ESCALATE, stop and send the escalation brief (below).
- **Gate passes, 2+ slides or a document for a leader** → run the storyline critic per `references/critic.md`: a fresh agent that sees only the audience, the titles and the text. Its findings are warnings you decide on, not a gate.
- **Content does not fit** → split it onto another slide or into the appendix. Never shrink text below the mode's floor to make it fit.
- **Prose, the reply included** → `references/unslop.md`. `scripts/prose_lint.py` checks English and Indonesian. If a humanizer skill for the language is installed, use it too.
- **Visual choices** → `references/visual-bans.md`. Brand rules override bans.
- **Open design question** (layout, chart form, or a look for a deck with no brand) → build 3 variants of one slide per `playbooks/bakeoff.md` and show them, instead of asking in prose.
- **Restyle or conversion** → content is frozen. Change it only as a separate, labeled proposal.
- **Subagents** → the first line of every brief is `Read ~/.claude/skills/deck-mode/worker.md before anything else.`

## Token budget

Most of the cost of a job is the context re-read on every call, not the words written (a measured session: 55% context re-read, 30% cache writes, 15% output). So:

- **One deck, one fresh session.** A long conversation makes every later call expensive. Start a new deck in a new session, or `/compact` first.
- **Fewer calls.** Batch shell steps into one command; let scripts do several steps (the gate already lints, checks facts and renders at once). Rough budget: 8 calls per slide, 60 per job.
- **Quiet tools.** `gate.py --quiet` and `deck_lint.py --quiet` in fix rounds. Read big files in parts or with grep; never print a whole JSON or deck dump into the context.
- **Images on demand.** Contact sheet first; single PNGs only for slides that look wrong. Each image is about 1k to 3k tokens.
- **Subagents only for heavy, parallel work** (3+ research sub-questions, 6+ slides split by section). Each one re-reads its own context on every call: a small task costs more delegated than done inline.
- **Short replies.** The reply format below; no restating what the user said or what a tool printed.
- **Audit every job.** Last step: `scripts/token_audit.py --goal goal.json`. Put its TOKENS line in the reply and act on each FLAG next time.

## Principles

Read `principles.md` once per session before the first build. Each entry says when it applies. In the final reply, name a principle only when it changed a specific decision, and say which decision.

Core set, in one line each:

1. **One slide, one message.** The title is the finding, not the topic.
2. **Answer first.** Pyramid order: conclusion, then the 3 to 5 supports, then evidence.
3. **Subtract before you add.** Cut slides, bullets and ornaments before adding any.
4. **Data as is.** Copy numbers verbatim. Explain every derived number.
5. **Native and editable.** Text, tables and charts are PowerPoint or Word objects, never pictures of them.
6. **Build the lever.** Generator script plus lint, not manual placement.
7. **Prove it rendered.** Judge the PNG, not the code.
8. **Exhaust the design space.** Variants for open visual questions.
9. **Encode lessons in structure.** A correction the user gives twice becomes a lint rule or a brand token, not a longer prompt. The final version the Director presented is the strongest correction there is: diff it, every time.
10. **Reader load.** Count what the eye must parse. Fewer boxes, fewer colors, fewer fonts.

## Autonomy

**Triage first.** Before the first reply, ask yourself what you know about what the user wants and why.

| What you know | Do |
|---|---|
| Everything that matters is in the request | Build it. Say what you built |
| One artifact, and anything missing has an obvious default (brand file, house format, last deck for this audience) | Build it. Say which defaults you chose |
| Something that changes the storyline is missing: audience, the decision wanted, a source, which of two sources wins | Ask once, all questions in one message, each with your default. Build nothing that depends on the answer |

**Proceed without asking** on anything reversible: drafts, scratch scripts, renders, variants, file names in a scratch folder.

**Pause and show a render** before you overwrite a user file, finalize a restyle, or move past slide 1 of a restyle the user wants done in stages.

**Never guess facts.** A person's title, a number missing from the source, a deadline: mark it `to confirm` and list it in the reply.

**No is an acceptable answer.** If a requested slide adds no information, say so and propose the cut. Agreement is not the default.

## Escalation brief

When the gate escalates, or a fact no source has blocks the work, stop and send this, in 8 lines or fewer:

1. **Goal:** the line from `goal.json`.
2. **Passes:** what is done and checked.
3. **Still fails:** each failure, and why another round will not fix it.
4. **Decision needed:** one question, with the options.
5. **Default:** what you will do if the user does not answer, and the file you will leave.

## Done means evidence

No claim of done, fixed or correct without proof from this turn. Old runs, "should be fine" and a subagent's own report are not proof.

| Claim | Proof required this turn | Not proof |
|---|---|---|
| The deck is done | `gate.py --verify goal.json` printed VALID after your last edit, and you looked at the render (contact sheet, plus single PNGs for anything that looked wrong) | The script ran without errors; a PASS from before the last edit |
| The job was efficient | `token_audit.py --goal goal.json` TOKENS line in the reply, with each FLAG answered | A feeling that it was quick |
| Research is done | `facts.py facts.json` exits 0, and the reply names what was not checked | Many sources were read |
| The prompt keeps what the user said | The mapping table lists every item from their message, used or dropped with a reason | It reads well |
| The storyline holds | The critic's scores, with each finding applied or rejected with a reason | You re-read it yourself |
| Text fits | No `render-R1`, `R2` or `R3` in the gate, and the PNG agrees | `deck_lint` alone: it estimates |
| Numbers are right | The gate ran with `sources`, and you read the first rows of `<deck>.trace.md` | It was copied carefully; the value stands somewhere in a source |
| Content unchanged (restyle) | Text diff of before and after inventories, every difference explained | Slides look the same |
| A subagent finished | You opened its output file and ran the gate on it | Its reply says done |
| The file is saved | `ls` of the path after writing | The save call returned |

Red flags in your own draft reply: "should", "probably", "looks good" before a check, praise of your own work. Replace each with the evidence or the gap.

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

Large jobs (more than 12 slides, several source files, or several decks) → split per `worker.md`: one subagent per independent section, each with its own generator file. You merge and run the gate on the whole.

Recurring, staged, or multi-worker work → open [`playbooks/orchestration.md`](playbooks/orchestration.md) before scheduling: private state, scoped orders, exact-version approval, evidence receipts and bounded reflection. Existing gate and approval boundaries still apply.

## Scripts

| Command | Does |
|---|---|
| `scripts/render.sh <file> [outdir] [dpi]` (.pptx, .docx or .pdf) | PDF plus one PNG per page and a contact sheet. Uses a private LibreOffice profile so an open LibreOffice does not block it |
| `scripts/deck_lint.py deck.pptx [--mode reading\|speaking] [--slides 2,3] [--safe-bottom 6.75]` | Geometry and structure: off-slide, text overflow from real font metrics, auto-grow boxes, table growth, small text, topic titles, leftover placeholders, workflow text, accent bars, shadows, gradients, palette size, dead space at the bottom. Exit 1 on ERROR |
| `scripts/prose_lint.py <file>` (.pptx, .docx, .md or .txt) | Unslop rules in English and Indonesian. Exit 1 on ERROR |
| `scripts/gate.py goal.json [--no-render] [--reset "reason"]` | The acceptance gate: linters, facts, number trace, slide or page count, content kept, goal lock, render, measured text. PASS with a receipt, FAIL or ESCALATE, with a round count |
| `scripts/gate.py --verify goal.json` | VALID or STALE: is the last PASS still true for the files on disk |
| `scripts/number_trace.py goal.json` | The number trace alone, with every value that still needs a `cited`, `derived` or `planned` entry |
| `scripts/render_check.py deck.pptx deck.pdf` | Text over text, text out of its card, text off the page, measured on the rendered page |
| `evals/selftest.py` | Plants known faults and asserts that the gate refuses them. Run it after any change to `scripts/` |
| `scripts/visuals.py` (import in the generator) | Native editable charts (bar, line, donut, waterfall), big number, progress bar, icon row, process flow, timeline, cropped photo, credit line, status dot |
| `scripts/fetch_assets.py icon-search / icon / image` | Icons from Iconify (Lucide, Tabler, Phosphor, Material; free licenses) as brand-colored PNG; photos and illustrations from Openverse filtered to commercial use, with a contact sheet and credits.json |
| `scripts/learn.py diff / accept / list / check` | Draft vs presented version: measures, slide matching, candidate lessons; saves confirmed lessons to the house style and checks decks against them |
| `scripts/fingerprint.py build / compare` | Measures the decks the user really presented (title length, words per slide, visual and table share, layout repetition) and flags drift in a new deck |
| `scripts/exemplars.py add / list / sheet` | Library of presented slides with why they work, tagged by job, as a contact sheet to adapt from |
| `scripts/token_audit.py [--goal goal.json] [--hours N]` | Reads the local session logs (like ccusage, de-duplicated per request): calls, average context, cost split, subagents, biggest tool results, images; flags E1 to E6 each name the fix |
| `scripts/facts.py facts.json [--goal goal.json] [--footer]` | Checks research rows: source, date, tiers, quote length. Hands on-slide values to the gate and prints footer source lines. Refuses the handoff while any ERROR remains |
| `scripts/extract_pptx.py deck.pptx <outdir>` (or `--titles deck.pptx`) | Slide titles, text, tables, notes and images to `content.json`, `content.md` and `assets/`. The inventory for `restyle`, `convert` and `review` |

Density floors used by `--mode`: reading deck ERROR under 7 pt, WARN under 9 pt. Speaking deck ERROR under 14 pt, WARN under 18 pt. Footers are exempt from the WARN.

Lint text fit is an estimate. LibreOffice substitutes fonts it lacks, so a render can disagree with PowerPoint. When lint and render disagree, say which one you trust and why. Pass `--safe-bottom` from the brand file.

Generator gotchas found in test runs:

- **Theme shadows.** python-pptx shapes carry `effectRef idx="2"`. An empty `effectLst` hides the shadow in PowerPoint, but LibreOffice still draws it. Set every `effectRef` to `idx="0"` before saving, so the QA render matches PowerPoint (lint rule V6).
- **Row heights.** Size a table row by its tallest cell, not only the longest column. Short columns (deadline, proof) wrap first.
- **Indonesian "M" means miliar (billion).** "Rp40 M" is Rp 40 B. Say how you read it in the footer.
- **No hand-written `<p:timing>` XML.** Custom entrance animations injected through python-pptx trap PowerPoint's Back key inside the main sequence, and moving `<p:par>` under the timing root makes PowerPoint ask to repair the file. Use native `<p:transition>` only (child order in `p:sld`: `cSld`, `clrMapOvr`, `transition`). Per-element animation belongs in an HTML deck, or is added by hand in PowerPoint (Animations, Fade).
- **Real logos only.** Never draw a substitute for an organization's logo. Get the official SVG or PNG (the user, or the organization's own site) and make light and dark versions from that file. macOS `qlmanage -t` renders SVG onto opaque white: make the white pixels transparent before placing it on a dark slide.

## Port notes and credits

Kept from poteto-mode: the router shape, triggers in the main file, principles read on demand, one playbook per task, a worker file for subagents, the unslop rule ids, "build the lever", "prove it works", bakeoff prototypes, candor over agreement.

Changed: "never block on the human" became "show a render before overwriting", because a reviewer of executive material usually wants a preview first, and restyles go slide by slide. Cursor model routing and PR shipping were dropped. Lint rules replace prose rules wherever a rule could be checked by a script.

Adopted from other skills: reading and speaking density modes, split-don't-shrink, the three-preview mix and the PPTX extractor idea from frontend-slides (Zara Zhang). One file per recurring format from Anthropic's internal-comms. The evidence table from superpowers' verification-before-completion and the triage from its brainstorming skill (Jesse Vincent). A brand as its own skill from Anthropic's brand-guidelines. Trigger and output evals from Anthropic's skill-creator. The brief playbook uses the four questions of poteto's `sharpen` skill. The goal file, round cap and escalation, and the blind critic follow the worker, goal, loop and orchestrator harness pattern for autonomous agents.

## Writing the reply

Short declarative sentences. Lead with what the user now has: the file path, slide count, and what each slide says. Then what you did not verify (fonts substituted by LibreOffice, numbers marked to confirm). Never hand the user a check you could run.
