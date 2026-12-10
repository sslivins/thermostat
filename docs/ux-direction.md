# UX and industrial-design direction (draft v0)

Status: **proposal by hw-ux for Gate 1 review, not yet reviewed or
approved.** Design direction only: nothing here has been built, rendered on a
panel or tried by a person. Numbers marked *est.* are estimates for
hw-electronics/hw-mechanical to replace with datasheet calculations and
then bench measurements. Panel families are examples; **availability,
pricing and exact specifications are unverified**.

Inputs read: [requirements.md](requirements.md) at `22a125a` (includes Sun
Peaks wiring and radiant system), [architecture.md](architecture.md) at
`bb0c253`, issue #1 brief and hw-lead updates (2026-12-10 08:53/08:54
Pacific). Nest is used only as a usability reference (what people already
expect from a wall thermostat), not as a design to copy.

### Two sites, one product

| | Mercer Island (first) | Sun Peaks (later) |
|---|---|---|
| Wires | Rh, W1, Y1, G — **no C** | Rh, **C**, W1, Y1 — **no G** |
| Power | Power stealing (tight budget) | C wire (relaxed budget) |
| Heating | Gas furnace, forced air | **Radiant** (slow, hours) |
| Cooling | Heat pump, forced air | Y1 equipment **unconfirmed**; if radiant cooling, dew-point protection applies |
| Fan / fan-only | Yes, used often | **None — fan-only hidden** |
| Units | °F (assumed, Q13) | **°C** |
| Users | Family | Family + guests |

The UI is one design whose content is driven by the configured equipment,
power source and units, not two products.

---

## 1. Users and context

| Aspect | Assumption / requirement | Design consequence |
|---|---|---|
| Mounting | Wall, hallway, replacing the Nest at its current location (Mercer Island); Sun Peaks later | Enclosure must cover the old Nest footprint/marks (size **unconfirmed**, see Q3). Mount height is inherited, typically ~1.3–1.5 m (**unconfirmed**) |
| Viewing distance | **Glance:** 1–3 m while walking past. **Interact:** 0.3–0.5 m, standing in front | Two type tiers: one glance value readable at 2 m, everything else readable at arm's length |
| Viewing angle | Viewed from above (tall adults), below (children, seated), and from the side along the hallway | Wide-angle panel (IPS or OLED). No TN panels |
| Lighting | Hallway: dark at night, mixed daylight/artificial by day, possible window glare | Ambient-light-driven brightness; a low night cap so the device never lights up the hall; dark theme by default; matte/anti-glare cover preferred |
| Users | Stefan (expert, installer), family (casual, want "warmer/cooler/fan"), children, later **guests at Sun Peaks** (unfamiliar, metric, may not read English fluently) | Every control has a word **and** an icon; no hidden gestures; installer settings protected; units per site |
| Frequency | A few interactions per day; fan-only used often; most time nobody looks at it | Optimise the 3 common tasks: check temperature, change setpoint, toggle fan |
| Accessibility | Older relatives/guests, low vision, colour-vision deficiency, gloves/cold hands at a ski lodge | Large targets, high contrast, colour never the only cue, no time-pressured input, no gesture-only actions |
| Connectivity | Home Assistant optional; device fully usable standalone | Nothing on the device requires a phone or HA to operate day-to-day; setup may offer a phone path but not require one for control |

### Legibility targets (derived, to verify on a prototype)

20/20 acuity resolves ~5 arcmin (≈1.45 mm letter height per metre). For
comfortable reading by people with reduced vision, use about 3–4× that.

| Tier | Viewing distance | Minimum cap height | Used for |
|---|---|---|---|
| Glance | 2 m | **≥ 12 mm** | The one primary value on the home screen |
| Primary | 0.5 m | **≥ 6 mm** | Setpoint, mode name, equipment state word |
| Secondary | 0.5 m | **≥ 2.5 mm** | Labels, source name, countdowns |
| Floor | 0.4 m | **≥ 2.0 mm** | Nothing smaller anywhere, including settings |

Touch targets: **≥ 9 mm** square everywhere, **≥ 12 mm** for setpoint
+/− and the fan shortcut, with **≥ 2 mm** between adjacent targets.

---

## 2. Form factor

### Options considered

