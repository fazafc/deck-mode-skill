"""Native, editable visuals for python-pptx generators.

    import sys; sys.path.insert(0, "<skill>/scripts")
    from visuals import Style, bar_chart, line_chart, donut, big_number, progress_bar, icon_row, process_flow, timeline, image_fill, credit, status_dot

Every helper takes a slide, a box (x, y, w, h in inches) and a Style. For a deck shown on a screen use
Style.speaking(accent=..., base=...) so every label clears the 14 pt speaking floor. Charts are real PowerPoint charts: the owner
can right-click and edit the data. Pick which helper from references/visuals.md.

Style: accent = the one color that means "look here"; base = default series color; grey = de-emphasized;
text/muted = text colors; font = the deck font. Pass the house style's tokens; the defaults are neutral.

Waterfall: bar_chart(..., stacked=True) with series [("base", invisible_bases), ("delta", deltas)] and
invisible=("base",) hides the base series.
"""
from dataclasses import dataclass
from pathlib import Path
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION, XL_LEGEND_POSITION
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt


@dataclass
class Style:
    accent: str = "C00000"
    base: str = "1F2A44"
    grey: str = "B8BEC8"
    light: str = "F2F3F5"
    text: str = "1F2A44"
    muted: str = "6B7280"
    font: str = "Arial"
    size: float = 12

    @classmethod
    def speaking(cls, **kw):
        """For decks shown on a screen: body 18 pt, so chart labels (size - 1) stay above the 14 pt floor."""
        return cls(size=kw.pop("size", 18), **kw)


def rgb(h): return RGBColor.from_string(h.lstrip("#").upper())


def _no_shadow(shape):
    """LibreOffice draws theme shadows PowerPoint hides; zero the style ref so the render matches (lint V6)."""
    for ref in shape._element.iter(qn("a:effectRef")):
        ref.set("idx", "0")


