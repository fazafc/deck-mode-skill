# Visual bans

Each ban has a replacement. Brand rules override this list: a house style with Arial and a flat white background keeps them.

| Banned | Replace with | Lint |
|---|---|---|
| Accent line or bar under the title | Nothing. Hierarchy comes from size and weight | yes |
| Decorative color strip on a card edge | No strip. Group with whitespace or one panel fill | yes |
| An icon glued to every bullet of a text list | Icons as a component: an icon row or grid where each icon sits over a 2 to 6 word label (references/visuals.md) | no |
| Generic stock photo (handshake, puzzle, lightbulb, people pointing at a screen) | A photo of the real subject (the site, the product, the place), a native chart, or no image | no |
| A slide that is only a table or only bullets, in a deck for showing | The visual that carries the message: chart, big number, icon row, diagram, image (references/visuals.md) | yes, V7 |
| Shadow on every shape | No shadow. Flat objects | yes |
| Evenly distributed palette, 4+ accents | One dominant color plus one sharp accent, greys for the rest | yes, counts fill colors |
| Pie chart with more than 4 slices | Sorted bar chart | no |
| Gradient fills (unless brand) | Solid fills | yes |
| Rounded corner on every box | Square corners, or rounding on one component type only | yes, counts |
| Text on a busy photo | Photo beside text, or a solid panel behind text | no |
| Centered body text | Left-aligned body. Center only titles of section dividers | yes |
| 3D charts, chart borders, heavy gridlines | Flat chart, light value gridlines only, data labels on bars | no |
| Default font with no compensation (rule from the user's anti-slop list) | Any font is fine if hierarchy, line length and tabular numbers are deliberate | no |
| Content past the safe area or off slide | Inside margins, footer zone respected | yes |
| Text below the density floor (reading 9 pt, speaking 18 pt) | Split the slide. See storyline.md, density modes | yes, `--mode` |

Before done, look at the rendered PNG and check this list by eye. The lint catches geometry. It cannot see taste.
