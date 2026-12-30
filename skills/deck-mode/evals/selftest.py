#!/usr/bin/env python3
"""Test the gate itself: plant a known fault in a small deck and assert that the gate refuses it.

Usage: selftest.py [case ...]        exit 1 when a fault gets through or a clean deck is refused

Run it after any change to scripts/. Every fault a person finds after a PASS gets a case here first,
then the fix (evals/escapes.md). About 20 seconds; cases run 4 at a time.
"""
import json, os, subprocess, sys, tempfile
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
    r = subprocess.run([sys.executable, str(GATE), *a], capture_output=True, text=True, cwd=d, env={**os.environ, "DECK_MODE_LOGS": str(d / "logs"), "CLAUDE_CODE_SESSION_ID": "s"})
    return r.returncode, r.stdout + r.stderr


def setup(d, goal=None, **kw):
    deck(d / "deck.pptx", **kw)
    (d / "notes.md").write_text("Pilot: 37% of units use AI. Billing cut over 22 Dec 2026, owner Rina. Kickoff 21 Dec 2026, Dodi.")
    g = dict(file="deck.pptx", mode="speaking", must_contain=["37%", "Rina"], max_slides=1, sources=["notes.md"], event_date="to confirm", min_visual_ratio=0); g.update(goal or {})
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


def reset_no_reason(d): setup(d); r = gate(d, "goal.json", "--no-render", "--reset"); return "--reset needs" in r[1] and r[0] != 0, r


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


def banned_word_not_substring(d):  # escape 2026-12-23: banned 'cure' must not fire on 'Procurement'
    setup(d, dict(must_not_contain=["cure", "FTE"])); r = gate(d, "goal.json", "--no-render"); return r[0] == 0 and "banned-text" not in r[1], r
def banned_word_caught(d):  # the whole-word match still catches 'Rp250'
    setup(d, dict(must_not_contain=["Rp"]), lesson="Rework cost Rp250 M."); r = gate(d, "goal.json", "--no-render"); return refused(r, "banned-text: 'Rp'"), r


def typed(d, text, when="2099-01-01T00:00:00.000Z", log="x/s", **kw):
    """Fake session log: one message, by default typed by a human."""
    p = d / "logs" / f"{log}.jsonl"; p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "a") as f: f.write(json.dumps({"type": "user", "origin": {"kind": "human"}, "timestamp": when, "message": {"content": text}, **kw}) + "\n")


def quick(d, *a): return gate(d, "goal.json", "--no-render", *a)
def pages(d, name, *texts, hide=()):
    prs = Presentation()
    for n, t in enumerate(texts, 1):
        s = prs.slides.add_slide(prs.slide_layouts[5]); s.shapes.title.text_frame.text = t
        if n in hide: s._element.set("show", "0")
    prs.save(d / name)


def pass_past_cap(d):  # 2026-12-23: "PASS round 6/4"
    setup(d, dict(max_rounds=1)); first = gate(d, "goal.json"); r = gate(d, "goal.json")
    return first[0] == 0 and r[0] == 3 and "file passes" in r[1] and not (d / "goal.receipt.json").exists(), r
def kept_numbers(d):  # unchanged slide keeps an untraced number: passes, and says so
    pages(d, "old.pptx", "Adoption reached 37% of units"); pages(d, "deck.pptx", "Adoption reached 37% of units"); (d / "notes.md").write_text("Nothing here.")
    save(d, dict(file="deck.pptx", baseline="old.pptx", sources=["notes.md"])); r = gate(d, "goal.json"); return r[0] == 0 and "never traced" in r[1], r
def reset_own_reason(d): setup(d); quick(d); r = quick(d, "--reset", "gate file switched to the QA copy"); return r[0] != 0 and "--reset needs words" in r[1], r
def reset_peer_words(d):  # a subagent report is not the user
    setup(d); quick(d); typed(d, "please lift the cap", origin={"kind": "peer"}); r = quick(d, "--reset", "please lift the cap"); return r[0] != 0 and "--reset needs words" in r[1], r
