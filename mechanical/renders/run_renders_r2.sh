#!/usr/bin/env bash
# Round-2 square ID renders (docs/ux-id-futuristic.md v1.1 s8.3, issue #4): R1 dead-front tile, R2 black tile on
# a light body, R3 soft square + underglow, C as reference, plus Stefan's combinations R1P/R2P/R3P (D4-style
# non-metal band + wall light).
#   BLENDER_DIR=/path/to/blender-4.2.23-linux-x64 CAD_REV=<sha> ./renders/run_renders_r2.sh [job ...]
#   SKIP_RENDER=1 re-captions existing renders/work_r2/*.png without running Blender.
# Needs mechanical/out/P40_{C,R1,R3}/render/*.stl from  CANDIDATES=P40_C,P40_R1,P40_R3 ./run.sh
# Writes captioned PNGs and contact_sheet.png to mechanical/renders/futuristic/round2/; raw frames in renders/work_r2/.
set -euo pipefail
cd "$(dirname "$0")/.."
IMAGE=thermostat-render-rt:1
test -x "$BLENDER_DIR/blender"
docker image inspect "$IMAGE" >/dev/null 2>&1 || docker build -t "$IMAGE" renders
REV=${CAD_REV:?set CAD_REV to the CAD commit the meshes were generated from}
RREV=$(git rev-parse --short HEAD)$(git diff --quiet HEAD -- renders || echo +dirty)
VIEWS=(front34_lit front34_dark side wall_MI_dark)
ROWS=(C R1 R2W R3)
ALL=()
for r in "${ROWS[@]}"; do for vw in "${VIEWS[@]}"; do ALL+=("${r}_${vw}"); done; done
ALL+=(C_wall_MI_side45 R2W_wall_MI_side45 R2G_wall_MI_side45 R2G_wall_MI_dark
      R3_wall_MI_evening_glow R3_wall_MI_evening_glow_close
      R1P_front34_lit R1P_wall_MI_evening_halo_close R2P_front34_lit R2P_wall_MI_evening_halo_close
      R3P_front34_lit R3P_wall_MI_evening_glow_close)