def _text(slide, x, y, w, h, s, st, size=None, bold=False, color=None, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame; tf.word_wrap = True; tf.vertical_anchor = anchor
    for side in ("margin_left", "margin_right", "margin_top", "margin_bottom"): setattr(tf, side, 0)
    for i, line in enumerate(str(s).split("\n")):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        r = p.add_run(); r.text = line
        f = r.font; f.name = st.font; f.size = Pt(size or st.size); f.bold = bold; f.color.rgb = rgb(color or st.text)
    return tb


def _box(slide, shape, x, y, w, h, fill, line=None):
    sp = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    sp.fill.solid(); sp.fill.fore_color.rgb = rgb(fill)
    if line: sp.line.color.rgb = rgb(line)
    else: sp.line.fill.background()
    _no_shadow(sp)
    return sp


def _style_chart(chart, st, legend):
    chart.has_title = False  # the takeaway is the slide title; a one-series chart would otherwise show its series name
    c = chart._chartSpace.find(qn("c:chart"))
    atd = c.find(qn("c:autoTitleDeleted"))
    if atd is None:
        atd = c.makeelement(qn("c:autoTitleDeleted"), {}); c.insert(0, atd)
    atd.set("val", "1")  # LibreOffice still draws the auto title without this
    chart.font.name = st.font; chart.font.size = Pt(st.size - 1); chart.font.color.rgb = rgb(st.muted)
    chart.has_legend = legend
    if legend:
        chart.legend.position = XL_LEGEND_POSITION.TOP; chart.legend.include_in_layout = False
    cs = chart._chartSpace
    for tag in ("c:spPr",):  # no chart border
        sp = cs.find(qn(tag))
        if sp is None:
            sp = cs.makeelement(qn("c:spPr"), {}); cs.append(sp)
        ln = sp.makeelement(qn("a:ln"), {}); ln.append(ln.makeelement(qn("a:noFill"), {})); sp.append(ln)


def bar_chart(slide, x, y, w, h, categories, series, st=Style(), horizontal=False, highlight=(), stacked=False,
              number_format='#,##0', labels=True, invisible=(), gap=60, legend=None):
    """series: [(name, values)]. highlight: category indexes drawn in st.accent (single-series), others st.base.
    Sort the data before calling for rankings. For a target, use progress_bar, or name it in a side panel or
    the title: a line drawn over the chart cannot know the plot area PowerPoint picks, so it lands in the wrong place."""
    cd = CategoryChartData(); cd.categories = list(categories)
    for name, vals in series: cd.add_series(name, list(vals))
    kind = {(False, False): XL_CHART_TYPE.COLUMN_CLUSTERED, (True, False): XL_CHART_TYPE.BAR_CLUSTERED,
            (False, True): XL_CHART_TYPE.COLUMN_STACKED, (True, True): XL_CHART_TYPE.BAR_STACKED}[(horizontal, stacked)]
    gf = slide.shapes.add_chart(kind, Inches(x), Inches(y), Inches(w), Inches(h), cd)
    ch = gf.chart
    _style_chart(ch, st, legend if legend is not None else len(series) > 1 and not invisible)
    plot = ch.plots[0]; plot.gap_width = gap
    if stacked: plot.overlap = 100
    multi = len([s for s in series if s[0] not in invisible]) > 1
    palette = [st.base, st.grey, st.accent, st.muted]
    for i, s in enumerate(plot.series):
        if s.name in invisible:
            s.format.fill.background(); s.format.line.fill.background(); continue
        s.format.fill.solid(); s.format.fill.fore_color.rgb = rgb(palette[i % 4] if multi else (st.grey if highlight else st.base))
        s.invert_if_negative = False
        if not multi:
            for j in highlight:
                pt = s.points[j]; pt.format.fill.solid(); pt.format.fill.fore_color.rgb = rgb(st.accent)
        if labels:
            s.data_labels.show_value = True; s.data_labels.number_format = number_format
            s.data_labels.number_format_is_linked = False
            s.data_labels.font.size = Pt(st.size - 1)
            if stacked:  # labels sit inside the bar: white on the dark fill
                s.data_labels.position = XL_LABEL_POSITION.CENTER; s.data_labels.font.color.rgb = rgb("FFFFFF")
            else:
                s.data_labels.position = XL_LABEL_POSITION.OUTSIDE_END; s.data_labels.font.color.rgb = rgb(st.text)
    va = ch.value_axis
    va.visible = not labels; va.has_major_gridlines = not labels
    if va.has_major_gridlines: va.major_gridlines.format.line.color.rgb = rgb(st.light)
    va.tick_labels.number_format = number_format; va.tick_labels.number_format_is_linked = False
    ca = ch.category_axis; ca.format.line.color.rgb = rgb(st.grey); ca.has_major_gridlines = False
    ca.tick_labels.font.size = Pt(st.size - 1); ca.tick_labels.font.color.rgb = rgb(st.text)
    if horizontal: ca.reverse_order = True  # first category on top, as listed
    return gf


def line_chart(slide, x, y, w, h, categories, series, st=Style(), highlight=0, number_format='#,##0', end_labels=True):
    """series: [(name, values)]. Series index `highlight` in accent and thicker, the rest grey. Labels the last point."""
    cd = CategoryChartData(); cd.categories = list(categories)
    for name, vals in series: cd.add_series(name, list(vals))
    gf = slide.shapes.add_chart(XL_CHART_TYPE.LINE_MARKERS, Inches(x), Inches(y), Inches(w), Inches(h), cd)
    ch = gf.chart; _style_chart(ch, st, legend=False)
    for i, s in enumerate(ch.plots[0].series):
        c = st.accent if i == highlight else st.grey
        s.format.line.color.rgb = rgb(c); s.format.line.width = Pt(3 if i == highlight else 1.75)
        s.smooth = False
        s.marker.style = 8; s.marker.size = 6
        s.marker.format.fill.solid(); s.marker.format.fill.fore_color.rgb = rgb(c); s.marker.format.line.color.rgb = rgb(c)
        if end_labels:
            dl = s.points[len(categories) - 1].data_label
            dl.has_text_frame = True
            v = series[i][1][-1]
            dl.text_frame.text = f"{series[i][0]}: {v:,.0f}" if float(v).is_integer() or abs(v) >= 100 else f"{series[i][0]}: {v:g}"
            dl.position = XL_LABEL_POSITION.RIGHT
            dl.font.size = Pt(st.size - 1); dl.font.bold = i == highlight; dl.font.color.rgb = rgb(c)
    va = ch.value_axis; va.has_major_gridlines = True; va.major_gridlines.format.line.color.rgb = rgb(st.light)
    va.format.line.fill.background(); va.tick_labels.number_format = number_format; va.tick_labels.number_format_is_linked = False
    ch.category_axis.format.line.color.rgb = rgb(st.grey)
    return gf


def donut(slide, x, y, d, parts, st=Style(), center=None, center_label=None, colors=None):
    """parts: [(name, value)], 2 to 4 parts; the first part is accent, the rest grey shades. center: big text in the hole."""
    cd = CategoryChartData(); cd.categories = [p[0] for p in parts]; cd.add_series("s", [p[1] for p in parts])
    gf = slide.shapes.add_chart(XL_CHART_TYPE.DOUGHNUT, Inches(x), Inches(y), Inches(d), Inches(d), cd)
    ch = gf.chart; _style_chart(ch, st, legend=False)
    colors = colors or [st.accent, st.grey, st.light, st.muted]
    for i, pt in enumerate(ch.plots[0].series[0].points):
        pt.format.fill.solid(); pt.format.fill.fore_color.rgb = rgb(colors[i % len(colors)])
        pt.format.line.color.rgb = rgb("FFFFFF")
    hole = ch.plots[0]._element.find(qn("c:holeSize"))
    if hole is None:
        hole = ch.plots[0]._element.makeelement(qn("c:holeSize"), {}); ch.plots[0]._element.append(hole)
    hole.set("val", "68")
    if center:
        _text(slide, x, y + d / 2 - 0.42, d, 0.5, center, st, size=st.size * 2.2, bold=True, color=st.accent, align=PP_ALIGN.CENTER)
    if center_label:
        _text(slide, x + d * 0.2, y + d / 2 + 0.2, d * 0.6, 0.4, center_label, st, size=st.size - 1, color=st.muted, align=PP_ALIGN.CENTER)
    return gf


def big_number(slide, x, y, w, value, label, st=Style(), context=None, icon=None, size=54, color=None):
    """A number the slide is about. icon: PNG path shown left of the number."""
    ix = 0
    if icon:
        slide.shapes.add_picture(str(icon), Inches(x), Inches(y + 0.12), Inches(0.7), Inches(0.7)); ix = 0.9
    _text(slide, x + ix, y, w - ix, size / 72 * 1.25, value, st, size=size, bold=True, color=color or st.accent)
    yy = y + size / 72 * 1.25
    _text(slide, x + ix, yy, w - ix, 0.35, label, st, size=st.size + 2, bold=True)
    if context:
        _text(slide, x + ix, yy + 0.38, w - ix, 0.6, context, st, size=st.size, color=st.muted)


def progress_bar(slide, x, y, w, value, target, st=Style(), label=None, fmt="{:.0f}%", h=0.32, maximum=100):
    """Actual vs target on one track. Labels actual inside, target at its tick, the gap between."""
    _box(slide, MSO_SHAPE.RECTANGLE, x, y, w, h, st.light)
    _box(slide, MSO_SHAPE.RECTANGLE, x, y, w * value / maximum, h, st.accent)
    tx = x + w * target / maximum
    tick = _box(slide, MSO_SHAPE.RECTANGLE, tx - 0.02, y - 0.12, 0.04, h + 0.24, st.base)
    _text(slide, x, y + h + 0.08, max(1.2, w * value / maximum - 0.1), 0.3, f"Now {fmt.format(value)}", st, bold=True, color=st.accent)
    _text(slide, tx - 1.25, y - 0.45, 2.5, 0.3, f"Target {fmt.format(target)}", st, bold=True, align=PP_ALIGN.CENTER)
    if label:
        _text(slide, max(x + w * value / maximum, x + 1.25), y + h + 0.08, max(0.8, tx - max(x + w * value / maximum, x + 1.25)), 0.3,
              label, st, size=st.size - 1, color=st.muted, align=PP_ALIGN.CENTER)


def icon_row(slide, x, y, w, items, st=Style(), icon_size=0.6, gap=0.3, body_h=1.0, panel=True):
    """items: [(icon_png, label, body)]. 3 to 6 parallel ideas; same icon size and style for all."""
    n = len(items); cw = (w - gap * (n - 1)) / n
    for i, (icon, label, body) in enumerate(items):
        cx = x + i * (cw + gap)
        if panel: _box(slide, MSO_SHAPE.RECTANGLE, cx, y, cw, icon_size + body_h + 0.9, st.light)
        if icon: slide.shapes.add_picture(str(icon), Inches(cx + 0.2), Inches(y + 0.2), Inches(icon_size), Inches(icon_size))
        _text(slide, cx + 0.2, y + 0.35 + icon_size, cw - 0.4, 0.4, label, st, size=st.size + 2, bold=True)
        if body: _text(slide, cx + 0.2, y + 0.78 + icon_size, cw - 0.4, body_h, body, st, color=st.muted)


def process_flow(slide, x, y, w, steps, st=Style(), h=0.9, icons=None, current=None, body_h=0.9, inside=None):
    """steps: [(label, body)]. Chevrons carry a short tag (default the step number; pass inside=["Q1", ...]);
    the label and body go under each chevron, where there is room. Step `current` in accent, others base.
    icons: one PNG per step, drawn above each chevron on a light circle, so fetch them in st.base, not white."""
    n = len(steps); cw = (w - 0.12) / n  # the last chevron's point stays inside w
    for i, (label, body) in enumerate(steps):
        shape = MSO_SHAPE.PENTAGON if i == 0 else MSO_SHAPE.CHEVRON
        fill = st.accent if i == current else st.base
        sp = _box(slide, shape, x + i * cw, y, cw + 0.12, h, fill)
        tf = sp.text_frame; tf.word_wrap = False
        p = tf.paragraphs[0]; p.alignment = PP_ALIGN.CENTER
        r = p.add_run(); r.text = inside[i] if inside else str(i + 1)
        r.font.name = st.font; r.font.size = Pt(st.size + 2); r.font.bold = True; r.font.color.rgb = rgb("FFFFFF")
        if icons and icons[i]:
            cx = x + i * cw + cw / 2
            _box(slide, MSO_SHAPE.OVAL, cx - 0.36, y - 0.92, 0.72, 0.72, st.light)
            slide.shapes.add_picture(str(icons[i]), Inches(cx - 0.22), Inches(y - 0.78), Inches(0.44), Inches(0.44))
        lx = x + i * cw + 0.12
        _text(slide, lx, y + h + 0.15, cw - 0.2, 0.4, label, st, size=st.size + 1, bold=True,
              color=st.accent if i == current else st.text)
        if body: _text(slide, lx, y + h + 0.15 + (st.size + 1) / 72 * 1.5, cw - 0.2, body_h, body, st, color=st.muted)


def timeline(slide, x, y, w, events, st=Style(), today=None):
    """events: [(position 0..1, date_label, text)]; today: position 0..1 for a 'today' marker."""
    ln = slide.shapes.add_connector(1, Inches(x), Inches(y), Inches(x + w), Inches(y))
    ln.line.color.rgb = rgb(st.grey); ln.line.width = Pt(2.5); _no_shadow(ln)
    for i, (pos, date, text) in enumerate(events):
        cx = x + w * pos
        past = today is not None and pos <= today
        _box(slide, MSO_SHAPE.OVAL, cx - 0.1, y - 0.1, 0.2, 0.2, st.base if past else st.accent)
        up = i % 2 == 0
        _text(slide, cx - 0.9, y - 0.75 if up else y + 0.22, 1.8, 0.3, date, st, bold=True, align=PP_ALIGN.CENTER,
              color=st.accent if not past else st.text)
        _text(slide, cx - 0.9, y - 0.47 if up else y + 0.5, 1.8, 0.45, text, st, size=st.size - 1, color=st.muted, align=PP_ALIGN.CENTER)
    if today is not None:
        tx = x + w * today
        _box(slide, MSO_SHAPE.ISOSCELES_TRIANGLE, tx - 0.09, y + 1.05, 0.18, 0.14, st.text)
        _text(slide, tx - 0.5, y + 1.2, 1.0, 0.25, "Today", st, size=st.size - 2, bold=True, align=PP_ALIGN.CENTER)


def image_fill(slide, path, x, y, w, h):
    """Place a photo cropped (not stretched) to fill the box."""
    from PIL import Image
    iw, ih = Image.open(path).size
    pic = slide.shapes.add_picture(str(path), Inches(x), Inches(y), Inches(w), Inches(h))
    box_r, img_r = w / h, iw / ih
    if img_r > box_r:
        c = (1 - box_r / img_r) / 2; pic.crop_left = c; pic.crop_right = c
    else:
        c = (1 - img_r / box_r) / 2; pic.crop_top = c; pic.crop_bottom = c
    return pic


def credit(slide, x, y, w, text, st=Style(), size=8):
    """Attribution line for images (from credits.json)."""
    return _text(slide, x, y, w, 0.25, text, st, size=size, color=st.muted)


def status_dot(slide, x, y, status, st=Style(), d=0.16):
    """status: 'green' | 'amber' | 'red' | 'grey'. For tables of many items."""
    c = {"green": "2E7D32", "amber": "F2A900", "red": st.accent, "grey": st.grey}[status]
    return _box(slide, MSO_SHAPE.OVAL, x, y, d, d, c)
