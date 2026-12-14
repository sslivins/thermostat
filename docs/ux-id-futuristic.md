# ID exploration brief: "more futuristic" square directions (draft v1.5)

Owner: hw-ux. Task: issue #4. Branch: `ux/g2a-wake`.
Audience: hw-mechanical, who renders these. hw-electronics and hw-firmware
need to read the flags in §4. Date: 2026-12-13.

**Stefan (2026-12-13 11:43 PT):** "can we try some other more 'futuristic'
mockups, i like the square but i was hoping for something that looks more
interesting."

**What this is.** A render brief for exploration mockups. It does not
change the contract, the CAD baseline (variant C, CR-3 radar, concept v2.0
at `mech/cr3-radar` @ bff6a50) or any ruling. Where a direction needs a new
part or a change in electronics or firmware, it is **flagged only** (§4).
Nothing here is applied, and none of these parts is approved.

**Evidence type.** Every image this brief produces is a render. It says
nothing about RF, printability, legibility in sun or how it feels in the
hand until a printed body is checked.

---

## 1. Kept in every direction (hard constraints)

| # | Constraint | Value or source |
|---|---|---|
| K1 | **Square overall form**, with the 4" 480×480 panel | Face 109 × 109 mm (ruled). The panel is 77.86 × 81.84, mounted flex-up, with the active area 2.88 mm below the panel centre (ruled on #6). The 1.2 mm bezel strip on the glass stays |
| K2 | **Radar window** (W1F) | Flush, **1.48 mm** plastic, non-metallic, **no paint or coating**, smooth PEI side out. The A121 sits at (+31, −45.1) |
| K3 | **Ø18 keep-out** | x 22–40, y −54.1 … −36.1. No marking, texture, hole, light pipe, seam or second material. Plain geometry (a smooth bevel) is allowed, per the Q-ID-R1 precedent |
| K4 | **Radar beam clearance** | Nothing may come forward of the face plane, or into the beam cone above the bottom bevel line, within x 22–40. **The bottom edge treatment keeps the 1.2 setback in x 22–40**: a 1.2 × 45° chamfer, or (v1.3) a fillet tangent at the same 1.2 inset, provided the calculated beam margin stays ≥ 0.5 mm at worst-case d1 (chamfer: 0.78 / 0.51; R3 fillet: 0.774). A print coupon decides between the two (§10.1). The beam is ±32.5° horizontal and ±26.5° vertical |
| K5 | **ALS** | Ø3 at (−31, −46.05). Open hole or a flush clear pipe. Unobstructed and untinted unless electronics recalibrates (§4) |
| K6 | **Sensor airflow** | The underside inlet slots and the front chin outlet slots (6 × 1.6 mm) stay, at the same open area and in the same chamber. Restyling is allowed only if the open area and path are unchanged; anything else repeats the sensor validation |
| K7 | **Wall plate and depth** | A hidden plate inside the body skirt. The minimum outer skirt for box mounting is **97.3 mm** (§3 of the concept). Depth is **29.4 mm**. The body sits on the plate; there is no rear standoff (v1.1: the 0.5 standoff is withdrawn, §8.2) |
| K8 | **2.4 GHz antenna** | A flex on the **left inner wall: x ≈ −52, y +11 … +40, z 3.2 … 11.5**, with a 17.5 mm keep-out from metal (F9). The left wall must not move inward over z 3.2 … 11.5 |
| K9 | **No metal or metallised finish** over the radar (K3, plus the whole chin x 13 … 54.5) or within 17.5 mm of the antenna | See §3, D4 for where a metal look is RF-safe |
| K10 | **Printable on the X1C** for the first prototype | Face-down on smooth PEI. The rear may only step **inward** (smaller rear), so there is no outward overhang. Two colours are allowed by AMS layer swap. Powered units still need the material ruled for powered bodies; these are UX/form bodies |
| K11 | **Direct-sun readability** | Awake floor **≥ 300 cd/m² through the cover** (ux-wake-buffer §4). No tint over the active area. Cover reflectance target ≤ 2 % (concept §10) |
| K12 | **Dark when idle** | The screen sleeps (radar or touch wakes it). No direction may make "idle" look broken or unfinished. Anything that lights must be off in SHED and SAVING (§4) |

Black is Stefan's choice. All four directions are black-led.

---

## 2. Summary

| | Direction | The idea in one line | New part? | Electronics or firmware change? |
|---|---|---|---|---|
| **D1** | **Monolith** | The whole front reads as one sheet of black glass: display, chin, radar and ALS all disappear into it | Prototype: no. Production: a full-face cover lens (flag) | Production only (§4.1) |
| **D2** | **Float + Halo** | The front slab hovers off the wall on a hidden shadow gap. An optional soft light washes onto the wall from the gap | Halo: yes (light guide + LEDs) | Halo: yes (§4.2). Float alone: no |
| **D3** | **Facet** | A cut-gem frame: wide flat facets on the top and sides, faceted corners, and a crisp narrow bottom | No | No |
| **D4** | **Band** | Two materials: a black glass-look front and a contrasting satin side band all round, like a camera body | Prototype: no (2-colour print). Production metal: flag | No (unless real metal, §4.3) |

**My pick to show first:** D1 and D2 (halo on and off). They are the
most "futuristic" and also the calmest on a wall. D3 and D4 are the
cheaper, lower-risk alternatives.

---

## 3. Directions and render specs

Shared render setup unless stated otherwise: as in render brief §4–§6
(camera, wall at MI, light switch, materials, captions). The screen art is
`docs/ux-id/screen-home-mi-f.png` (lit) and `docs/ux-id/screen-dark.png`
(dark).

**Views for every direction (4 frames each, 16 in total):**
1. front 3/4, lit (screen awake, MI home screen);
2. front 3/4, dark (asleep, the state a visitor sees most);
3. side profile with the depth labelled (29.4, plus any gap or band dimension);
4. MI wall at 1.5 m, at true scale beside the light switch, screen asleep.

D2 adds a fifth frame: the halo on, in the evening, dark.

Captions: "Exploration render, not a design decision. Not a photo or a
prototype." Name any part that does not exist yet: "needs a cover lens",
"needs an LED ring".

### D1. Monolith (one black surface)

**Idea.** When the screen is off, the front is a single unbroken black
gloss surface: no visible window edge, chin, ALS or radar. When the
screen wakes, the image appears to float in the black. The square face
then reads as one object, and the depth is hidden by a dark side.

