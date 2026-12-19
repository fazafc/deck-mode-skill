#!/usr/bin/env python3
"""Token audit for one job: where the tokens went, and what to do differently next time.

Usage:
  token_audit.py                         newest session of the current folder's project, whole session
  token_audit.py --goal goal.json        only this job: calls since the goal file was created (the framing step)
  token_audit.py --hours 3               only the last 3 hours
  token_audit.py --since 2026-12-19T16:00 only calls since a local time (add Z for UTC)
  token_audit.py --session FILE.jsonl    a specific session log
  token_audit.py --json                  machine-readable

Reads Claude Code's local session logs (~/.claude/projects/<project>/<session>.jsonl and its subagents/),
like ccusage, de-duplicated per request. Cost is shown in input-token equivalents, using the API price ratios:
input 1, cache write 1.25 (5 min) or 2 (1 h), cache read 0.1, output 5. Pass --usd-per-mtok-input to get dollars
for your model's input price. Nothing is sent anywhere.

Flags (each names the fix):
  E1 context    average context per call over 120k: start the next job in a fresh session
  E2 calls      more than 60 main-session calls in the job: batch commands, let scripts do several steps
  E3 big-result a single tool result over 8k tokens: quiet flags, head/grep, read a file in parts
  E4 images     more than 12 images read: look at the contact sheet first, open single PNGs only for problems
  E5 subagents  subagents cost more than the main session: keep small tasks inline
  E6 output     output over 25% of cost: shorter replies, no restating
"""
import argparse, json, os, sys
from collections import Counter, defaultdict
from pathlib import Path

W = dict(input=1.0, write5m=1.25, write1h=2.0, read=0.1, output=5.0)


def project_dir():
    slug = "-" + str(Path.cwd()).strip("/").replace("/", "-").replace(".", "-")
    d = Path.home() / ".claude" / "projects" / slug
    if d.exists(): return d
    cands = sorted((Path.home() / ".claude" / "projects").glob("*"), key=lambda p: p.stat().st_mtime, reverse=True)
    return cands[0] if cands else None


def read_log(path, since=None):
    calls, seen, names, results = [], set(), {}, []
    for line in open(path, encoding="utf-8", errors="ignore"):
        try: d = json.loads(line)
        except ValueError: continue
        if since and d.get("timestamp", "") < since: continue
        m = d.get("message") if isinstance(d.get("message"), dict) else {}
        if d.get("type") == "assistant" and m.get("usage"):
            for c in m.get("content", []) or []:
                if isinstance(c, dict) and c.get("type") == "tool_use": names[c["id"]] = c["name"]
            key = (m.get("id"), d.get("requestId"))
            if key in seen: continue  # one request can be logged on several lines
            seen.add(key); u = m["usage"]; cc = u.get("cache_creation") or {}
            w1h = cc.get("ephemeral_1h_input_tokens", 0) or 0
            w5m = cc.get("ephemeral_5m_input_tokens", (u.get("cache_creation_input_tokens", 0) or 0) - w1h) or 0
            calls.append(dict(t=d.get("timestamp", ""), input=u.get("input_tokens", 0) or 0, read=u.get("cache_read_input_tokens", 0) or 0,
                              write5m=w5m, write1h=w1h, output=u.get("output_tokens", 0) or 0, model=m.get("model", "")))
        if d.get("type") == "user" and isinstance(m.get("content"), list):
            for c in m["content"]:
                if not (isinstance(c, dict) and c.get("type") == "tool_result"): continue
                cont, size, imgs = c.get("content"), 0, 0
                if isinstance(cont, str): size = len(cont) // 4
                elif isinstance(cont, list):
                    for x in cont:
                        if x.get("type") == "text": size += len(x.get("text", "")) // 4
                        elif x.get("type") == "image": imgs += 1; size += 1500
                results.append(dict(tool=names.get(c.get("tool_use_id"), "?"), tokens=size, images=imgs))
    return calls, results