| | A. Round 1.28" 240×240 | B. Round ~2.1" 480×480 | **C. Rectangular 2.8–3.5" IPS, SPI** | D. AMOLED ~1.8–2.4" QSPI | E. Memory-in-pixel / e-paper |
|---|---|---|---|---|---|
| Active area (approx.) | Ø32 mm | Ø53 mm | 58×43 mm (2.8") to 74×49 mm (3.5") | ~35×40 to ~45×50 mm (varies) | 23×23 mm (1.28" MIP) to 60×35 mm (2.7" MIP); e-paper similar |
| Resolution | 240×240 | 480×480 | 320×240 to 480×320 | ~466×466 / 536×240 class | 128×128 to 400×240, mono or few colours |
| Example families (**unverified availability**) | GC9A01 + CST816 touch | ST7701S RGB + CST820/GT911 (several ESP32-S3 dev boards) | ILI9341 / ST7789 (2.8") or ST7796 (3.5") + FT6336/GT911/CST328 cap touch | CO5300 / SH8601 / RM67162 driver families on ESP32-S3 AMOLED dev boards | Sharp LS013B7DH03 / LS027B7DH01 MIP; small SPI e-paper; touch usually needs a separate overlay |
| 2 m glance number (≥ 12 mm) | Barely; nothing else fits | Yes | Yes | Yes | Yes (reflective, needs room light) |
| ≥ 9 mm targets | ~3 targets max; cramped | OK in centre, clipped near edge | Comfortable | OK | Overlay-dependent |
| Room for honest words ("Cooling starts in 4 min — compressor resting") | No | Limited by circle | **Yes** | Limited | Yes but slow refresh |
| Interface / GPIO | SPI, few pins | **RGB parallel ~16–18 data pins + PSRAM framebuffer** | SPI, few pins | QSPI, few pins | SPI, few pins |
| Can the ESP32 sleep while an image is shown? | Yes (panel has GRAM) | **No** — RGB must be streamed continuously | **Yes** (panel has GRAM) | Yes (panel has GRAM) | Yes; image persists with ~zero power |
| Screen-on power (est.) | Low | Highest (streaming + backlight) | Backlight-dominated, dimmable by PWM | Scales with lit pixels; dark UI is cheap | µW static (MIP), zero static (e-paper) |
| Night behaviour | Backlight bleed | Backlight bleed | Backlight bleed on black (IPS glow) | True black, nothing glows | Invisible in the dark without a front light |
| Risks | Too small | GPIO budget vs harvester/sensors, power, Nest look-alike | Larger enclosure than a Nest | Burn-in if static; fewer touch-panel variants; sourcing | No integrated touch, mono, slow, poor for interaction |

### Recommendation

**C: rectangular landscape IPS panel, 2.8" (320×240) baseline, up to 3.5"
(480×320), SPI interface with on-panel GRAM, integrated capacitive touch.**

