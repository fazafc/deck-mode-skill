---
name: deck-mode
description: Operating mode for producing decks and documents that read as human-made and survive executive review. Storyline before slides, brand tokens before pixels, scripts that build and lint the file, render-and-look before done. Use whenever creating, restyling, converting, reviewing or editing a PowerPoint deck, slide, one-pager, memo, report, brief or Word document, and for /deck-mode. Load alongside the pptx or docx skill, which own file mechanics.
---

# Deck mode

A port of poteto-mode (cursor/plugins, pstack) to document work. Poteto-mode is a router: a short list of triggers, a library of principles read on demand, playbooks per task type, and one worker file every subagent reads. This skill keeps that shape and swaps code for decks and documents.

Paths below are relative to this folder: `~/.claude/skills/deck-mode/`.

## Non-negotiables

These triggers fire every time. The principles in `principles.md` explain each one.

- **First message** → restate the audience, the one decision or message the artifact must land, and the smallest artifact that lands it (slide count, page count). Then proceed.
- **Before any slide** → write the storyline per `references/storyline.md`: one action title per slide, read top to bottom as a paragraph. No storyline, no build.
- **Before any pixel** → pick the brand per `references/brands.md`. A named brand or a house style in `references/brands.md` wins over everything in this skill.
- **Every number on a slide** → trace it to a source line. Derived numbers name their formula in the footer. A number with no source is marked `perlu dikonfirmasi` / `to confirm`, never invented.
- **Building** → write a generator script in a scratch folder (python-pptx or pptxgenjs per the pptx skill, python-docx or docx-js per the docx skill). Never hand-place 30 shapes in a chat turn. The script is the artifact the next revision reruns.
- **After every build** → run the gate: `scripts/render.sh` then `scripts/deck_lint.py` then `scripts/prose_lint.py`, then open the PNGs and look. Fix in the generator, rerun, repeat until clean.
- **Prose, the reply included** → `references/unslop.md`. For Indonesian text, `scripts/prose_lint.py` covers the common tells.
- **Visual choices** → `references/visual-bans.md`. Brand rules override bans.
- **Open design question** (layout, density, chart form) → build 2 or 3 variants of one slide per `playbooks/bakeoff.md` and show them, instead of asking in prose.
- **Restyle or conversion** → content is frozen. Change it only as a separate, labeled proposal.
- **Subagents** → the first line of every brief is `Read ~/.claude/skills/deck-mode/worker.md before anything else.`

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
9. **Encode lessons in structure.** A correction the user gives twice becomes a lint rule or a brand token, not a longer prompt.
10. **Reader load.** Count what the eye must parse. Fewer boxes, fewer colors, fewer fonts.

## Autonomy

**Proceed without asking** on anything reversible: drafts, scratch scripts, renders, variants, file names in a scratch folder.

**Pause and show a render** before you overwrite a user file, finalize a restyle, or move past slide 1 of a restyle the user wants done in stages.

**Ask** only for facts no file or tool can give: a person's title, a number missing from the source, which of two conflicting sources wins. Ask once, batched, with your default stated.

**No is an acceptable answer.** If a requested slide adds no information, say so and propose the cut. Agreement is not the default.

## Playbooks

Match the task, open `playbooks/<name>.md`, and copy its steps into the task list.

| Task | Playbook |
|---|---|
| New deck from a brief, notes, MoM or data | `new-deck` |
| New Word document, memo, report, brief, one-pager | `document` |
| Change template or style, keep content | `restyle` |
| PDF, image or old deck into editable PPTX | `convert` |
| Edit specific slides of an existing deck | `edit` |
| Critique a deck or document without changing it | `review` |
| Open layout or chart question | `bakeoff` |

Large jobs (more than 12 slides, several source files, or several decks) → split per `worker.md`: one subagent per independent section, each with its own generator file. You merge and run the gate on the whole.

## Scripts

| Command | Does |
|---|---|
| `scripts/render.sh <file> [outdir] [dpi]` (.pptx, .docx or .pdf) | PDF plus one PNG per page and a contact sheet. Uses a private LibreOffice profile so an open LibreOffice does not block it |
| `scripts/deck_lint.py deck.pptx [--slides 2,3] [--safe-bottom 6.75] [--min-pt 7] [--warn-pt 9]` | Geometry and structure: off-slide, text overflow from real font metrics, auto-grow boxes, table growth, small text, topic titles, leftover placeholders, workflow text, accent bars, shadows, gradients, palette size. Exit 1 on ERROR |
| `scripts/prose_lint.py <file>` (.pptx, .docx, .md or .txt) | Unslop rules in English and Indonesian. Exit 1 on ERROR |

Lint text fit is an estimate. LibreOffice substitutes fonts it lacks, so a render can disagree with PowerPoint. When lint and render disagree, say which one you trust and why. Pass `--safe-bottom` from the brand file.

Generator gotchas found in test runs:

- **Theme shadows.** python-pptx shapes carry `effectRef idx="2"`. An empty `effectLst` hides the shadow in PowerPoint, but LibreOffice still draws it. Set every `effectRef` to `idx="0"` before saving, so the QA render matches PowerPoint (lint rule V6).
- **Row heights.** Size a table row by its tallest cell, not only the longest column. Short columns (deadline, proof) wrap first.
- **Indonesian "M" means miliar (billion).** "Rp399 M" is Rp 399 B. Say how you read it in the footer.

## Port notes

Kept from poteto-mode: the router shape, triggers in the main file, principles read on demand, one playbook per task, a worker file for subagents, the unslop rule ids, "build the lever", "prove it works", bakeoff prototypes, candor over agreement.

Changed: "never block on the human" became "show a render before overwriting", because a reviewer of executive material usually wants a preview first, and restyles go slide by slide. Cursor model routing and PR shipping were dropped. Lint rules replace prose rules wherever a rule could be checked by a script.

## Writing the reply

Short declarative sentences. Lead with what the user now has: the file path, slide count, and what each slide says. Then what you did not verify (fonts substituted by LibreOffice, numbers marked to confirm). Never hand the user a check you could run.
