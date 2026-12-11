#!/usr/bin/env bash
# Build and run the control_core host tests (CMake + Unity + ctest).
# Runs inside espressif/idf (uses its cmake, ninja and Unity) or any host
# with cmake >= 3.16, ninja and a C11 compiler (Unity fetched if no IDF).
# Usage: firmware/scripts/host-tests.sh [build-dir]
set -euo pipefail
here="$(cd "$(dirname "$0")/.." && pwd)"
build="${1:-$here/build-host}"
# In the IDF image cmake/ninja are only on PATH after export.sh (CI runs
# bash --noprofile, so do not rely on a login shell).
if ! command -v cmake >/dev/null 2>&1 && [ -n "${IDF_PATH:-}" ]; then
  # shellcheck disable=SC1091
  . "$IDF_PATH/export.sh" >/dev/null
fi
cmake -S "$here/test/host" -B "$build" -G Ninja -DCMAKE_BUILD_TYPE=Debug
cmake --build "$build" -j "$(nproc)"
ctest --test-dir "$build" --output-on-failure --timeout 1800 -j "$(nproc)" -V >"$build/ctest.log" 2>&1 || rc=$?
grep -E ':FAIL|tests passed|tests failed' "$build/ctest.log" || true
echo "--- Unity per-suite totals ---"
grep -E '^[0-9]+: [0-9]+ Tests [0-9]+ Failures [0-9]+ Ignored' "$build/ctest.log" | sort -n || true
awk '/^[0-9]+: [0-9]+ Tests [0-9]+ Failures/ {t+=$2; f+=$4} END {print "TOTAL: " t " test cases, " f " failures"}' "$build/ctest.log"
if [ "${rc:-0}" -ne 0 ]; then
  cat "$build/ctest.log"
  exit "$rc"
fi