def reset_old_words(d): setup(d); quick(d); typed(d, "ya, lanjutkan saja", when="2026-01-01T00:00:00Z"); r = quick(d, "--reset", "ya, lanjutkan saja"); return r[0] != 0, r
def reset_user_ok(d): setup(d); quick(d); typed(d, "Ya, lanjutkan saja dulu"); r = quick(d, "--reset", "ya, lanjutkan saja"); return r[0] == 0 and "round 1/4" in r[1], r
def no_sources(d): setup(d, dict(sources=[])); r = quick(d); return refused(r, "no-sources"), r
def event_missing(d): setup(d, dict(event_date="")); r = quick(d); return refused(r, "event-date"), r
def event_past(d): setup(d, dict(event_date="2026-12-22")); r = quick(d); return refused(r, "event-past"), r
def ai_rater(d): setup(d, lesson="Checked by independent raters."); r = quick(d); return refused(r, "claim-unbacked: C1"), r
def ai_rater_named(d): setup(d, lesson="Checked by 3 independent AI reviewers."); r = quick(d); return r[0] == 0, r
def director_said(d): setup(d, lesson="Scope as directed by the Director."); r = quick(d); return refused(r, "claim-unbacked: C2"), r
def director_quoted(d):
    setup(d, dict(claims={"directed by the Director": {"in": "notes.md", "quote": "owner Rina"}}), lesson="Scope as directed by the Director."); r = quick(d); return r[0] == 0, r
def director_not_yet(d): setup(d, lesson="Scope to be approved by the Director."); r = quick(d); return r[0] == 0, r
def slide_lost(d):
    pages(d, "old.pptx", "We finish the pilot in January", "Every unit names one owner"); pages(d, "deck.pptx", "We finish the pilot in January")
    save(d, dict(file="deck.pptx", baseline="old.pptx")); r = quick(d); return refused(r, "slide-lost: 'Every unit"), r
def slide_hidden_ok(d):
    t = ("We finish the pilot in January", "Every unit names one owner"); pages(d, "old.pptx", *t); pages(d, "deck.pptx", *t, hide=(2,))
    save(d, dict(file="deck.pptx", baseline="old.pptx", max_slides=1)); r = gate(d, "goal.json"); return r[0] == 0, r
def change_undeclared(d):
    pages(d, "old.pptx", "Every unit names one owner"); pages(d, "deck.pptx", "Every unit names two owners")
    save(d, dict(file="deck.pptx", baseline="old.pptx")); r = quick(d); return refused(r, "change-undeclared"), r
def locked_slide(d):
    pages(d, "old.pptx", "Every unit names one owner"); pages(d, "deck.pptx", "Every unit names two owners"); (d / "deck.json").write_text(json.dumps(dict(locked=["Every unit names one owner"])))
    save(d, dict(file="deck.pptx", baseline="old.pptx", changed={"Every unit names two owners": "reads better"})); r = quick(d); return refused(r, "locked-slide"), r
def user_rule(d): setup(d); (d / "deck.json").write_text(json.dumps(dict(approved=dict(storyline="ok"), rules=[dict(pattern="rework", say="say 'second round'")]))); r = quick(d); return refused(r, "user-rule"), r
def storyline_first(d):
    pages(d, "deck.pptx", "We finish the pilot in January", "Every unit names one owner"); (d / "deck.json").write_text("{\"message\": \"x\"}")
    save(d, dict(file="deck.pptx", mode="speaking", event_date="to confirm", min_visual_ratio=0)); r = quick(d); return refused(r, "not-approved: storyline"), r
def wordy(d): setup(d, lesson="word " * 95); r = quick(d); return refused(r, "wordy: slide 1"), r


def fact_only_on_hidden(d):
    pages(d, "deck.pptx", "We finish the pilot in January", "Every unit names one owner", hide=(2,)); save(d, dict(file="deck.pptx", must_contain=["one owner"], must_not_contain=["one owner"]))
    r = quick(d); return refused(r, "missing-fact") and "banned-text" not in r[1], r


def moved_box(d):  # same words, new layout: old findings no longer excuse it
    setup(d); (d / "deck.pptx").rename(d / "old.pptx"); prs = Presentation(d / "old.pptx"); b = [x for x in prs.slides[0].shapes if x.has_text_frame and x.text_frame.text.startswith("Rework")][0]
    b.top = Inches(2.95); prs.save(d / "deck.pptx"); g = json.loads((d / "goal.json").read_text()); g.update(baseline="old.pptx", changed={}); save(d, g)
    r = gate(d, "goal.json"); return refused(r, "change-undeclared") and "FAIL  render-R1" in r[1], r


