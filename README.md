# deck-mode

A Claude skill for making PowerPoint decks and Word documents that hold up in an executive review. It sets the order of work: storyline first, then brand tokens, then a script that builds the file, then a render and two linters before the work counts as done.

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

## Install

```bash
git clone <this repo> && cp -R deck-mode-skill/skills/deck-mode ~/.claude/skills/
```

The skill loads by itself for deck and document requests, or with `/deck-mode`. It works alongside Anthropic's `pptx` and `docx` skills, which own the file mechanics.

## Scripts

| Command | Does |
|---|---|
| `scripts/render.sh <file> [outdir] [dpi]` | .pptx, .docx or .pdf to PDF, one PNG per page, and a contact sheet. Needs LibreOffice and poppler (`pdftoppm`) |
| `scripts/deck_lint.py deck.pptx` | Off-slide shapes, text overflow measured with the installed font files, auto-grow boxes, table growth, small text, topic titles, leftover placeholders, workflow text, accent bars under titles, shadows, gradients, palette size, and a LibreOffice shadow mismatch. Exit 1 on ERROR |
| `scripts/prose_lint.py <file>` | Unslop rules for .pptx, .docx, .md and .txt, English and Indonesian. Exit 1 on ERROR |

Requirements: Python 3 with `python-pptx`, `python-docx` and Pillow.

## Add your own house style

Put a row in `skills/deck-mode/references/brands.md` that points at a DESIGN.md with your colors, fonts, grid and components. A brand file overrides the skill's visual bans.

## License

MIT. Includes material adapted from pstack, MIT, copyright 2026 Lauren Tan. See [LICENSE](LICENSE).