**Prototype (renderable now, printable):**
- Body face printed **gloss black** face-down on smooth PEI (gloss,
  roughness about 0.15, rather than the textured PEI of v1.9).
- The module's own glass sits **flush** with the body face (0.0 ± 0.1
  proud). The 1.2 bezel strip is kept but rendered in the same gloss
  black, so the seam is a hairline only.
- The radar window is the same printed plastic, so it disappears by
  default (K2).
- ALS: a flush clear-tinted light pipe (render as a dark gloss dot,
  Ø3). An open hole breaks the illusion.
- Chin outlet slots: kept (K6). Render them as a single row of
  hairline-dark slots, the only marks on the face.
- Edges: a 1.2 × 45° chamfer all round, which is already C (K4).
- Side walls: matte black, so the gloss front reads as a separate slab.

**Production (render only as a "production intent" caption):** one
full-face cover lens 109 × 109 with a black ink mask. This is a **flag**,
§4.1: glass over the radar is outside the contract.

| Parameter | Value |
|---|---|
| Face | 109 × 109, flat, gloss black |
| Glass to face step | 0.0 (flush) target; render 0.05 |
| Perimeter | 1.2 × 45° chamfer, all edges |
| Sides | Matte black, roughness 0.70, faint 0.2 layer lines |
| Depth | 29.4 |
| Materials | Face: #0E0E0E, roughness **0.15**, clearcoat 0.5. Glass: IOR 1.52, roughness 0.02. Sides: #1A1A1A, roughness 0.70 |

**Direct sun.** The display stack is the same as C, so readability is
unchanged. The gloss face shows more reflections of the room; render one
frame with a window reflection to be honest about it.

**Risk.** In a print, gloss PEI shows sink and seam lines more than
textured PEI does. A coupon is needed before claiming "one surface".

### D2. Float + Halo

**Idea.** The front slab hovers about 4 mm off the wall: the body steps
in at the rear, leaving a deep shadow gap all round. The hidden plate does
the holding. The optional halo is a soft wall wash coming out of that gap.

**Float (no new part):**
- The front slab is 109 × 109, then the skirt steps in to a **rear
  pedestal** behind it.
- **Constraint.** K8 (antenna wall at x −52, z 3.2 … 11.5) and the back
  components to ±47.3 at z ≤ 17.6 mean the pedestal **cannot** be inset
  for most of the depth. So the float is made by a **rear undercut only:
  inset 3.0 mm per side, from z 0 to z 3.0** [CAD-check against the
  plate, skirt clearance and antenna z 3.2].
- That gives a rear footprint of 103 × 103 (≥ 97.3, K7). The undercut
  reads as a 3 mm shadow band. (v1.1: there is no standoff, and 3.0 is not feasible; see §8.2.)
- Prints face-down with an inward step only (K10).

**Halo (optional; needs new parts, §4.2):**
- A light guide in the undercut, lit by 4 side LEDs (one per side, or
  at the corners), giving an even **wall wash about 10–15 mm wide**
  round the outline.
- It never lights the front face, so it doesn't compete with the screen.
- **What it shows (UX rules):**
  - It shows **actual equipment operation only**, never the request or
    "waiting". Warm amber = heat running, cool blue = cooling running,
    neutral white = fan only.
  - It is redundant with the screen. Colour is never the only carrier
    (guidelines), so the screen still says it.
  - **Off by default at night.** It is off in SAVING, SHED, LOW and
    power-steal sleep (§4.2).
  - It may come up with the screen on wake, and fade with it.

| Parameter | Value |
|---|---|
| Front slab | 109 × 109, 1.2 × 45° chamfer front, matte black face as C (textured PEI) |
| Rear undercut | 3.0 inset × 3.0 deep, all four sides, sharp inside corner R0.5 |
| Standoff | none (v1.1; the body sits on the plate) |
| Halo (frame 5) | Wall wash, 2700 K amber for "heating running", **soft**, peak wall luminance about 5–10 cd/m² [proposal]; falls to 0 within 15 mm |
| Depth | 29.4 overall (unchanged) |
| Materials | As C. Light guide (when on): opal PC, roughness 0.4. When off it is invisible in the gap |

**Render note.** The shadow gap carries this direction. Light from upper
left, so the gap reads as a crisp, even shadow on the MI wall.

### D3. Facet (sculpted frame)

**Idea.** Keep the square silhouette, but cut it like a gem: wide 30°
facets on the top, left and right front edges, and 45° faceted corners,
so the face catches light in planes. The bottom stays crisp and narrow
(K4), which reads as a deliberate "visor" line, not an exception.

| Parameter | Value |
|---|---|
| Face | 109 × 109 silhouette |
| Top, left and right front edges | **3.0 mm (in the face plane) × 30° facet** [CAD-check: it must stay outside the display window and the 1.2 bezel strip; the window-edge-to-face-edge distance is est., not measured] |
| Bottom front edge | **1.2 × 45° (unchanged, K4)** |
| Corners | 6 mm × 45° chamfered corners on the outline (octagon-square). Bottom-right stays outside the Ø18 zone (x ≥ 48.5 > 40) |
| Sides | Straight (no taper: K8 forbids moving the left wall in) |
| Depth | 29.4 |
| Materials | As C (matte black). Facets: the same material. They are made visible by **lighting**, so use a key light from the upper left plus a rim light |

**Direct sun.** No change to the display. The facets throw bright
highlights in sun, which is fine and nothing to fix.

**Print.** The facets are on the bed side (face-down), so they need
support or a printed chamfer brim. Mechanical to flag if 30° facets
on the bed side are unprintable. The fallback is 45°.

### D4. Band (two materials)

**Idea.** A black front with a contrasting side band, like a camera
body or a phone frame. The front reads as dark glass, and the band gives
a thin bright line in profile, so the depth looks slimmer.

**Prototype (2-colour print, no new part):**
- The band is a **z range of the side walls** (AMS colour swap at a
  layer height), e.g. **z 12 … 26**.
- The front and rear stay black.
- The colour is a **non-metallic metal look**: a pearl or silk filament
  with mica pigment, in "titanium" grey or champagne.
- **No metal-filled filament, metallic paint or plating anywhere**
  (K9). Coupon check: no continuity with a multimeter across 10 mm.

**Production metal (flag, §4.3).** Real metal or PVD is RF-safe
only on:
- the **right wall**, y −30 … +54.5;
- the **top wall**, x ≥ −30;