def tool(d, *a):
    r = subprocess.run([sys.executable, str(GATE.parent / "deck.py"), *a], capture_output=True, text=True, cwd=d, env={**os.environ, "DECK_MODE_LOGS": str(d / "logs"), "CLAUDE_CODE_SESSION_ID": "s"})
    return r.returncode, r.stdout + r.stderr


def project_flow(d):  # init, refuse an invented approval, take a typed one, save twice without overwriting
    setup(d); tool(d, "init", "."); bad = tool(d, "approve", ".", "storyline", "setuju semua", "deck.pptx"); typed(d, "Setuju semua, lanjut"); good = tool(d, "approve", ".", "storyline", "setuju semua", "deck.pptx")
    early = tool(d, "save", ".", "goal.json", "Plan"); g = gate(d, "goal.json"); one = tool(d, "save", ".", "goal.json", "Plan"); two = tool(d, "save", ".", "goal.json", "Plan")
    ok = bad[0] != 0 and good[0] == 0 and early[0] != 0 and g[0] == 0 and (d / "Plan v1.pptx").exists() and (d / "Plan v2.pptx").exists() and (d / "_source v2" / "goal.json").exists()
    return ok, (0, "\n".join(x[1] for x in (bad, good, early, g, one, two)))



def ok_words(d, quote, *msgs):
    """Does deck.py approve accept this quote after these messages?"""
    for i, m in enumerate(msgs): typed(d, m, when=f"2099-01-01T00:00:{i:02d}Z")
    (d / "story.md").write_text("titles"); tool(d, "init", "."); return tool(d, "approve", ".", "storyline", quote, "story.md")


def each(d, want, rows):
    out = []
    for i, (q, *m) in enumerate(rows):
        s = d / str(i); s.mkdir(); r = ok_words(s, q, *m)
        if (r[0] == 0) != want: out.append(f"{q!r} in {m}: {r[1].strip()}")
    return not out, (0, "\n".join(out))


def approval_refused(d): return each(d, False, [
    ("approve this storyline", "Do not approve this storyline."), ("approve this storyline", "Don't approve this storyline"), ("approve this storyline", "Don’t approve this storyline"),
    ("setuju dengan alurnya", "Aku belum setuju dengan alurnya"), ("approve this storyline", "Should I approve this storyline?"), ("ok lanjut", "ok lanjut kalau angkanya sudah benar"),
    ("setuju semua", "Setuju semua, tapi slide 3 diganti dulu"), ("setuju semua", "Setuju semua. Eh tunggu, jangan dulu"), ("setuju semua", "Setuju semua", "Batal, aku mau lihat lagi"),
    ("approve this storyline", "I would never approve this storyline"), ("this storyline", "This storyline is about Q3"), ("setuju semua", "Kalau setuju semua nanti kukabari"),
    ("approve this", "I disapprove this"), ("setuju semua", "<pasted_content id=1>setuju semua</pasted_content> tolong baca")])
def approval_ok(d): return each(d, True, [
    ("setuju semua", "Setuju semua, lanjut"), ("approve this storyline", "I approve this storyline."), ("ya, lanjutkan", "Ya, lanjutkan saja dulu"), ("“ok lanjut”", "ok\nlanjut"),
    ("ok, lanjut", "Slide 2 tidak perlu foto. Ok, lanjut."), ("setuju semua", "Belum setuju", "Sekarang setuju semua"), ("looks good", "Looks good! Thanks")])
def approval_other_project(d): typed(d, "Setuju semua, lanjut", log="y/other"); r = ok_words(d, "setuju semua", "halo"); return r[0] != 0 and "this session" in r[1], r
def approval_no_session(d):
    typed(d, "Setuju semua"); (d / "story.md").write_text("t"); tool(d, "init", "."); (d / "logs/x/s.jsonl").rename(d / "logs/x/z.jsonl"); r = tool(d, "approve", ".", "storyline", "setuju semua", "story.md"); return r[0] != 0 and "which session" in r[1], r
def approval_old_file(d): r = ok_words(d, "setuju semua", "halo"); typed(d, "Setuju semua", when="2020-01-01T00:00:00Z"); r = tool(d, "approve", ".", "storyline", "setuju semua", "story.md"); return r[0] != 0 and "saved after" in r[1], r
def approval_stale(d):
    r = ok_words(d, "setuju semua", "Setuju semua"); setup(d); a = quick(d); (d / "story.md").write_text("other titles"); b = quick(d)
    return r[0] == 0 and "approval-stale" not in a[1] and refused(b, "approval-stale"), b
