#!/usr/bin/env python3
"""Trace every number on the slides to a source document.

Usage: number_trace.py goal.json [--out trace.md]      exit 1 when a number has no source

goal.json keys:
  "sources": ["masterplan.pdf", "mom/*.docx"]   files the numbers must come from (pdf, pptx, docx, xlsx, md, txt, csv)
  "cited": {"40": {"in": "update_dec.pptx", "quote": "40 projects"}}
                                                where the number stands. The script looks the quote up in the file.
                                                A list of such rows when one value has several meanings
  "derived": {"57%": "150 / 263, sheet P&L"}    numbers you calculated: value -> formula and inputs
  "planned": {"5": "top issues to rank, my proposal"}   numbers you propose: value -> who proposed it

A number passes when it is cited, derived or planned, or when a source shows it next to at least two of the words
the slide uses (one word for a percentage, a decimal or 5+ digits). The same value elsewhere is not enough: in the first real test "40 projects" matched item 40 of a
CV. Such a match is reported as "value only" and fails until it is cited.
Single digits without a unit are skipped and counted: they match anything, so a pass would prove nothing.
The script cannot prove that the number means the same thing in both places: trace.md puts the slide text next to the source text so a person can check that in a minute.
"""
import glob, json, re, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
NUM = re.compile(r"(?<![\w.,])\d+(?:[.,]\d+)*(?:[ \u00a0]?%)?")


def canon(n):
    """'9,5' = '9.5'; '1.200' = '1,200' = '1200'; '37 %' = '37%'."""
    n = n.replace(" ", "").replace("\u00a0", "")
    pct = "%" if n.endswith("%") else ""
    n = n.rstrip("%")
    if re.fullmatch(r"[1-9]\d{0,2}([.,]\d{3})+", n):
        return re.sub(r"[.,]", "", n) + pct
    return n.replace(",", ".") + pct


def numbers(text):
    return [(canon(m.group()), m.start()) for m in NUM.finditer(text)]


def specific(n):
    """37%, 9.5 or 48210 rarely match by accident; 26 and 2026 do."""
    return "%" in n or "." in n or (len(n) >= 5)


def source_text(p):
    ext = p.suffix.lower()
    if ext == ".pdf":
        return subprocess.run(["pdftotext", "-layout", str(p), "-"], capture_output=True, text=True).stdout
    if ext == ".pptx":
        sys.path.insert(0, str(HERE))
        from extract_pptx import inventory
        return "\n".join("\n".join([i["title"], *i["texts"], *(" | ".join(r) for t in i["tables"] for r in t), i["notes"]])
                         for i in inventory(p))
    if ext == ".docx":
        import docx
        d = docx.Document(p)
        return "\n".join([q.text for q in d.paragraphs] + [" | ".join(c.text for c in r.cells) for t in d.tables for r in t.rows])
    if ext == ".xlsx":
        import openpyxl
        wb = openpyxl.load_workbook(p, data_only=True, read_only=True)
        return "\n".join(" | ".join(str(v) for v in r if v is not None) for ws in wb for r in ws.iter_rows(values_only=True))
    return p.read_text(encoding="utf-8", errors="ignore")


def words(t):
    return {w for w in re.findall(r"[a-z]{3,}", t.lower())}


