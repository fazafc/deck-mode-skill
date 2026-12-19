#!/usr/bin/env python3
"""Geometry and structure lint for .pptx files.

Usage: deck_lint.py deck.pptx [--slides 1,3] [--safe-bottom 6.75] [--json] [--quiet]
Exit code 1 when any ERROR is found.

Checks (rule ids are stable, cite them in fixes):
  G1 off-slide            shape extends past the slide edge                     ERROR
  G2 margin               shape closer than 0.25 in to a side edge             WARN
  G4 dead-space            body content ends above 68% of slide height           WARN
  G3 safe-bottom          body content below --safe-bottom (only when given)   WARN
  T1 overflow             multi-line text taller than its box (font-aware)     ERROR >150%, WARN >120%
  T2 table-grow           table rows grow past the slide bottom / safe area    ERROR / WARN
  T3 small-text           under the --mode floor: reading ERROR <7 pt, WARN <9; speaking ERROR <14, WARN <18
                          (source, credit and page-number lines in the footer zone keep the 7 pt floor)
  T4 fonts                more than 2 font families on the deck                WARN
  T5 overlap              two text boxes overlap without one containing the other WARN
  S1 topic-title          title of 1-2 words (Agenda/Appendix exempt)          WARN
  S2 long-title           title over 15 words                                  WARN
  S3 empty-placeholder    unfilled placeholder left on slide                   ERROR
  S4 metadata             workflow text on slide (Option A, TODO, lorem...)    ERROR
  V1 title-rule           thin bar right under the title (accent line)         WARN
  V2 shadow               shapes with explicit shadow                          WARN
  V3 gradient             gradient fills                                       WARN
  V4 palette              more than 6 distinct solid fill colors on the deck   WARN
  V6 render-mismatch       shadow cancelled by empty effectLst still shows in LibreOffice  WARN
  V5 centered-body        multi-line body text centered                        WARN
  V7 no-visual            content slide with no chart, picture, diagram or big number: speaking WARN per slide;
                          reading WARN once when under half the content slides have one
"""
import argparse, json, math, re, sys
from pptx import Presentation
from pptx.util import Emu
from pptx.enum.shapes import MSO_SHAPE_TYPE, PP_PLACEHOLDER
from pptx.enum.text import PP_ALIGN

EMU_IN = 914400
# Fallback average glyph width / font size (measured with PIL on mixed EN/ID prose).
FONT_W = {"arial": 0.446, "helvetica": 0.446, "liberation sans": 0.446, "calibri": 0.412, "carlito": 0.412,
          "aptos": 0.428, "lato": 0.43, "segoe ui": 0.45, "roboto": 0.45, "inter": 0.47, "open sans": 0.48,
          "verdana": 0.511, "tahoma": 0.446, "georgia": 0.446, "times new roman": 0.403, "cambria": 0.433,
          "arial narrow": 0.366}
DEFAULT_W = 0.45
WRAP_LOSS = 1.07      # words do not fill a line exactly
THEME_FONTS = {"major": None, "minor": None}
FONT_DIRS = ["/System/Library/Fonts/Supplemental", "/System/Library/Fonts", "/Library/Fonts",
             str(__import__("pathlib").Path.home() / "Library/Fonts"),
             "/Applications/Microsoft PowerPoint.app/Contents/Resources/DFonts", "/usr/share/fonts"]
_font_cache = {}
LINE_H = 1.2
META_RE = re.compile(r"\b(option [a-d]|variant [a-d]|draft v?\d|todo|tbd|lorem ipsum|placeholder|\[insert|click to add|here is your|template name)\b", re.I)
TITLE_EXEMPT = {"agenda", "appendix", "lampiran", "terima kasih", "thank you", "q&a"}

def inch(v): return (v or 0) / EMU_IN

def font_file(name, bold):
    """Find a font file for a family name; None when not installed."""
    key = (name.lower(), bold)
    if key in _font_cache: return _font_cache[key]
    import glob, os
    base = name.lower().replace(" ", "")
    hit = None
    for d in FONT_DIRS:
        for f in glob.glob(os.path.join(d, "**", "*.tt[fc]"), recursive=True):
            stem = os.path.basename(f).lower().rsplit(".", 1)[0].replace(" ", "").replace("-", "")
            if bold and stem in (base + "bold", base + "b", base + "bd"): hit = f; break
            if not bold and stem in (base, base + "regular"): hit = f; break
        if hit: break
    _font_cache[key] = hit
    return hit

