#!/usr/bin/env bash
# Regenerate the enclosure skeleton headless on builder.mi (or any x86_64 Docker host).
#   cd mechanical && ./run.sh            # all candidates
#   CANDIDATES=P35 ./run.sh              # one candidate
# Outputs go to mechanical/out/<candidate>/ and mechanical/out/summary.json.
set -euo pipefail
cd "$(dirname "$0")"
IMAGE=thermostat-freecad:1.0.2
if ! docker image inspect "$IMAGE" >/dev/null 2>&1; then
  docker build -t "$IMAGE" docker
fi
REV=${SOURCE_REV:-$(git rev-parse --short HEAD 2>/dev/null || echo unknown)}
if [ -n "$(git status --porcelain -- . ':!out' 2>/dev/null || true)" ]; then REV="$REV+dirty"; fi
CANDS="${CANDIDATES:-P35,P40,P40U}"
mkdir -p out
for c in ${CANDS//,/ }; do rm -rf "out/$c"; done   # other candidates' outputs are kept
set +e
docker run --rm --network none --user "$(id -u):$(id -g)" \
  -v "$PWD":/mech -w /mech "${FCVOL[@]}" \
  -e MECH_DIR=/mech -e CANDIDATES="$CANDS" -e SOURCE_REV="$REV" \
  "$IMAGE" /mech/build.py 2>&1 | tee out/run.log
rc=${PIPESTATUS[0]}
set -e
(cd out && find . -type f \( -name "*.step" -o -name "*.stl" -o -name "*.3mf" -o -name "*.FCStd" \) | sort | xargs sha256sum > SHA256SUMS)
exit $rc
