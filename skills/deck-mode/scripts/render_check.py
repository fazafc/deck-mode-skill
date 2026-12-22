#!/usr/bin/env python3
"""Check where the text really landed: compare the rendered PDF with the shapes in the .pptx.

Usage: render_check.py deck.pptx deck.pdf        exit 1 on ERROR
deck_lint.py estimates text height from font metrics. This script measures it on the rendered page.

  R1 text-collision   words of one text shape are drawn on top of words of another       ERROR
  R2 box-escape       text starts inside a filled card or bar and runs out of its bottom ERROR
  R3 page-escape      text runs past the slide edge                                      ERROR
  R4 not-measured     the text of a shape was not found on the page (picture, odd font)  WARN

Limits: grouped shapes, rotated text and table cells are not measured (deck_lint T2 covers table growth).
The page comes from LibreOffice. PowerPoint can break lines differently when the font is substituted.
"""
import html, re, subprocess, sys
from pathlib import Path
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE

PT = 12700
WORD = re.compile(r'<word xMin="([\d.-]+)" yMin="([\d.-]+)" xMax="([\d.-]+)" yMax="([\d.-]+)">(.*?)</word>')


def pages(pdf):
    out = subprocess.run(["pdftotext", "-bbox", str(pdf), "-"], capture_output=True, text=True, check=True).stdout
    res = []
    for chunk in out.split("<page ")[1:]:
        w, h = (float(re.search(k + r'="([\d.]+)"', chunk).group(1)) for k in ("width", "height"))
        res.append((w, h, [(*map(float, m[:4]), html.unescape(m[4])) for m in WORD.findall(chunk)]))
    return res


def filled(s):
    try:
        return s.fill.type is not None and s.fill.type != 5  # 5 = background (no fill)
    except Exception:
        return False


def locate(tokens, words, box, used):
    """Match a shape's words, in order, to page words in its column. Returns the matched indexes."""
    x, y, w, h = box
    cand = [i for i, q in enumerate(words) if i not in used and q[0] >= x - 4 and q[2] <= x + w + 6 and q[1] >= y - max(6, h * .6)]
    cand.sort(key=lambda i: (round(words[i][1] / 3), words[i][0]))
    best = []
    starts = [k for k, i in enumerate(cand) if words[i][4] == tokens[0]] or [0]
    for st in starts[:8]:
        got, t = [], 0
        for i in cand[st:]:
            if t < len(tokens) and words[i][4] == tokens[t]:
                got.append(i); t += 1
            elif t + 1 < len(tokens) and words[i][4] == tokens[t + 1]:  # one odd token (ligature, symbol)
                got.append(i); t += 2
        if len(got) > len(best): best = got
        if len(best) == len(tokens): break
    return best


def check(pptx, pdf):
    prs, out = Presentation(pptx), []
    pgs = pages(pdf)
    if len(pgs) != len(prs.slides):
        return [("ERROR", 0, "R4", f"{len(prs.slides)} slides but {len(pgs)} rendered pages; hidden slide or failed render")]
    for sn, (slide, (pw, ph, words)) in enumerate(zip(prs.slides, pgs), 1):
        k = pw / (prs.slide_width / PT)
        def box(s): return tuple((v or 0) / PT * k for v in (s.left, s.top, s.width, s.height))
        shapes = [s for s in slide.shapes if s.shape_type != MSO_SHAPE_TYPE.GROUP and not getattr(s, "rotation", 0)]
        cards = [(box(s), s.name) for s in shapes if filled(s) and box(s)[3] < ph * .9]
        texts = [s for s in shapes if s.has_text_frame and s.text_frame.text.strip()]
        used, placed = set(), []
        for s in sorted(texts, key=lambda s: -len(s.text_frame.text)):  # long text first: its match is unambiguous
            toks = s.text_frame.text.split()
            idx = locate(toks, words, box(s), used)
            if len(idx) < max(1, .8 * len(toks)):
                out.append(("WARN", sn, "R4", f"{s.name}: not measured, {len(idx)}/{len(toks)} words found: {' '.join(toks)[:45]!r}"))
                continue
            used |= set(idx)
            placed.append((s, [words[i] for i in idx]))
        for s, ws in placed:
            bx, by, bw, bh = box(s)
            bottom, right = max(q[3] for q in ws), max(q[2] for q in ws)
            head = " ".join(s.text_frame.text.split())[:50]
            if bottom > ph + 1 or right > pw + 1 or min(q[1] for q in ws) < -1:
                out.append(("ERROR", sn, "R3", f"{s.name}: text runs off the slide: {head!r}"))
            fx, fy = min(q[0] for q in ws), min(q[1] for q in ws)
            homes = [c for c, _ in cards if c[0] - 1 <= fx and c[0] + c[2] >= fx + 5 and c[1] - 1 <= by + 1 and c[1] + c[3] > fy + 4]
            if homes:
                c = min(homes, key=lambda c: c[2] * c[3])
                over = bottom - (c[1] + c[3])
                if over > 2:
                    out.append(("ERROR", sn, "R2", f"{s.name}: text ends {over:.0f} pt below its box: {head!r}"))
        for a in range(len(placed)):
            for b in range(a + 1, len(placed)):
                hit = 0
                for p in placed[a][1]:
                    for q in placed[b][1]:
                        ox, oy = min(p[2], q[2]) - max(p[0], q[0]), min(p[3], q[3]) - max(p[1], q[1])
                        if ox > 1.5 and oy > .1 * min(p[3] - p[1], q[3] - q[1]): hit += 1
                if hit:
                    ta, tb = (" ".join(placed[i][0].text_frame.text.split())[:40] for i in (a, b))
                    out.append(("ERROR", sn, "R1", f"{ta!r} is drawn over {tb!r} ({hit} words touch)"))
    return out


def main():
    if len(sys.argv) != 3: sys.exit(__doc__)
    found = check(sys.argv[1], Path(sys.argv[2]))
    for lvl, sn, rule, msg in found: print(f"{lvl:5} {rule}  slide {sn}  {msg}")
    e = sum(f[0] == "ERROR" for f in found)
    print(f"-- {e} ERROR, {len(found) - e} WARN (measured on the rendered page)")
    sys.exit(1 if e else 0)


if __name__ == "__main__":
    main()
