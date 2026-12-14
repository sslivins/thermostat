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

---

# Round 2: R1 dead-front, R2 black tile on a light body, R3 soft square (+ Stefan's band/light combinations)

Brief: `docs/ux-id-futuristic.md` v1.1 §8 (`ux/g2a-wake` @ e84b126); UX round-1 review #4 7680668734; Stefan's input on #4 (likes the D2 wall light and the D4 band → combined variants R1+/R2+/R3+).
Base: `mech/cr3-radar` @ e9716f2 (anchors (±41.5, −37), ABS-P pocket 1.9 with no notch) was **merged** into `mech/id-futuristic` (ae7d961), not rebased, so the round-1 SHAs stay reachable. Round-1 renders and `out/P40_FX*` are left as they were (built on bff6a50 internals) and are stale against the new base; they were not rebuilt.
CAD outputs at 0d92ca4 (FreeCAD 1.0.2 AppImage, builder.mi): `P40_R1`, `P40_R3`, `P40_R3_CB` (check-only). `P40_C` was rebuilt on builder.mi as the render reference and passes on the merged base; the committed `out/P40_C` is the one from `mech/cr3-radar` (unchanged). Renders: Blender 4.2.23 Cycles, `renders/run_renders_r2.sh`. The three underglow frames were re-rendered at render code 6d04d28. All other frames are from 11b002a, which differs only in the underglow level, and were re-captioned at 6d04d28.

## Common results

- R1 and R3 have zero interference, a passing STEP round-trip, and X1C meshes that are solid, manifold, without self-intersections and inside 256 mm [CAD-check]. Antenna-to-metal distances are unchanged from C: cell 62.86, panel 0.3, screw heads 17.99 [CAD-check].
- The C rule set runs on R1/R3 unchanged: W1F 1.48 flush at z 29.4, d1 7.899 nominal (7.341..8.429 worst case), half-power aperture 15.564 × 13.377, beam to body 0.001 nominal [CAD-check]. The only pre-existing FAIL is the "UX face target 85–100 mm" (face 109), as on C.
- Face 109 × 109, depth 29.4 on all three; no depth change [CAD-check].
- R2 is colour-only on P40_C, so no new CAD.

