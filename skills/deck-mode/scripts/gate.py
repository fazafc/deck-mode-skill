#!/usr/bin/env python3
"""The acceptance gate: one command that says whether a deck or document meets its goal file.

Usage: gate.py goal.json [--no-render] [--reset "<the user's own words>"] [--quiet]
       gate.py --verify goal.json          is the last PASS still true for the files on disk now?
       --quiet hides lint WARN lines (FAIL lines and the PNG to look at stay): use it in fix rounds to save tokens

Exit codes: 0 PASS (or receipt VALID), 1 FAIL (fix and rerun; or receipt STALE), 3 ESCALATE (stop and brief the user).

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
  "deliverables": ["out/deck_Animated.pptx"],   other files sent to the user, built from "file": their slide text
                                       must match it, and the receipt covers them too
  "event_date": "2027-01-15",         required for speaking decks; "to confirm" is allowed and stays OPEN. A past date fails
  "baseline": "deck v16.pptx",        the version this one came from. No slide may be lost; slides that did not change keep
                                       their old lint, render and number findings as INFO, so fix rounds stay on your changes
  "changed": {"Slide title": "why"},  every slide that differs from the baseline, by title. A slide locked in deck.json
                                       needs the user's own words here (this session, or a mandate in deck.json)
  "project": "deck.json",             project memory (scripts/deck.py): rules, locked slides, approvals. Found on its own
                                       next to goal.json
  "claims": {...},                     who said it, for lines that borrow authority (scripts/claims.py)
  "keep": ["build.py"],                working files that deck.py save stores next to the version; nothing else is copied
  "max_words_per_slide": 90,           speaking decks: default 90 for new or changed slides
  "sources": ["masterplan.pdf"], "cited": {"40": {"in": "masterplan.pdf", "quote": "40 projects"}}, "derived": {"57%": "150 / 263"}, "planned": {"90": "days, set by the HC format"},
                                       every number needs one of these (scripts/number_trace.py)
  "open": ["Weekly report starts in Jan: a new promise, user has not agreed"],
                                       claims only the user can approve; printed in the receipt until removed
  "max_warn": 5,                       lint WARN budget; omit for no limit
  "max_rounds": 4                      default 4
}

Rounds: each run is one round, logged in .gate_log.<goal name>.json next to the goal file. A failure seen in two
rounds in a row is a REPEAT: the plan, not the polish, is wrong. Past max_rounds the gate
returns ESCALATE, also when the deck passes: no receipt. --reset starts a new round count. It needs words that the user
typed after round 1 of this count; the gate looks them up in this session's log (scripts/userlog.py).

Goal lock: after round 1 the goal can get stricter, never looser. Dropping a must_contain, raising a ceiling or
pointing to another file fails as goal-loosened until --reset names what the user changed.

Receipt: a full PASS writes <goal>.receipt.json with the sha256 of every file it covers. Any later edit makes it
STALE. A FAIL, or a run with --no-render, leaves no receipt. No VALID receipt, no "done".
"""
import hashlib, json, re, subprocess, sys
from datetime import datetime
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


def slide_text(p, shown_only=False):
    """What the audience sees, without notes (an animated copy may add click cues there)."""
    if p.suffix != ".pptx": return texts_of(p)[2]
    sys.path.insert(0, str(HERE))
    from extract_pptx import inventory
    skip = hidden(p) if shown_only else set()
    return [(i["title"], sorted(i["texts"]), str(i["tables"])) for i in inventory(p) if i["slide"] not in skip]


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def loosened(old, new):
    """What the new goal no longer demands, compared with the goal of round 1."""
    out = []
    for k in ("must_contain", "must_not_contain", "deliverables", "sources"):
        gone = [x for x in old.get(k, []) if x not in new.get(k, [])]
        if gone: out.append(f"{k} dropped {gone[:4]}")
    for k in sorted(set(old) | set(new)):
        a, b = old.get(k), new.get(k)
        if a == b: continue
        if k.startswith("max_") and (k in old or k == "max_rounds"):
            if b is None or b > (a if a is not None else 4): out.append(f"{k} {a} -> {b}")
        elif k.startswith("min_") and k in old and (b is None or b < a): out.append(f"{k} {a} -> {b}")
        elif k in ("file", "mode", "same_content_as", "baseline", "project", "style_dir", "safe_bottom", "titles_are_sentences") and k in old:
            out.append(f"{k} {a!r} -> {b!r}")
    return out


