#!/usr/bin/env python3
"""Test the gate itself: plant a known fault in a small deck and assert that the gate refuses it.

Usage: selftest.py [case ...]        exit 1 when a fault gets through or a clean deck is refused

Run it after any change to scripts/. Every fault a person finds after a PASS gets a case here first,
then the fix (evals/escapes.md). About 20 seconds; cases run 4 at a time.
"""
import json, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.util import Inches, Pt

GATE = Path(__file__).resolve().parent.parent / "scripts" / "gate.py"


def deck(path, lesson="Rework took two weeks.", card="Owner: Rina. Due 22 Dec 2026.", headline="Adoption reached 37% of units in the pilot"):
    prs = Presentation(); prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
    s = prs.slides.add_slide(prs.slide_layouts[5])
    t = s.shapes.title; t.left, t.top, t.width, t.height = Inches(.6), Inches(.4), Inches(12), Inches(1)
    t.text_frame.text = headline; t.text_frame.paragraphs[0].runs[0].font.size = Pt(30)
    def box(txt, x, y, w, h, fill=False):
        b = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h)) if not fill else s.shapes.add_shape(1, Inches(x), Inches(y), Inches(w), Inches(h))
        if fill: b.fill.solid(); b.fill.fore_color.rgb = RGBColor(0xE9, 0xEE, 0xF4); b.line.fill.background()
        else:
            b.text_frame.word_wrap = True; b.text_frame.text = txt
            for p in b.text_frame.paragraphs:
                for r in p.runs: r.font.size, r.font.name = Pt(20), "Arial"
    box(lesson, .6, 2, 4, .75); box("On record: approved in the November review.", .6, 2.95, 4, .75)
    box("", 6, 2, 4, 1.4, fill=True); box(card, 6.1, 2.1, 3.8, 1.2)
    box("Next step: Dodi sends the plan to Procurement on 21 Dec 2026.", .6, 5.6, 9, .5)
    prs.save(path)


def gate(d, *a):
    r = subprocess.run([sys.executable, str(GATE), *a], capture_output=True, text=True, cwd=d)
    return r.returncode, r.stdout + r.stderr


def setup(d, goal=None, **kw):
    deck(d / "deck.pptx", **kw)
    (d / "notes.md").write_text("Pilot: 37% of units use AI. Billing cut over 22 Dec 2026, owner Rina. Kickoff 21 Dec 2026, Dodi.")
    g = dict(file="deck.pptx", mode="speaking", must_contain=["37%", "Rina"], max_slides=1, sources=["notes.md"]); g.update(goal or {})
    save(d, g); return g


def save(d, g): (d / "goal.json").write_text(json.dumps(g))
def refused(out, word): return out[0] == 1 and word in out[1]


def clean(d): setup(d); r = gate(d, "goal.json"); return r[0] == 0 and gate(d, "--verify", "goal.json")[0] == 0, r
def collision(d): setup(d, lesson="Feedback: not practical. The team wrote it again with the process owners of every unit in the holding and in each operating company."); r = gate(d, "goal.json"); return refused(r, "render-R1"), r
def box_escape(d): setup(d, card="Owner: Rina. She reviews the plan with every unit, records the strongest objection, and writes one brief per audience."); r = gate(d, "goal.json"); return refused(r, "render-R2"), r
def number_no_source(d): setup(d, headline="Adoption reached 37% of units, up from 18%"); r = gate(d, "goal.json", "--no-render"); return refused(r, "number-no-source: slide 1 '18%'"), r
def planned_no_reason(d): setup(d, dict(planned={"18%": "ok"}), headline="Adoption reached 37% of units, up from 18%"); r = gate(d, "goal.json", "--no-render"); return refused(r, "planned-no-reason"), r
def value_only(d):
    setup(d, headline="Adoption covers 40 projects and 37% of units"); (d / "cv.md").write_text("40. AI Summit, organizer: Acme")
    g = json.loads((d / "goal.json").read_text()); g["sources"].append("cv.md"); save(d, g)
    r = gate(d, "goal.json", "--no-render"); return refused(r, "number-value-only"), r


def false_quote(d):
    setup(d, dict(cited={"40": {"in": "notes.md", "quote": "40 projects"}}), headline="Adoption covers 40 projects and 37% of units")
    r = gate(d, "goal.json", "--no-render"); return refused(r, "cite-not-found"), r


def true_quote_ok(d):
    g = setup(d, dict(cited={"40": {"in": "dec.md", "quote": "40 projects"}}), headline="Adoption covers 40 projects and 37% of units")
    (d / "dec.md").write_text("December update: 40 projects in 4 pillars"); g["sources"].append("dec.md"); save(d, g)
    r = gate(d, "goal.json", "--no-render"); return r[0] == 0, r


def self_source(d): setup(d, dict(sources=["*.pptx", "notes.md"])); r = gate(d, "goal.json", "--no-render"); return refused(r, "source-circular"), r
def missing_fact(d): setup(d, dict(must_contain=["Procurement", "62%"])); r = gate(d, "goal.json", "--no-render"); return refused(r, "missing-fact: '62%'"), r