and only after RF1. It is **not** RF-safe on:
- the left wall (antenna, K8);
- the top-left corner x < −34.5 (antenna 17.5 mm);
- the bottom wall and chin x 13 … 54.5 (radar, K9).

So a real-metal ring cannot be continuous. A production metal look
stays a non-conductive finish.

| Parameter | Value |
|---|---|
| Front | Gloss-black face as D1 (or C's matte as the alternative; render D1's) |
| Band | z 12 … 26 all round (14 tall), flush with the side wall (no step) |
| Band colour | "Titanium" grey: #8A8D91, metalness **0** (dielectric pearl), roughness 0.35, slight sheen. Alternative: champagne #B8A78A |
| Edges | 1.2 × 45° front chamfer (K4); 0.6 × 45° at the band edges is optional |
| Depth | 29.4 |

**Sun.** A light band absorbs less sun than black, which slightly helps
side heating. The band is outside the sensor chamber path (K6).

---

## 4. Flags (none applied; each needs its owner)

### 4.1 D1 production: full-face cover lens

- **New part:** a 109 × 109 cover lens, chemically strengthened, with an
  AR front, a black ink mask, an ALS IR-ink window, and optical bonding
  to the panel (concept §10).
- **Outside the radar contract.** Glass over the A121 is not the W1F
  1.48 mm plastic window (K2). It needs a CR-3 amendment with a radome
  redesign (thickness to glass εr, loss) and P-RAD1/P-RAD2 re-run, or a
  cut-out in the lens at the radar with a plastic insert.
  **Owner: hw-electronics.**
- **Vents:** glass over the chin blocks the front outlet slots (K6).
  The slots must move or the lens must be slotted, which means a new
  sensor validation. **Owner: hw-mechanical with hw-electronics.**
- **ALS:** through ink, it needs a recalibration (firmware gain table).
  **Owner: hw-firmware.**
- **Power:** none if the lens is clear over the active area. A tint over
  the active area would cut luminance and so raise the backlight drive
  for the 300 cd/m² floor (K11), so **no tint**.
- **Prototype impact:** none. The prototype version of D1 uses the
  printed face.

### 4.2 D2 halo: light guide and LEDs (v1.2: behaviour superseded by §9)

- **New parts:**
  - a light guide ring (opal PC; printable in natural PETG for the
    prototype);
  - 4 LEDs (RGB, or warm white plus cool) on the board edges or a flex,
    with a driver.
- **Electronics:**
  - PWM outputs, or a small LED driver;
  - a route that stays clear of the antenna keep-out (no flex or copper
    within 17.5 mm of K8 beyond what the contract allows);
  - clear of the radar (K3 and K9).
  **Owner: hw-electronics.**
- **Power [est]:** 4 LEDs at about 2 mA, 3 V, is about 25 mW, or
  ≈ 30–40 mW at the input after conversion [est]. That is **about 1 % of
  the 3.25 VA budget at Sun Peaks (C wire)**. **In power-steal mode
  (MI) it does not fit as an ambient light:** the average budget there
  is tens of mW. So the halo is **awake-only**, and it is shed **first**,
  before the backlight, whenever the buffer is not FULL.
- **Firmware:**
  - a halo state machine tied to *actual* equipment state;
  - off in SAVING, SHED and LOW, and at night;
  - an admin setting `Halo: off / with screen / always (C wire only)`,
    default **off**;
  - the hold-up buffer sizing must not include it.
  **Owner: hw-firmware.**
- **Always-on (C wire only)** is a Stefan decision, Q-FX3.

### 4.3 D4 production: real metal band

- **New part or process:** a metal band or PVD. It must be discontinuous
  (§3, D4).
- **Electronics:** RF1 measurement with the metal fitted. **Owner:
  hw-electronics.**
- **Thermal:** metal near the sensor path changes coupling. Keep it off
  the bottom wall. **Owner: hw-mechanical.**
- **Power:** none. **Prototype:** none (non-conductive pigment).

### 4.4 D2 float and D3 facet

No new part and no electronics change. Both are CAD-checks only:
- D2: undercut against the plate, skirt clearance and antenna z;
- D3: facet versus window edge, and bed-side printability.

---

## 5. What UX will check in these renders

1. **Square:** the overall silhouette reads square in all four
   directions at the 1.5 m wall view.
2. **Chin:** no mark in the Ø18 zone. The bottom edge in x 22–40 is
   1.2 × 45°.
3. **Dark state:**
   - D1 reads as one surface.
   - D2's gap reads as a shadow, not a crack.
   - D3's facets read when unlit.
   - D4's band does not dominate.
4. **Lit state:** the screen art is the same as for C. The halo (D2,
   frame 5) is soft and never brighter than the screen.
5. **Captions** name any part that does not exist yet.
6. **Scale on the MI wall:** no direction looks bigger than C. D2 must
   not look thicker.

---

## 6. Open questions

| ID | For | Question |
|---|---|---|
| Q-FX1 | Stefan | After the renders: which one or two directions go forward to a printed UX body? |
| Q-FX2 | Stefan | D1 production lens: is a full-face glass worth a radar CR and new sensor validation, or is a printed gloss face enough? |
| Q-FX3 | Stefan | **Closed (v1.2):** Stefan, 2026-12-13 13:27 PT: keep the light effect, and keep the titanium-look band. The wall light is a requirement; the behaviour is in §9 |
| Q-FX4 | hw-mechanical | Can D2's 3 × 3 rear undercut clear the plate, the anchor heads (now at x ±41.5, concept v2.1) and the antenna z 3.2? Can D3's 30° facets be printed on the bed side? |
| Q-FX5 | hw-electronics | Halo LEDs and light guide: is there a route clear of the antenna and radar keep-outs, and what is the measured LED budget? (Only if Q-FX3 is yes) |

## 7. Prototype questions (renders cannot answer)

- Does a gloss-PEI face (D1) print with no visible sink, seam or
  radome print-through under raking light?
- Does D2's shadow gap read as "floating" on a real, slightly wavy
  wall?
- Is the halo pleasant or distracting in a dark hallway at night?
- Does the pearl band (D4) look like metal or like plastic at 1.5 m?

---

## 8. Round 1 review and round 2 (v1.1)

### 8.1 Verdict on round 1

