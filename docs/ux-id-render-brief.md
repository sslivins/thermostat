# ID render brief: what the P40 thermostat could look like (draft v1.3)

Issue [#4](https://github.com/sslivins/thermostat/issues/4). Owner: hw-ux.
Renders: hw-mechanical. Status: **brief for mechanical; flags for the lead.**

Stefan (12 Dec 11:51 PT): "can the team do some mockups of what we think the
actual ID will look like?"

This brief sets the industrial-design direction for the renders. It is not
CAD, and it contains no product code. The screen images in `docs/ux-id/` are
**mock art** for the renders, not firmware screenshots.

**Inputs (read 2026-12-12):**

| Input | Where |
|---|---|
| P40 CAD, 109 mm face, 29.4 mm deep, face-down print, 1.2 mm bezel strip, chin with sensor-chamber slots and the reserved Ø8 window | `mech/g2a-concept` @ 0b3e152: `mechanical/out/P40/`, `params/base.csv`, `candidates.csv`, `build.py`, concept v1.8 §3.3, §10, §14.2, §14.6, §14.15 |
| Colour black (Bambu PC FR Black 63100) | #4 comment 7658547921 (Stefan) |
| Bezel strip 1.2 mm accepted, no extra depth | #4 comment 7657365586 (lead) |
| Window centring target 0 … +1.0 mm | `docs/ux-wake-buffer.md` §8.1 |
| PIR EKMB1303112K, black lens | lead brief; Panasonic drawing below |
| Screen layout, sizes, words | `docs/ux-direction.md` v10.9 §1, §4.0, §4.1, §6 |

**Evidence types:** [cited] from a drawing or document; [CAD] from the P40
model as generated; [calculated]; [est]; [proposal]. Nothing here has been
built, printed or seen on a wall.

---

## 1. Fixed (ruled) and not varied in any render

- Square face **109 × 109 mm**, depth **29.4 mm** [CAD]. Body pushes onto a
  hidden wall plate.
- **Matte black** body.
- Touch through the module's own CTP glass, behind a **1.2 mm** printed
  bezel strip. The glass sits **1.2 mm** below the face (glass front z 28.2,
  face z 29.4) [CAD].
- **Window** 72.86 × 71.18 mm, centre (0, +0.5). Visible borders: top 18.4,
  chin 19.4, sides 18.1 mm [CAD, concept §14.6].
- Chin features [CAD]:
  - 6 front sensor-chamber slots, 1.6 × 6.5 mm, at x −12.5 … +12.5 on a
    5 mm pitch, y −50.3 … −43.8;
  - a Ø8 reserved window at (+30, −47.05) for the PIR;
  - an ALS window Ø3 at (−32, about −47) (concept §14.2, B18; **not yet in
    the CAD**, add it for the renders).
- Other vents [CAD]: 6 underside inlet slots, 4 side intakes per side above
  the baffle, 10 top exhaust slots; recovery pinhole Ø2 on the underside at
  x −32.
- Face-down FDM print on the X1C; the face takes the bed finish.
- No ring, no dial, no logo on the face, no Nest look.

**Not live: the 101 mm face (P40U).** It was retired in concept v1.2: the
real panel doesn't fit it, and it fails the 17.5 mm antenna keep-out (#6
7638060075; concept §14.6 makes 109 mm the smallest face that holds it).
I don't ask for a 101 mm render. If Stefan wants a smaller face later, it
needs a different antenna route first.

---

## 2. Flags that need a ruling or a check