def para_font(par):
    name = next((r.font.name for r in par.runs if r.font.name), None) or par.font.name
    if not name or name.startswith("+"):
        name = THEME_FONTS["major" if name == "+mj-lt" else "minor"]
    return name or "", any(r.font.bold for r in par.runs)

def text_width_pt(par, text, size):
    """Rendered width of text in points: real font metrics when available, else averages."""
    name, bold = para_font(par)
    f = font_file(name, bold) if name else None
    if f:
        try:
            from PIL import ImageFont
            k = (f, "pil")
            if k not in _font_cache: _font_cache[k] = ImageFont.truetype(f, 100)
            return _font_cache[k].getlength(text) / 100 * size
        except Exception:
            pass
    w = FONT_W.get(name.lower(), DEFAULT_W) * (1.08 if bold else 1)
    return len(text) * size * w

def runs_size(par, default):
    sizes = [r.font.size.pt for r in par.runs if r.font.size]
    if sizes: return max(sizes)
    if par.font.size: return par.font.size.pt
    return default

def default_size(shape):
    if shape.is_placeholder:
        t = shape.placeholder_format.type
        if t in (PP_PLACEHOLDER.TITLE, PP_PLACEHOLDER.CENTER_TITLE): return 40.0
        return 24.0
    return 18.0

def est_height(tf, width_in, default, count=False):
    """Estimated text height in inches for a text frame of given width (and line count if count)."""
    width_pt = max(width_in, 0.1) * 72
    total = 0.0; n_lines = 0
    for p in tf.paragraphs:
        size = runs_size(p, default)
        text = "".join(r.text for r in p.runs) or p.text
        chars = len(text)
        lines = 1 if chars == 0 else 0
        for seg in text.split("\v") if text else []:
            tw = text_width_pt(p, seg, size)
            lines += 1 if tw <= width_pt else math.ceil(tw * WRAP_LOSS / width_pt)
        total += lines * size * LINE_H
        n_lines += lines
    return (total / 72, n_lines) if count else total / 72

def insets(tf):
    b = tf._txBody.find("{http://schemas.openxmlformats.org/drawingml/2006/main}bodyPr")
    def g(k, d):
        v = b.get(k) if b is not None else None
        return int(v) / EMU_IN if v else d
    return g("lIns", 0.1), g("rIns", 0.1), g("tIns", 0.05), g("bIns", 0.05)

def autofit(tf):
    """'shrink' (normAutofit), 'grow' (spAutoFit: PowerPoint resizes the box) or None."""
    x = tf._txBody.xml
    return "shrink" if "normAutofit" in x else "grow" if "spAutoFit" in x else None

def load_theme_fonts(prs):
    from pptx.opc.constants import RELATIONSHIP_TYPE as RT
    try:
        blob = prs.slide_masters[0].part.part_related_by(RT.THEME).blob.decode("utf8", "ignore")
    except Exception:
        return
    for k, tag in (("major", "majorFont"), ("minor", "minorFont")):
        m = re.search(rf"<a:{tag}>\s*<a:latin typeface=\"([^\"]+)\"", blob)
        if m: THEME_FONTS[k] = m.group(1)

def theme_shadow_styles(prs):
    """1-based effectStyle indexes in the theme that draw a shadow."""
    from pptx.opc.constants import RELATIONSHIP_TYPE as RT
    try:
        blob = prs.slide_masters[0].part.part_related_by(RT.THEME).blob.decode("utf8", "ignore")
    except Exception:
        return set()
    lst = re.search(r"<a:effectStyleLst>(.*?)</a:effectStyleLst>", blob, re.S)
    if not lst: return set()
    styles = re.findall(r"<a:effectStyle>(.*?)</a:effectStyle>|<a:effectStyle/>", lst.group(1), re.S)
    return {i for i, st in enumerate(styles, 1) if "Shdw" in (st or "")}

def all_shapes(shapes, group=False):
    for s in shapes:
        if s.shape_type == MSO_SHAPE_TYPE.GROUP:
            yield from all_shapes(s.shapes, True)
        else:
            yield s, group