**Reviewed:** `mech/id-futuristic` @ 4fa48a5 (CAD 916003d, render code
c6c7dd9) and `docs/mechanical-id-futuristic.md`. Mechanical's report is
#4 7680627598. I looked at the contact sheet and at
`FX2_wall_MI_evening_halo_close` and `FX4_front34_lit` at full size.
These are renders only.

**I agree with the lead.** D1–D4 read as C with a different finish. The
renders are honest and faithful to my brief, so the miss is in the brief,
not the renders. Three things keep C looking like a "printed box", and
round 1 changed none of them:
1. **The thick, equal black border.** About 18 mm on each side, plus a
   chin, round a 72 mm screen. D1 and D4 made it glossy, which only makes
   it more visible.
2. **The 29.4 mm slab side, read as one block.** D4's band and D2's
   undercut were too small to change that at 1.5 m.
3. **The silhouette.** D3's facets disappear at wall distance.

The only frame that reads as "interesting" is D2's halo close-up.

**Recommendation:** don't show D1–D4 to Stefan as the answer. Show
round 2 (§8.3), with C as the reference.

### 8.2 Rulings on round 1

1. **D4 band over the antenna wall: allowed, no break needed.**
   - K9 bans metal and metallised finishes, not colour. A dielectric
     pearl or mica filament is RF-neutral.
   - Conditions:
     - a coupon of the chosen filament reads open-circuit on a
       multimeter across 10 mm (no metal-filled or "metallic" filament);
     - any powered unit's RF1 check uses the 2-colour body.
   - Real metal or PVD still must break at the left wall and the chin
     (§4.3).
2. **UX "0.5 standoff": withdrawn.** It came from a Gate 2b note, not
   the CAD. The body sits on the plate, so K7 and D2 now say "no
   standoff". If Gate 2b adds one, it is a mechanical decision.
3. **D2 undercut:** 3.0 is not feasible: it uses up the skirt, shows the
   plate edge and the ABS-P pocket wall, and leaves 0.2 at the antenna.
   **Use an inset of ≤ 1.0 wherever an undercut is wanted.** R2 below
   gets the floating effect from colour instead of geometry.
4. **D3:** the 30° facet is unprintable face-down, so the 45° fallback
   stands. D3 does not go to round 2.
5. **D1 "flush glass":** not achievable within the contract stack (the
   glass sits 1.2 below the face). R1 below addresses this with a cover
   sheet, flagged.

### 8.3 Round 2: three bolder square directions

All keep §1 K1–K12 unless a flag says otherwise. Use the same 4 views as
§3, plus the extra frame noted for each direction. The screen art is the
existing mocks; for R1, use the dark-background variant (`screen-dark`
plus the home screen on pure black).

#### R1. Dead-front tile (near-borderless look)

