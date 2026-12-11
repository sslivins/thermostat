# Mechanical concept: enclosure and mounting (Gate 2a, v1.1)

Owner: hw-mechanical. Task: [#4](https://github.com/sslivins/thermostat/issues/4).
Baseline docs: `requirements.md` and `architecture.md` (§Enclosure, §MCU
display and sensing), `ux-direction.md` v10.9 and `power-architecture.md`
v7.6, all at `0befcca`. The CAD skeleton and how to regenerate it are in
[`../mechanical/README.md`](../mechanical/README.md).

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
| Prototype process | FDM PETG or ASA in a light colour for form and fit. MJF PA12 or SLA for latch evaluation |

**Recommendation:** **P35** is the only candidate that meets the UX face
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
| Drywall anchors | 2 × Ø4.5 at (±38, −25). The top box slot takes a third anchor screw where needed | [design] |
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
| B17 | **PIR tab** (v1.1, if the PIR stays) | 12 wide, centred at x **+30**, from the board bottom edge down into the chin, outside the sensor chamber. PIR on its **front** face, lens axis +z, behind a face window (§14.2). Not a heat source |
| B18 | **ALS** (v1.1) | On the front face of the button tab at x −32 (or a separate tab), behind a Ø3 chin window. It must be outside the panel footprint |

**Datum transform to contract v0** (origin = main-board lower-left corner,
viewed from the front), **[calculated]**:

- P35: X = x + 47.3, Y = y + 35.3.
- P40: X = x + 51.8, Y = y + 39.8.
- P40U: X = x + 47.8, Y = y + 35.8.

The tabs extend to negative Y.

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

- **Prototype body and plate:** FDM **PETG** or **ASA**, light colour (it
  absorbs less sun).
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
| **Print materials** | Branded filament or resin with a **technical datasheet** (TDS). Examples: Prusament PETG or ASA, Polymaker ASA, BASF Ultrafuse. MJF PA12 from an HP-certified service; Formlabs Tough resin for SLA. No unbranded filament. **No flammability or UL 94 claim follows from the TDS.** Production still needs a UL Yellow Card grade (§10) |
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
| F10 | PIR window (§14.2) | Measure lens protrusion or recess against the face; check FOV clipping with a sight line or a walk test once powered | Lens within ±0.5 mm of the face; no window clipping | Measurements and photos |
| RF1 | Antenna in the enclosure (§14.3), led by hw-electronics | RSSI or a conducted/radiated comparison of the board in free air and in the closed enclosure on a wall | Margin set by electronics | Log |
| TH2 | Self-heating (bench-plan) | Printed enclosure, each call state and brightness | Offsets recorded; cell ≤ 60 °C | Bench log |
| TH3 | Room-air characterisation (bench-plan) | On a wall section, still air | Offset and time constant recorded | Bench log |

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
| O7 | Keep or drop the PIR (§14.2); a lens that is visible on the face | hw-ux and hw-electronics | B17, chin layout |
| O8 | `hot_y_min` distance (25 mm est) | TH2 | B12 |
| O9 | Box screw pitch primary citation | hw-mechanical | Covered by `box_pitch` and F2 |
| O10 | Chin front slots: appearance | hw-ux | Exterior freeze |
| O11 | Body-detect into the ARM latch (hardware path) and its response time (§14.1) | hw-electronics | Q-M1 closure; B9 |
| O12 | Two-stage release instead of straight pull-off (§14.1) | hw-ux, then the lead | §5.1, latch design (Gate 2b) |
| O13 | Sensor-to-heat distance: contract 15 mm against this concept's 25 mm est | the lead | B12 |
| O14 | C6 module outside the panel footprint (keep 2.5 mm under the panel) or `front_comp_h` 3.1 (+0.6 mm depth) | hw-electronics | B5, depth |
| O15 | Board outline and hole positions: the enclosure sets them (B1, B4), not the contract's 80 × 80 / 72 × 72 estimates | the lead (reconcile contract) | Contract v1 |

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
