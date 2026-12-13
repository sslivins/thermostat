# Enclosure CAD (Gate 2a skeleton)

A parametric FreeCAD skeleton of the thermostat enclosure: wall plate, terminal
board, main board, panel and body, with board-side height zones and keepouts.
It is a **concept skeleton**, not a production enclosure. It has no latch
geometry, fillets, draft or ribs; those come in Gate 2b. The concept, design
rationale and test plan are in [`../docs/mechanical-concept.md`](../docs/mechanical-concept.md).

**Evidence class:** nominal CAD. Every pass in a report is a geometric check on
nominal dimensions. It is **not** a tolerance analysis and **not** a measured
fit. Nothing here has been printed or assembled.

> **PROTOTYPE, NOT FLAME-RATED.** The X1C meshes (`out/P40/*_X1C.*`) are for
> Bambu PC FR prototypes printed on Stefan's X1 Carbon. The V-0 evidence for
> Bambu PC FR is a 3.3 mm lab specimen only, not a UL card, and the printed
> walls are 1.2–2.2 mm. No flammability rating is claimed for any printed part
> or for the product. **A live install (real 24 VAC HVAC) is allowed only after
> test TH4 passes on the H-CAN board (option D can fitted) and with Stefan's
> approval for each install.** The bench, form-fit and UX prototypes may be
> ASA or PETG on a bench supply only. Put the same text on the label of every
> printed live-install prototype. See concept §14.15.5.
>
> The X1C meshes are face-body-down and plate-wall-side-down, in mm. The XY
> shrink scale (`x1c_xy_comp`) is **not** baked in: set it in Bambu Studio from
> fit coupon F11. These are pre-freeze skeleton shells with no latches; use them
> for coupons and form checks until the frozen board geometry is in.

## Conventions

- Units: **mm**.
- Origin: the wall plane at the wall-plate centre. The plate centre is the
  single-gang box centre.
- Axes: +x right and +y up as seen from the room; +z out of the wall toward the
  room.
- Board-side positions in the reports and drawings use the same origin. A board
  footprint origin is set later in `docs/interface-contract.md`, which
  hw-electronics owns.

## Files

