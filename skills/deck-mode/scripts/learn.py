#!/usr/bin/env python3
"""Learn from what the user changed: compare a draft with the version that was presented, and keep the lessons.

Usage:
  learn.py diff draft.pptx final.pptx [--out DIR]        report.md + candidates.json (nothing is saved as a lesson yet)
  learn.py accept candidates.json --ids C1,C3 --style DIR  add accepted candidates to DIR/lessons.json and DIR/lessons.md
  learn.py list --style DIR                               print the lessons
  learn.py check deck.pptx --style DIR [--mode speaking]  test a deck against every lesson that has a check; exit 1 on a miss

A lesson with a "check" is measurable (deckstats metric with min or max) and the gate enforces it through the
goal key "style_dir". Add "mode": "speaking" or "reading" to a check that holds only for that kind of deck
(density learned from a screen deck does not bind a pre-read). A lesson without one is guidance for the storyline and the critic.
A lesson seen in 2 or more debriefs is marked "rule": move it into the house style's DESIGN or a lint rule.
"""
import argparse, json, re, sys
from collections import Counter
from datetime import date
from difflib import SequenceMatcher
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from deckstats import slide_stats, deck_summary, WORD_RE, NUM_RE, ID_WORDS, EN_WORDS

STOP = ID_WORDS | EN_WORDS | set("a i you he she they them their its was were has have had do does did".split())


def match(draft, final):
    """For each final slide, the draft slide it came from (or None). Titles weigh more than body text:
    a final often keeps the idea and the title while the body is rewritten."""
    def sim(a, b): return SequenceMatcher(None, a.lower()[:1500], b.lower()[:1500]).ratio()
    scores = []
    for fi, f in enumerate(final):
        for di, d in enumerate(draft):
            t = sim(f["title"], d["title"]) if f["title"] and d["title"] else 0
            b = sim("\n".join(f["texts"]), "\n".join(d["texts"]))
            score = max(t, 0.6 * t + 0.4 * b, b)
            if t >= 0.55 or score >= 0.4: scores.append((score, fi, di))
    pairs = {fi: (None, 0) for fi in range(len(final))}
    used = set()
    for score, fi, di in sorted(scores, reverse=True):  # greedy best-first, one-to-one
        if pairs[fi][0] is None and di not in used:
            pairs[fi] = (draft[di], score); used.add(di)
    removed = [d for i, d in enumerate(draft) if i not in used]
    return [(final[fi], pairs[fi][0], pairs[fi][1]) for fi in range(len(final))], removed


def terms(stats):
    c = Counter()
    for s in stats:
        for w in WORD_RE.findall(s["title"] + " " + " ".join(s["texts"])):
            if len(w) > 3 and w.lower() not in STOP: c[w.lower()] += 1
    return c


