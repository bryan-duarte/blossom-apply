#!/usr/bin/env sh
# Makes the sized illustration files that the app serves, from the originals.
# Originals: apps/web/design/illustrations/*.webp (full size, lossless, not shipped).
# Output:    apps/web/public/illustrations/<name>-<width>.webp
# Needs cwebp (brew install webp). Run it again after you add or change an original.
set -eu

cd "$(dirname "$0")/.."
SRC=design/illustrations
OUT=public/illustrations
WIDTHS="160 320 640 1200"

mkdir -p "$OUT"
rm -f "$OUT"/*.webp

for original in "$SRC"/*.webp; do
  name=$(basename "$original" .webp)
  crop=""
  # The receipt render keeps the empty floor of its scene. Crop to the object.
  if [ "$name" = "fee-receipt" ]; then crop="-crop 860 150 1140 860"; fi
  for width in $WIDTHS; do
    # shellcheck disable=SC2086
    cwebp -quiet -q 84 -alpha_q 100 -m 6 $crop -resize "$width" 0 "$original" -o "$OUT/$name-$width.webp"
  done
done

ls -l "$OUT"