DIAGRAM_SHAPES = {"CHEVRON", "PENTAGON", "OVAL", "ISOSCELES_TRIANGLE", "RIGHT_ARROW", "DOWN_ARROW", "LEFT_ARROW",
                  "UP_ARROW", "DONUT", "BLOCK_ARC", "HEXAGON", "DIAMOND", "FLOWCHART_PROCESS", "CIRCULAR_ARROW"}


def visual_kinds(slide, slide_area):
    """What carries the eye on a slide: chart; picture (4-95% of the slide, so not a background or a logo);
    icons (3+ small pictures); diagram (3+ non-rectangle shapes of 0.5%+ each, or 2+ long connectors);
    big-number (a short 24 pt+ run with a digit). Tables, text boxes, logos and status dots do not count."""
    kinds, diag, conn, small = set(), 0, 0, 0
    for s, _ in all_shapes(slide.shapes, group=True):
        frac = (s.width or 0) * (s.height or 0) / slide_area
        if getattr(s, "has_chart", False) and s.has_chart: kinds.add("chart")
        elif s.shape_type == MSO_SHAPE_TYPE.PICTURE:
            if 0.04 <= frac < 0.95: kinds.add("picture")
            elif 0.0005 <= frac < 0.04: small += 1
        elif s.shape_type == MSO_SHAPE_TYPE.LINE or s._element.tag.endswith("}cxnSp"):
            if max(s.width or 0, s.height or 0) > 914400: conn += 1
        elif s.shape_type == MSO_SHAPE_TYPE.AUTO_SHAPE and frac >= 0.005:
            try:
                if s.auto_shape_type is not None and s.auto_shape_type.name in DIAGRAM_SHAPES: diag += 1
            except (ValueError, NotImplementedError):
                pass
        if getattr(s, "has_text_frame", False) and s.has_text_frame:
            for p in s.text_frame.paragraphs:
                for r in p.runs:
                    if r.font.size and r.font.size.pt >= 24 and len(r.text.strip()) <= 24 and re.search(r"\d", r.text):
                        kinds.add("big-number")
    if diag >= 3 or conn >= 2: kinds.add("diagram")
    if small >= 3: kinds.add("icons")
    return kinds


def content_slides(prs):
    """(slide number, title) of slides that carry content: not the cover of a 3+ slide deck, not agenda/appendix."""
    out = []
    for sn, slide in enumerate(prs.slides, 1):
        t = slide.shapes.title.text_frame.text.strip() if slide.shapes.title is not None else ""
        if not t:
            texts = [s for s in slide.shapes if getattr(s, "has_text_frame", False) and s.text_frame.text.strip()]
            t = texts[0].text_frame.text.strip() if texts else ""
        texts_n = sum(1 for s in slide.shapes if getattr(s, "has_text_frame", False) and s.text_frame.text.strip())
        if len(prs.slides) > 2 and sn == 1 and texts_n <= 4 and not any(s.has_table for s in slide.shapes
                                                                        if hasattr(s, "has_table")): continue  # cover
        if t.lower().split("\n")[0] in TITLE_EXEMPT: continue
        out.append((sn, t))
    return out