def diff(a):
    D, F = slide_stats(a.draft), slide_stats(a.final)
    ds, fs = deck_summary(D), deck_summary(F)
    pairs, removed = match(D, F)
    C = []
    def cand(kind, rule, evidence, check=None):
        C.append(dict(id=f"C{len(C) + 1}", kind=kind, rule=rule, evidence=evidence, check=check))
    ev = f"{Path(a.draft).name} -> {Path(a.final).name}"

    if fs["slides"] > ds["slides"] and fs["words_per_slide_median"] < ds["words_per_slide_median"] * 0.85:
        cand("density", f"Split instead of packing: the final has {fs['slides']} slides at ~{fs['words_per_slide_median']} words each; the draft had {ds['slides']} at ~{ds['words_per_slide_median']}.",
             ev, {"metric": "words_per_slide_median", "max": round(fs["words_per_slide_median"] * 1.2)})
    elif fs["words_per_slide_median"] < ds["words_per_slide_median"] * 0.8:
        cand("density", f"Fewer words per slide: ~{fs['words_per_slide_median']} in the final vs ~{ds['words_per_slide_median']} in the draft.",
             ev, {"metric": "words_per_slide_median", "max": round(fs["words_per_slide_median"] * 1.2)})
    if abs(fs["title_words_median"] - ds["title_words_median"]) >= 2:
        d = "Shorter" if fs["title_words_median"] < ds["title_words_median"] else "Longer"
        lim = {"max": fs["title_words_median"] + 2} if d == "Shorter" else {"min": max(1, fs["title_words_median"] - 2)}
        cand("titles", f"{d} titles: about {fs['title_words_median']} words (draft {ds['title_words_median']}).", ev, {"metric": "title_words_median", **lim})
    if ds["title_same_punct_share"] >= 0.4 and fs["title_same_punct_share"] < ds["title_same_punct_share"] - 0.15:
        cand("titles", "Do not repeat one title formula (the same ';' or ':' split on many titles).", ev,
             {"metric": "title_same_punct_share", "max": round(max(0.25, fs["title_same_punct_share"] + 0.1), 2)})
    if fs["title_sentence_share"] < ds["title_sentence_share"] - 0.15:
        tops = [p[0]["title"] for p in pairs if not p[0]["title_sentence"] and p[0]["title"]][:4]
        cand("titles", f"Not every title is a full sentence: section and framing slides keep short labels ({'; '.join(tops)}).", ev)
    if fs["visual_share"] > ds["visual_share"] + 0.15:
        cand("visual", f"More visual: {fs['visual_share']:.0%} of final slides carry a chart, picture, icon set, diagram or big number (draft {ds['visual_share']:.0%}).",
             ev, {"metric": "visual_share", "min": round(fs["visual_share"] - 0.1, 2)})
    if fs["table_share"] < ds["table_share"] - 0.15:
        cand("visual", f"Tables replaced: {fs['table_share']:.0%} of final slides have a table (draft {ds['table_share']:.0%}).", ev,
             {"metric": "table_share", "max": round(fs["table_share"] + 0.1, 2)})
    if fs["layout_repeat_share"] < ds["layout_repeat_share"] - 0.15:
        cand("layout", f"Vary the layout: the most common layout covers {fs['layout_repeat_share']:.0%} of final slides (draft {ds['layout_repeat_share']:.0%}).",
             ev, {"metric": "layout_repeat_share", "max": round(fs["layout_repeat_share"] + 0.1, 2)})
    if fs["notes_share"] > ds["notes_share"] + 0.3:
        cand("delivery", "Speaker notes on the slides: the final carries talking points in the notes.", ev, {"metric": "notes_share", "min": 0.5})
    if fs["lang"] != ds["lang"] and fs["lang"] != "?":
        cand("language", f"Language of the slides: {fs['lang']} (draft {ds['lang']}).", ev)
    if set(fs["palette"][:3]) != set(ds["palette"][:3]):
        cand("brand", f"Palette in the final: {', '.join(fs['palette'][:5])} (draft {', '.join(ds['palette'][:5])}). Check which style the final used.", ev)
    if fs["fonts"] and fs["fonts"] != ds["fonts"]:
        cand("brand", f"Fonts in the final: {', '.join(fs['fonts'])} (draft {', '.join(ds['fonts']) or 'theme default'}).", ev)

    new = [p[0] for p in pairs if p[1] is None]
    first, last = F[0]["title"] if F else "", F[-1]["title"] if F else ""
    if new:
        names = [s["title"][:50] or f"slide {s['slide']}" for s in new]
        cand("structure", f"Slides the final added: {'; '.join(names[:8])}.", ev)
    if removed:
        cand("structure", f"Draft slides the final dropped: {'; '.join(s['title'][:50] for s in removed[:6])}.", ev)
    rew = [(p[1]["title"], p[0]["title"]) for p in pairs if p[1] is not None and p[1]["title"].strip() != p[0]["title"].strip()]
    if rew:
        cand("voice", "Title rewrites (draft -> final), the Director's voice: " + " | ".join(f"'{d}' -> '{f}'" for d, f in rew[:6]), ev)
    dt, ft = terms(D), terms(F)
    gone = [w for w, n in dt.most_common(60) if ft[w] == 0][:10]
    came = [w for w, n in ft.most_common(80) if dt[w] == 0 and n >= 2][:12]
    if gone or came:
        cand("vocabulary", f"Words the final dropped: {', '.join(gone) or '-'}. Words it brought in: {', '.join(came) or '-'}.", ev)

    out = Path(a.out or Path(a.final).parent / "debrief"); out.mkdir(parents=True, exist_ok=True)
    (out / "candidates.json").write_text(json.dumps(dict(draft=str(a.draft), final=str(a.final), date=str(date.today()),
                                                         candidates=C), indent=1, ensure_ascii=False))
    rows = ["| metric | draft | final |", "|---|---|---|"] + [
        f"| {k} | {ds[k]:.2f} | {fs[k]:.2f} |" if isinstance(ds[k], float) else f"| {k} | {ds[k]} | {fs[k]} |"
        for k in ds if k not in ("fonts", "palette")]
    slides = ["| final | came from draft | title |", "|---|---|---|"] + [
        f"| {p[0]['slide']} | {p[1]['slide'] if p[1] else 'new'} | {p[0]['title'][:70]} |" for p in pairs]
    lines = [f"# Debrief: {Path(a.draft).name} -> {Path(a.final).name}", "", "## Measures", *rows, "", "## Slides", *slides, "",
             "## Candidate lessons (accept with: learn.py accept candidates.json --ids C1,C2 --style <house style dir>)", ""]
    lines += [f"- **{c['id']}** [{c['kind']}] {c['rule']}" + (f"  _check: {c['check']}_" if c["check"] else "") for c in C]
    (out / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines)); print(f"\nwrote {out / 'report.md'} and {out / 'candidates.json'}")


