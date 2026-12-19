#!/usr/bin/env python3
"""Exemplar library: slides the user really presented, kept as pictures with a note on why they work.

Usage:
  exemplars.py add deck.pptx --slides 3,5 --why "one claim, one picture, owner named" --tags opening,ask --lib DIR [--pngs RENDER_DIR]
  exemplars.py list --lib DIR [--tag ask]
  exemplars.py sheet --lib DIR [--tag ask] [--out sheet.png]     contact sheet to look at before designing

Before laying out a slide, pick the exemplar closest to its job (opening, ask, timeline, comparison, numbers,
org, closing...) and adapt its structure: the reference decides the composition, the content decides the words.
Only add slides that were presented or approved. Each entry records source, slide, title, tags, why, and the
measured kind of visual. The library is private brand material: keep it in the house-style folder, never in a public repo.
"""
import argparse, json, shutil, subprocess, sys, tempfile
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from deckstats import slide_stats


def index(lib):
    p = Path(lib) / "index.json"
    return p, (json.loads(p.read_text()) if p.exists() else [])


def add(a):
    lib = Path(a.lib); (lib / "png").mkdir(parents=True, exist_ok=True)
    p, idx = index(lib)
    want = [int(x) for x in a.slides.split(",")]
    stats = {s["slide"]: s for s in slide_stats(a.deck)}
    with tempfile.TemporaryDirectory() as td:
        rd = Path(a.pngs) if a.pngs else Path(td)
        if not a.pngs:
            r = subprocess.run([str(HERE / "render.sh"), a.deck, td, "110"], capture_output=True, text=True)
        pngs = sorted([x for x in rd.glob("*-*.png") if x.stem.rsplit("-", 1)[1].isdigit()], key=lambda x: int(x.stem.rsplit("-", 1)[1]))
        if not pngs: sys.exit(f"no slide PNGs in {rd}")
        for n in want:
            if n > len(pngs): print(f"skip slide {n}: deck has {len(pngs)}"); continue
            eid = f"E{len(idx) + 1:03d}"
            dest = lib / "png" / f"{eid}.png"; shutil.copy(pngs[n - 1], dest)
            s = stats.get(n, {})
            e = dict(id=eid, source=Path(a.deck).name, slide=n, title=s.get("title", ""), tags=[t.strip() for t in a.tags.split(",") if t.strip()],
                     why=a.why, kinds=s.get("kinds", []), words=s.get("words"), png=str(dest.relative_to(lib)), added=str(date.today()))
            idx.append(e); print(f"{eid}  {e['source'][:40]} #{n}  {e['title'][:50]!r}  tags={e['tags']}")
    p.write_text(json.dumps(idx, indent=1, ensure_ascii=False))
    md = ["# Exemplars", "", "Presented slides to copy the composition from. Look at the PNG, then adapt.", ""]
    for e in idx:
        md.append(f"- **{e['id']}** `{e['png']}` [{', '.join(e['tags'])}] {e['title']} ({e['source']} #{e['slide']}). Why: {e['why']}")
    (lib / "README.md").write_text("\n".join(md) + "\n", encoding="utf-8")


def pick(idx, tag):
    return [e for e in idx if not tag or tag in e["tags"]]


def sheet(a):
    from PIL import Image, ImageDraw
    lib = Path(a.lib); _, idx = index(lib); es = pick(idx, a.tag)
    if not es: sys.exit("no exemplars" + (f" tagged {a.tag}" if a.tag else ""))
    tw, th = 480, 270
    im = Image.new("RGB", (tw * min(3, len(es)), (th + 28) * ((len(es) + 2) // 3)), "white"); dr = ImageDraw.Draw(im)
    for i, e in enumerate(es):
        t = Image.open(lib / e["png"]).convert("RGB"); t.thumbnail((tw - 8, th - 8))
        x, y = (i % 3) * tw + 4, (i // 3) * (th + 28) + 4
        im.paste(t, (x, y)); dr.text((x, y + th - 4), f"{e['id']} {','.join(e['tags'])}", fill="black")
    out = Path(a.out or lib / f"sheet{'-' + a.tag if a.tag else ''}.png"); im.save(out); print(f"look at: {out}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    d = sp.add_parser("add"); d.add_argument("deck"); d.add_argument("--slides", required=True); d.add_argument("--why", required=True)
    d.add_argument("--tags", required=True); d.add_argument("--lib", required=True)
    d.add_argument("--pngs", help="reuse an existing render.sh output folder instead of rendering again")
    l = sp.add_parser("list"); l.add_argument("--lib", required=True); l.add_argument("--tag")
    s = sp.add_parser("sheet"); s.add_argument("--lib", required=True); s.add_argument("--tag"); s.add_argument("--out")
    a = ap.parse_args()
    if a.cmd == "add": add(a)
    elif a.cmd == "list":
        _, idx = index(a.lib)
        for e in pick(idx, a.tag): print(f"{e['id']}  [{', '.join(e['tags'])}]  {e['title'][:60]!r}  {e['source'][:35]} #{e['slide']}  why: {e['why']}")
    else: sheet(a)


if __name__ == "__main__":
    main()