| | R1 Dead-front (P40_R1) | R2 Black tile, light body (P40_C) | R3 Soft square (P40_R3) |
|---|---|---|---|
| Change vs C | 1.1 PC cover sheet over the face above y −35.5 on 0.1 OCA; rear black mask with a clear active-area window; printed gloss chin keeps W1F, ALS and slots | 2-colour print: z ≥ 25.4 (front 4.0) black, body #E9E5DE (R2W) or #CFCBC4 (R2G) | R14 plan corners (inner R11.8), R1.2 front fillet instead of the 1.2 × 45 bevel, 1.0 × 3.0 frosted guide in the bottom rear edge, x −45..8 |
| Radar keep-out | sheet edge 0.6 above the Ø18 keep-out top [CAD-check]; chin as C | as C | arc starts 0.5 left of x 40 [CAD-check] |
| Beam (K4) | face plane ends at y −53.3 on the radar axis; beam margin 0.774 (≥ 0.5) [CAD-check] | as C (0.774) | same: fillet tangent at the same 1.2 inset; 0.774 [CAD-check] |
| Antenna (K8) | left wall intact, margin 3.2 [CAD-check] | as C | intact, 3.2; arc starts 0.5 above antf_y1 [CAD-check] |
| Walls | printed frame under the sheet 2.0 at 3 sample points [CAD-check] | as C | corner wall 2.2 (concentric) [CAD-check]; 1.2 behind the guide (outside the can's 15 mm zone) [CAD-check] |
| Print (X1C, face-down) | bed contact is the chin only; the frame bond face is 1.1 above the bed → support or rear-down print [CAD-check] | as C; one AMS swap at z 25.4 | R1.2 fillet on the bed edge: shallowest face 22.5° [CAD-check]; first layer steps 0.66 out from the bed contact [calculated] |
| Result | **pass** | n/a (C geometry) | **1 FAIL**: ABS-P pocket corner (below) |

### R1 notes
- The sheet replaces the face skin, so the outer face stays at z 29.4 and the sheet bonds to the panel cover glass through 0.1 OCA (no air gap) [CAD-check].
- Mask band between the active-area bottom and the sheet edge: 0.91 [CAD-check].
- Panel retention changes: the printed chin lip over the cover-glass bottom border is 2.04 [CAD-check]; elsewhere retention is the OCA bond. That is a new bonding step and a service problem (the panel can't come out without debonding) [E].
- The chin keeps C's side bevel; the sheet edge is square, so there is a small step at the seam on the sides [E].
- Flags for UX/electronics: capacitive touch through 1.1 PC + 0.1 OCA (Q-FX7, not checked here); AR film for the 2 % reflectance target (not modelled); about +9 % backlight for the sheet's transmission loss [E]; "LCD off = black" is a render assumption.
- In the asleep render the active-area window still reads as a slightly lighter square against the mask (panel-off #0B0B0C behind clear PC vs #060606 mask). A true dead front needs a tinted sheet or a smoked window print matched to the panel-off black [E]; a sample decides.
- Seen from the side, the clear PC edge of the sheet reads as a light line above the chin seam [E].

### R2 notes
- No undercut: a 1.0 inset at the colour line would leave less than the O31 2.0 wall near the can [calculated].
- It departs from the black-body choice (Q-FX6); Stefan to rule.
- R2+ uses the non-metal "titanium" #8A8D91 sheen colour for the whole body behind the black front.

### R3 notes
- **ABS-P pocket corner (FAIL at 0d92ca4; fixed at 07988d8 with an R1 corner, see 'Round 2, review fixes')**: with plate corners R11.5 (concentric with R14), the pocket corner (41.0, −51.0) is 0.988 from the plate outline, against the 1.0 rule [CAD-check]. Options: round the pocket/absorber outer corner ≥ R1 (radar owner, hw-electronics), or tolerate 0.988 by ruling. A smaller plate R would clash with the R11.8 cavity [calculated].
- Light guide: 1.0 deep, not UX's 1.5, to keep a 1.2 wall behind it; UX's 1.5 would leave 0.7 [CAD-check]. It clears the intake slots (0 overlap), ends 5.0 left of x 13 (K9), and is 85.6 from the R_S can [CAD-check]. Guide to plate 1.5, to screw heads 7.35 [CAD-check].
- The guide is in CAD; its LEDs, driver and flex are not designed. A light source next to the bottom intake adds heat upstream of the temperature sensor [E]; electronics and thermal review needed before it is real.
- R1.2 front fillet on the bed edge: printing face-down, the first 0.2 layer sits 0.66 outward of the bed contact line and the next 0.23 [calculated]. Expect a slightly drooped front edge; a coupon decides between the fillet and a printed 0.6 × 45 + small radius [E].

## Q-FX8 answer

**Do R3's R14 corners clear the board and bosses?**
- **Bosses: yes.** The Ø8 boss keep-outs stay ≥ 4.0 from the inner wall (min of 4) [CAD-check]. They sit on the straight walls, outside the arcs.
- **Bottom board corners: yes.** No board (with tabs) in the lower corner zones [CAD-check].
- **Top board corners: no, with the contract board.** The square board's top corners (±51.8, 51.8) are 4.181 beyond the R11.8 inner arc [CAD-check]; P40_R3_CB shows Body ∩ MainBoard = 52.72 mm³ [CAD-check].
  - P40_R3 uses a proposal board with the top corners rounded R11.3 (concentric, 0.5 board clearance kept): 0 overlap, 0.5 clearance [CAD-check]. It removes 27.4 mm² per corner [calculated]. The top-left corner is the module/antenna corner, so this needs hw-electronics.
  - With the square contract board, the largest plan corner R is 5.1 (FDM 1.2 wall) or 3.2 (O31 2.0 wall) [CAD-check].
- Screw heads (anchors ±41.5 and box screws) stay 5.85 inside the R11.5 plate [CAD-check]. The ABS-P pocket corner is the one FAIL (above).

**Does the R1.2 front fillet keep the radar beam clearance?**
Yes. The fillet is tangent to the face at the same 1.2 inset as C's bevel line, so the face plane still ends at y −53.3 on the radar axis and the beam lower edge keeps 0.774 (≥ 0.5) [CAD-check]. K4 says "1.2 × 45°": the fillet meets it in intent but not in wording, so UX/lead to rule.

## Stefan's combinations (R1+, R2+, R3+)

- The band is D4's: non-metal pearl #8A8D91 on the side walls z 12–26, an AMS colour swap; no metal, paint or plating, and off the face, chin and the antenna z span (flex top z 11.5) [calculated].
- Wall light: halo for R1+/R2+ (render proxy just outside the rear reveal; a real one needs a rear guide with ≤ 1.0 inset to keep the skirt, as in Q-FX4 [calculated]); underglow for R3+ (the CAD guide).
- Light level: halo frames set the wall 3–5 mm outside the top edge to 0.25 × screen white in total (as round 1). Below the device the dimmed lamp already lights the wall above that level, so the underglow frames add 0.25 × screen white over the lamp level (total about 0.55 × screen white there) [calculated from the render calibration]. Values per frame are in the render host's `renders/work_r2/<job>.json` (not committed).
- All light sources are render-only proxies. No LEDs were added to the electronics.
- How they read: the halo (R1+/R2+) is clearly visible on the wall. The underglow (R3/R3+) is subtle, because its source is a 1.0 mm strip and the dimmed lamp already lights the wall below the device. A stronger underglow means a brighter or deeper guide. UX should set the level.

## Round-2 renders

In `mechanical/renders/futuristic/round2/`, captioned "Render from CAD … Not a photo or a prototype":
- `C_*`, `R1_*`, `R2W_*`, `R3_*`: `front34_lit`, `front34_dark`, `side`, `wall_MI_dark`.
- Extra frames: `R1_asleep_awake` (front34 dark + lit, side by side), `R2W_wall_MI_side45`, `R2G_wall_MI_side45`, `R2G_wall_MI_dark`, `C_wall_MI_side45`, `R3_wall_MI_evening_glow`, `R3_wall_MI_evening_glow_close`.
- Combinations: `R1P_front34_lit`, `R1P_wall_MI_evening_halo_close`, `R2P_front34_lit`, `R2P_wall_MI_evening_halo_close`, `R3P_front34_lit`, `R3P_wall_MI_evening_glow_close`.
- `contact_sheet.png`: rows C / R1 / R2 / R3 with the 4 views, the extra frame and the combinations, plus a row with R2 grey, R3 underglow at 1.5 m and round 1's D2 halo close-up.
- Screen art is UX mock art (`screen-home-mi-f.png` shows "Not calling"; no "heating running" mock exists).
- Drawings: `out/P40_R1/`, `out/P40_R3/` (incl. `P40_R3_r3_corners.svg`, plan slices of the corners with board, plate, screw heads and absorber) and `out/P40_R3_CB/`.

## Round-2 physical verification still needed (none done)

1. R1: bond coupon (PC sheet on the printed frame, OCA to glass) and touch through the sheet (with hw-electronics/firmware); AR film sample.
2. R3: fillet bed-edge coupon (R1.2 vs 0.6 × 45 + radius) and a guide/diffuser coupon with a bench LED (needs approval; not the product electronics).
3. R2: AMS colour-swap line at z 25.4, light-colour layer-line visibility.
4. Combinations: band coupon as D4; any wall-light option needs electronics, thermal (sensor self-heating) and UX brightness review before hardware.

---

# Round 2, review fixes (UX #4 7682576491, `docs/ux-id-futuristic.md` v1.3 §10 @ 1dc70cd)

CAD 07988d8 (FreeCAD 1.0.2 AppImage, builder.mi): `P40_R3`, `P40_R3_CB` rebuilt. Render code 23d6575 (Blender 4.2.23 Cycles); captions and contact sheet at f1fc35b (render.py unchanged since 23d6575). Only the frames listed below were re-rendered; the other round-2 frames are unchanged (CAD 0d92ca4, render code 6d04d28). Round 1 is unchanged.

## ABS-P pocket corner (R3), fixed

- New parameter `r3_abs_corner_r` = 1.0 (base.csv). In R3 the plate pocket's outer-bottom corner (41.0, −51.0) is rounded R1. The modelled absorber gets the same corner, so the die-cut needs an R1 corner too (flag to hw-electronics; a normal die-cut radius) [E].
- Check (CAD, pocket solid vs the R11.5 plate outline): **1.000 ≥ 1.0, pass** [CAD-check]. The old square-corner value 0.988 stays in the report as info.
  - The minimum is now set by the straight bottom edge (pocket y −51.0, plate edge −52.0), as on C. Once the corner is rounded it is no longer the closest point; a larger radius would not raise the 1.0 [calculated].
- The R1 corner is at x 40–41, y −51…−50, outside the required coverage rectangle (x 25.75–36.25, y −50.5…−39.7). Coverage is unchanged [calculated].
- P40_R3 now passes with no FAIL except the existing "UX face target 85–100" (face 109, as on C). P40_R3_CB still shows Body ∩ MainBoard 52.72 mm³: this is the Q-FX8 evidence and is check-only [CAD-check].

## Light frames (F1, F2)

- **F1:** every amber frame now shows UX's `screen-home-mi-f-calling.svg` (heat, set 70, room 68 °F, "● Calling for heat").
  - It was rasterised at 480 × 480 (Segoe UI, as authored) to `renders/input/screen-home-mi-f-calling.png`.
  - The light colour is amber #FF8A2A (§9.1) for the halo, the underglow and the guide face. Before this it was 2700 K.
- **F2:** lights are rendered to wall luminance, not emitter power.
  - **Scale:** the evening scene is lit by the full lamp (round 2 dimmed it to ¼). The reference wall point (16 cm right of the device) at the render brief's evening level is defined as 13 cd/m², so 1 cd/m² = that linear value / 13.
  - **Target:** the light's own contribution to the wall, 10 mm from the lit edge. For the halo that point is above the top edge; for the underglow it is below the guide, at its centre.
  - **Calibration:** the scene is rendered with the light off, then at a test power, and the result is scaled. The achieved values are re-measured and logged in `work_r2/<job>.json` [calculated from the render calibration].
  - **Levels:** running about **8 cd/m²**; one **"maximum"** frame per light at **20 cd/m²**. The screen white is set to 80 cd/m² in these frames (assumption: an awake, ALS-scaled indoor level), so both levels are ≤ 0.25 × screen white.
    - Flag for UX: at the 15 cd/m² night screen level, the 0.25 × cap would limit the light to 3.75 cd/m².
  - **No boost:** the underglow is held to the same numbers as the halo. The guide face is rendered at 3 × the wall target (render choice; the guide output depends on electronics).
  - **Proxy emitters:** they are hidden from the camera. Only their light on the wall shows, plus the CAD guide face for the underglow.
  - **Halo vs underglow at 8 cd/m²:** the halo outlines the whole square. The underglow is a faint strip under the chin. That is the honest result, not something to fix in the render.
- **Achieved levels** (re-measured, cd/m² added by the light; "lamp" = lamp-only wall level at that point) [calculated from the render calibration]:

  | Frame | Running | Maximum | Lamp |
  |---|---|---|---|
  | R1+ halo | 8.00 | 19.83 | 0.30 |
  | R2+ halo | 8.20 | 19.32 | 0.60 |
  | R3+ halo (R3H) | 8.04 | 19.81 | 0.45 |
  | R3 underglow | 8.37 | 20.50 | 17.3 |
  | R3+ underglow | 8.40 | 20.62 | 17.8 |

  The underglow maxima are about 3 % over 20. That is calibration noise against the bright lamp-lit wall below the device (one-shot linear scaling), not a boost; it is within render noise and does not change the read.
- **Lamp shadow:** the wall above the device gets about 0.45 cd/m² from the lamp, because the device shadows it. The wall below gets about 17.8 cd/m². So the same 8 cd/m² reads much stronger as a halo above the device than as an underglow below it. This comes from the scene (one low table lamp) [calculated from the render calibration].

## Captions (F3, F4)

- `R1_asleep_awake`: "Asleep: panel edge visible through a clear window. A dead-front treatment would hide it; not yet designed." The caption also says this is exploration only. For production, the back mask would be printed in the panel's off dark grey (preferred), or a ≤ 10 % neutral tint would be added if electronics budgets the backlight (Q-FX10).
- `R2W_wall_MI_side45`: "Reflection at 45 deg, render". The washed-out screen is the cover reflecting the lit wall, not a legibility result.

## R3+ halo (R3H, UX's first pick)

- Geometry: P40_R3 (R14, R1.2 fillet). Body black front and rear, with the non-metal pearl band at z 12–26. **No underglow guide** is shown.
- The halo proxy follows the soft outline: 4 straight strips (face − 2 × R14 = 81 long) plus one strip per corner on the arc midpoint, aimed along the diagonal. Their power is scaled to length so the radiance is even.
- It needs the same parts as the other halos: an LED ring and a rear guide with ≤ 1.0 inset (neither exists). R14 still needs the board's top corners at R11.3 (Q-FX9); otherwise build it as R3-lite at R5.

## Re-rendered frames

`R1P_wall_MI_evening_halo_close`, `R1P_wall_MI_evening_halo_max_close`, `R2P_wall_MI_evening_halo_close`, `R2P_wall_MI_evening_halo_max_close`, `R3_wall_MI_evening_glow`, `R3_wall_MI_evening_glow_close`, `R3_wall_MI_evening_glow_max_close`, `R3P_wall_MI_evening_glow_close`, `R3P_wall_MI_evening_glow_max_close`, `R3H_front34_lit`, `R3H_wall_MI_evening_halo`, `R3H_wall_MI_evening_halo_close`, `R3H_wall_MI_evening_halo_max_close`.

These were re-rendered only for the new captions: `R1_front34_lit`, `R1_front34_dark` (→ `R1_asleep_awake`), and `R2W_wall_MI_side45`.

`contact_sheet.png` was rebuilt with a new row: R3+ halo (lit, 8 cd/m² close, maximum, 1.5 m) and the maximum frames for R1+, R2+ and R3+. R3's underglow maximum is in the last row.

## UX rulings carried (§10)

- K4 now reads "1.2 setback, chamfer or fillet". R3's fillet meets it with a 0.774 margin.
- A coupon decides between the fillet and a 0.6 × 45 lead-in. If a lead-in is added, the margin at x 22–40 must be recomputed.
- The 1.0 × 3.0 underglow guide is accepted.
- Halo and underglow are never fitted to the same unit.
- UX's first-print suggestion: C geometry plus the titanium band.
- Open: Q-FX9 (board corners R11.3, hw-electronics), Q-FX10 (tint vs matched mask, hw-electronics), Q-FX11 (call-band wording, UX).
- Prototype questions: band reading in real light, halo visibility at about 8 cd/m² at 1.5 m, R1 panel edge when asleep, fillet print.