- Active area **≈ 58×43 mm to 74×49 mm**; pixel pitch ≈ 0.18 mm (2.8") to
  0.15 mm (3.5"). At 0.18 mm, a 9 mm target is ≥ 50 px and a 12 mm glance
  digit is ≈ 67 px cap height — 320×240 is the minimum that fits the home
  screen below; 3.5" gives breathing room for guests and longer words.
- Rectangular gives the most usable area per enclosure size for **words**,
  which this device needs more than a Nest does: waiting states, sensor
  staleness, faults and guest-facing explanations.
- SPI + GRAM lets the ESP32 render once and return to light sleep while the
  image stays on screen. An RGB round panel (B) keeps the CPU and PSRAM busy
  streaming the whole time the screen is on, which is the wrong trade on a
  power-stolen budget, and also eats GPIOs needed by the harvester and
  sensors (for hw-electronics to confirm).
- A rectangle with labelled controls is clearly not a Nest look-alike.
- Expected enclosure (for hw-mechanical to refine): roughly 85×75 mm (2.8")
  to 100×75 mm (3.5") face, softly rounded corners, **must cover the old Nest
  mounting marks** (Q3). Thin bezel; screen centre near the enclosure centre.
- Cover glass/film: matte or anti-glare preferred over glossy for a hallway
  with windows. Optical bonding is nice-to-have, not required for a
  prototype.

**Keep D (AMOLED) as the evaluated alternative**, chosen only if Stefan wants
an always-visible night glance (§3.5) or hw-electronics finds the IPS
backlight too costly. **Reject A** (too small for targets and words). **Do not
default to B** (power/GPIO, look-alike). **E** only as a separate
always-on secondary display if Stefan values always-visible temperature
over cost and complexity (§3.5).

Bench questions for hw-electronics: backlight current at the brightness
levels below; panel + touch controller sleep current; whether the touch
controller can stay in a low-power "wake on touch" mode within budget.

**Same panel for both sites.** The power-steal site (Mercer Island) sets the
constraint; a C-wire site (Sun Peaks) gets longer screen-on and an optional
always-on glance from the same IPS panel (§3.6) without needing option D or
E. Pick a panel whose backlight dims smoothly to a very low level so the
C-wire always-on glance is not too bright at night.

---

## 3. Wake model and power-aware behaviour

### 3.1 Principles

1. **Control first, screen second.** The control loop, output safety and
   equipment protection never wait for, or are starved by, the UI. The UI is
   the first load shed when energy is short.
2. **Screen dark by default.** No always-on display unless Stefan chooses one
   with its stated cost (§3.5).
3. **Static when lit.** No continuous animations; redraw only when a value
   changes (countdowns update at most every 10 s). This lets the ESP32 sleep
   while the panel holds the image.
4. **The first touch on a dark screen only wakes it.** It never changes a
   setting. Prevents accidental changes when brushing or cleaning the device.

### 3.2 Display states

```
             approach (far-field)                 touch
   ┌──────┐ ───────────────────► ┌────────┐ ───────────────► ┌──────────┐
   │ DARK │                      │ GLANCE │                  │ ACTIVE   │
   │ off  │ ◄─── 8 s no motion ──│ read   │ ◄── 20 s idle ───│ interact │
   └──────┘                      │ only*  │                  └──────────┘
      ▲  ▲         touch (wake only)  └────────────────────────────▲
      │  └─────────────────────────────────────────────────────────┘
      └──── 30 s after last touch (fade out ~0.5 s) from ACTIVE
```
\* In GLANCE the screen is already visible, so a touch acts normally.

| State | Shows | Brightness | Exit |
|---|---|---|---|
| DARK | Nothing (backlight off, panel sleep) | 0 | Approach → GLANCE (unless suppressed); touch → ACTIVE |
| GLANCE | Home screen | Ambient-scaled, capped lower at night | No motion 8 s → DARK; touch → ACTIVE |
| ACTIVE | Any screen | Ambient-scaled | 30 s since last touch → home → DARK. Settings/setup screens: 60 s, return to home first |

All timeouts are proposals for prototype tuning, not requirements.

### 3.3 Wake sources

- **Approach** needs a far-field sensor to work at 1–2 m. A short-range IR
  proximity sensor (~10–20 cm) only wakes when a hand is already near the
  screen. This is a decision for hw-electronics with UX impact:
  - *Far-field (low-power PIR class):* the Nest-like experience; walk-bys in a
    hallway will wake it often, which costs energy (§3.4).
  - *Near-field (IR proximity):* fewer false wakes, much less energy; the user
    sees the screen light as their hand approaches, before touching.
  - **UX recommendation:** far-field if the budget allows, with walk-by
    mitigation (short GLANCE, rate limit, night suppression). Otherwise
    near-field. Touch always works as a wake source either way.
- **Touch** anywhere on the screen.
- **Event wakes (optional, off by default):** a fault the user must see
  (§4.13) may wake to GLANCE once when motion is next detected, not
  spontaneously in an empty hallway.

### 3.4 Energy-aware tiers

The power manager (architecture §Firmware) exposes an energy level; UX
behaviour per tier. Thresholds are for hw-electronics to set.

| Tier | Screen behaviour | User sees |
|---|---|---|
| **Normal** | As §3.2 | Nothing about energy |
| **Reduced** | Approach-wake off (touch only); max brightness capped; ACTIVE timeout 15 s; no OTA; Wi-Fi reconnect throttled | Small "energy saving" icon in the status bar; Settings › Power explains it |
| **Critical** | Screen will not fully wake. On touch, show **one** minimal frame at the lowest usable brightness for ~3 s (§4.12), then dark | "Low power. Still controlling heat/cool. Screen back in about N min." |
| **Floor** | No screen at all | Optional: one short low-current LED blink on touch so the user knows the device is alive (Q6) |

- hw-electronics should **reserve energy for one minimal "low power" frame**
  above the control floor, so a touched thermostat is never simply
  unresponsive in Critical.
- Energy available varies with what the HVAC is doing (idle steal vs active
  steal). The UI must not suggest a fault just because a call is running.
- Illustrative arithmetic only (est.): if screen-on costs ~300 mW total and a
  GLANCE lasts 8 s, a walk-by costs ~2.4 J; with ~20 mW net surplus that is
  ~2 min to recover. Ten walk-bys an hour would be a large share of the
  budget, which is why GLANCE is short and rate-limited. Replace with real
  numbers.
- Rate limit (proposal): no more than one approach-GLANCE per 60 s; repeated
  motion while lit extends it, up to 20 s.

### 3.5 Night and idle; always-on tradeoff

- **Night** (ambient light below a threshold, or a night schedule):
  approach-wake suppressed by default; touch wakes at a low brightness cap;
  dark theme. Goal: the thermostat never lights up a dark hallway or
  bedroom doorway by itself.
- **Always-on glance is not the default.** If Stefan wants room temperature
  always visible, the options and their costs are:

| Option | Est. continuous cost | Notes |
|---|---|---|
| IPS backlight at minimum | Tens of mW (est.) + CPU can sleep | Likely exceeds the budget on its own; whole panel glows |
| AMOLED (option D), digits only, low luminance | Single-digit to ~10 mW (est.) | True black; burn-in risk — shift the digits periodically |
| MIP secondary display (option E) | µW (est.) | Readable only with room light; added part, separate window or a hybrid layout |

Measurements needed before any of these is promised. These costs matter
for **power-steal** installs; on a C-wire install see §3.6.

### 3.6 C-wire powered vs power stealing

The power source is a device state (detected or configured by
hw-electronics' design) and the UI policy follows it. §3.1–3.5 describe the
power-steal case; with a C wire:

| Behaviour | Power stealing (e.g. Mercer Island) | C wire (e.g. Sun Peaks) |
|---|---|---|
| Default display | DARK | DARK (same default, so the house stays dark at night) |
| Approach wake | Optional, rate-limited, off at night | On; no rate limit |
| GLANCE / ACTIVE timeouts | 8 s / 30 s | 20 s / 60 s (proposal) |
| Settings/pairing screens | Time out, pause when energy is short | Stay on until left |
| Always-on glance | Not offered unless Stefan accepts the cost and display option (§3.5) | **Offered, off by default:** dimmed Home (measured temp + state) by day; at night either off or a very low cap, user choice |
| Energy tiers (§3.4) | Apply | Not shown. If C power is lost: error below; if the hardware can fall back to stealing it does so, and the screen says so |
| OTA | Gated on energy | Gated only on idle equipment |
| Settings › Power | Energy level, savings in effect | `Powered by C wire` |

Rules that do **not** relax with a C wire: dark default at night, static
screens, wake-only first touch, control-before-UI.

If the device can detect a C wire, setup shows `Power: C wire detected`;
otherwise the installer sets it and the screen says `set by installer`.
A device configured for C wire that sees no C power shows an error (§4.14):
`No power on C wire — check wiring`, not a silent fallback.

---

## 4. Screen inventory and states

All wireframes are for 320×240 landscape. A 480×320 panel keeps the same
layout with more margin. `[ ]` = touch target (≥ 9 mm; `[+]`/`[−]`/Fan ≥
12 mm).

### 4.0 Three things that are never confused

| Concept | Visual rule | Example |
|---|---|---|
| **Measured** room temperature | Largest number, no border, labelled with its source | `21.5°` / `Inside · Hall` |
| **Requested** setpoint | Inside a bordered control, always prefixed by a verb | `Heat to 20.0°`, `Cool to 24°` |
| **Actual** equipment state | Status line, icon + word, separate colour band | `● Heating`, `○ Idle`, `◔ Waiting 4 min` |

Status words (fixed vocabulary): **Heating**, **Cooling**, **Fan running**,
**Idle** (mode on, no call needed), **Waiting** (call needed, held by a
timer that will end on its own), **Paused** (call needed, blocked by a
condition such as condensation risk that has no fixed end time),
**Stopping** (call ended, held by minimum run), **Off**, **Unavailable**
(with reason).

Units: °F setpoints in 1 °F steps, integers; °C setpoints in 0.5 °C steps.
Measured values shown to the same resolution, with display hysteresis so
the number does not flicker between two values. The unit symbol appears
on the measured value. Unit choice is per device (site), set in setup.

Colour (secondary cue only, always with a word and an icon): heat = warm
orange, cool = blue, fan = neutral teal, off/idle = grey, warnings = amber,
faults = red outline with ⚠ icon. Orange/blue is distinguishable for the
common colour-vision deficiencies; verify on the prototype.

### 4.1 Home (normal)

```
┌──────────────────────────────────────────────┐
│ [ HEAT ▾ ]                     Hall · now  ≋ │  mode chip │ source · age │ net
│                                              │
│   21.5°C              ┌───────────────────┐  │
│   Inside              │      Heat to      │  │
│                       │ [ − ]  20.0  [ + ]│  │
│                       └───────────────────┘  │
│──────────────────────────────────────────────│
│ ● Heating                       [ ✣ Fan ]    │  equipment state │ fan shortcut
└──────────────────────────────────────────────┘
```

- **Mode chip** (top-left) opens Mode (§4.3).
- **Source** shows which sensor controls and its age: `Hall · now`,
  `Bedroom · 6 min`, `Avg 2 sensors`. Age appears in amber when stale
  (§4.10).
- **Network icon** only appears when something is wrong (§4.9). No clutter
  for the normal case.
- **Fan shortcut** visible in Heat, Cool and Off **only when a fan (G) is
  configured** (§4.4). Without G the space stays empty; nothing replaces it
  so muscle memory does not carry a different action between sites.
- In **Off** mode the setpoint control is replaced by `Heating and cooling
  off` with `[ Turn on ]` → Mode.

### 4.2 Adjust setpoint

Tapping `[+]`/`[−]` on Home changes the setpoint directly (one step per tap;
press-and-hold repeats after 0.5 s at ~4 steps/s). While adjusting, the
setpoint becomes the large number and the measured value shrinks, so the
user is never unsure which number they are changing:

```
┌──────────────────────────────────────────────┐
│ Heat to                          Inside 21.5° │
│                                              │
│  [ − ]          22.0°C            [ + ]      │
│                                              │
│                Will start heating            │  predicted effect, honest
│──────────────────────────────────────────────│
│ ○ Idle                              [ Done ] │
└──────────────────────────────────────────────┘
```

- Change is saved locally immediately; the controller acts on it after
  1.5 s with no further input (debounce). Returns to Home after 3 s idle or
  `Done`.
- Predicted-effect line: `Will start heating`, `Will stop heating`,
  `Cooling starts in about 4 min — compressor resting`, `No change needed`.
- At a limit: `Highest heat setting is 30°C` instead of silently ignoring
  taps. Limits are configurable (guest limits, Q9).
- If HA changed the setpoint since the last wake, Home shows a one-line note
  for the next GLANCE/ACTIVE: `Set to 20° by Home Assistant at 14:05`.

### 4.3 Mode

```
┌──────────────────────────────────────────────┐
│ Mode                                  [ ✕ ]  │
│ ┌─────────┐ ┌─────────┐ ┌─────────┐ ┌───────┐│
│ │  ▲ heat │ │  ❄ cool │ │  ✣ fan  │ │ ⏻ off ││  4 large buttons, word + icon
│ │  Heat   │ │  Cool   │ │  Fan    │ │  Off  ││  current mode outlined
│ └─────────┘ └─────────┘ └─────────┘ └───────┘│
│ Cooling: compressor resting, ready in 4 min  │  reason line when relevant
└──────────────────────────────────────────────┘
```

- Modes: **Heat, Cool, Fan, Off** — each shown only if its equipment is
  configured. Sun Peaks (no G) shows **Heat, Cool, Off** (or **Heat, Off** if
  Y1 turns out not to be cooling). Selecting applies immediately and returns
  to Home; no extra confirm.
- **Equipment not installed** (e.g. no G at Sun Peaks → no Fan): the
  button is **hidden**.
- **Equipment installed but temporarily unavailable** (fault, lockout): the
  button is shown disabled with a reason line; tapping it shows the reason.
- Switching Heat ↔ Cool while a call is running shows what happens:
  `Heating stops now. Cooling can start in 5 min.`
- **Heat/Cool auto: not offered in v1** (recommendation). It adds a second
  setpoint, a minimum gap and changeover rules, and increases the chance of
  confusion for guests; Stefan's equipment never needs both on one day
  often enough to justify it (assumption, Q1). If added later: two
  setpoints shown as `Heat to 20° · Cool to 24°` with an enforced minimum
  gap.

### 4.4 Fan-only

Fan-only is used often at Mercer Island, so it is **one tap from Home** in
any mode — **when a fan (G terminal) is configured.** With no G configured
(Sun Peaks), Fan mode, the Home fan shortcut, fan rows in settings and the
HA fan controls are **hidden, not disabled**: there is nothing the user can
do to make it work, so showing it only invites confusion.

```
┌──────────────────────────────────────────────┐
│ [ FAN ▾ ]                      Hall · now    │
│                                              │
│   21.5°C              ┌───────────────────┐  │
│   Inside              │   Fan only        │  │
│                       │   Runs until you  │  │
│                       │   stop it         │  │
│                       └───────────────────┘  │
│──────────────────────────────────────────────│
│ ✣ Fan running              [ Stop fan → Heat ]│  returns to previous mode
└──────────────────────────────────────────────┘
```

- Home `[✣ Fan]` → Fan mode; previous mode remembered. `[Stop fan → Heat]`
  returns to it (label names the mode it returns to).
- Optional duration (proposal): long-press `[✣ Fan]` or a row in Fan mode
  offering `Until stopped · 1 h · 4 h`. Default `Until stopped` (Q2).
- Question whether Stefan also wants the fan to run continuously *while*
  in Heat/Cool (HA `fan_mode: on` vs `fan_only` mode) (Q2). v1 proposal: no;
  Fan is its own mode, matching how he uses it.
- If the fan call is delayed by protection or energy, status shows
  `◔ Fan starting…` / reason, never `Fan running` before G is actually on.

### 4.5 Schedule (minimal proposal)

Requirements do not ask for a schedule. Proposal: **no on-device schedule
editor in v1.** HA can schedule when present. For standalone operation offer
one optional, off-by-default feature:

```
Night setback   [ Off | On ]
  From [ 22:00 ]  to [ 06:30 ]   Heat to [ 17° ]   Cool to [ 26° ]
```

Home shows `Night setting until 06:30` under the setpoint when active, and
any manual change is a temporary hold until the next transition
(`Holding 21° until 22:00`). Decision for Stefan (Q4).

### 4.6 Sensor selection

```
┌──────────────────────────────────────────────┐
│ Temperature source                    [ ✕ ]  │
│ (•) Hall (built-in)       21.5°   now         │
│ ( ) Bedroom  BLU H&T      20.1°   6 min  ▮▮▮▯ │  battery
│ ( ) Kitchen  BLU H&T      —       2 h ⚠ stale │
│ ( ) Average of selected…                      │
│ If chosen sensor goes quiet: use Hall         │
└──────────────────────────────────────────────┘
```

- Each row: name, value, age, battery (BLE), stale/fault badge.
- Fallback is always the built-in sensor and is stated on screen.
- Adding/renaming sensors happens in Settings (scan list shows nearby BTHome
  devices by name/MAC suffix and current reading so the user can match
  physically: "breathe on it / move it and watch the value change").

### 4.7 Settings and setup

Two levels:

- **User settings** (anyone): units, brightness/night behaviour, wake on
  approach on/off, temperature source, network status, about/version.
- **Installer settings** (protected: 5 s press on *About* or a 4-digit PIN,
  Q8): equipment and wiring, protection timers (read-only display of
  compressor min off/run unless explicitly unlocked), setpoint limits,
  sensor calibration offset, HA pairing reset, factory reset, diagnostics.

Wiring/equipment screen (installer), Mercer Island example:

```
Terminals         Connected   Controls
 Rh  24 VAC          ✓        power
 W1  Heat            ✓        Gas furnace · forced air
 Y1  Cool            ✓        Heat pump (cooling only) · forced air
 G   Fan             ✓        Blower
 C   Common          —        Power: stealing
 ...  (Rc, W2, Y2, O/B listed as "not used")
```

Sun Peaks example:

```
 Rh  24 VAC          ✓        power
 C   Common          ✓        Power: C wire
 W1  Heat            ✓        Radiant · slow response
 Y1  Cool            ✓        [ choose: radiant cooling / other / not used ]
 G   Fan             —        Not connected → Fan hidden
```

Each heat/cool output has a **delivery type** (`forced air` / `radiant`)
because it changes on-screen expectations (§4.15) and enables dew-point
protection for radiant cooling (§4.16). Unconfirmed equipment is chosen by
the installer, never guessed.

Whether "✓ Connected" can be **detected** (voltage presence) or is only
**declared** depends on hw-electronics; the screen must say which (`detected`
vs `set by installer`).

**First-boot setup flow** (each step skippable except units and equipment):

1. Units: °C / °F (also sets 12/24 h default). Sun Peaks: °C.
2. Equipment and wiring (above), including power source (C wire / stealing)
   and delivery type. Confirms mutual exclusivity in words:
   `Heat and cool will never run together.`
3. Wi-Fi (optional, §4.8). `Skip — works without Wi-Fi.`
4. Home Assistant (optional).
5. Bluetooth sensors (optional).
6. Summary → Home.

An equipment "test outputs" step is a product feature to design later; it
must not be run on real equipment without the authorization defined in the
hardware gates.

### 4.8 Wi-Fi and Home Assistant pairing

- Typing a Wi-Fi password on a 320×240 keyboard is error-prone. Preferred:
  provisioning from a phone (BLE provisioning or Improv-style flow, or a
  SoftAP captive portal), with the device showing a **QR code** and a short
  code. On-device keyboard as fallback only (Q7).
- HA pairing screen content depends on the integration method still open in
  the architecture (ESPHome API, MQTT discovery or custom). Whichever is
  chosen, show: state (`Not paired / Waiting for Home Assistant / Paired`),
  the device name as it will appear in HA, and an unpair action.

```
┌──────────────────────────────────────────────┐
│ Connect to Wi-Fi                      [ ✕ ]  │
│ ┌────────┐  1. On your phone, scan this code │
│ │ ▓▒▓░▓▒ │  2. Pick your Wi-Fi network       │
│ │ ░▓▒▓░▓ │  Code: 4821                       │
│ └────────┘  [ Use on-screen keyboard ]       │
└──────────────────────────────────────────────┘
```

Pairing screens keep the screen on (no 30 s timeout) while energy allows,
and say so if energy forces them to pause.

### 4.9 Offline

- Wi-Fi or HA lost: home status bar shows a single crossed-network icon.
  Tapping it: `Not connected to Home Assistant since 14:02. The thermostat
  is still controlling the house.`
- Never show offline as an error colour. It is informational unless a
  BLE sensor relayed through HA goes stale as a result, in which case §4.10
  applies.

### 4.10 Sensor stale or fault

| Situation | Home shows | Behaviour (from controller, shown honestly) |
|---|---|---|
| Chosen BLE sensor older than threshold (proposal: 25 min, i.e. > 2 missed ~10 min reads) | Source turns amber: `Bedroom · 32 min ⚠` | — |
| Past fallback threshold | `Using Hall — Bedroom not heard for 45 min` | Controller falls back to built-in |
| BLE sensor battery low | Badge on Sensors screen; HA alert | — |
| Built-in sensor fault, BLE OK | `Built-in sensor fault — using Bedroom` | — |
| No valid temperature at all | Full-width banner, see below | Whatever the controller's defined safe behaviour is (**open in requirements**, freeze risk) |

```
┌──────────────────────────────────────────────┐
│ ⚠ No temperature reading                     │
│   Heating and cooling paused.                │  ← text must match the actual
│   Fan: off.                                  │    defined safe behaviour
│   [ Details ]           [ Choose sensor ]    │
└──────────────────────────────────────────────┘
```

The measured temperature is shown as `—` (never the last value) once it is
stale beyond the fallback threshold with no alternative.

### 4.11 Equipment waiting (protection timers)

- Compressor minimum off: `◔ Waiting · Cooling starts in about 4 min`,
  subtitle `Compressor resting (protects the equipment)`.
- Minimum run: when the user turns cooling off or the room reaches setpoint
  early: `◔ Stopping · Cooling stops in about 2 min`.
- Furnace minimum run: same pattern with `Heating`.
- Countdown in whole minutes, rounding up; switch to `less than 1 min` in the
  last minute. Updated at most every 10 s (static-screen rule).
- The setpoint is accepted and shown as set; it is never rolled back or
  greyed because of a wait.
- After a restart (power loss, update) the protection timer restarts and is
  shown the same way, with `after restart` in the subtitle.

### 4.12 Energy low

Reduced tier: amber leaf/battery-style icon in the status bar; tap:
`Saving energy: screen dimmer, wakes on touch only. Heating and cooling are
not affected.`

Critical tier minimal frame (pre-rendered, minimal pixels, lowest
brightness, ~3 s):

```
┌──────────────────────────────────────────────┐
│                                              │
│      Low power — still controlling           │
│      Heat to 20°   ·   Inside 21°            │
│      Screen back in about 5 min              │
│                                              │
└──────────────────────────────────────────────┘
```

Settings › Power (when the screen is available) shows energy level trend,
what is being saved, and the likely cause if known (e.g. long call with
active stealing).

### 4.13 Update in progress

- Updates never start in Reduced/Critical tiers and prefer starting when no
  call is running.
- Downloading (control continues): status-bar icon; Settings shows
  `Downloading update 45%. Heating continues.`
- Restart step: full screen `Installing update — back in about 1 min.
  Heating/cooling pause briefly and the compressor rest timer restarts.`
- Rollback: `Update didn't start correctly. Restored previous version
  (1.2.3).` shown once on next wake and reported to HA.
- Whether updates are automatic or need a tap: Q5.

### 4.14 Error

Template for any fault the user must know about:

```
┌──────────────────────────────────────────────┐
│ ⚠ Heating output problem            E12      │  what, in words + code
│ Heating is off for safety.                   │  what the device did
│ Fan and cooling still work.                  │  what still works
│ [ Details ]                       [ OK ]     │  what to do / where to look
└──────────────────────────────────────────────┘
```

- After `OK`, a persistent amber/red line remains on Home until resolved.
- Fault codes are listed in project docs so a guest can read the code to
  Stefan over the phone.
- Unavailable equipment (e.g. interlock or lockout) uses the same template
  plus the Mode button reason line (§4.3).

### 4.15 Slow systems (radiant)

Radiant heat responds over hours. A forced-air UI that implies "press + and
it gets warmer soon" leads people (especially guests) to crank the setpoint
up, overshoot and then complain. When the active output's delivery type is
**radiant**:

- Status line adds the qualifier: `● Heating · slow system`. Tapping it:
  `Radiant heat warms the room over several hours. Raising the setting
  further won't make it faster.`
- Adjust-setpoint predicted-effect line (§4.2) says `Room will warm slowly,
  over a few hours`, never `Will start heating` alone. No time-to-target
  estimate unless the controller has a measured basis for one (later
  feature).
- **Large jumps:** if a single adjustment moves the setpoint more than a
  configurable amount (proposal 2 °C) above the measured temperature, show
  the slow-system note once per adjustment. No blocking or confirm dialog.
- **Off and mode changes:** `Heating off. The floor stays warm for hours.`
  so nobody thinks the change didn't work.
- **Equipment state honesty:** if the controller uses long cycles or
  anticipation (requirements: slower control strategy), the status line
  shows what the output is actually doing (`Heating` vs `Idle · resting
  between cycles`), not the demand. Room below setpoint with output idle
  must show a reason (`Idle · slow-system cycle` or similar, wording to
  match firmware behaviour).
- Night setback (§4.5) with radiant: transitions need to start earlier
  than the clock time; the screen says `Warming up for 06:30`. Whether v1
  offers setback on radiant at all is part of Q4.

### 4.16 Cooling paused: condensation risk (radiant cooling)

Applies only if Y1 at Sun Peaks is confirmed as radiant cooling and dew-point
protection is enabled (requirements). It is a **Paused** state: the request
stands, the equipment is held off by a condition with no fixed end time.

```
┌──────────────────────────────────────────────┐
│ [ COOL ▾ ]                    Living · 4 min │
│   26.0°C              ┌───────────────────┐  │
│   Inside · 62% RH     │     Cool to       │  │  humidity shown in this state
│                       │ [ − ]  24.0  [ + ]│  │
│                       └───────────────────┘  │
│──────────────────────────────────────────────│
│ ⏸ Paused · condensation risk      [ Why? ]   │
└──────────────────────────────────────────────┘
```

- `Why?`: `The air is humid enough that cooling surfaces could get wet.
  Cooling resumes automatically when it's drier. Opening windows in humid
  weather makes this last longer.` Wording to be checked against the actual
  protection rule (dew point vs surface/supply temperature) once defined.
- Shows the humidity value and which sensor it comes from. If humidity data
  is stale or missing, the screen says so and shows whatever the controller
  then does (expected: cooling stays paused; to confirm with firmware).
- Partial protection (cooling allowed at a reduced level, if the controller
  supports it): `Cooling · limited (humidity)`.
- Reported to HA as a distinct reason, not as a fault.

---

## 5. Physical interaction: touch only vs ring/buttons

| Option | For | Against |
|---|---|---|
| **Touch only** + large +/− targets | Fewest parts; no moving parts to wear or wobble on a 3D-printed prototype; enclosure stays thin; cap touch controllers can wake on touch at low current (to confirm); clearly different from a Nest | Not usable by feel; gloves/wet hands; accidental touches (mitigated by wake-only first touch) |
| Rotating ring around a round screen | Fast, tactile setpoint; familiar to Nest users | Forces round form (§2 B and its costs); bearing, detents and encoder; hard to make feel good when printed; strongest Nest resemblance |
| Two physical up/down buttons beside the screen | Usable by feel and with gloves; universally understood; contact switches can wake the MCU with ~zero standby power | Extra openings, wiring and parts; duplicates on-screen +/−; buttons without a lit screen give no feedback |
| Recessed service button (pinhole or edge) | Needed anyway for factory reset/recovery without the UI | Not an everyday control |

**Recommendation: touch-only for everyday use in prototype v1, plus one
recessed service button for reset/recovery.** Justification: it serves the
three common tasks (check, adjust, fan) with large labelled targets, keeps
the rectangular form that gives room for honest status words, minimises
mechanical risk on the first enclosure, and is distinct from Nest. Revisit
physical up/down buttons **after** the prototype touch test if gloves at Sun
Peaks, older guests or accidental touches turn out to be real problems
(Q10). hw-mechanical should not need to reserve space for them in v1.

---

## 6. Draft project UX guidelines

Project-owned rules for all user-facing work on this device. Reviewers check
designs and screenshots against these.

1. **Measured, requested and actual are always visually distinct.** Measured
   = biggest, unboxed, labelled with source. Requested = boxed, prefixed with
   a verb ("Heat to"). Actual = status line with icon + fixed word.
2. **Never claim equipment is running before it is.** Show `Waiting`/
   `Stopping` with the reason and an honest countdown.
3. **Control beats UI.** UI is shed first under low energy; nothing on screen
   may block or delay a control decision.
4. **Dark by default; static when lit.** No continuous animations; redraw on
   change only; countdowns at most every 10 s.
5. **The first touch on a dark screen only wakes.**
6. **Words and icons, never colour alone.** Every mode, state and fault has a
   word.
7. **Sizes:** glance value ≥ 12 mm cap height; primary ≥ 6 mm; secondary ≥
   2.5 mm; nothing below 2 mm. Touch targets ≥ 9 mm (≥ 12 mm for +/− and
   Fan) with ≥ 2 mm gaps. Sizes are in millimetres on the glass, converted
   per panel.
8. **No gesture-only actions.** Swipes, long-presses and holds are shortcuts
   to something also reachable by a visible button (installer entry
   excepted).
9. **Fan is one tap from Home** in every mode where a fan is configured.
10. **Hide what isn't installed; explain what is unavailable.** No G wire →
    no fan anywhere (screen and HA).
11. **Show staleness.** Any value older than its expected refresh shows its
    age; beyond its threshold it shows `—`, never the last value.
12. **Say what still works.** Every error states what the device did, what
    still works and where to look; with a code a guest can read out.
13. **Works without Wi-Fi or Home Assistant.** No daily task requires a phone
    or HA. Offline is information, not an error.
14. **Units are a device setting** (°C 0.5 steps / °F 1 steps) and appear on
    the measured value.
15. **Night-safe.** The device never lights a dark room on its own by default;
    night brightness is capped.
16. **Changes from elsewhere are attributed** ("by Home Assistant at 14:05").
17. **Installer settings are protected** from guests; user settings are not.
18. **Set expectations for slow systems.** On radiant outputs, never imply
    quick response; say it is slow, and that a higher setting won't speed it
    up.
19. **Waiting vs Paused.** A timer hold is `Waiting` with a countdown; a
    condition hold (e.g. condensation risk) is `Paused` with the reason and
    no invented time.
20. **Power source sets the screen policy, not the rules.** A C wire allows
    longer screen time and an optional always-on glance; dark-at-night,
    static screens and wake-only first touch still apply.
21. **Evidence labels.** UX reviews state whether they inspected a mockup, a
    firmware screenshot, a photo/video of a prototype or a person using it.
    Legibility, glare, touch accuracy and tactility are only confirmed on a
    physical prototype.

---

## 7. Open questions for Stefan

1. **Auto (heat/cool) mode:** OK to leave it out of v1? (Recommendation:
   yes.)
2. **Fan-only use:** run until stopped, or with a timer (1 h / 4 h)? Do you
   ever want the fan on continuously *during* heating or cooling?
3. **Mounting:** keep the Nest location? Approximate size of the marks/holes
   the new enclosure must cover, and mount height. Is the spot near a window,
   heat source or bedroom door?
4. **Schedule:** none on the device (HA schedules), or the minimal Night
   setback in §4.5? Did you use Nest schedules/Eco at either site?
5. **Updates:** automatic when idle, or only when you tap Install?
6. **Wake:** should walking past light it up (costs energy, may wake it
   often in the hallway) or only a hand near it / touch? Is a tiny status LED
   acceptable for the "alive but no screen" case?
7. **Wi-Fi setup:** OK for setup to use a phone (QR / BLE provisioning), with
   the on-screen keyboard as fallback?
8. **Installer lock:** hidden long-press, or a PIN? Also a child/guest lock
   for the whole screen?
9. **Guests (Sun Peaks):** setpoint limits for guests? Reset to a default
   setpoint after a stay? Languages other than English (e.g. French)?
10. **Physical controls:** OK with touch-only for the first prototype and
    revisiting physical up/down buttons after trying it with gloves?
11. **Always-on temperature:** is "dark until approached" acceptable at
    Mercer Island, or is an always-visible temperature worth the extra power
    and an AMOLED or MIP display (§3.5)? At Sun Peaks (C wire), do you want
    the optional dim always-on glance (§3.6)?
12. **Screen size:** 2.8" (smaller enclosure, tighter layout) or 3.5" (more
    readable, ~100 mm wide enclosure)?
13. **Units at Mercer Island:** °F assumed. Correct?
14. **Sun Peaks Y1:** what does it drive — radiant cooling, a separate air
    conditioner, or nothing? If radiant cooling, is there an existing
    dew-point/condensation control on the equipment side?
15. **Sun Peaks radiant type:** in-floor slab, thin floor or wall/ceiling
    panels? Is there a floor sensor? (Sets how slow, and whether the UI can
    show floor temperature.)
16. **Sun Peaks mount location:** where is the existing thermostat (sun,
    fireplace, entry door with cold drafts, ski-boot area)?

---

## Usability questions that need a physical prototype

These cannot be answered from wireframes or renders:

- Glance number legible at 2 m in the actual hallway, day and night, from
  above/below/side; glare from nearby windows.
- Night brightness cap: visible enough without lighting the hallway.
- Touch accuracy and mis-taps on 9–12 mm targets, including with cold hands
  and gloves.
- Approach-wake false-wake rate from hallway traffic and its energy effect.
- Accidental changes when cleaning or brushing past (wake-only first touch).
- Whether family and a first-time guest can, unaided: read the room
  temperature, raise the setpoint, turn the fan on and off (where fitted),
  understand a `Waiting` state, and (Sun Peaks) understand that radiant heat
  is slow without cranking the setpoint.
- Sun Peaks: whether the C-wire always-on glance is welcome or annoying at
  night.

## Handoffs

- **hw-electronics:** panel family/interface (SPI/QSPI with GRAM preferred);
  backlight and touch sleep currents; wake-sensor choice (far vs near field);
  energy tiers and a reserve for the minimal low-power frame; whether
  terminal connection and C-wire presence can be detected; power-source
  state exposed to firmware; humidity sensing accuracy for dew-point use;
  optional status LED.
- **hw-mechanical:** face size for 2.8" vs 3.5", Nest-footprint coverage,
  matte cover, recessed service button, sensor tab away from the backlight
  (more important with a longer-lit screen on C wire).
- **hw-firmware:** LVGL static-screen rule, display state machine (§3.2,
  §3.6), fixed status vocabulary including `Paused`, equipment-driven mode
  list (fan hidden without G), delivery type (forced air / radiant) and
  reason codes the UI can show honestly, attribution of remote changes.
