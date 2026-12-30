#!/usr/bin/env python3
"""Project memory for a deck. The conversation gets lost, the scratch folder gets cleared, this folder stays.

deck.py init <folder>                                  create deck.json in the user's folder, never in a scratch folder
deck.py status <folder>                                read this first in every session
deck.py approve <folder> storyline|sample "<quote>" <file shown>   a plain yes, typed in this session after the file was
                                                       last saved. Run it before you touch the file again
deck.py mandate <folder> "<quote>" "<scope>"           a standing OK or a decision, in the user's words
deck.py lock <folder> "<slide title>" "<quote>"        the user approved this slide: the gate refuses a change
deck.py rule <folder> "<regex>" "<what to do>"         a correction given twice; the gate refuses a match
deck.py note <folder> "<text>"                         a correction or decision no pattern can check
deck.py save <folder> goal.json "<name>" [--copy file.pptx="Screen"] [--from N]
     save the gated file as "<name> vN" next to its source, gate log and render. Needs a VALID receipt.
     Never overwrites: N is the next free number, or --from N when that is higher. "keep" in goal.json lists the working
     files to save along (generator script, facts.json). Nothing else in the folder is copied; what stays behind is named.
"""
import hashlib, json, re, shutil, subprocess, sys
from datetime import date, datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
EMPTY = dict(message="", audience="", mode="", event_date="to confirm", approved={}, locked=[], rules=[], mandates=[], notes=[], versions=[])
SKIP = {"node_modules", "render", "__pycache__"}


def load(f):
    p = f / "deck.json"
    if not p.exists(): sys.exit(f"no deck.json in {f}; run: deck.py init <folder>")
    return {**EMPTY, **json.loads(p.read_text())}


def store(f, d): (f / "deck.json").write_text(json.dumps(d, indent=1, ensure_ascii=False))


def typed(quote, kind="words", shown=None):
    from userlog import look
    hit, why = look(quote, kind)
    if not hit: sys.exit(f"Refused {quote!r}: {why}. An approval needs the user's words; show the work and ask.")
    if shown and datetime.fromtimestamp(shown.stat().st_mtime, timezone.utc) > hit[0]:
        sys.exit(f"Refused {quote!r}: {shown.name} was saved after the user said it. Show this version and ask.")
    return f"{hit[0].astimezone():%Y-%m-%d %H:%M}"


def approval(f, what, quote, name):
    p = Path(name).expanduser(); p = p if p.is_absolute() or p.exists() else f / p
    if not p.is_file(): sys.exit(f"Refused: {name} not found. Name the file the user saw.")
    return dict(when=typed(quote, "approval", p.resolve()), quote=quote, file=p.name, sha256=hashlib.sha256(p.read_bytes()).hexdigest())


def status(f, d):
    print(f"message:  {d['message'] or '(empty)'}\naudience: {d['audience'] or '(empty)'}")
    ev = d["event_date"]; past = re.fullmatch(r"\d{4}-\d\d-\d\d", ev or "") and ev < date.today().isoformat()
    print(f"event:    {ev}" + ("  PAST: ask when the deck will be used" if past else ""))
    for k in ("storyline", "sample"): print(f"{k + ':':9} " + (f"approved {d['approved'][k]['when']}: {d['approved'][k]['quote']}" if d["approved"].get(k) else "not approved"))
    for t in d["locked"]: print("LOCKED   ", t)
    for r in d["rules"]: print("RULE     ", r["pattern"], "->", r["say"])
    for m in d["mandates"]: print("MANDATE  ", m["when"], repr(m["quote"]), "->", m["scope"])
    for n in d["notes"][-12:]: print("NOTE     ", n["when"], n["text"])
    for v in d["versions"][-3:]: print("VERSION  ", v["n"], v["when"], ", ".join(v["files"]))
    for o in (d["versions"][-1].get("open", []) if d["versions"] else []): print("OPEN     ", o)


