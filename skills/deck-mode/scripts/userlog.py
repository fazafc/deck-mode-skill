#!/usr/bin/env python3
"""What the user really typed in this session, read from its own Claude Code log. No other session or project is opened.

Usage: userlog.py "<quote>" [--approval] [--after 2026-12-23T10:00]     exit 1 when the user did not say it, or said the opposite

An approval, a lifted limit or "the Director said" needs the user's own words. This script finds them, so an agent
cannot write its own permission. It reads only messages marked as typed by a human, and answers to a question dialog.
Subagent reports, tool output, pasted documents, summaries and skill text never count.
"""
import json, os, re, sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path.home() / ".claude" / "projects"


def root(): return Path(os.environ.get("DECK_MODE_LOGS") or ROOT)  # the variable exists for selftest.py


def slug(p): return re.sub(r"[^A-Za-z0-9]", "-", str(p))


def norm(s): return " ".join(re.sub(r"[\"'“”‘’]", "", s).split()).lower()


def utc(s):
    d = datetime.fromisoformat(s.replace("Z", "+00:00"))
    return d.astimezone(timezone.utc)  # a time without a zone is local time


def session_log():
    """The log of the session this command runs in, or None. Never a guess: another project's words are not this user's OK."""
    sid = os.environ.get("CLAUDE_CODE_SESSION_ID", "")
    if not re.fullmatch(r"[A-Za-z0-9_-]+", sid): return None
    hits = list(root().glob(f"*/{sid}.jsonl"))
    return hits[0] if len(hits) == 1 else None


def latest_log(cwd=None):
    """For token_audit.py: this session, else the newest log of this folder, else None."""
    d = root() / slug(cwd or Path.cwd())
    return session_log() or max(d.glob("*.jsonl") if d.exists() else [], key=lambda p: p.stat().st_mtime, default=None)


def said():
    """[(utc time, text)] of what the user typed in this session, newest first. Empty when the session is unknown."""
    out, f = [], session_log()
    if f:
        for line in open(f, encoding="utf-8", errors="ignore"):
            if '"user"' not in line: continue
            try: d = json.loads(line)
            except ValueError: continue
            if d.get("type") != "user" or d.get("isMeta") or d.get("isCompactSummary") or d.get("isSidechain"): continue
            r, texts = d.get("toolUseResult"), []
            if isinstance(r, dict) and isinstance(r.get("answers"), dict) and "questions" in r:
                texts = [str(v) for v in r["answers"].values()]
            elif (d.get("origin") or {}).get("kind") == "human":
                c = d.get("message", {}).get("content", "")
                texts = [c] if isinstance(c, str) else [x.get("text", "") for x in c if x.get("type") == "text"]
            t = re.sub(r"<(pasted_content|system-reminder)\b.*?</\1>", " ", "\n".join(texts), flags=re.S)
            if t.strip() and d.get("timestamp"): out.append((utc(d["timestamp"]), t))
    return sorted(out, key=lambda x: x[0], reverse=True)


# Words that can turn a yes around. A false alarm costs one question, a false approval costs trust: when in doubt, refuse.
NEG = re.compile(r"\b(?:not|no|never|dont|doesnt|cant|cannot|wont|isnt|without|unless|until|if|but|except|wait|jangan|tidak|tdk|gak|ga|nggak|enggak|"
                 r"ngga|gk|tak|bukan|belum|blm|tanpa|kalau|kalo|jika|asal|asalkan|kecuali|tapi|tetapi|tp|nanti|tunda|tunggu|batal)\b|\?")
YES = re.compile(r"\b(?:yes|yep|ok|oke|okay|approved?|agreed?|go ahead|proceed|lgtm|looks good|ya|iya|setuju|sepakat|acc|lanjut|lanjutkan|pakai|"
                 r"boleh|silakan|sip|gas|cocok|pas|bagus|benar)\b")
UNDO = re.compile(r"\b(?:wait|cancel|withdraw|revoke|on hold|(?:dont|not|never) (?:approved?|agree|proceed|yet)|tunggu|tunda|batal|batalkan|tarik kembali|"
                  r"(?:jangan|tidak|gak|ga|nggak|enggak|belum) (?:dulu|jadi|setuju|disetujui|lanjut|dilanjutkan))\b")
STOP = re.compile(r"\b(?:stop|berhenti|cukup)\b|\b(?:dont|not|never|no|jangan|tidak|gak|ga|nggak|enggak|belum)\b[^.!?|]{0,30}"
                  r"\b(?:reset|cap|limit|rounds?|continue|extra|lift|proceed|batas|ronde|putaran|lanjut|lanjutkan|dilanjutkan|teruskan)\b")
END = re.compile(r"[.!?;](?=\s|$)|\|")


def why_not(quote, message, kind):
    """"" when the quote stands for what the message says; else the reason. None when the message does not hold the quote."""
    m = norm(message.replace("|", " ").replace("\n", " | "))
    hit = re.search(r"(?<!\w)" + r"[\s|]+".join(map(re.escape, norm(quote).split())) + r"(?!\w)", m)
    if not hit: return None
    a = max([e.end() for e in END.finditer(m, 0, hit.start())], default=0)
    e = END.search(m, max(hit.end() - 1, hit.start())); b = e.end() if e else len(m)
    if kind == "approval":
        if NEG.search(m[a:b]): return "the sentence holds a no, a condition or a question"
        if not YES.search(m[hit.start():hit.end()]): return "the quote holds no yes"
        if UNDO.search(m[b:]): return "the same message takes it back"
    else:
        if NEG.search(m[a:hit.start()]) or NEG.search(m[hit.end():b]): return "the quote leaves out a no, a condition or a question from its sentence"
        if kind == "reset" and STOP.search(m[a:b]): return "the user asked to stop"
    return ""


def look(quote, kind="words", after=None):
    """((time, message) or None, reason). The newest message that holds the quote decides; an older one never overrules it.
    kind: "words" what the user said, "reset" may end a round count, "approval" a plain yes that was not taken back later."""
    if not session_log(): return None, "cannot tell which session this is (no CLAUDE_CODE_SESSION_ID with a log); ask the user"
    if len(norm(quote)) < 5: return None, "the quote is too short"
    later = []
    for when, t in said():
        if after and when <= utc(after): break
        why = why_not(quote, t, kind)
        if why is None: later.append(t); continue
        if not why and kind == "approval" and any(UNDO.search(norm(x)) for x in later): why = "a later message takes it back"
        return (None, why) if why else ((when, t), "")
    return None, "the user never typed it in this session" + (" after that time" if after else "")


def find(quote, after=None, kind="words"): return look(quote, kind, after)[0]


def on_record(quote, project):
    """Typed in this session, or kept in deck.json by deck.py when it was typed (an earlier session of the same deck)."""
    q = norm(quote)
    kept = [m.get("quote", "") for m in project.get("mandates", [])]
    return len(q) >= 5 and (bool(find(quote)) or q in map(norm, kept))


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a: sys.exit(__doc__)
    r, why = look(a[0], "approval" if "--approval" in a else "words", a[a.index("--after") + 1] if "--after" in a else None)
    print(f"FOUND {r[0].astimezone():%Y-%m-%d %H:%M}" if r else f"NOT FOUND: {why}")
    sys.exit(0 if r else 1)
