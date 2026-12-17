#!/usr/bin/env python3
"""Grade one eval output against its expectations. No judge model.

Usage: check_output.py <case-id> <output file (.pptx or .docx)>
Runs both linters and the content checks from evals.json. Exit 1 on any failure.
"""
import json, re, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parent / "scripts"


def text_of(path):
    if path.suffix == ".pptx":
        from pptx import Presentation
        prs = Presentation(path)
        out = []
        for s in prs.slides:
            for sh in s.shapes:
                if sh.has_text_frame: out.append(sh.text_frame.text)
                elif getattr(sh, "has_table", False) and sh.has_table:
                    out += [c.text for r in sh.table.rows for c in r.cells]
        return len(prs.slides), out
    import docx
    d = docx.Document(path)
    return None, [p.text for p in d.paragraphs if p.text.strip()] + [c.text for t in d.tables for r in t.rows for c in r.cells]


def main():
    case_id, out = sys.argv[1], Path(sys.argv[2])
    case = next(c for c in json.loads((HERE / "evals.json").read_text())["output"] if c["id"] == case_id)
    e = case["expect"]
    fails = []
    n, texts = text_of(out)
    blob = "\n".join(texts)
    if out.suffix == ".pptx":
        if "max_slides" in e and n > e["max_slides"]: fails.append(f"{n} slides > {e['max_slides']}")
        if "min_slides" in e and n < e["min_slides"]: fails.append(f"{n} slides < {e['min_slides']} (should split, not shrink)")
        lint = [sys.executable, str(SCRIPTS / "deck_lint.py"), str(out), "--mode", e.get("mode", "reading")]
        if e.get("lint_clean") and subprocess.run(lint, capture_output=True).returncode: fails.append("deck_lint has ERROR")
    if "max_pages" in e:
        pdf = subprocess.run([str(SCRIPTS / "render.sh"), str(out), str(out.parent / "render")], capture_output=True, text=True)
        pages = len([l for l in pdf.stdout.splitlines() if l.endswith(".png") and "sheet" not in l])
        if pages > e["max_pages"]: fails.append(f"{pages} pages > {e['max_pages']}")
    if e.get("lint_clean") and subprocess.run([sys.executable, str(SCRIPTS / "prose_lint.py"), str(out)], capture_output=True).returncode:
        fails.append("prose_lint has ERROR")
    for m in e.get("must_contain", []):
        if m.lower() not in blob.lower(): fails.append(f"missing fact: {m!r}")
    if e.get("title_has_number") and texts and not re.search(r"\d", " ".join(texts[:3])):
        fails.append("title has no number")
    for m in e.get("first_paragraph_contains", []):
        if texts and m.lower() not in " ".join(texts[:2]).lower(): fails.append(f"opening lacks {m!r}")
    print(f"{case_id}: " + ("PASS" if not fails else "FAIL\n  - " + "\n  - ".join(fails)))
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
