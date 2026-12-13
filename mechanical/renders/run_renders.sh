#!/usr/bin/env bash
# ID mockup renders on builder.mi (concept v2.0 radar-only, issues #4 / #8).
#   BLENDER_DIR=/path/to/blender-4.2.23-linux-x64 CAD_REV=<sha> ./renders/run_renders.sh [job ...]
#   SKIP_RENDER=1 re-captions existing renders/work/*.png without running Blender.
# Needs mechanical/out/P40{,_B,_C,_D}/render/*.stl from ./run.sh (CANDIDATES=P40,P40_B,P40_C,P40_D).
# Writes captioned PNGs and contact_sheet.png to mechanical/renders/; raw frames in renders/work/.
set -euo pipefail
cd "$(dirname "$0")/.."
IMAGE=thermostat-render-rt:1
test -x "$BLENDER_DIR/blender"
docker image inspect "$IMAGE" >/dev/null 2>&1 || docker build -t "$IMAGE" renders
REV=${CAD_REV:?set CAD_REV to the CAD commit the meshes were generated from}
ALL=(A_front34_lit A_front34_dark A_side A_chin B_front34_lit B_chin
     C_front34_lit C_front34_dark C_side C_chin C_wall_MI C_wall_SP C_wall_SP_evening D_front34_lit)
# v2.0 (CR-3): the contact sheet shows variant C only (the recommendation; lead, #8). The A/B/D PNGs
# in renders/ are v1.9 (PIR era) and are not on the sheet unless re-rendered.
SHEET=(C_front34_lit C_front34_dark C_side C_chin C_wall_MI C_wall_SP C_wall_SP_evening)
JOBS=("$@")
if [ ${#JOBS[@]} -eq 0 ]; then JOBS=("${ALL[@]}"); fi
mkdir -p renders/work
RUN=(docker run --rm --network none --user "$(id -u):$(id -g)" -e HOME=/tmp
     -v "$PWD":/mech -v "$BLENDER_DIR":/opt/blender:ro -w /mech "$IMAGE")
[ -n "${SKIP_RENDER:-}" ] || "${RUN[@]}" blender -b --factory-startup -noaudio -t 0 -P renders/render.py -- /mech "${JOBS[@]}" \
  2>&1 | grep -E "RENDERED|Error|Traceback|error" || true

note() {
  case "$1" in
    A_*) echo "Variant A: P40 as modelled (sharp edges). Radar-only (CR-3): flush 1.48 mm W1F window at +31, unmarked.";;
    B_*) echo "Variant B: quiet chin (0.3 mm slot/ALS chamfers, flush dark ALS light pipe at -31; radar W1F window at +31, flush, unmarked).";;
    C_wall_MI) echo "Variant C at Mercer Island (°F). 109 mm face, 29.4 mm deep; switch plate 69.9 x 114.3 at 1.20 m [est]. Radar-only: flush unmarked chin window, nothing visible.";;
    C_wall_SP_evening) echo "Variant C at Sun Peaks (°C), evening: one 2700 K lamp (colour rendered part white-balanced), screen at night level (~1.2x wall). 109 mm face, 29.4 mm deep. Radar-only: flush unmarked chin window, nothing visible.";;
    C_wall_SP) echo "Variant C at Sun Peaks (°C). 109 mm face, 29.4 mm deep; switch plate 69.9 x 114.3 at 1.20 m [est]. Radar-only: flush unmarked chin window, nothing visible.";;
    C_*) echo "Variant C: softened edges (front bevel 1.2 all round; R4 corners; window 0.6 chamfer; 0.2 rear reveal). Radar behind a flush, unmarked 1.48 mm chin window at +31 (nothing visible); ALS -31.";;
    D_*) echo "Variant D: full-bleed glass. Production concept, not planned (F4). Radar window not modelled under glass.";;
  esac
}
CAP="Render from CAD mech/cr3-radar @ ${REV} + UX mock art. Not a photo or a prototype."
for j in "${JOBS[@]}"; do
  src=renders/work/$j.png
  test -f "$src" || { echo "MISSING $src"; exit 1; }
  extra="Screen content is mock art."
  case "$j" in *dark*) extra="Screen off (dark).";; esac
  w=$("${RUN[@]}" identify -format %w "$src")
  # caption: wraps to the image width, so narrow frames (side profile) keep the full text
  "${RUN[@]}" convert "$src" \( -size "$((w - 40))x" -background white -fill '#222' -font DejaVu-Sans \
    -pointsize 22 caption:"$CAP
$(note "$j") $extra" -bordercolor white -border 20x14 \) -append +repage -depth 8 -strip "renders/$j.png"
done
args=()
for j in "${SHEET[@]}"; do args+=(-label "$j" "renders/$j.png"); done
"${RUN[@]}" montage "${args[@]}" -font DejaVu-Sans -pointsize 16 -tile 4x -geometry 560x+10+10 \
  -title "Variant C ID mockups, radar-only (concept v2.0, CAD @ ${REV}): renders, not photos or prototypes" -depth 8 -strip renders/contact_sheet.png
ls -la renders/*.png
