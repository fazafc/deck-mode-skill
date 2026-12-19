#!/usr/bin/env python3
"""Fetch openly licensed icons and images for a deck, with credits.

Usage:
  fetch_assets.py icon-search <word> [--set lucide]          list matching icon names
  fetch_assets.py icon <name> [<name> ...] --out DIR [--set lucide] [--color 1F2A44] [--px 512]
                                                             names: "server" or "tabler:server"; writes DIR/<name>.png
  fetch_assets.py image "<query>" --out DIR [--kind photo|illustration] [--n 6] [--min-width 1000]
                                                             downloads candidates, writes DIR/sheet.png and DIR/credits.json

Sources and licenses (references/visuals.md):
  icons   Iconify API. Sets: lucide (ISC), tabler (MIT), ph (MIT), material-symbols (Apache 2.0). No attribution needed.
  images  Openverse API, Creative Commons and public domain, filtered to commercial use and modification allowed.
          credits.json holds the attribution line each image needs.

Downloads are untrusted: each file must open as an image, under 20 MB, and is re-saved as PNG or JPEG.
"""
import argparse, io, json, os, re, sys, urllib.error, urllib.parse, urllib.request
from pathlib import Path

UA = {"User-Agent": "deck-mode-skill/1.0 (asset fetcher)"}
ICON_SETS = {"lucide": "ISC", "tabler": "MIT", "ph": "MIT", "material-symbols": "Apache-2.0"}
MAX_BYTES = 20 * 1024 * 1024


def get(url, timeout=30):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        data = r.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES: raise ValueError("over 20 MB")
    return data


def sized_url(r):
    """Wikimedia rate-limits full originals; its thumbnail service serves a slide-sized copy.
    Only standard widths are allowed (checked: 960, 1280, 1920 work; 1024, 1600, 2560 return 400)."""
    u = r["url"]
    m = re.match(r"(https://upload\.wikimedia\.org/wikipedia/commons)/(\w)/(\w\w)/([^/]+)$", u)
    w0 = r.get("width") or 0
    width = 1920 if w0 > 1920 else 1280 if w0 > 1280 else 0
    if m and width:
        base, a, b, f = m.groups()
        ext = ".png" if f.lower().endswith((".svg", ".tif", ".tiff")) else ""
        return f"{base}/thumb/{a}/{b}/{f}/{width}px-{f}{ext}"
    return u


def get_polite(url):
    import time
    for wait in (1, 6):
        time.sleep(wait)
        try:
            return get(url)
        except urllib.error.HTTPError as e:
            if e.code != 429: raise
    raise ValueError("rate limited (429)")


def slug(s): return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")[:40] or "x"


def svg_to_png(svg, px):
    try:
        import cairosvg
    except OSError:  # macOS: Homebrew's libcairo is not on the default dlopen path; restart with it
        if sys.platform == "darwin" and "DYLD_FALLBACK_LIBRARY_PATH" not in os.environ:
            os.environ["DYLD_FALLBACK_LIBRARY_PATH"] = "/opt/homebrew/lib:/usr/local/lib"
            os.execv(sys.executable, [sys.executable] + sys.argv)
        raise
    except ImportError:
        sys.exit("needs cairosvg: pip install cairosvg (and cairo: brew install cairo)")
    return cairosvg.svg2png(bytestring=svg, output_width=px, output_height=px)


def icon_search(word, iset):
    q = urllib.parse.urlencode({"query": word, "prefixes": iset, "limit": 40})
    d = json.loads(get(f"https://api.iconify.design/search?{q}"))
    print("\n".join(d.get("icons", [])) or "no match; try a simpler word")


def icons(names, out, iset, color, px):
    out.mkdir(parents=True, exist_ok=True)
    for n in names:
        s, name = n.split(":", 1) if ":" in n else (iset, n)
        if s not in ICON_SETS: sys.exit(f"set {s!r} not allowed; use one of {sorted(ICON_SETS)}")
        try:
            svg = get(f"https://api.iconify.design/{s}/{name}.svg?color=%23{color.lstrip('#')}")
        except urllib.error.HTTPError:
            svg = b""
        if not svg.lstrip().startswith(b"<svg"):
            print(f"{n}: not found in {s}; run: fetch_assets.py icon-search <word> --set {s}"); continue
        dest = out / f"{slug(name)}.png"
        dest.write_bytes(svg_to_png(svg, px))
        print(f"{dest}  ({s}, {ICON_SETS[s]})")


