#!/usr/bin/env python3
"""After a fact changed: where does the old value still stand?

Usage: blast.py "<old value>" <file or folder> [more files]      exit 1 when the old value is still somewhere
       blast.py "37%" deck.pptx memo.docx plan.xlsx

Looks where a read of the slides stops: speaker notes, chart data and the workbook inside the chart, grouped shapes,
tables, comments, headers. Reads pptx, docx, xlsx, pdf, md, txt, csv. Hidden slides are included and named.
Numbers match by value: "37 %" = "37%", "1.200" = "1,200", and 37% also finds 0.37 in chart or sheet data.
A hit is not always a fault ("up from 37%" is right). Read each one, then fix it or say why it stays.
Not seen: text inside pictures, and values calculated from the old one (totals, shares, growth). Recalculate those yourself.
"""
import io, re, sys
from pathlib import Path
from xml.etree import ElementTree as ET

sys.path.insert(0, str(Path(__file__).resolve().parent))
from number_trace import NUM, canon, numbers, source_text

READS = {".pptx", ".docx", ".xlsx", ".pdf", ".md", ".txt", ".csv"}
local = lambda e: e.tag.rsplit("}", 1)[-1] if isinstance(e.tag, str) else ""


def matcher(old):
    """(text, is_data) -> bool"""
    old = " ".join(old.split())
    if NUM.fullmatch(old):
        want = canon(old)
        share = float(want[:-1]) / 100 if re.fullmatch(r"\d+(\.\d+)?%", want) else None
        def hit(t, data):
            if any(n == want for n, _ in numbers(t)): return True
            if data and share is not None:
                try: return abs(float(t) - share) < 1e-9
                except ValueError: pass
            return False
        return hit
    pat = re.compile(r"(?<!\w)" + r"\s+".join(map(re.escape, old.split())) + r"(?!\w)", re.I)
    return lambda t, data: bool(pat.search(t))


def xml_lines(blob):
    """(text, is_data) per paragraph and per chart value."""
    root = ET.fromstring(blob)
    for e in root.iter():
        if local(e) == "p":
            t = "".join((x.text or "") if local(x) == "t" else " " if local(x) in ("br", "tab") else "" for x in e.iter())
            if t.strip(): yield t, False
        elif local(e) == "v" and e.text: yield e.text, True


def sheet_lines(f):
    import openpyxl
    for ws in openpyxl.load_workbook(f, data_only=True, read_only=True):
        for r in ws.iter_rows():
            for c in r:
                if c.value is not None: yield f"{ws.title}!{c.coordinate}", str(c.value), not isinstance(c.value, str)


def part_lines(part, where, seen):
    """Walk a slide or document part and everything it points to, except other slides and layouts."""
    if part.partname in seen: return
    seen.add(part.partname)
    name = str(part.partname)
    kind = next((k for k in ("notes", "comment", "chart", "diagram", "header", "footer", "footnote") if k in name.lower()), "")
    at = f"{where}, {kind}" if kind else where
    if name.endswith(".xlsx"):
        for cell, t, data in sheet_lines(io.BytesIO(part.blob)): yield f"{where}, chart workbook {cell}", t, data
        return
    if name.endswith(".xml"):
        for t, data in xml_lines(part.blob): yield at, t, data
    for rel in part.rels.values():
        if rel.is_external: continue
        kind = rel.reltype.rsplit("/", 1)[-1]
        if kind in ("slide", "slideLayout", "slideMaster", "notesMaster", "theme", "styles", "settings", "image"): continue
        yield from part_lines(rel.target_part, where, seen)


def lines(p):
    ext = p.suffix.lower()
    if ext == ".pptx":
        from pptx import Presentation
        for n, s in enumerate(Presentation(p).slides, 1):
            yield from part_lines(s.part, f"slide {n}" + (" (hidden)" if s._element.get("show") == "0" else ""), set())
    elif ext == ".docx":
        import docx
        yield from part_lines(docx.Document(p).part, "document", set())
    elif ext == ".xlsx": yield from sheet_lines(p)
    else:
        for n, t in enumerate(source_text(p).splitlines(), 1): yield f"line {n}", t, False


def main():
    if len(sys.argv) < 3 or not sys.argv[1].strip(): sys.exit(__doc__)
    hit, files = matcher(sys.argv[1]), []
    for a in map(Path, sys.argv[2:]):
        if not a.exists(): sys.exit(f"not found: {a}")
        files += sorted(x for x in a.rglob("*") if x.suffix.lower() in READS and not x.name.startswith("~$")) if a.is_dir() else [a]
    if not files: sys.exit("no readable files given")
    found = failed = 0
    for f in files:
        try: rows = list(dict.fromkeys((w, " ".join(t.split())) for w, t, d in lines(f) if hit(t, d)))
        except Exception as e: failed += 1; print(f"NOT CHECKED {f.name}: {type(e).__name__} {e}"); continue
        found += len(rows)
        for w, t in rows: print(f"STILL {f.name}, {w}: {t[:140]}")
    print(f"-- {sys.argv[1]!r}: {found} left in {len(files) - failed} files, {failed} not checked. Pictures and calculated values are not seen.")
    sys.exit(1 if found or failed else 0)


if __name__ == "__main__":
    main()
