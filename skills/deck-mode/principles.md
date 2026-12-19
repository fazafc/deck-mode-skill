# Principles

Each entry: when it applies, then the rule. Ported from poteto-mode's principle library and rewritten for decks and documents. Code-only principles (type discipline, idempotent operations, migrate callers) were dropped. Their document equivalents are folded in where one exists.

## Story

**One slide, one message.** Applies to every slide. The title is a full sentence that states the finding, under 15 words, at most two lines. "Revenue" is a topic. "Revenue grew 12%, all of it from EBIS" is a message. If you cannot write the title, the slide has no reason to exist.

**Answer first.** Applies to the storyline and to every document opening. Lead with the conclusion or the ask. Supports come after, grouped 3 to 5, mutually exclusive and together complete. A reader who stops after the first slide or the first paragraph still has the point.

**Horizontal and vertical logic.** Applies when checking the storyline. Read the titles alone in order: they must form a paragraph that argues the case (horizontal). Read one slide: everything on it must prove its title and nothing else (vertical). Content that proves another title moves there. Content that proves no title is cut.

**Attack the premise.** Applies when the user rejects two drafts for the same reason. Stop polishing. Write down the assumption both drafts share (the audience, the message, the level of detail) and test it with the user in one question.

## Scope

**Laziness protocol.** Applies when sizing the artifact. The smallest artifact that lands the decision wins. Default ceilings: an executive update is 3 slides, a decision memo is 2 pages. Exceeding a ceiling needs a reason you can state.

**Split, don't shrink.** Applies when content overflows. Move it to another slide, the appendix or the speaker notes. Never lower the font below the density floor to fit, and never cut a fact to fit without saying so.

**Subtract before you add.** Applies to every revision. Before adding a slide, bullet, icon or callout, remove one that is not doing work. Appendix is where supporting detail goes, not the main flow.

**Experience first.** Applies when convenience and reader clarity conflict. The reader is the executive in the room, then the person who edits the file next. Choose their clarity: an editable native table over a pasted image, a readable 12 pt over fitting more text.

## Data

**Data as is.** Applies to every number, name and title. Copy from the source verbatim. Derived values (share %, subtotal, growth) state their formula in the footer. Never round differently from the source without saying so. Unknown values get a visible marker.

**Explain the number.** Applies before you put a comparison on a slide. Check that both sides measure the same thing over the same period and unit. A chart whose axes mix periods or units is wrong even if each value is right.

**Model the domain.** Applies when content has categories, owners, status or time. Put it in a structured table in the generator script (a list of dicts), then render from the table. Never scatter the same fact across several hand-written text boxes. One edit in the table updates every slide that shows it.

## Build

**Native and editable.** Applies to every output file. Text, tables, charts and shapes are native objects. Images only for logos, photos, and chart types the format cannot draw. A restyle keeps the user's ability to edit every word.

**Build the lever.** Applies to any artifact with more than a couple of objects. Write the generator script, then run it. Do slide 1 by hand in the script, render it, then extend the pattern. The script lives in the scratch folder and is rerun for every revision.

**Brand tokens before pixels.** Applies before the first shape. Put colors, fonts, sizes and grid positions in one constants block at the top of the generator. No literal hex or inch value outside that block.

**Separate before merging.** Applies to parallel work. Each worker writes its own generator file for its own slides. The lead merges. Two workers never write the same file.

## Verification

**Prove it rendered.** Applies before declaring done. Render to PNG, run both lints, and look: the contact sheet for the whole deck, single PNGs where something looks wrong. "The script ran" is not done. When the render looks wrong, suspect the renderer (font substitution in LibreOffice) before the file, and say which.

**Sequence into verifiable units.** Applies to multi-slide work. Build, render and check slide 1 before slide 2. For a restyle, the user approves slide 1 before the rest.

**Exhaust the design space.** Applies to a layout, chart form or density question with no house precedent. Build 2 or 3 variants of one slide and compare renders side by side. Recommend one, with the reason.

## Meta

**Encode lessons in structure.** Applies when the user corrects the same thing twice. Add a rule to `scripts/deck_lint.py` or `scripts/prose_lint.py`, or a token to the brand file, or a memory. A longer instruction is the last resort.

**Guard the context window.** Every call re-reads the whole conversation, so context size times calls is the bill. Applies to every job, and most to large source material (long PDFs, many MoM files, big spreadsheets). Send extraction to a subagent that returns a structured table, not prose. Keep the table in the main thread.