**Idea.** One dark, glossy sheet covers the whole front above the chin.
When the screen is asleep there is no visible screen edge. When it is
awake, the UI's pure-black background merges with the border, so the
content seems to float edge to edge on a 109 mm black tile. That is the
"near-borderless" look, without a bigger panel (we can't get one).

- **New part (flag):** a 1.0–1.1 mm clear PC or PMMA cover sheet,
  109 wide, from the top edge down to **y ≥ −35.5**, so it stops above
  the Ø18 zone (top y −36.1). The rest of the chin stays printed (W1F,
  ALS, vents).
  - It is clear over the active area, with a black mask on the back
    elsewhere. The mask window is aligned to the **active area**, which
    is 2.88 below the panel centre.
  - Prototype: laser-cut sheet plus vinyl or screen-printed mask.
    Production: glass.
- **Seam:** sheet bottom edge to the chin is a straight, horizontal
  hairline. Render the chin in gloss black to match.
- **Flags:**
  - **Touch:** the CTP has to sense through the extra sheet. It needs
    optical bonding (OCA) with no air gap, and touch-controller tuning
    is likely. Without that, touch may fail. Owners: hw-electronics and
    hw-firmware, with a coupon test first.
  - **Sun/reflectance:** bonded, it adds one surface (about 4 % without
    AR). An AR film is needed for the ≤ 2 % target. An air gap is not
    acceptable.
  - **Luminance/power:** about 92 % transmission [est], so the backlight
    needs about +9 % drive for the 300 cd/m² floor [est]. That is small,
    but it is drawn on every wake. Owner: hw-electronics budget.
  - **Depth:** the sheet replaces the face skin above the chin, or adds
    about 1.0. CAD-check, mechanical.
  - The radar and antenna are unaffected: the sheet stops above the Ø18
    zone and is dielectric.
- **Extra frame:** the same 3/4 view asleep and awake side by side.

#### R2. Black tile on a light body (thin-slab illusion)

**Idea.** Only the **front 4 mm** is black. The rest of the body, the
side walls back to the wall, is a light, wall-like colour. At 1.5 m the
light sides vanish against the wall, and a thin black tile seems to hover
off it. This makes the "thin front slab on a recessed body" look without
recessing anything. A real recess is blocked: the left wall can't move in
at the antenna (K8), and the back parts run to ±47.3.

- **No new part:** a 2-colour X1C print with the colour swap at z 25.4
  (front 4.0 black).
- Optional ≤ 1.0 rear undercut (§8.2) for a crisp line at the wall.
- **Colours:** body warm white #E9E5DE (MI) or light warm grey #CFCBC4.
  Render both on the MI wall. Front: matte black as C, or the D1 gloss.
- **Flags:**
  - **This departs from Stefan's black-body choice (#4).** Stefan
    decides (Q-FX6).
  - The light body helps with sun heating (it absorbs less).
  - It also shows dirt more.
- **Extra frame:** a side view at 45° from 1.5 m, to show the hover.

#### R3. Soft square with underglow (pillow plus chin accent)

**Idea.**
- **Shape:** a squircle (superellipse) outline with large corners, about
  R14 in plan instead of R4. The front edges get an R1.2 fillet instead
  of the chamfer.
- **Accent:** a thin downward **underglow** from the bottom rear edge
  washes a soft line of light onto the wall below the device. It lights
  with the screen and shows actual equipment operation, using the same
  rules as the §3 D2 halo.

Geometry:
- **Plan corners R14** [CAD-check]:
  - corner arc centres at (±40.5, ±40.5);
  - clear of the mount holes (±44.3, +36 / −35, Ø8 keep-out);
  - clear of the antenna (it ends at y +40);
  - clear of the board corners, to be checked;
  - the bottom-right arc starts at x 40.5, outside the Ø18 zone
    (x ≤ 40).
- **Front edge R1.2 fillet all round:** it removes less than the
  1.2 × 45° chamfer, so K4's beam clearance holds. Mechanical to
  confirm.

Underglow:
- **New part (flag):** a light guide 1.5 wide, at the bottom rear edge
  (z 0–3), on **x −45 … +8 only**. That is clear of the radar chin
  region (x 13 … 54.5, K9) and away from the ALS optical axis. It is lit
  by 2 LEDs.
- **Power [est]:** about 15–25 mW, awake-only, shed first. The same
  rules apply as the D2 halo (§4.2): off at night, off in SAVING, SHED
  and LOW, and never the only carrier of state.
- **Firmware:** sample the ALS with the underglow off, or compensate for
  wall bounce. Owner: hw-firmware.
- **Electronics:** LED placement and routing near the chin chamber, and
  keeping their heat away from the temperature sensor. Owners:
  hw-electronics and hw-mechanical. Thermal: heat in the chin would bias
  the room reading, so validate it.
- **Extra frame:** the MI wall in the evening with the underglow on (2700 K
  room, amber "heating running").

### 8.4 What to show Stefan

- C (reference), R1, R2 and R3, each with the 4 views plus its extra
  frame.
- The D2 halo close-up can come along as "light accent, option".
- Captions must name the new parts: R1 "needs a cover sheet + bonding";
  R3 "needs a light guide + LEDs".

### 8.5 New open questions

| ID | For | Question |
|---|---|---|
| Q-FX6 | Stefan | R2 needs a light body behind a black front. Is that OK given the black choice? |
| Q-FX7 | hw-electronics, hw-firmware | R1: can the CTP sense through a bonded 1.0–1.1 mm PC/PMMA sheet, and what is the tuning path? |
| Q-FX8 | hw-mechanical | R3: do R14 plan corners clear the board corners and the bosses? Does the R1.2 front fillet hold the radar beam clearance? |

---

## 9. Wall light: behaviour spec (v1.2, for an electronics CR)

**Status.** Stefan (2026-12-13 13:27 PT): "the light effect is a nice
touch, lets keep that. i do like the titanium-looking band as well." The
wall light is now a requirement. This section is the UX behaviour that
electronics scopes a CR against. It supersedes the §4.2 behaviour notes
and applies to whichever geometry mechanical's band-plus-light variants
use (a rear-edge halo or a bottom underglow).

**Terms.**
- "Lit screen" means GLANCE or ACTIVE (ux-wake-buffer §2).
- "Night" is the same definition as the screen night cap (ux-direction
  §3).
- "Running" means the **actual** equipment state from terminal sense:
  calling heat, cooling or fan. It never means the request.

### 9.1 What the light means

The light has **one job: show what the equipment is actually doing**,
plus a neutral glow while the screen is lit. It never carries anything
else.

| Actual state | Light | Notes |
|---|---|---|
| **Heat running** | **Amber** (about #FF8A2A, warm) | Including slow radiant heat at Sun Peaks |
| **Cooling running** | **Blue** (about #3D8BFF) | |
| **Fan only running** | **Teal** (about #2EC4B6) | Only where a G wire is configured |
| **Idle**, including "waiting" (compressor rest, start-up wait) and "blocked" (dew point) | **Neutral warm white** (3000 K) at half the running level, **only while the screen is lit**. Otherwise off | Waiting is never shown as running. It is the screen's job to say why |
| **State unknown or not trusted** (sense blanking, `Power interrupted`, `unexpected_live`, `… state unknown`, setup, update in progress) | The same as idle. Never a running colour | The colour is withdrawn whenever the screen withdraws the word |
| **Faults and alerts** | No special light: **no red, no blinking** | Alerts live on the screen and in HA |

Rules:
1. **The light is redundant.** Every state it shows is also on the
   screen in words. Colour is never the only carrier (guidelines). The
   amber/blue pair stays distinguishable for common colour-vision
   deficiencies, and teal is used only with a G wire.
2. **No animation** except a 1.0 s fade in and out, and a 1.0 s
   cross-fade when the state changes. No pulsing, breathing or flashing,
   ever.
3. It **follows the actual state with the same debounce as the screen's
   equipment line.** It doesn't change on a setpoint tap or a mode
   change until the equipment really changes.
4. **No decorative modes:** no colour picker, no scenes, and no HA
   `light` entity that could set arbitrary colours (§9.5). Otherwise
   amber could mean anything.

### 9.2 When it is on

| Setting (`Wall light`) | Power stealing (Mercer Island) | C wire (Sun Peaks) |
|---|---|---|
| **Off** | Never | Never |
| **With screen** (**default**) | Only while the screen is lit. It fades in with the first lit frame and out with the screen fade | The same |
| **While running** | **Not offered** (the option is hidden) | While the equipment actually runs, even with the screen dark. Plus the idle glow while the screen is lit |

Hard rules, for every setting and power mode:
- **Off whenever the power budget is not comfortable:**
  - power stealing: off at buffer level 1 (Low) or deeper, and while
    Recovering (ux-wake-buffer §5.1);
  - off during the Q-B4 backup-recharge cap (§5.2a), in SHED, and while
    the hold-up cell is not ready;
  - on C wire: off whenever the firmware is limiting the backlight.

  The light is shed **before** any backlight reduction.
- **Never draws on the hold-up reserve.** On power loss it goes off at
  once (no fade), before the last-gasp sequence.
- **Boot:** off until the first lit frame (`Starting up`), so not before
  the 0.47–1.18 s display start.
- **The buffer session profile (ux-wake-buffer §4) does not include the
  light.** It only runs on surplus, so the buffer size must not grow for
  it.
- **Night:**
  - *With screen*: it follows the screen at the night level (§9.3).
  - *While running*: it is **off at night by default**. An admin can
    choose `dim` (§9.5).
  - Radiant heat at Sun Peaks runs for hours, and a hallway glowing all
    night is not the default.

### 9.3 Brightness [proposal; tune on the prototype]

Values are wall luminance on a white matte wall, measured 10 mm from the
lit edge.

| Situation | Target | Notes |
|---|---|---|
| Running, bright room | up to **20 cd/m²** | The maximum electronics sizes for. In daylight it may barely show, and that's fine |
| Running, ordinary indoor light | **ALS-scaled**, about 5–10 cd/m² | Never brighter than 0.25 × the screen white at that moment |
| Idle glow (screen lit) | **0.5 ×** the running level | |
| Night (*With screen*, or *While running* set to `dim`) | **≤ 2 cd/m²** | Visible in a dark hallway without lighting it |
| Admin `Brightness` | Scales the running maximum, 20–100 % | Default 60 % [proposal] |

Electronics requirements from the UX side:
- **No visible flicker at any level.** Use constant-current drive, or
  PWM ≥ 20 kHz, with no audible noise.
- ≥ 256 steps, with smooth fades down to the night level, and a stable
  lowest step with no colour shift.
- Separate control of amber, blue, teal and warm white. RGB+W (or RGBW)
  is the expected minimum. RGB alone won't give a good warm white [est].
- **Latency:** the light must not appear before the screen frame. It
  may lag by ≤ 100 ms.

### 9.4 Sensor interaction rules (acceptance for the CR)

**Light sensor (ALS, chin at −31):**
1. **The ALS must not see the wall light.** Firmware either:
   - samples the ALS only with the light off (blank the LEDs for one ALS
     integration window, ≤ 100 ms, no more than once every 5 s; the
     blank is hidden inside the fade or below visibility), **or**
   - synchronises the LED PWM so it is off during integration.

   Electronics picks the method. Firmware owns it.
2. **No feedback loop.** ALS-driven brightness must not rise because
   the light raised the ALS reading.
3. **Bench check:** at 10 lux ambient, the ALS reading with the light at
   maximum versus off differs by ≤ 5 %.

**Temperature sensor (chin chamber):**
1. The **LEDs and driver sit outside the sensor chamber**. The light
   guide doesn't run through the inlet or outlet air path.
2. **Thermal acceptance:** in *While running* at maximum brightness for
   2 h, on a wall in still air, the room-temperature reading shifts by
   **≤ 0.1 °C** against the light off. Firmware compensation is not an
   acceptable way to pass.
3. In power-stealing *With screen* use, the duty is low. It is still
   tested at a GLANCE every 60 s for 1 h, with the same ≤ 0.1 °C limit.

**Radar and Wi-Fi:** the LEDs, flex and light guide stay outside the
Ø18 keep-out and clear of the chin radar region (x 13 … 54.5) and the
antenna keep-out (K3, K8, K9). The P-RAD and RF1 checks are run with the
light on at maximum, because LED drive switching is a noise source.

### 9.5 Settings and Home Assistant

**On the device:** `Settings › Display › Wall light`, admin-only (the
same protection as `Wake distance`). Guests at Sun Peaks can't change
it.
- `Mode`: Off / **With screen** (default) / While running (shown only
  on C wire).
- `Brightness`: 20–100 % (default 60 %).
- `At night`: Off / Dim. This applies only to *While running*. The
  default is Off.

**In Home Assistant** (admin entities; the device stays fully usable
standalone):

| Entity | Type | Values |
|---|---|---|
| `select.<device>_wall_light_mode` | select | `off`, `with_screen`, `while_running` (the last only on C wire; firmware rejects it in power-steal mode) |
| `number.<device>_wall_light_brightness` | number | 20–100 %, step 10 |
| `select.<device>_wall_light_night` | select | `off`, `dim` |
| `sensor.<device>_wall_light_state` | diagnostic sensor | `off`, `idle`, `heat`, `cool`, `fan`, `shed` |

- **There is no HA `light` entity**, and automations can't set colours
  (§9.1, rule 4).
- A change from HA takes effect on the next state change or wake. It is
  never shown as a remote-change banner.

### 9.6 Power, for the CR [est; electronics replaces]

- Running at the 20 cd/m² maximum is about 30–40 mW at the input [est,
  §4.2]. Typical indoor levels are about a third of that.
- **Sun Peaks, While running:** about 1 % of the 3.25 VA budget while
  running [est].
- **Mercer Island:** only on surplus, while the screen is lit, and shed
  first. The average added draw is negligible, and it isn't included in
  the buffer sizing.

### 9.7 What the CR must state (electronics)

1. LED part and count, the channels (RGBW), and the driver type and
   current.
2. GPIO or driver interface and the PWM frequency.
3. Placement relative to the K3, K8 and K9 keep-outs and the sensor
   chamber.
4. Power at the §9.3 levels in both supply modes.
5. The ALS blanking or sync method.
6. The thermal test plan for §9.4.
7. Any effect on P-RAD and RF1.

Firmware then specifies:
- the state mapping (§9.1);
- the shed order (§9.2);
- the HA entities (§9.5).

UX reviews both.

---

## 10. Round 2 review (v1.3)

Renders: `mech/id-futuristic` @ 9527d24 (CAD 0d92ca4, render code
6d04d28), report #4 7682522353, notes in
`docs/mechanical-id-futuristic.md` "Round 2".

**Inspected (renders only):**
- `round2/contact_sheet.png`;
- `R1_asleep_awake.png`;
- `R1P_wall_MI_evening_halo_close.png`;
- `R3P_wall_MI_evening_glow_close.png`;
- `R2P_front34_lit.png`;
- `R3P_front34_lit.png`;
- `R2W_wall_MI_side45.png`.

These say nothing about print quality, how the band reads in real light,
the real light level on a wall, or touch through a cover sheet.

**Verdict: round 2 does what round 1 didn't.** R1, R2 and R3 read as
three different objects, not finishes on C. The set can go to Stefan
**after fix F1** (§10.5). F2–F4 are nits.

### 10.1 (a) Does the R3 R1.2 fillet meet K4? Yes

K4 exists for beam clearance, not for the chamfer shape. The fillet is
tangent at the same 1.2 inset and mechanical calculates a 0.774 margin,
which is above the 0.5 floor. K4 is reworded (v1.3) to accept either
edge, provided the setback and margin hold.

- The first-layer step of 0.66 on the fillet is a print question.
  Mechanical prints a coupon: R1.2 fillet against a 0.6 × 45° lead-in on
  the fillet. It goes with whichever looks clean face-down on PEI.
- If a lead-in is added, recompute the margin at x 22–40.

### 10.2 (b) Light levels in the renders

The light must look the way the product will look. It is not boosted
to make the render read.

1. **Render to wall luminance, not to emitter power.** Both the halo and
   the underglow are rendered to the §9.3 targets measured on the wall
   10 mm from the lit edge:
   - evening, ordinary indoor light: **about 8 cd/m²**, running state;
   - bright room: up to the 20 cd/m² cap.
   Mechanical's 0.25 × screen white is the right ceiling. "Lamp level
   plus 0.25 ×" for the underglow is not on the §9.3 scale; replace it.
2. **A faint underglow is an honest result.** It lights a thin strip
   below a black body, and the eye sees less of it than a halo
   all round. Don't raise it above the cap to compete. If it reads as
   nothing at 8 cd/m², that is a finding for Stefan, not a render fix.
3. **Add one frame per light** at the 20 cd/m² cap (evening). Caption it
   "maximum". Stefan then sees the whole range.
4. **My read:** the halo carries the effect much better than the
   underglow at the same level. It is visible all round the body and it
   outlines the square, which is the "interesting" part. The underglow
   reads as a reflection.

### 10.3 (c) R1's lighter asleep square: acceptable for exploration only

In `R1_asleep_awake.png` the active area shows as a lighter grey square
inside the black mask. That breaks R1's one idea (no visible screen edge
when asleep). It's fine in an exploration render, with a caption. It is
**not** the production intent.

- **Caption the frame:** "Asleep: panel edge visible through a clear
  window. A dead-front treatment would hide it; not yet designed."
- **K11 still holds:** no tint over the active area that would drop the
  awake floor below 300 cd/m². Hiding the square has to come from:
  - **matching the mask to the panel**, so the back mask is printed in
    the dark grey of the panel when off, not pure black (preferred; no
    power cost); or
  - **a light neutral tint, ≤ about 10 % absorption**, only if
    electronics budgets the extra backlight drive (≈ +11 % [est]) on
    top of R1's +9 %. Owner: hw-electronics. Not applied.
- Prototype question: whether the edge is visible on a real panel in a
  hallway, and at what angle (§10.7).

### 10.4 (d) R3 light-guide depth: 1.0 is accepted

- **1.0 × 3.0 is accepted.** The 1.2 wall matters more than the light
  output. A 1.5 guide is not worth a thin wall next to the chin.
- Light output through 1.0 is an electronics question (LED choice and
  count, §9.7). If it can't reach the §9.3 levels, that's reported, and
  the guide depth isn't increased.
- The guide stays outside the sensor chamber and the inlet/outlet air
  path (§9.4).
- **Fix the ABS-P pocket corner** (0.988 against the 1.0 rule): round it
  to ≥ R1. That's mechanical's, and it's a nit.

### 10.5 Fixes before Stefan sees the set

| # | Severity | Fix |
|---|---|---|
| F1 | **Blocker** | **Lit frames contradict the light meaning.** The halo and underglow frames show **amber** with a screen that says `○ Not calling`. Under §9.1, amber means a confirmed heat call. With `Not calling` the light is warm white at 0.5 ×, or off. Use the new mock `docs/ux-id/screen-home-mi-f-calling.svg` (heat, set 70, room 68 °F, `● Calling for heat`) for every amber frame. Or keep `Not calling` and render the light warm white at 0.5 ×. Re-render the R1+/R2+/R3+ lit frames; the geometry doesn't change |
| F2 | Nit | Re-render the halo and underglow to the §10.2 levels, plus one "maximum" frame per light |
| F3 | Nit | Caption R1's asleep frame per §10.3 |
| F4 | Nit | In `R2W_wall_MI_side45.png` the screen reads washed out. That's the cover reflecting the wall at 45°, which is plausible. Caption it "reflection at 45°, render" so it isn't taken as a legibility result |

### 10.6 Which combos carry the light and the titanium band best

Stefan wants both the light and the titanium-look band. Ranked:

1. **R3+ with the halo (not the underglow), titanium band z 12–26,
   black front and rear.** It's the most "interesting" silhouette
   (soft square) and it keeps the black body. The band shows on the side
   at 3/4, and the halo lights round the rounded outline.
   - **Flag:** R14 corners need the board's top corners rounded R11.3.
     That is an **electronics change** on the module/antenna corner.
     Without it the corners max out at R5.1 (FDM) or R3.2 (O31). An
     **R3-lite at R5** still reads softer than C (R4 → R5 is small,
     though); render it if electronics says no.
   - The halo needs the D2 light guide and LEDs (§4.2, §9).
2. **R1+ (dead-front tile) with band and halo.** The most futuristic
   front, but with the most open items: the cover sheet and OCA bond
   (panel retention becomes the bond; service flag), touch through the
   sheet (Q-FX7), AR film, and the dead-front fix in §10.3.
3. **R2+ (black tile on a pearl body).** The pearl body is the band at
   full height, so it shows the titanium look best. But it's not a black
   body, so it depends on Q-FX6 (Stefan). Show it as "if you'd consider a
   light body".

The underglow is the weakest way to carry the light. Keep it as an
option on R3 only. A halo and an underglow together aren't recommended:
two light lines on one device means one meaning shown twice.

**First print (UX view):** C geometry plus the titanium band (2-colour,
no new part). It tests the band in real light at no risk. The light
needs the electronics CR (§9.7) before it can be printed with a guide.

### 10.7 Open items and prototype questions

| ID | For | Item |
|---|---|---|
| Q-FX9 | hw-electronics | R3: can the board's top corners be rounded R11.3 (module/antenna corner)? If not, R3-lite at R5 |
| Q-FX10 | hw-electronics | R1: is a ≤ 10 % neutral tint over the active area budgetable, or is the matched-grey mask the only route (§10.3)? |
| Q-FX11 | hw-ux | `Calling for heat` at primary-tier size (60 px) doesn't fit the 480 px call band. The mock squeezes it. Fix the size or wording rule in ux-direction §4 at the next apply |

Prototype questions (renders can't answer):
- Does the pearl "titanium" band read as metal or as grey plastic in
  daylight and at 2700 K?
- Is the halo visible at about 8 cd/m² in an evening hallway at 1.5 m,
  and does it look intentional or like a light leak?
- Can the R1 panel edge be seen when asleep, and from what angle?
- Does the R1.2 fillet print clean face-down, or does it need the
  lead-in?

### 10.8 Re-check of the fixes (v1.4)

Renders: `mech/id-futuristic` @ 65036c2 (CAD 07988d8, render code and
captions f1fc35b), report #4 7683956388.

**Inspected (renders only):**
- `round2/contact_sheet.png`, plus a full-resolution crop of the last
  tile;
- `R3H_front34_lit.png`;
- `R3H_wall_MI_evening_halo_close.png`;
- `R3P_wall_MI_evening_glow_max_close.png`;
- `R1_asleep_awake.png`.

**Verdict: APPROVED for Stefan**, with two sheet-only items that need no
re-review:

1. **The round-1 D2 halo tile** (last row, "2700 K, old level") still
   shows amber with `○ Not calling`. That is the F1 contradiction. Drop
   it from the sheet. It's superseded by the R1+/R2+/R3H halo frames.
2. **The underglow MAXIMUM frames** clip to near-white next to the body.
   White means idle (§9.1). Add to the caption: "hue clips in the render;
   the product light is amber".

**Fixes:**
- **F1 fixed.** Every amber frame I checked shows `● Calling for heat`.
- **F2 fixed.** The levels are 8.0–8.4 running and 19.3–20.6 maximum.
- **F3 fixed.** The caption is as specified.
- **F4 fixed.** The caption is as specified.
- **The ABS-P corner** now passes at 1.000.

**Underglow maximum, about 3 % over 20 cd/m²: accepted.** It's render
calibration noise on a render-only level. The 20 cd/m² cap is a product
limit, which electronics and firmware enforce and the bench measures
(§9.3). The render doesn't set it. Caption it as "≈ 20".

**R3H (R3 + halo + band): accepted.** It's the §10.6 pick 1 as
specified: black front and rear, a pearl band at z 12–26, and a halo
following the R14 corners. At 8 cd/m² the halo outlines the soft square
and reads clearly as amber. The band shows at 3/4. Its captions carry
the Q-FX9 board-corner flag and the R3-lite fallback.

**Night cap (mechanical's note).** 0.25 × a 15 cd/m² night screen would
allow 3.75 cd/m². The §9.3 night limit of **≤ 2 cd/m²** is lower, so it
applies. The rule is the lower of the two.

**Scene note.** The halo reads stronger than the underglow partly
because the low lamp shades the wall above the device. That's the
prototype question already in §10.7.

---

## 11. Store relief slots on the right wall (v1.5, #9 M-2)

Source: #9 7713123966 (M-2), mechanical's proposal from calculation only;
no CAD or render yet. **4 slots, 1.6 (y) × 19 (z)**, at y −30.6 / −28.2 /
−25.8 / −23.4, running z 4 … 23, in the right wall. Frame: z 0 is the
wall and z 29.4 the face. They are the store cell's gas exit into the
room.

**What they look like.** Seen from the side, they are a short stack of
horizontal gills 8.8 mm tall in the lower third of the right face. They
are invisible head-on and visible at 3/4 from the right. They're fine as
a part of the design. The only problem is **where they sit against the
band**:
- In R3H and R1+ (band z 12 … 26) the proposed slots **cross the colour
  change at z 12** and stop 3 mm short of the band's top edge. A slot
  cut through the colour line makes the band look broken or misprinted.
  That's the one thing to avoid.
- In R2+ the whole side is pearl (colour change at z 25.4), so the slots
  sit in one colour. As proposed they're fine.

They can't hide **behind** the band: the band is a flush colour range,
not an overhang, and the exit must face the room. They don't need to
move in y: y −31 … −23 is on the straight wall in every direction (R3's
R14 arcs start at y −40.5) and outside the antenna (K8, left wall).

### 11.1 Ruling: accept, with the placement depending on the direction

| Direction | Placement | Notes |
|---|---|---|
| **R3H, R1+, C plus band** (band z 12 … 26 on black) | **V1, preferred:** black zone only, **z 4.0 … 11.0** (≥ 1.0 web to the halo guide below, ≥ 1.0 to the band edge). Black on black: practically invisible at 1.5 m | Open area is 4 × 1.6 × 7 ≈ 45 mm² against 122. Use it only if E-6 sizing shows that's enough |
| | **V3, if the area is needed:** two rows split by a **1.0 web centred on the colour change**: z 4.0 … 11.5 and 12.5 … 23.0 (≈ 115 mm² [calc]) | It reads as a 4 × 2 grille aligned to the band, so it looks designed. The colour change never falls inside a slot |
| | **Rejected:** continuous z 4 … 23 across the colour change | |
| **R2+** (pearl body) | As proposed, z 4 … 23 continuous | Dark slots on a light body are more visible. Apply the styling rules below |

### 11.2 Constraints (all directions)

1. **Exit faces the room.** Only through the right side wall. Nothing
   goes through the rear face, the skirt or the plate. Slot z ≥ 4.0, so
   the gas leaves above the rear edge and the halo guide.
2. **Styling:** they match the chin outlet slots (K6): **1.6 wide**,
   full-radius ends (R0.8), equal pitch (2.4), all ends aligned on a
   z line, parallel to the face. No chamfers and no contrasting colour
   inside the slots. The slot wall takes the colour of the zone it is in.
3. **No bright metal visible through the slots** at any angle from the
   front hemisphere. The stainless VH and the can sleeve sit behind the
   slots: give VH a dark finish (e.g. black oxide or a dark coating that
   stays non-combustible), or show by render that the line of sight ends
   on dark plastic. A silver glint through black gills reads as damage.
4. **No light leaks through the slots** when the halo or the backlight
   is lit (§9). Check it in the lit evening frame and on the bench.
5. **No dummy slots on the left wall** for symmetry. A vent that isn't
   a vent is decoration, and blind grooves trap dust. One-sided vents
   are normal on wall devices.
6. **K6 flag (mechanical, firmware):** these are new openings into the
   body. K6 says any change to the sensor air path repeats the sensor
   validation. The dam ribs separate the store channel, but the body
   self-heating check must be run **with the slots open**.
7. **Touch/probe (hw-reviewer, electronics):** a 1.6 slot admits a
   paperclip. E-M2 (no exposed copper in the channel) must hold. That's
   a safety review item, not UX.
8. **No user-facing "vent" state.** A vented cell shows up as the
   existing store service alert (#9, ux-wake-buffer §6.3). The text never
   mentions gas or venting. A vented unit is a replacement, so residue on
   the band or the wall below is accepted for that fault.

### 11.3 Render request (mechanical, when the CAD has the slots)

- R3H side 3/4 from the right, daylight and evening halo, with **V1 and
  V3** side by side.
- R2+ side 45° from 1.5 m, with the slots as proposed.
- One close frame at 300 mm, to check rule 3 (no metal visible).

### 11.4 Prototype questions

- Are the black-zone slots (V1) visible at all at 1.5 m in a hallway?
- Does the V3 grille read as intentional in pearl, or as a cheap
  speaker grille?
- Does any halo light escape through the slots in a dark room?