### Restyle

**Content is frozen. You own visual equivalence of meaning, not of pixels.**

1. **Inventory.** Extract every slide's text, tables and numbers (pptx skill `slide_text.py`, or `pdftotext -layout` for PDF). Save as `inventory_before.md`. This is the content spec.
2. **Brand.** Load the target brand file. List the tokens you will use.
3. **Slide 1 only.** Build it, run the gate, show the before and after render side by side. Wait for approval. Most reviewers want to approve one slide before the rest.
4. **Rest.** Build the remaining slides in the same generator.
5. **Content diff.** Extract text from the new deck as `inventory_after.md` and diff against before. Every difference is either a formatting artifact or a bug. Zero unexplained differences.
6. **Gate.** Full render, both lints, look at every PNG.
7. Content changes you would recommend go in the reply as a separate numbered list. Do not apply them.

**Reply:** output path, content diff result, proposed content changes (not applied).
