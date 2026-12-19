### Restyle

**Content is frozen. You own visual equivalence of meaning, not of pixels.**

1. **Inventory.** `scripts/extract_pptx.py old.pptx before/` (or `pdftotext -layout` for PDF). `before/content.md` is the content spec.
2. **Goal file.** `goal.json` with `same_content_as` pointing at the old deck. The gate then fails on any text the restyle dropped.
3. **Brand.** Load the target brand file. List the tokens you will use.
4. **Slide 1 only.** Build it, run the gate, show the before and after render side by side. Wait for approval. Most reviewers want to approve one slide before the rest.
5. **Rest.** Build the remaining slides in the same generator.
6. **Content diff.** `scripts/extract_pptx.py new.pptx after/`, then `diff before/content.md after/content.md`. Every difference is either a formatting artifact or a bug. Zero unexplained differences.
7. **Gate.** `gate.py goal.json` prints PASS; look at the sheet, then single PNGs for slides that changed most.
8. Content changes you would recommend go in the reply as a separate numbered list. Do not apply them.

**Reply:** output path, content diff result, proposed content changes (not applied).
