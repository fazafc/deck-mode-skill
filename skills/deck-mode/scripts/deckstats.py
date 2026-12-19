"""Measure a deck the way a reviewer sees it. Shared by learn.py (draft vs final) and fingerprint.py (house style).

slide_stats(path) -> list of dicts, one per slide:
  title, title_words, title_sentence (4+ words), title_punct (';', ':', '?', or ''), words, numbers, lang ('id'|'en'|'mix'),
  min_pt, max_pt, fonts, fills, kinds (chart/picture/icons/diagram/big-number), tables, skeleton, notes_words, texts
"""
import re, sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE
from deck_lint import all_shapes, visual_kinds, fill_hex

ID_WORDS = set("yang dan untuk dengan di ke dari ini itu akan pada adalah kita tidak dalam atau sebagai oleh juga sudah belum harus bisa dapat lebih kami agar serta per bagi".split())
EN_WORDS = set("the and for with to of is are we will this that in on by be as from our it not must can more an at or into".split())
NUM_RE = re.compile(r"(?:Rp\s?)?\d[\d.,]*\s?(?:%|M|T|B|K|x|pts?)?")
WORD_RE = re.compile(r"[A-Za-zÀ-ÿ]+(?:[-'][A-Za-zÀ-ÿ]+)?")


def lang_of(text):
    w = [x.lower() for x in WORD_RE.findall(text)]
    i = sum(x in ID_WORDS for x in w); e = sum(x in EN_WORDS for x in w)
    if i + e < 3: return "?"
    if i > 2 * e: return "id"
    if e > 2 * i: return "en"
    return "mix"


def _title(slide):
    if slide.shapes.title is not None and slide.shapes.title.text_frame.text.strip():
        return slide.shapes.title.text_frame.text.strip()
    best = None
    for s in slide.shapes:  # no title placeholder: the largest text of 2+ words near the top
        if not getattr(s, "has_text_frame", False) or not s.text_frame.text.strip() or (s.top or 0) > slide.part.package.presentation_part.presentation.slide_height * 0.3:
            continue
        t = s.text_frame.text.strip()
        if len(t.split()) < 2: continue  # a lone big number is not a title
        sz = max([r.font.size.pt for p in s.text_frame.paragraphs for r in p.runs if r.font.size] or [0])
        if best is None or sz > best[0]: best = (sz, t)
    return best[1] if best else ""


def slide_stats(path):
    prs = Presentation(path)
    area = prs.slide_width * prs.slide_height
    out = []
    for sn, slide in enumerate(prs.slides, 1):
        texts, sizes, fonts, fills, tables, nshape = [], [], set(), Counter(), 0, Counter()
        for s, _ in all_shapes(slide.shapes, group=True):
            if getattr(s, "has_table", False) and s.has_table:
                tables += 1; nshape["table"] += 1
                texts += [c.text for r in s.table.rows for c in r.cells if c.text.strip()]
                continue
            fh = fill_hex(s)
            if fh: fills[fh.upper()] += 1
            if getattr(s, "has_text_frame", False) and s.has_text_frame and s.text_frame.text.strip():
                texts.append(s.text_frame.text)
                nshape["text"] += 1
                for p in s.text_frame.paragraphs:
                    for r in p.runs:
                        if r.font.size: sizes.append(r.font.size.pt)
                        if r.font.name: fonts.add(r.font.name)
            elif s.shape_type == MSO_SHAPE_TYPE.PICTURE: nshape["pic"] += 1
            elif getattr(s, "has_chart", False) and s.has_chart: nshape["chart"] += 1
            else: nshape["shape"] += 1
        title = _title(slide)
        body = "\n".join(texts)
        notes = slide.notes_slide.notes_text_frame.text if slide.has_notes_slide else ""
        kinds = sorted(visual_kinds(slide, area))
        # coarse layout skeleton: what kinds of things, in what rough amount
        b = lambda n: 0 if n == 0 else 1 if n <= 2 else 2 if n <= 6 else 3
        skeleton = "|".join(f"{k}{b(nshape[k])}" for k in ("text", "table", "chart", "pic", "shape")) + "|" + ",".join(kinds)
        tw = len(title.split())
        out.append(dict(
            slide=sn, title=title, title_words=tw, title_sentence=tw >= 4,
            title_punct=next((c for c in (";", ":", "?", "—", " - ") if c in title), ""),
            words=len(WORD_RE.findall(body)), numbers=len(NUM_RE.findall(body)), lang=lang_of(body),
            min_pt=min(sizes) if sizes else None, max_pt=max(sizes) if sizes else None,
            fonts=sorted(fonts), fills=[c for c, _ in fills.most_common(6)], kinds=kinds, tables=tables,
            skeleton=skeleton, notes_words=len(notes.split()), texts=texts))
    return out


def deck_summary(stats):
    """Deck-level numbers used by fingerprint and learn."""
    n = len(stats) or 1
    med = lambda xs: sorted(xs)[len(xs) // 2] if xs else 0
    sk = Counter(s["skeleton"] for s in stats)
    langs = Counter(s["lang"] for s in stats if s["lang"] != "?")
    return dict(
        slides=len(stats),
        title_words_median=med([s["title_words"] for s in stats]),
        title_sentence_share=sum(s["title_sentence"] for s in stats) / n,
        title_same_punct_share=max(Counter(s["title_punct"] for s in stats if s["title_punct"]).values() or [0]) / n,
        words_per_slide_median=med([s["words"] for s in stats]),
        numbers_per_slide_median=med([s["numbers"] for s in stats]),
        visual_share=sum(bool(s["kinds"]) for s in stats) / n,
        table_share=sum(s["tables"] > 0 for s in stats) / n,
        layout_repeat_share=sk.most_common(1)[0][1] / n if sk else 0,
        min_pt=min([s["min_pt"] for s in stats if s["min_pt"]] or [0]),
        notes_share=sum(s["notes_words"] > 10 for s in stats) / n,
        lang=langs.most_common(1)[0][0] if langs else "?",
        fonts=sorted({f for s in stats for f in s["fonts"]}),
        palette=[c for c, _ in Counter(c for s in stats for c in s["fills"]).most_common(6)],
    )
