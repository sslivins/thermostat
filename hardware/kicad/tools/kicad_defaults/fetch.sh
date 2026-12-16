#!/usr/bin/env bash
# Re-derive kicad-<tag>.json from the tagged KiCad sources (see extract.py).
set -euo pipefail
tag="${1:-10.0.9}"; d="$(mktemp -d)"
for f in eeschema/erc/erc_item.cpp eeschema/erc/erc_settings.cpp pcbnew/drc/drc_item.cpp pcbnew/board_design_settings.cpp; do
  curl -sfL -o "$d/$(basename $f)" "https://gitlab.com/kicad/code/kicad/-/raw/$tag/$f"
done
python3 "$(dirname "$0")/extract.py" "$d" "$tag" > "$(dirname "$0")/kicad-$tag.json"
rm -rf "$d"
