#!/usr/bin/env bash
# Gate 2b KiCad CI entry point (plan §6.2).  Runs in the pinned KiCad
# image, both in GitHub Actions and on builder.mi (elec-sch-* containers).
#
#   hardware/kicad/tools/ci.sh [OUT_DIR]
#
# Every step runs even if an earlier one fails, so the artifact set is
# complete; the script exits 1 if any step failed.
set -uo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
KI="$(cd "$HERE/.." && pwd)"
OUT="${1:-$KI/out}"
mkdir -p "$OUT"
export PYTHONDONTWRITEBYTECODE=1
STATUS="$OUT/steps.tsv"
: > "$STATUS"
fail=0

step() {  # step <name> <cmd...>
  local name="$1"; shift
  echo "::group::$name"
  "$@" 2>&1 | tee "$OUT/$name.log"
  local rc=${PIPESTATUS[0]}
  echo "::endgroup::"
  printf '%s\t%s\n' "$name" "$rc" >> "$STATUS"
  if [ "$rc" -ne 0 ]; then echo "STEP FAILED: $name (rc=$rc)"; fail=1; fi
}
skip() { printf '%s\tSKIP: %s\n' "$1" "$2" >> "$STATUS"; echo "SKIP $1: $2"; }

kicad-cli --version | tee "$OUT/kicad-version.txt"

# 1. regeneration: committed library/schematics must equal generator output
regen() {
  local tmp; tmp="$(mktemp -d)"; local bad=0
  if [ -d "$KI/lib/symbols" ]; then
    cp -r "$KI/lib" "$tmp/lib"
    python3 "$HERE/symgen.py" "$tmp/lib" >/dev/null || bad=1
    if ! cmp -s "$tmp/lib/thermostat.kicad_sym" "$KI/lib/thermostat.kicad_sym"; then
      echo "REGEN_DIFF: lib/thermostat.kicad_sym differs from symgen output"; bad=1
    fi
  fi
  for prj in main plate; do
    [ -f "$KI/$prj/design.yaml" ] || continue
    mkdir -p "$tmp/$prj"
    python3 "$HERE/schgen.py" "$KI/$prj/design.yaml" "$tmp/gen-$prj" >/dev/null || bad=1
    for f in "$tmp/gen-$prj"/*; do
      b="$(basename "$f")"
      if ! cmp -s "$f" "$KI/$prj/$b"; then echo "REGEN_DIFF: $prj/$b differs from schgen output"; bad=1; fi
    done
  done
  rm -rf "$tmp"
  [ $bad -eq 0 ] && echo "regen: committed sources match generators"
  return $bad
}
step regen regen

# 2. library
if [ -f "$KI/lib/thermostat.kicad_sym" ]; then
  step lib_check python3 "$HERE/lib_check.py" "$KI/lib" --require-fields \
    --projects "$KI/main" "$KI/plate" --json "$OUT/lib_check.json"
else
  skip lib_check "project library not yet committed"
fi

# 3. schematics: ERC gate, boundary check, exports
raws=()
for prj in main plate; do
  sch="$KI/$prj/thermostat-$prj.kicad_sch"
  if [ -f "$sch" ]; then
    ports=()
    [ "$prj" = main ] && ports=(--ports "$KI/ports.yaml")
    step "gates-$prj" python3 "$HERE/gates.py" "$sch" "${ports[@]}" \
      --waivers "$KI/waivers.yaml" --out "$OUT/$prj" --exports
    raws+=("$OUT/$prj/thermostat-$prj-bom-raw.csv=$prj")
  else
    skip "gates-$prj" "$prj schematic not yet drawn"
  fi
done

# 4. BOM
if [ ${#raws[@]} -gt 0 ]; then
  stub=()
  [ -f "$KI/../bom/bom-g2b-stub.csv" ] && stub=(--stub "$KI/../bom/bom-g2b-stub.csv")
  step bom python3 "$HERE/bom_build.py" --raw "${raws[@]}" "${stub[@]}" --out "$OUT/bom"
else
  skip bom "no schematic yet"
fi

# 5. gate fixtures (P0 + reason-coded negatives)
step fixtures python3 "$HERE/tests/run_fixtures.py" --out "$OUT/fixtures"

# 6. manifest (always)
python3 "$HERE/manifest.py" "$KI" "$OUT" > "$OUT/manifest.log" 2>&1 || { echo "manifest failed"; fail=1; }

echo "---- steps ----"; cat "$STATUS"
exit $fail
