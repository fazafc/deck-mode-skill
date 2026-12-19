#!/usr/bin/env python3
"""Grade one eval output against its expectations, using the same gate as real work. No judge model.

Usage: check_output.py <case-id> <output file (.pptx, .docx, or .md for prompt briefs)>
Exit 1 on any failure.
"""
import json, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))
from gate import check, texts_of


def main():
    case_id, out = sys.argv[1], Path(sys.argv[2]).resolve()
    case = next(c for c in json.loads((HERE / "evals.json").read_text())["output"] if c["id"] == case_id)
    e = case["expect"]
    if out.suffix in (".md", ".txt"):  # prompt briefs: facts kept, template present
        text = out.read_text(encoding="utf-8").lower()
        fails = [f"missing: {m!r}" for m in e.get("must_contain", []) if m.lower() not in text]
        print(f"{case_id}: " + ("PASS" if not fails else "FAIL\n  - " + "\n  - ".join(fails)))
        sys.exit(1 if fails else 0)
    goal = {k: v for k, v in e.items() if k in ("mode", "max_slides", "min_slides", "max_pages", "must_contain", "min_visual_ratio")}
    goal["file"] = str(out)
    fails, _ = check(goal, out.parent, render="max_pages" in e)
    _, titles, items = texts_of(out)
    if e.get("title_has_number") and not any(re.search(r"\d", t) for t in titles[:1] or items[:3]):
        fails.append("title-number: the title has no number")
    for m in e.get("first_paragraph_contains", []):
        if items and m.lower() not in " ".join(items[:2]).lower():
            fails.append(f"opening: first lines lack {m!r}")
    print(f"{case_id}: " + ("PASS" if not fails else "FAIL\n  - " + "\n  - ".join(fails)))
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
