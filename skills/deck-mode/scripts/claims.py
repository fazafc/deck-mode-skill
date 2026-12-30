#!/usr/bin/env python3
"""Who says so? Find lines, notes and hidden slides included, that borrow someone's authority.

Usage: claims.py deck.pptx [goal.json]          exit 1 on an unbacked claim

  C1 ai-as-human     raters, reviewers or testers with no word that says they were AI. Declare real people in "claims".
  C2 who-said-it     "as directed by the Director", "disetujui BOD": needs a quote from a source or from the user.

goal.json: "claims": {"words from the line": {"in": "mom.docx", "quote": "..."}      a source document says it
                                             {"user": "..."}                         the user typed it, about that person}
"""
import json, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
WHO = r"(?:director|direktur|dir\.? \w+|ceo|bod|board|komisaris|management|manajemen|pak \w+|ibu \w+|bu \w+)"
RATER = re.compile(r"\b(?:(?:independent|blind|external)\s+(?:\w+\s+)?(?:raters?|reviewers?|assessors?|experts?|panel)"
                   r"|(?:\d+|two|three|four|five)\s+(?:raters|reviewers|assessors)"
                   r"|(?:penilai|pengulas|penguji|reviewer|ahli)\s+(?:independen|buta|eksternal))\b", re.I)
SAID = re.compile(r"\b(?:(?:directed|approved|endorsed|confirmed|decided|requested)\s+by\s+(?:the\s+)?" + WHO +
                  r"|(?:arahan|persetujuan|keputusan|permintaan)\s+" + WHO +
                  r"|(?:diarahkan|disetujui|diputuskan|dikonfirmasi|diminta)\s+(?:oleh\s+)?" + WHO + r")\b", re.I)
AI = re.compile(r"\bAI\b|\bLLM\b|\bClaude\b|language model")
NEG = re.compile(r"\b(?:to be|not yet|belum|until|before|perlu|must be|harus)\b[^.]{0,25}$", re.I)


def lines(deck):
    from number_trace import source_text
    if deck.suffix == ".pptx":
        from extract_pptx import inventory
        for i in inventory(deck):
            for t in [i["title"], *i["texts"], *(" | ".join(r) for tb in i["tables"] for r in tb), i["notes"]]:
                for s in re.split(r"(?<=[.;!?])\s+|\n+", t):
                    if s.strip(): yield i["slide"], s.strip()
    else:
        for s in re.split(r"(?<=[.;!?])\s+|\n+", source_text(deck)):
            if s.strip(): yield 0, s.strip()


def backed(s, goal, base):
    from number_trace import source_text
    from userlog import on_record
    dj = base / goal.get("project", "deck.json"); proj = json.loads(dj.read_text()) if dj.is_file() else {}
    for key, c in goal.get("claims", {}).items():
        if key.lower() not in s.lower(): continue
        if c.get("user"): return "" if on_record(c["user"], proj) else f"the user did not type {c['user'][:50]!r} in this session, and no mandate in deck.json holds it"
        p = base / Path(c.get("in", "")).expanduser()
        if not p.is_file(): return f"source {c.get('in')!r} not found"
        q = " ".join(c.get("quote", "").split()).lower()
        return "" if q and q in " ".join(source_text(p).split()).lower() else f"{p.name} does not say {q[:50]!r}"
    return None


def check(deck, goal=None, base=None):
    out, goal, base = [], goal or {}, base or Path(deck).parent
    for sn, s in lines(Path(deck)):
        for rule, rx in (("C1", RATER), ("C2", SAID)):
            m = rx.search(s)
            if not m or (rule == "C1" and AI.search(s)) or (rule == "C2" and NEG.search(s[:m.start()])): continue
            b = backed(s, goal, base)
            if b == "": continue
            why = b or ("say they were AI, or declare the people in \"claims\"" if rule == "C1"
                        else "quote a source or the user in \"claims\", or write 'to confirm with'")
            out.append((sn, rule, f"slide {sn} {m.group()!r} in {s[:80]!r}: {why}"))
    return out


if __name__ == "__main__":
    if len(sys.argv) < 2: sys.exit(__doc__)
    g = Path(sys.argv[2]).resolve() if len(sys.argv) > 2 else None
    r = check(Path(sys.argv[1]), json.loads(g.read_text()) if g else {}, g.parent if g else None)
    for _, rule, msg in r: print("ERROR", rule, msg)
    print(f"-- {len(r)} unbacked"); sys.exit(1 if r else 0)
