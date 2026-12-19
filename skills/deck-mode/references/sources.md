# Sources

## Tiers

| Tier | What | Examples | Use |
|---|---|---|---|
| 1 | Primary and official | Regulations and official gazettes, statistics offices, central banks, company filings and annual reports, standards bodies, the original study or dataset, the organization's own announcement | One tier-1 source is enough for a slide number |
| 2 | Reputable secondary with method | Major analyst firms with stated method, peer-reviewed reviews, established business press quoting a named primary source | Needs a second independent source for a slide number |
| 3 | Everything else | Blogs, vendor marketing, press releases about the vendor's own market size, forums, AI-generated summaries, undated pages | Leads only. Follow them back to a tier-1 or tier-2 source, or leave the claim out |

## Rules

- Prefer the newest tier-1 source inside the time window. Note when a newer tier-2 number contradicts an older tier-1 one.
- Market-size numbers from a vendor about its own market are tier 3.
- Record the date the number refers to (`as_of`), not only the publish date.
- Same number in five articles that all cite one report is one source: cite the report.
- A claim about what a law, regulation, filing or study says needs that document itself. Summaries by law firms or the press confirm the claim only when the primary cannot be reached, and the slide then says the primary text was not checked (`facts.py` rule F8).
- Laws, regulations and filings do not go stale with age while they are in force. Age warnings apply to secondary sources.
- Internal documents the user gave (MoM, decks, spreadsheets) count as tier 1 for internal facts. Cite file and location (page, slide, MoM item, timestamp).

## facts.json row

```json
{
  "id": "F03",
  "claim": "Indonesian data center capacity in 2025",
  "value": "1.2", "unit": "GW", "as_of": "2025-12",
  "status": "confirmed",
  "on_slide": true,
  "sources": [
    {"title": "...", "publisher": "...", "url": "https://... or file path and location", "date": "2026-03-10", "tier": 1, "quote": "under 15 words"}
  ],
  "note": "optional: method, scope, caveat"
}
```

`status` is one of: `confirmed` (meets the triangulation rule), `single` (one tier-2 or tier-3 source), `conflict` (sources disagree; list all values in `note`), `unknown` (searched, not found).