def save(f, d, gp, name, copies, low):
    r = subprocess.run([sys.executable, str(HERE / "gate.py"), "--verify", str(gp)], capture_output=True, text=True)
    if r.returncode: sys.exit("not saved: " + r.stdout.strip())
    rec = json.loads((gp.parent / f"{gp.stem}.receipt.json").read_text())
    covered = {str(Path(x).resolve()) for x in rec["sha256"]}
    main = (gp.parent / json.loads(gp.read_text())["file"]).resolve()
    out = [(main, copies.pop("main", ""))]
    for k, v in copies.items():
        p = (gp.parent / k).resolve()
        if str(p) not in covered: sys.exit(f"not saved: {k} is not in the receipt; add it to \"deliverables\" and run the gate")
        out.append((p, v))
    # decide what goes along before anything is written
    auto = [p for p in (gp, gp.parent / f"{gp.stem}.receipt.json", gp.parent / f".gate_log.{gp.stem}.json", main.with_name(main.stem + ".trace.md"))
            if p.is_file() and p.is_relative_to(gp.parent)]
    keep = []
    for x in json.loads(gp.read_text()).get("keep", []):
        p = gp.parent / x
        if p.is_symlink() or not p.is_file() or not p.resolve().is_relative_to(gp.parent) or ".." in Path(x).parts:
            sys.exit(f"not saved: \"keep\" names {x!r}; it must be a file inside {gp.parent.name}/, no folder and no link")
        keep.append(gp.parent / Path(x))
    used = [int(m[1]) for p in f.iterdir() if (m := re.search(r"\bv(\d+)\b", p.name)) and (p.name.startswith(name) or p.name.startswith("_source"))]
    n = max([*used, *(v["n"] for v in d["versions"]), low - 1, 0]) + 1
    files = []
    for p, tag in out:
        t = f / (f"{name} v{n}" + (f" - {tag}" if tag else "") + p.suffix)
        shutil.copy2(p, t); files.append(t.name)
    src = f / f"_source v{n}"; src.mkdir()
    for p in [*auto, *keep]:
        t = src / p.relative_to(gp.parent); t.parent.mkdir(parents=True, exist_ok=True); shutil.copy2(p, t)
    known = {p.name for p in [*auto, *keep, *(x for x, _ in out)]} | set(files) | SKIP | {"deck.json"}
    left = sorted(p.name for p in gp.parent.iterdir() if p.name not in known and not p.name.startswith((".", "_source")))
    if left: print("NOT SAVED (add to \"keep\" in goal.json if it belongs to this deck):", ", ".join(left))
    d["versions"].append(dict(n=n, when=date.today().isoformat(), files=files, open=rec["open"], round=rec["round"])); store(f, d)
    for x in files: print("SAVED", f / x)


def main():
    a = sys.argv[1:]
    if len(a) < 2: sys.exit(__doc__)
    cmd, f = a[0], Path(a[1]).expanduser().resolve()
    if cmd == "init":
        if (f / "deck.json").exists(): sys.exit("deck.json is already there")
        f.mkdir(parents=True, exist_ok=True); store(f, EMPTY); print("created", f / "deck.json"); return
    d = load(f)
    if cmd == "status": return status(f, d)
    if cmd == "approve" and len(a) == 5 and a[2] in ("storyline", "sample"): d["approved"][a[2]] = approval(f, *a[2:])
    elif cmd == "mandate" and len(a) == 4: d["mandates"].append(dict(when=typed(a[2]), quote=a[2], scope=a[3]))
    elif cmd == "lock" and len(a) == 4: typed(a[3]); d["locked"].append(a[2])
    elif cmd == "rule" and len(a) == 4: re.compile(a[2]); d["rules"].append(dict(pattern=a[2], say=a[3]))
    elif cmd == "note" and len(a) == 3: d["notes"].append(dict(when=date.today().isoformat(), text=a[2]))
    elif cmd == "save" and len(a) >= 4 and a[2].endswith(".json"):
        copies, low, k = {}, 1, 4
        while k < len(a):
            if a[k] == "--copy": p, _, v = a[k + 1].partition("="); copies[p] = v
            elif a[k] == "--from": low = int(a[k + 1])
            k += 2
        return save(f, d, Path(a[2]).resolve(), a[3], copies, low)
    else: sys.exit(__doc__)
    store(f, d); print("ok")


if __name__ == "__main__": main()
