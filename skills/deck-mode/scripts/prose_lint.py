#!/usr/bin/env python3
"""Prose lint (unslop) for .pptx, .docx, .md and .txt, English and Indonesian.

Usage: prose_lint.py file [--json]
Rule ids match references/unslop.md. Exit 1 when any ERROR is found.
"""
import argparse, json, re, sys
from pathlib import Path

def W(*words):  # whole-word, case-insensitive alternation
    return re.compile(r"(?<!\w)(" + "|".join(words) + r")(?!\w)", re.I)

RULES = [
    ("7",  "WARN", "AI vocabulary", W(
        "additionally", "crucial", "delve", "delves", "enhance", "enhances", "foster", "fosters", "landscape",
        "pivotal", "showcase", "showcases", "testament", "underscore", "underscores", "vibrant", "seamless",
        "seamlessly", "robust", "leverage", "leverages", "leveraging", "unlock", "unlocks", "empower", "empowers",
        "holistic", "synergy", "synergies", "game-changer", "cutting-edge", "best-in-class", "world-class",
        "krusial", "holistik", "sinergi", "komprehensif", "lanskap", "memainkan peran penting", "menjadi kunci",
        "di era digital", "tidak dapat dipungkiri", "perlu dicatat bahwa", "perlu diingat bahwa",
        "dengan demikian dapat disimpulkan", "secara holistik", "mendayagunakan")),
    ("8",  "WARN", "say is/has", W("serves as", "stands as", "boasts", "hadir sebagai", "berperan sebagai")),
    ("9",  "WARN", "not just X but Y", re.compile(r"\bnot (just|only)\b.{0,80}\bbut\b|\btidak hanya\b.{0,80}\b(tetapi|namun|melainkan)\b", re.I)),
    ("13", "WARN", "dash as punctuation", re.compile(r"—|(?<!\d)\s–\s(?!\d)|\s--\s")),
    ("18", "WARN", "decorative emoji", re.compile("[\U0001F300-\U0001FAFF☀-⛿✀-➿](?<![✓✔●▲▼✗])")),
    ("20", "ERROR", "chatbot phrase", W("i hope this helps", "let me know if", "here is your", "here's your", "semoga bermanfaat",
        "berikut adalah deck", "as an ai", "feel free to")),
    ("23", "WARN", "filler", W("in order to", "it is important to note that", "it is worth noting", "dalam rangka",
        "adapun", "perlu diketahui bahwa")),
    ("25", "WARN", "generic closing", W("together we can", "the future is bright", "mari bersama", "bersama kita bisa",
        "menuju masa depan", "journey ahead")),
    ("31", "WARN", "plain word", W("utilize", "utilise", "utilization", "utilizing")),
    ("D1", "ERROR", "workflow metadata", W("option [a-d]", "variant [a-d]", "draft v\\d+", "todo", "lorem ipsum",
        "\\[insert[^\\]]*\\]", "placeholder")),
]
# rule 30: intensifier with no number in the same sentence
INTENS = W("significantly", "dramatically", "substantially", "greatly", "secara signifikan", "signifikan", "sangat", "drastis")
NUM = re.compile(r"\d")

def blocks(path):
    p = Path(path); ext = p.suffix.lower()
    if ext == ".pptx":
        from pptx import Presentation
        prs = Presentation(path)
        for i, s in enumerate(prs.slides, 1):
            def walk(shapes):
                for sh in shapes:
                    if sh.shape_type == 6: yield from walk(sh.shapes)
                    elif sh.has_text_frame:
                        for para in sh.text_frame.paragraphs: yield para.text
                    elif getattr(sh, "has_table", False) and sh.has_table:
                        for row in sh.table.rows:
                            for c in row.cells: yield c.text
            for t in walk(s.shapes):
                if t.strip(): yield f"slide {i}", t
            if s.has_notes_slide and s.notes_slide.notes_text_frame.text.strip():
                yield f"slide {i} notes", s.notes_slide.notes_text_frame.text
    elif ext == ".docx":
        import docx
        d = docx.Document(path)
        for i, para in enumerate(d.paragraphs, 1):
            if para.text.strip(): yield f"para {i}", para.text
        for ti, t in enumerate(d.tables, 1):
            for row in t.rows:
                for c in row.cells:
                    if c.text.strip(): yield f"table {ti}", c.text
    else:
        for i, line in enumerate(Path(path).read_text(encoding="utf-8").splitlines(), 1):
            if line.strip() and not line.startswith("```"): yield f"line {i}", line

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("file"); ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    out, seen = [], set()
    for where, text in blocks(a.file):
        for rid, lvl, label, rx in RULES:
            for m in rx.finditer(text):
                key = (where, rid, m.group(0).lower())
                if key in seen: continue
                seen.add(key)
                out.append(dict(level=lvl, rule=rid, where=where, label=label, match=m.group(0), text=text[:90]))
        for sent in re.split(r"(?<=[.!?])\s+", text):
            m = INTENS.search(sent)
            if m and not NUM.search(sent):
                out.append(dict(level="WARN", rule="30", where=where, label="intensifier without a number", match=m.group(0), text=sent[:90]))
    if a.json: print(json.dumps(out, indent=1, ensure_ascii=False))
    else:
        for o in out: print(f"{o['level']:5} {o['rule']:3} {o['where']:14} {o['label']}: {o['match']!r} in \"{o['text']}\"")
        print(f"-- {sum(o['level']=='ERROR' for o in out)} ERROR, {sum(o['level']=='WARN' for o in out)} WARN. Rules: references/unslop.md")
    sys.exit(1 if any(o["level"] == "ERROR" for o in out) else 0)

if __name__ == "__main__":
    main()
