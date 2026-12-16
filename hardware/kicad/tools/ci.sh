#!/usr/bin/env bash
# Thin wrapper (plan §6.2): the CI driver is tools/ci.py; the run manifest
# is written last, after every output exists.
#   hardware/kicad/tools/ci.sh [OUT_DIR [ci.py options]]
set -uo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
KI="$(cd "$HERE/.." && pwd)"
REPO="$(cd "$KI/../.." && pwd)"
OUT="${1:-$KI/out}"
export PYTHONDONTWRITEBYTECODE=1
python3 "$HERE/ci.py" --root "$KI" --out "$OUT" "${@:2}"
rc=$?
python3 "$HERE/manifest.py" --repo "$REPO" --out "$OUT" || rc=1
exit $rc