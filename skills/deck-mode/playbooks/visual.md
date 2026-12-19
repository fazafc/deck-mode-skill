### Visual pass: make the deck show, not tell

**You own the choice of visual for each slide. The helpers draw it. The render decides.**

Run this after the storyline is set and before the first build, for every deck that will be shown on a screen, and whenever the user says the deck is too text-heavy, "cuma tabel", "kurang visual", or "kayak dokumen".

1. **Visual map.** For each slide, next to its action title, write the visual from the table in `references/visuals.md` and the one thing it highlights. Example: `S2 "3 of 5 units below target" -> sorted bar, highlight the 3 below target in accent, target line`. A slide that gets "table" or "bullets" must say why (status of many items, appendix, pre-read).
2. **Data for every chart.** Put the numbers in the generator script as plain lists, traced to source like any fact. A chart without traced data is not drawn.
3. **Assets.** Make one folder `assets/` next to the deck.
   - Icons: `fetch_assets.py icon-search <word>` to find names, then `fetch_assets.py icon <set:name> ... --color <brand hex> --out assets/icons`. One set, one style for the whole deck.
   - Images: `fetch_assets.py image "<specific query>" --kind photo --n 6 --out assets/img`. Open the contact sheet it writes, pick by eye, and reject anything generic. Specific queries win: "Jakarta MRT station", not "transport".
   - Credits: `assets/img/credits.json` holds the attribution line for each image. Put it in the slide footer (small, grey) or the notes.
4. **Build** with `scripts/visuals.py` helpers inside the generator (`from visuals import *` after adding the scripts folder to `sys.path`). Pass the brand colors and font from the house style.
5. **Gate** with `"min_visual_ratio"` in goal.json (speaking decks: 1.0 on content slides; reading decks: 0.5). Lint V7 lists the slides with no visual.
6. **Look.** Contact sheet first, then the single PNG of any slide where something looks off. Check: the highlighted thing is what the title says; nothing is decoration; icons are the same size and style; photos are sharp and not stretched; the credit line is there.

Before choosing visuals for a high-stakes deck, a bakeoff (`playbooks/bakeoff.md`) of the 2 hardest slides is worth it: one chart-led, one image-led, one icon-led.

**Reply:** the visual map (slide, title, visual), the asset credits, and the gate line.