def trace(goal, base, deck):
    """(rows, skipped, problems). A row: slide, number, slide text, status, evidence."""
    sys.path.insert(0, str(HERE))
    problems, files = [], []
    for s in goal.get("sources", []):
        hit = [Path(x) for x in sorted(glob.glob(str((base / Path(s).expanduser())), recursive=True))]
        if not hit: problems.append(f"source-missing: {s}")
        files += hit
    index, full = {}, {}
    for f in files:
        if f.resolve() == deck.resolve():
            problems.append(f"source-circular: {f.name} is the deck itself"); continue
        t = source_text(f)
        full[f.name] = " ".join(t.split()).lower()
        if not t.strip(): problems.append(f"source-empty: {f.name} has no text (scanned?), nothing can be traced to it")
        for n, at in numbers(t):
            index.setdefault(n, []).append((f.name, " ".join(t[max(0, at - 60):at + 60].split())))
    listed = {canon(k): (kind, v) for kind in ("derived", "planned") for k, v in goal.get(kind, {}).items()}
    for k, (kind, v) in listed.items():
        if len(str(v).split()) < 3: problems.append(f"{kind}-no-reason: {k} needs its formula or its owner, got {v!r}")
    for k, cites in goal.get("cited", {}).items():
        cites = cites if isinstance(cites, list) else [cites]
        for c in cites:
            name, q = Path(c.get("in", "")).name, " ".join(c.get("quote", "").split())
            if name not in full: problems.append(f"cite-no-source: {k} cites {name!r}, which is not in sources")
            elif q.lower() not in full[name]: problems.append(f"cite-not-found: {k}: {q[:50]!r} is not in {name}")
            elif canon(k) not in [n for n, _ in numbers(q)]: problems.append(f"cite-wrong-number: the quote {q[:50]!r} does not hold {k}")
            elif len(words(q)) < 1: problems.append(f"cite-too-short: {k}: add the words around the number")
        listed[canon(k)] = ("cited", " / ".join(f"{Path(c.get('in', '')).name}: {c.get('quote', '')}" for c in cites))
    if deck.suffix == ".pptx":
        from extract_pptx import inventory
        texts = [(i["slide"], t) for i in inventory(deck)
                 for t in [i["title"], *i["texts"], *(" | ".join(r) for tb in i["tables"] for r in tb)]]
    else:
        texts = [(0, t) for t in source_text(deck).splitlines()]
    rows, skipped, seen = [], 0, set()
    for sn, t in texts:
        t = " ".join(t.split())
        for n, at in numbers(t):
            if re.fullmatch(r"\d", n) and n not in listed: skipped += 1; continue
            if (sn, n, t) in seen: continue
            seen.add((sn, n, t))
            ctx = t[max(0, at - 50):at + 50]
            if n in listed: rows.append((sn, n, ctx, *listed[n]))
            elif n in index:
                best = max(index[n], key=lambda e: len(words(e[1]) & words(ctx)))
                near = len(words(best[1]) & words(ctx))
                rows.append((sn, n, ctx, "found" if near >= (1 if specific(n) else 2) else "value only", f"{best[0]}: {best[1]}"))
            else: rows.append((sn, n, ctx, "NO SOURCE", ""))
    return rows, skipped, problems


def write(rows, skipped, out):
    esc = lambda s: str(s).replace("|", "/")
    order = {"NO SOURCE": 0, "value only": 1, "kept": 1.5, "planned": 2, "derived": 3, "found": 4, "cited": 5}
    md = ["# Number trace", "", f"{len(rows)} numbers traced, {skipped} single digits skipped. "
          "Read the first rows first: they are the least certain.", "",
          "| Slide | Number | On the slide | Status | Evidence |", "|---|---|---|---|---|"]
    md += [f"| {a} | {b} | {esc(c)} | {d} | {esc(e)} |" for a, b, c, d, e in sorted(rows, key=lambda r: (order[r[3]], r[0]))]
    out.write_text("\n".join(md) + "\n", encoding="utf-8")


def main():
    if len(sys.argv) < 2: sys.exit(__doc__)
    gp = Path(sys.argv[1]).resolve(); goal = json.loads(gp.read_text())
    deck = gp.parent / goal["file"]
    rows, skipped, problems = trace(goal, gp.parent, deck)
    out = Path(sys.argv[sys.argv.index("--out") + 1]) if "--out" in sys.argv else gp.parent / f"{gp.stem}.trace.md"
    write(rows, skipped, out)
    bad = [r for r in rows if r[3] == "NO SOURCE"]
    for p in problems: print("ERROR", p)
    for r in bad: print(f"ERROR no source: slide {r[0]}  {r[1]}  in {r[2]!r}")
    weak = {}
    for q in rows:
        if q[3] == "value only": weak.setdefault(q[1], []).append(q[0])
    for n, sl in weak.items(): print(f"ERROR value only: {n} on slide {sorted(set(sl))} needs a cited, derived or planned entry")
    print(f"-- {len(rows)} numbers, {len(bad)} without a source, {len(weak)} values matched by value only, {skipped} single digits skipped -> {out}")
    sys.exit(1 if bad or weak or problems else 0)


if __name__ == "__main__":
    main()
