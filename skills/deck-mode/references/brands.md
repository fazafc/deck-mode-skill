# Brands

Look up the audience here first. A brand file wins over this skill's visual bans. Add one row per house style you use.

| Audience or request | Brand source | Notes |
|---|---|---|
| Example: your CEO's decks | `~/path/to/House-Style/DESIGN.md` plus a reference build script | Font, the two main colors, any hard rules such as "titles on one line" |
| Example: a recurring format, such as a 3-slide weekly update | A memory or a short spec file | Slide count, table columns, what counts as evidence |
| No brand given | Pick one dominant color and one accent from the organization if known, else navy plus one warm accent. Arial or Calibri for fit-safe rendering | State the choice in the reply |

## Adding a brand

When the user approves a new style, write a DESIGN.md next to its reference deck with: canvas, grid positions, color tokens with usage, type scale, components, checklist. Add a row here. This is how a correction becomes structure.

## A house style that learns

A house-style folder (for example `~/.claude/skills/<name>/`) can hold, next to DESIGN.md:

| File | Made by | Used by |
|---|---|---|
| `lessons.json`, `lessons.md` | `learn.py accept` after a debrief the user confirmed | The storyline step (read), the gate (`style_dir`: measurable lessons) |
| `fingerprint.json` | `fingerprint.py build` over presented decks only | The gate (`style_dir`: drift), replacing the generic title rule |
| `exemplars/` (`index.json`, `png/`, `README.md`) | `exemplars.py add` | The layout map: each slide adapts one exemplar |

All three are private material. Keep them out of public repositories.

## Token block template

Every generator starts with this block and uses no literal outside it.

```python
# --- brand tokens ---
W, H = 13.333, 7.5          # inches, 16:9
M = 0.5                     # side margin
SAFE_BOTTOM = 6.75          # content ends here, footer below
FONT = "Arial"
C = dict(primary="C00000", dark="1B2232", ink="222222", grey="6B6B6B", panel="F2F2F2")
SIZE = dict(title=24, subtitle=14, body=12, table=10, footer=8)
```
