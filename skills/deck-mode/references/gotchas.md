# Generator and render gotchas

Read before writing a generator, and when a render looks odd.

Density floors used by `--mode`: reading deck ERROR under 7 pt, WARN under 9 pt. Speaking deck ERROR under 14 pt, WARN under 18 pt. Footers are exempt from the WARN.

Lint text fit is an estimate. LibreOffice substitutes fonts it lacks, so a render can disagree with PowerPoint. When lint and render disagree, say which one you trust and why. Pass `--safe-bottom` from the brand file.

Generator gotchas found in test runs:

- **Theme shadows.** python-pptx shapes carry `effectRef idx="2"`. An empty `effectLst` hides the shadow in PowerPoint, but LibreOffice still draws it. Set every `effectRef` to `idx="0"` before saving, so the QA render matches PowerPoint (lint rule V6).
- **Row heights.** Size a table row by its tallest cell, not only the longest column. Short columns (deadline, proof) wrap first.
- **Indonesian "M" means miliar (billion).** "Rp40 M" is Rp 40 B. Say how you read it in the footer.
- **No hand-written `<p:timing>` XML.** Custom entrance animations injected through python-pptx trap PowerPoint's Back key inside the main sequence, and moving `<p:par>` under the timing root makes PowerPoint ask to repair the file. Use native `<p:transition>` only (child order in `p:sld`: `cSld`, `clrMapOvr`, `transition`). Per-element animation belongs in an HTML deck, or is added by hand in PowerPoint (Animations, Fade).
- **Real logos only.** Never draw a substitute for an organization's logo. Get the official SVG or PNG (the user, or the organization's own site) and make light and dark versions from that file. macOS `qlmanage -t` renders SVG onto opaque white: make the white pixels transparent before placing it on a dark slide.

### Port notes and credits

Kept from poteto-mode: the router shape, triggers in the main file, principles read on demand, one playbook per task, a worker file for subagents, the unslop rule ids, "build the lever", "prove it works", bakeoff prototypes, candor over agreement.

Changed: "never block on the human" became "show a render before overwriting", because a reviewer of executive material usually wants a preview first, and restyles go slide by slide. Cursor model routing and PR shipping were dropped. Lint rules replace prose rules wherever a rule could be checked by a script.

Adopted from other skills: reading and speaking density modes, split-don't-shrink, the three-preview mix and the PPTX extractor idea from frontend-slides (Zara Zhang). One file per recurring format from Anthropic's internal-comms. The evidence table from superpowers' verification-before-completion and the triage from its brainstorming skill (Jesse Vincent). A brand as its own skill from Anthropic's brand-guidelines. Trigger and output evals from Anthropic's skill-creator. The brief playbook uses the four questions of poteto's `sharpen` skill. The goal file, round cap and escalation, and the blind critic follow the worker, goal, loop and orchestrator harness pattern for autonomous agents.

Added 27 Dec 2026 from book-mode: project memory in the user's folder, approvals only in the user's words, locked text, a save command that cannot overwrite, and the second correction becoming a rule.
