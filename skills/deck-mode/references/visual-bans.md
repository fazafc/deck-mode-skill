# Visual bans

Each ban has a replacement. Brand rules override this list: a house style with Arial and a flat white background keeps them.

| Banned | Replace with | Lint |
|---|---|---|
| Accent line or bar under the title | Nothing. Hierarchy comes from size and weight | yes |
| Decorative color strip on a card edge | No strip. Group with whitespace or one panel fill | yes |
| One icon per bullet | No icons, or one icon for the slide's key idea | no |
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
