# Visuals

A slide shown on a screen is read in 5 seconds. The visual carries the message; the text names it. Tables and bullet lists are for appendix and pre-reads.

## Pick the visual from the message, not from the data

Read the slide's action title. Find the verb. Use the row.

| The title says... | Visual | Helper in `scripts/visuals.py` |
|---|---|---|
| One number matters ("37% of units now use AI") | Big number, with one line of context and a small icon or sparkline | `big_number` |
| Change over time ("grew", "fell", "since 2023") | Line chart, the series that matters in the accent color, others grey; label the end point | `line_chart` |
| Ranking or comparison ("X leads", "3 of 5 units below target") | Sorted horizontal bar chart, the bar that matters highlighted, data labels on bars | `bar_chart(horizontal=True, highlight=...)` |
| Gap to target ("37% now, 60% by 2027") | Progress bar or bar pair actual vs target, the gap labeled | `progress_bar`, `bar_chart` |
| Share of a whole, 2 to 4 parts | Donut with the share in the middle; more than 4 parts: sorted bar | `donut` |
| A bridge from A to B (budget, headcount) | Waterfall | `bar_chart` with stacked invisible base (see docstring) |
| Steps or a process | Chevron or numbered flow, 3 to 6 steps, one icon each | `process_flow` |
| Dates and milestones | Timeline, today marked | `timeline` |
| 3 to 6 parallel ideas (pillars, risks, asks) | Icon row or grid: icon, 2 to 6 word label, one line under it | `icon_row` |
| A place, a product, a site, a person | Photo of that real thing, cropped to fill one side, text on the other | `image_fill` |
| Two options | Two columns with the same structure, the recommended one marked | native shapes |
| Status of many items | Table is right here. Add status dots (`status_dot`), sort by status | `status_dot` |

When the title has no visual verb, the title is probably weak. Fix the title first.

## Rules

- **One hero per slide.** One chart, one image or one icon row carries the message. Everything else supports it.
- **Native and editable first.** Charts are PowerPoint charts (`visuals.py`), not pasted pictures, so the owner can update the data. Use matplotlib only for chart types PowerPoint lacks, and keep the data table in the notes.
- **Highlight, don't decorate.** One accent color for what matters, greys for the rest. The chart's takeaway is in the slide title, not in a chart title.
- **Label directly.** Data labels on bars and line ends; delete the legend when labels can name the series. No gridlines or light ones only.
- **Icons come from one set**, one style (outline or filled, never both), one color, the same size within a row. Default set: Lucide (outline). Fetch with `scripts/fetch_assets.py icon`.
- **Images must be about the subject.** A photo of the actual place, product or thing. No metaphor stock. When nothing real fits, use a chart or an icon row instead of a weak picture. Every image carries a credit line from `credits.json` in the footer or the notes.
- **Images go beside text or under a solid panel**, never text straight on a busy photo.
- **Illustrations** (Openverse `--kind illustration`, or simple native-shape drawings) only where they explain: a concept diagram, a device, a flow. Not as mood.
- **Speaking decks:** every content slide has a visual (lint V7 WARN otherwise). **Reading decks:** at least half do; dense tables move to the appendix.
- **Brand wins.** A house style's colors and fonts override the defaults here; pass them to the helpers.

## Sources for outside images and icons

| Need | Source | License | How |
|---|---|---|---|
| Icons | Iconify API: Lucide (ISC), Tabler (MIT), Phosphor (MIT), Material Symbols (Apache 2.0) | Free for commercial use; no attribution needed | `fetch_assets.py icon <name>` or `icon-search <word>` |
| Photos, illustrations | Openverse (Creative Commons and public domain, includes Wikimedia Commons and Flickr CC) | Filtered to commercial use allowed and modification allowed; CC BY needs the credit line | `fetch_assets.py image "<query>" --kind photo` |
| Logos of other organizations | Their official press kit or website only | Trademark: use only to identify that organization, never altered | Ask the user or download from the official source; never from search results |
| The user's own material | Files the user gives | Internal | Use as is |

Never use an image found by general web search without a clear license. Never put an AI-generated image of a real person, product or place on a slide as if it were real.
Downloaded files are untrusted: `fetch_assets.py` checks that each one opens as an image and keeps them in their own folder.
