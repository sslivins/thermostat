# Mechanical note: "futuristic" square ID exploration (D1–D4)

Status: exploration, issue #4. This is not a design decision and nothing has been printed.
Brief: `docs/ux-id-futuristic.md` v1.0 (branch `ux/g2a-wake` @ 6b76539).
Base: variant C, concept v2.0 (`mech/cr3-radar` @ bff6a50). Internals are used as-is.
Branch: `mech/id-futuristic`. CAD outputs were generated at 916003d with FreeCAD 1.0.2 (AppImage) on builder.mi. Renders use Blender 4.2.23 Cycles on builder.mi; the render-code rev is printed in every caption.

Evidence tags:
- [CAD-check]: measured on the FreeCAD solids by `mechanical/build.py` + `mechanical/id_fx.py`.
- [calculated]: arithmetic from parameters.
- [E]: engineering estimate or judgement.

There is no [measured] evidence. Nothing here shows that a part prints, fits, assembles or performs thermally.

## What changed and what didn't

- Each direction is a parametric candidate: `id_variant` 4–7, with the `fx_*` rows in `mechanical/params/base.csv` and the rows in `candidates.csv`. The geometry is in `mechanical/id_fx.py` and hooks into `build.py` via `apply_fx` / `fx_checks` / `fx_detail`.
- The frozen contract, electronics, radar geometry, W1F flush 1.48 window, Ø18 keep-out (x 22–40), ALS at x −31, vents, wall plate and 29.4 depth envelope are all unchanged. The C-variant rule set still runs and passes on every FX candidate [CAD-check].
- The halo LED does not exist. In the renders it is a render-only light proxy, and no electronics were added.
- Lead FYI: `mech/cr3-radar` @ 804ad94 moved the anchors to (±41.5, −37) and changed the ABS-P pocket to 1.9 with no notch. The D2 checks evaluate both anchor positions. The renders were not rebased.

## Results per direction

All six candidates (P40_C, FX1, FX2, FX3, FX3_45, FX4) have:
- zero interference;
- passing STEP round-trip;
- X1C meshes that are solid and manifold, with no self-intersections, fitting 256 mm;
- antenna-to-metal distances unchanged from C (cell 62.86, panel 0.3, screw heads 17.99 [CAD-check]; these are internals, not ID).

The only failed rule is the pre-existing "UX face target 85–100 mm" (face 109), which is the same as C.

| | D1 Monolith (P40_FX1) | D2 Float (P40_FX2) | D3 Facet (P40_FX3 / _45) | D4 Band (P40_FX4) |
|---|---|---|---|---|
| Face × depth | 109 × 29.4 | 109 × 29.4 (body 26.4 + 3.0 gap) | 109 × 29.4 | 109 × 29.4 |
| Change vs C | no window chamfer (hairline seam), hairline slots/ALS; gloss face is a print-surface choice | 3.0 inset × 3.0 deep rear undercut, all round | 3.0 wide × 30° facets top/left/right; 6 mm corner facets; bottom stays 1.2 × 45° | D1 + side band z 12–26 (colour change only) |
| Min outer wall | 1.556 elsewhere, 2.121 near can [CAD-check] | same as D1 [CAD-check] | 2.0 on facets and corners (inner fills) [CAD-check] | as D1 [CAD-check] |
| Top slot end to bevel/facet | 2.8 [CAD-check] | 2.8 | 2.27 (30°) / **1.0 (45°)** [CAD-check] | 2.8 |
| Antenna (K8) left wall | intact, margin 3.2 [CAD-check] | intact, **margin 0.2** above flex z 3.2 [CAD-check] | intact, 3.2 | intact; band 0.5 above flex top z 11.5 [calculated] |
| Radar | keep-out untouched | untouched | bottom 1.2 × 45° spans x −49.7..49.7, covering 22–40; corner facet 9.7 clear of x 40 [CAD-check] | untouched |
| Face-down print | all faces ≥ 45° [CAD-check] | ≥ 45° | **30°: 3 faces of 352 mm², 1.73 tall** / 45°: none [CAD-check] | ≥ 45° |
| Flags | glass sits 1.2 below the face; UX wants flush ±0.1 [CAD-check] | see Q-FX4 | see Q-FX4 | as D1 + metal-look reading |

## Q-FX4 answer

**D2: does the 3 × 3 undercut clear the plate and the 2.4 GHz antenna?**

