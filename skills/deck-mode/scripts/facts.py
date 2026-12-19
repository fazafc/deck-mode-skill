#!/usr/bin/env python3
"""Check a research facts file and hand its facts to the gate.

Usage: facts.py facts.json                    check rows; exit 1 on ERROR
       facts.py facts.json --goal goal.json   also add every on-slide value to goal.json must_contain
       facts.py facts.json --footer           print one source line per on-slide fact

Row format: references/sources.md.
Checks:
  F1 ERROR  row has no source, or a source with no title or url
  F2 ERROR  on-slide fact with no as_of date
  F3 ERROR  quote over 15 words (copyright: summarize instead)
  F4 ERROR  on-slide fact marked confirmed without one tier-1 or two independent tier-1/2 sources
  F5 WARN   on-slide fact with status single, conflict or unknown (show the caveat on the slide)
  F6 WARN   duplicate id, or two sources with the same url counted as independent
  F7 WARN   tier-2/3 source older than 24 months (tier-1 law and filings do not age out)
  F8 WARN   on-slide fact marked confirmed with no tier-1 source: say the primary was not checked
"""
import json, sys
from datetime import date
from pathlib import Path

STATUSES = {"confirmed", "single", "conflict", "unknown"}


def months_old(d):
    try:
        y, m = int(d[:4]), int(d[5:7]) if len(d) >= 7 else 1
    except ValueError:
        return None
    t = date.today()
    return (t.year - y) * 12 + (t.month - m)


def check(rows):
    out, ids = [], set()
    def add(level, fid, rule, msg): out.append((level, fid, rule, msg))
    for r in rows:
        fid = r.get("id", "?")
        if fid in ids: add("WARN", fid, "F6", "duplicate id")
        ids.add(fid)
        st = r.get("status", "")
        if st not in STATUSES: add("ERROR", fid, "F1", f"status {st!r} not one of {sorted(STATUSES)}")
        srcs = r.get("sources", [])
        if st != "unknown" and not srcs: add("ERROR", fid, "F1", "no source")
        for s in srcs:
            if not s.get("title") or not s.get("url"): add("ERROR", fid, "F1", "source lacks title or url")
            q = s.get("quote", "")
            if q and len(q.split()) > 15: add("ERROR", fid, "F3", f"quote is {len(q.split())} words, max 15")
            age = months_old(s.get("date", ""))
            if age is not None and age > 24 and s.get("tier", 3) != 1: add("WARN", fid, "F7", f"source dated {s['date']}, older than 24 months")
        urls = [s.get("url") for s in srcs]
        if len(urls) != len(set(urls)): add("WARN", fid, "F6", "same url listed twice; counts as one source")
        if r.get("on_slide"):
            if not r.get("as_of"): add("ERROR", fid, "F2", "on-slide fact has no as_of date")
            tiers = [s.get("tier", 3) for s in {s.get("url"): s for s in srcs}.values()]
            strong = tiers.count(1) >= 1 or sum(1 for t in tiers if t in (1, 2)) >= 2
            if st == "confirmed" and not strong:
                add("ERROR", fid, "F4", f"marked confirmed with tiers {tiers}; needs one tier-1 or two tier-1/2")
            if st == "confirmed" and strong and 1 not in tiers:
                add("WARN", fid, "F8", "confirmed from secondary sources only; state on the slide that the primary was not checked")
            if st in ("single", "conflict", "unknown"):
                add("WARN", fid, "F5", f"on slide with status {st}; show the caveat")
    return out


def main():
    if len(sys.argv) < 2: sys.exit(__doc__)
    fp = Path(sys.argv[1])
    rows = json.loads(fp.read_text(encoding="utf-8"))
    found = check(rows)
    for lvl, fid, rule, msg in found: print(f"{lvl:5} {rule} {fid}: {msg}")
    on = [r for r in rows if r.get("on_slide")]
    if "--footer" in sys.argv:
        for r in on:
            s = sorted(r.get("sources", []), key=lambda s: s.get("tier", 3))[:2]
            srcs = "; ".join(f"{x.get('publisher') or x.get('title')} ({x.get('date', 'n.d.')})" for x in s)
            print(f"{r['id']}: {r['claim']}, as of {r.get('as_of', '?')}. Source: {srcs}.")
    e = sum(1 for f in found if f[0] == "ERROR")
    if "--goal" in sys.argv and e:
        print("goal: not updated; fix the ERROR rows first so weak facts never reach a slide")
    elif "--goal" in sys.argv:
        gp = Path(sys.argv[sys.argv.index("--goal") + 1])
        goal = json.loads(gp.read_text()) if gp.exists() else {}
        must = goal.setdefault("must_contain", [])
        added = [r["value"] for r in on if r.get("value") and r["value"] not in must]
        must += added
        gp.write_text(json.dumps(goal, indent=1, ensure_ascii=False))
        print(f"goal: added {len(added)} on-slide values to must_contain in {gp}")
    print(f"-- {len(rows)} facts, {len(on)} on slide, {e} ERROR, {len(found) - e} WARN. Rules: references/sources.md")
    sys.exit(1 if e else 0)


if __name__ == "__main__":
    main()
