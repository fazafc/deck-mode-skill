#!/usr/bin/env python3
"""The acceptance gate: one command that says whether a deck or document meets its goal file.

Usage: gate.py goal.json [--no-render] [--reset] [--quiet]
       --quiet hides lint WARN lines (FAIL lines and the PNG to look at stay): use it in fix rounds to save tokens

Exit codes: 0 PASS, 1 FAIL (fix and rerun), 3 ESCALATE (stop and brief the user).

goal.json, written in the framing step (all keys optional except "file"):
{
  "file": "out/deck.pptx",            path relative to goal.json, or absolute
  "audience": "CFO", "message": "one line",         for the critic and the escalation brief
  "mode": "reading" | "speaking",
  "safe_bottom": 6.75,
  "max_slides": 2, "min_slides": 1,  "max_pages": 2,
  "must_contain": ["Rp 40 B", "15 Jan 2027"],         facts that must survive every revision
  "must_not_contain": ["Option A"],
  "same_content_as": "old.pptx",       restyle: every text item of the old deck must still be there
  "titles_are_sentences": true,        every slide title has 4+ words (Agenda/Appendix exempt)
  "min_visual_ratio": 0.5,            share of content slides with a chart, picture, diagram or big number
  "style_dir": "~/.claude/skills/<house-style>",  learned style: fingerprint.json (drift from presented decks)
                                       and lessons.json (measurable lessons from debriefs); turns off the
                                       generic titles_are_sentences rule, the fingerprint decides titles
  "max_style_drift": 1,                style metrics allowed outside the presented-deck range (default 1)
  "max_warn": 5,                       lint WARN budget; omit for no limit
  "max_rounds": 4                      default 4
}

Rounds: each run is one round, logged in .gate_log.<goal name>.json next to the goal file. A failure seen in two
rounds in a row is a REPEAT: the plan, not the polish, is wrong. Past max_rounds the gate
returns ESCALATE. --reset starts a new round count after the user changes the goal.
"""
import json, re, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TITLE_EXEMPT = {"agenda", "appendix", "lampiran", "terima kasih", "thank you", "q&a"}


def norm(s):
    return re.sub(r"\s+", " ", s).strip().lower()


def texts_of(path):
    """(slide count or None, list of title strings, list of all text items)."""
    if path.suffix == ".pptx":
        sys.path.insert(0, str(HERE))
        from extract_pptx import inventory
        inv = inventory(path)
        items = []
        for it in inv:
            items += [it["title"]] + it["texts"] + [c for t in it["tables"] for row in t for c in row] + [it["notes"]]
        return len(inv), [it["title"] for it in inv], [i for i in items if i.strip()]
    import docx
    d = docx.Document(path)
    heads = [p.text for p in d.paragraphs if p.style.name.lower().startswith("heading") and p.text.strip()]
    items = [p.text for p in d.paragraphs if p.text.strip()] + [c.text for t in d.tables for r in t.rows for c in r.cells]
    return None, heads, items


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    return r.returncode, r.stdout


