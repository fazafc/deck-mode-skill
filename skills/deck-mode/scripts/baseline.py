#!/usr/bin/env python3
"""Compare a deck with the version it came from: which slides are the same, changed, new, or lost.

Usage: baseline.py old.pptx new.pptx
Matches slides by text and layout. A new place in the deck, or hiding a slide, is not a change; moving a box is. Hidden slides count as kept.
"""
import sys
from difflib import SequenceMatcher
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))


def look(slide):
    """Where things stand and how big the text is, rounded so that a resave in PowerPoint is not a change."""
    r = lambda v: round((v or 0) / 914400 / 0.03)
    out = []
    for h in slide.shapes:
        size = max((x.font.size.pt for q in h.text_frame.paragraphs for x in q.runs if x.font.size), default=0) if h.has_text_frame else 0
        out.append((r(h.left), r(h.top), r(h.width), r(h.height), size))
    return sorted(out)


def load(p):
    from extract_pptx import inventory
    from pptx import Presentation
    hid = [(s._element.get("show") == "0", look(s)) for s in Presentation(p).slides]
    res = []
    for i, (h, k) in zip(inventory(p), hid):
        t = " ".join(" ".join([i["title"], *sorted(i["texts"]), str(i["tables"])]).lower().split())
        res.append(dict(slide=i["slide"], title=i["title"], text=t, notes=" ".join(i["notes"].split()), hidden=h, look=k))
    return res


def compare(old, new):
    """dict: same {new no: old no}, changed [(new, old)], added [new], lost [old]. Items are slide dicts."""
    O, N = load(old), load(new)
    same, left, rest = {}, list(O), []
    for n in N:
        m = next((o for o in left if o["text"] == n["text"] and o["look"] == n["look"]), None)
        if m: same[n["slide"]] = m; left.remove(m)
        else: rest.append(n)
    changed, added = [], []
    pairs = sorted(((SequenceMatcher(None, o["text"], n["text"]).ratio() + (0.5 if o["title"] and o["title"] == n["title"] else 0), n["slide"], o["slide"])
                    for n in rest for o in left), reverse=True)
    un, uo = {n["slide"]: n for n in rest}, {o["slide"]: o for o in left}
    for r, a, b in pairs:
        if r >= 0.6 and a in un and b in uo: changed.append((un.pop(a), uo.pop(b)))
    return dict(same=same, changed=sorted(changed, key=lambda x: x[0]["slide"]), added=list(un.values()), lost=list(uo.values()))


if __name__ == "__main__":
    if len(sys.argv) < 3: sys.exit(__doc__)
    r = compare(sys.argv[1], sys.argv[2])
    print(f"same {len(r['same'])}, changed {len(r['changed'])}, new {len(r['added'])}, lost {len(r['lost'])}")
    for n, o in r["changed"]: print(f"CHANGED slide {n['slide']} (was {o['slide']}): {n['title']!r}")
    for n in r["added"]: print(f"NEW     slide {n['slide']}: {n['title']!r}")
    for o in r["lost"]: print(f"LOST    was slide {o['slide']}: {o['title']!r}")
    sys.exit(1 if r["lost"] else 0)