def cost(calls):
    return sum(c["input"] * W["input"] + c["write5m"] * W["write5m"] + c["write1h"] * W["write1h"]
               + c["read"] * W["read"] + c["output"] * W["output"] for c in calls)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--session"); ap.add_argument("--since"); ap.add_argument("--json", action="store_true")
    ap.add_argument("--usd-per-mtok-input", type=float); ap.add_argument("--hours", type=float); ap.add_argument("--goal")
    a = ap.parse_args()
    from datetime import datetime, timedelta, timezone
    utc = lambda dt: dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S")
    if a.goal:
        st = Path(a.goal).stat(); a.since = utc(datetime.fromtimestamp(getattr(st, "st_birthtime", st.st_mtime)))
    elif a.hours:
        a.since = utc(datetime.now() - timedelta(hours=a.hours))
    elif a.since and not a.since.endswith("Z") and "+" not in a.since[10:]:
        a.since = utc(datetime.fromisoformat(a.since))  # local time to the log's UTC
    elif a.since:
        a.since = a.since.rstrip("Z")
    if a.session: log = Path(a.session)
    else:
        pd = project_dir()
        logs = sorted(pd.glob("*.jsonl"), key=lambda p: p.stat().st_mtime, reverse=True) if pd else []
        if not logs: sys.exit("no session log found; pass --session")
        log = logs[0]
    calls, results = read_log(log, a.since)
    subs = {}
    sd = log.with_suffix("") / "subagents"
    for f in sorted(sd.glob("*.jsonl")) if sd.exists() else []:
        sc, _ = read_log(f, a.since)
        if sc: subs[f.stem] = sc
    if not calls: sys.exit("no calls in range")

    main_cost = cost(calls); sub_cost = sum(cost(c) for c in subs.values()); total = main_cost + sub_cost
    part = Counter()
    for c in calls + [x for s in subs.values() for x in s]:
        part["context re-read (cache read)"] += c["read"] * W["read"]
        part["cache write"] += c["write5m"] * W["write5m"] + c["write1h"] * W["write1h"]
        part["output"] += c["output"] * W["output"]
        part["uncached input"] += c["input"]
    ctx = [c["input"] + c["read"] + c["write5m"] + c["write1h"] for c in calls]
    avg_ctx, max_ctx = sum(ctx) / len(ctx), max(ctx)
    by_tool = defaultdict(lambda: [0, 0, 0])
    for r in results:
        b = by_tool[r["tool"]]; b[0] += r["tokens"]; b[1] += 1; b[2] += r["images"]
    images = sum(r["images"] for r in results)
    big = sorted((r for r in results if r["tokens"] > 8000), key=lambda r: -r["tokens"])

    flags = []
    if avg_ctx > 120_000: flags.append(("E1", f"average context {avg_ctx/1000:.0f}k per call; every call re-reads it. Start the next job in a fresh session (or /compact)."))
    if len(calls) > 60: flags.append(("E2", f"{len(calls)} main-session calls; batch commands and let scripts do several steps per call."))
    for r in big[:3]: flags.append(("E3", f"one {r['tool']} result of ~{r['tokens']/1000:.0f}k tokens; use quiet flags, head/grep, or read in parts."))
    if images > 12: flags.append(("E4", f"{images} images read; look at the contact sheet first and open single PNGs only for problem slides."))
    if sub_cost > main_cost: flags.append(("E5", f"subagents cost {sub_cost/max(main_cost,1):.1f}x the main session; keep small tasks inline."))
    if part["output"] / total > 0.25: flags.append(("E6", f"output is {part['output']/total:.0%} of cost; shorter replies, no restating."))

    usd = (lambda x: f" (~${x * a.usd_per_mtok_input / 1e6:,.2f})") if a.usd_per_mtok_input else (lambda x: "")
    rep = dict(session=log.name, since=a.since, calls=len(calls), avg_context=round(avg_ctx), max_context=max_ctx,
               cost_input_equiv=round(total), main=round(main_cost), subagents={k: round(cost(v)) for k, v in subs.items()},
               parts={k: round(v) for k, v in part.items()}, images=images,
               top_tools={k: dict(tokens=v[0], calls=v[1], images=v[2]) for k, v in sorted(by_tool.items(), key=lambda x: -x[1][0])[:6]},
               flags=[dict(rule=r, msg=m) for r, m in flags])
    if a.json: print(json.dumps(rep, indent=1)); return
    print(f"TOKENS {len(calls)} calls, avg context {avg_ctx/1000:.0f}k (max {max_ctx/1000:.0f}k), "
          f"cost {total/1e6:.2f}M input-equivalent{usd(total)}; subagents {len(subs)} = {sub_cost/max(total,1):.0%}")
    print("  split: " + ", ".join(f"{k} {v/total:.0%}" for k, v in part.most_common()))
    print("  biggest tool results: " + ", ".join(f"{k} {v[0]/1000:.0f}k/{v[1]} calls" + (f"/{v[2]} img" if v[2] else "")
                                               for k, v in sorted(by_tool.items(), key=lambda x: -x[1][0])[:4]))
    for r, m in flags: print(f"FLAG  {r} {m}")
    if not flags: print("OK    no efficiency flags")


if __name__ == "__main__":
    main()