Yes on clearance, but it consumes the skirt.
- Plate (R1.5) to body is 0.3 nominal [CAD-check].
- The lowest left-wall plastic over the antenna flex is 0.2 above the flex bottom (z 3.2), and no plastic is missing over the flex [CAD-check].
- Anchor heads (Ø9) to the undercut outline (±51.5): 9.0 at x ±38 (this base) and **5.5 at x ±41.5** (v2.1 @ 804ad94). Anchor heads to the exposed plate edge: 9.5 and 6.0 [calculated].

The costs:
- The 2.2 skirt is gone completely: no body plastic below z 3.0 [CAD-check]. A skirt needs inset ≤ 1.0 (FDM 1.2 wall), or ≤ 0.2 to keep the O31 2.0 near the can [calculated].
- The visible rear step is the plate edge: 2.5, not UX's 3.0 [calculated]. The plate becomes a show surface.
- Lateral body-to-plate engagement drops to 0. Location must move to internal features, which is a Gate 2b change [CAD-check].
- The ABS-P pocket wall at the plate bottom edge is 1.0 (< 1.2) and is now visible in the gap [calculated]. The 804ad94 pocket change (1.9, no notch) was not modelled here, so re-check it on rebase.
- The 0.2 margin over the flex leaves no room for tolerance stack. A real print would need ≥ 0.5 [E].
- The "0.5 standoff" in UX §4.2 does not exist in the CAD. The body sits on the plate.

**D3: can 30° facets print on the bed side?**

Not cleanly.
- Face-down, the three 30° facets start on the bed and flare outward 0.346 mm per 0.2 layer [calculated]. That is about 82% of a 0.42 line, against roughly 50% for a clean unsupported edge [E].
- Expect a drooped, stepped first 1.7 mm on a show edge. It needs support, which will scar a show face, or a different orientation [E].
- The 45° fallback (P40_FX3_45) has no shallow overhangs [CAD-check], but the top exhaust slot ends 1.0 from the facet, which is thin for FDM. Fix that by shortening the slots ~1 mm or narrowing the top facet to 2.0 [E].

## Other flags

- **D1/D4 flush glass:** with the contract stack the glass is 1.2 below the face. Getting it flush needs a cover lens or the panel moved 1.2 forward, which is a contract change [CAD-check].
- **D1/D4 gloss:** a smooth-PEI face-down print gives a glossy face [E]. Gloss level, orange-peel and seams need a coupon.
- **D4 band:** it is dielectric (an AMS colour swap, no metal, paint or plating) and stays off the face, the chin and the antenna z span. The band does run along the left wall above the antenna. If "no metal-look over the antenna" is read to cover the whole left wall, the band must break there. Lead/UX to rule.
- **D2 halo:** it needs an LED ring and light guide that don't exist (UX Q-FX3/Q-FX5); electronics and thermal review are required first. A rear LED ring also adds heat beside the temperature sensor path [E]. The renders set the halo to 0.25 × screen white on the wall 3–5 mm outside the edge.

## Renders

All renders are in `mechanical/renders/futuristic/`. They come from `renders/run_renders_fx.sh`, with captions "Render from CAD … Not a photo or a prototype".
- Views for C (reference) and FX1–FX4: `<row>_front34_lit`, `_front34_dark`, `_side`, `_wall_MI_dark`.
- D2 halo frames: `FX2_wall_MI_evening_halo` and `FX2_wall_MI_evening_halo_close`.
- `contact_sheet.png`: one row per direction, C first.

The screen art is UX mock art (`screen-home-mi-f.png`, `screen-dark.png`). The FX STEP/STL/3MF/FCStd/SVG outputs are in `mechanical/out/P40_FX*/`.

## Physical verification still needed (none done)

Prints and measurements need a person and Stefan's approval for any printing.
1. **D1 gloss coupon:** 40 × 40 face-down on smooth PEI, black PETG/PLA. Check gloss, seams and the hairline window seam.
2. **D3 facet coupon:** 30° and 45° facet edges, 20 mm long, face-down, with and without support. Inspect the first 2 mm of the edge.
3. **D2 fit coupon:** plate edge plus a 3 × 3 undercut corner section. Check the gap reads as uniform, the plate edge finish, and that the body still locates without the skirt (needs the Gate 2b internal features).
4. **D4 band:** an AMS colour-swap test strip to check the band line straightness and the colour seam.
5. Any chosen direction then goes back through the standard variant-C fit, assembly, thermal (sensor self-heating) and radar/2.4 GHz test plan on a printed full body.