def check(goal, base, render=True):
    """Return (failures, info). Each failure is a short string with a stable prefix."""
    f = Path(goal["file"])
    f = f if f.is_absolute() else (base / f)
    fails, info = [], []
    if not f.exists():
        return [f"missing-file: {f}"], info
    n, titles, items = texts_of(f)
    blob = norm("\n".join(items))
    mode = goal.get("mode", "reading")

    if n is not None:
        if "max_slides" in goal and n > goal["max_slides"]:
            fails.append(f"slide-count: {n} slides, goal is at most {goal['max_slides']}")
        if "min_slides" in goal and n < goal["min_slides"]:
            fails.append(f"slide-count: {n} slides, goal is at least {goal['min_slides']} (split, don't shrink)")
        cmd = [sys.executable, str(HERE / "deck_lint.py"), str(f), "--mode", mode]
        if goal.get("safe_bottom"): cmd += ["--safe-bottom", str(goal["safe_bottom"])]
        code, out = run(cmd)
        errs = [l for l in out.splitlines() if l.startswith("ERROR")]
        warns = [l for l in out.splitlines() if l.startswith("WARN")]
        fails += [f"deck-lint: {l[6:].strip()}" for l in errs]
        if "max_warn" in goal and len(warns) > goal["max_warn"]:
            fails.append(f"warn-budget: {len(warns)} lint WARN, budget {goal['max_warn']}")
        info += [f"lint {l}" for l in warns]
        if "min_visual_ratio" in goal:
            sys.path.insert(0, str(HERE))
            from deck_lint import visual_kinds, content_slides
            from pptx import Presentation
            prs = Presentation(f)
            cs = content_slides(prs)
            area = prs.slide_width * prs.slide_height
            plain = [sn for sn, _ in cs if not visual_kinds(prs.slides[sn - 1], area)]
            ratio = 1 - len(plain) / len(cs) if cs else 1
            if ratio < goal["min_visual_ratio"]:
                fails.append(f"visual-ratio: {ratio:.0%} of content slides have a visual, goal {goal['min_visual_ratio']:.0%}; "
                             f"text or table only: slides {plain} (playbooks/visual.md)")
        sd = Path(goal["style_dir"]).expanduser() if goal.get("style_dir") else None
        if sd and (sd / "fingerprint.json").exists():
            sys.path.insert(0, str(HERE))
            from fingerprint import drift
            _, dr = drift(f, sd / "fingerprint.json")
            lim = goal.get("max_style_drift", 1)
            (fails if len(dr) > lim else info).extend(
                f"style-drift: {msg}" for _, _, _, msg in dr)
        if sd and (sd / "lessons.json").exists():
            sys.path.insert(0, str(HERE))
            from learn import check_deck
            for lid, rule, ok, v, c in check_deck(f, sd, mode):
                if not ok:
                    fails.append(f"lesson-missed: {lid} {c['metric']}={v if not isinstance(v, float) else round(v, 2)} "
                                 f"({'max' if 'max' in c else 'min'} {c.get('max', c.get('min'))}): {rule[:80]}")
        if goal.get("titles_are_sentences", not (sd and (sd / "fingerprint.json").exists())):
            for i, t in enumerate(titles, 1):
                if norm(t) not in TITLE_EXEMPT and len(t.split()) < 4:
                    fails.append(f"topic-title: slide {i} title {t!r} does not state a finding")

    code, out = run([sys.executable, str(HERE / "prose_lint.py"), str(f)])
    fails += [f"prose-lint: {l[6:].strip()}" for l in out.splitlines() if l.startswith("ERROR")]

    for m in goal.get("must_contain", []):
        if norm(m) not in blob:
            fails.append(f"missing-fact: {m!r}")
    for m in goal.get("must_not_contain", []):
        if norm(m) in blob:
            fails.append(f"banned-text: {m!r}")
    if goal.get("same_content_as"):
        old = Path(goal["same_content_as"])
        old = old if old.is_absolute() else base / old
        _, _, old_items = texts_of(old)
        lost = [i for i in old_items if norm(i) and norm(i) not in blob]
        fails += [f"content-lost: {i[:70]!r}" for i in lost]

    if render:
        rd = f.parent / "render"
        code, out = run([str(HERE / "render.sh"), str(f), str(rd)])
        pngs = [l for l in out.splitlines() if l.endswith(".png")]
        if code or not pngs:
            fails.append("render: failed, nothing to look at")
        else:
            pages = len([p for p in pngs if not p.endswith("-sheet.png")])
            if "max_pages" in goal and n is None and pages > goal["max_pages"]:
                fails.append(f"page-count: {pages} pages, goal is at most {goal['max_pages']}")
            sheet = [p for p in pngs if p.endswith("-sheet.png")]
            info.append("look at: " + (sheet[0] + f" (contact sheet of {pages}; open single PNGs only for slides that look wrong)"
                                         if sheet and pages > 3 else ", ".join(p for p in pngs if not p.endswith("-sheet.png"))))
    return fails, info


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    gp = Path(sys.argv[1]).resolve()
    goal = json.loads(gp.read_text())
    log_p = gp.parent / f".gate_log.{gp.stem}.json"  # one round log per goal file
    log = [] if "--reset" in sys.argv or not log_p.exists() else json.loads(log_p.read_text())
    fails, info = check(goal, gp.parent, render="--no-render" not in sys.argv)

    rnd = len(log) + 1
    max_r = goal.get("max_rounds", 4)
    keys = sorted({x.split(":")[0] + ":" + x.split(":", 1)[1][:40] for x in fails})
    prev = set(log[-1]["keys"]) if log else set()
    repeats = [k for k in keys if k in prev]
    log.append(dict(round=rnd, keys=keys, n_fail=len(fails)))
    log_p.write_text(json.dumps(log, indent=1))

    quiet = "--quiet" in sys.argv
    lint_warn = [l for l in info if l.startswith("lint ")]
    for l in info:
        if quiet and l.startswith("lint "): continue
        print("INFO ", l)
    if quiet and lint_warn: print(f"INFO  {len(lint_warn)} lint WARN hidden (--quiet); run deck_lint.py for the list")
    for l in fails: print("FAIL ", l)
    if not fails:
        print(f"PASS  round {rnd}/{max_r}: goal met. Now look at the render named above before saying done.")
        sys.exit(0)
    if repeats:
        print(f"REPEAT {len(repeats)} failure(s) also failed last round: {repeats[:3]}")
        print("       Stop polishing. Write down the assumption behind both attempts and test it (attack the premise).")
    if rnd >= max_r:
        print(f"ESCALATE round {rnd}/{max_r} and {len(fails)} failure(s) left. Stop and send the user an escalation brief:")
        print("       what passes, what still fails and why, the one decision you need from them, your default if they do not answer.")
        sys.exit(3)
    print(f"FAIL  round {rnd}/{max_r}: {len(fails)} failure(s). Fix in the generator, then rerun the gate.")
    sys.exit(1)


if __name__ == "__main__":
    main()
