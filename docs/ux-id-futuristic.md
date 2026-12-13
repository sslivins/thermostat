# ID exploration brief: "more futuristic" square directions (draft v1.0)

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
| K4 | **Radar beam clearance** | Nothing may come forward of the face plane, or into the beam cone above the bottom bevel line, within x 22–40. **The bottom edge treatment stays at 1.2 × 45° in x 22–40** (calculated clearance 0.78 mm, 0.51 mm at worst-case d1). The beam is ±32.5° horizontal and ±26.5° vertical |
| K5 | **ALS** | Ø3 at (−31, −46.05). Open hole or a flush clear pipe. Unobstructed and untinted unless electronics recalibrates (§4) |
| K6 | **Sensor airflow** | The underside inlet slots and the front chin outlet slots (6 × 1.6 mm) stay, at the same open area and in the same chamber. Restyling is allowed only if the open area and path are unchanged; anything else repeats the sensor validation |
| K7 | **Wall plate and depth** | A hidden plate inside the body skirt. The minimum outer skirt for box mounting is **97.3 mm** (§3 of the concept). Depth is **29.4 mm**. The 0.5 mm rear standoff stays |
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
  reads as a 3 mm shadow band, with the 0.5 mm standoff behind it.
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
| Standoff | 0.5 (unchanged) |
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

### 4.2 D2 halo: light guide and LEDs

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
| Q-FX3 | Stefan | D2 halo: is it wanted at all? If so, is it "with screen" only, or "always" on the C-wire (Sun Peaks) units? The UX recommendation is with screen only, default off |
| Q-FX4 | hw-mechanical | Can D2's 3 × 3 rear undercut clear the plate, the anchor heads (now at x ±41.5, concept v2.1) and the antenna z 3.2? Can D3's 30° facets be printed on the bed side? |
| Q-FX5 | hw-electronics | Halo LEDs and light guide: is there a route clear of the antenna and radar keep-outs, and what is the measured LED budget? (Only if Q-FX3 is yes) |

## 7. Prototype questions (renders cannot answer)

- Does a gloss-PEI face (D1) print with no visible sink, seam or
  radome print-through under raking light?
- Does D2's shadow gap read as "floating" on a real, slightly wavy
  wall?
- Is the halo pleasant or distracting in a dark hallway at night?
- Does the pearl band (D4) look like metal or like plastic at 1.5 m?
