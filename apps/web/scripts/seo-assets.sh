#!/usr/bin/env sh
# Makes the icon and social preview files that the app serves, from the sources.
# Sources: public/favicon.svg, design/seo/icon-full-bleed.svg, design/seo/og-image.html
# Output:  public/favicon.ico, public/apple-touch-icon.png, public/icon-*.png, public/og-image.png
# Needs Google Chrome and python3. Run it again after you change a source.
set -eu

cd "$(dirname "$0")/.."
CHROME=${CHROME:-"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"}
OUT=$PWD/public
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT

# render <source> <size WxH> <output> [transparent]
render() {
  background=""
  if [ "${4:-}" = "transparent" ]; then background="--default-background-color=00000000"; fi
  # shellcheck disable=SC2086
  "$CHROME" --headless --disable-gpu --hide-scrollbars --force-device-scale-factor=1 \
    --allow-file-access-from-files --virtual-time-budget=5000 $background \
    --window-size="$2" --screenshot="$3" "file://$PWD/$1" >/dev/null 2>&1
}

render public/favicon.svg 16,16 "$TMP/16.png" transparent
render public/favicon.svg 32,32 "$TMP/32.png" transparent
render public/favicon.svg 48,48 "$TMP/48.png" transparent
render public/favicon.svg 192,192 "$OUT/icon-192.png" transparent
render public/favicon.svg 512,512 "$OUT/icon-512.png" transparent
render design/seo/icon-full-bleed.svg 180,180 "$OUT/apple-touch-icon.png"
render design/seo/icon-full-bleed.svg 512,512 "$OUT/icon-maskable-512.png"
render design/seo/og-image.html 1200,630 "$OUT/og-image.png"

# favicon.ico: the 16, 32 and 48 px PNGs in one ICO container.
python3 - "$TMP" "$OUT/favicon.ico" <<'PY'
import struct, sys
from pathlib import Path

folder, target = Path(sys.argv[1]), Path(sys.argv[2])
images = [(size, (folder / f"{size}.png").read_bytes()) for size in (16, 32, 48)]
header = struct.pack("<HHH", 0, 1, len(images))
offset = len(header) + 16 * len(images)
entries, data = b"", b""
for size, png in images:
    entries += struct.pack("<BBBBHHII", size, size, 0, 0, 1, 32, len(png), offset + len(data))
    data += png
target.write_bytes(header + entries + data)
PY

cd "$OUT" && ls -l favicon.* apple-touch-icon.png icon-*.png og-image.png