| # | Flag | For | UX position |
|---|---|---|---|
| **F1** | **The EKMB1303112K is not a ~1 cm dome.** Its Panasonic drawing is the **long-distance detection type** (model pattern EKM\*\*\*03\*1\*\*, spec drawing Rev 1.0, DKC-D09-D01, [ast-ind-250526.pdf](https://industrial.panasonic.com/cdbs/www-data/pdf/EWA0000/ast-ind-250526.pdf), accessed 2026-12-12). Read from the drawing's text layer [cited; which number belongs to which feature is my reading, est]: lens **Ø20.7**, recommended panel hole **Ø21.2 +0.2/0**, about 20.2 mm overall height, and Note 1: "install it with the lens exposed at least **7.1 mm**". That doesn't fit the chin: the visible band is 19.4 mm tall, the CAD window is Ø8, and the lens would stand ≥ 7.1 mm proud of the face (depth at the lens ≥ 36.5 mm). A long-distance pattern also works against the walk-past limit (ux-wake-buffer Q-W6). | lead, electronics, mechanical | **Re-select:** a Panasonic standard- or short-range type with a lens that fits a ≤ Ø10 window and sits flush to 0.5 mm proud, with its drawing. Until then the renders use a **placeholder** (§3, A and B) and show the specified part once as a ghost (A-ghost). If I've misread the drawing, mechanical corrects it from the image. |
| F2 | **No IR window in front of this PIR.** The lead's example B was "PIR flush behind a black IR window". The EKMB has its own Fresnel lens, and the maker's note asks for it to be exposed. A flat cover in front of it isn't covered by the maker's guidance and would cut range and pattern [est]. A separate IR window only works with a bare pyroelectric element and our own lens: new electronics, out of scope. | lead | Variant B keeps the lens **exposed and flush** instead. |
| F3 | **Edge treatment and the face-down print** (variant C). A 45° chamfer on the front perimeter prints well face-down; a radius on that edge starts with near-horizontal overhangs on the bed and prints poorly [est]. Plan-view corner radius > 2.2 mm needs a matching inner radius and plate corners. Any front-edge chamfer near the can must keep the O31 walls ≥ 2.0 mm (top edge, x −7.5 … +44.5). | mechanical | Chamfer, not radius, on the front edge. Mechanical confirms the O31 check. |
| F4 | **Full-bleed glass** (variant D) is a production idea only: a custom bonded cover lens, ink border, re-tuned touch, and every chin vent and the PIR moved off the front (glass blocks the PIR's band). Not printable, not for the prototype. | lead | Render once for Stefan, clearly captioned "production concept, not planned". Lead may drop it. |
| F5 | **Chin centring.** The chin features centre at y −47.05 (on the sensor chamber), 2.25 mm below the centre of the visible chin band (−44.8). They can't move up without opening the slots above the baffle. | — | Accept. It reads as "sitting on the bottom edge", which is fine. |
| F6 | **ALS/PIR symmetry.** ALS at x −32 and PIR at +30 are 2 mm off mirror. | electronics, mechanical | Variant B mirrors them (±31) if the button-tab/ALS tab can move 1 mm. Otherwise accept. |

---

## 3. Variants (four worth showing Stefan)

| Variant | One line | Changes from CAD @ 0b3e152 | Feasibility |
|---|---|---|---|
| **A. Baseline as modelled** | The P40 exactly as the CAD has it, sharp edges | None, except: add the Ø3 ALS window; fill the Ø8 window with a **placeholder PIR lens** (black faceted dome, Ø8 visible, flush to +0.5 mm), captioned "PIR size pending (F1)". A light 0.2 mm render-only edge break so edges don't alias | As modelled. CAD-checked |
| **A-ghost** (one extra frame, not a design) | What the specified EKMB1303112K would look like | Front 3/4 and side profile of A with a semi-transparent Ø20.7 dome standing 7.1 mm proud at (+30, −47), overlapping the window edge and the face bottom edge | Shows why F1 needs a ruling. Not a proposal |
| **B. Quiet chin** | The same body, with a calmer chin | PIR lens **flush** (0 to +0.5 mm) in a Ø(lens + 0.4) window with the 45° outward chamfer from concept §14.2. ALS behind a **flush dark-tinted light pipe**, not an open hole. ALS and PIR mirrored at x ±31 (F6). The 6 slots stay. Slot ends get a 0.3 mm chamfer so they read as one grille | Printable. Needs the right PIR (F1), a light pipe from an established maker (electronics) and the ±31 tab move (F6) |
| **C. Softened edges** (on top of B) | Less "printed box", same size | Front perimeter **1.2 × 45° chamfer**. Window step **0.6 × 45° chamfer**, which hides the 1.2 mm shadow line and stops fingers catching. Plan-view corners **R4** outside / **R1.8** inside, plate corners R1.5. Rear edge (to the wall) **0.5 mm reveal**: inset 0.5 mm over the last 1.5 mm of depth so wall unevenness and the plate seam stay in shadow | Chamfers print face-down (F3). The window chamfer widens the opening at the face by 0.6 mm per side, but the chamfer is bezel colour, so the lit area is unchanged. Mechanical checks O31 walls and the plate fit at the corners |
| **D. Full-bleed glass** (production concept) | One black glass face, edge to edge | 107 × 107 mm bonded cover lens (1 mm plastic lip round it), black ink border with the window clear, ALS behind IR-transparent ink, PIR moved to an underside or side port, chin vents moved to the underside | **Not for the prototype** (F4). Render only if the lead keeps it |

**UX recommendation for the prototype: B + C.** A is the reference; D is for
the conversation only.

---

## 4. Views

Render only what's listed, so the set stays small (about 14 images).

| View | A | A-ghost | B | C | D |
|---|---|---|---|---|---|
| 1. Front 3/4 (yaw 30° right, camera 10° above the face centre), studio, light grey backdrop | lit + dark | ✓ | lit | lit + dark | lit |
| 2. Side profile, orthographic, wall plane shown, depth dimension 29.4 (and 36.5+ at the ghost lens) | ✓ | ✓ | — | ✓ | — |
| 3. Wall scene at true scale beside a light switch, Mercer Island and Sun Peaks | — | — | — | MI + SP | SP |
| 4. Chin close-up: 30° below the face, 20° yaw, framing the bottom 30 mm, underside slots visible | ✓ | — | ✓ | ✓ | — |

Variant C carries the wall scenes because it is the recommended direction.
If mechanical only has time for one wall scene, use C at Sun Peaks.

**Wall scene setup** (the dimensions marked [est] are assumptions until the
sites are measured, ux-direction Q3):

| Item | Value |
|---|---|
| Wall | Flat matte paint, light warm white: MI sRGB #ECE9E2, SP #F2F0EB [proposal] |
| Thermostat | Centre 1.45 m above the floor [est] |
| Light switch | White rocker on a **standard North American single-gang plate, 69.9 × 114.3 mm** (2.75 × 4.5 in) [convention, est], centre 1.20 m above the floor [est], 150 mm edge-to-edge to the left of the thermostat [est] |
| Camera | 1.5 m from the wall, eye height 1.6 m, aimed at the thermostat, 50 mm full-frame equivalent (natural perspective, no wide-angle swell). Keep the switch and a door-frame edge in frame for scale |
| Screen | MI: `screen-home-mi-f.png` (°F, fan shortcut). SP: `screen-home-sp-c.png` (°C, no fan) |
| Also at SP, one frame | Evening, a single warm lamp (2700 K, about 50 lux on the wall), screen at the night level (below) |

---

## 5. Screen content (mock art)

| File | Use | State |
|---|---|---|
| `docs/ux-id/screen-home-sp-c.svg` / `.png` | SP renders and studio views | Home, heat mode, set **21.0 °C**, room **20.6 °C**, `Not calling`. Source line `Inside · Living · 3 min`. No fan (no G) |
| `docs/ux-id/screen-home-mi-f.svg` / `.png` | MI wall scene | Home, heat mode, set **70 °F**, room **70 °F**, `Not calling`, Fan shortcut (off). Source line `Inside · Hall · now` |
| `docs/ux-id/screen-dark.svg` / `.png` | Dark frames | DARK: backlight off, nothing shown. **Don't use it as an emissive texture.** Render the window as the unlit panel material (§6) |

- The PNGs are 480 × 480, rendered from the SVGs (Edge headless). Use the
  PNGs in the renderer so the fonts don't change.
- **Mapping:** the 480 × 480 image maps to the **71.86 × 70.18 mm** active
  area (pixels are 0.150 × 0.146 mm, so squash 2.3 % vertically). The active
  area is centred in the window, so a **0.5 mm unlit black border** shows
  inside the window edge on every side.
- **Sizes check** at that mapping [calculated]: measured digits ≈ 12.7 mm cap
  (glance ≥ 12), mode word and `Not calling` ≈ 6.1 mm cap (primary ≥ 6),
  labels ≈ 2.7 mm (secondary ≥ 2.5), `−`/`+` targets ≈ 12.6 × 12.3 mm and Fan
  ≈ 18.6 × 12.3 mm (≥ 12), all ≥ 3 mm from the corners.
- **There is no "ambient" or always-on frame on purpose.** At capped installs
  always-on is hidden (ux-wake-buffer §3.5), and guideline 28 rules out a
  clock face. "Dark" is the honest idle look: a black glass square.
- **Words:** 20.6 °C below a 21.0 °C setpoint with `Not calling` is the lead's
  example of idle (inside the control deadband [assumed]). It's render art;
  the real words come from the control state.
- **No logo, no brand name, no fake notification** anywhere on the screen or
  the body.

**Screen brightness in the renders** (keep it believable, not glowing):

| Scene | Wall or backdrop | Screen white |
|---|---|---|
| Day (≈ 300 lux on the wall) | ≈ 75 cd/m² [calculated: 300 × 0.8 / π] | ≈ 300 cd/m², i.e. **about 4× the wall**. No bloom on text |
| Evening lamp (≈ 50 lux) | ≈ 13 cd/m² | Night level ≈ 15 cd/m², about 1.2× the wall. A faint glow on the bezel only |
| Studio | — | Same ratio as the day scene |

---

## 6. Materials and lighting

| Surface | Look | Render settings [proposal; tune by eye against a printed coupon when one exists] |
|---|---|---|
| **Body face** (bed side, textured PEI) | Matte black, fine even grain, no layer lines | Base colour sRGB #1A1A1A, metalness 0, roughness **0.70**, specular F0 0.05 (PC, n ≈ 1.58). Fine random bump, 0.1–0.2 mm grain, very low amplitude |
| **Body sides and top/bottom** | Matte black with faint **0.2 mm layer lines** running round the perimeter, parallel to the wall | Same colour, roughness **0.55–0.60** (layer ridges catch a little sheen). Normal map with 0.2 mm pitch ridges. Seam hidden at a lower rear corner |
| Annealing | No visible change expected; may dull the sheen slightly [est] | Use the values above |
| **Cover glass** (prototype: the module's own glass, no AR) | Glossy black window, sharp reflections | IOR 1.52, roughness **0.02**, about 4 % reflection at normal incidence. An optional AR toggle (≈ 1 %) shows the production intent; caption it |
| **Panel off, behind the glass** | Very dark grey with a slight cool cast, a touch lighter than the body | sRGB #141619, roughness 1 under the glass. This difference between window and bezel is real; don't hide it |
| **PIR lens** (EKMB…K black, faceted Fresnel dome) | Dark charcoal, satin, visible facets | sRGB #202020, roughness **0.40**, no translucency, facet normal map (segmented rings) |
| **ALS** (A: open Ø3 hole; B–C: flush light pipe) | A: black hole. B–C: a dark glossy dot | B–C: tinted clear, IOR 1.5, roughness 0.05, dark tint |
| Slots and holes | Black voids | Strong ambient occlusion inside |
| Wall | Matte paint | Roughness 0.90 |
| Switch plate | White glossy thermoplastic | Roughness 0.25 |

**Lighting:**
- **Studio:** a large soft key from upper left plus a rim light from the
  right, on a light grey backdrop (sRGB #D8D8D8). A black body on a black
  backdrop hides its edges, so don't use one.
- **Wall, day:** soft daylight from a side window (5000 K) plus a 3000 K
  ceiling downlight. The wall should read at about 300 lux.
- **Wall, evening (SP):** a single warm lamp (2700 K), about 50 lux.
- Reflections in the glass come from the scene. No fake gradient on the
  glass.

---

## 7. Captions (on or under every image)

- `Render from CAD mech/g2a-concept @ <sha> + UX mock art. Not a photo or a
  prototype.`
- Add per image as it applies: `PIR placeholder, part pending (F1)`,
  `Specified PIR shown as a ghost: does not fit`, `Production concept, not
  planned (F4)`, `Screen content is mock art`.
- Show measured sizes (109 mm face, 29.4 mm deep) on the side profile and in
  the wall scenes' captions.

---

## 8. What UX will check in the renders

1. The window looks centred (18.4 / 19.4 / 18.1 mm borders) and its edge is
   clean, with no visible glass border inside it.
2. On a dark screen, black glass on a black body reads as **one object**,
   and the matte-to-gloss change is the only line.
3. The chin is quiet: features small, aligned, not a "face".
4. Next to the switch plate, the scale and depth look right for a hallway.
5. The screen text is legible at the wall-scene distance and doesn't glow.
6. Captions are present and honest.

A render cannot settle legibility, glare, the real black-on-black look,
finger marks on matte black, or how layer lines show. Those need a printed
body on the wall (mechanical F8, ux-wake-buffer §11).

---

## 9. Open items

| # | For | Item |
|---|---|---|
| F1 | lead, electronics | PIR part: the EKMB1303112K drawing shows a Ø20.7 long-distance lens. Re-select a part that fits a ≤ Ø10 window, flush, with its drawing |
| F2 | lead | Confirm: no IR window in front of a lensed PIR |
| F3 | mechanical | Variant C chamfers, corner radii and the O31 walls near the can |
| F4 | lead | Keep or drop variant D (production concept) |
| F6 | electronics, mechanical | ALS/PIR mirrored at ±31 |
| — | Stefan, after the renders | Which variant direction for the first printed body |

---

## 10. UX review of the v1.9 renders (mech/g2a-concept @ 77084b1, CAD @ 4040834)

What I looked at: all 14 frames in `mechanical/renders/` and
`contact_sheet.png`. These are Cycles renders of the CAD with UX mock art
on the screen. They are not photos and not working firmware, and nobody
has used the device yet.

**Verdict: approved for Stefan.** The nits below can be fixed or left. No
second UX pass is needed.

Rulings:

1. **F3 departures on C are accepted** for the printed body.
   - The 0.3 bottom bevel: at 1.5 m you look slightly down onto the top
     edge, so the bottom edge is the one you see least.
   - The 0.2 rear reveal: it is barely visible in C_side.
   - The R0.5 inside corners: they cannot be seen.
   - O31 walls and the PIR ligament come before looks. For a moulded body,
     go back to an even 1.2 bevel all round and a 0.5 reveal.
2. **Evening white balance is accepted.** The scene uses a 2700 K lamp,
   white-balanced part way to about 3400 K. The caption already says "part
   white-balanced", and screen 1.2× wall is kept.
3. **Cosmetic:** the see-through side vents and the label line are nits.
   The vents are a nit only because every frame says "not a prototype".
4. **Black body:** see the table below.
5. **First print: C** (the B quiet chin plus softened edges), with PIR
   option S. A stays the engineering baseline. D is still a production
   concept (F4).

Black-body items:

| Item | What the renders show | What it means |
|---|---|---|
| PIR lens | A glossy black dome in a Ø15.6 countersink. It is the most prominent thing on the face and catches a highlight even at wall distance. | Fine for a first print. It may read as a button or a camera to guests. That's a prototype question, not a change. |
| Finish | Matte body, glossy glass. In C_front34_dark the off screen reads a little darker than the body, and the window chamfer is the only line, so check 2 passes. | A render can't show finger marks, layer lines or real black-on-black. Check on the printed body. |
| Scale | Next to the switch plate the 109 × 29.4 mm body reads as normal hallway size, not bulky. | Passes check 4. |
| Body tone on the wall | The body comes out about sRGB 83/74/65 against a wall at about 212: dark taupe, not black. | Nit: the albedo is a little high for matte black PC (about 0.04 to 0.05). |
| Sun heating | Not shown, and a render can't show it. | Black PC absorbs much more sun than a light body. That makes sensor self-heating worse in direct sun. Route to electronics/mechanical thermal (TH2). Ask Stefan whether either wall gets direct sun. |

Nits (none is a blocker):

1. **A_side and C_side:** the side vents render see-through. Add a dark
   internal backing or a board plane. Two slots also show partial black
   fills, which look like a rendering glitch.
2. **A_side and C_side:** the PIR-tip extension line runs through "(face)"
   in the 29.4 mm label. Move the label or the line.
3. **C_wall_SP_evening:** the lamp throws a hard rectangular shadow above
   and to the right. It reads as a second box behind the device. Soften
   or move the lamp.
4. **Wall shots:** the body tone is a little light and warm for black (see
   the table). Optionally drop the albedo, or add a note.
5. **Evening caption:** optionally give the number, e.g. "white-balanced to
   ~3400 K".

The checks in §8 pass: the window is centred with a clean unlit border,
the dark state reads as one object, the chin is quiet, the scale is
right, the text doesn't glow at night level, and the captions are honest.

---

## 11. CR-3: radar replaces the PIR (v1.2, issue #8)

Stefan chose radar only, and the PIR is removed. Contract v0.9-draft is
on `hw/cr3-radar` @ 733e0c9 (`docs/cr3-radar.md` §2.1–§2.2).

**What is in the chin now:**
- An Acconeer A121 behind a **flush λg/2 radome** at **(+31, −45.1)**.
  - The outer face is the body's own printed face at z 29.4, with no
    opening.
  - A 0.28 mm pad on the inside makes it 1.48 mm thick.
- Nothing stands proud anywhere. The depth is 29.4 mm everywhere.

### 11.1 What changes for the ID

1. **The chin is clean.**
   - Left to right: the ALS (Ø3 hole, or the flush dark light pipe in B
     and C) at x −31, the 6-slot grille, and plain face at x +31.
   - There is no dome, countersink or ring.
   - My §10 note that the dome might read as a button or camera is
     **resolved**: there is nothing to see.
   - Earlier nit 2 (the PIR-tip line on the depth label) is moot: the side
     profile has one depth, 29.4 mm.
2. **F1, F2 and F5 are closed.** There is no PIR part, IR window or proud
   lens. **F6** is now just "ALS at −31", with the radar at +31 and
   invisible.
3. **The chin is now asymmetric:** a small dot on the left, nothing on the
   right. **Accepted, and preferred** to a dummy feature at +31. The
   keep-out (§11.2) forbids one anyway, and the grille carries the
   composition.
4. **Variant C's bottom bevel.** The 0.3 bevel (ruled in §10) was there to
   keep plastic beside the PIR countersink, and that reason is gone. UX
   would like an even **1.2 bevel** all round.
   - At x +31 a 1.2 bevel reaches y −53.3. That is inside the Ø18 zone,
     whose lowest point is y −54.1, by 0.8 mm.
   - It is still 1.5 mm outside the clear aperture, whose bottom is at
     y −51.75.
   - **Q-ID-R1 (electronics, mechanical):** does a plain geometric chamfer
     at the zone edge count as "texture"? If it does, the 0.3 bevel stays:
     it reaches y −54.2 and is clear of the zone. Either way the edge is
     plain plastic; only its size changes.
5. **Variant D** still needs every chin feature moved off the face. The
   radar can't sit behind a glass with ink or metal-oxide coatings without
   its own RF review. It remains a production concept (F4).
6. **The recommendation for the first print is still C** (quiet chin plus
   softened edges), now with no PIR.

### 11.2 Keep-out for logos and marking

The contract rule is: no marking or logo in a **Ø18 mm zone round (+31,
−45.1)**, and no paint, metallic pigment, label, IMD or texture in the
clear aperture of **15.5 × 13.3 mm**.

| Feature | Extent on the face | Clearance to the Ø18 zone |
|---|---|---|
| Ø18 zone | x 22.0 … 40.0, y −54.1 … −36.1 | — |
| Clear aperture | x 23.25 … 38.75, y −51.75 … −38.45 | inside |
| Window bottom edge (centre +0.5, height 71.18) | y −35.09; −35.69 at the face with C's 0.6 chamfer | 1.0 / 0.41 mm above |
| Chin slots | x ≤ +13.3 | 8.7 mm |
| Face bottom edge | y −54.5; flat face ends at −54.2 with a 0.3 bevel | 0.1 mm (see Q-ID-R1) |
| Face right edge | x +54.5 | 14.5 mm |

UX rules (these go into the guidelines):

- **Nothing on the face in the zone:** no logo, model name, regulatory
  mark, "touch to wake" icon, light pipe, pinhole, label, texture or
  sticker. It is also the place a user's eye goes least, so nothing is
  lost.
- **No front logo at all** (unchanged from §1). If Stefan wants a mark
  later, it goes on the underside or the back. It does not go at x −31,
  where it would crowd the ALS.
- **Regulatory marking** (FCC/ISED IDs, CR-3 §6) goes on a back or plate
  label, and on an e-label in `Settings › About`. Never on the face.
- **Print surface: Q-ID-R2 (mechanical, electronics).** The face prints on
  the bed, so the bed's finish *is* the radome's outer surface. If the
  body is printed on a textured PEI plate, the whole face, the aperture
  included, gets that texture.
  - Either print the face on a smooth plate,
  - or P-RAD1 coupons are printed on the same plate, so the plate is part
    of the measured window.

  UX prefers the same plate for the whole face: no visible patch.

### 11.3 Invisibility depends on P-RAD1

- **W1F (accepted, provisional):** the same material, the same bed
  surface and a flush face, so it should be invisible from the front.
  Inside, the 0.28 mm pad and the changed wall may show through at a
  grazing angle as a faint patch (different cooling or gloss) [est].
  **Prototype check:** look at the P-RAD1 coupons and the printed face
  under a raking light at 1.5 m and at 0.3 m.
- **If P-RAD1 fails, the contract fallbacks are visible:**
  - **W1 insert** (a flat disc in a stepped seat): a seam ring about Ø16
    shows. Acceptable for the prototype; for production it needs a
    ruling.
  - **Natural or white PC insert:** a light patch about 16 × 14 mm on a
    black face. **UX does not accept it on a face that a household or
    guest sees.** It is acceptable only on a bench unit.

  UX asks electronics to add one coupon before that step: a **dye-black,
  carbon-free** PC or PMMA. Dye-based blacks are often used where RF or
  IR has to pass [est, unverified for 60 GHz]. Then the fallback can
  still look black.

### 11.4 Renders

If Stefan wants the set updated, re-render only:
- C front 3/4 (lit and dark);
- C chin;
- C side;
- one wall shot.

The radome area uses the same body material, with no seam and no visible
feature. Caption: `Radar window behind the chin face, not visible; finish
to be checked on printed coupons (P-RAD1).` No other frame needs to
change.

### 11.5 Open items added

| # | For | Item |
|---|---|---|
| Q-ID-R1 | electronics, mechanical | **Ruled (v1.3): accepted.** C bottom bevel back to 1.2; see §12 |
| Q-ID-R2 | mechanical, electronics | Bed plate for the face: smooth, or textured with P-RAD1 coupons on the same plate |
| Q-ID-R3 | electronics | Add a dye-black, carbon-free coupon to P-RAD1 before the natural/white fallback |
| Q-ID-R4 | Stefan | **Dropped:** guest disclosure is out of scope (Stefan, #8 7678969413) |

---

## 12. UX review of the CR-3 enclosure (v1.3)

**Reviewed:** `mech/cr3-radar` @ bff6a50, with CAD at cbfb4b8. The
mechanical report is #8 7679051628. I looked at `C_chin`,
`C_front34_lit`, `C_front34_dark`, `C_wall_MI` and `contact_sheet`.
These are renders, not RF, print or fit evidence.

**The four v2.0 tiles pass §8 and §11.**
- The chin is clean: ALS at −31, the grille, and plain face at +31.
- Nothing at the radar is visible, and it carries no marking.
- The 1.2 bevel is even all round.
- The window is centred and the dark state reads as one object.
- The captions are honest.

**Q-ID-R1: accepted.** The bottom 0.8 mm of the Ø18 zone overlaps the
plain 1.2 bevel at x 27.3 … 34.7.
- The zone rule is about markings, texture and features. A smooth
  chamfer, continuous with the rest of the perimeter, is none of those.
- It stays outside the clear aperture.
- Conditions:
  - the bevel stays plain: no text, texture, seam, gate or witness mark
    at x 22 … 40;
  - mechanical's calculated beam clearance (0.78 mm, 0.51 mm worst case)
    is electronics' to confirm in P-RAD1/2.

**Contact sheet.** Variant C must not appear with a PIR dome anywhere on
a sheet Stefan sees.
- Re-render `C_side`, `C_wall_SP` and `C_wall_SP_evening` from the
  radar CAD. `C_side` is in the §11.4 list.
- Take A, B and D (7 tiles) off Stefan's sheet, or re-render them. They
  are obsolete variants showing a part that no longer exists.
- The v1.9 sheet can stay in the repo as history.

**Sheet re-check (mech/cr3-radar @ 804ad94, renders at 48a15ee): APPROVED.**

- `C_side`, `C_wall_SP` and `C_wall_SP_evening` are re-rendered radar-only:
  - no dome;
  - 29.4 deep;
  - the radar label is clear of the depth dimension;
  - the evening frame uses a 2700 K lamp.
- The sheet is C-only (7 tiles). The v1.9 sheet is kept as history.
- The anchors move to x ±41.5. They are hidden by the skirt, so nothing visible changes.