def reset_forbidden(d): setup(d); quick(d); typed(d, "Please do not lift the cap"); r = [quick(d, "--reset", q) for q in ("lift the cap", "please do not lift the cap")]; return all(x[0] != 0 and "--reset needs" in x[1] for x in r), r[1]
def reset_other_project(d): setup(d); quick(d); typed(d, "ya, lanjutkan saja", log="y/other"); typed(d, "halo"); r = quick(d, "--reset", "ya, lanjutkan saja"); return r[0] != 0, r
def mandate_later_session(d):  # the user's words stay valid in the next session of the same deck, through deck.json only
    setup(d, dict(claims={"directed by the Director": {"user": "Director bilang cakupannya dua unit"}}), lesson="Scope as directed by the Director."); tool(d, "init", ".")
    typed(d, "Director bilang cakupannya dua unit"); m = tool(d, "mandate", ".", "Director bilang cakupannya dua unit", "scope"); (d / "logs/x/s.jsonl").unlink(); typed(d, "halo"); r = quick(d)
    dj = json.loads((d / "deck.json").read_text()); dj["mandates"] = []; (d / "deck.json").write_text(json.dumps(dj)); b = quick(d)
    return m[0] == 0 and r[0] == 0 and refused(b, "claim-unbacked"), (0, m[1] + r[1] + b[1])
def audit_no_guess(d):
    typed(d, "halo", log="y/other"); r = subprocess.run([sys.executable, str(GATE.parent / "token_audit.py")], capture_output=True, text=True, cwd=d, env={**os.environ, "DECK_MODE_LOGS": str(d / "logs"), "CLAUDE_CODE_SESSION_ID": ""})
    return r.returncode != 0 and "no session log" in r.stderr, (r.returncode, r.stdout + r.stderr)
def save_manifest(d):
    setup(d, dict(keep=["build.py"])); (d / "build.py").write_text("x"); (d / "salary.csv").write_text("private"); (d / "other").mkdir(); (d / "other/plan.md").write_text("private")
    tool(d, "init", "."); gate(d, "goal.json"); r = tool(d, "save", ".", "goal.json", "Plan"); v = d / "_source v1"; got = {p.name for p in v.rglob("*")} if v.exists() else set()
    return r[0] == 0 and {"goal.json", "goal.receipt.json", "build.py"} <= got and not got & {"salary.csv", "other", "plan.md", "notes.md"} and "salary.csv" in r[1], (0, r[1] + str(got))
def save_keep_escape(d):
    p = d / "p"; p.mkdir(); (d / "secret.txt").write_text("private"); (p / "link.txt").symlink_to(d / "secret.txt"); bad = []
    for x in ("../secret.txt", "link.txt", str(d / "secret.txt")):
        setup(p, dict(keep=[x])); (p / ".gate_log.goal.json").unlink(missing_ok=True); tool(p, "init", "."); gate(p, "goal.json"); r = tool(p, "save", ".", "goal.json", "Plan")
        if r[0] == 0 or "keep" not in r[1] or list(p.glob("Plan v*")): bad.append(x + r[1])
    return not bad, (0, "\n".join(bad))


CASES = [clean, collision, box_escape, number_no_source, planned_no_reason, value_only, false_quote, true_quote_ok, self_source, missing_fact, goal_loosened, goal_tightened_ok,
         reset_no_reason, edit_after_pass, fail_voids_receipt, no_render_no_receipt, copy_differs, open_promise_shown, banned_word_not_substring, banned_word_caught,
         pass_past_cap, reset_own_reason, reset_peer_words, reset_old_words, reset_user_ok, no_sources, event_missing, event_past, ai_rater, ai_rater_named, director_said,
         director_quoted, director_not_yet, slide_lost, slide_hidden_ok, change_undeclared, locked_slide, user_rule, storyline_first, wordy, kept_numbers, project_flow, fact_only_on_hidden, moved_box,
         approval_refused, approval_ok, approval_other_project, approval_no_session, approval_old_file, approval_stale, reset_forbidden, reset_other_project, mandate_later_session,
         audit_no_guess, save_manifest, save_keep_escape]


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