def images(query, out, kind, n, min_w):
    from PIL import Image, ImageDraw
    out.mkdir(parents=True, exist_ok=True)
    words, cands = query.split(), []
    while words and not cands:  # many photos carry no category tag, so filter locally; widen the query if empty
        q = " ".join(words)
        params = {"q": q, "license_type": "commercial,modification", "page_size": 20}
        if kind == "illustration": params["category"] = "illustration,digitized_artwork"
        d = json.loads(get("https://api.openverse.org/v1/images/?" + urllib.parse.urlencode(params)))
        cands = [r for r in d.get("results", []) if (r.get("width") or 0) >= min_w and not r.get("mature")
                 and (kind == "illustration" or r.get("category") != "illustration")]
        if not cands and len(words) > 1:
            print(f"no match for {q!r}; trying {' '.join(words[:-1])!r}")
        words = words[:-1]
    credits_p = out / "credits.json"
    credits = json.loads(credits_p.read_text()) if credits_p.exists() else {}
    got = []
    for r in cands:
        if len(got) >= n: break
        try:
            raw = get_polite(sized_url(r))
            im = Image.open(io.BytesIO(raw)); im.verify()
            im = Image.open(io.BytesIO(raw))
        except Exception as e:
            print(f"skip {r.get('title', '')[:40]!r}: {e}"); continue
        im = im.convert("RGB") if im.mode not in ("RGB", "RGBA") else im
        ext = "png" if im.mode == "RGBA" else "jpg"
        dest = out / f"{slug(query)}-{len(got) + 1:02d}.{ext}"
        im.save(dest, quality=90) if ext == "jpg" else im.save(dest)
        lic = f"CC {r['license'].upper()} {r.get('license_version') or ''}".strip() if r["license"] not in ("cc0", "pdm") else (
            "CC0" if r["license"] == "cc0" else "Public domain")
        credits[dest.name] = {
            "line": f"Photo: {r.get('creator') or 'unknown'}, {lic}, via {r.get('source', 'Openverse')}",
            "title": r.get("title"), "creator": r.get("creator"), "license": lic, "license_url": r.get("license_url"),
            "landing": r.get("foreign_landing_url"), "attribution": r.get("attribution"), "size": list(im.size)}
        got.append((dest, im))
        print(f"{dest}  {im.size[0]}x{im.size[1]}  {lic}  {r.get('title', '')[:50]!r}")
    credits_p.write_text(json.dumps(credits, indent=1, ensure_ascii=False))
    if not got:
        print(f"no usable {kind} for {query!r}; try a more concrete query, or use a chart or icon row instead"); return
    tw, th = 400, 260
    sheet = Image.new("RGB", (tw * min(3, len(got)), (th + 30) * ((len(got) + 2) // 3)), "white")
    dr = ImageDraw.Draw(sheet)
    for i, (p, im) in enumerate(got):
        t = im.convert("RGB"); t.thumbnail((tw - 10, th - 10))
        sheet.paste(t, ((i % 3) * tw + 5, (i // 3) * (th + 30) + 5)); dr.text(((i % 3) * tw + 8, (i // 3) * (th + 30) + th), p.name, fill="black")
    sheet.save(out / "sheet.png")
    print(f"look at: {out / 'sheet.png'}  credits: {credits_p}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["icon-search", "icon", "image"])
    ap.add_argument("args", nargs="+")
    ap.add_argument("--out", type=Path)
    ap.add_argument("--set", default="lucide")
    ap.add_argument("--color", default="1F2A44")
    ap.add_argument("--px", type=int, default=512)
    ap.add_argument("--kind", choices=["photo", "illustration"], default="photo")
    ap.add_argument("--n", type=int, default=6)
    ap.add_argument("--min-width", type=int, default=1000)
    a = ap.parse_args()
    if a.cmd != "icon-search" and not a.out: sys.exit("--out DIR is required")
    if a.cmd == "icon-search": icon_search(a.args[0], a.set)
    elif a.cmd == "icon": icons(a.args, a.out, a.set, a.color, a.px)
    else: images(" ".join(a.args), a.out, a.kind, a.n, a.min_width)


if __name__ == "__main__":
    main()
