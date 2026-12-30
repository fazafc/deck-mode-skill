### Document

**You own the argument. The format follows from the reader.**

Use the docx skill for Word mechanics, or the docs skill when the user did not name a file format. This playbook decides the content.

1. **Frame.** Reader, the action you want from them, deadline, length ceiling. Default: memo 1 to 2 pages, report body 6 pages plus appendix.
   A guide, SOP or manual: pick one mode and keep to it. Tutorial (learn by doing, each step shows a result), how-to (steps to one goal), reference (facts to look up) or explanation (why). Two modes needed: two documents or two parts, linked. In steps: one instruction per sentence, the condition or warning before the step it guards.
2. **Bottom line up front.** The first paragraph states the conclusion or the ask in 3 sentences or fewer. A busy reader stops there.
3. **Skeleton.** Headings that are sentences, the same rule as slide titles. Read the headings alone in order. They must argue the case.
4. **Fill.** One idea per paragraph, topic sentence first. Tables for anything compared across more than two attributes. Numbers verbatim with sources.
5. **Build.** Generator script with a styles block (fonts, sizes, heading styles, table style). Use real heading styles so the outline and TOC work.
6. **Gate.** `goal.json` with `max_pages` and `must_contain`, then `gate.py goal.json`. Look at every page PNG. Then the critic on the headings, per `references/critic.md`. Check page breaks, orphan headings, table splits.

**Reply:** output path, page count, the bottom line as written, open facts.