def load(style):
    p = Path(style) / "lessons.json"
    return p, (json.loads(p.read_text()) if p.exists() else [])


def render_md(style, L):
    lines = ["# Lessons", "", "Written by learn.py from debriefs (draft vs presented version). Status `rule`: seen 2+ times, move into DESIGN.md or a lint rule.", ""]
    for kind in sorted({l["kind"] for l in L}):
        lines.append(f"## {kind}")
        for l in L:
            if l["kind"] != kind: continue
            chk = f" Check: `{l['check']['metric']} {'<=' if 'max' in l['check'] else '>='} {l['check'].get('max', l['check'].get('min'))}`." if l.get("check") else ""
            lines.append(f"- **{l['id']}** ({l['status']}, seen {l['seen']}x, last {l['last']}) {l['rule']}{chk}")
            for e in l["evidence"][-3:]: lines.append(f"  - {e}")
        lines.append("")
    (Path(style) / "lessons.md").write_text("\n".join(lines), encoding="utf-8")


def accept(a):
    cj = json.loads(Path(a.candidates).read_text())
    ids = {i.strip() for i in a.ids.split(",")}
    p, L = load(a.style)
    for c in cj["candidates"]:
        if c["id"] not in ids: continue
        ev = f"{cj['date']}: {c['evidence']}"
        same = next((l for l in L if c.get("check") and l.get("check") and l["check"]["metric"] == c["check"]["metric"]), None)
        if same:
            same["seen"] += 1; same["evidence"].append(ev); same["last"] = cj["date"]
            same["rule"], same["check"] = c["rule"], c["check"]  # newest evidence sets the threshold
            if same["seen"] >= 2 and same["status"] != "rule":
                same["status"] = "rule"; print(f"PROMOTE {same['id']}: seen {same['seen']}x. Move it into the house style DESIGN.md or a lint rule.")
            print(f"updated {same['id']}: {same['rule']}")
        else:
            l = dict(id=f"L{len(L) + 1:03d}", kind=c["kind"], rule=c["rule"], check=c.get("check"), evidence=[ev],
                     seen=1, status="accepted", first=cj["date"], last=cj["date"])
            L.append(l); print(f"added {l['id']}: {l['rule']}")
    Path(a.style).mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(L, indent=1, ensure_ascii=False)); render_md(a.style, L)
    print(f"{len(L)} lessons in {p}")


def check_deck(deck, style, mode=None):
    """Return list of (lesson id, rule, ok, actual, limit) for lessons with checks.
    A check with "mode" (reading or speaking) applies only to decks of that mode: a lesson learned on a
    screen deck must not fail a dense pre-read."""
    _, L = load(style)
    s = deck_summary(slide_stats(deck)); res = []
    for l in L:
        c = l.get("check")
        if not c or c["metric"] not in s: continue
        if c.get("mode") and mode and c["mode"] != mode: continue
        v = s[c["metric"]]
        ok = (v <= c["max"]) if "max" in c else (v >= c["min"])
        res.append((l["id"], l["rule"], ok, v, c))
    return res


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    d = sp.add_parser("diff"); d.add_argument("draft"); d.add_argument("final"); d.add_argument("--out")
    c = sp.add_parser("accept"); c.add_argument("candidates"); c.add_argument("--ids", required=True); c.add_argument("--style", required=True)
    l = sp.add_parser("list"); l.add_argument("--style", required=True)
    k = sp.add_parser("check"); k.add_argument("deck"); k.add_argument("--style", required=True)
    k.add_argument("--mode", choices=["reading", "speaking"], help="skip lessons tied to the other mode")
    a = ap.parse_args()
    if a.cmd == "diff": diff(a)
    elif a.cmd == "accept": accept(a)
    elif a.cmd == "list":
        p = Path(a.style) / "lessons.md"; print(p.read_text() if p.exists() else "no lessons yet")
    else:
        res = check_deck(a.deck, a.style, a.mode)
        for i, r, ok, v, c in res:
            v = f"{v:.2f}" if isinstance(v, float) else v
            print(f"{'PASS' if ok else 'MISS'}  {i} {c['metric']}={v} ({'max' if 'max' in c else 'min'} {c.get('max', c.get('min'))}): {r[:90]}")
        print(f"-- {sum(1 for x in res if not x[2])} of {len(res)} measurable lessons missed")
        sys.exit(1 if any(not x[2] for x in res) else 0)


if __name__ == "__main__":
    main()
