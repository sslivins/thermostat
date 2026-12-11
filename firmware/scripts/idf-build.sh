#!/usr/bin/env bash
# Build the ESP-IDF esp32s3 skeleton and print the artifact checksums.
# Expects ESP-IDF in $IDF_PATH (espressif/idf:v6.1 image).
# Usage: firmware/scripts/idf-build.sh
set -euo pipefail
here="$(cd "$(dirname "$0")/.." && pwd)"
# shellcheck disable=SC1091
. "$IDF_PATH/export.sh" >/dev/null
cd "$here"
idf.py --version
idf.py set-target esp32s3
idf.py build
idf.py size
cd build
sha256sum thermostat.bin bootloader/bootloader.bin partition_table/partition-table.bin | tee sha256sums.txt
