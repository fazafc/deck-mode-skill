#!/usr/bin/env python3
"""Extract a .pptx into an inventory for restyle, convert and review work.

Usage: extract_pptx.py deck.pptx <outdir>
       extract_pptx.py --titles deck.pptx      (titles only, in order: the ghost deck for the critic)
Writes:
  <outdir>/content.json   one object per slide: title, texts, tables, notes, images
  <outdir>/content.md     the same as readable markdown, stable for `diff`
  <outdir>/assets/        pictures, named s<slide>-<n>.<ext>
Idea from frontend-slides (Zara Zhang). Text is in reading order: top to bottom, then left to right.
"""
import json, sys
from pathlib import Path
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE, PP_PLACEHOLDER


def walk(shapes, dx=0, dy=0):
    for s in shapes:
        if s.shape_type == MSO_SHAPE_TYPE.GROUP:
            yield from walk(s.shapes, dx, dy)
        else:
            yield s


def is_title(s):
    return s.is_placeholder and s.placeholder_format.type in (PP_PLACEHOLDER.TITLE, PP_PLACEHOLDER.CENTER_TITLE)


def inventory(src, assets=None):
    """List of slide dicts: slide, title, texts, tables, notes, images. Saves pictures when assets is a folder."""
    prs = Presentation(src)
    slides = []
    for n, slide in enumerate(prs.slides, 1):
        item = dict(slide=n, title="", texts=[], tables=[], notes="", images=[])
        shapes = sorted(walk(slide.shapes), key=lambda s: ((s.top or 0) // 45720, s.left or 0))  # 0.05 in rows
        big = None
        for s in shapes:
            if s.has_text_frame and s.text_frame.text.strip():
                t = s.text_frame.text.strip()
                if is_title(s) and not item["title"]:
                    item["title"] = t
                    continue
                size = max((r.font.size.pt for p in s.text_frame.paragraphs for r in p.runs if r.font.size), default=0)
                if (s.top or 0) < 1.6 * 914400 and (big is None or size > big[0]):
                    big = (size, t)
                item["texts"].append(t)
            elif getattr(s, "has_table", False) and s.has_table:
                item["tables"].append([[c.text.strip() for c in row.cells] for row in s.table.rows])
            elif s.shape_type == MSO_SHAPE_TYPE.PICTURE and assets is not None:
                try:
                    img = s.image
                    name = f"s{n}-{len(item['images']) + 1}.{img.ext}"
                    (assets / name).write_bytes(img.blob)
                    item["images"].append(dict(file=f"assets/{name}", alt=s._element._nvXxPr.cNvPr.get("descr", "")))
                except Exception:
                    pass
        if not item["title"] and big:  # no title placeholder: largest text near the top
            item["title"] = big[1]
            item["texts"].remove(big[1])
        if slide.has_notes_slide:
            item["notes"] = slide.notes_slide.notes_text_frame.text.strip()
        slides.append(item)
    return slides


def main():
    if len(sys.argv) >= 3 and sys.argv[1] == "--titles":
        for it in inventory(sys.argv[2]):
            print(f"{it['slide']}. {it['title']}")
        return
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    src, out = Path(sys.argv[1]), Path(sys.argv[2])
    assets = out / "assets"
    assets.mkdir(parents=True, exist_ok=True)
    slides = inventory(src, assets)

    (out / "content.json").write_text(json.dumps(slides, indent=1, ensure_ascii=False), encoding="utf-8")
    md = []
    for it in slides:
        md.append(f"## Slide {it['slide']}: {it['title']}")
        md += [f"- {t}".replace("\n", " / ") for t in it["texts"]]
        for tb in it["tables"]:
            md.append("")
            md += ["| " + " | ".join(c.replace("\n", " ") for c in row) + " |" for row in tb]
        md += [f"- image: {im['file']} {im['alt']}".rstrip() for im in it["images"]]
        if it["notes"]:
            md.append(f"> notes: {it['notes']}".replace("\n", " "))
        md.append("")
    (out / "content.md").write_text("\n".join(md), encoding="utf-8")
    n_img = sum(len(it["images"]) for it in slides)
    print(f"{len(slides)} slides, {n_img} images -> {out}/content.json, content.md, assets/")


if __name__ == "__main__":
    main()
