#!/usr/bin/env bash
# Render a .pptx/.docx/.pdf to PNG pages for visual QA.
# Usage: render.sh <file> [outdir] [dpi]
# Output: <outdir>/<stem>.pdf, <outdir>/<stem>-NN.png, <outdir>/<stem>-sheet.png (contact sheet, if Pillow present)
set -euo pipefail
IN="$1"; OUT="${2:-$(dirname "$IN")/render}"; DPI="${3:-80}"
mkdir -p "$OUT"
STEM="$(basename "${IN%.*}")"
EXT="${IN##*.}"

find_soffice() {
  for c in soffice libreoffice /Applications/LibreOffice.app/Contents/MacOS/soffice; do
    command -v "$c" >/dev/null 2>&1 && { echo "$c"; return; }
    [ -x "$c" ] && { echo "$c"; return; }
  done
  echo ""; }

if [ "$EXT" = "pdf" ]; then
  cp "$IN" "$OUT/$STEM.pdf" 2>/dev/null || true
else
  SO="$(find_soffice)"
  [ -z "$SO" ] && { echo "ERROR: LibreOffice not found" >&2; exit 2; }
  # Private profile so a running LibreOffice or a stale lock does not block headless conversion.
  PROFILE="$(mktemp -d)"
  "$SO" -env:UserInstallation=file://"$PROFILE" --headless --convert-to pdf --outdir "$OUT" "$IN" >/dev/null 2>&1
  rm -rf "$PROFILE"
fi
[ -f "$OUT/$STEM.pdf" ] || { echo "ERROR: PDF not produced" >&2; exit 3; }

rm -f "$OUT/$STEM"-[0-9]*.png
pdftoppm -r "$DPI" -png "$OUT/$STEM.pdf" "$OUT/$STEM"
ls "$OUT/$STEM"-*.png | grep -v sheet

python3 - "$OUT" "$STEM" <<'PY' 2>/dev/null || true
import sys, glob, math
from PIL import Image
out, stem = sys.argv[1], sys.argv[2]
files = sorted(f for f in glob.glob(f"{out}/{stem}-*.png") if not f.endswith("-sheet.png"))
if len(files) < 2: sys.exit()
ims = [Image.open(f) for f in files]
w = 640; h = int(ims[0].height * w / ims[0].width)
cols = 3 if len(ims) > 4 else 2; rows = math.ceil(len(ims) / cols)
sheet = Image.new("RGB", (cols * (w + 10) + 10, rows * (h + 10) + 10), "#888")
for i, im in enumerate(ims):
    sheet.paste(im.convert("RGB").resize((w, h)), (10 + (i % cols) * (w + 10), 10 + (i // cols) * (h + 10)))
sheet.save(f"{out}/{stem}-sheet.png"); print(f"{out}/{stem}-sheet.png")
PY
