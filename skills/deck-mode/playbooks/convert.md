### Convert to editable PPTX

**The source is the spec. Output is native objects, never a screenshot pasted on a slide.**

1. **Render the source.** PDF: `pdftoppm -r 110 -png`. Old deck: `scripts/render.sh`. Keep these PNGs as the baseline.
2. **Extract.** `pdftotext -layout` per page for PDF. For a deck, `scripts/extract_pptx.py old.pptx src/`: text, tables cell by cell, notes, and images saved to `src/assets/` for reuse. Tables go into lists in the generator.
3. **Map.** For each page, list its objects: title, text blocks, tables, charts, logos. Charts become native charts with the source values. If the values are not readable from the source, mark the chart `[data perlu dikonfirmasi]` and ask.
4. **Slide 1 by hand,** then extend per `new-deck` steps 5 and 6.
5. **Compare.** Put source PNG and output PNG side by side for every page. Check every number and label is present.
6. **Gate.** `goal.json` with `must_contain` listing every number in the source, then `gate.py goal.json`. Every PNG viewed.

**Reply:** output path, pages converted, objects that stayed images and why, values to confirm.
