# Mechanical concept: enclosure and mounting (Gate 2a, v1.0)

Owner: hw-mechanical. Task: [#4](https://github.com/sslivins/thermostat/issues/4).
Baseline docs: `requirements.md` and `architecture.md` (§Enclosure, §MCU
display and sensing), `ux-direction.md` v10.9 and `power-architecture.md`
v7.6, all at `0befcca`. The CAD skeleton and how to regenerate it are in
[`../mechanical/README.md`](../mechanical/README.md).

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
- **No candidate covers a trim plate.** Trim plates are 150–180 mm wide, so
  covering one would mean a 115 mm × 155 mm face or larger. That breaks the
  UX form, so it is rejected. If a trim plate was fitted, the options are to
  patch and paint, or to use an **optional printed trim-plate accessory** that
  sits behind the body. That accessory is a Gate 2b item if Stefan wants it.
- The 4th gen (Ø 98 mm) is covered with full margin only by P40.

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
fit four M2 screws or self-tappers.

---

## 6. Recovery button: a conflict to resolve

UX §2 and §5 say the reset button is **"reachable only with the body off
the wall plate"**. They also say a press is **accepted only with 24 VAC
present, starting within 120 s of boot, held 10 s**.

**These two conflict.** With the body off the plate, the pogo contacts are
open, the board has no 24 VAC, and it can't sense the button. The 15 F cell
can't stand in for 24 VAC under the power-architecture rules.

**Proposal (needs UX and lead ruling):**

- A **Ø2 mm recessed pinhole in the body underside** at x = −32. Through it
  a paper clip reaches a right-angle tact switch on a small **button tab** at
  the main board bottom edge (§9).
- A finger can't press it. Nothing on the face shows it. It works with the
  body on the wall and powered, which the 120 s and 24 VAC rules need.
- The UX text would change from "body off" to "a pin through the underside
  hole". Neither the firmware rule nor the drive logic changes.

**Alternative:** keep "body off", and let the installer power the board
through a bench adapter. That breaks the UX rule's intent (24 VAC present),
so it is not recommended.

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
7. **Option for #3:** putting the solid-state switches on the **terminal
   board** moves their heat to the plate side. Wall conduction could help.
   This is not required.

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
| B3 | **Button tab** | 8 wide, centred at x −32, down to y −43.8 [−48.3 / −44.3]. Right-angle tact switch, actuator facing −y at the tab tip, aligned with the Ø2 underside pinhole (§6). **Pending the UX and lead ruling** |
| B4 | **Mounting holes** | 4 × **Ø2.2** (M2) at (±**39.8**, **+31.5**) and (±39.8, **−30.5**) [(±44.3, +36.0 / −35.0) / (±44.3, +40.0 / −31.0)]. Component keepout Ø6 on both sides. The bosses come from the body front wall, and the board front face rests on the boss tips |
| B5 | **Front side, under the panel** | Panel footprint 72 × 72 [81 × 81] centred at (0, +0.5) [(0, +0.5) / (0, +4.5)]: components **≤ 2.5 mm** |
| B6 | **Front side, outside the panel** | ≤ 8 mm (front wall at z 28.2 minus 1 mm clearance). The panel FPC connector goes in the **top band** |
| B7 | **Back side, tall zones** | x **+27 … +47.3** (right) and −47.3 … −27 (left; **none** for P40U), y **−19 … +25**: components **≤ 13.5 mm**. The 15 F cell (Ø12.5 × 30) lies flat here, along y |
| B8 | **Back side, over the terminal board** | x ±26, y +1 … +31: **no components** (the terminal tops are 1 mm from the board). Exception: the contact zone |
| B9 | **Contact zone** | Back side, x ±12, y **+22 … +30**: pogo pins (count from #3; 7 signals R C W1 Y1 G S1 S2 plus any sense or shield). Free length to the terminal-board pads is 11.5 mm nominal; stroke ≥ 2.5 mm (§8.1). Pad Ø ≥ 3.0, or ≥ 2.5 with locating pins (§8.2). Current rating per pin must cover the worst terminal load (#3) |
| B10 | **Back side, wire bay** | x ±18, y −19 … +1: **flat parts only (≤ 1.5 mm)**. Wires bend here |
| B11 | **Back side, elsewhere** | ≤ 13.5 mm, except over the box screw heads at (0, ±41.65), Ø9 keepout: ≤ 10.5 mm. The anchor heads at (±38, −25) need the same Ø9, ≤ 10.5 mm |
| B12 | **Heat sources** | All above **y = −16.55** [−21.05 / −17.05] (`hot_y_min`, [est] until TH2). That covers switches, drivers, buck, R_S, PTC, ESP32 module and LED bar |
| B13 | **Antenna keepout** | P35/P40: top-left corner, x −47.8 … −17.8 [−52.3 … −22.3], y +36.8 … +47.8 [+41.3 … +52.3], all z. No copper on any layer, no metal, no screws. The module antenna is at the board edge. **The panel's metal frame is 0.3 mm from this zone** [CAD-check]; hw-electronics checks this against the Espressif module guidance. P40U: a u.FL flex antenna on the inner left wall, x −48.3 … −40.8, y +4.5 … +34.5 |
| B14 | **Terminal board** (electronics' part; the enclosure needs) | **52 × 30**, x ±26, y +1 … +31, 1.6 thick, on 1.5 mm standoffs on the plate. **7 push-in terminals** on a 5 mm pitch [est], with the row along the **bottom edge** and the wire entries facing −y (toward the opening). Terminal top ≤ z 16.6 (≤ 10.5 above the board). Pads for the pogo pins at y +22 … +30. Two Ø3 holes for the plate locating features (Gate 2b) |
| B15 | **Panel** | FPC exit and backlight LED bar at the **top** edge. The panel mounts in the body pocket, not on the board. A module drawing (outline, active-area offset, thickness, FPC position and length) is needed to replace the [est] values |
| B16 | **Board stack heights** | The main board back face sits at z **17.6**, set by terminal top 16.6 + 1 mm clearance; the tall zone alone would need 3 + 1 + 13.5 = 17.5. Reducing depth needs lower terminals **and** a lower tall zone (cell lying flat, Ø12.5) |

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
| O1 | Panel module drawing: outline, active area, thickness, FPC, and whether the LED bar is at the top | hw-electronics (#3) | Final face size; B5 and B15 |
| O2 | Terminal part and pitch; the pogo part (stroke, current); signal count | hw-electronics (#3) | B9, B14, §8 |
| O3 | Antenna clearance from the panel frame (0.3 mm nominal) against Espressif guidance; whether P40U is needed | hw-electronics | Choice of candidate |
| O4 | Recovery button: the body-off rule against the 24 VAC rule (§6) | hw-ux and the lead | B3 |
| O5 | Face ≥ 98 mm floor against UX's 85–100; P40 and P40U exceed 100 | hw-ux and Stefan | Choice of candidate |
| O6 | Mercer Island Nest model and trim plate; box type at each site | Stefan (site check) | §3.2, F2, F3 |
| O7 | ALS, proximity or PIR sensor choice; window (Ø8 reserved at chin x = +30) | hw-electronics and hw-ux | Chin layout |
| O8 | `hot_y_min` distance (25 mm est) | TH2 | B12 |
| O9 | Box screw pitch primary citation | hw-mechanical | Covered by `box_pitch` and F2 |
| O10 | Chin front slots: appearance | hw-ux | Exterior freeze |

**Exterior geometry is not frozen.** It needs UX review (O4, O5, O10).