def goal_loosened(d):
    g = setup(d, dict(must_contain=["62%"])); gate(d, "goal.json", "--no-render")
    g["must_contain"] = []; save(d, g); r = gate(d, "goal.json", "--no-render"); return refused(r, "goal-loosened"), r


def goal_tightened_ok(d):
    g = setup(d); gate(d, "goal.json", "--no-render")
    g["must_contain"].append("Dodi"); save(d, g); r = gate(d, "goal.json", "--no-render"); return r[0] == 0, r


def reset_no_reason(d): setup(d); r = gate(d, "goal.json", "--no-render", "--reset"); return refused(r, "--reset needs"), r


def edit_after_pass(d):
    setup(d); gate(d, "goal.json"); deck(d / "deck.pptx", card="Owner: Budi. Due 22 Dec 2026.")
    r = gate(d, "--verify", "goal.json"); return refused(r, "STALE"), r


def fail_voids_receipt(d):
    g = setup(d); gate(d, "goal.json"); g["must_contain"].append("62%"); save(d, g); gate(d, "goal.json", "--no-render")
    r = gate(d, "--verify", "goal.json"); return refused(r, "STALE no receipt"), r


def no_render_no_receipt(d): setup(d); gate(d, "goal.json", "--no-render"); r = gate(d, "--verify", "goal.json"); return refused(r, "STALE no receipt"), r


def copy_differs(d):
    setup(d, dict(deliverables=["animated.pptx"])); deck(d / "animated.pptx", card="Owner: Rina. Due 23 Dec 2026.")
    r = gate(d, "goal.json", "--no-render"); return refused(r, "deliverable-differs"), r


def open_promise_shown(d): setup(d, dict(open=["Weekly report starts in January"])); r = gate(d, "goal.json"); return r[0] == 0 and "OPEN  user must decide: Weekly report" in r[1], r


CASES = [clean, collision, box_escape, number_no_source, planned_no_reason, value_only, false_quote, true_quote_ok, self_source, missing_fact, goal_loosened, goal_tightened_ok,
         reset_no_reason, edit_after_pass, fail_voids_receipt, no_render_no_receipt, copy_differs, open_promise_shown]


def blast(d, *a):
    r = subprocess.run([sys.executable, str(GATE.with_name("blast.py")), *a], capture_output=True, text=True, cwd=d)
    return r.returncode, r.stdout + r.stderr


def blast_hidden_places(d):
    """The old value is gone from the slide but stands in the notes, the chart and its workbook."""
    from pptx.chart.data import CategoryChartData
    from pptx.enum.chart import XL_CHART_TYPE
    deck(d / "a.pptx", headline="Adoption reached 41% of units"); prs = Presentation(d / "a.pptx"); s = prs.slides[0]
    s.notes_slide.notes_text_frame.text = "Say that 37 % of units use it."
    c = CategoryChartData(); c.categories = ["Pilot"]; c.add_series("Share", (0.37,))
    s.shapes.add_chart(XL_CHART_TYPE.BAR_CLUSTERED, Inches(6), Inches(4), Inches(4), Inches(1.5), c); prs.save(d / "a.pptx")
    r = blast(d, "37%", "a.pptx"); return r[0] == 1 and all(x in r[1] for x in ("slide 1, notes", "slide 1, chart:", "chart workbook")), r


def blast_clean(d): deck(d / "a.pptx", headline="Adoption reached 41% of 1,370 units, 137% of plan"); r = blast(d, "37%", "a.pptx"); return r[0] == 0, r
def blast_split_runs(d):
    deck(d / "a.pptx"); prs = Presentation(d / "a.pptx"); p = prs.slides[0].shapes.title.text_frame.paragraphs[0]
    p.runs[0].text = "Owner: Ri"; p.add_run().text = "na Sari"; prs.save(d / "a.pptx"); r = blast(d, "rina sari", "a.pptx"); return r[0] == 1 and "Rina Sari" in r[1], r
def blast_unreadable(d): (d / "a.pptx").write_text("not a deck"); r = blast(d, "37%", "a.pptx"); return r[0] == 1 and "NOT CHECKED" in r[1], r


CASES += [blast_hidden_places, blast_clean, blast_split_runs, blast_unreadable]


def one(c):
    with tempfile.TemporaryDirectory() as t:
        try: ok, r = c(Path(t))
        except Exception as e: ok, r = False, (None, repr(e))
    return c.__name__, ok, r


if __name__ == "__main__":
    pick = [c for c in CASES if not sys.argv[1:] or c.__name__ in sys.argv[1:]]
    with ThreadPoolExecutor(4) as ex: res = list(ex.map(one, pick))
    for n, ok, r in res:
        print("ok  " if ok else "MISS", n)
        if not ok: print("     " + str(r[1]).replace("\n", "\n     ")[:900])
    bad = sum(not ok for _, ok, _ in res)
    print(f"-- {len(res) - bad}/{len(res)} cases hold")
    sys.exit(1 if bad else 0)