| Path | What |
|---|---|
| `params/base.csv` | All parameters: alias, value or `=formula`, unit, status (`datasheet`, `cited`, `convention`, `est`, `design`, `derived`) and a source note |
| `params/candidates.csv` | Per-candidate overrides: **P35** (3.5" panel, PCB antenna in the top band), **P40** (4" panel, PCB antenna) and **P40U** (4" panel, u.FL flex antenna in the left side band) |
| `build.py` | Builds each candidate in FreeCAD. It loads the CSVs into a `Params` spreadsheet, and every solid's size and placement is an expression bound to that sheet. It then runs the checks, writes drawings and exports |
| `run.sh` | Runs `build.py` for all candidates in the pinned Docker image and writes `out/` |
| `summarize.py` | Prints `out/summary.json` and the per-candidate reports without FreeCAD |
| `docker/Dockerfile` | The pinned toolchain image |
| `out/<cand>/` | Generated outputs (see below) |

### Generated outputs, per candidate

- `<cand>.FCStd`: native FreeCAD document, with the spreadsheet and expression-bound solids.
- `<cand>_assembly.step`: AP214 exchange file with 7 solids (WallPlate, TerminalBoard, Terminals, MainBoard, Cell15F, Panel, Body).
- `<cand>_WallPlate.step` / `.stl` and `<cand>_Body.step` / `.stl`: printable-part exports for prototype FDM evaluation. They are skeletons and not print-ready.
- `<cand>_front.svg`, `_section_AA.svg`, `_wallplate_nest.svg`, `_board_interface.svg`, `_exploded_iso.svg`, `_assembled_iso.svg`: dimensioned drawings.
- `<cand>_report.json`: resolved parameters, bounding boxes, checks and file list.

`out/summary.json` lists every candidate with its pass flag and key sizes.
`out/SHA256SUMS` covers the STEP, STL and FCStd files, and `out/run.log` is
the container log. Committed outputs carry the source commit they were built
from in every drawing footer and report (`source_rev`). Regenerate after any
source change.

## Regenerate (builder.mi only)

```sh
# on builder.mi, from a checkout of this repo
cd mechanical
docker build -t thermostat-freecad:1.0.2 docker/      # once; ~4.5 GB
./run.sh                                              # writes out/, ~1 min
python3 summarize.py                                  # exit 0 = all candidates pass
docker rmi thermostat-freecad:1.0.2                   # free the disk when done
```

### Low-disk run (builder.mi short on space)

The normal image is about 4.5 GB, and its multi-stage build briefly needs about twice that. When the disk is short, mount the same verified AppImage read-only and use the 0.2 GB runtime image (`docker/Dockerfile.runtime`):

```sh
curl -fsSL -o fc.AppImage https://github.com/FreeCAD/FreeCAD/releases/download/1.0.2/FreeCAD_1.0.2-conda-Linux-x86_64-py311.AppImage
echo "e00be00ad9fdb12b05c5002bfd1aa2ea8126f2c1d4e2fb603eb7423b72904f61  fc.AppImage" | sha256sum -c -
chmod +x fc.AppImage && sudo mkdir -p /mnt/fc102
sudo mount -o loop,ro,offset=$(./fc.AppImage --appimage-offset) fc.AppImage /mnt/fc102
FC_MOUNT=/mnt/fc102 CANDIDATES=P40 ./run.sh && python3 summarize.py
sudo umount /mnt/fc102 && rm fc.AppImage && docker rmi thermostat-freecad-rt:1.0.2
```

`run.sh` writes `out/run.log` and `out/SHA256SUMS` (STEP, STL, 3MF, FCStd). Only the listed candidates are cleaned and rebuilt; the other candidates keep their previous outputs and `source_rev`.

`run.sh` stamps every output with `SOURCE_REV`: the git short SHA, plus
`+dirty` for uncommitted changes. You can also set it in the environment. The
container runs with `--network none` and the caller's uid.

## Pinned toolchain

| Item | Pin |
|---|---|
| FreeCAD | **1.0.2** conda AppImage `FreeCAD_1.0.2-conda-Linux-x86_64-py311.AppImage`, sha256 `e00be00ad9fdb12b05c5002bfd1aa2ea8126f2c1d4e2fb603eb7423b72904f61`, verified in the Dockerfile |
| Base image | `ubuntu:24.04@sha256:168a88cc61bdd95c8f871e3903d4e0a525e340c2b28a70dadd6d1503ecc7c391` |
| Entry point | `freecadcmd` (headless; no GUI or X server) |

Why 1.0.2 and not the newest 26.x: documents saved by 1.0.2 open in 1.0.x and
in 26.x, but the reverse is not guaranteed. Moving to a newer version is a
deliberate change: rebuild the image, regenerate the outputs and diff the reports.

## ID mockup renders (v1.9; v2.0/v2.1 radar re-renders of the C views)

`renders/` holds the ID mockup renders (variants A/B/C/D, concept §14.16.4)
and the pipeline that makes them. Like the CAD, they run on builder.mi only.

```sh
# 1. CAD with render meshes (writes out/<cand>/render/*.stl, not committed)
FC_MOUNT=/mnt/fc102 CANDIDATES=P40,P40_B,P40_C,P40_D ./run.sh
# 2. Blender 4.2.23 LTS (linux-x64 tarball; check it against blender-4.2.23.sha256 from the release dir)
BLENDER_DIR=$HOME/blender-4.2.23-linux-x64 CAD_REV=<sha of step 1> bash renders/run_renders.sh [job ...]
```

- Blender is bind-mounted read-only into a small `ubuntu:24.04` image with
  ImageMagick (`renders/Dockerfile`). The container runs with
  `--network none`.
- Jobs are `<variant>_<view>`, e.g. `C_front34_lit` or `C_wall_SP_evening`.
  With no arguments, all 14 run. Since v2.0 the contact sheet shows the 7 variant C
  tiles only (the `SHEET` list; C is the recommendation). The A/B/D PNGs are v1.9
  history, and `contact_sheet_v1.9.png` is the v1.9 sheet.
- Every frame is captioned with the CAD SHA and "Not a photo or a prototype".
- Futuristic square ID exploration (D1–D4, `docs/ux-id-futuristic.md`,
  `docs/mechanical-id-futuristic.md`):
  `CANDIDATES=P40_C,P40_FX1,P40_FX2,P40_FX3,P40_FX3_45,P40_FX4 ./run.sh`, then
  `BLENDER_DIR=... CAD_REV=<sha> bash renders/run_renders_fx.sh [job ...]`.
  This writes to `renders/futuristic/` (22 frames and `contact_sheet.png`). The D2 halo
  is a render-only light proxy.
- Screen art is the UX mock in `renders/input/`, copied from `docs/ux-id/` on
  `ux/g2a-wake`.
- Screen brightness is calibrated against the wall in each scene.
- **Renders are not evidence of fit, print quality, radar (RF) performance or thermal
  behaviour.** The W1F radar window is flush and unmarked, so it is not visible.
- `P40_B`, `P40_C` and `P40_D` are computed ID bodies on the P40 skeleton.
  `P40` stays the engineering baseline.

## Automated checks (per candidate)

| Check | What it proves | What it does not prove |
|---|---|---|
| Pairwise interference between real parts and keepout zones, with an explicit allow-list of intended contacts | No nominal overlaps | Fit under tolerance, print shrink or warp |
| Detector control: shifts the main board back by `term_clr + 0.5` and requires an overlap with the terminals | The interference detector actually fires | n/a |
| Rules: box-hole edge margin, bezel lip, chamber height, boss band, FDM wall/slot minima and UX face target | Nominal rule values | Strength, thermal behaviour or usability |
| Nest coverage of the cited outlines | The body footprint covers each listed outline by the margin | That the real Nest marks match the published sizes |
| Parametric smoke test: changes `nest_cover_d`, recomputes, checks the face grows, then restores | The model is driven by the sheet | n/a |
| STEP round trip: export, re-import, compare solid count and volume | The STEP export is valid and complete | Fidelity in other CAD tools (open it once in the receiving tool) |
| Antenna keepout distance to metal (panel, cell, screw heads), reported only | The nominal distances | RF performance |

The **UX face target** rule (≤ 100 mm) is reported but is not a build failure.
P40 and P40U exceed it on purpose so that the size trade-off stays visible.
