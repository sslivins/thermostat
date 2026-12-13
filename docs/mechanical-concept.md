# Mechanical concept: enclosure and mounting (Gate 2a, v2.2)

Owner: hw-mechanical. Task: [#4](https://github.com/sslivins/thermostat/issues/4).
Baseline docs: `requirements.md` and `architecture.md` (§Enclosure, §MCU
display and sensing), `ux-direction.md` v10.9 and `power-architecture.md`
v7.6, all at `0befcca`. The CAD skeleton and how to regenerate it are in
[`../mechanical/README.md`](../mechanical/README.md).

**Changes in v2.2 (review of 804ad94, #8 7679435649: F10 only)** (§14.17.7.3)

- **F10 sign convention fixed.** Every F10 term is a positive distance read in its own gauge frame, and the worked nominal gives **7.899** in the table and in §14.17.7.3:
  - M_b (body face down): h(boss-tip plane) − h(window inner face) = 10.20 − 1.48 = **8.72**;
  - M_a (board on the restraint fixture): distance from the boss-tip (pillar-tip) plane to the A121 top = **0.821**;
  - d1 = M_b − M_a = 8.72 − 0.821 = **7.899**.
  - v2.1's table read "M_b = tip plane − inner face" without a frame; taken in product z (19.20 − 27.92) that gives −8.72 and a negative gap.
- **M_a fixture reproduces the installed restraint** (F2): the board's front face seats on 4 lapped pillar tips at (±44.3, +36 / −35), held by **3× M2.5** at (+44.3, +36), (+44.3, −35) and (−44.3, −35), a **Ø2.4 plastic-equivalent locating pin** through the top-left NPTH at (−44.3, +36), and a **hook over the left board edge at y +30 … +42** matching the snap. The v2.1 "4 M2 screws" is withdrawn.
- No geometry change, so no CAD regeneration; the `48a15ee` outputs and renders stand.

**Changes in v2.1 (review RETURN of bff6a50, #8 7679083692; electronics' A121 datum #8 7679169822; lead ruling Q-R14; UX sheet RETURN #8 7679078005)** (§14.17.7)

- **A121 package axes fixed:** 5.20 along board x, 5.50 along board y (body x +28.40 … +33.60, y −42.35 … −47.85; 180° in-plane, ball A1 at (+33.25, −47.35), which matters for the assembly drawing only). The beam zone was already correct. The E-plane axis is still **[verify]** with Acconeer, or by P-RAD1/P-RAD2.
- **ABS-P:**
  - the pocket is now **1.9 ± 0.1 [E]**, so 1.80–2.00 against the ruled 1.76–2.0. Floor 1.0–1.2; the 1.76 max stack is 0.04 below the face at the shallowest pocket;
  - **the notch is removed.** The pocket is a rectangle x 22.5 … 41.0, y −51.0 … −38.5 with a Ø10 head land round the right anchor;
  - **the anchors move from x ±38 to ±41.5** (y −37 unchanged) so that the land clears the required rectangle. **Contract F5 must follow; flagged to the lead and electronics;**
  - coverage is checked by **solid intersection**: the absorber, shrunk 0.2 for die-cut and placement [E], covers x +25.75 … +36.25, y −39.70 … −50.50 **fully** [CAD-check]. The largest uniform growth that is still fully covered is 2.8 (required 2.5). **No coverage exception** (Q-R14).
- **F10 / d1:** the chain is the boss-tip seating plane (which is the board front face) to the window inner face, minus the A121 height, minus local bow. There is no board-thickness term and no window-thickness term.
  - Nominal **7.899** at the 0.821 typ height (contract 7.90). The worst case **7.341 … 8.429** is checked strictly against **7.34 … 8.43**, unrounded and with no slack.
  - Measured with **accessible datums and no board fitted**: M_b on the body plus M_a on the board, with a guard band U = 0.03 [E]. The guard-banded acceptance is 7.37 … 8.40.
  - 7.84 / 7.885 / 7.90 are reconciled in §14.17.7.
- **Variant D section:** labelled "RENDER-ONLY, NON-W1F (0.38 wall, z 27.92 … 28.30)", with no radome dims. Every D W1F/d1 rule is info only. **The W1F pass claim covers A, B and C only.**
- **CAD regenerated** at `48a15ee` (P40, P40_B, P40_C, P40_D):
  - no interference;
  - only the known UX face rule fails;
  - the C face mesh is byte-identical to `cbfb4b8`.
- **Renders:** `C_side` (29.4 deep, no PIR dome), `C_wall_SP` and `C_wall_SP_evening` re-rendered. `contact_sheet.png` is **C tiles only**. The v1.9 sheet is kept as `contact_sheet_v1.9.png` for history.

**Changes in v2.0 (CR-3, #8: radar only, the PIR removed; contract v0.9-draft at hw/cr3-radar @ 733e0c9)**

- **PIR removed entirely.** The EKMB1207112, its option S spacer, the Ø15.6 countersink, the `pir_*` parameters and `section_CC_PIR` are gone. §14.16.1 is superseded (kept for history).
- **Acconeer A121 radar** on the freed B17 chin tab at **(+31, −45.1)**, rotated so the 53° E-plane is vertical (contract v0.9 B17). It sits behind a **W1F flush radome**: the chin wall is padded inward locally to **1.48 mm** (outer face flush at z 29.4, inner face z 27.92). **d1 = 7.885 mm nominal** [CAD-check]; **worst case 7.341–8.429** against the contract's 7.34–8.43 [calculated] (§14.17.1).
- **Half-power aperture** at the window inner face is **15.55 × 13.36 mm** [CAD-check] (contract ≥ 15.5 × 13.3). Margins: 0.52 to the chin floor and 0.58 to the panel pocket.
- **Ø18 keep-out** (x 22–40, y −54.1 to −36.1): no marking, texture, hole or light pipe. The nearest opening is 17.7 mm from the axis; the display-window edge (C chamfer included) is 0.41 outside it [CAD-check / calculated].
- **ABS-P** (MISC31, Laird Eccosorb JCS-Next 1.5 mm -SA, hold H-CR3-ABS): an L-shaped **1.6 mm pocket in the wall plate face** behind the radar tab, floor 1.4 (§14.17.3).
- **Variant C bottom bevel restored to 1.2** (Q-ID-R1). The beam edge at the outer face is **0.78 above the bevel line** (0.51 at worst-case d1) [calculated].
- **Q-ID-R2 (UX):** yes, the radome's outer face is the print-bed surface (body prints face-down). Use a **smooth plate**, with a variable-layer stack that lands the window inner face on a layer boundary (§14.17.4).
- **CAD regenerated** for P40, P40_B, P40_C and P40_D on builder.mi (FreeCAD 1.0.2). Every radar rule passes, with no interference; the only failing rule is the known UX face target. **4 renders redone** (C chin, C front 3/4 lit and dark, C wall MI) plus the contact sheet; the other 10 tiles are labelled v1.9 (PIR era) (§14.17.6).
**Changes in v1.9 (ID mockup renders; PIR option S; F6 ±31)**

- **PIR option S** (lead ruling #3 7659249556): EKMB1207112 on a **1.25 ± 0.05 mm spacer**; flat chin at z 29.4 with a **Ø15.6 × 45° countersink**. Lens tip **1.95 proud nominal** [calculated, CAD-check]. My boss-tip-to-face tolerance is **±0.40 [E]** (inside the ±0.50 allowance), so the **worst case is 1.30–2.70 proud** against the 1.0–3.0 limit (§14.16.1).
- **F6 ±31:** PIR (+31, −46.05), ALS (−31, −46.05), SW1 pinhole x −32. B17/B18 updated (§9); F10 test is now "lens tip 1.0–3.0 mm proud of the local face" (§12).
- **F3 answered** (§14.16.2): variant C's 1.2 mm front bevel fits the O31 walls on the top and sides. At the **bottom edge** it must drop to **0.3 mm**, or it breaks into the PIR countersink. The rear reveal is **0.2 mm**, not 0.5 (O31 wall 2.0). The inside corners are **R0.5**, not R1.8, because the contract board has square corners.
- **CAD regenerated** for P40, P40_B, P40_C and P40_D on builder.mi (FreeCAD 1.0.2). Every rule passes except the known UX face target, with no interference (§14.16.3). P40_B/C/D are **ID variants for renders**. P40 stays the engineering baseline.
- **14 renders plus a contact sheet** in `mechanical/renders/`, made with Blender 4.2.23 LTS Cycles headless in Docker (§14.16.4). These are **renders, not photos or prototypes**. UX reviews them before they go to Stefan.
**Changes in v1.8 (lead rulings on #4: route 2 accepted, O31 accepted with conditions, O30 is hold H-CAN; P40 regenerated)**

- **Route 2 accepted** for the live-install prototype only: option D can + printed Bambu PC FR, annealed. Production stays EXL9330S moulded with fallback C (§14.13).
- **P40 regenerated** with `optd_enable` = 1 on builder.mi (FreeCAD 1.0.2 headless, `source_rev` `319d520`). **CAD check passes**:
  - no interference;
  - the detector control fires;
  - every can and O31 wall rule passes;
  - STEP round trip 9/9 solids;
  - both X1C meshes are solid, manifold, free of self-intersections and fit the 256 mm bed.
  - The one failing rule is the known UX face target (109 > 100), which is informational and ruled.
  - §14.15.3 clearances are now [CAD-check] (§14.15.8).
- **O31 conditions met in CAD:**
  - walls within 15 mm of the can are ≥ 2.0 mm (top wall 2.2, plate floor 2.0, new front pad 2.0);
  - **the minimum is the 1.2 mm bezel strip on the cover glass. It is geometry-limited**: raising it to 2.0 mm means front_t 2.0 everywhere and +0.8 mm of depth, which is a UX decision;
  - TH4 is a **gate** before any live install, and Stefan approves each install;
  - the disclosure "prototype, not flame-rated" is in §14.15.5, the prototype label and `mechanical/README.md`.
- **O30 → hold H-CAN** (Gate 2b, electronics, after O18). R_board ≤ 60 K/W becomes a contract requirement under H-CAN. Board left as is.
- **X1C-ready meshes** committed: `P40_face_body_X1C.stl/.3mf` (face-down) and `P40_back_plate_X1C.stl/.3mf` (wall side down). §14.15.6 orientation corrected: the plate prints wall side down.
- **Bambu PC FR colour stock** (US store, read 12 Dec): Black 63100 in stock; **White 63101 and Gray 63102 out of stock**. A light colour isn't available today, so **UX rules on colour** (§14.15.7).
- **Low-disk FreeCAD run** (`FC_MOUNT`, `docker/Dockerfile.runtime`): the same SHA-256-verified AppImage, loop-mounted read-only, in a 0.2 GB runtime image. Builder.mi didn't have room for the 4.5 GB image build.

**Changes in v1.7 (live-install prototype on Stefan's Bambu Lab X1 Carbon; CAD source updated, regeneration blocked)**

- **Input:** Stefan's decision on #4 (12 Dec 09:55 PT). Prototypes are printed on his own X1 Carbon (X1C), with no ULTEM. Bench, form-fit and UX prototypes on a bench supply may be any FDM material (ASA or PETG). This addendum covers only the **live-install** prototype: real HVAC, the R_S single-fault case. New **§14.15**.
- **Route 1, a printed FR body alone:** **fails** on paper.
  - No FR filament the X1C can print reaches HDT (0.45 MPa) ≥ 138 °C, or has V-0 evidence at ≤ 2.2 mm.
  - Bambu PC FR: HDT 113 °C on printed, annealed specimens; V-0 test report at 3.3 mm [cited].
  - 3DXTech Firewire FR PC-ABS: HDT 125 °C; V-0 at 1.5 mm for the base resin only [cited].
  - Against the worst PL1 of 117.6 °C, both miss the plastic limits (98 / 110 °C) [E]. Firewire with fallback C plus an R_S move of −0.8 mm reaches 104.7 °C against a 105 °C margin line, i.e. 0.3 K of margin. That is not robust, and the R_S move is a board change.
- **Route 2 (recommended): option D can + printed Bambu PC FR body, annealed.**
  - The can is the 0.4 mm steel fence + lid around R_S + TCO1, **soldered on a continuous ring to a ground pour**.
  - With a bright can interior and board coupling R_board ≤ 60 K/W, PL1 ≤ 86 °C and PL4 ≤ 81 °C [E]. That leaves ≥ 7 K under the PC FR margin line of 93 °C.
  - A free-standing can (no solder-ring heat sinking) gives PL1 105 °C, which **fails**.
  - Board changes are **flagged to the lead, not made** (§14.15.4).
- **Costs [E]:**
  - Route 2: ≈ $100–400 for two live-install sets, including filament, a custom can and an annealing oven if needed.
  - Route A (moulded EXL9330S): ≈ $10k–21k.
- **Printed V-0 evidence gap:** the gap at the 1.2–2.2 mm walls needs the lead's acceptance. Mitigation: the can encloses the only credible fault-ignition source (§14.15.5).
- **X1C printability (§14.15.6):**
  - Stock hardened 0.4 mm nozzle.
  - Chamber pre-warmed with the door closed (passive, ≈ 45–60 °C).
  - Glue on textured PEI, and a brim.
  - **Mandatory anneal** on a fixture: the HDT data are for annealed specimens.
  - XY scale compensation, plus a PC FR fit coupon. PETG/ASA fit results don't transfer.
- **CAD source (`fc69c18`):**
  - `build.py` now models the sleeved R_S/TCO1 group, the option D can, and the plate pocket (extended to y +31.6 … +50.4 when the can is fitted). It also adds can-clearance rules, a section B-B drawing, and a new parametric smoke test on `front_t`. The old test bumped the face, which is now fixed for P40.
  - `candidates.csv` sets `optd_enable` = 1 for P40.
  - It passes `py_compile` on builder.mi.
  - **It has not been run in FreeCAD:** the builder.mi root disk is 98 % full (2.0 GB free), and the image build needs ≈ 4.5 GB or more. `mechanical/out/` is still from `4b6ab0c` (§14.15.8).
- **`base.csv`:** `x1c_*` rows for the live-install material and process limits, and `optd_rboard_max`.

**Changes in v1.6 (documentation and parameters; CAD not regenerated)**

- **Input:** the lead's request for one more option (D) and costs, using electronics' round 7 (`hw/g2a-parts` @ `9ea32a5`). The worst in-scope row is T2 + half-wave: T_S 207.7 °C, PL1 117.6 °C.
- **Option D (new §14.14):** a 0.4 mm tin-plated steel fence + lid can around R_S + TCO1, soldered to a ground ring, with a printed body. [E]:
  - can surface 78–89 °C and PL1 64–70 °C when well heat-sunk;
  - 126 / 91 °C on tabs only;
  - with no credit for the can, PL1 is 137 °C, **worse than today**.
- **D needs:** electronics re-layout, a round-7 re-run, and P-RS with the can.
- **Printable materials checked:** Formlabs FR (UL 94 V-0 at 3 mm as printed, Blue Card; HDT 111), 3DXTech Firewire FR PC-ABS (V-0 at 1.5 mm, base resin only; HDT 125), Polymaker PolyMax PC-FR (third-party IEC V-0; HDT 110) and Stratasys ULTEM 9085 (FAR 25.853 at 1.1 mm printed; HDT 178).
- **New option E:** ULTEM 9085 printed, with no can and no board change.
- **Rough costs (USD, estimates):**
  - A (EXL9330S rapid tool): ≈ $10k–21k for 2–10 sets.
  - C: A + ≈ $50–200.
  - D: ≈ $200–700 for 2 sets.
  - E: ≈ $300–800 for 2 sets.
- **`base.csv`:** `optd_*` rows (inactive).
- **`mechanical/out/` is still from `4b6ab0c`.**

**Changes in v1.5 (documentation and parameters; CAD not regenerated)**

- **Input:** the lead's Q-R7-1 ruling on #3 (7644897384), which supersedes the v1.4 material numbers. The requirement is FR-PC, UL 94 V-0 at ≤ 1.0 mm, RTI ≥ 120 °C and **HDT at 0.45 MPa ≥ 138 °C**. Peak plastic limit = HDT − 15 K, with ≥ 5 K margin on every in-scope row. P-RS (g) > 118 °C at PL1 blocks release.
- **Grade found (new §14.13):** **SABIC LEXAN™ Copolymer EXL9330S** (PC-siloxane, FR).
  - UL Yellow Card (retrieved): V-0 at 0.8 mm for **colour "ALL"**; RTI elec 125, mech w/o impact 125, mech w/ impact 110.
  - SABIC data: HDT at 0.45 MPa = 139 °C (ISO 75/Be and ASTM D648).
  - Colour: a light grey or white from SABIC's colour range, covered by the "ALL" listing. **The colour code is not yet quoted** (SABIC: "limited colors").
  - Covestro Makrolon FR6002 is 1 K short (HDT 137) and is the runner-up. About 70 FR grades were screened (55 SABIC, 13 Covestro); no other grade passes.
- **Process:** injection-moulding resin only. Powered prototypes (P-RS bodies) are rapid-tool moulded in EXL9330S; printed parts stay unpowered.
- **Fallback (C) designed (§14.13):** recess 1.0 mm, shield 0.3 mm, and R_S group −0.5 mm in y. That gives an air gap of 5.0 mm and a PL1 ratio of **0.379** (0.373–0.391 over h_out 8–15) [E]. It needs electronics to move R_S and C_bulk. Contingency only.
- **§1, §10, §10.1, §13 O28** updated. **`base.csv`:** material-requirement rows and fallback-C rows (inactive).
- **`mechanical/out/` is still from `4b6ab0c`.**

**Changes in v1.4 (documentation and parameters; CAD not regenerated)**

- **Inputs:**
  - hw-electronics `hw/g2a-parts` @ `f4cbd2a`: contract v0.8b-draft, `hardware/power/round4.out.md` §2–§2b (TCO1 window) and parts-selection §20.8 Q4.
  - The lead's ruling on #3 (7642678566, item 4: O28).
- **O28 (new §14.12):** plastic temperature bound at TP-PL1–4 with free-running R_S (T_S up to 145 °C [E]) using the round4 TCO1 window.
  - Conservative bound (no air credit) and a 1-D air-gap estimate, with and without a shield.
  - **Material requirement:** the body and plate of any powered unit (P-RS bench bodies included) use a named **flame-retardant PC grade**: UL 94 V-0 at ≤ 1.0 mm, RTI (elec. and mech. w/o impact) ≥ 120 °C, HDT at 0.45 MPa ≥ 130 °C, each confirmed on the maker's TDS and UL Yellow Card for the exact grade and colour. PETG and ASA are excluded from powered units.
  - **Local shield:** 0.5 mm bright aluminium, flush in the top-wall inner face over R_S + TCO1.
  - Acceptance limits for P-RS (f).
- **Contract v0.8b check (§14.12):** v1.3 recorded correctly. New electronics placements checked; one flag (crowbar group under the TFT FFC tail, O29) and two tight margins noted.
- **§10** materials updated; **§13** O28, O29 added; O24 and O27 closed.
- **`base.csv`:** `rs_shield_*` rows.
- **`mechanical/out/` is still from `4b6ab0c`.**

**Changes in v1.3 (documentation and parameters; CAD not regenerated)**

- **Inputs:**
  - hw-electronics' answers on `hw/g2a-parts` @ `2530fa1`: contract v0.8a-draft, plus #3 7640296692 and 7641650585.
  - The lead's rulings on #4 (7639756871).
- **F11 (R_S + TCO1):** the combined envelope doesn't fit where electronics put it. **Fix proposed (§14.11):**
  - move the group +3.5 mm in x;
  - add a 2.0 mm plate pocket under R_S.
- **F6:** BT1 now sits at z 5.1 … 17.6, taking the contract's flat-on-board value.
- **B17 at P40:** PIR tab depth given (Q-M7, mechanical part).
- **New §14.11:**
  - the TCO1 envelope check;
  - the nearest-plastic points for P-RS (f) and ρ_pl;
  - LMR38020 + L1 under the panel;
  - contract v0.8a vs F1–F13.
- **§13:** O18 and O20 updated; O24–O27 added.
- **`mechanical/out/` is still from `4b6ab0c`.**

**Changes in v1.2 (documentation and parameters; CAD not regenerated)**

- Inputs:
  - The NHD-4.0-480480AF-ASXP-CTP panel choice (P40).
  - The #6 energy-buffer studies.
  - The lead's rulings: #6 7637749006, 7637913802 and 7638060075; #3 7639530099.
  - UX ruling #6 7637981601.
  - hw-electronics' rework on `hw/g2a-parts` @ `0622c46` (parts-selection v0.7 §17, contract v0.6-draft).
- **The baseline is P40 at a 109 mm face.** P35 and P40U are retired: 101 mm doesn't fit the real panel and fails the antenna keep-out (#6 7638060075). They stay in `candidates.csv` until the regeneration removes them.
- **New §9.1:** the P40 freeze set of board-side needs. It supersedes the P40 column of the §9 table.
- **New §14.5–§14.10:**
  - panel drawing and orientation;
  - window centring;
  - antenna and the plastic boss;
  - EDLC, BT1, S31;
  - R_S (AC05-CS) and F1 (Schurter FST);
  - reconciliation with contract v0.6.
- §13: O1/O3/O5/O14 updated; O16–O23 added.
- `mechanical/params`: `base.csv` and `candidates.csv` carry the freeze values. The new rows are consumed by `build.py` changes made at the regeneration (§14.10).
- **`mechanical/out/` is still from `4b6ab0c`. Nothing has been regenerated, printed or measured.**

**Changes in v1.1 (documentation only)**

- Inputs:
  - The lead's rulings on #4 (comment 7629773014).
  - hw-electronics' `docs/interface-contract.md` v0 and
    `docs/parts-selection.md` on `hw/g2a-parts` @ `cd7a6ba`.
  - Stefan's quality rule (via the lead, #3).
- **The CAD is not regenerated.** The panel choice is on hold, so
  `mechanical/out/` is still at source rev `4b6ab0c` and `params/base.csv`
  is unchanged. Where this document now differs from those outputs, it says
  so; the changes go into the next regeneration, after the panel is chosen.
- What changed:
  - §6: recovery button ruled.
  - §3.2: trim plates are out of scope.
  - §7: the switches-on-plate option is withdrawn.
  - §9: rows updated; B17 and B18 added.
  - §10.1: sourcing rule.
  - §12: F9, F10 and RF1 added.
  - §13: open items updated.
  - **New §14:** Q-M1 contact break, Q-M2 PIR window, antenna keepout and the
    reconciliation with interface contract v0.

**Evidence labels used in this document**

- **[cited]**: a published source, with its access date.
- **[calculated]**: arithmetic or nominal CAD on the stated inputs.
- **[est]**: an engineering estimate. It needs a datasheet or a measurement.
- **[CAD-check]**: an automated nominal geometry check in `mechanical/build.py`.
- **[physical]**: to be measured on a printed part. **Nothing in this
  document has been printed, assembled, installed or measured.**

Sizes depend on the panel. Until #3 chooses a module, everything is
parameterised on three candidates:

| ID | Panel | Wi-Fi antenna |
|---|---|---|
| **P35** | 3.5" 480×480, active area ≈ 63 mm | ESP32 module PCB antenna in an 11 mm top band |
| **P40** | 4.0" 480×480, active area ≈ 72 mm | Same as P35 |
| **P40U** | 4.0" 480×480 | Module with u.FL and a flex antenna on the inner left side wall; the top band is 3 mm (FPC fold only) |

The panel outline (active area + 4.5 mm border) and the 5.5 mm thickness are
**[est]**. Replace them with the chosen module's drawing.

---

## 1. Summary

| Item | Concept |
|---|---|
| Form | Flat square body. Bezel around the touch panel; a chin below it holds the sensor chamber. No dial, no ring, not a Nest look-alike (UX §2) |
| Mounting | A hidden **wall plate** inside the body skirt. It screws to a US single-gang box (2 × 6-32 in levelling slots) **or** to drywall anchors (2–3 × #6/#8) |
| Wiring | Wires pass through a 36 × 18 mm opening in the plate into **7 push-in terminals** (R, C, W1, Y1, G, S1, S2) on a **terminal board** fixed to the plate. The terminals face down toward the opening, so wiring needs no tools apart from stripping |
| Body | Holds the main board, panel and cover. It **pushes straight on** to the plate; two side snap latches hold it, plus an optional underside security screw. The electrical connection is **pogo pins** on the main board landing on pads on the terminal board |
| Body off | Terminals, labels and fixings are fully exposed. The board is unpowered |
| Sensor | On a narrow **tab** of the main board inside a separate chin chamber. Room air enters from underside slots and leaves through front chin slots. A baffle separates the chamber from the main cavity, which vents through its own side intakes and top exhaust |
| Size [calculated] | Face **100 mm** (P35), **109 mm** (P40), **101 mm** (P40U). Depth **29.4 mm** for all three. The Nest 3rd gen is 30.8 mm deep [cited] |
| Prototype process | FDM PETG or ASA in a light colour for **unpowered** form and fit. MJF PA12 or SLA for latch evaluation. Powered units: FR-PC per §14.13 (v1.5: SABIC LEXAN EXL9330S, injection moulded; rapid tooling for prototypes). **v1.7 (Stefan): prototypes print on his Bambu Lab X1C. Bench/form-fit/UX: ASA or PETG. Live-install: Bambu PC FR (annealed) + option D can, proposed in §14.15; EXL9330S stays the production route** |

**v1.2: superseded.** The panel is the NHD 4.0" (P40) and the face is
109 mm (lead rulings, #6). The next paragraph is kept as the v1.0 record.

**Recommendation (v1.0):** **P35** is the only candidate that meets the UX face
target (85–100 mm). A 4" panel only gets close with an external antenna
(P40U, 101 mm). The UX lower bound of 85 mm is not reachable with a hidden
plate on a single-gang box (§3.3).

---

## 2. Sites and wiring (inputs)

- **Mercer Island first**, replacing a Nest in a hallway. **Sun Peaks
  later**, 5 zones, at the existing locations (UX §1).
- **Terminals:** R, C, W1, Y1, G, plus two v2 spares S1 and S2
  (power-architecture §8). 24 VAC Class 2 only; **no line voltage**
  anywhere in the enclosure.
- **Mounting height** is inherited from the old thermostat, about
  1.3–1.5 m (UX §1, unconfirmed).
- **Unknown, and needed before Gate 2b:** the Mercer Island Nest model, and
  whether a trim plate is fitted. Also whether the wall has a single-gang box,
  a low-voltage ring or bare drywall at each site (§3.4 F2/F3).

---

## 3. Mounting and the Nest footprint

### 3.1 Wall plate

All positions use origin = the plate centre = the box centre, +y up, viewed
from the room.

| Feature | Value | Basis |
|---|---|---|
| Plate | Square, body inner − 0.6 mm (P35: **95.0**); 3.0 mm thick | [calculated] |
| Box screws | 2 × slots at (0, ±41.65); clearance Ø4.0; horizontal slot length 4 mm (≈ ±2.7° levelling) | 83.3 mm pitch [convention, §3.2] |
| Drywall anchors | 2 × Ø4.5 at (±41.5, −37) (v2.1; was (±38, −25) in v1.0, (±38, −37) from v1.2). The top box slot takes a third anchor screw where needed | [design] |
| Wire opening | 36 × 18 mm, centred at (0, −10). Covers a box knockout or a drilled cable hole | [design] |
| Screw heads | Pan head, ≤ 3 mm high, ≤ 9 mm keepout | [est] Verify against the chosen screws |
| Hole edge margin | 3.85 mm (P35), 8.35 mm (P40), 4.35 mm (P40U); minimum 2.5 mm | [CAD-check] |
| Level | Plate edges are the level reference. A bubble-level ledge is optional in Gate 2b | |

The plate is **hidden** by the body skirt. This keeps the face flat and square
as UX asks, but it means the face can't be smaller than the plate plus walls
(§3.3).

### 3.2 Nest footprint (sources)

Source: Google Nest Help, "Nest thermostat specifications" (compare table),
<https://support.google.com/googlenest/answer/9230098>, accessed 2026-12-11.
Every row below is **[cited]** from that page unless it is marked otherwise.

| Model | Display / body | Base | Depth | Trim plate | Covered by P35 / P40 / P40U? [CAD-check] |
|---|---|---|---|---|---|
| Nest Learning Thermostat 3rd gen | Ø 84 mm | Listed as "3.3 in (7.6 cm)". **The two figures disagree** (3.3 in = 83.8 mm); treat as ≤ Ø 84 | 30.8 mm | 150.4 × 110.4 mm | Body yes (margin 8 / 12.5 / 8.5 mm). Trim plate **no** |
| Nest Thermostat (2020) | Ø 84 mm | Not listed [unverified] | 27.2 mm | 180 × 112 mm | Body yes. Trim plate **no** |
| Nest Thermostat E | Ø 81 mm | Ø 72 mm | Not used | 150.4 × 110.4 mm; steel plate 100 × 100 × 4 mm | Body yes. Steel plate (if fitted): P35 **no** (0 mm margin), P40 yes (4.5), P40U **no** (0.5) |
| Nest Learning Thermostat 2nd gen | Ø 83 mm | Ø 76.5 mm | Not used | 150 × 112 mm | Body yes. Trim plate **no** |
| Nest Learning Thermostat 4th gen | Ø 98 mm | Not listed | 29 mm | Included; size not listed | **Marginal:** 1.0 / 5.5 / 1.5 mm against the 3 mm required margin. Fails at P35 and P40U |

**Not verified:**

- **Base screw-hole positions:** not published. They sit inside the base
  outline, so covering the base covers them. This is argued, not measured.
- **Single-gang box screw pitch of 83.3 mm (3-9/32 in):** this is industry
  convention, but no primary standard was found in the time available (web
  search was unavailable). It is a parameter (`box_pitch`); **measure it on
  site (F2).**
- **The Nest model fitted at Mercer Island.**

**Consequences**

- Any Nest without a trim plate (marks ≤ Ø 84 mm) is covered by every
  candidate with ≥ 8 mm margin [CAD-check].
- **Ruled out of scope: trim plates** (lead ruling, #4 comment 7629773014).
  The target is the Nest **base and its screw marks**. Trim plates are
  150–180 mm wide, and covering one would need a face of 115 × 155 mm or
  more, so no candidate covers one. If a trim plate was fitted, the wall is
  patched and painted. A printed trim accessory is no longer planned.
- The 4th gen (Ø 98 mm) is covered with full margin only by P40. At P35 it
  stays **marginal** (1.0 mm against a required 3 mm).
- **Site-check list (Stefan):** the Mercer Island Nest model, photographs
  of its base marks and paint line, and the box type and screw pitch at each
  site (F2, F3).

### 3.3 Why the face is at least 98 mm

Three constraints set the face size; the largest wins [calculated, from
`params/base.csv`]:

| Driver | Formula | Value |
|---|---|---|
| Box mounting with a hidden plate | 83.3 + 4.0 (hole) + 2 × 2.5 (edge) + 2 × 0.3 (skirt clearance) + 2 × 2.2 (wall) | **97.3 mm** |
| Nest coverage (Ø 84 + 2 × 3) | | 90 mm |
| Panel + bands (height) | top band + panel + clearances + baffle + chin ≥ 10 mm + walls | P35 99.5 → **100**; P40 108.5 → **109**; P40U 100.5 → **101** |

The UX lower bound of 85 mm needs either a visible plate (a Nest-style
smaller body on a larger plate) or no box mounting. Both change the UX form,
so that decision belongs to UX and Stefan.

### 3.4 Alternatives considered

| Option | Why not chosen |
|---|---|
| Visible plate larger than the body | Two visible outlines; the body reads like a Nest |
| Body screwed straight to the wall, with the terminals in the body | The body has to be on the wall to wire it; it isn't serviceable; wire strain goes onto the main board |
| Body hinged on the plate | The hinge needs depth and a visible gap; weak in FDM |
| Wire-to-board header instead of pogo pins | A header needs an exact z position (typical wipe ±0.3 mm [est]), and the z chain here is ±1.07 mm worst case (§8). It stays the fallback if pogo rating or cost fails |

---

## 4. Wire entry, strain relief and terminals

- **Path:** wires leave the wall through the box or a drilled hole, then pass
  the plate opening (y −19 … −1). They bend 90° upward in the **wire bay**
  (the space in front of the opening, z 3–16) and enter the terminals, whose
  entries face −y at y = +1.
- **Terminals:** 7 push-in positions on a 5 mm pitch **[est]** (part not
  chosen; #3). The row is centred on x = 0, and the release levers face the
  room. The labels R C W1 Y1 G S1 S2 run left to right, printed on the
  terminal board, and the same legend is moulded into the plate.
- **Strain relief:** a terminal holds the conductor but should not carry
  cable loads. In order of preference:
  1. The cable jacket is dressed into the wall, so only the conductors cross
     the opening.
  2. Gate 2b adds a comb of ribs on the plate between the opening and the
     terminals, so each conductor is guided and bent before the terminal.
  3. A cable-tie slot beside the opening for surface-run cable.
- **Wire gauge:** 18–22 AWG solid thermostat cable is typical [est]. Confirm
  against the chosen terminal datasheet (accepted range and strip length).
- **Wire bay keepout:** in this region the main board back side carries flat
  parts only (§9). Excess wire has to fit here. This gets a physical check
  (F6) with real 18 AWG 7-conductor cable.
- **Terminal access with the body off:** every terminal, lever, label and
  fixing is reachable from the front. Nothing has to be removed to rewire.

---

## 5. Body attach, release and assembly

### 5.1 Concept

- **Attach:** align the body over the plate (the skirt-to-plate clearance is
  0.3 mm per side, and it self-centres), then push straight on. Two side snap
  latches engage the plate edges.
- **Electrical contact:** pogo pins on the main board back face land on pads
  on the terminal board front face (§8 explains the tolerance case for
  pogo pins).
- **Locating:** **Recommended for Gate 2b:** two Ø3 locating pins on the
  plate engage sockets in the body. They take the skirt clearance out of the
  pogo landing chain (§8).
- **Release:** pull straight off, at a latch force to be set (F4). An
  optional **security screw** goes in from the underside for rentals or guest
  sites such as Sun Peaks. Release needs no tool unless that screw is fitted.
  **v1.1:** §14.1 proposes a two-stage release instead, so that the contacts
  never break load current. That change needs a hw-ux review.
- **Datum:** the body's z datum is the **plate face**: the latches pull the
  body onto plate shoulders. The skirt's rear edge stays 0.5 mm off the wall
  as a shadow gap, so wall waviness never enters the pogo chain. **The current
  skeleton still runs the skirt to z = 0. That is a Gate 2b change.**

Latch geometry is **not** in the skeleton. FDM snap latches are weak across
layers, so latch evaluation needs MJF PA12 or SLA tough resin (§10).

### 5.2 Assembly sequence (installer)

1. Turn the HVAC system's 24 VAC transformer off at the equipment. Label the
   old wires and remove the old thermostat and base.
2. Pull the wires through the plate opening. Screw the plate to the box (two
   6-32 screws in the slots; level; tighten) or to drywall anchors (2–3).
3. Strip the wires to the terminal's strip length and push them in. Dress
   any excess into the wall.
4. Push the body on until both latches click. Fit the security screw if
   wanted.
5. Restore power. Commissioning follows the UX installer flow.

Factory assembly of the body (Gate 2b detail): fit the panel into the body
pocket (bonded or clipped), place the main board onto the four bosses, and
fit four screws into heat-set inserts (M2.5 per contract v0, §14.4).

---

## 6. Recovery button (ruled)

**Ruling** (lead, #4 comment 7629773014):

- The recovery button is a **Ø2 mm paper-clip pinhole in the body
  underside at x = −32**. It is pressed with the body fitted and powered.
- This replaces "body off" in ux-direction; hw-ux confirms the wording.
- The rule "no path from the button to the drive logic" is unchanged.

Background: UX's "body off" conflicted with "accepted only with 24 VAC
present". With the body off, the contacts are open and the board has no
24 VAC.

**Mechanical design:**

- The pinhole is recessed and has a guide bore (Gate 2b). The bore guides a
  1.0 mm paper clip onto the switch actuator. A finger can't press it, and
  nothing on the face shows it.
- The pinhole leads to a **side-actuated** (right-angle) tact switch at the tip
  of the **button tab** (B3). The actuator faces −y.
- **Change needed from electronics:** interface contract v0 puts SW1 as a
  PTS810 on the **rear face**, "reachable only with body off". That is
  superseded. SW1 must be a **side-actuated** switch at the tab tip, from an
  established maker with a full datasheet (§10.1). Electronics chooses the
  MPN. The travel and actuator height set the pinhole bore depth.
- The tab's front face can carry the ALS (§14.2).

---

## 7. Thermal concept (sensor away from heat)

**Heat sources** [est, power-architecture §9]:

- Baseline 0.5–1.0 W, plus 0.08 W for the drivers.
- Backlight 0.02–0.33 W.
- Switches ≤ 0.27 W (cool + fan) and ≤ 0.17 W (heat + fan).
- R_S ≤ 0.45 W during its window (§2.1).

The worst steady case is about 1.7 W.

**Rough enclosure rise [calculated, order of magnitude only]:**

- Inputs: the front and four sides convect (about 0.022 m² for P35), and the
  back is on the wall. h ≈ 9 W/m²K, natural convection plus radiation, is an
  assumption.
- Result: a mean internal rise of about 4 K at 0.8 W and about 9 K at
  1.7 W.
- The point is that the sensor must not see the cavity air. The value is not
  a prediction. Only TH2 and TH3 give real numbers.

**Concept:**

1. **Sensor on a tab:**
   - The SHT4x-class sensor sits on a 12 mm wide main-board tab that passes
     through a baffle slot into a separate **chin chamber**: 40 mm wide,
     10.5 mm inner height for all candidates [CAD-check].
   - Tab rules for #3: isolation slots both sides of the neck, no copper
     pours across the neck, minimum trace count and width.
2. **Chamber airflow:**
   - Room air enters through **6 underside slots** and passes the sensor.
   - It leaves through **6 front chin slots**. Their look needs UX review.
   - The chamber rear wall is 3.5 mm off the plate, which clears the lower box
     screw head.
3. **Main cavity airflow:**
   - The main cavity has its own **side intakes above the baffle** and **10
     top exhaust slots**. Heat rises away from the sensor like a chimney.
   - No main-cavity vent opens into the chamber.
4. **Heat sources stay high:**
   - No heat source sits below `hot_y_min = sht_y + 25 mm` [est; TH2 sets
     the real figure]. For P35 that is y ≥ −16.6, so the bottom ≈ 19 mm of
     the main board takes only passive, low-power parts.
   - Heat sources include the switches, drivers, buck, R_S, PTC, ESP32 module
     and LED backlight bar.
5. **Panel orientation:** the panel FPC and the **backlight LED bar must sit
   at the top edge**, away from the sensor. This is a panel-selection
   criterion for #3.
6. **Cell:** the 15 F cell (Ø12.5 × 30 [datasheet, via power-architecture
   §15]) sits in a back-side tall zone at the side, away from the switches.
   TH2 checks that it stays ≤ 60 °C.
7. ~~Switches on the terminal board~~: **withdrawn** in v1.1. In
   electronics' contract v0 the plate board is passive and 2-layer, and the
   whole power stage is on the main board. All of it must therefore sit above
   `hot_y_min` (B12).
8. **Sensor distance:** the contract asks for ≥ 15 mm from heat sources.
   This concept keeps **25 mm** [est] until TH2 measures it. That is the
   conservative choice, and the lead decides (O15).

No claim is made about sensor offset, time constant or vent effectiveness.
Those are TH2 and TH3 (bench-plan), measured with the printed enclosure on a
wall section.

---

## 8. Tolerances

**Prototype process assumptions [est]** (to be confirmed with a test coupon,
F1):

- FDM general ±0.2 mm.
- Holes print 0.1–0.3 mm undersize, so the CAD adds +0.2.
- Clearance fit 0.3 mm per side. No press fits.

**Main board thickness:** 1.6 ±0.16 mm (±10 %, typical fab tolerance [est]).

### 8.1 Pogo z chain (datum: plate face, body latched) [calculated from est inputs]

| # | Contributor | ± mm |
|---|---|---|
| 1 | Plate latch shoulder to plate face (FDM) | 0.20 |
| 2 | Body latch catch to boss tip (FDM, two features) | 0.25 |
| 3 | Main board thickness | 0.16 |
| 4 | Pogo body height on the board (part tolerance + solder) | 0.10 |
| 5 | Terminal board standoff (FDM) | 0.20 |
| 6 | Terminal board thickness | 0.16 |
| | **Worst case** | **±1.07** |
| | **RSS** | **±0.45** |

**Need:** pogo pins with **≥ 2.5 mm working stroke**, nominally compressed
to mid-stroke. The nominal gap from the terminal-board front to the
main-board back is 11.5 mm [CAD]. If the bodies with that reach are too long
or too costly, a raised pad block on the terminal board shortens it (#3).

**If the body referenced the wall** rather than the plate, wall flatness
(±0.5 mm [est]) would add to the chain. That's why the datum is the plate
(§5.1).

### 8.2 Pogo x/y landing [calculated from est inputs]

| # | Contributor | ± mm |
|---|---|---|
| 1 | Body skirt to plate clearance | 0.30 |
| 2 | Body skirt size (FDM) | 0.20 |
| 3 | Boss position in the body (FDM) | 0.20 |
| 4 | Board hole float (Ø2.2 on M2) | 0.10 |
| 5 | Pogo placement | 0.10 |
| 6 | Terminal board position on the plate | 0.20 |
| 7 | Pad position | 0.05 |
| | **Worst case** | **±1.15** |
| | **RSS** | **±0.48** |

**Need:** pad Ø ≥ 3.0 mm for a pogo tip of about Ø0.6. With the locating
pins (§5.1), item 1 drops to about ±0.1, the worst case becomes ±0.95, and
pads of Ø2.5 work.

### 8.3 Not yet analysed

- Latch engagement and retention (F4, physical).
- Panel pocket fit (needs the module drawing).
- Warp of a 100 mm FDM face (F1).

---

## 9. Board-side needs (the enclosure side of the interface contract)

These are for the lead to reconcile into `docs/interface-contract.md`, which
hw-electronics owns. P35 values are nominal; P40 and P40U values are in
brackets. Exact values for every parameter are in
`mechanical/out/<cand>/<cand>_report.json`. Coordinates use origin = the plate
centre, +y up, viewed from the room; z is from the wall.

| # | Need | P35 [P40 / P40U] |
|---|---|---|
| B1 | **Main board outline** | Rectangle **94.6 × 82.6** mm, x ±47.3, y −35.3 … +47.3 [103.6 × 91.6, y −39.8 … 51.8 / 95.6 × 83.6, y −35.8 … 47.8]. Corner radii ≤ 1 mm, or ask. Thickness 1.6 |
| B2 | **Sensor tab** | 12 wide, x ±6, from the board bottom edge down to y −45.8 [−50.3 / −46.3]. Sensor centre at (0, **−41.55**) [−46.05 / −42.05]. Isolation slots both sides of the neck, no pours across the neck, minimum traces. The tab passes a 13 × 2.6 mm baffle slot |
| B3 | **Button tab** | 8 wide, centred at x −32, down to y −43.8 [−48.3 / −44.3]. **Ruled (§6):** a side-actuated tact switch, actuator facing −y at the tab tip, aligned with the Ø2 underside pinhole. Not a rear-face PTS810. The tab's front face may carry the ALS (B18) |
| B4 | **Mounting holes** | 4 holes at (±**39.8**, **+31.5**) and (±39.8, **−30.5**) [(±44.3, +36.0 / −35.0) / (±44.3, +40.0 / −31.0)]. **v1.1:** **Ø2.7 for M2.5** (contract v0); the CAD still shows Ø2.2. The positions come from the body bosses, so they are the enclosure's call; the contract's 72 × 72 square is an estimate. Component keepout **Ø8** on both sides (M2.5 head and insert boss). The bosses come from the body front wall, and the board front face rests on the boss tips |
| B5 | **Front side, under the panel** | Panel footprint 72 × 72 [81 × 81] centred at (0, +0.5) [(0, +0.5) / (0, +4.5)]: components **≤ 2.5 mm**. **Contract v0 asks for ≥ 3 mm clearance and 3.1 mm for the C6 module.** Preferred: the C6 module sits outside the panel footprint (it is at the board edge for the antenna in any case), so 2.5 holds. Otherwise `front_comp_h` becomes 3.1 and the depth grows by **0.6 mm** (29.4 → 30.0) [calculated; not regenerated] |
| B6 | **Front side, outside the panel** | ≤ 8 mm (front wall at z 28.2 minus 1 mm clearance). The panel FPC connector goes in the **top band** |
| B7 | **Back side, tall zones** | x **+27 … +47.3** (right) and −47.3 … −27 (left; **none** for P40U), y **−19 … +25**: components **≤ 13.5 mm**. The 15 F cell (Ø12.5 × 30) lies flat here, along y. **v1.1:** if antenna route B (§14.3) is accepted, the left tall zone is removed for every candidate; use the right one |
| B8 | **Back side, over the terminal board** | x ±26, y +1 … +31: **no components** (the terminal tops are 1 mm from the board). Exception: the contact zone |
| B9 | **Contact zone** | Back side, x ±12, y **+22 … +30**: spring pins. **v1.1:** 7 power/signal pins (R C W1 Y1 G S1 S2, one row, ≥ 2.54 pitch, ≥ 1.5 mm extra spacing around R/C per contract v0) **plus 2 body-detect pins** (§14.1). Row length ≈ 25.3 mm [calculated: 8 × 2.54 + 2 × 1.5 + margin] against the 24 mm zone. Widen the zone to x ±14, or use two rows. Free length to the plate-board pads is 11.5 mm nominal. Stroke ≥ 2.5 mm (§8.1) plus the sequencing lead (§14.1). Pads Ø2.5 (contract) require the locating pins (§8.2) |
| B10 | **Back side, wire bay** | x ±18, y −19 … +1: **flat parts only (≤ 1.5 mm)**. Wires bend here |
| B11 | **Back side, elsewhere** | ≤ 13.5 mm, except over the box screw heads at (0, ±41.65), Ø9 keepout: ≤ 10.5 mm. The anchor heads at (±38, −25) need the same Ø9, ≤ 10.5 mm |
| B12 | **Heat sources** | All above **y = −16.55** [−21.05 / −17.05] (`hot_y_min`, [est] until TH2). That covers switches, drivers, buck, R_S, PTC, ESP32 module and LED bar |
| B13 | **Antenna keepout** | **v1.1: contract v0 needs ≥ 15 mm from metal and the panel frame. The current 11 mm top band can't meet that (§14.3).** In the CAD: P35/P40 top-left corner, x −47.8 … −17.8 [−52.3 … −22.3], y +36.8 … +47.8 [+41.3 … +52.3], all z, with the panel frame 0.3 mm away [CAD-check]. P40U: a flex antenna on the inner left wall. Recommended route: §14.3 |
| B14 | **Terminal board** (electronics' plate board; the enclosure needs) | **52 × 30**, x ±26, y +1 … +31, 1.6 thick, on 1.5 mm standoffs on the plate. **Passive, 2-layer** (contract v0). **J1 = WAGO 2601-3107**, 7 × 3.5 mm pitch ≈ 24.5 mm long (fits), row along the **bottom edge**, wire entries facing −y (toward the opening). Terminal top ≤ z 16.6 (≤ 10.5 above the board); **check against the WAGO drawing** [not retrieved]. Pads for the spring pins at y +22 … +30, with the detect pads bridged (§14.1). Two Ø3 holes for the plate locating pins (Gate 2b) |
| B15 | **Panel** | FPC exit and backlight LED bar at the **top** edge. The panel mounts in the body pocket, not on the board. A module drawing (outline, active-area offset, thickness, FPC position and length) is needed to replace the [est] values |
| B16 | **Board stack heights** | The main board back face sits at z **17.6**, set by terminal top 16.6 + 1 mm clearance; the tall zone alone would need 3 + 1 + 13.5 = 17.5. Reducing depth needs lower terminals **and** a lower tall zone (cell lying flat, Ø12.5) |
| B17 | **Radar tab** (v2.0, CR-3; was the PIR tab) | 12 wide, centred at x **+31**, from the board bottom edge down into the chin, outside the sensor chamber. **Acconeer A121** on its **front** face at **(+31, −45.1 ± 0.1)**, E-plane vertical, seated 0.771–0.899 above the board front; tab-back parts ≤ 0.6. Behind the **W1F** flush 1.48 mm chin window, **d1 7.90 (7.34–8.43)**, Ø18 unmarked keep-out (§14.17). ABS-P absorber in the plate behind it. Not a heat source |
| B18 | **ALS** (v2.0) | On the front face of the button tab at **x −31, y −46.05** target (contract v0.9: final −46.05 … −43.0 at layout), behind a Ø3 chin window. SW1 pinhole at x −32. Outside the panel footprint and 62 mm from the radar axis |

**Datum transform to contract v0** (origin = main-board lower-left corner,
viewed from the front), **[calculated]**:

- P35: X = x + 47.3, Y = y + 35.3.
- P40: X = x + 51.8, Y = y + 39.8.
- P40U: X = x + 47.8, Y = y + 35.8.

The tabs extend to negative Y.

### 9.1 P40 freeze set (v1.2): supersedes the P40 column above

Sources:
- the lead's rulings on #6 (7637749006, 7637913802, 7638060075) and #3 (7639530099);
- UX #6 7637981601;
- hw-electronics `0622c46` (parts-selection v0.7 §17.4/§17.13, contract v0.6-draft);
- the Newhaven NHD-4.0-480480AF-ASXP-CTP drawing (rev "-", 09/03/2025, accessed 2026-12-11).

Coordinates are as in §9 (P40 datum transform: X = x + 51.8, Y = y + 39.8). Parameter names are those in `mechanical/params`. **Not in the CAD yet.**

| # | Need | P40 at 109 mm |
|---|---|---|
| F1 | **Outline** | As B1: 103.6 × 91.6, x ±51.8, y −39.8 … +51.8, plus tabs (B2, B3, B17). **EDLC slot** 19.5 wide, **x +28.25 … +47.75, y −31.0 … +15.0** (§14.8) |
| F2 | **Mounting holes** | Fixed (ruled) at **(±44.3, +36.0)** and **(±44.3, −35.0)**, Ø2.7, keep-out Ø8. **Top-left (−44.3, +36): NPTH, no pad, no copper.** It takes a plastic locating pin; the board is held by a plastic snap at the left board edge (§14.7). Lower-right fallback **(+24, −35)** applies only if the Eaton can is longer than 44.0 mm max (O17) |
| F3 | **Front, under the panel** | Panel 77.86 × 81.84 [cited] at **(0, +3.38)** (x ±38.93, y −37.54 … +44.30). Components **≤ 3.85 mm** (was 2.5; §14.6). **J3 (40-pin) centred at ≈ (0, +23 ± 3) [est]**; J4 (6-pin CTP) beside it per the drawing. **No front parts at x ±13, y +42 … +48** (FFC fold) |
| F4 | **Front, outside the panel** | ≤ 8 mm, as B6 |
| F5 | **Back, general** | ≤ 13.5 mm. ≤ 10.5 mm within Ø9 of the box screw heads (0, ±41.65) and of the anchor heads, **now at (±41.5, −37)** (v2.1, was ±38; contract F5 to follow, flagged). Terminal shadow, contact zone and wire bay as B8–B10 |
| F6 | **BT1** | x −50 … −20, y −20 … −7.5, Ø12.5 lying along x, on the back face, **flat on the board, z 5.1 … 17.6 (v1.3, as in the contract)**. 1 mm plate pocket; plate rib at x ≈ −19. **Thermal:** no LMR38020/L1, TPS61094/L2, BQ25173, R_S or S31 within 10 mm, i.e. **none in x −51.8 … −10, y −30 … +2.5** on either face |
| F7 | **EDLC (S5)** | Eaton HV1840-2R7606-R, Ø18 × 42 [cited], can x +29 … +47, **body y −28 … +14** (moved up 2 mm), leads at +y. Lead pads at ≈ y +17 [est]. Can z 3.0 … 21.0, plate pocket 2.0 |
| F8 | **Heat sources** | All at y ≥ −21.05 (sensor 25 mm). **≥ 20 mm from the EDLC body:** at x ≤ +9, or at y ≥ +34. Plus the F6 BT1 zone |
| F9 | **Antenna** | Flex on the left inner wall face, **x ≈ −52.0, y +11 … +40, z 3.2 … 11.5** (height ≤ 8.3 mm). Copper on all layers at **x ≥ −35.4 over y 0 … +45**; to the board top edge if the flex runs to y +46. No metal within 17.5 mm: screws, clips, shields (§14.7) |
| F10 | **S31-WROOM-1U** | Back face, x −20 … +0.5, y +33.8 … +51.8, 3.2 ± 0.15 [cited, preliminary]. **U.FL end toward −x**, U.FL at ≈ (−17.6, +49.3) [est]. 100 mm coax. **Coax store zone: x −35.4 … −21, y +34 … +51.5; back parts there ≤ 5 mm** |
| F11 | **R_S + TCO1 (v1.3)** | Vishay AC05-CS Ø10 × 17 [cited] plus TCO1 (≤ Ø4 × 13), one sleeve. Back face top band, **group moved +3.5 mm in x** (§14.11):<br>• R_S body x +9.5 … +26.5, y +38 … +48, standoff 1.5 (z 6.1 … 16.1); pads ≈ x +5.5 / +30.5 [est].<br>• TCO1 x +10.5 … +25.5, y +34 … +38, z 9.1 … 13.1; pads ≈ x +7.5 / +28.5, y +36.<br>• **Combined envelope x +7.5 … +28.5, y +33.5 … +48.5, z 5.6 … 16.6.**<br>• **Plate pocket 2.0 deep at x +6 … +30, y +37 … +49.**<br>• No rib, boss or snap in x +4.5 … +31.5, y +30.5 … +52.3.<br>• LMR38020 + L1 on the front (agreed, §14.11). |
| F12 | **F1** | Schurter FST 5 × 20 in PCB clips. **Back face, left column x −33.5 … −26.5, y +4 … +30**, ≤ 11.5 mm. Reachable with the body off |
| B17 (P40, v2.0) | **Radar tab** | 12 wide, **x +25 … +37, from the board bottom edge (−39.8) down to y −50.3** (unchanged outline). A121 centre **(+31, −45.1)**, **5.20 along x, 5.50 along y** (v2.1), top at z 20.021 at 0.821 typ. W1F window inner face z 27.92 (pad x 22.5 … 39.5, y −52.3 … −38.2), outer face z 29.4. **d1 7.899 nominal** [CAD-check], worst case **7.341–8.429** strict against 7.34–8.43 [calculated] (§14.17.7). Outside the sensor chamber (x ≤ +21.2) and clear of the lower-right boss (x ≥ +41.8) (§14.17) |
| F13 | **Datum and z stack** | Board back face z 17.6, front z 19.2, panel back z **24.05**, front z 28.2, depth **29.4** (kept; §14.6) |

---

## 10. Cover glass, materials and process

**Cover reflectance ≤ 2 % (UX §2).**

- Uncoated glass reflects about 4 % per surface at normal incidence
  [calculated: Fresnel, ((n − 1)/(n + 1))² with n ≈ 1.5]. One bare front
  surface already fails the target.
- The stack therefore needs an **AR-coated front** (or AR film) and **optical
  bonding** between the cover and the panel, because every air gap adds two
  surfaces.
- UX also asks for a **matte** cover. Anti-glare etching or film cuts
  specular glare but adds haze, and AR + AG combinations exist [est].
  Choose by visual test with UX.

**Prototype:**

- Use the module's own CTP glass as the touch surface, behind a printed
  bezel lip: window = active area + 1 mm, lip 4.0 mm over the glass border
  [CAD-check; est until the module drawing].
- An applied AR/AG film is a cheap first test. The reflectance target is not
  verified for the prototype.

**Production option:** a custom cover lens, bonded and AR-coated. That needs
a supplier and a measurement.

**Materials:**

- **Unpowered form/fit prototypes only:** FDM **PETG** or **ASA**, light
  colour (it absorbs less sun).
- **Any powered unit (P-RS bench bodies, TH2, site units) [v1.5, O28]:**
  **SABIC LEXAN™ Copolymer EXL9330S** in a light colour, per §14.13. It
  meets the ruled requirement: UL 94 V-0 at ≤ 1.0 mm (card: 0.8 mm, colour
  ALL), RTI ≥ 120 °C (125 elec / 125 mech w/o impact) and HDT (0.45 MPa)
  ≥ 138 °C (139). Ratings are read from SABIC's data and the UL Yellow
  Card. Prototype route: rapid-tool injection moulding in that grade. No
  printed material qualifies. Plus the 0.5 mm aluminium shield over R_S
  (§14.12). **v1.6:** printed prototype routes (D: can + printed FR; E:
  ULTEM 9085) are costed in §14.14. Each needs the lead's acceptance of
  its evidence gap.
- **v1.7, Stefan's decision (X1C printing, no ULTEM):**
  - Bench, form-fit and UX bodies on a bench supply: ASA or PETG.
  - **Live-install prototype:** Bambu PC FR, annealed, + the option D can (§14.15). This is a proposal for the lead.
  - R_S fault tests (P-RS) must use the live-install material and the can, not ASA/PETG.
  - EXL9330S stays the production material.
- PETG (HDT ≈ 70 °C [est, typical TDS range]) and ASA (≈ 95 °C [est]) are
  **excluded** from powered units near R_S.
- **Latch and fit evaluation:** **MJF PA12** or **SLA tough resin**. FDM
  latches flexing across layers crack.
- **No flammability, UV, temperature or listing claim** is made for any
  generic material name.
- Production needs a specific resin grade with a **UL 94 rating confirmed on
  its UL Yellow Card** at the wall thickness used, plus a compliance review.
  That is outside Gate 2a.

**Print orientation (FDM):**

- Body face-down, so the front face takes the bed finish. The vent slots and
  window bridge or need supports (Gate 2b).
- Plate flat.

**Process limits encoded in the skeleton [CAD-check]:**

- Walls ≥ 1.2 mm (the body walls are 2.2).
- Slots ≥ 1.5 mm (the vents are 1.6).
- Bezel lip ≥ 1.0 mm.

### 10.1 Sourcing rule (Stefan, via the lead, #3)

**High quality is the goal:**

- Every bought part comes from an **established maker**, with a **full
  datasheet** and a **stable part number**.
- It is bought from an **authorised distributor**.
- No unbranded or marketplace-only parts.
- Any exception needs a stated reason and the lead's approval.
- **No exceptions are proposed here.**

How it applies to the enclosure. The makers named here are examples of
established makers. No MPN has been chosen or verified unless stated.

| Item | Rule applied |
|---|---|
| **Spring contacts (J2)** | An established spring-pin maker such as Mill-Max (contract v0) or Preci-Dip, with a datasheet that gives current rating, stroke, spring force and plating. The datasheet or the maker must state whether the pin may be **broken under load** (§14.1). Leaf or blade alternatives come from the same class of maker |
| **Terminals (J1)** | WAGO 2601-3107 (contract v0) meets the rule. Parts-selection §7.2 lists a cost-down to "a generic 3.5 mm terminal". That is **not acceptable under this rule** unless it is a named part from a maker such as WAGO, Phoenix Contact or Würth |
| **Fasteners** | Board screws: M2.5 to a named ISO standard (e.g. ISO 14583 / ISO 7380, A2 stainless or zinc-plated steel). **Heat-set inserts** from a maker with published hole sizes for plastics (e.g. PEM/PennEngineering, Kerb Konus, Würth). The 6-32 box screws come with the electrical box or are bought as a named standard part. Drywall anchors are a branded item with a published load. All of these are bought from authorised distributors (Digi-Key, Mouser, Würth, McMaster-Carr) |
| **Print materials** | Branded filament or resin with a **technical datasheet** (TDS). Examples: Prusament PETG or ASA, Polymaker ASA, BASF Ultrafuse. MJF PA12 from an HP-certified service; Formlabs Tough resin for SLA. No unbranded filament. **No flammability or UL 94 claim follows from the TDS.** These are for **unpowered** form/fit parts only; powered units need the FR-PC requirement in §14.12 (v1.4, O28) |
| **R_S shield (v1.4)** | 0.5 mm aluminium sheet (e.g. 1050 or 5052, bright mill or polished finish) from a metals distributor with a mill certificate; emissivity is [est] until measured or cited |
| **Enclosure resin, powered units (v1.5)** | SABIC LEXAN™ Copolymer EXL9330S, bought from SABIC or a SABIC-authorised distributor, in a colour code that SABIC confirms is under the Yellow Card's "ALL" listing (§14.13). A Makrolon FR6002 substitution needs the lead's approval (HDT 137 < 138) |
| **Cover AR/AG film** | A film maker with a datasheet that gives reflectance (e.g. 3M or an equivalent established maker) [MPN not chosen] |
| **Panel** | Not mechanical's choice (#3). The face size, pocket and bezel are only taken from a **module drawing with a stable part number** from an established maker (Newhaven, Focus LCDs, Riverdi, Winstar, Raystar, Crystalfontz were named). Until then the panel outline stays **[est]** (O1) |
| **Flex antenna (if used, §14.3)** | A named part from an antenna maker with a gain and efficiency datasheet (e.g. Molex, Taoglas, Pulse) [MPN not chosen] |

---

## 11. CAD skeleton (what exists)

`mechanical/`, FreeCAD 1.0.2 headless in Docker on builder.mi. For the pins
and how to regenerate, see `mechanical/README.md`.

- The `Params` spreadsheet drives every solid by expression. A **parametric
  smoke test** changes a parameter, recomputes and restores.
- Per candidate:
  - Native `.FCStd`.
  - `assembly.step` (7 solids) plus WallPlate and Body STEP and STL.
  - Six SVG drawings: front, section A-A, wall plate with Nest overlay,
    board-side needs, exploded iso and assembled iso.
  - A JSON report.
- **Checks** [CAD-check]:
  - No interference among the real parts and keepouts, with an allow-list of
    intended contacts.
  - A **detector control** that must fire.
  - Rules (§10, §3.1, §7).
  - Nest coverage.
  - A STEP round trip (solid count and volume).
- Every pass is **nominal geometry only**.
- **v1.8: P40 regenerated and checked** (`source_rev` `319d520`, `out/P40/`, §14.15.8). The outputs are a **pre-freeze skeleton plus the R_S group and can**. `Cell15F` is the old 15 F placeholder. EDLC, S31 and the panel-stack details wait for the contract freeze. P35 and P40U outputs are still from `4b6ab0c`. New in v1.8:
  - the O31 wall rules and the front pad;
  - the window centred on the active area;
  - X1C meshes with mesh checks;
  - `out/run.log` and `out/SHA256SUMS`.
- **v1.7 (source `fc69c18`; run in v1.8):**
  - New parts `RS_Group` (sleeved R_S + TCO1 envelope) and, when `optd_enable` = 1, `RS_Can` (hollow fence + lid). Both are added to `assembly.step`.
  - The R_S plate pocket is cut in the wall plate.
  - New rules: can-to-Body air ≥ 2.0, can-to-plate and can-to-screw-head ≥ 1.0, group-to-can ≥ 1.0. Without the can: group to plastic/heads ≥ `rs_air`.
  - Info distances from the can to the terminal board and the pogo contact zone.
  - Section B-B through the group.
  - The parametric smoke test now bumps `front_t` by 1 mm and expects the depth to follow.

**Not modelled yet (Gate 2b):** latch geometry, locating pins, the shadow
gap, strain-relief comb, fillets and draft, panel retention, the
security-screw boss, the pinhole guide, labels and texture.

---

## 12. Test plan (physical; none done)

Each test needs Stefan's approval to print, and a person to run it. Evidence
types are kept separate: **[CAD-check]** is done; everything below is
**[physical]**.

| ID | Test | Method | Pass | Evidence |
|---|---|---|---|---|
| F1 | Print coupon and process check | Print a coupon with holes, slots, a 1.2 mm wall and a 100 mm face strip. Measure with calipers | Holes within +0/−0.3 of nominal after compensation; face flat within 0.3 mm | Measurements table and photo |
| F2 | Box and plate fit | Measure the box screw pitch at Mercer Island and Sun Peaks (calipers; photo). Dry-fit the printed plate on a spare box, not a live one | Pitch within the slot; plate sits flat | Measurements and photos |
| F3 | Nest coverage | Photograph and measure the Nest base marks and paint line at Mercer Island. Hold the printed body or a paper template over them | No mark visible beyond the body | Photos with a scale |
| F4 | Latch | Print in MJF or SLA. Measure attach and release force with a spring scale; 50 cycles; inspect | Attach ≤ [UX sets], release ≥ [lead sets]; no cracks | Forces table and photos |
| F5 | Pogo mating | On unpowered boards, check continuity and resistance of every pin at nominal and with ±0.5 mm shims | All pins make contact across the stroke | Meter readings |
| F6 | Wire dress | Seven 18 AWG solid conductors plus spare length through the opening into the terminals. The body attaches without force on the wires | Body seats; no wire in a component zone | Photos |
| F7 | Recovery pinhole | A paper clip reaches and presses the switch; a finger can't | Both | Observation |
| F8 | Usability | Face, bezel, chin slots and touch reach, with hw-ux | UX sign-off | UX notes |
| F9 | Break sequence (§14.1) | **Unpowered or isolated bench only, current-limited, per the bench plan, with approval.** Scope the detect loop and each power pin's continuity (a low-voltage DC sense, not 24 VAC) while a person removes the body by the intended release and by a fast straight pull. Repeat 20× each | Detect opens **≥ 5 ms** before any power pin opens in every trial (the target in §14.1) | Scope captures and a table |
| F10 | **Radome (v2.2, §14.17.7.3)** | No board fitted to the body. All terms are positive distances; nominals in [ ]. **M_b** (body): face down on a grade-0 surface plate; height gauge through the open back to the 4 boss tips (plane fit, evaluated at (+31, −45.1)) [h 10.20] and to the window inner face on the radar axis [h 1.48]; **M_b = h(tip plane) − h(inner face)** [8.72]. **t**: the inner-face height itself, with a 0.02 feeler check that the outer face touches the plate (ultrasonic gauge otherwise); 5 points in the aperture [1.48]. **M_a** (board): board on the **restraint fixture** of §14.17.7.3 — front face seated on 4 lapped pillar tips at (±44.3, +36 / −35), **3× M2.5** at (+44.3, +36), (+44.3, −35), (−44.3, −35) to the assembly torque, **Ø2.4 pin** (no screw) in the top-left NPTH, **left-edge hook** at y +30 … +42 as the snap; calibrate L = pillar-tip plane to fixture top face, then depth micrometer through the Ø10 hole on the radar axis to the A121 top, reading D; **M_a = L − D** [0.821]. **d1 = M_b − M_a** [8.72 − 0.821 = **7.899**]; a negative or < 7 mm result means a reversed subtraction, not a part. Inspect the Ø18 keep-out. RF (P-RAD1/P-RAD2) is electronics' bench | **Accept** d1 7.37 … 8.40 (7.34 … 8.43 less U = 0.03 [E]); **reject** outside 7.34 … 8.43; in between, re-measure with lower U (CMM) or treat as reject for a live install. M_b 8.72 ± 0.35 is a process-capability check only. **t 1.48 ± 0.05** [E]. Keep-out clean | Measurement sheet and photos |
| RF1 | Antenna in the enclosure (§14.3), led by hw-electronics | RSSI or a conducted/radiated comparison of the board in free air and in the closed enclosure on a wall | Margin set by electronics | Log |
| TH2 | Self-heating (bench-plan) | Printed enclosure, each call state and brightness | Offsets recorded; cell ≤ 60 °C | Bench log |
| TH3 | Room-air characterisation (bench-plan) | On a wall section, still air | Offset and time constant recorded | Bench log |
| F11 | PC FR fit coupon (v1.7, §14.15.6) | On the X1C in Bambu PC FR, print and anneal: a panel-pocket corner, a plate-edge strip and two boss holes, with the chosen XY scale. Measure before and after annealing | Pocket ≥ panel OD + 0.2 per side after anneal; holes within +0/−0.3 | Measurements table |
| F12 | Anneal distortion (v1.7) | Anneal a full PC FR body on its fixture per §14.15.6; measure face flatness and the plate-edge fit | Face flat within 0.3 mm; body seats on the plate | Measurements and photos |
| TH4 | **Gate before any live install (v1.8 ruling).** Can temperatures in P-RS (v1.7, with hw-electronics, bench plan) | Thermocouples on the can lid, PL1 (top-wall inner face over the can), PL2 (plate pocket floor under the can; v1.8 floor 2.0 mm, air 2.2 mm) and PL4, at the worst in-scope row, on the H-CAN board | PL1, PL2 and PL4 ≤ 93 °C (PC FR line). On a fail, no live install | Bench log; Stefan approves each install |

**Stop conditions:**

- No energised test without the bench plan's isolated, current-limited setup
  and approval.
- No installation on a live HVAC system in Gate 2.

---

## 13. Open items

| # | Item | Owner | Blocks |
|---|---|---|---|
| O1 | Panel module drawing with a stable MPN from an established maker (§10.1): outline, active area, thickness, FPC, and whether the LED bar is at the top | hw-electronics (#3); **on hold** | Final face size; B5 and B15; CAD regeneration |
| O2 | J2 spring-pin MPN: stroke, reach, current, **break-under-load statement**; J1 WAGO drawing (height) | hw-electronics (#3) | B9, B14, §8, §14.1 |
| O3 | Antenna: ≥ 15 mm route (§14.3); 1U + flex or a larger face | hw-electronics (RF), then the lead | B13, face size |
| O4 | ~~Recovery button~~ **ruled** (pinhole, §6). Remaining: SW1 side-actuated MPN; UX wording | hw-electronics, hw-ux | B3 |
| O5 | Face ≥ 98 mm floor against UX's 85–100; P35 provisional (lead ruling) until the panel is chosen | hw-ux and Stefan | Choice of candidate |
| O6 | Mercer Island Nest model, base marks; box type and screw pitch at each site (trim plates out of scope) | Stefan (site check) | §3.2, F2, F3 |
| O7 | ~~Keep or drop the PIR~~ **PIR removed (v2.0, CR-3).** Radar A121 behind W1F (§14.17). Open: which A121 package axis is the E-plane (electronics); JCS-Next UL 94 file (H-CR3-ABS); loss of black (carbon-pigmented) PC FR at 60 GHz (P-RAD1 coupons); printed window thickness capability (F10) | hw-electronics (P-RAD1), hw-mechanical (F10) | B17, chin layout |
| O8 | `hot_y_min` distance (25 mm est) | TH2 | B12 |
| O9 | Box screw pitch primary citation | hw-mechanical | Covered by `box_pitch` and F2 |
| O10 | Chin front slots: appearance | hw-ux | Exterior freeze |
| O11 | Body-detect into the ARM latch (hardware path) and its response time (§14.1) | hw-electronics | Q-M1 closure; B9 |
| O12 | Two-stage release instead of straight pull-off (§14.1) | hw-ux, then the lead | §5.1, latch design (Gate 2b) |
| O13 | Sensor-to-heat distance: contract 15 mm against this concept's 25 mm est | the lead | B12 |
| O14 | C6 module outside the panel footprint (keep 2.5 mm under the panel) or `front_comp_h` 3.1 (+0.6 mm depth) | hw-electronics | B5, depth |
| O15 | Board outline and hole positions: the enclosure sets them (B1, B4), not the contract's 80 × 80 / 72 × 72 estimates | the lead (reconcile contract) | Contract v1 |
| O16 | Panel LED-bar edge. Design to the FPC edge (ruled); confirm on the devkit panel (inspection and warm-up image) | hw-electronics (bench) | F8; the freeze records it as unverified |
| O17 | Eaton HV1840 length tolerance. If L max > 44.0, move the lower-right boss to (+24, −35) | hw-electronics | F1, F2 |
| O18 | **R_S fault heating against the enclosure plastic.** Partial faults up to 2.75 In put ≤ 4.07 W in R_S with no time limit (parts-selection §17.4). The surface temperature at that power isn't retrieved [unverified]. FDM PETG/ASA have no rated heat deflection in this design (§10.1 needs the maker's TDS). Needs Q-E21 review, P-RS logging the plate and top-wall temperatures, and possibly a thermal cut-off or a shield | hw-electronics, Q-E21, the lead | F11; material choice |
| O19 | F1 left-column position (F12): fuse derating at the local temperature; clips vs pigtail | hw-electronics | F12 |
| O20 | J3/J4 landing ≈ y +23 under the panel, not "on the top band" (contract v0.6 §5) | hw-electronics (contract) | F3 |
| O21 | Flex antenna dimensions (Taoglas FXP73.07.0100A not retrieved): ≤ 8.3 mm in z, ≤ 29 mm in y (≤ 35 with F9's extension) | hw-electronics | F9 |
| O22 | S31 U.FL corner on the back face (mirror) and the coax maker's mated height | hw-electronics | F10 |
| O23 | Thinner panel: keep depth 29.4 and allow 3.85 mm front parts (recommended; the antenna keep-out depends on panel back z 24.05), or cut depth to 28.05 and lower the flex top to z 10.1 | the lead | F3, F9, F13 |
| O24 | **R_S + TCO1 position (v1.3).** Electronics' envelope gives 2.6 mm to the plate face and 0–2 mm to the box-screw head. The proposed fix is a +3.5 mm x shift plus a 2.0 mm plate pocket (§14.11). Electronics to accept the shift, including pads ≈ x +5.5 / +30.5 (R_S) and +7.5 / +28.5 (TCO1), and to check the T_J stack under the LMR | hw-electronics | F11 |
| O25 | Nearest-plastic points for P-RS (f) and ρ_pl: TP-PL1 to TP-PL4 (§14.11). The bench body must be **moulded in the named grade (v1.5: EXL9330S)** at the as-designed geometry | hw-electronics (P-RS), hw-mechanical (moulding spec) | O18 |
| O26 | Panel temperature over the LMR38020 + L1 (x +13 … +28, y +35 … +43). Measure the panel back at ≈ (+20, +39) at TH2 and P-RS (f), against the NHD operating range (not yet retrieved) | hw-electronics (bench) | F3 |
| O27 | ~~Contract text clean-ups after v0.8a~~ **closed v1.4:** all five recorded in contract v0.8b (§14.12) | — | — |
| O28 | **Plastic temperature with free-running R_S (v1.4 §14.12, v1.5 §14.13).** Grade named: **LEXAN EXL9330S** (Yellow Card V-0 0.8 mm ALL colours, RTI 125/110/125; HDT 0.45 = 139 [cited]). Limit HDT − 15 = 124 °C; the round-7 modelled worst PL1 of 117.58 °C leaves 6.4 K [E]. Remaining: SABIC colour code and TDS PDF; the lead accepts the grade; the P-RS (g) blocker at 118 °C; PL4 touch to Q-E21. Fallback C (§14.13) is ready if (g) fails. **v1.6:** prototype routes D (can + printed FR) and E (printed ULTEM 9085) costed against A in §14.14; the lead and Stefan choose. **v1.7:** Stefan prints on an X1C with no ULTEM. Live-install route proposed: D + Bambu PC FR annealed (§14.15). EXL9330S remains the production route | hw-mechanical (colour/TDS), the lead (accept), hw-electronics (P-RS), Q-E21 | Material; freeze of F11 |
| O30 | **Hold H-CAN (v1.8 ruling; was "Option D board changes", v1.7 §14.15.4).** A Gate 2b hold for electronics, after O18. **R_board ≤ 60 K/W becomes a contract requirement under H-CAN.** Can footprint with a continuous solder ring to a ground pour; C_bulk ≥ 1.6 mm clear of the fence; parts allowed inside the can; round-7 re-run with the can (TCO1 coupling, C_bulk and EDLC temperatures); MPN or custom can drawing; the earthing intent. The board is left as is until then | hw-electronics (after O18) | Live-install prototype |
| O31 | **Printed V-0 evidence gap: accepted for the 2 prototypes only (v1.8 ruling).** Conditions: walls ≤ 15 mm from the can ≥ 2.0 mm, met except the 1.2 mm bezel strip (the geometry-limited minimum, §14.15.5); TH4 gates any install; Stefan approves each install; the "prototype, not flame-rated" label and README disclosure | the lead (ruled); hw-mechanical (label at print) | Live-install prototype |
| O29 | **Crowbar group under the TFT FFC tail (contract v0.8b §6).** Group x −12 … +9, y +32 … +41, ≤ 3.85 mm overlaps the FFC path x ±10.25, y +23 … +44. Fine on height (FFC in the 1.0 mm gap above 3.85), but the FFC must not press on part edges and the crowbar heats only while firing. Electronics to confirm no part is taller than 3.85 there and no sharp edge, or shift the group to x ≥ +10.5 / ≤ −10.5 | hw-electronics | F3 |

**v1.5 status:**
- **O28:** a grade is named (EXL9330S) and fallback C is designed; the item stays open for colour, TDS, lead acceptance and P-RS (g).

**v1.4 status:**
- **O24:** closed; electronics adopted the +3.5 mm shift and plate pocket in contract v0.8b.
- **O18:** the mechanical answer is O28 (FR-PC + shield + acceptance limits).

**v1.3 status:**
- **O18:** architecture accepted by the lead and electronics (crowbar plus TCO1). Mechanical's part is O24 and O25 plus a rated material (§10.1); the hazard stays named until H-RS and Q-E21 close.
- **O20:** closed; contract v0.8a puts J3/J4 at (0, +23 ± 3).

**v1.2 status of earlier items:**
- **O1:** drawing received; only the LED edge (O16) remains.
- **O3:** route B ruled; the keep-out is 17.5 mm (F9).
- **O5:** 109 mm ruled.
- **O14:** superseded by F3 (the C6 is gone; front 3.85).

**Exterior geometry is not frozen.** It needs UX review (O5, O7, O10, O12).

---

## 14. Answers to hw-electronics (Q-M1, Q-M2, antenna) and contract v0

Inputs: `docs/interface-contract.md` v0 and `docs/parts-selection.md` §8 on
`hw/g2a-parts` @ `cd7a6ba`, and `power-architecture.md` v7.6. **None of this
is in the CAD yet** (panel hold).

### 14.1 Q-M1: contacts breaking load current

**The problem:**

- The switches are solid state and sit on the main board. If the body is
  pulled off during a call, the spring-pin contacts break the load current:
  up to 2.35 A on R/C and 1 A on W1/Y1/G (contract v0).
- Inductive loads (contactor coils, PF ≥ 0.35) make that an arcing break.
- 24 VAC peaks at about 34 V. That is above the typical minimum arc voltage of
  gold contacts (about 12–15 V [est, general contact physics, not cited]).
  2 A is above the typical minimum arc current (a few hundred mA [est]). So
  arcing at the pins has to be assumed.

**Principle:** don't rate the contacts for the break; **sequence the break so
they never see it.** The outputs and the master must be open and the
inductive current must have decayed **before** any power pin separates.
After that the pins break only the board's own supply current.

**Supply current** [calculated]: about 1.7 W / 24 V ≈ **0.07 A**, plus cell
charging (≤ 0.2 A [est]; electronics to confirm). That is below the arc
estimate above.

**Time budget** [from power-architecture v7.6, cut-path timing table]:

| Step | Time | Source |
|---|---|---|
| Body-detect opens; hardware filter | ≤ 0.1 ms | [est]; electronics sets the RC |
| Detect clears the **ARM latch** in hardware; every EN falls | ≤ 3 µs | [datasheet: TPSI3050 tHL, via power-arch] |
| Inductive load current decays (through the master/output TVS) | ≤ 3 ms | [power-arch, est] |
| **Required lead, detect open → first power pin open** | **≈ 3.1 ms** | [calculated] |
| **Design target** (margin ×1.6) | **≥ 5 ms** | [design] |

**Body detect:**

- **Two detect pins**, one at **each end** of the J2 row. Their pads are
  bridged on the plate board, so the main board sees an **isolated
  continuity loop**, with no reference to 24 VAC.
- If the body is tilted off end-first, the end that lifts first is a detect
  pin.
- **Ask to electronics (O11):** detect should gate **ARM in hardware**:
  - Loop open → ARM clears → all ENs fall. ARM can't be set while the loop
    is open.
  - This has no firmware latency, and it fits power-architecture's rule that
    the cut paths come from one ARM latch.
  - Firmware also sees it as a status signal.
- **Make sequence (attach):** the power pins make first and detect makes
  last, so the outputs only enable after the body is fully seated. No load
  current is switched at the pins on attach either. C_bulk inrush through
  R/C at make remains; electronics sizes it.

**Option A: stroke sequencing alone (detect pins shorter by a lead L).**
L = v × 5 ms + 0.2 mm (pin-to-pin height and pad tolerance [est])
[calculated]:

| Pull-off speed v [est] | 0.05 m/s | 0.1 m/s | 0.3 m/s | 0.5 m/s | 1.0 m/s |
|---|---|---|---|---|---|
| Lead L | 0.45 mm | 0.7 mm | 1.7 mm | 2.7 mm | 5.2 mm |
| Power-pin working stroke needed (2.14 chain p-p + L + 0.3) | 2.9 | 3.1 | 4.1 | 5.1 | 7.6 mm |

- How fast a hand pulls a latched body off, especially when a snap latch
  lets go, is **unknown** [est 0.1–0.5 m/s, possibly faster]. F9 measures it.
- Spring pins with 4–8 mm of working stroke at this reach are not typical
  [est; no datasheet checked]. So **Option A alone does not guarantee the
  break order.** It stays as the **backup** for a forced pull, with
  L ≈ 1 mm.

**Option B (recommended): two-stage release, gated by detect.**

- The latches can only be released by a deliberate first motion that opens
  detect **before** the body can move. Two forms:
  - **B1, tool-free:** an underside **release slider**. Its first ≥ 2 mm of
    travel opens a release-detect contact (a cam lifts a detect leaf, or the
    slider actuates a side-actuated switch on the main board that is in
    series with the detect loop). The rest of its travel retracts the latch
    hooks.
    - It must be clearly distinct from the recovery pinhole at x −32 (e.g.
      slider at centre, pinhole recessed).
  - **B2, screw:** make the underside **security screw** standard. Its head
    holds a detect contact closed, and backing it out opens detect.
- In both, the time between detect opening and the pins separating is set
  by the person's actions: tens of milliseconds at least [est], against
  3.1 ms needed. This is independent of pull speed. F9 measures it.
- **The release changes from "pull straight off" (§5.1), so hw-ux must
  review it (O12).** B2 is simplest. B1 keeps tool-free removal.

**Contact type (pogo vs blade):**

- **Spring pins:** datasheets generally rate continuous current, not
  breaking under load [est; Mill-Max 0906 datasheet not retrieved]. A break
  under load arcs and erodes the gold at the tip.
- **Leaf/blade contacts with wipe:** better under occasional arcing, because
  the wipe cleans the contact. They need a sliding interface, which the
  straight push-on doesn't give, and more z length.
- **Recommendation:**
  - Keep spring pins for J2, with the sequencing above.
  - Ask the chosen maker (Mill-Max or Preci-Dip, §10.1) to state in writing
    the ratings for **current at temperature** and for a **24 VAC break**.
  - Don't rely on a break rating unless that statement exists. With
    Option B the pins only ever break ≤ 0.07–0.2 A, and that becomes a
    wear-test item (F9 cycles), not a rating item.

**What I need from electronics:** the detect → ARM path and its worst-case
time (replacing the 3.1 ms here); the supply current with the cell charging;
and the spring-pin MPN (stroke, reach, current).

### 14.2 Q-M2: PIR window

> **Superseded in part by §14.16 (v1.9):** the PIR is now EKMB1207112 at
> (+31, −46.05) on a 1.25 mm spacer (option S), through a Ø15.6 × 45°
> countersink in the flat chin; the ALS is at x −31. The text below is the
> v1.1 study, kept for the record.

Contract v0: Panasonic **EKMC1603111**, TO-5 with lens, front side, lens
10–14 mm above the board.

- **[unverified]:** the Panasonic datasheet could not be retrieved
  today; the site returned errors.
- **[est until the datasheet]:** lens dome about Ø9.5.

**Placement: chin, right side, x = +30, on a PIR tab (B17).**

- **Not in the bands.** The top band is the antenna's, and the side bands
  are ≤ 7.5 mm, smaller than the lens.
- **Not behind the panel.**
- **Chin geometry.** The chin is below the baffle. For P35 it is 10.5 mm
  inner height [CAD]. The dome spans x 25.3 … 34.7, which clears the
  chamber wall (x ≤ 21.2) by about 4 mm.
  - The chin height is **tight**: 0.5 mm per side for a Ø9.5 dome [calculated].
  - If the datasheet shows a larger flange, `chin_min` rises to 12. The face
    then grows by 1.5 mm (P35 → 101.5) [calculated].
- **Heat and air:**
  - The PIR draws µA-class current [est] and is not a heat source.
  - It is outside the sensor chamber, and its lens fills the window, so the
    window is not an air path.
- **Lens height** [calculated from CAD]:
  - The PIR tab front face is at z 19.2. The chin front is at z 28.2
    (inner) and 29.4 (outer).
  - Lens top = 19.2 + H.
  - H = 10.2 is flush. H = 10 sits 0.2 mm recessed. H = 14 stands 3.8 mm
    proud.
  - Target: flush to 0.5 mm proud.
  - If H > 10.7, seat the TO-5 lower through a board cut-out, or choose a
    lower-lens variant.
  - **Electronics gives H from the datasheet.**
- **Window:**
  - Lens Ø + 0.4 clearance.
  - A 45° outward chamfer, so the bezel doesn't clip the field of view.
  - A recessed lens loses field of view: half-angle clip ≈ atan(gap/recess).
    So any recess > 0.5 mm needs a check (F10).
- **Field of view:** mounted at about 1.3–1.5 m, with the lens looking
  horizontally. The detection pattern needs the datasheet; UX checks the
  walk-up distance.
- **Appearance:** a white or grey dome on the face. **UX decides whether
  the PIR stays** (parts-selection lists it as a cost-down if touch/ALS wake
  is enough) (O7). If it is dropped, the B17 tab and window go.

**ALS (B18):**

- **Placement.** Front face of the button tab, x −32, behind a Ø3 chin
  window. It has to be outside the panel footprint.
- **Light path.** The window is 9 mm deep, which limits the acceptance
  half-angle to about ±9.5° [calculated: atan(1.5/9)]. A light pipe from an
  established maker gives a wider view, or a riser does.
- **Appearance:** the light pipe or riser is a UX item.

### 14.3 Antenna: ≥ 15 mm from metal and the panel frame

The contract asks for ≥ 15 mm from metal and the panel frame in all
directions. **The current P35/P40 11 mm top band gives 0.3 mm** to the
panel frame [CAD-check]. It can't meet 15 mm.

| Route | Geometry [calculated, est inputs] | Face | Verdict |
|---|---|---|---|
| **A. C6-MINI-1 PCB antenna in a deeper top band** | Band ≥ 0.5 edge + antenna region ≈ 5 [est] + 15 ≈ **20.5 mm** (now 11) | P35 → **≈ 110 mm**; P40 → ≈ 118 | Over UX's 100 mm target. Not recommended |
| **B. C6-MINI-1U + IPEX + flex antenna, inner left wall, rear part** | Flex on the left inner wall (x −47.8), y +5 … +40, z 3.5 … 12 (behind the board plane). Distances: panel frame (x −36, back z 22.7) √(11.8² + 10.7²) ≈ **15.9 mm**; nearest box screw (0, +41.65) ≥ 40 mm; drywall-anchor screw (−38, −25) ≥ 30 mm; a single-gang box (est x ±25 [unverified]) ≈ 22 mm laterally. **Needs:** main-board copper (all layers; back face z 17.6) pulled back to **x ≥ −33 over y 0 … +45**, which gives √(14.8² + 5.6²) ≈ **15.8 mm**; **no left tall zone** (the cell goes right, as in P40U); IPEX cable routing | **P35 stays 100 mm** | **Recommended**, subject to electronics' RF judgment |
| C. Antenna in the chin | That is the sensor and heat-free zone, and the space is too small | — | Rejected |

- Route B's numbers are a **geometric screen**, not an RF result.
- The wall behind is outside our control (metal studs, foil, a metal box). A
  flex facing the wall is closer to it than a top-band antenna would be.
- Electronics judges whether 15 mm applies to the host-board ground as well
  as to "metal", and the flex part (a named maker, §10.1).
- **RF1** measures it in the enclosure.
- **If B is accepted, the CAD change is:** move the P40U side-wall flex to
  the rear part of the wall, pull back the board copper, and add the
  `ant_*` parameters. **It is applied at the next regeneration, after the
  panel choice.**

### 14.4 Reconciliation with interface contract v0 (for the lead)

| Contract v0 item | Enclosure position | Status |
|---|---|---|
| Datum: main-board lower-left corner | Transform in §9 (P35: X = x + 47.3, Y = y + 35.3) | Either works; the contract should state both |
| Main board ≈ 80 × 80, 4 × M2.5 on 72 × 72 [est] | **The enclosure sets the envelope and holes:** P35 94.6 × 82.6, holes (±39.8, +31.5 / −30.5). The board may be smaller inside the envelope but must reach the sensor tab, button tab and PIR tab. M2.5 accepted (Ø2.7 board hole; heat-set insert in a boss of about Ø6.5–7 [est, until the insert maker's hole size]; the larger boss can move the holes by ≤ 1 mm at regeneration) | Contract to adopt B1/B4 (O15) |
| Front ≥ 3 mm under the panel; C6 at 3.1 | Prefer the C6 outside the panel footprint; else +0.6 mm depth | O14 |
| J1 WAGO 2601-3107, 7 × 3.5, wire entry from below | Fits the terminal board (24.5 mm row). The height needs the WAGO drawing against the 10.5 mm limit | O2 |
| J2 7 pins, one row, ≥ 2.54, ≥ 1.5 mm extra around R/C; pads Ø ≥ 2.5 | **Plus 2 detect pins at the row ends** (§14.1). ≈ 25.3 mm row: widen the zone to x ±14. Pads Ø2.5 need the locating pins (§8.2) | Joint; O2, O11 |
| Plate board passive, 2-layer | Accepted. The switches-on-plate option is withdrawn (§7) | Closed |
| Sensor tab ≥ 15 mm from heat | 25 mm [est] kept until TH2 | O13, the lead |
| PIR on the front | Chin PIR tab at x +30 (§14.2) | O7 |
| ALS on the front behind a window | On the button tab front, x −32 (B18) | hw-ux to review |
| Rear heights: cell 13.5, C_bulk 10.5, R_S 6, others 3 | Matches B7 and B11. C_bulk must stay out of B8 (terminal zone) and B10 (wire bay) | Closed if placed so |
| C6-MINI-1 at the top edge, ≥ 15 mm | §14.3 route B | O3 |
| SW1 PTS810 rear face, body-off | **Superseded by the ruling:** side-actuated at the button tab tip (§6) | Electronics changes the part |
| TC2030 and test points on the rear | Accessible only with the body off; keep them out of B8 and B10 and the tall parts' shadow | Note |

### 14.5 Panel drawing and orientation (v1.2)

**Source:** Newhaven NHD-4.0-480480AF-ASXP-CTP mechanical drawing, PDF p. 4, rev "-", 09/03/2025, accessed 2026-12-11. All values below are **[cited]**:

- **Outline:** 77.86 ± 0.2 × 81.84 ± 0.2 (LCM and CTP). Not square.
- **Thickness:** 4.15 ± 0.3 (CTP 1.40 + 3M5909 0.30 + LCM 2.45).
- **Active area:** 71.86 × 70.18. Borders: 3.00 left and right, 2.95 on the top edge, **8.71 on the FPC edge** [calculated].
- **FPC:** TFT and CTP FPCs exit the 8.71 mm edge, centred, 30.0 ± 0.5 long; up to 1.2 mm of components on the FPC.
- **LED:** LED_A and LED_K are on the TFT FPC pins 1–2.
- **The LED-bar edge is not marked.** Ruled: design to the FPC edge and confirm on the devkit panel (O16).

**Ruled: flex-up, rotated 180°.**
- In the native orientation the likely LED edge would sit about 14 mm from the sensor and next to the EDLC (#6 7637895214).
- Firmware: ST7701S MADCTL ML + SDIR SS, or LVGL as fallback. Touch is remapped (parts-selection §17.13).

**FFC landing:** the tails fold back over the top edge onto the board front face [est from geometry].
- Gap from panel back (z 24.05) to board front (z 19.2) is 4.85 mm, so the bend diameter is ≈ 4 mm and uses ≈ 7–8 mm of tail.
- The tail ends at ≈ y +22, so **J3's centre is ≈ (0, +23 ± 3)**.
- That is **under the panel, not in the top band**; contract v0.6 §5 needs correcting (O20).
- The fold occupies x ±13, y +42 … +48 between z 19.2 and 24.05, so no front parts go there.
- Check on the devkit panel with paper tails before layout.

### 14.6 Window centring, face size and z stack (v1.2)

**Window centring:**
- panel_cy +3.38 puts the window centre at +0.5 [calculated], meeting the UX target of 0 … +1.0.
- Visible borders: top 18.4, chin 19.4, sides 18.1.
- Bezel lip over the glass: 8.21 on the FPC edge, 2.45 on the other edge, 2.50 at the sides.
- Top band above the pocket: 7.7 (fold needs ≈ 3 [est]).
- Pocket bottom to baffle: 2.5. The chin, baffle and sensor are unchanged.

**Face size is now set by the antenna:**
- 17.5 mm from the wall-face flex (x −52.0, top z 11.5) to the panel frame (x −38.93, back z 24.05) needs inner/2 ≥ 38.93 + 0.3 + √(17.5² − 12.55²) = 51.43, i.e. a face ≥ 107.3 → **108 nominal**.
- Worst case adds the ±0.3 pocket position and panel z 24.05 − 0.6, giving **109** [calculated].
- So 109 is the smallest face that holds the keep-out. A smaller face needs a smaller antenna or a different route.

**z stack:**
- The thinner panel (4.15 vs 5.5 est) frees 1.35 mm.
- Recommendation (O23): keep depth 29.4. The panel back stays at z 24.05, which the antenna keep-out uses, and front parts may be **≤ 3.85 mm**.
- 3.85 mm allows 4030-size inductors on the front face, which helps the LMR38020 move in §14.9.
- The alternative is depth 28.05 with the flex top at z ≤ 10.1 (height ≤ 6.9 mm) [calculated].

### 14.7 Antenna, plastic boss and coax (v1.2)

**Flex position:** x ≈ −52.0 on the left inner wall, y +11 … +40, z 3.2 … 11.5. Distances to metal [calculated]:

| Item | Distance |
|---|---|
| Panel frame | 18.1 nominal / 17.5 worst case |
| BT1 | 18.5 (1 mm margin, ruled) |
| S31 shield | ≥ 32 |
| F1 clips | ≥ 18.5 |
| Box screw | ≥ 52 |
| Lower-left boss screw | ≥ 46 |
| Anchors (−38, −37) | ≥ 48 |
| Board copper (z 17.6) | needs xy ≥ √(17.5² − 6.1²) = 16.4, so copper at **x ≥ −35.4 over y 0 … +45** (ruled; covers y +11 − 16.4 … +40 + 5 in the practical band) |

- If the chosen flex is longer than 29 mm, it may run up to y +46, past the plastic boss. Copper pull-back then extends to the board top edge.

**Top-left boss is plastic.** Electronics confirmed a metal screw counts (§17.13). Proposal:
- The body boss carries a **Ø2.4 plastic locating pin** through the NPTH Ø2.7 board hole.
- A **cantilever snap** from the left body wall hooks over the board's left edge at y ≈ +30 … +42.
- Both are plastic and serviceable; the board comes out by flexing the snap.
- A heat-stake is the fallback (permanent).
- The other three bosses keep M2.5 screws.
- F-test: board retention under the body-attach force (Gate 2b, physical).

**Coax:**
- U.FL at ≈ (−17.6, +49.3) [est from the 2.4 / 2.49 mm offsets, module U.FL end toward −x]. Route along y ≈ +50, z 8 … 12, to x ≈ −50.5, then down the wall to the flex feed: ≈ 45 mm [calculated].
- The 100 mm cable (ruled) leaves ≈ 55 mm, stored as one loop (Ø ≈ 17) in the coax store zone x −35.4 … −21, y +34 … +51.5. Back parts there ≤ 5 mm. Moulded clips on the body.
- Minimum bend radius from the cable maker (O22).

### 14.8 EDLC, BT1 and S31 (v1.2)

**EDLC:**
- Body y −28 … +14 (ruled +2 mm). Board slot 19.5 × 46, x +28.25 … +47.75, y −31 … +15. Plate pocket the same, 2.0 deep.
- Length tolerance: lead end fixed, can bottom ≥ −30 for L ≤ 44, against the lower-right boss ring at −31, so **1 mm clear**. If L max > 44 → boss option 2 (O17).
- Distances [calculated]:
  - LED zone (y ≥ 35.59): 21.6 nominal / 21.1 worst ✓ (≥ 20).
  - R_S body (23, 38): 24.7 ✓.
  - S31 (0.5, 33.8): 34.7 ✓.
  - Sensor: ≥ 35 ✓.
- Panel back z 24.05 vs can top z 21.0: 3.05 air.

**BT1:**
- Position: x −50 … −20, y −20 … −7.5, Ø12.5, z ≈ 4.6 … 17.1 hung from the board.
- 1 mm plate pocket gives 1.5 worst-case air. Rib at x ≈ −19 against the wire bay.
- Anchor at (−38, −37): head y ≤ −32.5, 12.5 clear ✓.
- Electronics' thermal keep-out ≥ 10 mm (§17.13) plus mechanical's addition of R_S and S31 (both far): exclusion zone x −51.8 … −10, y −30 … +2.5.
- Sensor 32.8 ✓ (> 20).

**S31:**
- 3.2 ± 0.15 on the back face, so the shield face is at z ≥ 14.25. Box screw head z ≤ 6: **≥ 7.2 worst case** with the ±1.07 chain ✓.
- The U.FL plug (≈ 2.5 [est]) reaches z ≈ 14.3.

### 14.9 R_S (AC05-CS) and F1 (Schurter FST) (v1.2)

**Heat [calculated from parts-selection §17.4 currents]:**

| Case | R_S | F1 (typ 0.84 Ω cold) |
|---|---|---|
| Normal 0.171 A | **0.24 W**, a heat source | 0.025 W (≤ 0.15 W at the 5.2 Ω bound), not a heat source |
| Single fault 0.291 A | 0.69 W | — |
| Partial faults up to 2.75 In | ≤ 4.07 W, no time limit | — |
| 2.75–4 In | ≤ 8.6 W for ≤ 10 s | — |

**R_S placement:**
- R_S is a heat source: y ≥ −21.05, ≥ 20 mm from the EDLC, ≥ 10 mm from BT1.
- It is also the hottest part under a fault, so it needs air to plastic.
- The only back-face spot that meets all of this **is the top band at x +6 … +23, y +38 … +48** (box screw head x ≤ 4.5). Contract v0.6 gives that spot to the LMR38020 + L1.
- Options I screened and rejected [calculated]:
  - the right column: too close to the EDLC;
  - top-right: 1.3 mm to the top wall;
  - the left column: 9.4 mm wide, under Ø10;
  - the coax zone: blocks the coax.
- **Proposal (O18 / O19 for electronics):**
  - R_S takes x +6 … +23, y +38 … +48.
  - The LMR38020 + L1 go to the **front face under the panel at x +13 … +28, y +35 … +43**. That's ≤ 3.85 mm (F3), 21.0 mm from the EDLC ✓, outside the FFC fold (x ±13) and directly behind the LED zone, so all heat stays in the top band.
- **R_S air gaps (nominal):**
  - plate 3.1, top wall 4.3;
  - S31 5.5 (contract asks ≥ 2 mm to parts);
  - box screw head x 1.5.
- **Fault heating (O18):** ≤ 4.07 W with no time limit is a real risk to the plastic 3 mm away. I can't close it without Vishay's surface-temperature curve and the enclosure material's TDS (heat deflection, RTI, flammability, §10.1). It goes to Q-E21 and bench P-RS with thermocouples on the plate and top wall. **The mechanical freeze carries it as an open hazard.**

**F1 placement:**
- Back face left column **x −33.5 … −26.5, y +4 … +30**, in PCB clips (contract: ≈ 22 × 6 × 8 [E]).
- 18.5 from the flex.
- 0.5 from the terminal shadow (x −26) and inside the copper zone (x ≥ −35.4).
- About 40 mm from R_S, so **no thermal coupling R_S → F1**. That keeps electronics' fuse coordination valid.
- Reachable for replacement with the body off.
- Derating at the local temperature: P-FUSE (O19).
- Plate-side F1 (on the terminal board) was considered and rejected: it would move the LOWPK/PFB sensing point and change the contact interface.

### 14.10 Reconciliation with contract v0.6-draft and regeneration list (v1.2)

| Contract v0.6 item | Enclosure position (v1.2) |
|---|---|
| Holes 4 × M2.5 at (±44.3, +36 / −35) | Agreed. Top-left is NPTH plus a plastic pin and snap (F2) |
| UI store slot x +28.25 … +47.75, **y −30 … +16** | **y −31 … +15** after the 2 mm move. Pads at ≈ +17 (F1, F7). Electronics updates |
| FFCs "fold to J3/J4 on the top band" | **J3 ≈ (0, +23) under the panel** (§14.5, O20) |
| Front under the panel ≤ 2.5 mm | **≤ 3.85 mm** offered (O23) |
| LMR38020 + L1 back top band x +10 … +25, y +38 … +50 | Proposed move to the front, so R_S takes that spot (§14.9) |
| R_S AC05-CS laid flat, ≥ 2 mm to parts | F11; plus ≥ 3 mm to plastic and O18 |
| F1 FST in clips ≈ 22 × 6 × 8 | F12, left column |
| BT1 lower left, ≥ 10 mm thermal keep-out | F6, agreed |
| S31 back top band, U.FL toward −x | F10, agreed. Coax store zone added |
| Copper x ≥ −35.4 over y 0 … +45; plastic top-left boss | Agreed (F9, F2) |
| Q-M5: panel frame ≈ 9 mm from the flex (xy) | 3D 18.1 nominal / 17.5 worst with flex top z ≤ 11.5 (F9). **Closed on paper**; RF1 measures it |
| Body-removal ordering ≥ 3.25 ms, Δs ≥ 1.0 mm at 0.3 m/s (§17.11) | Matches §14.1 Option A's L ≈ 1 mm backup; the two-stage release (O12) remains the primary guarantee |

**`build.py` changes needed at regeneration**, after the freeze. The parameters are already in `params/`:
- non-square window (`aa_h`), centred at `win_cy`;
- FPC fold zone;
- EDLC can, slot and plate pocket;
- BT1 pocket and rib;
- the S31, R_S and F1 envelopes;
- flex antenna box (`antf_*`) with a 3D 17.5 mm clearance check to the panel, screws and board copper;
- copper pull-back zone;
- plastic top-left boss (no screw);
- anchors at (±38, −37);
- retire P35/P40U;
- interference rules for each pair above.

### 14.11 v1.3: TCO1 envelope, nearest plastic, LMR under the panel, contract v0.8a

Electronics' answers are on `hw/g2a-parts` @ `2530fa1` (contract v0.8a-draft §2, §6, §7; #3 7640296692, 7641650585). All values are **[calculated]** from F-set nominals unless tagged; nothing is CAD-checked or measured.

Worst case uses:
- the ±1.07 mm z chain from §8.1;
- the R_S standoff at ±0.3 [est];
- the 6-32 box screw head at Ø7 [est] with ±2 mm slot travel, so its edge reaches x ≤ 5.5 at z 3 … 6.

**1. Does the R_S + TCO1 envelope fit? Not as placed by electronics; it does with two changes.**

Electronics' envelope: x +4 … +25, y +33.5 … +48.5, z 5.6 … 16.6, needing ≥ 3 mm air all round. The geometry uses cylinders, not the bounding box:
- R_S axis at y +43, z 11.1, radius 5.5 with the sleeve.
- TCO1 axis at y +36, z 11.1, radius 2.5 with the sleeve.

| Neighbour | At electronics' position | Result |
|---|---|---|
| Plate face (z 3.0) under R_S | 5.6 − 3.0 = **2.6** nominal, 1.2 worst | **Fails** |
| Top box-screw head (metal, edge x ≤ 3.5 nominal / 5.5 worst, z ≤ 6) against the sleeve end (x ≈ 5.5, bottom z 5.6) | **2.0** nominal, **0** worst | **Fails** |
| Body top wall (inner y +52.3) | 52.3 − 48.5 = 3.8 | Passes |
| Terminal board top edge (FR4, y +31, z 4.5 … 6.1) | Inside the y +30.5 band of the bounding box, but **4.6** to the TCO1 cylinder | Passes on geometry |
| J2 pogo housing (+y face y +30, z 6.1 … 17.6, x ≤ 12) | 3.5 to the TCO1 cylinder | Passes |
| S31 (x ≤ +0.5) | ≥ 3.5 | Passes |

**What fits (proposed, O24):**
- **Move the whole group +3.5 mm in x.**
  - R_S body x +9.5 … +26.5, pads ≈ +5.5 / +30.5.
  - TCO1 x +10.5 … +25.5, pads ≈ +7.5 / +28.5.
  - Envelope x +7.5 … +28.5.
  - Sleeve end to screw head: 5.5 nominal, **3.5 worst** ✓.
- **Add a 2.0 mm plate pocket** at x +6 … +30, y +37 … +49 (floor 1.0, as the EDLC pocket).
  - R_S to the pocket floor: **4.6** nominal, **3.2** worst ✓.
  - Rims: the x rims are ≥ 4.0 nominal / 3.2 worst from the sleeve end's bottom edge. The y rims are ≥ 4.6 from the cylinder ✓.
  - The pocket's x +6 edge leaves a 0.5 mm land beside the screw head's worst-case seat (x ≤ 5.5), so the head still bears on the full plate.
- **Knock-on checks:**
  - EDLC body to R_S: 24.1 ✓ (≥ 20).
  - F8 heat rule ✓ (y ≥ +34).
  - Upper-right boss keep-out (x ≥ 40.3): 11.8 ✓.
  - EDLC lead pads (y ≈ +17) ✓.
  - Still under the front LMR (see 3).
- **Confirmed: no rib, boss or snap in y +30.5 … +33.5**, nor anywhere in x +4.5 … +31.5, y +30.5 … +52.3, z 0 … 17.6, other than the pocket. The body's top-wall features (latches, clips) stay outside x +4.5 … +31.5.
- The only parts in the y +30.5 … +33.5 band are electronics' own:
  - the terminal board edge (y ≤ +31, 4.6 to the cylinder);
  - the J2 housing (y ≤ +30, 3.5).
  - If electronics wants the bounding-box rule met literally, trim the terminal board top edge to y ≤ +30.0 for x ≥ +4.5. I don't think it's needed.

**2. Nearest-plastic measurement points for P-RS (f) and ρ_pl.** Coordinates are in the concept frame, wall-mounted with +y up, so the R_S plume rises to the top wall.

| Point | Location | Air to R_S/TCO1 | Why |
|---|---|---|---|
| **TP-PL1 (primary, ρ_pl)** | Body top wall **inner** face over the R_S middle: **(+18, +52.3, z 11.1)** | 3.8 | Nearest enclosure plastic, and directly in the convective plume |
| TP-PL2 | Plate pocket floor under the R_S middle: (+18, +43, z 1.0) | 4.6 (3.2 worst) | Nearest plate plastic |
| TP-PL3 | J2 pogo housing +y face at its +x end: (+12, +30, z 11) | 3.5 | Nearest plastic of any kind (electronics' part, maker-rated) |
| TP-PL4 (touch) | Body top wall **outer** face: (+18, +54.5, z 11) | — | Touchable-surface temperature |

- ρ_pl is the maximum of TP-PL1 and TP-PL2. TP-PL3 is checked against the J2 maker's rating.
- The test body must be printed in the candidate material at the as-designed geometry: pocket, wall thickness 2.2, standoff and sleeve.
- Thermocouples bonded to the inner faces, with the leads routed out away from R_S.

**3. LMR38020 + L1 on the front under the panel: no mechanical conflict.**
- **Height:** L1 is 4 × 4 × 3 and the LMR38020 is ~1.7 [parts-selection, est]. Both are ≤ 3.85, so L1 has ≥ 1.85 to the panel back (z 24.05).
- **Fold zone and FFC path:**
  - The box x +13 … +28 touches the fold keep-out only at its x edge; the contract's "x ≥ +14 for y > +42" holds it off ✓.
  - The TFT FFC tail lies at x ±10.25, y +23 … +44, so it doesn't pass over the LMR ✓.
  - J4 must sit under the CTP tail end, which needs J4 at y ≤ +31 if it goes to the +x side of J3 (O27 note).
- **Panel retention and bosses:**
  - The panel is located by its pocket edges (x ±39.23); no rib reaches x ≤ +28 under the panel ✓.
  - Upper-right boss keep-out x ≥ 40.3 ✓.
- **Thermal path to the window:**
  - The active area ends at y +35.6 (window centre +0.5, AA 70.18), so the LMR + L1 footprint (y +35 … +43) sits **behind the FPC/LED border**, overlapping the active area by only 0.6 mm.
  - Heat path: LMR → 1–1.85 mm air → the panel's LCM back. The display border at the top of the face, not the image, takes most of it.
  - Distances: EDLC 21.0 ✓; sensor ≥ 80 ✓; BT1 ✓.
  - This stacks with R_S on the back (electronics' T_J ≈ 72 °C est) and with the LED bar in the same top border. The panel back temperature at ≈ (+20, +39) must be logged at TH2 and P-RS (f) against the NHD operating range (O26, range not retrieved).
  - No mechanical change is proposed.

**4. Contract v0.8a-draft against F1–F13.**

| Item | v0.8a | Status |
|---|---|---|
| F1 outline, datum, slot y −31 … +15 | Matches | ✓ |
| F2 holes, top-left NPTH, fallback (+24, −35) | Matches | ✓ |
| F3 / F4 / F5 / F7 / F8 / F9 / F10 / F12 / F13 | Match | ✓ |
| B2 / B3 tabs | Match | ✓ |
| F6 BT1 | §7 gives z 5.1 … 17.6 (flat on the board), v1.2 had 4.6 … 17.1 | **Adopted** the contract value; pocket air improves to 3.1 nominal / 2.0 worst |
| F11 R_S + TCO1 | Electronics' x +4 … +25 | **Differs**: v1.3 shift + plate pocket (item 1, O24) |
| B17 PIR tab | "P40 depth not given (Q-M7)" | **Now given:** x +24 … +36, down to y −50.3 |
| §6 heat-source list | R_S x +6 … +23, pads +2 / +27 | Update with F11 (O27) |
| §8 Q-M5 | "panel frame ≈ 9 mm from the flex; open" | Stale. 3D 18.1 nominal / 17.5 worst (§14.7, F9); closed on paper, RF1 measures |
| §7 EDLC retention "body-side cradle ribs" | — | Feasible only between the panel pocket wall and the side wall (x +39.5 … +47, z ≤ 21); detail at Gate 2b. Noted, no conflict |

**Regeneration list additions (after the freeze):**
- `rs_x0` 9.5 and the TCO1 envelope (`tco1_*`).
- R_S plate pocket (`rs_pocket_*`).
- Nearest-plastic probes as named points in the CAD report.
- B17 at P40.
- BT1 at z 5.1 … 17.6.

### 14.12 O28: plastic temperature with free-running R_S (v1.4)

Inputs: lead ruling #3 7642678566 item 4; `hardware/power/round4.out.md`
§2–§2b and parts-selection §20.8 Q4 on `hw/g2a-parts` @ `f4cbd2a`.
Geometry from §14.11 (v1.3 shift + pocket). **Nothing here is measured.**

**1. Source temperatures (electronics' round4 three-node model, [E], not credited).**

| Case (round4) | Window used | T_S (R_S surface) | T_core / pads | Duration |
|---|---|---|---|---|
| Sustained, TCO1 stays closed | §2b profile A at 45 °C (opens at T_S 110) | **≤ 110 °C** | ≈ 117 | indefinite |
| TCO-governed peak (Tf 98, k_T ≤ 37.3 K/W) | §2 window, worst profile B, 45 °C, τ_T 60 s | **≤ 145 °C** | ≤ 156 | ≤ ≈ 120 s |
| Latent-crowbar D/E (energy-governed) | §2 window | ≤ 165 °C | ≤ 275 | ≤ 3 s |
| Tf 110 alternative | §2 window | ≤ 156 (D/E 179) | ≤ 168 (288) | as above |

Room ambient 45 °C is the worst case used throughout (electronics' value).

**2. Bound at the nearest-plastic points.**

Method [E, 1-D, mine]: R_S treated as a flat source facing the wall.
- Gap: conduction k_air 0.029 W/mK over 3.8 mm → 7.6 W/m²K; radiation
  ε_eff 0.82 at T_m ≈ 368 K → 9.3 W/m²K; h_in ≈ 16.9 W/m²K.
- Wall: PC k ≈ 0.2 W/mK [est], 2.2 mm → 0.011 m²K/W.
- Outside: natural convection + radiation h_out ≈ 12 W/m²K [est].
- Inner face rise = 0.61 × (T_S − T_a); outer face 0.54 ×.
- Wall time constant ≈ 115 s (ρc_p 1.44 MJ/m³K [est]).
- Conservative in that it ignores lateral spreading and treats the
  cylinder as a plate facing the wall (view factor 1). Not conservative in
  that it assumes internal air at room ambient and neglects other internal
  heat sources (main bridge, C_bulk, LMR).
- **Shield case:** bright Al ε ≈ 0.07 [est] → ε_eff ≈ 0.07, h_rad ≈ 0.8,
  h_in ≈ 8.4 W/m²K; inner-face rise 0.44 ×, outer 0.39 ×.

| Point (§14.11) | Path | Sustained (T_S 110) | At the T_S peak, held (145) | D/E ≤ 3 s | Conservative, no air credit |
|---|---|---|---|---|---|
| **TP-PL1** top-wall inner (+18, +52.3, z 11.1), air 3.8 | Air gap | **≈ 85 °C** no shield / **≈ 74 °C** shield | ≤ 106 / ≤ 89 (transient over 120 s ≈ 86 / ≈ 75) | +≈ 4 K (wall τ 115 s) | = T_S: 110 / 145 / 165 |
| **TP-PL2** plate pocket floor (+18, +43, z 1.0), air 4.6 (3.2 worst) | Air gap; floor 1.0 mm backed by drywall/box air (R ≈ 0.08 m²K/W [est]) | ≈ 81 °C (worst air 3.2: ≈ 84) | ≤ 101 | negligible | = T_S |
| **TP-PL3** J2 housing / terminal-board side (+12, +30, z 11) | Leads and pads (T_core) | electronics' lead-path value; ≤ 117 at the pads | ≤ 156 at the pads | ≤ 275 at the pads | J2 housing is the connector maker's material (electronics) |
| **TP-PL4** top-wall outer (+18, +54.5, z 11) | Through wall | ≈ 80 °C no shield / ≈ 70 °C shield (at 25 °C room: ≈ 71 / ≈ 59) | ≤ 99 / ≤ 84 | negligible | — |

Notes:
- No enclosure rib, boss or plastic is within 3 mm of the R_S/TCO1 pads
  (rule kept: no rib or boss in y +30.5 … +33.5; pocket edges at x +6 / +30).
  TP-PL3 is a connector-rating item, not an enclosure-material item.
- PL4 at 25 °C room ≈ 71 °C (no shield) is a hot touchable surface on the
  top edge during a fault. That goes to **Q-E21** (touch-temperature limit
  and whether the top edge counts as accessible).
- **The design does not rely on the conservative column.** It relies on the
  air gap; P-RS (f) must measure it (point 4).

**3. Proposal.**

*a. Enclosure material (body and plate, every powered unit):* **superseded
in v1.5 by the lead's Q-R7-1 ruling (HDT ≥ 138 °C) and §14.13 (grade
named).** The v1.4 text follows for the record. A named
flame-retardant **polycarbonate** grade with, from the maker's TDS **and**
the UL Yellow Card (UL Product iQ) for the exact grade, colour and
thickness:

| Property | Requirement | Margin against the 1-D estimate |
|---|---|---|
| UL 94 | **V-0 at ≤ 1.0 mm** (thinnest section is the R_S pocket floor) | — (fire enclosure role, Q-E21) |
| RTI electrical and mechanical without impact | **≥ 120 °C** | 35 K over PL1 sustained without the shield, 46 K with it |
| HDT at 0.45 MPa (ISO 75-2/B) | **≥ 130 °C** | 24 K over PL1 held at the T_S peak without the shield, 41 K with it |
| Glow-wire / other | Whatever Q-E21 requires | — |

Candidate families to check (examples only; **no grade value is verified or
claimed here**): Covestro Makrolon FR grades, SABIC LEXAN FR grades (e.g.
the 940 family), Teijin Panlite FR grades. PC/ABS FR is weaker in HDT and
needs the same numbers before use. PETG and ASA are excluded from powered
units (§10). For prototypes the requirement is the same: P-RS bench bodies
must be machined or moulded from the chosen grade (or printed from a
material that carries its own UL file meeting the table), otherwise the
P-RS plastic readings don't transfer.

*b. Local shield (recommended, both prototype and production):*
- 0.5 mm bright aluminium (1050 or 5052 [est ε 0.05–0.1]), flush in a
  0.5 mm recess in the top-wall inner face. Wall behind stays 1.7 mm
  (≥ `fdm_min` 1.2); air gap stays 3.8 mm.
- Extent x +4.5 … +31.5 (1 mm past the R_S and TCO1 pad envelope each side),
  z 4.0 … 16.6 (≥ 1.0 mm below the board back face z 17.6, so it can't
  touch the board edge).
- Held by two heat-staked pins; no adhesive (adhesive temperature unrated).
- Electrically floating, 24 VAC SELV context only; ≥ 56 mm from the antenna
  keep-out ✓; not near the sensor ✓.
- Effect [E]: cuts radiation to the wall, spreads the hot spot, and puts a
  non-combustible barrier in the plume. PL1 ≈ 74 °C sustained, ≤ 89 °C held
  at the peak.
- Does not cover the pocket floor (floor 1.0 mm is too thin to recess);
  PL2 relies on the 4.6 mm gap and the material rating.

**4. Acceptance at P-RS (f) [physical, electronics runs it].**
- Thermocouples at TP-PL1, PL2, PL4 (and PL3 per electronics) on a body
  built from the chosen grade at the as-designed geometry, with the shield
  if adopted. Room 25 °C, corrected to 45 °C by adding 20 K (or run in a
  chamber).
- Pass: PL1/PL2 sustained ≤ **RTI − 10 K**; PL1/PL2 peak ≤ **HDT(0.45) −
  15 K**; no visible deformation, discolouration or odour after the run;
  PL4 against the Q-E21 limit.
- Fail on any point: add the shield (if not fitted), then raise the gap,
  then re-open the F11 position with electronics.

**5. Contract v0.8b-draft (`f4cbd2a`) against v1.3/v1.4.**

| Item | v0.8b | Status |
|---|---|---|
| F11 R_S + TCO1 shift (+3.5 mm, `rs_x0` 9.5) and 2.0 mm plate pocket x +6 … +30, y +37 … +49 | Recorded | ✓ (O24 closed) |
| F6 BT1 z 5.1 … 17.6 | Recorded | ✓ |
| B17 PIR tab at P40 | Recorded | ✓ |
| Q-M5 stale "≈ 9 mm" note | Closed | ✓ |
| §6 R_S coordinates | Updated to the shifted pads | ✓ |
| O26 panel limit | NHD −20 … +70 °C operating; ≤ 70 °C at (+20, +39) | ✓ (bench item stays) |
| TP-PL1 … PL4 | As §14.11 | ✓ |
| **New:** crowbar group front, under the panel, x −12 … +9, y +32 … +41, ≤ 3.85 mm | Height fits the F3 front zone; clears the LMR (x ≥ 13) and the fold keep-out (y ≥ 42) | **Flag O29:** sits under the TFT FFC tail (x ±10.25, y +23 … +44) |
| **New:** main bridge MBRS2H100 ×4, back x +32 … +40, y +38 … +48 | 3.5 mm from the R_S envelope; F8 heat zone ✓; EDLC ≥ 24 mm ✓ | ✓, **tight:** 0.3 mm to the upper-right boss keep-out (Ø8 at (+44.3, +36) → x ≥ 40.3). Keep x ≤ 40.0 as a hard limit |
| **New:** C_bulk Ø10 × 20 laid flat, back x +27 … +51.8, y +20.5 … +30.5 | 3.0 mm to the R_S envelope; 1 mm to the terminal-board edge (x ≤ 26) | ✓, **tight.** Right side-latch position must avoid y +20.5 … +30.5 at x > 47 (latches are Gate 2b). DNP Ø12.5 × 25 alternate is ≈ 1 mm from the EDLC pads: electronics' call. Electrolytic life near R_S heat is electronics' concern |

**Regeneration list additions (after the freeze):**
- `rs_shield_*` recess and shield body; staking pins.
- Material note in the drawing title block (FR-PC per §14.12).
- Main bridge and C_bulk envelopes as keep-in volumes; the right latch
  checked against C_bulk.

### 14.13 Q-R7-1: named grade, process and shield fallback C (v1.5)

Input: the lead's Q-R7-1 ruling on #3 (7644897384), with the round-7
context (7644856283). It replaces the §14.12 material numbers.

- **Requirement:** FR-PC; UL 94 V-0 at ≤ 1.0 mm; RTI ≥ 120 °C; **HDT at 0.45 MPa ≥ 138 °C**.
- **Evidence:** each value is confirmed on the grade's datasheet and on the UL Yellow Card for the grade and colour.
- **Peak plastic limit:** HDT − 15 K, with ≥ 5 K margin on every in-scope row.
- **P-RS (g):** PL1 is measured on T2 and on T2 + half-wave. A reading > 118 °C blocks release.

Retrieved 2026-12-11 (Pacific).

**1. Named grade: SABIC LEXAN™ Copolymer EXL9330S** (opaque PC-siloxane copolymer, FR, UV-stabilised).

| Property | Requirement | EXL9330S | Source |
|---|---|---|---|
| UL 94 | V-0 at ≤ 1.0 mm | **V-0 at 0.8 mm**, colour **ALL**; also at 1.5 / 2.0 / 2.5 / 3.0 mm; 5VA at ≥ 2.5 mm | **UL Yellow Card retrieved:** E45329 (SABIC Innovative Plastics B.V., Bergen op Zoom), last revised 2026-08-21, <https://iq.ul.com/ul/cert.aspx?ULID=100964226>; and E207780 (SABIC Japan, Moka), last revised 2026-08-19, <https://iq.ul.com/ul/cert.aspx?ULID=101999064> |
| RTI elec / mech w/o impact / mech w/ impact | ≥ 120 °C | **125 / 125 / 110 °C** at all listed thicknesses (0.8–3.0 mm) | Both Yellow Cards; SABIC data matches |
| HDT at 0.45 MPa | ≥ 138 °C | **139 °C** (ISO 75/Be edgewise, 4 mm; and ASTM D648, 3.2 mm, unannealed). At 1.8 MPa: 126 °C | SABIC Material Finder, grade data (all three regions) [cited]. The TDS PDF was not retrieved (below) |
| Other (for Q-E21) | — | HWI PLC 2 at ≥ 0.8 mm; CTI PLC 2; GWFI 960 °C and GWIT 900 °C at 0.8 / 1.5 / 3.0 mm; Vicat B/50 145 °C (ISO 306); (f1): suitable for outdoor use, UL 746C | Yellow Card; SABIC data |
| Process | — | Injection moulding only; density 1.24 g/cm³; MVR 7 cm³/10 min (300 °C / 1.2 kg) | SABIC data |

Sources and what was not retrieved:
- **SABIC Material Finder:**
  - Site: <https://materialfinder.sabic-specialties.com/>. Grade "LEXAN™ Copolymer EXL9330S", id `f236aad7-e0d8-e611-819b-06b69393ae39`.
  - The values above came from the site's grade-data API (`/api/materials/get-grades-by-ids/`).
  - The **TDS PDFs** are listed but **not retrieved**: "…EXL9330S_Americas/Europe/Asia_Technical_Data_Sheet", published 2026-09-01. The download sits behind the site's reCAPTCHA. A person should download the Americas TDS and attach it to #4.
  - The grade's public page URL redirects to an error page without a browser session.
- **Americas listing:** the **Americas** region of the Material Finder shows **no UL rows** for this grade. UL rows appear only for the Europe and Asia listings, the two Yellow Cards above. The cards cover the grade wherever it is moulded, but the resin lot must come from a **listed plant** (Bergen op Zoom or Moka). Confirm with SABIC or its authorised distributor when quoting.
- **Colour:**
  - The Yellow Card colour column is **"ALL"**, and its note says the designation may be followed by a colour code. Any SABIC colour code of EXL9330S is covered.
  - SABIC's grade description says "available in limited colors; please contact your SABIC IP representative".
  - **Proposed colour:** light grey or white, the closest SABIC standard colour to the UX finish. The **exact colour code (e.g. EXL9330S-xxxx) is not yet quoted**; it is a sourcing item and needs no rating change.
- **Margin note:** 139 is a typical datasheet value, not a guaranteed minimum. It is 1 K above the 138 floor. The P-RS (g) 118 °C blocker stays the real gate.

Screened and rejected (maker data; one value is enough to reject):

| Grade | V-0 min | HDT 0.45 | RTI (min of elec / mech w/o) | Fails on | Source |
|---|---|---|---|---|---|
| Covestro Makrolon FR6002 | 0.75 mm (WT, GY, BK) | **137** (ISO 75) | 120 (elec, 1.5 mm); 110 tensile impact | HDT (−1 K) | <https://www.covestro.com/en/products/makrolon-fr6002-80635338> |
| Covestro Makrolon FR6005 | 1.0 mm (BK only) | 136 | 115 | HDT, RTI, colour | <https://www.covestro.com/en/products/makrolon-fr6005-84832928> |
| Covestro Makrolon 9125 (20 % GF) | 1.5 mm | 142 | — | V-0 thickness | covestro.com product page |
| SABIC LEXAN EXL9330 (non-S) | 1.5 mm | 134–135 | 125 | V-0, HDT | Material Finder; ULID 102516600 |
| SABIC LEXAN CFR7630 / CFR5630 | 1.0 mm | 131 | 125 | HDT | Material Finder; ULID 100922722 / 101088456 |
| SABIC LEXAN EXL5429S | 1.5 mm | 154 | 130 | V-0 thickness | Material Finder; ULID 103983721 |
| SABIC LEXAN EXL9414 | 1.0 mm | 131–134 | 80 | HDT, RTI | Material Finder; ULID 102896543 |
| SABIC LEXAN FR BFL4000U | 1.5 mm | 130–134 | 120 | V-0, HDT | Material Finder; ULID 100081162 |
| SABIC LEXAN FR LCF1506 / LGK4010 (GF) | 1.5 mm | 141–147 | 80 | V-0, RTI | Material Finder |
| Other SABIC FR-flagged LEXAN / LNP grades (55 screened in all) | — | — | — | At least one of the three | Material Finder grade search |

Not screened: Teijin Panlite, Mitsubishi Iupilon, Lotte, Trinseo and Chi Mei. One qualifying grade has been found; a second source is a later
cost/supply item.

**2. Margin at the ruled limit [E, electronics' model].**
- Limit = HDT − 15 = **124 °C**. The 5 K margin rule means ≤ 119 °C on every row.
- The worst row quoted in round 7 is 117.58 °C (shielded PL1, half-wave after the hottest pre-state). That leaves **6.4 K** ✓.
- The lead's 118 °C P-RS (g) blocker is based on HDT 138 and is kept unchanged, so it stays 1 K stricter than this grade needs.
- I have checked only the row quoted to me. Electronics should confirm the full row table against 124 / 119.

**3. Process suitability.**
- EXL9330S is an injection-moulding resin. SABIC lists no extrusion or filament form, and **no printed material carries this UL file**. The Yellow Card says "furnished as pellets".
- **Unpowered form/fit prototypes:** FDM PETG/ASA, and MJF PA12 or SLA for latches (§10). Unchanged.
- **Powered prototypes (P-RS bodies, TH2 units):**
  - Use **rapid-tool (aluminium) injection moulding in EXL9330S**. The plate and the body are two simple straight-pull tools at Gate 2b. The side latches need lifters or a pass-through core.
  - Machining from moulded plaques is a fallback for a flat plate only. The body's 2.2 mm walls and 1.2–1.7 mm local sections are not practical to machine from block.
  - No order is placed here.
- **Moulding rules to carry into Gate 2b:**
  - Nominal wall 2.2 mm.
  - Local minimums: 1.0 mm (R_S pocket floor) and 1.7 mm (shield recess). Both are ≥ 0.8 mm, the thinnest rated V-0 thickness.
  - Draft ≥ 1° on the exterior and ≥ 0.5° inside.
  - Ribs ≤ 60 % of the wall.
  - Gate on the inside face.
  - Drying and melt settings from the SABIC TDS (not retrieved).
- **The bench body** for P-RS (f)/(g) must be moulded in EXL9330S in the chosen colour, at the as-designed geometry, with the shield. Otherwise its readings don't transfer (O25).

**4. Shield fallback C (contingency; designed, not adopted).**

Target: PL1/rise ratio **≤ 0.399** at the current position (electronics'
round-5 shielded value is 0.446). Model: my v1.4 1-D series model
(§14.12), ratio = R_back / (R_in + R_back):
- R_in = 1 / (k_air/g + h_rad), with k_air 0.029 W/mK and h_rad ≈ 0.8 W/m²K behind bright Al.
- R_back = wall/k_PC + 1/h_out, with k_PC 0.2 W/mK.

Each result is scaled by 0.446 / (my v1.4 value) so that it is stated on
electronics' basis [E]. The scaled result moves very little with h_out,
the most uncertain input.

| Case | Air gap R_S sleeve → shield | Wall behind | Calibrated ratio, h_out 8 / **12** / 15 W/m²K | PL1 for the 117.58 °C case (45 °C room) | Verdict |
|---|---|---|---|---|---|
| v1.4 shield (0.5 mm in 0.5 mm recess) | 3.8 mm | 1.7 mm | 0.446 (basis) | 117.6 | basis |
| Recess 1.0, shield 0.5 | 4.3 | 1.2 | 0.419 / 0.411 / 0.407 | 112.0 | ✗ |
| Recess 1.0, shield 0.3 (mechanical only) | 4.5 | 1.2 | 0.410 / 0.402 / 0.397 | 110.3 | ✗ (marginal) |
| R_S −1.2 mm in y, recess 0.5, shield 0.5 | 5.0 | 1.7 | 0.394 / 0.386 / 0.381 | 107.8 | ✓, larger board move |
| **C (proposed): R_S −0.5 mm in y, recess 1.0, shield 0.3** | **5.0** | **1.2** | **0.391 / 0.379 / 0.373** | **106.7** | ✓ at all h_out, 2–7 % margin |
| R_S −0.8, recess 1.0, shield 0.3 | 5.3 | 1.2 | 0.380 / 0.367 / 0.360 | 104.7 | ✓, more margin |

What doesn't work, and why:
- **A second Al layer** in the same space. The resistance comes almost entirely from the total air thickness. Splitting 3.8 mm of air into 2 × 1.9 mm with a sheet between them gives a ratio of ≈ 0.43 [E].
- **Ceramic paper or mica** behind the shield. Their k (≈ 0.06–0.5 W/mK [est]) is higher than air's, so they don't help.
- **Aerogel blankets.** Their minimum stock thickness (≈ 3 mm or more [est]) doesn't fit.
- **A thicker wall raises PL1** (larger R_back). Only a larger air gap or the grade fixes it.

**Fallback C geometry** (`base.csv` `fbc_*` rows; inactive unless the lead adopts it):
- **Shield:** 0.3 mm bright Al (1050 or 5052). Same extent as v1.4: x +4.5 … +31.5, z 4.0 … 16.6. Two heat stakes.
- **Recess:** 1.0 mm deep in the top-wall inner face, x +4.0 … +32.0 and z 3.5 … 17.1 (0.5 mm clearance around the shield).
  - Wall behind: 1.2 mm. That is ≥ 0.8 mm (EXL9330S V-0), ≥ 1.0 mm (the ruled limit) and ≥ `fdm_min`.
  - The shield face sits 0.7 mm proud of the recess floor and 0.3 mm below the wall inner face.
- **R_S + TCO1 group:** −0.5 mm in y (electronics' change):
  - body y 37.5 … 47.5 (`rs_y0` 37.5);
  - sleeved envelope y +33.0 … +48.0;
  - no-rib band y +30.0 … +33.0.
- **Plate pocket:** y0 moves to +36.5 to keep 0.5 mm past the sleeve. Floor and depth unchanged (PL2 is unchanged).
- **Knock-on (electronics):** C_bulk (top edge y +30.5) would sit 2.5 mm from the moved envelope, which is less than the 3 mm air rule. C_bulk moves to y +20.0 … +30.0. Electronics must check that against the EDLC pads and J3/J4 (x ≈ 0, so no conflict there).
- **Effects:**
  - The main bridge (x ≥ 32) and the upper-right boss are unaffected.
  - The antenna keep-out is ≥ 56 mm away.
  - PL4 outer ratio falls from 0.40 to ≈ 0.35 [E].
- **Mechanics [E]:**
  - A 0.3 mm Al sheet over 27 × 12.6 mm, staked at two points and seated on the recess edges, is stiff enough for assembly handling.
  - The 1.2 mm local wall over 28 × 13.6 mm is backed by the shield, so the flexural risk is low.
  - Not checked in CAD (regeneration waits for the freeze).

**When to use C:** if the lead doesn't accept EXL9330S (sourcing,
colour or the 1 K HDT margin). Also if P-RS (g) reads PL1 > 118 °C on the
moulded EXL9330S body; then fit C and retest. C is a step down in ratio of
about 15 %, roughly 11 K at PL1 [E]. It does not replace the measurement.

**5. P-RS (g) [physical; electronics runs it].**
- Bench body moulded in EXL9330S, as designed (v1.4 shield; C if adopted).
- Thermocouples at TP-PL1 (shield-recess floor, (+18, +52.3 or +52.8 for C, z 11.1)), PL2 and PL4.
- Cases T2 and T2 + half-wave.
- **PL1 > 118 °C** is a release blocker. Any visible deformation at the recess or the pocket floor is a fail.

**Regeneration list additions (after the freeze):**
- Title-block material note: "SABIC LEXAN™ Copolymer EXL9330S, colour TBD (UL E45329 / E207780, V-0 0.8 mm ALL)".
- Draft angles per point 3.
- Fallback C as a CSV switch (`fbc_enable`), off by default.

### 14.14 Option D: metal can around R_S + TCO1, printed enclosure; costs of A / C / D / E (v1.6)

Input: the lead's request on #4 (after v1.5), costing one more option
before going to Stefan. Source row: electronics' round 7
(`hw/g2a-parts` @ `9ea32a5`, `hardware/power/round7.out.md` §1). The worst
in-scope row is **T2 + half-wave** (b2 + half-wave clearing, also the JOINT
row): **T_S plateau 207.7 °C**, PL1 117.6 °C at ratio 0.446, T_a 45 °C.
**Everything here is an estimate [E]; nothing is quoted, ordered or
measured.**

**1. The can (geometry proposal; a board part, electronics owns it).**
- **Material:** 0.4 mm **tin-plated steel** (solderable). Aluminium is not solderable to the board, so it would need a screw or clip, which is worse.
- **Inside:** bright (as-plated, ε ≈ 0.1 [est]), not blackened. A black interior couples R_S to the can and makes the can hotter.
- **Clearance:** 1.0 mm air to the sleeved R_S + TCO1 envelope in y and z, and 0.6 mm in x.
- **Outer box:** x +6.5 … +29.5, y +32.1 … +49.9, z 4.2 … 17.6.
  - It is open on the board face and soldered on a **continuous ring** to a ground pour (C).
  - R_S and TCO1 leads leave through notches at board level in the two end walls.
- **Construction:** a fence + lid pair (two-piece), so R_S and TCO1 can be inspected and reworked.
- **Crowbar:** not included.
  - It is on the front, under the panel, ≤ 3.85 mm, under the FFC tail (O29), and heats only while firing.
  - A second front can of ≤ 3.5 mm over x −13 … +10, y +31 … +42 would sit under the FFC; not recommended.

**2. (a) Can surface and PL1–4 for the worst row [E].**

Model: the same quasi-steady ratio method as electronics, with T_S taken as
given (their adiabatic bound), so the can doesn't raise T_S in the bound.
- **R_S → can:** air 1.0–1.5 mm plus radiation, over ≈ 900 mm² (R_S + TCO1 surface).
- **Can → board:** spreading into the ground pour through the solder ring, plus the rest of the board to room. R_board 13–40 K/W [E]; this is the term that matters most.
- **Can → internal air:** h ≈ 8 W/m²K over ≈ 1500 mm².
- **Can top → top wall:** 2.4 mm air (was 3.8 mm to the R_S sleeve); can outside ε 0.1. Then the wall, then h_out 12.
- PL1 is scaled to electronics' basis (× 1.023, as in §14.13).

| Case | R_S→can / can→room (K/W) | Can surface | PL1 (2.2 mm wall) | PL4 (outer) | PL1 (3.0 mm wall, face kept, gap 1.6) |
|---|---|---|---|---|---|
| Optimistic: full solder ring, R_board 13, bright inside | 44 / 11 | **78 °C** | **64 °C** | 62 °C | 67 °C |
| Mid: ring, R_board 20, bright inside | 44 / 16 | **89 °C** | **70 °C** | 67 °C | 74 °C |
| Pessimistic: tabs only, R_board 40, black inside | 27 / 27 | **126 °C** | **91 °C** | 85 °C | 99 °C |
| No credit (can = T_S, e.g. a poor solder joint) | — | 208 °C | **137 °C** | — | 154 °C |
| Today, for reference (v1.4 shield, no can) | — | — | 117.6 °C | — | — |

- **PL2** (plate side): the can bottom is 3.2 mm above the pocket floor inside the pocket, but only **1.2 mm** above the plate face where the can runs past the pocket (y +32.1 … +37 and +49 … +49.9). Fix: extend the pocket to y +31.6 … +50.4 if the plate outline allows [CAD-check]. Then PL2 ≈ PL1 [E].
- **PL3:** J2 housing, unchanged (lead path; electronics).
- **What D does and doesn't do:**
  - It **only helps when the can is well heat-sunk into the board**. With no credit it is *worse* than today, because the can's outer face is 1.4 mm closer to the wall.
  - It moves fault heat into the board: in the mid case, ≈ 80 % of the R_S heat goes into the ground pour [E]. That warms nearby parts (C_bulk, EDLC, main bridge) during a fault. The sensor tab is about 80 mm away.
  - It changes electronics' TCO1 model. TCO1 sits in hotter air inside the can, which helps it open but changes X_open, τ_T and the 0.90–0.95 coupling bounds. **Round 7 would need re-running, and P-RS (f)/(g) re-measuring with the can.**
  - Flame containment by the can is plausible: closed steel box, small lead notches, FR-4 floor. But it is **not a rated fire enclosure, and no claim is made**. Whether the plastic can then drop the V-0 requirement is a Q-E21 / lead decision. The main bridge, C_bulk and LMR are still inside the plastic.

**3. (b) Printable materials (maker data retrieved 2026-12-11).**

| Material (maker, process) | Flammability evidence | Rated as printed? | HDT 0.45 MPa | Limit HDT − 15 (5 K margin) | With D, mid / pessimistic PL1 | Verdict |
|---|---|---|---|---|---|---|
| **Formlabs Flame Retardant Resin** (SLA, grey) | UL 94 **V-0 at 3 mm**, V-1 at 2.5, HB at 1.5; UL **Blue Card**; FAR 25.853 | **Yes** (Blue Card = printed AM material) | 111 °C | 96 (≤ 91) | 74 / 99 (3 mm walls, face kept); 70 / 92 (face +1.6 mm) | Only printed material with UL 94 as printed. **Needs 3.0 mm walls** (V-0 not rated thinner). Passes only in the mid case. No RTI published |
| **3DXTech Firewire FR PC-ABS** (FDM, black listed) | UL 94 V-0 at 1.5 mm "**(*Base Resin)**" | **No** (resin only; no filament UL file) | 125 °C | 110 (≤ 105) | 70 / 91 (2.2 mm walls) | Passes even in the pessimistic case. Evidence is resin-only. No RTI. Black only |
| **Polymaker PolyMax PC-FR** (FDM) | V-0 per IEC 60695-11-10 method B, third-party test (SGS-CSTC); thickness not on the page | **No UL file** (test report only) | 110 °C | 95 (≤ 90) | 70 / 91 | Mid only. Weakest evidence |
| **Stratasys ULTEM™ 9085** (FDM, F900/Fortus; natural, black) | FAR 25.853 12 s vertical burn at **1.1 mm, printed**: self-extinguishing, no drips. No UL 94 line in the Stratasys MDS. SABIC's finder lists no UL rows for 9085 resin | **No UL 94** (aerospace vertical burn only) | **178 °C printed** (MDS Table 3) | 163 (≤ 158) | Not needed: **117.6 with today's shield, no can**; 137 even with D and no credit | Thermal margin large. Flammability evidence is not UL 94 |

Sources:
- Formlabs FR: <https://formlabs.com/products/flame-retardant-resin/>; TDS <https://formlabs-media.formlabs.com/datasheets/2301750-TDS-ENUS-0_1.pdf>.
- 3DXTech Firewire FR PC-ABS: <https://www.3dxtech.com/products/firewire-r-fr-pc-abs>; TDS v3 <https://cdn.shopify.com/s/files/1/0625/4185/6821/files/FIREWIRE_FR_PCABS_TDS_v3.pdf?v=1723942765>.
- Polymaker PolyMax PC-FR: <https://us.polymaker.com/products/polymax-pc-fr>.
- Stratasys ULTEM 9085: MDS <https://www.stratasys.com/contentassets/264560ca109a4876a3761fde68c3ab5e/mds_fdm_ultem9085_0426a.pdf?v=498f6c>.
- **No printed material publishes an RTI**, so the ruled RTI ≥ 120 °C can't be shown on paper for any of them. That needs the lead's acceptance for prototypes.

**This adds option E:** print the body and plate in **Stratasys ULTEM 9085** through a Stratasys-certified service (F900).
- No can and no board change; keep the v1.4 shield.
- HDT margin ≈ 45 K over the ruled limit.
- The gap is UL 94 evidence. Only the FAR 25.853 vertical burn at 1.1 mm (printed) is published, so it needs the lead's / Q-E21's acceptance as prototype evidence.

**4. (c) Fit of the can in the current envelope.**
- **Top wall:** 2.4 mm air to the inner face (was 3.8 mm to the sleeve). Already in the numbers above. No outline change at 2.2 mm walls.
- **Box-screw head seat:** x ≤ 5.5, so the can at x ≥ 6.5 has 1.0 mm. **Tight, [CAD-check].**
- **Plate pocket:** extend to y +31.6 … +50.4 (x +6 … +30 unchanged), or accept 1.2 mm air under the can's two edge bands [CAD-check against the plate outline].
- **C_bulk** (x +27 … +51.8, y +20.5 … +30.5) sits 1.6 mm below the can's lower wall at x 27 … 29.5. Move it ≥ 1.5 mm down or right, or accept a ~90 °C metal face near an electrolytic during a fault. Electronics' call.
- **Main bridge** (x +32 … +40): 2.5 mm from the can ✓.
- **No-rib band** y +30.5 … +33.5: unchanged. The can is a board part, not a rib.
- **Formlabs FR route:** needs 3.0 mm walls.
  - With the 109 mm face kept, the inner face moves in 0.8 mm (air 1.6 mm, PL1 +4 K) and the panel/board clearances shrink by 0.8 mm per side [CAD-check].
  - Or the face grows to 110.6 mm, which is a UX change and needs review.
- **Antenna and sensor keep-outs:** unaffected (the can is ≥ 50 mm from both).

**5. (d) Rough costs [E; USD, no quotes, order nothing].**

| Option | What is bought | Tooling / one-off | Per set (body + plate) | 2 sets | 10 sets | Lead time [E] | Other changes |
|---|---|---|---|---|---|---|---|
| **A. EXL9330S rapid-tool moulding (Protolabs-class)** | Two aluminium tools (body with lifters/side actions for the latches; plate), resin | $9k–20k (body $6k–14k, plate $3k–6k); customer-supplied resin likely (non-stock grade) +$0.3k–1k; each design change $0.5k–3k | $10–30 | **≈ $10k–21k** | **≈ $10k–21k** | 3–6 weeks after design freeze | None on the board. The geometry must be frozen first |
| **C. Fallback C** (with A, or with FR6002 in the same tools) | 0.3 mm Al shields, laser cut | Recess in the tool (≈ $0 if designed in; $0.5k–1.5k as a later mod) | $5–20 | A + ≈ $50 | A + ≈ $200 | as A | R_S −0.5 mm and C_bulk move (electronics) |
| **D. Can + printed FR body** | Custom 0.4 mm tin-plated steel fence + lid (quick-turn sheet metal), printed bodies | Can flat pattern / small batch $100–400 | Can $10–40; print: PolyMax PC-FR or Firewire ≈ $5–15 material in-house (needs an enclosed PC-capable FDM printer), Formlabs FR ≈ $20–30 resin (needs a Form 3/4), or $80–200 via a service | **≈ $200–700** | **≈ $400–2k** | 1–3 weeks | Electronics re-layout (can ring, C_bulk), round-7 re-run, P-RS (f)/(g) with the can |
| **E. ULTEM 9085 FDM via a Stratasys-certified service** | Printed body + plate | None | $150–400 | **≈ $300–800** | **≈ $1.5k–4k** | 1–2 weeks | None; keep the v1.4 shield. Rough surface; natural (tan) or black |

Costs exclude engineering time and PCBs. Every figure is a planning
estimate from typical service pricing, not a quote. The Formlabs resin
price ($249 per 0.84 L, Form 4) is from the maker's page; the rest are [E].

**6. Recommendation (for the lead; not a decision).**
- **Lowest-risk cheap prototype route: E (ULTEM 9085 printed).**
  - It meets the thermal limit with ≈ 45 K margin and no board or model change.
  - It costs ≈ $300–800 for two sets.
  - The gap is UL 94 evidence (FAR 25.853 at 1.1 mm only).
- **D works only if the can's heat-sinking is real.** It needs a full solder ring to a ground pour, then electronics' re-model and a P-RS re-measure.
  - The no-credit case is worse than today.
  - Its printable materials either lack a UL file as printed (Firewire, PolyMax) or need 3 mm walls and pass only in the mid case (Formlabs FR).
  - It adds a board change and re-validation for a prototype-only benefit.
- **A (EXL9330S moulding) remains the production-representative route.** It is the only one whose material meets the ruling on paper. Its ≈ $10k–21k is mostly tooling, which can also serve production pilots if the geometry is frozen first.
- Whichever prototype route is chosen, **P-RS (g) on the actual prototype material** is still the gate (> 118 °C at PL1 blocks release).

### 14.15 Live-install prototype on Stefan's Bambu Lab X1 Carbon (v1.7)

**Decision being answered:** Stefan, on #4 (12 Dec 09:55 PT):

- Prototypes are printed on his own **Bambu Lab X1 Carbon** (X1C). He can't print ULTEM.
- Bench, form-fit and UX prototypes on a bench supply may be any FDM material (ASA or PETG).
- This section covers only the **live-install** prototype. It runs on real HVAC, so the R_S single-fault case applies.

**Basis:**

- Worst in-scope row: electronics' round 7 (`hw/g2a-parts` @ `9ea32a5`), T2 + half-wave. T_S 207.7 °C, T_a 45 °C, PL1 117.6 °C at ratio 0.446 [E, electronics' model].
- Ruled limits (Q-R7-1):
  - plastic limit = HDT (0.45 MPa) − 15 K;
  - margin line = limit − 5 K;
  - V-0 at the wall thickness used.

#### 14.15.1 X1C capability [cited]

Source: Bambu Lab X1 Carbon product/spec page, https://bambulab.com/en/x1, retrieved 12 Dec.

| Item | X1C |
|---|---|
| Hotend | All-metal, max 300 °C |
| Nozzle | Hardened steel (stated 50 HRC), standard fit |
| Bed | Max 120 °C |
| Chamber | Enclosed, **passive (no chamber heater)**. Bambu states up to 60 °C |
| Filled (CF/GF) filaments | Listed as "ideal" |
| Build volume | 256 × 256 × 256 mm [known spec]. The 109 × 109 × 29.4 body and the 104 mm plate fit with margin |

#### 14.15.2 Route 1: an FR filament for the whole body

Each limit below is HDT − 15; the margin line is the limit − 5.

| Grade | HDT 0.45 MPa | UL 94 evidence | Specimen | X1C printable | Limit / line | vs PL1 117.6 (today) | Source |
|---|---|---|---|---|---|---|---|
| **Bambu Lab PC FR** | **113 °C** (1.8 MPa: 108; Vicat 114; Tg 145) | **V-0** (UL 94-2023, both conditionings), lab report CTI A2240623890101 (Oct 2024). **Not** a UL Yellow/Blue Card | 128 × 12.9 × **3.3 mm**. Preparation (printed or moulded) **not stated**: "submitted by client". TDS mechanical/thermal specimens are **printed** (270 °C nozzle, 100 % infill) and **annealed/dried 80 °C 12 h** | **Yes**: nozzle 260–280, bed 90–110, chamber 45–60 °C, AMS/AMS HT OK | 98 / 93 | Fails by 24.6 K | TDS V1.0 https://cdn.shopify.com/s/files/1/0584/7236/6216/files/Bambu_PC_FR_Technical_Data_Sheet.pdf?v=1734509576 ; report https://store.bblcdn.com/s1/default/a7ac91acf11b41bea0883615f46ed557.pdf |
| **3DXTech Firewire FR PC-ABS** | **125 °C** (Tg 137) | V-0 at **1.5 mm, "(*Base Resin)"** | The rating is for **resin**. TDS mechanical specimens are printed (XY flat) | Probably [E]: enclosed-printer grade within X1C temperatures. Not verified on an X1C. **Black only** (a UX colour change) | 110 / 105 | Fails by 12.6 K | TDS v3 https://cdn.shopify.com/s/files/1/0625/4185/6821/files/FIREWIRE_FR_PCABS_TDS_v3.pdf?v=1723942765 |
| Polymaker PolyMax PC-FR | 110 °C (1.8: 107; Tg 115) | "UL94 V0" in the TDS. The web page cites an SGS-CSTC IEC 60695-11-10 method B V-0 test; thickness not stated | Not stated | **No**: the TDS asks for an enclosed chamber at 70–100 °C, and the X1C is passive at ≤ 60 °C | 95 / 90 | Fails | TDS V5.4 https://cdn.shopify.com/s/files/1/0548/7299/7945/files/PolyMax_PC_FR_TDS_EN_V5.4.pdf |
| 3DXTech Firewire FR-ABS | 95 °C (Tg 105) | V-0 at 1.5 mm, base resin | Resin | Yes [E] | 80 / 75 | Fails | TDS https://cdn.shopify.com/s/files/1/0625/4185/6821/files/FIREWIRE_FR_ABS_TDS_v3.pdf?v=1723942765 |
| Bambu PPS-CF | High (inherently FR) | Not pursued | — | **No**: the store page says "For X1E/H2 Series Printing Only" | — | — | Bambu store page |
| Bambu PAHT-CF, PET-CF, ABS-GF; any FR-ASA | — | Not FR (no FR-ASA grade found) | — | Yes | — | Excluded | — |

**Printed vs moulded, and anisotropy [E, with cited inputs]:**

- **HDT:** Bambu's 113 °C was measured on printed, annealed specimens, so it applies directly to an annealed printed part. Without annealing, the HDT is unknown and likely lower (amorphous PC relaxes stresses on annealing) [E]. **Annealing is therefore mandatory** for a live-install part (§14.15.6). The HDT is a flatwise load test on XY-printed bars. Keep the top wall over R_S free of structural load (no latch or boss there; it is not one today) so cross-layer creep does not matter.
- **Strength anisotropy** (Bambu TDS, printed):
  - tensile X-Y 60 MPa vs **Z 21 MPa** (35 %);
  - bending 90 vs 47 MPa.
- **Flammability:** a V-0 result at 3.3 mm does not carry to thinner sections; thinner is usually harder to pass. Layer seams and any infill voids can change the burning behaviour. For any live-install part:
  - print every wall solid: 100 % infill, and ≥ 3 perimeters;
  - don't use thin-walled honeycomb.
- **Firewire** has a 12 K higher HDT, but its V-0 is a resin rating, not a printed one. It is also black only, which needs a UX ruling.

**Route 1 verdict (calculated from cited HDTs and electronics' modelled PL1):**

- Required PL1/rise ratio, from (line − T_a) / (T_S − T_a) with a rise of 162.7 K:
  - PC FR: **≤ 0.295**;
  - Firewire FR PC-ABS: **≤ 0.369**.
- Fallback C (§14.13) reaches 0.379 [E], or about 0.367 with R_S moved −0.8 mm. That is PL1 104.7 °C against the Firewire line of 105: 0.3 K margin, with a board change.
- For PC FR without a can, about 8.3 mm of top-wall air is needed [E]. That means a 4.5 mm bump in the top wall (a UX change) or R_S down 4.5 mm (a board change).
- **Route 1 does not meet the ruled limits with margin.**

#### 14.15.3 Route 2: option D can + printed FR body

**Geometry** (`optd_*` in `base.csv`; modelled in `build.py` from v1.7):

- 0.4 mm tin-plated steel fence + lid around R_S + TCO1.
- Outer x **+7.5** … +29.5 (v1.7: moved +1.0, see below), y +32.1 … +49.9, z 4.2 … 17.6.
- Open face on the board back, soldered on a **continuous ring to a ground pour**.
- The plate pocket extends to y +31.6 … +50.4 (x +6 … +30, 2.0 deep, floor 1.0).
- The v1.4 aluminium top-wall shield is **not** used with the can: the can is the shield.

**Thermal [E]:**

- Model inputs:
  - T_S 207.7 °C;
  - R_S → can 44 K/W (bright, tin-plated interior);
  - can → internal air 83 K/W, in parallel with R_board (can → board);
  - top-wall air 2.4 mm, wall 2.2 mm, h_out 12 W/m²K;
  - the round-7 calibration ×1.023 (r1·cal = 0.566), as in §14.14.
- This is a lumped estimate, not a simulation and not a measurement.
- Margin lines in the last two columns: PC FR 93 °C, Firewire 105 °C.

| Can interior | R_board (K/W) | Can (°C) | PL1 (°C) | PL4 (°C) | PC FR (line 93) | Firewire (line 105) |
|---|---|---|---|---|---|---|
| Bright | 13 | 78 | 64 | 62 | Pass, 29 K | Pass |
| Bright | 20 | 89 | 70 | 67 | Pass, 23 K | Pass |
| Bright | 30 | 99 | 76 | 72 | Pass, 17 K | Pass |
| Bright | 40 | 107 | 80 | 76 | Pass, 13 K | Pass |
| Bright | **60** | 117 | **86** | 81 | **Pass, 7 K** | Pass |
| Bright | none (tabs only, free-standing) | 152 | **105** | 98 | **Fail** | 0 K, fail on margin |
| Black | 40 | 126 | 91 | 85 | Pass, 2 K (not robust) | Pass |
| Black | 60 | 136 | 97 | 91 | Fail | Pass |
| Black | none | 167 | 114 | 106 | Fail | Fail |

**The solder ring is the design, not a detail:**

- A free-standing can, or one held by the body, makes PL1 *worse* than the bright, sunk case. With no credit for the can at all, PL1 is 137 °C (§14.14).
- Requirement: **R_board ≤ 60 K/W** (`optd_rboard_max`) and a **bright (tin-plated, not blackened) interior**.
- A continuous fence ring (perimeter ≈ 80 mm) on a ground pour of ≥ 1 oz copper, with stitching vias, is expected to reach about 13–40 K/W [E]. It is unverified, so electronics should confirm it in the round-7 re-run.
- The heat sunk into the board raises nearby board temperatures during the fault: C_bulk (about 1.6 mm below the fence), the EDLC slot (y ≤ +15) and TCO1's coupling. These need electronics' re-run.

**Clearances** (nominal; v1.8 values are [CAD-check] from `out/P40/P40_report.json` unless marked otherwise):

| Pair | Nominal | Note |
|---|---|---|
| Can lid → top-wall inner face | 2.4 mm [CAD-check] | The PL1 path; vents in the top wall at x +9, +15, +21, +27 sit over the can |
| Can bottom edge → plate | 1.3 mm [CAD-check] (diagonal at the pocket edge y +31.6); **2.2 mm** to the pocket floor (v1.8: the floor is now 2.0 mm thick for O31; it was 3.2 mm of air) | PL2 rises slightly [E]; TH4 measures it |
| Can → box-screw head | 3.0 nominal [CAD-check]; **1.0 worst case** [calculated] (head Ø 9 [est] at +2 mm slot travel → x 6.5) | v1.7 moved the can x0 from 6.5 to 7.5. At 6.5 the worst case was 0 mm: a grounded can touching a possibly earthed box screw would tie circuit ground to earth. Electronics to confirm the earthing intent (O30) |
| Sleeved group → can inner face | 1.0 mm minimum [CAD-check] (1.1 in x) | Electronics to confirm creepage from the R_S/TCO1 pads to the ring |
| Can → terminal board | 1.1 mm [CAD-check] (board top y +31, can y0 +32.1) | FR-4, no plastic part |
| Can → pogo contact zone | 2.1 mm [CAD-check] | Pogo barrels are metal on the board; no plastic |

#### 14.15.4 Board changes needed for route 2 (flagged to the lead; not made)

1. **Can footprint:** fence x +7.5 … +29.5, y +32.1 … +49.9 on the board back, with a continuous solder ring to a ground pour and stitching vias. Two-piece (fence + removable lid) is preferred, for rework and for inspecting TCO1.
2. **R_board ≤ 60 K/W**, shown in the round-7 re-run.
3. **C_bulk** ≥ 1.6 mm clear of the fence (v1.6 noted a ≈ 1.5 mm move).
4. **Parts inside the can:** R_S, TCO1 and their pads only, unless electronics shows otherwise. Creepage from R_S and TCO1 to the ring.
5. **Earthing:** confirm whether circuit ground may touch the electrical box. If not, ≥ 1.0 mm from the box-screw head is the minimum (this layout gives 1.0 worst case).
6. **Round-7 re-run with the can:** TCO1 trip time inside the can (internal air will be hotter, so TCO1 should trip sooner), C_bulk, EDLC, and PL1/PL4.
7. **Can part:** I know of no off-the-shelf board-level shield 13.4 mm tall. Electronics to search authorised distributors (e.g. Harwin, Laird/DuPont, Würth) under the sourcing rule. Otherwise use a custom two-piece can from a sheet-metal service with a drawing (tin-plated steel 0.4 mm). This is an exception to note under the sourcing rule only if no named maker's part fits.

#### 14.15.5 V-0 evidence gap (accepted for the 2 prototypes only, with conditions)

**v1.8, the lead's ruling (#4 7657109119):** accepted for the two live-install prototypes only.

**Condition 1: walls within 15 mm of the can are ≥ 2.0 mm, or as thick as the geometry allows.** [CAD-check] rules in `P40_report.json`:

| Wall within 15 mm of the can | Thickness | Status |
|---|---|---|
| Body top wall over the can | 2.2 mm | ≥ 2.0 pass |
| Plate pocket floor under the can | **2.0 mm** (pocket cut 1.0 instead of 2.0 when `optd_enable`) | ≥ 2.0 pass |
| Front wall above the panel, x can ±15, from the panel top to the top wall (`FrontPadCan`, 0.8 mm inward pad on the 1.2 mm front) | 2.0 mm; pad to panel 0.3 mm | ≥ 2.0 pass |
| Top-right screw boss (44.3, 36), 12.3 mm from the can | solid Ø 5 | pass |
| **Bezel strip on the cover glass** (y ≈ 36.1 … 44.6, in front of the panel) | **1.2 mm, the minimum, geometry-limited** | The panel and board sit between it and the can. Raising it to 2.0 mm would need front_t 2.0 everywhere: +0.8 mm of depth and a deeper bezel step, which is a UX call. Not proposed |
| Body right side wall | 2.2 mm, 22.8 mm from the can | Outside 15 mm |

**Condition 2: TH4 is a gate.** No live install until TH4 passes (§12), and Stefan approves each install.

**Condition 3: disclosure.** The prototype label and `mechanical/README.md` carry: **"PROTOTYPE, NOT FLAME-RATED. Printed PC FR; V-0 evidence is for a 3.3 mm lab specimen only. Live install only after TH4 passes and with Stefan's approval."** The label is applied to the back of the plate and the inside of the body (a printed or laser-marked label; the text is the requirement).

**v1.7 analysis (kept):**

- **Walls (v1.7 values; see the table above for v1.8):**
  - body side and top walls 2.2 mm;
  - front lip and chamber walls 1.2 mm;
  - baffle 1.5 mm;
  - plate pocket floor 1.0 mm.
- **Evidence for Bambu PC FR:**
  - V-0 at **3.3 mm** only;
  - a lab report, not a UL card;
  - specimen preparation not stated.
- **Not proposed:** thickening the top wall over the can to 3.3 mm. It would cut the 2.4 mm air (PL1 up about 4 K per 0.8 mm [E], §14.13), or need a deeper body.
- **Mitigation:**
  - the steel can encloses the only credible fault-ignition source (R_S + TCO1);
  - the plastic sees only the can surface, at ≤ 86 °C modelled;
  - the board is FR-4.
- **Not claimed:** any flammability rating for the printed body at its wall thicknesses, any rating of the product, or any listing.
- **Production:** the material stays the moulded EXL9330S (§14.13).

#### 14.15.6 X1C printability: face body and wall plate [E unless cited]

**Settings** (Bambu PC FR TDS [cited] plus my process plan [E]):

| Item | Setting |
|---|---|
| Nozzle | Stock hardened steel 0.4 mm. PC FR is unfilled, so no abrasion issue. Line width 0.42 mm, layer 0.2 mm (0.12 mm for the face skin, optional) |
| Temperatures | Nozzle 270 °C, bed 100–110 °C [TDS ranges]. Chamber: pre-heat ≈ 10 min with the bed at temperature and the door and lid closed, to about 45–60 °C (passive). Aux fan off; part fan 0–30 % (TDS 0–60 %) |
| Bed | Textured PEI + glue (TDS), plus a 5 mm brim. The 109 mm square body has about 66 cm² of first-layer area (face minus window) and sharp corners: a high warp risk for PC. Add **corner mouse-ears** if the brim alone lifts |
| Drying | 80 °C 8 h in a dryer, or 90–100 °C 12 h on the X1 bed (TDS). Print from an AMS HT or dry box at RH < 20 %. Wet PC bubbles and loses strength and finish |
| Orientation | Body **face-down**: the window and bezel lip are the first layers (1.2 mm = 6 layers), with no overhang. The face takes the textured-PEI finish (or smooth PEI + glue for gloss). **v1.8 correction:** the plate prints **wall side down** (the flat back on the bed; the pocket opens upward), so the 2.0 mm pocket floor is 10 solid layers on the bed and no support is needed. `P40_back_plate_X1C.*` is exported in that orientation. It is byte-identical to `P40_WallPlate.stl` because the model already has the wall face at z = 0 |
| Thin walls | 1.2 mm walls = 3 lines at 0.42 mm (OK). **0.8–1.0 mm** = 2 lines plus a gap: avoid, and keep everything at ≥ 1.2 mm (`fdm_min_wall` already 1.2). v1.8: no 1.0 mm section is left; the plate pocket floor is 2.0 mm |
| Bridges | The **chamber rear wall** is a ≈ 42 mm horizontal span at the top of a face-down print. PC FR bridges ≈ 40 mm (TDS), so this is marginal. Add a centre rib (two ≈ 20 mm spans) at the freeze, or use supports. Top-wall vent slots are vertical in print: no issue |
| Bezel and window | Elephant-foot compensation ≈ 0.15 mm on the first layer, so the window edge stays square. Window size tolerance about ±0.2 mm [E] |
| Shrink | PC shrink plus anneal is about 0.5–0.7 % [E]: 0.4–0.6 mm over the 82 mm panel pocket, against a 0.3 mm/side clearance. **Scale XY by ≈ +0.6 %** (`x1c_xy_comp`) and set it from coupon F11. **ASA/PETG fit results do not transfer to PC FR** |
| Latches | Side snap latches flex in z (print direction), across layers at 35 % of XY strength. For the live-install unit, use the **underside security screw** as the primary retention and treat the printed latches as locators. Or turn the latch beam so it flexes in XY. Latch geometry is not yet modelled (§11) |
| **Anneal (mandatory)** | 90 °C, 6 h (TDS 85–100 °C, 6–12 h) in a **forced-air oven** with a slow cool. Body face-down on a flat aluminium plate, with a printed PC FR (or aluminium) plug in the panel pocket to hold the square. Measure before and after (F12). The X1C bed can't anneal a closed box evenly. A filament dryer usually tops out below 85 °C [E] |

**Bench / form-fit / UX bodies:**

- ASA or PETG, at Stefan's choice.
- Light colour.
- Same CAD.
- No R_S fault test in them.

#### 14.15.7 Recommendation and costs

**Recommend route 2:**

- Option D can, soldered on a ring to a ground pour (O30).
- Body and plate in **Bambu PC FR**, annealed, printed on the X1C.
- Colour: white or light grey, if stocked. **v1.8 stock check** (us.store.bambulab.com/products/pc-fr, product JSON-LD, read 12 Dec): Black (63100) **InStock**; White (63101) **OutOfStock**; Gray (63102) **OutOfStock**; $32.99 per 1 kg. **UX rules on colour:** wait for white, or print black. Thermal note: black has higher emissivity on the outside, which is neutral to slightly helpful, but the face reads hotter in sunlight [E]. Whether the 3.3 mm V-0 report covers all three colours is **unverified**.
- Alternate: **3DXTech Firewire FR PC-ABS** (HDT 125 °C) if the lead prefers the extra temperature margin over printed-specimen V-0 evidence. It is black only, so it needs UX.

Route 1 alone is not recommended.

| Item | Route 2 (recommended) [E] | Route A (EXL9330S rapid tool) [E, §14.14] |
|---|---|---|
| Material | 1 kg Bambu PC FR ≈ $33–55 (store price seen 12 Dec), enough for about 8–10 sets incl. coupons. ≈ 100 g/set incl. brim | Included |
| Can | Custom two-piece 0.4 mm tinplate from a sheet-metal service ≈ $10–40 per can at qty 2–5, plus setup ≈ $50–150 | Not needed |
| Anneal oven | ≈ $150–300 if Stefan has none | — |
| Board | Layout effort only (board not yet fabricated) | — |
| **Total for 2 live-install sets** | **≈ $100–400**, plus Stefan's print time | **≈ $10k–21k** |

#### 14.15.8 CAD regeneration status (v1.8: regenerated)

**Run:** builder.mi, FreeCAD 1.0.2 headless in Docker, `--network none`. `CANDIDATES=P40`, `source_rev` **`319d520`** (build.py from `c00d781`; run.sh/runtime image in `028e9eb`/`319d520`). Outputs committed in `mechanical/out/P40/`, plus `out/run.log`, `out/SHA256SUMS` and `out/summary.json`.

**Method (low-disk variant).** Builder.mi had too little free disk for the pinned 4.5 GB image. Other teams' jobs filled the disk to 100 % during one build attempt; I removed only my own image.

- I loop-mounted the same AppImage the Dockerfile pins (FreeCAD 1.0.2 conda py311, SHA-256 `e00be00a…4f61` verified) read-only.
- `FC_MOUNT=/mnt/fc102 ./run.sh` then uses `docker/Dockerfile.runtime`: the same Ubuntu 24.04 base digest, with libgl1 and libglib2.0-0.
- The FreeCAD binaries are identical to the full image's; only the packaging differs.
- Afterwards I removed the mount, the AppImage, the clone and the runtime image (builder.mi at 4.8 GB free afterwards).

**Results [CAD-check], nominal geometry only** (`P40_report.json`, `pass: true`):

| Check | Result |
|---|---|
| Interference (real parts + keepouts, allow-list) | none |
| Detector control | fires (210 mm³ overlap) |
| Parametric smoke (front_t +1 → depth 29.4 → 30.4 → 29.4) | pass |
| STEP round trip | 9/9 solids, volume 122 196.5 mm³, rel err 2e-15 |
| Can → Body air | 2.4 (≥ 2.0) |
| Can → WallPlate air | 1.3 (≥ 1.0) |
| Can → screw heads | 3.0 (≥ 1.0) |
| Sleeved group → can inner face | 1.0 (≥ 1.0, **no margin**: electronics' sleeve OD drives it) |
| O31 walls ≤ 15 mm from the can | top wall 2.2, plate floor 2.0, front pad 2.0 (all ≥ 2.0); bezel strip 1.2 (minimum, geometry-limited) |
| Front pad → panel | 0.3 (≥ 0.2) |
| Bezel lip over cover-glass border (min of sides/top/bottom) | 2.45 (≥ 1.0) |
| Antenna keepout to metal | panel 0.3 (as before, reconciled in §14.7), screw heads 18.0 |
| Nest base cover | all bases covered, ≥ 12.5 mm margin; trim plates not covered (ruled) |
| X1C meshes | face body 109 × 109 × 29.4, 2232 facets; back plate 104 × 104 × 3.0, 1096 facets. Both solid, manifold, free of self-intersections, fit 256 mm |
| UX face target ≤ 100 | 109: fails, informational (P40 is the ruled panel) |

**Files** (`out/P40/`):

- `thermostat_P40.FCStd`, native;
- `P40_assembly.step` (9 solids incl. RS_Group and RS_Can), `P40_Body.step`, `P40_WallPlate.step`;
- `P40_Body.stl`, `P40_WallPlate.stl` (model orientation);
- **`P40_face_body_X1C.stl/.3mf`** (rotated 180° about x, face on the bed) and **`P40_back_plate_X1C.stl/.3mf`** (wall side on the bed), in mm. Slicer scale `x1c_xy_comp` (+0.6 % XY [E]) is **not** baked in; set it in Bambu Studio from coupon F11;
- SVGs: front, section A-A, **section B-B (R_S/can)**, wall plate with Nest overlay, board interface (with the can outline), exploded and assembled iso;
- `P40_report.json`.

**Scope limits:**

- This is a **pre-freeze skeleton plus the R_S group and can**: `Cell15F` is still the old 15 F placeholder. The EDLC slot, S31 module and panel-stack details wait for the contract freeze.
- P35 and P40U outputs are still from `4b6ab0c`.
- No latch, draft or fillet geometry (§11), so the X1C meshes are for **fit coupons and form checks**. They are not yet a live-install print. The live-install print needs the frozen board plus the latch, screw and pinhole details.
- Nothing has been printed, fitted or heated. Fit (F11, F12) and temperature (TH4) remain [physical] and not done.

### 14.16 PIR option S, F3 and the ID mockup renders (v1.9)

> **Superseded in part by §14.17 (v2.0, CR-3):** the PIR is removed. §14.16.1 (option S) and the PIR rules no longer apply; the C bottom bevel is back to 1.2. §14.16.2 (other C edges, O31 walls) and the render pipeline still apply.

Inputs: lead rulings #4 7658836547 (render A/B/C/D; D is a single "production
concept" frame; A-ghost dropped), electronics #4 7659108237 (EKMB1207112
envelope, black lens), round 13 #3 7659126132 (≥ 1.0 mm exposed at worst
case, ≤ 3.0 mm proud; F6 ±31), the option S ruling #3 7659249556, and the UX
brief `docs/ux-id-render-brief.md` on `ux/g2a-wake` @ 2a1ca12.

#### 14.16.1 PIR exposure (option S)

**Stack** (z from the wall plane; heights above the board front from
electronics' envelope):

| Item | z | Source |
|---|---|---|
| Board front | 19.20 | F13 [CAD] |
| Spacer 1.25 ± 0.05 | 20.45 | option S ruling |
| Shoulder (Ø10.4, 5.8 high) | 26.25 | electronics' envelope |
| Lens Ø9.3 → Ø9.0 at 9.9 | 30.35 | electronics' envelope |
| **Lens apex (10.9)** | **31.35** | electronics' envelope |
| Chin face (flat) | 29.40 | F13 [CAD] |
| **Nominal exposure** | **1.95** | [calculated]; CAD bbox 1.95 [CAD-check] |

**My boss-tip-to-face tolerance: ±0.40 mm [E]**, replacing the ±0.3
placeholder. It sits inside the lead's ±0.50 allowance. Arithmetic sum, not
RSS, because it's a two-part prototype:

| Contributor | ± mm | Basis |
|---|---|---|
| X1C Z accuracy over the 29.4 body height (PC FR) | 0.15 | [E] FDM, 0.2 mm layers |
| Anneal shrink in Z (§14.15.6) | 0.05 | [E]; coupon F11 measures it |
| Boss tip flatness, the board's seat | 0.05 | [E] |
| Screw seating, board on the boss | 0.05 | [E] |
| Chin face flatness at the PIR (bed side) | 0.10 | [E] textured PEI |
| **Sum** | **0.40** | [E] |

The electronics share of −0.25 / +0.35 is the lead's 1.20 / 2.80 minus
±0.50. It covers the spacer and the PIR's own height tolerance, which
electronics hold; I could not retrieve the PIR's height tolerance from
Panasonic.

**Worst-case exposure: 1.95 − 0.25 − 0.40 = 1.30 mm, and 1.95 + 0.35 + 0.40 =
2.70 mm** [calculated]. Both are inside 1.0–3.0. The margin is 0.30 at the
low end and 0.30 at the high end. The FDM numbers are [E]. **F10 measures
them**, and coupon F11 measures Z shrink.

**Countersink** (45°, Ø15.6 at the face, down to Ø13.2 at the chin inner
face z 28.2) [calculated; CAD-check values from `out/P40*/…_report.json`]:

- The lens radius at z 28.2 is ≈ 4.58, against a countersink radius of 6.6.
  That leaves ≈ 2.0 radial, so the 45° cone doesn't clip the lens field
  above the face. Bench P-PIR1 decides whether to narrow it to a straight
  bore.
- PIR to body, minimum: **0.75** [CAD-check] (rule ≥ 0.3).
- Ligament from the countersink to the bottom face edge, at the face:
  **0.65** on A/B and **0.35** on C [calculated] (rule ≥ 0.3). On A/B the
  countersink edge is 0.65 from the bottom edge (y −53.85 against −54.5).
- From the countersink to the window's bottom edge: **3.16** [calculated]
  (rule ≥ 2.0).
- **ALS** at (−31, −46.05): a Ø3 window, mirrored on the PIR's y. The brief
  said about −47, so **electronics should confirm ALS y**. On B/C a flush
  dark light pipe is shown for render purposes only; its maker part belongs
  to electronics. **SW1 pinhole** is at x −32 on the underside (unchanged).

#### 14.16.2 F3: variant C edges against the O31 walls and the plate fit

| Feature | Brief | v1.9 CAD | Why [calculated] |
|---|---|---|---|
| Front perimeter bevel | 1.2 × 45° | **1.2 on top and sides; 0.3 at the bottom edge** (a ruled loft, about 14° along the bottom) | The countersink is 0.65 from the bottom edge. A 45° bevel c leaves a ligament of 0.65 − c, so **c ≤ 0.35 keeps ≥ 0.3**. Options for UX: 0.6 uniform (knife edge), move the PIR up (an electronics change), or accept a scallop in the bevel |
| Top-front corner wall | — | 2.12 normal to the chamfer | (2.2 + 2.0 − 1.2)/√2 ≥ 2.0: O31 met on the top wall over the can |
| Window step chamfer | 0.6 × 45° | 0.6 | The bezel strip is 1.2; a chamfer doesn't reduce the minimum below O31's geometry-limited 1.2 |
| Rear reveal | 0.5 × 1.5 | **0.2 × 1.5** | 2.2 − 0.5 = 1.7 < 2.0 within 15 mm of the can (**O31**). 2.2 − 0.2 = 2.0 meets it. A moulded production body may use 0.5 |
| Plan corners | R4 out / R1.8 in | **R4 out / R0.5 in** | The contract board is square at ±51.8, and the cavity is ±52.3. An R1.8 inner corner clips the board corner (0.005 mm³ [CAD-check]). R0.5 clears it, and the corner wall gets thicker (≥ 2.2). The inside corner isn't visible |
| Plate corners | R1.5 | R1.5 | Plate to body, minimum **0.3** [CAD-check] (rule ≥ 0.2) |

All of these are in `P40_C` and pass the checks. P40 (variant A) is unchanged
except for the PIR, ALS and countersink.

#### 14.16.3 CAD regeneration (v1.9)

- **Source:** `mech/g2a-concept` @ **4040834**. FreeCAD 1.0.2 (the same
  SHA-256-verified AppImage, loop-mounted read-only), headless in Docker on
  builder.mi. Outputs committed in **e10d554**.
- **Candidates:**
  - `P40`, the engineering baseline: PIR enabled.
  - `P40_B`, `P40_C`, `P40_D`: **ID variants**, computed (non-parametric)
    bodies built on the P40 skeleton for the renders.
  - P35 and P40U are retired and were not rerun.
- **Results (all four):**
  - no interference;
  - detector control fires;
  - every rule passes except the known UX face target (109 > 100);
  - STEP round trip OK;
  - X1C meshes manifold.
- **PIR rules:** nominal 1.95 / CAD 1.95; worst case 1.30 / 2.70; clearance
  0.75; ligament 0.65 (C 0.35); 3.16 below the window.
- **New drawing:** `P40*_section_CC_PIR.svg`, a section through the PIR
  showing the spacer, the countersink and the exposure.
- **Variant D** is render-only geometry, not mechanically checked beyond
  the interference run:
  - 107 mm glass in a pocket with a 0.1 mm film;
  - underside PIR port Ø10;
  - no chin slots or front ALS.
  - It needs a board change (PIR on the underside), which is not proposed.
- **Two fixes during the run:**
  1. BoundBox on lofted bodies was loose (0.2 mm), so the CAD exposure rule
     now uses `optimalBoundingBox`.
  2. The cavity inner radius, as above.

#### 14.16.4 Renders (for UX review, then Stefan)

- **Tooling:** Blender **4.2.23 LTS**, Cycles CPU, headless in Docker on
  builder.mi.
  - The tarball's SHA-256 was checked against the mirror's
    `blender-4.2.23.sha256`. download.blender.org sat behind a bot check, so
    I used the OCF mirror with the official checksum file.
  - Scripts: `mechanical/renders/{render.py,run_renders.sh,Dockerfile}`.
- **Meshes:** the CAD @ 4040834 render STLs (`out/*/render/`, not
  committed).
- **Screen art:** the UX mocks `docs/ux-id/screen-home-{sp-c,mi-f}.png` @
  2a1ca12.
- **Brightness:** screen white is calibrated per scene from a wall pre-pass
  (brief §5): 4× the wall by day and 1.2× in the evening.
- **Caption:** every frame carries "Render from CAD … Not a photo or a
  prototype."

| File | View |
|---|---|
| `mechanical/renders/A_front34_lit.png`, `A_front34_dark.png` | A: front 3/4 (yaw 30°, +10°), lit and dark |
| `A_side.png` | A: orthographic side, 109 face, 29.4 deep, lens tip 31.35 (1.95 proud) |
| `A_chin.png` | A: chin close-up (30° below, 20° yaw) |
| `B_front34_lit.png`, `B_chin.png` | B: quiet chin |
| `C_front34_lit.png`, `C_front34_dark.png`, `C_side.png`, `C_chin.png` | C: softened edges |
| `C_wall_MI.png` | C at Mercer Island (°F), day, beside a 69.9 × 114.3 switch plate |
| `C_wall_SP.png`, `C_wall_SP_evening.png` | C at Sun Peaks (°C), day and evening |
| `D_front34_lit.png` | D: production concept (full-bleed glass) |
| `contact_sheet.png` | All 14 |

**Render departures from the brief** [for UX]:

- The evening lamp colour is rendered part white-balanced (3400 K rather
  than 2700 K), as a phone camera would. At 2700 K the frame was saturated
  orange.
- C's bottom bevel, reveal and inside radius follow §14.16.2, not the
  brief's values.
- The PIR lens Fresnel pattern is a procedural ring bump, not the
  Panasonic facet layout.

The renders show form, scale and finish intent only. They say nothing
about fit, print quality, PIR field or thermal behaviour.

### 14.17 CR-3: radar W1F radome, ABS-P and UX Q-ID-R1/R2 (v2.0)

Inputs: CR-3 on #8 (Stefan: radar in v1, PIR out), electronics' `docs/cr3-radar.md`
and contract **v0.9-draft at hw/cr3-radar @ 733e0c9** (B17, B18, F-table,
H-CR3-ABS), my plan on #8 (7677380768), the lead's W1F ruling, and UX's
asks on #8 (7678734022: Q-ID-R1, Q-ID-R2, the Ø18 keep-out).
Branch `mech/cr3-radar` (from mech/g2a-concept @ 77084b1).

#### 14.17.1 W1F flush radome and d1

- The chin front wall (front_t 1.2) is padded inward by **0.28** under the
  radar only: pad x 22.5 … 39.5, y −52.3 (chin floor) … −38.2, inner face
  **z 27.92**, outer face flush at **z 29.4**. Window **t = 1.48** on the
  radar axis [CAD-check, column probe through the body].
- *(Superseded in v2.1, §14.17.7: nominal d1 now 7.899 at the 0.821 typ
  height; the worst case is computed from the height extremes and checked
  strictly.)* A121 top at z 19.2 + 0.835 (mid of the 0.771–0.899 seat) =
  **20.035**; **d1 = 7.885** [CAD-check]. Contract d1 7.90 (7.34–8.43).
- Worst case [calculated]: ± (0.35 boss-tip-to-face [E] + 0.064 seat half-band
  + 0.13 board bow [E, IPC figure from memory]) = ± 0.544 → **7.341–8.429**.
  This uses the whole contract band; any growth in my ±0.35 eats into it.
- Window thickness tolerance is a separate F10 item (§14.17.4).

| Check (P40 and P40_C; same values) | Value | Limit | Evidence |
|---|---|---|---|
| Half-power aperture at the inner face, x (H-plane, 65°) | 15.55 | ≥ 15.5 | CAD-check |
| Same, y (E-plane, 53°) | 13.36 | ≥ 13.3 | CAD-check |
| Aperture at worst-case d1 max | 16.24 × 13.91 | info | calculated |
| Aperture to the chin floor inner face | 0.52 | ≥ 0.3 | CAD-check |
| Aperture to the panel pocket edge | 0.58 | ≥ 0.3 | CAD-check |
| Pad edges outside the aperture (min) | 0.22 | ≥ 0.1 | CAD-check |
| Beam zone to panel | 0.88 | > 0 | CAD-check |
| Nearest face opening (vents, ALS) to the radar axis | 17.7 | ≥ 9.0 | CAD-check |
| Display window edge (incl. the C 0.6 chamfer) to the Ø18 circle | 0.41 (C), 1.01 (A/B/D) | ≥ 0.3 | calculated |

At worst-case d1 max the 3 dB edge in y (13.91) reaches the pad's upper
edge and the chin floor; the chin floor is the enclosure itself, and the
panel pocket edge stays 0.31 clear [calculated]. Whether that matters is
an RF question for electronics (P-RAD1), not a fit one.

D (render-only full-bleed glass) cuts the glass pocket through the window,
so its window rules are info only. Glass over the radar would need its own
half-wave thickness and no ink. Not designed; D is not produced.

#### 14.17.2 Q-ID-R1: the C bottom bevel at 1.2

**Yes.** With the PIR countersink gone, the bevel is back to 1.2 × 45° all
round. At the outer face the half-power beam edge is at y −52.52
(2.75 + 9.365 × tan 26.5°), and the bevel starts at −54.5 + 1.2 = −53.3:
**0.78 clear** nominal, **0.51 at worst-case d1** [calculated].

The Ø18 keep-out circle reaches y −54.1, so the bottom 0.8 of it overlaps the
bevel over x 27.3 … 34.7. The bevel is plain form, the same surface and
finish, with no mark, texture or hole, and it is outside the half-power
footprint. **UX to confirm** that this meets the keep-out intent.

#### 14.17.3 ABS-P absorber pocket (plate)

*(v2.0 text below; the pocket depth, notch and coverage check are
superseded by §14.17.7.2.)*

- **Where:** in the wall plate face (z 3.0 down to 1.4), behind the radar
  tab. It's L-shaped: a lower band x 22.5 … 41.0, y −51.0 … −42.5, and an
  upper part x 22.5 … 33.0, y −42.5 … −38.5, notched around the right
  anchor screw head (Ø9 [E] at (+38, −37)).
- **Fit:** JCS-Next 1.5 + PSA 0.1 = 1.6, flush in a **1.6** pocket
  (contract ≤ 2.0); floor **1.4** [calculated].
- **Clearances** [CAD-check]:
  - to the screw head 0.72;
  - to the plate edge 1.0;
  - to the board back 14.6;
  - to the terminal board 39.5.
- It covers the A121 footprint +5 mm in x and +3 mm below.
- **Print:** the plate prints wall side down, so the pocket opens upward,
  with no bridge or support.
- **Not in the O31 zone:** ≥ 70 mm from the can.
- **Not shown:** whether ≥ 20.2 dB two-way isolation is reached. That is
  electronics' bench. The UL 94 file for JCS-Next is still open (H-CR3-ABS).

#### 14.17.4 Q-ID-R2: the radome outer face is the print-bed surface

**Yes.** The face body prints face-down (§14.15.6), so the whole face,
including the W1F window, is the first layer on the bed. The window's inner
face (z 27.92 → 1.48 above the bed) is a top surface. What follows:

- **Plate:** use a **smooth PEI (or Bambu engineering) plate + glue**
  for every body that will carry the radar. Textured PEI leaves a texture
  of roughly 0.1–0.2 mm [E]. RF-wise that is ≪ λ/10 at 60 GHz [calculated:
  λ0 ≈ 5 mm], but it eats most of a ±0.05 thickness budget. UX asked for
  no texture in the keep-out, so the smooth plate gives one uniform
  satin face with no local change.
- **Layer stack:** 1.48 is not a multiple of 0.2. Use a height-range
  modifier: 0.2 × 6 to z 1.2 (the bezel lip), then **one 0.28 layer to
  1.48**, then 0.2 onward. The alternative is 0.16 layers from a 0.2 first
  layer (0.2 + 8 × 0.16 = 1.48), but then the 1.2 bezel step lands
  between layers. [E]
- **Solid window:** bottom shell ≥ 1.5 mm (≥ 8 layers), so the slicer
  fills the window region solid, with no sparse infill. The window must be
  100 % solid with no seam inside the aperture. Put the Z-seam on the rear
  corners.
- **First layer:** squish and elephant foot change the first layer by about
  −0.02 to −0.05 [E]. Check it on F10 coupons (micrometer), then trim the
  height-range layer if needed. Annealing shrink in z (≈ 0.5 %) is ≈ 0.007
  on 1.48 [calculated].
- **Colour:** Bambu PC FR is black-only in stock (v1.8). Carbon black can add
  loss at 60 GHz. Electronics' P-RAD1 coupons need to be **the same filament,
  plate and stack**.
- **Bench/UX bodies** in ASA/PETG on textured PEI are fine for looks, but
  not for radar evaluation.

#### 14.17.5 What left the face, and what stays

- **Removed:** the PIR, the option S spacer, the Ø15.6 countersink, the PIR
  rules, `section_CC_PIR` and D's underside PIR port.
- **Kept:**
  - ALS at x −31 (y −46.05 target);
  - SW1 pinhole at x −32 (underside);
  - the chin outlet slots (|x| ≤ 13.3).
- **The face is now flat:** nothing proud of the chin. The radar window is
  invisible by design.
- **O31:** not affected (≥ 70 mm from the can).

#### 14.17.6 CAD regeneration and renders (v2.0)

- **Builder:** FreeCAD 1.0.2 headless on builder.mi (read-only AppImage
  mount, sha256 verified), `CANDIDATES=P40,P40_B,P40_C,P40_D`.
- **Checks:**
  - no interference, and the detector control fires;
  - the parametric smoke passes. The radome pad uses `abs()`, so a
    `front_t` bump stays valid, and the W1F rule would then fail, as it
    should;
  - STEP round trip passes;
  - both X1C meshes are solid, manifold and fit the bed;
  - only the known UX face rule fails.
- **New drawing:** `P40*_section_CC_RAD.svg` (A121, beam, window, ABS-P
  at x +31). New assembly parts: `Radar` and `Absorber`.
- **Re-rendered** with Blender 4.2.23 LTS Cycles: `C_chin`, `C_front34_lit`,
  `C_front34_dark`, `C_wall_MI`, plus `contact_sheet.png`.
  - The other 10 tiles are the v1.9 renders and are labelled "(v1.9, PIR
    era)" on the sheet. They still show the PIR and C's 0.3 bottom bevel.
  - Regenerating them is a single `run_renders.sh` call if UX wants them.
- The renders show form only; they are not RF, fit or print evidence.

#### 14.17.7 v2.1: review fixes (RETURN of bff6a50) and the C-only sheet

Inputs:
- reviewer RETURN #8 7679083692 (items 1–4);
- electronics' A121 datum and ABS-P requirement, #8 7679169822 (DS v1.1 Table 15 / Figs. 3.1, 9.2, 9.4; Acconeer EBG guideline Figs. 84–85);
- lead ruling Q-R14 (no coverage exception; pocket 1.76–2.0);
- UX sheet RETURN #8 7679078005.

Source commit `48a15ee`; outputs regenerated from it.

##### 14.17.7.1 A121 orientation (item 1)

- `rad_pkg_x` = **5.20**, `rad_pkg_y` = **5.50** [cited]. The `Radar` solid
  spans x +28.40 … +33.60, y −42.35 … −47.85 at z 19.2 … 20.021 (0.821 typ).
- 180° in-plane rotation, ball A1 at (+33.25, −47.35): this is for the
  assembly drawing and the footprint only. It has no mechanical effect.
- The beam zone is unchanged. It starts from a ±2.75 square in both axes,
  conservative in x where the package half is 2.60.
- `section_CC_RAD` (x = +31) shows the 5.50 side, regenerated for all four
  candidates.
- **E-plane axis: [verify]** (Acconeer confirmation, or P-RAD1/P-RAD2).
  If it proves to run along x, electronics rotates the package 90° and the
  aperture rules are rerun.

##### 14.17.7.2 ABS-P pocket and coverage (item 2, Q-R14)

- **Stack** [cited, electronics]: JCS-Next 1.35–1.65 + PSA 0.114, so
  **1.46 / 1.61 / 1.76** min / nom / max.
- **Pocket 1.9 ± 0.1** [design, tolerance E]: 1.80 … 2.00, inside the ruled
  1.76 … 2.0. Floor 1.0 … 1.2 (≥ 1.0) [calculated].
  - Max stack in the shallowest pocket sits **0.04 below** the plate face;
    nominal recess 0.29; the min stack leaves up to 0.54 (fine for RF,
    electronics).
  - The `Absorber` solid is modelled at the 1.76 max on the nominal floor;
    its top is 0.14 below the face [CAD-check].
  - Air from the worst-case absorber top to the tab back: **14.64** (≥ 11.6)
    [calculated].
- **Notch removed.** The v2.0 rectangular notch (x > 33 at y > −42.5) cut
  into the package projection itself.
  - The required rectangle's top-right corner (+36.25, −39.70) lies *inside*
    the Ø9 head keep-out of an anchor at (+38, −37). With the anchor there,
    no notch shape could satisfy Q-R14.
  - So **both anchors move to x ±41.5** (y −37 kept; spacing 83).
  - The plate keeps a **Ø10 land** (head Ø9 + 0.5) round the right anchor,
    and the absorber is die-cut with that bite.
  - Pocket and absorber: x 22.5 … 41.0, y −51.0 … −38.5, less the land.
    Plan area 220.7 mm² [CAD-check].
- **Coverage, solid intersection** [CAD-check]:
  - The toleranced projection (body ±0.05, placement ±0.1, plus 0.2
    die-cut/placement shrink [E, electronics' assumption until the Laird
    quote]) is covered **1.000000**.
  - The required rectangle (that projection + 2.5 every side, i.e. x +25.75
    … +36.25, y −39.70 … −50.50 grown by 0.2) is covered **1.000000**.
  - Largest uniform growth that is still fully covered: **2.8**, limited at
    the bottom by the plate edge band.
  - The land edge stays **0.63** clear of the shrunk rectangle's corner
    (+36.45, −39.50): 5.635 − 5.0 from the anchor centre [calculated].
- **Clearances** [CAD-check]:
  - absorber to screw head 0.52 (≥ 0.5);
  - to the plate edge 1.0;
  - to the main board 14.74;
  - interference: none.
- **Anchor move (flag to the lead and electronics):**
  - Contract **F5**'s "≤ 10.5 mm within Ø9 of the anchors (±38, −37)" must
    become **(±41.5, −37)**. The new right circle (x 37 … 46, y −41.5 …
    −32.5) mostly overlaps the lower-right boss keep-out (boss at
    (+44.3, −35)) and is below the EDLC slot (y ≥ −31).
  - The left circle is far from BT1 (y ≥ −20).
  - Electronics to confirm there are no back-side parts > 10.5 mm there.
  - Not a board outline change.
- **Pass limits:** front/back isolation is **P-RAD2** at its pinned limits:
  no-wall ≥ 36.9 dB, with-wall ≥ 27.1 dB two-way. 20.2 dB is not a pass
  threshold.

##### 14.17.7.3 F10: d1 chain, datums, uncertainty (item 3)

- **Chain** (the bosses run from the board front face up to the panel, so
  the board's front face is the seating face):
  d1 = **M_b − M_a**, where
  - **M_b** = distance from the boss-tip plane to the window inner face, on
    the radar axis (body only). Product z: 27.92 − 19.20; face-down gauge
    frame: h(tip plane) − h(inner face) = 10.20 − 1.48. Both give 8.72;
  - **M_a** = distance from the boss-tip (seating) plane to the A121 top at
    the A121 (board only; height + local bow under the installed restraint)
    = 0.821;
  - every term is a positive distance. A negative or sub-7 mm d1 means the
    subtraction was reversed.
  The board thickness is not in the chain. Neither is the window thickness
  or the outer face: the inner face is measured directly, so nothing is
  counted twice. `boss-tip plane = z_mb1` is a CAD-check rule (|Δ| 0).
- **Nominals** [CAD-check / cited]:
  - M_b = 27.92 − 19.20 = **8.72** (allocation ± 0.35 [E]);
  - M_a = 0.821 typ (0.771 … 0.899), ± bow 0.13 [E];
  - **d1 = 7.899**.
- **Worst case** (unrounded in the report, strict, no slack):
  - (8.72 − 0.35) − (0.899 + 0.13) = **7.341** ≥ 7.34;
  - (8.72 + 0.35) − (0.771 − 0.13) = **8.429** ≤ 8.43.
  - Margin 0.001 at each end [calculated]. The ±0.35 and 0.13 are [E], so
    any process growth eats it; F10 measures the actual pair.
- **Reconciling the nominals:**
  - **7.84** was the v1.9/plan figure with a 0.88 seated height
    (superseded);
  - **7.885** (v2.0 CAD) used the 0.835 seat midpoint;
  - **7.90** (contract) uses 0.821 typ.
  - The CAD now models 0.821, giving **7.899 ≈ 7.90**. The worst case does
    not depend on which nominal is quoted, because it uses the height
    extremes.
  - The geometry is unchanged: window inner face z 27.92, seat z 19.2.
- **Datums and method** (no board fitted, so the gauge can reach):
  - **M_b:** body face down on a grade-0 surface plate, height gauge (0.01
    resolution) through the open back:
    - the 4 boss tips, plane fit, evaluated at (+31, −45.1) [h 10.20];
    - the window inner face on the axis [h 1.48];
    - **M_b = h(tip plane) − h(inner face)** [8.72].
    Body tilt cancels because both readings share the plate frame.
    *Alternative:* a dummy 1.6 mm gauge plate screwed to the bosses with a
    Ø4 hole on the radar axis, and a depth micrometer through it to the
    inner face.
  - **t (window):** the same inner-face reading, valid if a 0.02 feeler
    doesn't enter under the window; otherwise use an ultrasonic thickness
    gauge. 5 points inside the 15.5 × 13.3 aperture. RF parameter only; not
    in d1.
  - **M_a: restraint fixture reproducing the installed holding** (F2, §14.7):
    - a rigid plate (aluminium or steel) with **4 pillars** at the boss
      pattern (±44.3, +36 / −35); tips lapped coplanar within 0.01, tip
      diameter equal to the CAD boss tip, so the board's **front face seats
      on the tips as in the body**;
    - **3× M2.5** of the product's ISO screw, from the board back into the
      pillars at (+44.3, +36), (+44.3, −35) and (−44.3, −35), at the
      assembly torque (value from the insert maker's data; [E] until then);
    - top-left (−44.3, +36): **Ø2.4 locating pin** through the NPTH Ø2.7,
      **no screw, no clamp**, as the plastic pin;
    - a **hook over the left board edge at y +30 … +42** with the snap's
      lip height and no preload beyond the snap's;
    - a **Ø10 hole** in the plate on the radar axis (+31, −45.1).
    - Calibrate **L** = pillar-tip plane to the plate's top face (height
      gauge on a surface plate, before the board is fitted). Fit the board,
      then a depth micrometer (0.001) through the Ø10 hole to the A121 top
      reads **D**. **M_a = L − D** [0.821].
    - This captures the A121 height plus the local bow under the same
      restraint (3 screws + pin + snap) as the product. 4 clamped screws
      would flatten the top-left corner and under-read bow.
- **Worked nominal** (what the measurement sheet should show for a nominal
  pair): h(tips) 10.20, h(inner) 1.48 → M_b 8.72; L − D = 0.821 → M_a
  0.821; **d1 = 7.899**.
- **Decision rule** (ISO 14253-1 style guard band; U is [E]):
  - expanded uncertainty of d1, U = 0.03 (k = 2; two height-gauge
    differences at ≈ 0.02 each, root-sum-square);
  - **accept** 7.37 … 8.40; **reject** < 7.34 or > 8.43;
  - in between, re-measure with a CMM (lower U) or treat as reject for a
    live install;
  - M_b outside 8.72 ± 0.35 flags the print process even if d1 passes.
  - Rule in the report: `F10 measured-d1 acceptance band`.

##### 14.17.7.4 Variant D section (item 4)

- `P40_D_section_CC_RAD.svg` is titled **"RENDER-ONLY, NON-W1F (0.38 wall,
  z 27.92..28.30); no radome dims"**, with no d1/t dimensions.
- All of D's W1F and d1 rules are tagged "[D: non-W1F render-only, info]".
- The W1F pass claim (thickness, flush face, d1, aperture) applies to
  **A (P40), B and C only**.

##### 14.17.7.5 CAD and renders (v2.1)

- **CAD:** FreeCAD 1.0.2 on builder.mi, `SOURCE_REV=48a15ee`, P40 / P40_B /
  P40_C / P40_D:
  - no interference;
  - smoke, STEP and X1C checks pass;
  - only the UX face target fails (known).
  - The C face `Body.stl` sha256 equals cbfb4b8's (`e582dba5…`), so the 4
    approved C renders (cbfb4b8) still show the current face.
- **Re-rendered** at 48a15ee (Blender 4.2.23 Cycles):
  - `C_side`: 29.4 deep, no dome, radar label clear of the depth dim;
  - `C_wall_SP`;
  - `C_wall_SP_evening`.
- **`contact_sheet.png`:** the 7 C tiles only. The A/B/D PNGs stay in
  `renders/` as v1.9 history, off the sheet. **`contact_sheet_v1.9.png`**
  is the v1.9 sheet restored from 77084b1.
- **Bevel x 22–40** stays plain (no text, texture, seam, gate or witness
  mark), per UX's condition on Q-ID-R1. The print Z-seam goes on the rear
  corners (§14.17.4).