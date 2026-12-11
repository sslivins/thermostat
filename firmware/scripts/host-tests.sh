#!/usr/bin/env bash
# Build and run the control_core host tests (CMake + Unity + ctest).
# Runs inside espressif/idf (uses its cmake, ninja and Unity) or any host
# with cmake >= 3.16, ninja and a C11 compiler (Unity fetched if no IDF).
# Usage: firmware/scripts/host-tests.sh [build-dir]
set -euo pipefail
here="$(cd "$(dirname "$0")/.." && pwd)"
build="${1:-$here/build-host}"
cmake -S "$here/test/host" -B "$build" -G Ninja -DCMAKE_BUILD_TYPE=Debug
cmake --build "$build" -j "$(nproc)"
ctest --test-dir "$build" --output-on-failure --timeout 1800 -j "$(nproc)"