def fill_hex(s):
    try:
        if s.fill.type == 1 and s.fill.fore_color and s.fill.fore_color.type is not None:
            return str(s.fill.fore_color.rgb)
    except Exception:
        return None
    return None

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pptx")
    ap.add_argument("--slides", help="comma list of 1-based slide numbers")
    ap.add_argument("--safe-bottom", type=float, default=None, help="inches; content below is footer zone")
    ap.add_argument("--mode", choices=["reading", "speaking"], default="reading",
                    help="density mode: reading 7/9 pt floors, speaking 14/18 pt")
    ap.add_argument("--min-pt", type=float, default=None, help="ERROR below this size (overrides --mode)")
    ap.add_argument("--warn-pt", type=float, default=None, help="WARN below this size (overrides --mode)")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--quiet", action="store_true", help="ERROR lines and the summary only (saves context tokens)")
    a = ap.parse_args()

    floors = {"reading": (7.0, 9.0), "speaking": (14.0, 18.0)}[a.mode]
    a.min_pt = a.min_pt if a.min_pt is not None else floors[0]
    a.warn_pt = a.warn_pt if a.warn_pt is not None else floors[1]
    prs = Presentation(a.pptx)
    SW, SH = inch(prs.slide_width), inch(prs.slide_height)
    safe = a.safe_bottom if a.safe_bottom else SH - 0.65
    only = {int(x) for x in a.slides.split(",")} if a.slides else None
    shadow_styles = theme_shadow_styles(prs)
    load_theme_fonts(prs)
    v6 = {}  # slide -> shapes whose cancelled theme shadow LibreOffice still draws
    small_text = {}  # slide -> [count, smallest pt] for text under --warn-pt
    out = []
    fonts, fills = set(), set()

    def note_small(sn, sz, err=False):
        c = small_text.setdefault(sn, [0, 99.0, 0]); c[0] += 1; c[1] = min(c[1], sz); c[2] += err
    seen = {}
    def add(level, sn, rule, shape, msg):
        msg = " ".join(msg.split())
        key = (sn, rule, shape)
        if key in seen:  # one finding per shape and rule; keep the worst, count the rest
            o = seen[key]; o["n"] += 1
            if level == "ERROR" and o["level"] != "ERROR": o.update(level=level, msg=msg)
            return
        seen[key] = o = dict(level=level, slide=sn, rule=rule, shape=shape, msg=msg, n=1)
        out.append(o)

    for sn, slide in enumerate(prs.slides, 1):
        if only and sn not in only: continue
        title_shape = None
        text_boxes = []
        for s, in_group in all_shapes(slide.shapes):
            name = s.name
            x, y, w, h = inch(s.left), inch(s.top), inch(s.width), inch(s.height)
            xml = s._element.xml
            if "outerShdw" in xml: add("WARN", sn, "V2", name, "explicit shadow")
            elif (m := re.search(r'<a:effectRef idx="(\d+)"', xml)) and int(m.group(1)) in shadow_styles and "<a:effectLst/>" not in xml:
                add("WARN", sn, "V2", name, "theme shadow from shape style (set shadow.inherit = False and effectRef idx=0)")
            elif m and int(m.group(1)) in shadow_styles:
                v6[sn] = v6.get(sn, 0) + 1
            if "<a:gradFill" in xml and s.shape_type != MSO_SHAPE_TYPE.PICTURE: add("WARN", sn, "V3", name, "gradient fill")
            fh = fill_hex(s)
            if fh: fills.add(fh)
            for r in s.text_frame.paragraphs if s.has_text_frame else []:
                for run in r.runs:
                    if run.font.name: fonts.add(run.font.name)
            if s.is_placeholder and s.placeholder_format.type in (PP_PLACEHOLDER.TITLE, PP_PLACEHOLDER.CENTER_TITLE):
                title_shape = s
            if not in_group and s.width and s.height:
                if x < -0.01 or y < -0.01 or x + w > SW + 0.01 or y + h > SH + 0.01:
                    add("ERROR", sn, "G1", name, f"off slide: box ({x:.2f},{y:.2f}) {w:.2f}x{h:.2f} in, slide {SW:.2f}x{SH:.2f}")
                elif (x < 0.25 or x + w > SW - 0.25) and w < SW - 0.1 and s.has_text_frame and s.text_frame.text.strip():
                    add("WARN", sn, "G2", name, f"text box within 0.25 in of side edge (x={x:.2f}, right={x+w:.2f})")
            # tables
            if s.has_table:
                tbl = s.table
                total = 0.0
                for row in tbl.rows:
                    rh = inch(row.height)
                    need = rh
                    for ci, cell in enumerate(row.cells):
                        cw = inch(tbl.columns[ci].width) - 0.2
                        need = max(need, est_height(cell.text_frame, cw, 18.0) + 0.1)
                        for p in cell.text_frame.paragraphs:
                            sz = runs_size(p, 18.0)
                            if p.text.strip() and sz < a.min_pt: note_small(sn, sz, err=True)
                            elif p.text.strip() and sz < a.warn_pt: note_small(sn, sz)
                        if META_RE.search(cell.text_frame.text): add("ERROR", sn, "S4", name, f"workflow text in table: {META_RE.search(cell.text_frame.text).group(0)!r}")
                    total += need
                bottom = y + total
                if bottom > SH: add("ERROR", sn, "T2", name, f"table grows to {bottom:.2f} in, slide is {SH:.2f} in")
                elif bottom > safe + 0.05: add("WARN", sn, "T2", name, f"table grows to {bottom:.2f} in, past safe bottom {safe:.2f}")
                continue
            if not s.has_text_frame: continue
            tf = s.text_frame
            txt = tf.text.strip()
            if s.is_placeholder and not txt:
                add("ERROR", sn, "S3", name, "empty placeholder (delete it or fill it)")
                continue
            if not txt: continue
            if META_RE.search(txt): add("ERROR", sn, "S4", name, f"workflow text: {META_RE.search(txt).group(0)!r}")
            dflt = default_size(s)
            # source, credit and page-number lines in the footer zone are read up close, not from the back row:
            # in speaking mode they keep the reading floor
            footer = y >= SH * 0.88 or (y + h >= SH * 0.88 and h <= 0.5 and re.match(r"(source|sumber|photo|foto|image|credit|note|catatan|\d+$)", txt, re.I))
            floor_e = min(a.min_pt, 7.0) if footer else a.min_pt
            for p in tf.paragraphs:
                sz = runs_size(p, dflt)
                if p.text.strip() and sz < floor_e: note_small(sn, sz, err=True)
                elif footer: continue
                elif p.text.strip() and sz < a.warn_pt and y < safe: note_small(sn, sz)
            if not in_group and w and h:
                l, r, t, b = insets(tf)
                fit = autofit(tf)
                if tf.word_wrap is not False and fit == "grow":
                    need = est_height(tf, w - l - r, dflt) + t + b
                    if need > h * 1.15:
                        h = need  # PowerPoint grows the box on open; check the grown box below
                        level = "ERROR" if y + h > SH else "WARN"
                        add(level, sn, "T1", name, f"auto-grow box expands to ~{need:.2f} in (bottom {y+h:.2f} in); size it explicitly: '{txt[:50]}'")
                elif tf.word_wrap is not False and fit is None:
                    need, nl = est_height(tf, w - l - r, dflt, count=True)
                    have = h - t - b
                    if nl < 2 or have <= 0:
                        pass  # one line spilling past a short box is centered by PowerPoint; the render decides
                    elif need > have * 1.5:
                        add("ERROR", sn, "T1", name, f"text needs ~{need:.2f} in, box has {have:.2f} in: '{txt[:50]}'")
                    elif need > have * 1.2:
                        add("WARN", sn, "T1", name, f"text tight: ~{need:.2f} in of {have:.2f} in: '{txt[:50]}'")
                if a.safe_bottom and y < safe and y + h > safe + 0.05 and y + h <= SH:
                    add("WARN", sn, "G3", name, f"body text runs into footer zone (bottom {y+h:.2f} > {safe:.2f})")
                multi = sum(1 for p in tf.paragraphs if p.text.strip()) >= 3
                if multi and all(p.alignment == PP_ALIGN.CENTER for p in tf.paragraphs if p.text.strip()):
                    add("WARN", sn, "V5", name, "centered multi-line body text")
                text_boxes.append((name, x, y, w, h))
        # G4: body content that stops high leaves a dead band at the bottom
        body_bottom = 0.0
        for s2, g2 in all_shapes(slide.shapes):
            if g2 or not s2.width: continue
            t2, b2 = inch(s2.top), inch(s2.top) + inch(s2.height)
            if t2 < safe - 0.05: body_bottom = max(body_bottom, b2)
        if body_bottom and body_bottom < SH * 0.68:
            add("WARN", sn, "G4", "-", f"content ends at {body_bottom:.2f} in of {SH:.2f} in; grow the main block or rebalance, the bottom third is empty")
        # title: placeholder, else largest-font text near the top
        if title_shape is None:
            cands = []
            for s, g in all_shapes(slide.shapes):
                if g or not s.has_text_frame or not s.text_frame.text.strip(): continue
                if inch(s.top) > 1.6: continue
                cands.append((max(runs_size(p, 18) for p in s.text_frame.paragraphs), -inch(s.top), s))
            if cands: title_shape = max(cands, key=lambda c: (c[0], c[1]))[2]
        if title_shape is not None:
            tt = title_shape.text_frame.text.strip()
            words = len(tt.split())
            if tt and words <= 2 and tt.lower() not in TITLE_EXEMPT:
                add("WARN", sn, "S1", title_shape.name, f"topic title {tt!r}: state the finding")
            if words > 15: add("WARN", sn, "S2", title_shape.name, f"title has {words} words")
            tb = inch(title_shape.top) + inch(title_shape.height)
            tx, tw = inch(title_shape.left), inch(title_shape.width)
            for s, g in all_shapes(slide.shapes):
                if g or s is title_shape or s.has_text_frame and s.text_frame.text.strip(): continue
                sy, sh_, sx, sw = inch(s.top), inch(s.height), inch(s.left), inch(s.width)
                thin = (sh_ <= 0.08 and sw >= 0.3) or s.shape_type == MSO_SHAPE_TYPE.LINE
                if thin and tb - 0.15 <= sy <= tb + 0.45 and sx < tx + tw and sx + sw > tx and sw < SW * 0.95:
                    add("WARN", sn, "V1", s.name, "thin bar under title (accent line); remove unless brand requires it")
        # overlap between text boxes
        for i in range(len(text_boxes)):
            for j in range(i + 1, len(text_boxes)):
                n1, x1, y1, w1, h1 = text_boxes[i]; n2, x2, y2, w2, h2 = text_boxes[j]
                ix = max(0, min(x1 + w1, x2 + w2) - max(x1, x2)); iy = max(0, min(y1 + h1, y2 + h2) - max(y1, y2))
                inter = ix * iy
                small = min(w1 * h1, w2 * h2)
                contained = inter >= small * 0.9
                if small > 0 and inter > small * 0.1 and not contained:
                    add("WARN", sn, "T5", f"{n1} / {n2}", f"text boxes overlap {inter/small:.0%} of the smaller")

    for sn, n in sorted(v6.items()):
        add("WARN", sn, "V6", "-", f"{n} shapes have no shadow in PowerPoint but get one in the LibreOffice render; set effectRef idx=0 so QA matches")
    for sn, (n, mn, ne) in sorted(small_text.items()):
        if ne:
            add("ERROR", sn, "T3", "-", f"{ne} paragraphs under {a.min_pt:g} pt (smallest {mn:g} pt); {a.mode} deck floor; split the slide instead of shrinking")
            continue
        add("WARN", sn, "T3", "-", f"{n} paragraphs under {a.warn_pt:g} pt (smallest {mn:g} pt); {a.mode} deck floor; split the slide instead of shrinking")
    content = [sn for sn, _ in content_slides(prs) if not only or sn in only]
    area = prs.slide_width * prs.slide_height
    plain = [sn for sn in content if not visual_kinds(prs.slides[sn - 1], area)]
    if a.mode == "speaking":
        for sn in plain:
            add("WARN", sn, "V7", "-", "no chart, picture, diagram or big number; pick the visual from references/visuals.md")
    elif content and len(plain) > len(content) / 2:
        add("WARN", 0, "V7", "-", f"{len(plain)} of {len(content)} content slides are text or table only (slides {plain}); "
            "a deck for showing needs visuals, see references/visuals.md")
    if len(fonts) > 2: add("WARN", 0, "T4", "-", f"{len(fonts)} font families: {sorted(fonts)}")
    solid = {f for f in fills if f.upper() not in ("FFFFFF", "000000")}
    if len(solid) > 6: add("WARN", 0, "V4", "-", f"{len(solid)} distinct fill colors: {sorted(solid)}")

    if a.json:
        print(json.dumps(out, indent=1))
    else:
        for o in out:
            if a.quiet and o["level"] != "ERROR": continue
            where = f"slide {o['slide']}" if o["slide"] else "deck"
            more = f" (+{o['n']-1} more)" if o["n"] > 1 else ""
            print(f"{o['level']:5} {o['rule']:3} {where:9} {o['shape']}: {o['msg']}{more}")
        e = sum(o["level"] == "ERROR" for o in out); w = sum(o["level"] == "WARN" for o in out)
        print(f"-- {len(prs.slides)} slides, {a.mode} mode, {e} ERROR, {w} WARN. Text fit is estimated from font metrics; the render decides.")
    sys.exit(1 if any(o["level"] == "ERROR" for o in out) else 0)

if __name__ == "__main__":
    main()