def not_checked(f):
    """What no script here can prove. Printed with every PASS so that nobody reads PASS as 'correct'."""
    out = ["does the argument convince this audience (critic, then the user)",
           "is every claim the right size for the speaker (who signs this?)"]
    if f.suffix == ".pptx":
        out.append("line breaks in real PowerPoint (the page was rendered by LibreOffice)")
    return out


def has_animation(p):
    import zipfile
    if p.suffix != ".pptx": return False
    with zipfile.ZipFile(p) as z:
        return any(b"<p:timing" in z.read(n) for n in z.namelist() if n.startswith("ppt/slides/slide"))


def receipt_path(gp): return gp.parent / f"{gp.stem}.receipt.json"


def verify(gp):
    rp = receipt_path(gp)
    if not rp.exists():
        print(f"STALE no receipt for {gp.name}: the last run did not pass in full. Run the gate."); return 1
    r = json.loads(rp.read_text())
    bad = [f"{f} is gone" if not Path(f).exists() else f"{f} changed after the PASS"
           for f, h in r["sha256"].items() if not Path(f).exists() or sha(f) != h]
    if bad:
        print("STALE " + "\n      ".join(bad) + "\n      Run the gate again before you say done."); return 1
    print(f"VALID {r['when']}, round {r['round']}: {', '.join(Path(f).name for f in r['delivered'])}")
    for x in r["open"]: print("OPEN  user must decide:", x)
    for x in r["not_checked"]: print("NOT CHECKED", x)
    return 0


def unhide(f, out):
    """A copy with every slide shown, so that hidden slides are rendered and measured too."""
    from pptx import Presentation
    prs = Presentation(f)
    for s in prs.slides: s._element.attrib.pop("show", None)
    out.parent.mkdir(parents=True, exist_ok=True); prs.save(out)
    return out


def hidden(f):
    from pptx import Presentation
    return {n for n, s in enumerate(Presentation(f).slides, 1) if s._element.get("show") == "0"}


def project(goal, base):
    p = base / goal.get("project", "deck.json")
    return json.loads(p.read_text()) if p.exists() else {}


