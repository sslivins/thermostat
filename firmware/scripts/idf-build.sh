#!/usr/bin/env bash
# Build the ESP-IDF skeleton for one target and print the artifact checksums.
# Expects ESP-IDF in $IDF_PATH. CI pins espressif/idf:v6.1.1, the first
# release that lists esp32s31 as supported (v6.1 had it as preview only).
# Usage: firmware/scripts/idf-build.sh [esp32s3|esp32s31]   (default esp32s3)
# Output: firmware/build-<target>/ (its own sdkconfig; the defaults carry no
# target, so the two builds never share configuration).
# IDF_PREVIEW=1 adds --preview to set-target (an S31 check on an IDF that
# still lists it as a preview target; never used by CI).
set -euo pipefail
target="${1:-esp32s3}"
case "$target" in
  esp32s3 | esp32s31) ;;
  *)
    echo "unsupported target: $target" >&2
    exit 2
    ;;
esac
here="$(cd "$(dirname "$0")/.." && pwd)"
# shellcheck disable=SC1091
. "$IDF_PATH/export.sh" >/dev/null
cd "$here"
b="build-$target"
idf=(idf.py -B "$b" -D SDKCONFIG="$b/sdkconfig")
idf.py --version
"${idf[@]}" ${IDF_PREVIEW:+--preview} set-target "$target"
"${idf[@]}" build
"${idf[@]}" size
cd "$b"
grep -q "^CONFIG_IDF_TARGET=\"$target\"$" sdkconfig
sha256sum thermostat.bin bootloader/bootloader.bin partition_table/partition-table.bin | tee sha256sums.txt