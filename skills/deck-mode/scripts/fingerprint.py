#!/usr/bin/env python3
"""Style fingerprint: what decks the user really presented look like, and how far a new deck drifts from them.

Usage:
  fingerprint.py build deck1.pptx deck2.pptx ... --out STYLE_DIR/fingerprint.json
  fingerprint.py compare deck.pptx STYLE_DIR/fingerprint.json        exit 1 when more metrics drift than max_drift

Build it only from decks that were presented or approved (date-prefixed finals, "(presented)", "vFinal"),
never from drafts: the fingerprint is the target, drafts are what it corrects.

For each deck-level metric (deckstats.deck_summary) the fingerprint keeps the range of the corpus (low, high,
widened by a margin). A new deck's metric outside that range is drift. Drift is what makes a deck read as
"generated": titles longer than the user ever writes, one layout repeated, more words per slide, one title formula.
"""
import argparse, json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from deckstats import slide_stats, deck_summary

METRICS = {  # metric: (margin added to the corpus range, explanation for a drift line)
    "title_words_median": (1, "title length in words"),
    "title_sentence_share": (0.1, "share of titles that are full sentences"),
    "title_same_punct_share": (0.1, "share of titles using the same ';' / ':' formula"),
    "words_per_slide_median": (15, "words per slide"),
    "numbers_per_slide_median": (2, "numbers per slide"),
    "visual_share": (0.1, "share of slides with a visual"),
    "table_share": (0.1, "share of slides with a table"),
    "layout_repeat_share": (0.1, "share of slides using the most common layout"),
}


def build(a):
    decks = []
    for d in a.decks:
        try:
            s = deck_summary(slide_stats(d)); s["deck"] = Path(d).name; decks.append(s)
            print(f"{Path(d).name[:60]:60} slides={s['slides']:3} title_words={s['title_words_median']} words/slide={s['words_per_slide_median']} visual={s['visual_share']:.0%}")
        except Exception as e:
            print(f"skip {d}: {e}")
    fp = dict(corpus=[d["deck"] for d in decks], metrics={})
    for m, (margin, _) in METRICS.items():
        vals = sorted(d[m] for d in decks)
        # drop the single most extreme deck on each side when the corpus is big enough
        core = vals[1:-1] if len(vals) >= 6 else vals
        fp["metrics"][m] = dict(low=round(max(0, core[0] - margin), 2), high=round(core[-1] + margin, 2),
                                median=round(vals[len(vals) // 2], 2))
    from collections import Counter
    fp["fonts"] = [f for f, _ in Counter(f for d in decks for f in d["fonts"]).most_common(4)]
    fp["palette"] = [c for c, _ in Counter(c for d in decks for c in d["palette"]).most_common(10)]
    fp["languages"] = dict(Counter(d["lang"] for d in decks))
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(fp, indent=1, ensure_ascii=False))
    print(f"\nfingerprint of {len(decks)} decks -> {a.out}")
    for m, r in fp["metrics"].items(): print(f"  {m:26} {r['low']:>6} .. {r['high']:<6} median {r['median']}")


def drift(deck, fp_path):
    fp = json.loads(Path(fp_path).read_text())
    s = deck_summary(slide_stats(deck)); out = []
    for m, r in fp["metrics"].items():
        v = s.get(m)
        if v is None: continue
        if v < r["low"] or v > r["high"]:
            side = "above" if v > r["high"] else "below"
            out.append((m, v, r, f"{METRICS.get(m, (0, m))[1]} is {v:.2f} ({side} the {r['low']}..{r['high']} of presented decks, median {r['median']})"
                        if isinstance(v, float) else f"{METRICS.get(m, (0, m))[1]} is {v} ({side} {r['low']}..{r['high']}, median {r['median']})"))
    return s, out


def compare(a):
    s, out = drift(a.deck, a.fingerprint)
    for _, _, _, msg in out: print("DRIFT", msg)
    print(f"-- {len(out)} of {len(json.loads(Path(a.fingerprint).read_text())['metrics'])} style metrics outside the presented-deck range (max {a.max_drift})")
    sys.exit(1 if len(out) > a.max_drift else 0)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    b = sp.add_parser("build"); b.add_argument("decks", nargs="+"); b.add_argument("--out", required=True)
    c = sp.add_parser("compare"); c.add_argument("deck"); c.add_argument("fingerprint"); c.add_argument("--max-drift", type=int, default=1)
    a = ap.parse_args()
    build(a) if a.cmd == "build" else compare(a)


if __name__ == "__main__":
    main()
