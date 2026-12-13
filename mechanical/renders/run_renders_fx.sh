#!/usr/bin/env bash
# "More futuristic" square ID exploration renders (docs/ux-id-futuristic.md v1.0, issue #4): D1-D4 + C reference.
#   BLENDER_DIR=/path/to/blender-4.2.23-linux-x64 CAD_REV=<sha> ./renders/run_renders_fx.sh [job ...]
#   SKIP_RENDER=1 re-captions existing renders/work_fx/*.png without running Blender.
# Needs mechanical/out/P40_{C,FX1,FX2,FX3,FX4}/render/*.stl from
#   CANDIDATES=P40_C,P40_FX1,P40_FX2,P40_FX3,P40_FX4 ./run.sh
# Writes captioned PNGs and contact_sheet.png to mechanical/renders/futuristic/; raw frames in renders/work_fx/.
set -euo pipefail
cd "$(dirname "$0")/.."
IMAGE=thermostat-render-rt:1
test -x "$BLENDER_DIR/blender"
docker image inspect "$IMAGE" >/dev/null 2>&1 || docker build -t "$IMAGE" renders
REV=${CAD_REV:?set CAD_REV to the CAD commit the meshes were generated from}
RREV=$(git rev-parse --short HEAD)$(git diff --quiet HEAD -- renders || echo +dirty)
VIEWS=(front34_lit front34_dark side wall_MI_dark)
ROWS=(C FX1 FX2 FX3 FX4)
ALL=()
for r in "${ROWS[@]}"; do for vw in "${VIEWS[@]}"; do ALL+=("${r}_${vw}"); done; done
ALL+=(FX2_wall_MI_evening_halo FX2_wall_MI_evening_halo_close)
JOBS=("$@")
if [ ${#JOBS[@]} -eq 0 ]; then JOBS=("${ALL[@]}"); fi
OUTD=renders/futuristic
mkdir -p renders/work_fx "$OUTD"
RUN=(docker run --rm --network none --user "$(id -u):$(id -g)" -e HOME=/tmp
     -e RENDER_WORK=/mech/renders/work_fx -e RENDER_STUDIO_SCREEN=screen-home-mi-f.png
     -v "$PWD":/mech -v "$BLENDER_DIR":/opt/blender:ro -w /mech "$IMAGE")
[ -n "${SKIP_RENDER:-}" ] || "${RUN[@]}" blender -b --factory-startup -noaudio -t 0 -P renders/render.py -- /mech "${JOBS[@]}" \
  2>&1 | grep -E "RENDERED|HALO|Error|Traceback|error" || true

note() {
  case "$1" in
    C_*) echo "Reference: variant C (concept v2.0) as on mech/cr3-radar @ bff6a50: matte black, 1.2 x 45 front bevel, R4 corners, window 0.6 chamfer.";;
    FX1_*) echo "D1 Monolith: gloss-black face (smooth-PEI print assumed; coupon needed) over matte sides; hairline window seam and chin slots, gloss ALS dot. Glass sits 1.2 below the face as CAD: flush needs a cover lens or a stack change (UX s4.1).";;
    FX2_wall_MI_evening_halo*) echo "D2 Float + Halo, evening, dark hallway: halo is a render-only light proxy - needs an LED ring + light guide that do not exist (UX s4.2, Q-FX3/Q-FX5). Halo set to 0.25 x screen white on the wall 3-5 mm outside the edge. 3.0 x 3.0 rear undercut; the plate edge is the visible step.";;
    FX2_*) echo "D2 Float: 3.0 inset x 3.0 deep rear undercut all round; the wall plate edge (2.5 in) is the visible rear step. No halo in this frame.";;
    FX3_*) echo "D3 Facet: 3.0 x 30 deg facets top/left/right, 6 mm 45 deg-class corner facets, bottom 1.2 x 45 (K4). 30 deg on the bed side needs support; 45 deg fallback in CAD (P40_FX3_45).";;
    FX4_*) echo "D4 Band: D1 front with a non-metal pearl 'titanium' side band z 12-26 (2-colour print; no metal, paint or plating). Glass 1.2 below the face as CAD.";;
  esac
}
CAP="Render from CAD mech/id-futuristic @ ${REV} (render code @ ${RREV}) + UX mock art. Exploration render, not a design decision. Not a photo or a prototype."
for j in "${JOBS[@]}"; do
  src=renders/work_fx/$j.png
  test -f "$src" || { echo "MISSING $src"; exit 1; }
  extra="Screen content is mock art."
  case "$j" in *dark*) extra="Screen asleep (dark).";; esac
  case "$j" in *wall_MI_dark*) extra="Mercer Island wall, screen asleep; switch plate 69.9 x 114.3 at 1.20 m [est].";; esac
  w=$("${RUN[@]}" identify -format %w "$src")
  "${RUN[@]}" convert "$src" \( -size "$((w - 40))x" -background white -fill '#222' -font DejaVu-Sans \
    -pointsize 22 caption:"$CAP
$(note "$j") $extra" -bordercolor white -border 20x14 \) -append +repage -depth 8 -strip "$OUTD/$j.png"
done
# contact sheet: one row per direction (C reference first), 4 views + the D2 halo frame in column 5
args=()
for r in "${ROWS[@]}"; do
  case "$r" in C) nm="C (reference)";; FX1) nm="D1 Monolith";; FX2) nm="D2 Float";; FX3) nm="D3 Facet";; FX4) nm="D4 Band";; esac
  for vw in "${VIEWS[@]}"; do args+=(-label "$nm: $vw" "$OUTD/${r}_${vw}.png"); done
  if [ "$r" = FX2 ]; then args+=(-label "D2: evening halo (render-only light)" "$OUTD/FX2_wall_MI_evening_halo_close.png")
  else args+=(-label "" "null:"); fi
done
"${RUN[@]}" montage "${args[@]}" -font DejaVu-Sans -pointsize 16 -tile 5x -geometry 520x+10+10 -background white \
  -title "Futuristic square ID exploration (ux-id-futuristic v1.0), CAD @ ${REV}: renders, not photos or prototypes" \
  -depth 8 -strip "$OUTD/contact_sheet.png"
ls -la "$OUTD"/*.png