JOBS=("$@")
if [ ${#JOBS[@]} -eq 0 ]; then JOBS=("${ALL[@]}"); fi
WORKD=renders/work_r2
OUTD=renders/futuristic/round2
mkdir -p "$WORKD" "$OUTD"
RUN=(docker run --rm --network none --user "$(id -u):$(id -g)" -e HOME=/tmp
     -e RENDER_WORK=/mech/$WORKD -e RENDER_STUDIO_SCREEN=screen-home-mi-f.png
     -v "$PWD":/mech -v "$BLENDER_DIR":/opt/blender:ro -w /mech "$IMAGE")
[ -n "${SKIP_RENDER:-}" ] || "${RUN[@]}" blender -b --factory-startup -noaudio -t 0 -P renders/render.py -- /mech "${JOBS[@]}" \
  2>&1 | grep -E "RENDERED|HALO|Error|Traceback|error" || true

# R1 extra frame: the same 3/4 view asleep (left) and awake (right)
CAPS=("${JOBS[@]}")
if [ -f "$WORKD/R1_front34_dark.png" ] && [ -f "$WORKD/R1_front34_lit.png" ]; then
  "${RUN[@]}" convert "$WORKD/R1_front34_dark.png" "$WORKD/R1_front34_lit.png" +append -depth 8 -strip "$WORKD/R1_asleep_awake.png"
  CAPS+=(R1_asleep_awake)
fi

SHEET="R1 needs a cover sheet + bonding."
GUIDE="R3 needs a light guide + LEDs."
note() {
  case "$1" in
    C_wall_MI_side45) echo "Reference: variant C (concept v2.0, mech/cr3-radar @ e9716f2 merged) seen at 45 deg from 1.5 m, for comparison with R2.";;
    C_*) echo "Reference: variant C (concept v2.0, mech/cr3-radar @ e9716f2 merged): matte black, 1.2 x 45 front bevel, R4 corners, window 0.6 chamfer.";;
    R1_asleep_awake) echo "R1 dead-front tile, asleep (left) and awake (right), same 3/4 view. $SHEET 1.1 PC sheet on 0.1 OCA over the panel, black rear mask with a clear active-area window; stops at y -35.5 above the radar keep-out; printed gloss chin as C. No AR film modelled. LCD-off black is a render assumption.";;
    R1P_wall*) echo "R1+ (Stefan's combination): R1 tile + non-metal pearl band z 12-26 + rear halo, evening, dark hallway. $SHEET Halo is a render-only light proxy: needs an LED ring + a rear light guide (<= 1.0 inset) that do not exist. Halo 0.25 x screen white on the wall.";;
    R1P_*) echo "R1+ (Stefan's combination): R1 dead-front tile + D4-style non-metal pearl 'titanium' side band z 12-26 (2-colour print, no metal/paint/plating). $SHEET Halo off in this frame.";;
    R1_*) echo "R1 dead-front tile: one gloss-black sheet over the whole face above the chin. $SHEET 1.1 PC sheet on 0.1 OCA, black rear mask with a clear active-area window; printed gloss chin (W1F, ALS, slots) as C. No AR film modelled.";;
    R2W_wall_MI_side45) echo "R2 black tile on a light body, warm white #E9E5DE, at 45 deg from 1.5 m (UX extra frame: the hover). No new part: 2-colour print, swap at z 25.4. Departs from the black-body choice (Q-FX6, Stefan).";;
    R2G_wall_MI_side45) echo "R2 black tile on a light body, light warm grey #CFCBC4, at 45 deg from 1.5 m. No new part: 2-colour print, swap at z 25.4. Departs from the black-body choice (Q-FX6, Stefan).";;
    R2G_*) echo "R2 black tile on a light body, light warm grey #CFCBC4. No new part: 2-colour print, swap at z 25.4 (front 4.0 matte black). Departs from the black-body choice (Q-FX6, Stefan).";;
    R2W_*) echo "R2 black tile on a light body, warm white #E9E5DE. No new part: 2-colour print, swap at z 25.4 (front 4.0 matte black as C). Geometry is C. Departs from the black-body choice (Q-FX6, Stefan).";;
    R2P_wall*) echo "R2+ (Stefan's combination): black front 4.0 on a non-metal pearl 'titanium' body + rear halo, evening, dark hallway. Halo is a render-only light proxy: needs an LED ring + a rear light guide (<= 1.0 inset) that do not exist. Halo 0.25 x screen white on the wall.";;
    R2P_*) echo "R2+ (Stefan's combination): black front 4.0 on a non-metal pearl 'titanium' body (2-colour print, swap at z 25.4; no metal/paint/plating). Halo off in this frame.";;
    R3P_wall*) echo "R3+ (Stefan's combination): R3 soft square + non-metal pearl band z 12-26 + underglow, evening, dark hallway. $GUIDE Guide in CAD (x -45..8, 1.0 x 3.0); LEDs are not designed. Underglow on the wall below the edge: lamp level + 0.25 x screen white (the dimmed lamp already lights the wall there). Mock shows 'Not calling' (no 'heating running' mock exists).";;
    R3P_*) echo "R3+ (Stefan's combination): R3 soft square + D4-style non-metal pearl 'titanium' side band z 12-26 (2-colour print). $GUIDE Underglow off in this frame.";;
    R3_wall_MI_evening_glow*) echo "R3 soft square, evening (3400 K render of a 2700 K lamp), dark hallway, underglow on. $GUIDE Guide in CAD (x -45..8, 1.0 x 3.0); LEDs not designed. Underglow on the wall below the edge: lamp level + 0.25 x screen white (the dimmed lamp already lights the wall there). Mock shows 'Not calling' (no 'heating running' mock exists).";;
    R3_*) echo "R3 soft square: R14 plan corners, R1.2 front fillet, frosted light guide at the bottom rear edge (x -45..8). $GUIDE Needs the main-board top corners rounded R11.3 (Q-FX8, hw-electronics). Underglow off in this frame.";;
  esac
}
CAP="Render from CAD mech/id-futuristic @ ${REV} (render code @ ${RREV}) + UX mock art. Exploration render, not a design decision. Not a photo or a prototype."
for j in "${CAPS[@]}"; do
  src=$WORKD/$j.png
  test -f "$src" || { echo "MISSING $src"; exit 1; }
  extra="Screen content is mock art."
  case "$j" in *dark*) extra="Screen asleep (dark).";; esac
  case "$j" in *wall_MI_dark*) extra="Mercer Island wall, screen asleep; switch plate 69.9 x 114.3 at 1.20 m [est].";; esac
  case "$j" in *side45*) extra="Mercer Island wall, daylight, screen awake; 85 mm lens.";; esac
  case "$j" in R1_asleep_awake) extra="Screen content (right) is mock art on a pure-black background.";; esac
  w=$("${RUN[@]}" identify -format %w "$src")
  "${RUN[@]}" convert "$src" \( -size "$((w - 40))x" -background white -fill '#222' -font DejaVu-Sans \
    -pointsize 22 caption:"$CAP
$(note "$j") $extra" -bordercolor white -border 20x14 \) -append +repage -depth 8 -strip "$OUTD/$j.png"
done
# contact sheet: one row per direction; columns = 4 standard views, the UX extra frame, Stefan's combination
# (front 3/4 lit, evening wall light). Last row: R2 grey, R3 at 1.5 m, and the round-1 D2 halo close-up.
t() { if [ -f "$OUTD/$2.png" ]; then args+=(-label "$1" "$OUTD/$2.png"); else args+=(-label "" "null:"); fi; }
n() { args+=(-label "" "null:"); }
args=()
for r in "${ROWS[@]}"; do
  case "$r" in C) nm="C (reference)";; R1) nm="R1 Dead-front tile";; R2W) nm="R2 Black tile, light body";; R3) nm="R3 Soft square";; esac
  for vw in "${VIEWS[@]}"; do t "$nm: $vw" "${r}_${vw}"; done
  case "$r" in
    C) t "C: 45 deg, 1.5 m" C_wall_MI_side45; n; n;;
    R1) t "R1: asleep / awake" R1_asleep_awake; t "R1+ band (lit)" R1P_front34_lit; t "R1+ band + halo, evening" R1P_wall_MI_evening_halo_close;;
    R2W) t "R2: 45 deg, 1.5 m (hover)" R2W_wall_MI_side45; t "R2+ titanium body (lit)" R2P_front34_lit; t "R2+ titanium + halo, evening" R2P_wall_MI_evening_halo_close;;
    R3) t "R3: evening underglow (close)" R3_wall_MI_evening_glow_close; t "R3+ band (lit)" R3P_front34_lit; t "R3+ band + underglow, evening" R3P_wall_MI_evening_glow_close;;
  esac
done
t "R2 grey: wall_MI_dark" R2G_wall_MI_dark; t "R2 grey: 45 deg, 1.5 m" R2G_wall_MI_side45
t "R3: evening underglow, 1.5 m" R3_wall_MI_evening_glow
args+=(-label "Round 1 D2 halo close (light accent, option)" "renders/futuristic/FX2_wall_MI_evening_halo_close.png")
n; n; n
"${RUN[@]}" montage "${args[@]}" -font DejaVu-Sans -pointsize 16 -tile 7x -geometry 480x+10+10 -background white \
  -title "Round-2 square ID (ux-id-futuristic v1.1 s8.3) + Stefan's band/light combinations, CAD @ ${REV}: renders, not photos or prototypes. R1 needs a cover sheet + bonding; R3 needs a light guide + LEDs." \
  -depth 8 -strip "$OUTD/contact_sheet.png"
ls -la "$OUTD"/*.png