def against_baseline(goal, base, f, proj):
    """(fails, slides that did not change). A new version keeps every slide, and says what it changed."""
    from baseline import compare
    from userlog import on_record
    old = base / Path(goal["baseline"]).expanduser()
    if not old.exists(): return [f"baseline-missing: {goal['baseline']}"], set()
    r, fails = compare(old, f), []
    fails += [f"slide-lost: {o['title'] or o['text'][:40]!r} (was slide {o['slide']}); hide it, never drop it" for o in r["lost"]]
    said = {norm(k): v for k, v in goal.get("changed", {}).items()}
    locked = {norm(t) for t in proj.get("locked", [])}
    for n, o in r["changed"]:
        why = said.get(norm(n["title"])) or said.get(norm(o["title"]))
        if not why: fails.append(f"change-undeclared: slide {n['slide']} {n['title']!r} differs from the baseline; add it to \"changed\" or restore it")
        elif norm(o["title"]) in locked and not on_record(why, proj):
            fails.append(f"locked-slide: slide {n['slide']} {o['title']!r} is locked by the user; \"changed\" must hold the user's own words")
    return fails, set(r["same"])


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
    sys.path.insert(0, str(HERE))
    proj, same, hid = project(goal, base), set(), set()

    from claims import check as claims_check
    fails += [f"claim-unbacked: {c} {msg}" for _, c, msg in claims_check(f, goal, base)]
    if not goal.get("sources") and not goal.get("same_content_as") and re.search(r"\d\d|\d ?%", blob):
        fails.append("no-sources: the file holds numbers and goal.json names no source document; the number trace cannot run")
    if mode == "speaking":
        ev = goal.get("event_date") or proj.get("event_date")
        if not ev: fails.append("event-date: a deck to be spoken needs \"event_date\" (YYYY-MM-DD, or 'to confirm')")
        elif re.fullmatch(r"\d{4}-\d\d-\d\d", ev) and ev < datetime.now().strftime("%Y-%m-%d"):
            fails.append(f"event-past: {ev} is over; ask when the deck will be used before polishing it")

    if n is not None:
        hid = hidden(f)
        if goal.get("baseline"):
            bf, same = against_baseline(goal, base, f, proj); fails += bf
        elif proj and mode == "speaking" and n > 1 and not proj.get("approved", {}).get("storyline"):
            fails.append("not-approved: storyline; show the titles, then deck.py approve . storyline \"<the user's words>\" <file shown>")
        elif proj and mode == "speaking" and n > 3 and not proj.get("approved", {}).get("sample"):
            fails.append("not-approved: sample; show 1 finished slide, then deck.py approve . sample \"<the user's words>\" <file shown>")
        st = proj.get("approved", {}).get("storyline")
        sp = base / st["file"] if isinstance(st, dict) and st.get("file") else None
        if sp and sp.suffix in (".md", ".txt") and sp.is_file() and sha(sp) != st.get("sha256") and not goal.get("baseline"):
            fails.append(f"approval-stale: {sp.name} changed after the user approved it; show it again, then deck.py approve")
        shown = n - len(hid)
        if "max_slides" in goal and shown > goal["max_slides"]:
            fails.append(f"slide-count: {shown} slides, goal is at most {goal['max_slides']}")
        if "min_slides" in goal and shown < goal["min_slides"]:
            fails.append(f"slide-count: {shown} slides, goal is at least {goal['min_slides']} (split, don't shrink)")
        if mode == "speaking":
            cap = goal.get("max_words_per_slide", 90)
            from extract_pptx import inventory
            for i in inventory(f):
                w = len(" ".join([i["title"], *[t for t in i["texts"] if not re.match(r"(source|sumber)\b", t, re.I)],
                                  *(c for tb in i["tables"] for r in tb for c in r)]).split())
                if w > cap and i["slide"] not in hid:
                    (info if i["slide"] in same else fails).append(f"wordy: slide {i['slide']} has {w} words, a spoken slide at most {cap}")
        cmd = [sys.executable, str(HERE / "deck_lint.py"), str(f), "--mode", mode]
        if goal.get("safe_bottom"): cmd += ["--safe-bottom", str(goal["safe_bottom"])]
        code, out = run(cmd)
        errs = [l for l in out.splitlines() if l.startswith("ERROR")]
        warns = [l for l in out.splitlines() if l.startswith("WARN")]
        old_err = [l for l in errs if (m := re.search(r"slide +(\d+)", l)) and int(m[1]) in same]
        fails += [f"deck-lint: {l[6:].strip()}" for l in errs if l not in old_err]
        info += [f"unchanged slide, deck-lint: {l[6:].strip()}" for l in old_err]
        if "max_warn" in goal and len(warns) > goal["max_warn"]:
            fails.append(f"warn-budget: {len(warns)} lint WARN, budget {goal['max_warn']}")
        info += [f"lint {l}" for l in warns]
        if "min_visual_ratio" in goal or mode == "speaking":
            want = goal.get("min_visual_ratio", 0.5)
            sys.path.insert(0, str(HERE))
            from deck_lint import visual_kinds, content_slides
            from pptx import Presentation
            prs = Presentation(f)
            cs = [c for c in content_slides(prs) if c[0] not in hid]
            area = prs.slide_width * prs.slide_height
            plain = [sn for sn, _ in cs if not visual_kinds(prs.slides[sn - 1], area)]
            ratio = 1 - len(plain) / len(cs) if cs else 1
            if ratio < want:
                fails.append(f"visual-ratio: {ratio:.0%} of content slides have a visual, goal {want:.0%}; "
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

    seen, spoken, rest = blob, blob, ""   # what the audience sees; that plus its notes; hidden slides and all notes
    if n is not None:
        from extract_pptx import inventory
        flat = lambda i: norm("\n".join([i["title"], *i["texts"], *(c for tb in i["tables"] for r in tb for c in r)]))
        inv = inventory(f)
        seen = "\n".join(flat(i) for i in inv if i["slide"] not in hid)
        spoken = seen + "\n" + "\n".join(norm(i["notes"]) for i in inv if i["slide"] not in hid)
        rest = "\n".join([flat(i) for i in inv if i["slide"] in hid] + [norm(i["notes"]) for i in inv])
    for r in proj.get("rules", []):
        m = re.search(r["pattern"], seen, re.I)
        if m: fails.append(f"user-rule: {m.group()!r}: {r['say']}")
    for m in goal.get("must_contain", []):
        if norm(m) not in spoken:
            fails.append(f"missing-fact: {m!r}")
    for m in goal.get("must_not_contain", []):
        # whole-word match: a banned 'Rp' must not hit 'masterplan', a banned 'FTE' must not hit 'after'
        pat = r"(?<![a-z0-9])" + re.escape(norm(m)) + (r"(?![a-z])" if m[-1:].isalpha() else "")
        if re.search(pat, seen):
            fails.append(f"banned-text: {m!r}")
        elif rest and re.search(pat, rest):
            info.append(f"banned text {m!r} is in the notes or on a hidden slide (fine in a \"do not say\" line)")
    if goal.get("same_content_as"):
        old = Path(goal["same_content_as"])
        old = old if old.is_absolute() else base / old
        _, _, old_items = texts_of(old)
        lost = [i for i in old_items if norm(i) and norm(i) not in blob]
        fails += [f"content-lost: {i[:70]!r}" for i in lost]

    if goal.get("sources"):
        sys.path.insert(0, str(HERE))
        from number_trace import trace, write
        rows, skipped, problems = trace(goal, base, f)
        kept = [r for r in rows if r[0] in same and r[3] in ("NO SOURCE", "value only")]
        if kept:
            rows = [r if r not in kept else (*r[:3], "kept", "unchanged from the baseline, not traced") for r in rows]
            info.append(f"UNTRACED {len(kept)} number(s) on unchanged slides {sorted({r[0] for r in kept})} were kept from the baseline and never traced")
        out_md = base / f"{f.stem}.trace.md"
        write(rows, skipped, out_md)
        fails += problems
        fails += [f"number-no-source: slide {r[0]} {r[1]!r} in {r[2][:60]!r}" for r in rows if r[3] == "NO SOURCE"]
        weak = {}
        for r in rows:
            if r[3] == "value only": weak.setdefault(r[1], set()).add(r[0])
        if weak: fails.append("number-value-only: the source has the value, not the meaning; cite "
                              + ", ".join(f"{n} (slide {', '.join(map(str, sorted(s)))})" for n, s in weak.items()))
        info.append(f"trace: {len(rows)} numbers traced, {skipped} single digits skipped: {out_md}")
    for d in goal.get("deliverables", []):
        dp = base / d
        if not dp.exists(): fails.append(f"deliverable-missing: {d}")
        elif slide_text(dp, True) != slide_text(f, True): fails.append(f"deliverable-differs: {d} does not carry the same slide text as {f.name}; rebuild it")

    if render:
        rd = f.parent / "render"
        view = unhide(f, rd / f"{f.stem}-all.pptx") if hid else f
        code, out = run([str(HERE / "render.sh"), str(view), str(rd)])
        pngs = [l for l in out.splitlines() if l.endswith(".png")]
        if code or not pngs:
            fails.append("render: failed, nothing to look at")
        else:
            pages = len([p for p in pngs if not p.endswith("-sheet.png")])
            if n is not None:
                sys.path.insert(0, str(HERE))
                from render_check import check as measured
                for lvl, sn, rule, msg in measured(view, rd / f"{view.stem}.pdf"):
                    (fails if lvl == "ERROR" and sn not in same else info).append(f"render-{rule}: slide {sn} {msg}")
            if "max_pages" in goal and n is None and pages > goal["max_pages"]:
                fails.append(f"page-count: {pages} pages, goal is at most {goal['max_pages']}")
            sheet = [p for p in pngs if p.endswith("-sheet.png")]
            info.append("look at: " + (sheet[0] + f" (contact sheet of {pages}; open single PNGs only for slides that look wrong)"
                                         if sheet and pages > 3 else ", ".join(p for p in pngs if not p.endswith("-sheet.png"))))
    return fails, info


def main():
    args = sys.argv[1:]
    if not args: sys.exit(__doc__)
    if args[0] == "--verify": sys.exit(verify(Path(args[1]).resolve()))
    gp = Path(args[0]).resolve()
    goal = json.loads(gp.read_text())
    log_p = gp.parent / f".gate_log.{gp.stem}.json"  # one round log per goal file
    log = json.loads(log_p.read_text()) if log_p.exists() else {}
    if isinstance(log, list): log = dict(rounds=log)  # logs written before the goal lock
    if "--reset" in args:
        k = args.index("--reset") + 1
        reason = args[k] if k < len(args) and not args[k].startswith("--") else ""
        sys.path.insert(0, str(HERE))
        from userlog import look
        hit, why = look(reason, "reset", log.get("started")) if reason else (None, "no words given")
        if not hit:
            sys.exit("--reset needs words the user typed after round 1 of this count. Refused " + repr(reason[:80]) + ": " + why +
                     "\nA wish of your own is not a reason. Send the escalation brief and wait for the answer.")
        reason = f"{hit[0]:%Y-%m-%d %H:%M} UTC: {reason}"
        log = dict(rounds=[], history=log.get("history", []) + [dict(reason=reason, rounds=log.get("rounds", []))])
    rounds = log.setdefault("rounds", [])
    log.setdefault("started", datetime.now().astimezone().isoformat(timespec="seconds"))
    base_goal = log.setdefault("goal", goal)
    render = "--no-render" not in args
    receipt_path(gp).unlink(missing_ok=True)  # an old PASS says nothing about this run

    fails, info = check(goal, gp.parent, render=render)
    fails += [f"goal-loosened: {x}; put it back, or --reset with what the user changed" for x in loosened(base_goal, goal)]

    rnd = len(rounds) + 1
    max_r = goal.get("max_rounds", 4)
    keys = sorted({x.split(":")[0] + ":" + x.split(":", 1)[1][:40] for x in fails})
    prev = set(rounds[-1]["keys"]) if rounds else set()
    repeats = [k for k in keys if k in prev]
    rounds.append(dict(round=rnd, keys=keys, n_fail=len(fails)))
    log_p.write_text(json.dumps(log, indent=1, ensure_ascii=False))

    quiet = "--quiet" in args
    lint_warn = [l for l in info if l.startswith("lint ")]
    for l in info:
        if quiet and l.startswith("lint "): continue
        print("INFO ", l)
    if quiet and lint_warn: print(f"INFO  {len(lint_warn)} lint WARN hidden (--quiet); run deck_lint.py for the list")
    for l in fails: print("FAIL ", l)
    if not fails and not render:
        print(f"PARTIAL round {rnd}/{max_r}: text and structure pass, the page was not rendered. No receipt.")
        sys.exit(0)
    if not fails and rnd > max_r:
        print(f"ESCALATE round {rnd}/{max_r}: the file passes, but past the round cap, so there is no receipt. Tell the user what the")
        print("       extra rounds changed. After their answer: --reset \"<their words>\"."); sys.exit(3)
    if not fails:
        f = gp.parent / goal["file"]
        delivered = [f] + [gp.parent / d for d in goal.get("deliverables", [])]
        left = not_checked(f)
        left += [l[9:] for l in info if l.startswith("UNTRACED ")]
        if (goal.get("event_date") or project(goal, gp.parent).get("event_date") or "").lower() == "to confirm":
            goal.setdefault("open", []).append("event date to confirm")
        if any(has_animation(d) for d in delivered): left.append("the animation, played in PowerPoint")
        blob = norm(" ".join(texts_of(f)[2]))
        marks = blob.count("perlu dikonfirmasi") + blob.count("to confirm")
        openq = goal.get("open", []) + ([f"{marks} fact(s) marked to confirm in the file"] if marks else [])
        receipt_path(gp).write_text(json.dumps(dict(
            when=datetime.now().isoformat(timespec="minutes"), round=rnd, resets=len(log.get("history", [])),
            delivered=[str(d) for d in delivered], sha256={str(d): sha(d) for d in delivered + [gp]},
            open=openq, not_checked=left), indent=1, ensure_ascii=False))
        print(f"PASS  round {rnd}/{max_r}: goal met. Receipt: {receipt_path(gp).name}. Now look at the render named above.")
        for x in openq: print("OPEN  user must decide:", x)
        for x in left: print("NOT CHECKED", x)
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
