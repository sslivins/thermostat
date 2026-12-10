# UX and industrial-design direction (draft v1)

Status: **proposal by hw-ux, Gate 1 rework after review (issue #1, finding 9;
wording for findings 6 and 7).** Design direction only: nothing here has
been built, rendered on a panel or tried by a person. Numbers marked *est.*
are estimates for hw-electronics/hw-mechanical to replace with datasheet
calculations and then bench measurements. Panel families are examples;
**availability, pricing and exact specifications are unverified**.

Inputs read: `docs/requirements.md`, `docs/architecture.md` and
`docs/power-stealing-study.md` on `docs/gate1` at `bdda4d4`; the Gate 1
review (issue #1 comment 7593972072) and hw-lead assignment
(7593994222). `docs/control-spec.md` (hw-firmware) was being written in
parallel and was **not** available; §8 lists the assumptions this document
makes about it. Nest is a usability reference only (what people already
expect from a wall thermostat), not a design to copy.

Changes from v0: status words describe **calls/demands this thermostat
sends**, never equipment running (§4.0); one profile contract for Mercer
Island (direct equipment) and Sun Peaks (demand signal) (§0); C-wire loss and
OTA wording aligned with the power design (§3.6, §4.13); persistent,
actionable fault and low-temperature alerts (§4.17); UX acceptance criteria
(§9); state mapping assumptions for the control spec (§8).

---

## 0. Equipment profiles and what the UI can know

### 0.1 Profile contract (UX view)

Facts are from `requirements.md` (Stefan, 2026-12-10) unless marked.

| | **Direct equipment** — Mercer Island | **Demand signal** — Sun Peaks |
|---|---|---|
| Wires | Rh, W1, Y1, G; **no C** [fact] | Rh, C, W1, Y1; **no G** [fact] |
| Power | Power stealing [fact] | C wire [fact; installer-attested, see §3.6] |
| W1 | Call to gas furnace [fact] | Heat **demand** to the zone controller [fact] |
| Y1 | Call toward the heat-pump condenser (cooling only) [fact]; whether it goes to a contactor or electronics is **open** | Radiant cooling **demand** to the zone controller [fact] |
| G | Fan call; **fan-only one tap from Home** | Absent: **no fan anywhere** (screen, settings, HA) |
| Who protects equipment | Thermostat applies compressor min-off/min-run and furnace min-run [fact; values provisional] | Zone controller and ECO-0600 plant [fact]; thermostat applies **no compressor timers** to zone demands |
| Response speed | Forced air, minutes | Radiant, hours [fact] → "slow system" wording (§4.15) |
| Condensation | Not applicable | Mixing valve upstream handles dew point [fact]; thermostat backstop is configurable and **not expected to fire** (§4.16) |
| Units | °F [**assumption**, Q13] | °C [fact] |
| Users | Family | Family and guests |

Open choices (not facts): exact timer values, auto mode, schedule, HA
method, panel size, wake sensor.

The UI is one design. Its content follows the installer-configured
profile, terminals, power mode and units. It is not two products.

### 0.2 What the thermostat can and cannot observe

| Known to the thermostat | Not known (no plant feedback) |
|---|---|
| Its own mode and setpoint | Whether the furnace, condenser, blower, pump or heat source is running |
| Whether it is **calling** on W1/Y1/G (commanded state, confirmed by per-channel switch read-back) | How long the plant takes to respond, or whether a zone controller accepted the demand |
| Remaining time on **its own** timers (min-off, min-run, changeover, restart lockout) | Delays inside the furnace, condenser, zone controller or plant |
| Its sensor readings and their age | Whether every surface is safe from condensation (a humidity reading alone cannot show that) |
| Its power source state as reported by the power manager | Whether an alert sent to HA reached a person |

UI rule that follows: **show only what is in the left column, and say so
when it matters.** Status words describe the call. Detail screens state the
limit (e.g. `The thermostat can't see whether the furnace is running`).

---

## 1. Users and context

| Aspect | Assumption / requirement | Design consequence |
|---|---|---|
| Mounting | Wall, hallway, replacing the Nest at its current location (Mercer Island); existing thermostat locations at Sun Peaks | Enclosure must cover the old Nest footprint/marks (size **unconfirmed**, Q3). Mount height inherited, typically ~1.3–1.5 m (**unconfirmed**) |
| Viewing distance | **Glance:** 1–3 m while walking past. **Interact:** 0.3–0.5 m, standing in front | Two type tiers: one glance value readable at 2 m, everything else at arm's length |
| Viewing angle | From above (tall adults), below (children, seated), and from the side along a hallway | Wide-angle panel (IPS or OLED). No TN panels |
| Lighting | Dark at night; mixed daylight/artificial by day; possible window glare | Ambient-driven brightness; low night cap; dark theme; matte/anti-glare cover preferred |
| Users | Stefan (expert, installer), family (casual), children, **guests at Sun Peaks** (unfamiliar, metric, may not read English fluently) | Every control has a word **and** an icon; no hidden gestures for user tasks; installer settings protected |
| Frequency | A few interactions per day; fan-only often at Mercer Island; usually nobody is looking | Optimise: check temperature, change setpoint, toggle fan (where fitted), notice an alert |
| Accessibility | Older relatives/guests, low vision, colour-vision deficiency, gloves/cold hands at a ski lodge | Large targets, high contrast, colour never the only cue, no time-pressured input, no gesture-only actions |
| Connectivity | Home Assistant optional; device fully usable standalone | No daily task needs a phone or HA; setup may offer a phone path |

### Legibility targets (derived, to verify on a prototype)

20/20 acuity resolves ~5 arcmin (≈ 1.45 mm letter height per metre). For
comfortable reading with reduced vision, use about 3–4× that.

| Tier | Viewing distance | Minimum cap height | Used for |
|---|---|---|---|
| Glance | 2 m | **≥ 12 mm** | The one primary value on Home |
| Primary | 0.5 m | **≥ 6 mm** | Setpoint, mode name, call-state word, alert title |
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
| Room for honest words ("Cooling call in about 4 min · compressor rest") | No | Limited by circle | **Yes** | Limited | Yes but slow refresh |
| Interface / GPIO | SPI, few pins | **RGB parallel ~16–18 data pins + PSRAM framebuffer** | SPI, few pins | QSPI, few pins | SPI, few pins |
| ESP32 can sleep while an image is shown? | Yes (panel GRAM) | **No** — RGB streamed continuously | **Yes** (panel GRAM) | Yes (panel GRAM) | Yes; image persists at ~zero power |
| Screen-on power (est.) | Low | Highest (streaming + backlight) | Backlight-dominated, PWM-dimmable | Scales with lit pixels | µW static (MIP), zero static (e-paper) |
| Night behaviour | Backlight bleed | Backlight bleed | IPS glow on black | True black | Invisible in the dark without a front light |
| Risks | Too small | GPIO budget, power, Nest look-alike | Larger enclosure than a Nest | Burn-in; fewer touch variants; sourcing | No integrated touch, mono, slow |

### Recommendation

**C: rectangular landscape IPS panel, 2.8" (320×240) baseline, up to 3.5"
(480×320), SPI with on-panel GRAM, integrated capacitive touch.** Same panel
for both profiles.

- Active area **≈ 58×43 mm to 74×49 mm**; pixel pitch ≈ 0.18 mm (2.8") to
  0.15 mm (3.5"). At 0.18 mm, a 9 mm target is ≥ 50 px and a 12 mm glance
  digit ≈ 67 px cap height. 320×240 is the minimum that fits Home; 3.5"
  gives room for guests and longer words.
- Rectangular gives the most area per enclosure size for **words**, which
  this device needs: call holds, sensor staleness, alerts, guest
  explanations.
- SPI + GRAM lets the ESP32 render once and light-sleep while the image
  stays. A round RGB panel (B) streams continuously and uses GPIOs needed
  elsewhere (for hw-electronics to confirm).
- Not a Nest look-alike.
- Enclosure (hw-mechanical to refine): roughly 85×75 mm (2.8") to
  100×75 mm (3.5") face, softly rounded corners, **covers old Nest marks**
  (Q3). Matte/anti-glare cover preferred; optical bonding optional.
- Choose a panel whose backlight dims smoothly to a very low level (night
  cap; optional C-wire glance).

**D (AMOLED)** stays the evaluated alternative if an always-visible night
glance is wanted in steal mode. **Reject A.** **Do not default to B.** **E**
only as a separate always-on secondary display if Stefan values it over
cost and complexity.

Bench questions for hw-electronics: backlight current at the brightness
levels below; panel and touch-controller sleep current; low-power
wake-on-touch current.

---

## 3. Wake model and power-aware behaviour

### 3.1 Principles

1. **Control first, screen second.** The control loop, output safety and
   protection timers never wait for, or are starved by, the UI. The UI is
   the first load shed when energy is short.
2. **Screen dark by default.**
3. **Static when lit.** No continuous animation; redraw only on change
   (countdowns at most every 10 s), so the ESP32 can sleep while the panel
   holds the image.
4. **The first touch on a dark screen only wakes it.** It never changes a
   setting.
5. **Alerts are not shed.** An active alert is shown on every wake, at any
   power tier that allows a frame (§3.4, §4.17).

### 3.2 Display states

```
             approach (far-field)                 touch
   ┌──────┐ ───────────────────► ┌────────┐ ───────────────► ┌──────────┐
   │ DARK │                      │ GLANCE │                  │ ACTIVE   │
   │ off  │ ◄── no motion ────── │ read   │ ◄── idle ─────── │ interact │
   └──────┘     T_glance         │ only*  │     T_glance     └──────────┘
      ▲  ▲         touch (wake only)  └────────────────────────────▲
      │  └─────────────────────────────────────────────────────────┘
      └──── T_active after last touch (fade ~0.5 s) from ACTIVE
```
\* In GLANCE the screen is already visible, so a touch acts normally.

| State | Shows | Brightness | Exit |
|---|---|---|---|
| DARK | Nothing (backlight off, panel sleep) | 0 | Approach → GLANCE (unless suppressed); touch → ACTIVE |
| GLANCE | Home, with any active alert banner | Ambient-scaled, capped at night | No motion `T_glance` → DARK; touch → ACTIVE |
| ACTIVE | Any screen | Ambient-scaled | `T_active` since last touch → Home → DARK |

Timeouts per power mode are in §3.6. All are proposals for prototype tuning.

### 3.3 Wake sources

- **Approach** at 1–2 m needs a far-field sensor (low-power PIR class). A
  short-range IR proximity sensor (~10–20 cm) only wakes when a hand is near.
  **UX recommendation:** far-field if the steal budget allows, with walk-by
  mitigation (short GLANCE, rate limit, night suppression); otherwise
  near-field. Decision for hw-electronics.
- **Touch** anywhere on the screen, always.
- **Alert wake:** with an active alert, the next detected approach wakes to
  GLANCE even at night (at the night brightness cap). Never spontaneously in
  an empty room.

### 3.4 Energy tiers (power-steal mode)

The power manager reports a tier; thresholds belong to hw-electronics. UX
behaviour:

| Tier | Screen behaviour | User sees |
|---|---|---|
| **Normal** | As §3.2 | Nothing about energy |
| **Reduced** | Approach-wake off except for alerts; brightness capped; `T_active` 15 s; no OTA download; Wi-Fi reconnect throttled | "Energy saving" icon; Settings › Power explains (§4.12) |
| **Critical** | One minimal frame on touch at lowest usable brightness for ~3 s, then dark | §4.12 minimal frame: actual call state, setpoint, room temperature, any alert title |
| **Floor** | No screen | Optional single low-current LED blink on touch (Q6) |

- hw-electronics should reserve energy for one minimal frame above the
  control reserve, so a touched thermostat is not simply unresponsive in
  Critical.
- Harvest varies with call state (idle vs active steal, and a reduced-power
  mode during cooling if active steal is not proven). The UI must not show
  a fault just because a call is active.
- Illustrative only (est.): screen-on ~300 mW × 8 s GLANCE ≈ 2.4 J per
  walk-by. Rate limit (proposal): ≤ 1 approach-GLANCE per 60 s; continued
  motion extends it up to 20 s.

### 3.5 Night and always-on

- **Night** (ambient below a threshold): approach-wake suppressed except for
  alerts; touch wakes at a low brightness cap; dark theme. The thermostat
  does not light a dark room on its own except to show an active alert to
  someone who approached.
- **Always-on is not the default in either mode.** Steal-mode options and
  est. cost: IPS backlight at minimum, tens of mW (likely over budget);
  AMOLED digits only, ~single-digit to 10 mW; MIP secondary display, µW.
  Measurements needed before any is promised.

### 3.6 Power modes: C wire vs power stealing

Aligned with the power design (`architecture.md` Power; study §§2.3, 7).
The power mode is a power-manager state. The UI shows it; it does not
decide it.

| Behaviour | Steal mode (Mercer Island) | C-wire mode (Sun Peaks) |
|---|---|---|
| Default display | DARK | DARK |
| Approach wake | Optional, rate-limited, off at night (alerts excepted) | On, no rate limit; off at night (alerts excepted) |
| `T_glance` / `T_active` | 8 s / 30 s | 20 s / 60 s |
| Settings/pairing screens | Time out; pause when energy is short | Stay on until left |
| Always-on glance | Not offered unless Stefan accepts cost and display option (§3.5) | Offered, **off by default**: dim Home by day; at night off or very low cap |
| Energy tiers (§3.4) | Apply | Not shown while C power is present |
| OTA download | Only when store ≥ 80 %, chunked with pauses | No store threshold |
| OTA restart | Only when **no call is active** and the store holds the restart reserve | Only when **no call is active** |
| Settings › Power | `Power: from control wires (no C)` · energy level · savings in effect | `Power: C wire (set by installer) · voltage present` |

Rules that do **not** relax with a C wire: dark by default, static screens,
wake-only first touch, control first.

**C wire identity is installer-attested.** Voltage on the C terminal is
corroboration only; the UI never says `C wire detected`. It says
`C wire: set by installer` plus `voltage present` / `no voltage`.

**Loss of C power** (installer set C mode, no voltage now). Per the lead's
power direction the device drops to **reduced power** and runs from its
store, using steal harvest **only** where steal is enabled and verified for
that profile and wiring (the power design decides; harvesting from Sun Peaks
zone-controller inputs is unverified and locked out until qualified). The
UI shows a persistent alert (§4.17):

```
┌──────────────────────────────────────────────┐
│ ⚠ No power on the C wire                A21  │
│ Running on reserve power. Screen and Wi-Fi   │
│ are limited.                                 │
│ If reserve runs out, all calls turn off and  │
│ the screen goes dark.                        │
│ Check the C wire at the thermostat and at    │
│ the zone controller / transformer.           │
│ Since 14:02 · Reported to Home Assistant     │
│ [ Details ]                          [ OK ]  │
└──────────────────────────────────────────────┘
```

The text follows the actual power-manager state: if a verified steal path
is active, the second line becomes `Running on power from the control
wires (reduced).` The device never silently switches power mode.

---

## 4. Screen inventory and states

All wireframes are 320×240 landscape. A 480×320 panel keeps the layout with
more margin. `[ ]` = touch target (≥ 9 mm; `[+]`/`[−]`/Fan ≥ 12 mm).

### 4.0 Three things that are never confused

| Concept | Visual rule | Example |
|---|---|---|
| **Measured** room temperature | Largest number, unboxed, labelled with its source | `21.5°` / `Inside · Hall` |
| **Requested** setpoint | Inside a bordered control, prefixed with a verb | `Heat to 20.0°`, `Cool to 24°` |
| **Call** this thermostat is sending | Status line, icon + fixed words, separate band | `● Calling for heat`, `○ Not calling`, `◔ Waiting · cooling call in about 4 min` |

There is **no "equipment state"** on the thermostat. Equipment is not
observed (§0.2).

**Status vocabulary** (fixed; generic so it maps onto the control spec, §8):

| Word on screen | Meaning (evidence) | Example |
|---|---|---|
| **Calling for heat / cooling / fan** | That output is commanded on **and** its read-back confirms the switch is closed | `● Calling for heat` |
| **Not calling** | Mode on, no call needed | `○ Not calling · at 20°` |
| **Waiting** | Call needed, held by **this thermostat's** timer; remaining time is exact | `◔ Waiting · cooling call in about 4 min` |
| **Ending** | Call no longer needed but held on by a minimum-run timer | `◔ Ending · heat call ends in about 2 min` |
| **Held** | Call needed, blocked by a condition with no fixed end (condensation backstop, missing input, power) | `⏸ Held · condensation backstop` |
| **Off** | Mode off; no calls | `Off` |
| **Unavailable** | Mode cannot run (fault, lockout, not configured) | `Cooling unavailable · output fault` |
| **Output fault** | Command and read-back disagree | §4.14 |

Profile-specific detail (tap the status line):

- Direct (MI): `The thermostat is calling the furnace on W1. It can't see
  whether the furnace is running. The furnace may wait before its blower
  starts.`
- Demand (SP): `Heat demand sent to the zone controller. The zone
  controller and heating plant decide when the pump and heat source run.`

Countdowns appear only for timers the thermostat owns (§0.2). No estimates of
plant delays or time to reach the setpoint.

Units: °F setpoints in 1 °F steps; °C setpoints in 0.5 °C steps. Measured
values at the same resolution with display hysteresis (no flicker). Unit
symbol on the measured value. Unit is a device setting.

Colour (secondary cue only, always with a word and an icon): heat = warm
orange, cool = blue, fan = neutral teal, off/not calling = grey, warnings =
amber, faults = red outline with ⚠. Verify with colour-vision simulation and
on the prototype.

### 4.1 Home

Mercer Island (direct, G fitted):

```
┌──────────────────────────────────────────────┐
│ [ HEAT ▾ ]                     Hall · now    │  mode chip │ source · age
│                                              │
│   68°F                ┌───────────────────┐  │
│   Inside              │      Heat to      │  │
│                       │ [ − ]   70   [ + ]│  │
│                       └───────────────────┘  │
│──────────────────────────────────────────────│
│ ● Calling for heat              [ ✣ Fan ]    │  call state │ fan shortcut
└──────────────────────────────────────────────┘
```

Sun Peaks (demand, no G):

```
┌──────────────────────────────────────────────┐
│ [ HEAT ▾ ]                   Living · 3 min  │
│                                              │
│   20.5°C              ┌───────────────────┐  │
│   Inside              │      Heat to      │  │
│                       │ [ − ]  21.5  [ + ]│  │
│                       └───────────────────┘  │
│──────────────────────────────────────────────│
│ ● Calling for heat · slow system             │  no fan control at all
└──────────────────────────────────────────────┘
```

- **Mode chip** opens Mode (§4.3).
- **Source** shows the controlling sensor and its age; amber when stale
  (§4.10).
- **Status-bar icons** appear only when relevant: network problem (§4.9),
  energy saving (§4.12), update (§4.13).
- **Active alert**: an amber/red banner replaces the top line until the
  condition clears (§4.17).
- **Fan shortcut** only when G is configured. Without G the space stays
  empty.
- In **Off**: setpoint control replaced by `Off · no calls` with
  `[ Turn on ]` → Mode.

### 4.2 Adjust setpoint

`[+]`/`[−]` change the setpoint (one step per tap; hold repeats after 0.5 s
at ~4 steps/s). While adjusting, the setpoint becomes the large number:

```
┌──────────────────────────────────────────────┐
│ Heat to                          Inside 68°F │
│                                              │
│  [ − ]            71°F            [ + ]      │
│                                              │
│            Will call for heat                │  effect on the CALL only
│──────────────────────────────────────────────│
│ ○ Not calling                       [ Done ] │
└──────────────────────────────────────────────┘
```

- Saved locally at once; the controller acts after 1.5 s without input.
  Back to Home after 3 s idle or `Done`.
- Effect line describes the call, from the control spec's answer:
  `Will call for heat`, `Heat call will end`, `Waiting · cooling call in
  about 4 min (compressor rest)`, `No change to calls`. Sun Peaks adds the
  slow-system note (§4.15).
- At a limit: `Highest heat setting is 30°C`.
- Remote change attribution on the next wake: `Set to 20° by Home Assistant
  at 14:05`.

### 4.3 Mode

```
┌──────────────────────────────────────────────┐
│ Mode                                  [ ✕ ]  │
│ ┌─────────┐ ┌─────────┐ ┌─────────┐ ┌───────┐│
│ │  ▲      │ │  ❄      │ │  ✣      │ │ ⏻     ││
│ │  Heat   │ │  Cool   │ │  Fan    │ │  Off  ││  current mode outlined
│ └─────────┘ └─────────┘ └─────────┘ └───────┘│
│ Cool: call can start in about 4 min          │  reason line when relevant
└──────────────────────────────────────────────┘
```

- **Shown per profile:** Mercer Island **Heat, Cool, Fan, Off**; Sun Peaks
  **Heat, Cool, Off**. A mode whose output isn't configured is **hidden**.
- Configured but currently unavailable (fault, lockout): shown disabled with
  a reason line; tapping shows the reason.
- Selecting a mode applies it (no confirm) and returns to Home.
- **Changeover is never shown as immediate.** The Mode screen shows the
  control spec's answer for both calls, e.g. MI:
  `Heat call ends in about 2 min (minimum run). Cooling call can start in
  about 7 min.` or `Heat call ends now. Cooling call can start in about
  5 min.` SP shows only the times the demand profile actually defines; if
  none, `Heat demand ends now. Cooling demand starts now.`
- **Heat/cool auto: not offered in v1** (recommendation; Q1).

### 4.4 Fan-only (direct profile with G only)

**Mercer Island:** one tap from Home in Heat, Cool and Off.
**Sun Peaks / any install without G:** Fan mode, the Home shortcut, fan
settings and HA fan entities are **hidden, not disabled**.

```
┌──────────────────────────────────────────────┐
│ [ FAN ▾ ]                      Hall · now    │
│                                              │
│   68°F                ┌───────────────────┐  │
│   Inside              │   Fan only        │  │
│                       │   Until stopped   │  │
│                       └───────────────────┘  │
│──────────────────────────────────────────────│
│ ● Calling for fan          [ Stop fan → Heat ]│  returns to previous mode
└──────────────────────────────────────────────┘
```

- `[✣ Fan]` → Fan mode; previous mode remembered; `[Stop fan → Heat]` names
  the mode it returns to. Any heat/cool call ends per the control spec's
  transition rules, shown as in §4.3.
- Optional duration (proposal): `Until stopped · 1 h · 4 h` (Q2).
- `Calling for fan` only after G read-back confirms. Detail text:
  `The thermostat is calling for the fan on G. It can't see whether the
  blower is running.`

### 4.5 Schedule (minimal proposal)

No on-device schedule editor in v1; HA can schedule. Optional, off by
default, for standalone use: **Night setback** (one time window, heat and
cool setpoints). Home shows `Night setting until 06:30`; a manual change is a
hold until the next transition. For radiant profiles a setback needs early
start, which is a control feature; the UI would show `Warming up for 06:30`
only if the controller does that (Q4).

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

- Row: name, value, age, battery (BLE), stale/fault badge.
- Fallback rule stated on screen (from control spec).
- Adding sensors (Settings): scan list with name/MAC suffix and live value
  so the user can match the physical device.

### 4.7 Settings and setup

- **User settings:** units, brightness/night, approach wake, temperature
  source, network status, alerts list, about/version.
- **Installer settings** (protected, Q8): profile, terminals, power mode,
  delivery type, timers (read-only unless unlocked), setpoint limits,
  low-temperature alert limit, condensation backstop, sensor offset, HA
  reset, factory reset, diagnostics.

Terminals screen. Each row distinguishes **set by installer** from **sensed**
(voltage present). Voltage never identifies a wire.

Mercer Island:

```
Terminal  Installer setting                 Sensed
 Rh       24 VAC supply                     voltage present
 W1       Heat call · gas furnace           —
 Y1       Cool call · heat pump (cool only) —
 G        Fan call                          —
 C        Not connected · power from wires  no voltage
 Profile: Direct equipment
```

Sun Peaks:

```
 Rh       24 VAC supply                     voltage present
 C        Common (C wire)                   voltage present
 W1       Heat demand · zone controller     —
 Y1       Cool demand · zone controller     —
          (radiant cooling)
 G        Not connected → Fan hidden        —
 Profile: Demand signal · radiant · slow system
 Condensation backstop: On (not expected to trigger here)
```

**First-boot setup** (units and profile/terminals required; rest skippable):

1. Units °C/°F (and 12/24 h).
2. Profile: `Direct equipment` or `Demand signal to a zone controller`.
3. Terminals and power mode as above. Unsupported combinations (per power
   and control design) are refused with the reason, not accepted silently.
   Shows `Heat and cool will never be called together.`
4. Wi-Fi (optional, §4.8). `Skip — control works without Wi-Fi.`
5. Home Assistant (optional).
6. Bluetooth sensors (optional).
7. Summary → Home.

An output test step is a later feature; it must never run on real
equipment without the authorization defined in the hardware gates.

### 4.8 Wi-Fi and Home Assistant pairing

- Preferred: provisioning from a phone (BLE provisioning, Improv-style, or
  SoftAP portal) with an on-screen **QR code** and short code. On-screen
  keyboard as fallback (Q7).
- HA pairing depends on the open integration method. Show state
  (`Not paired / Waiting for Home Assistant / Paired`), device name as it
  will appear in HA, unpair action.
- Pairing screens stay on in C mode; in steal mode they pause with a
  message when energy requires.

### 4.9 Offline

- Wi-Fi/HA lost: one crossed-network icon. Tap: `Not connected to Home
  Assistant since 14:02. Temperature control runs on this thermostat and
  doesn't need Home Assistant. Alerts can't be reported until it
  reconnects.`
- Informational, not an error colour, unless it causes stale sensors (§4.10)
  or blocks reporting of an active alert (§4.17 shows `Not reported`).

### 4.10 Sensor stale or missing

| Situation | Home shows |
|---|---|
| Chosen BLE sensor older than its stale threshold (control spec) | Source amber: `Bedroom · 32 min ⚠` |
| Past fallback threshold | `Using Hall — Bedroom not heard since 13:30` |
| BLE battery low | Badge on Sensors; HA attribute |
| Built-in sensor fault, BLE valid | `Built-in sensor fault — using Bedroom` + alert A1x |
| **No valid temperature** | Persistent alert (below) |

Without a valid reading the measured value is `—`, never the last value.

```
┌──────────────────────────────────────────────┐
│ ⚠ No valid temperature reading          A10  │
│ All calls are off. This thermostat is not    │  ← matches the actual
│ heating or cooling the house.                │    fail-off behaviour
│ Since 03:12 · Not reported (offline)         │
│ Check: built-in sensor, Bluetooth sensors.   │
│ [ Choose sensor ]   [ Details ]     [ OK ]   │
└──────────────────────────────────────────────┘
```

If the control spec defines a different behaviour for a profile, the text
follows it; the UI never promises freeze protection the device does not
provide (§4.17).

### 4.11 Timer holds (direct profile)

- Compressor min-off: `◔ Waiting · cooling call in about 4 min`, detail
  `Compressor rest (protects the equipment).`
- Min-run: `◔ Ending · cooling call ends in about 2 min`.
- Furnace min-run: same pattern for heat.
- Restart lockout (after reboot, power loss, update or rollback, if the
  control spec applies one): `◔ Waiting · cooling call in about 5 min ·
  after restart`.
- Whole minutes, rounded up; `less than 1 min` in the last minute; updated at
  most every 10 s. Times come only from the thermostat's own timers.
- The setpoint is shown as set; never rolled back or greyed by a hold.
- **Demand profile: no compressor timers.** Sun Peaks shows Waiting/Ending
  only for timers the demand profile defines (e.g. a minimum cycle, if any).

### 4.12 Energy (steal mode)

Reduced: energy icon; tap: `Saving energy: screen dimmer and wakes on touch;
Wi-Fi updates less often; Bluetooth sensors may update less often. Calls are
not reduced.` (The last sentence must match the power manager; if a tier
ever limits calls, the text says so.)

Critical minimal frame (lowest brightness, ~3 s):

```
┌──────────────────────────────────────────────┐
│ Low power · screen limited                   │
│ Heat to 70°   ·   Inside 68°F                │
│ ● Calling for heat                           │  actual call state
│ ⚠ A10 No valid temperature  (if any alert)   │
└──────────────────────────────────────────────┘
```

No "screen back in N min" unless the power manager gives a time.

### 4.13 Update

- **Download:** steal mode only with store ≥ 80 % (chunked); C mode
  unrestricted. Status icon; Settings shows `Downloading update 45%. Calls
  continue.`
- **Restart:** only when no call is active (both modes) and, in steal mode,
  the store holds the restart reserve. Otherwise: `Update ready · will
  install when no call is active` / `… when enough power is stored`.
- Restart screen: `Installing update — back in about 1 min. All calls are
  off during restart.` Direct profile adds, if the control spec applies a
  restart lockout: `Cooling may wait up to 5 min after restart.`
- **Rollback:** persistent notice A30 `Update didn't start correctly.
  Restored version 1.2.3.` until acknowledged; reported to HA.
- Automatic vs tap-to-install: Q5.

### 4.14 Faults

Template (all faults and alerts):

```
┌──────────────────────────────────────────────┐
│ ⚠ Heat output fault                     E12  │  what, words + code
│ Heat calls are off for safety.               │  what the device did
│ Cooling and fan calls are still available.   │  what still works
│ Since 14:02 · Reported to Home Assistant     │  when; reporting state
│ Call the owner and quote E12.                │  what to do
│ [ Details ]                          [ OK ]  │
└──────────────────────────────────────────────┘
```

- "Still available" lists only functions the control spec keeps enabled in
  that fault.
- Codes are documented so a guest can read one to Stefan by phone.

### 4.15 Slow systems (radiant, Sun Peaks)

- Status: `● Calling for heat · slow system`. Detail: `Radiant heat warms
  the room over several hours. A higher setting won't make it faster.`
- Effect line on adjust: `Will call for heat. Rooms warm slowly, over
  hours.` No time-to-target.
- Large jump (proposal: > 2 °C above room temperature in one adjustment):
  show the slow-system note once; no confirm.
- Turning heat off: `Heat demand off. Radiant floors keep giving off heat
  for a while.`
- If the controller cycles demand (long cycles, later predictive shut-off),
  the status line shows the actual demand state with a reason the control
  spec provides (e.g. `○ Not calling · slow-system cycle`), never `Calling`
  while the output is off.

### 4.16 Condensation backstop (radiant cooling)

At Sun Peaks the mixing valve keeps supply water above the dew point; the
thermostat's backstop is configurable and **not expected to fire**. So if
it fires there, something upstream may be wrong. Treat it as an alert, not a
normal pause.

```
┌──────────────────────────────────────────────┐
│ ⚠ Cooling held · condensation backstop  A40  │
│ Room 26.0°C, 64% RH. The thermostat stopped  │
│ calling for cooling. At this site the mixing │
│ valve normally prevents this.                │
│ Cooling demand resumes when the backstop     │
│ clears. Tell the owner if this repeats.      │
│ Since 15:20 · Reported to Home Assistant     │
│ [ Details ]                          [ OK ]  │
└──────────────────────────────────────────────┘
```

- Status line while active: `⏸ Held · condensation backstop`.
- Stale/missing humidity with the backstop enabled: `⏸ Held · no recent
  humidity reading` (if the control spec inhibits cooling then; expected).
- The UI never says surfaces are safe or dry. It reports only that the
  backstop is or isn't holding the call.
- Thresholds/margins are the control spec's; Details shows the inputs used
  (temperature, RH, their sources and ages) and the configured limit.

### 4.17 Alerts: persistence and freeze risk

**Model** (applies to every ⚠ above):

| Property | Rule |
|---|---|
| Persistent | Stored across restarts and power loss (control spec/firmware to persist). Shown on Home and every wake until the condition clears. |
| Acknowledge | `OK` collapses the full card to a Home banner; it does **not** clear an active condition. |
| Cleared | When the condition clears, the banner becomes `Resolved 16:40` for the next wake, then moves to Settings › Alerts history. |
| Times | Start time and clear time as recorded by the device. No predictions. |
| Reporting | `Reported to Home Assistant at 14:05` only after HA acknowledges, else `Not reported (offline)`. Never "owner notified". |
| Actionable | Every alert states what the device did, what still works, and one concrete next step. |
| Wake | Active alerts allow approach-wake at night (§3.3). |
| Repeated restarts | `Restarted 3 times in 10 min` (alert A50) with the last reset reason. |

**Low room temperature / freeze risk.** Installer-set limit (e.g. 7 °C /
45 °F, Q17):

```
┌──────────────────────────────────────────────┐
│ ⚠ Room is cold: 6.5°C (limit 7°C)       A60  │
│ Calling for heat.                            │  ← actual call state, or the
│ The house may be losing heat faster than it  │    reason there is no call
│ is being heated, or the heating plant isn't  │
│ responding. Check the heating system.        │
│ Since 02:40 · Reported to Home Assistant     │
└──────────────────────────────────────────────┘
```

- If there is no call (mode Off, fault, no valid temperature) the second line
  says so: `Not calling for heat: mode is Off. [ Turn heat on ]`.
- **Limit of the device, stated in Details and docs:** `This thermostat can
  only warn on its screen and through Home Assistant while it has power and a
  connection. It is not independent freeze protection.` Independent freeze
  protection and remote alerting for an unoccupied cold site are outside
  this device (review finding 6; owner: hw-lead/hw-firmware).

---

## 5. Physical interaction: touch only vs ring/buttons

| Option | For | Against |
|---|---|---|
| **Touch only** + large +/− targets | Fewest parts; no moving parts on a printed prototype; thin; wake-on-touch at low current (to confirm); clearly not a Nest | Not usable by feel; gloves/wet hands; accidental touches (mitigated by wake-only first touch) |
| Rotating ring around a round screen | Fast tactile setpoint | Forces round form (§2 B); bearing/detents/encoder; strongest Nest resemblance |
| Physical up/down buttons | Usable by feel/gloves; zero-standby wake | Extra openings and parts; no feedback without a lit screen |
| Recessed service button | Reset/recovery without the UI | Not an everyday control |

**Recommendation: touch-only for everyday use in prototype v1, plus one
recessed service button.** Revisit physical up/down buttons after the
prototype touch test with gloves and guests (Q10). No space reserved in v1.

---

## 6. Draft project UX guidelines

1. **Measured, requested and call are always visually distinct.** Measured =
   biggest, unboxed, with source. Requested = boxed, with a verb. Call =
   status line with icon and a fixed word.
2. **Never claim equipment is running.** Status words describe what this
   thermostat is calling for, confirmed by read-back. Detail text says what
   it can't see.
3. **Only real times.** Countdowns only for the thermostat's own timers;
   alert times are recorded times. No plant delays or time-to-target.
4. **Waiting, Ending, Held.** Timer hold before a call = Waiting; timer hold
   keeping a call on = Ending; condition hold = Held with reason, no time.
5. **Control first.** UI is shed first; nothing on screen delays control.
6. **Dark by default; static when lit.** Redraw on change only.
7. **The first touch on a dark screen only wakes.**
8. **Words and icons, never colour alone.**
9. **Sizes:** glance ≥ 12 mm cap; primary ≥ 6 mm; secondary ≥ 2.5 mm; nothing
   < 2 mm. Targets ≥ 9 mm (≥ 12 mm for +/− and Fan), ≥ 2 mm gaps. Measured on
   the glass.
10. **No gesture-only actions** for user tasks.
11. **Profile drives content.** Hide what isn't configured (no G → no fan
    anywhere, including HA); explain what is configured but unavailable. Fan
    one tap from Home where G exists.
12. **Show staleness.** Values past their threshold show `—`, not the last
    value.
13. **Alerts persist and are actionable**: what happened, what the device
    did, what still works, next step, since when, reported or not. OK hides
    the card; only the condition clearing resolves it.
14. **Don't over-promise.** No claims of freeze protection, condensation
    safety, notification delivery or power-mode changes beyond what the
    device has done.
15. **Works without Wi-Fi or Home Assistant.** Offline is information.
16. **Installer-attested vs sensed.** Wiring and power source show who said
    so; voltage never names a wire.
17. **Units are a device setting** (°C 0.5 / °F 1 steps).
18. **Night-safe.** Never lights a dark room on its own, except an active
    alert to someone who approached.
19. **Slow systems set expectations** (radiant): say it is slow and that a
    higher setting won't speed it up.
20. **Remote changes are attributed.**
21. **Installer settings are protected.**
22. **Power mode sets screen policy, not rules.** C mode allows longer screen
    time and optional always-on; the other rules still apply.
23. **Evidence labels.** UX reviews state whether they inspected a mockup, a
    firmware screenshot, prototype photos/video or a person using it.
    Legibility, glare, touch and tactility are confirmed only on hardware.

---

## 7. Open questions for Stefan

1. **Auto (heat/cool) mode:** leave out of v1? (Recommend yes.)
2. **Fan-only (MI):** until stopped, or timer (1 h / 4 h)? Fan on during
   heating/cooling ever wanted?
3. **Mounting:** keep the Nest location? Size of marks/holes to cover;
   mount height; near a window, heat source or bedroom door?
4. **Schedule:** none (HA), or the minimal night setback (§4.5)?
5. **Updates:** automatic when allowed, or only on tap?
6. **Wake:** walking past lights it (costs energy) or only a hand/touch?
   Tiny status LED acceptable for "alive but no screen"?
7. **Wi-Fi setup** from a phone (QR/BLE), keyboard as fallback?
8. **Installer lock:** hidden long-press or PIN? Child/guest lock?
9. **Guests (Sun Peaks):** setpoint limits? Reset after a stay? Languages?
10. **Physical controls:** touch-only first, revisit buttons after a glove
    test?
11. **Always-on:** dark-until-approached at Mercer Island OK? At Sun Peaks
    (C wire), want the optional dim always-on glance?
12. **Screen size:** 2.8" or 3.5"?
13. **Units at Mercer Island:** °F assumed. Correct?
14. **Sun Peaks radiant type:** slab, thin floor or panels? Floor sensor?
15. **Sun Peaks mount locations:** sun, fireplace, entry drafts, boot area?
16. **Alerts:** who should get HA notifications (Stefan's phone, a property
    manager)? Relates to the freeze-alert owner in review finding 6.
17. **Low-temperature alert limit** per site (e.g. 7 °C at Sun Peaks)?

---

## 8. State model and mapping assumptions (for `control-spec.md`)

UX names are generic so they map onto the firmware's state/transition
matrix. When `control-spec.md` lands, hw-ux will check this table against it
and file any mismatch as a finding rather than rename silently.

| UI concept | Assumed firmware signal | Assumption |
|---|---|---|
| Mode | `mode ∈ {heat, cool, fan, off}` ∩ configured outputs | Fan exists only with G configured |
| Call state per output | `call[W1|Y1|G] ∈ {off, on}` from **commanded and read-back agree** | Read-back exists per channel (architecture); disagreement raises an output-fault alert |
| Waiting / Ending | `hold = {kind: pre_call|keep_on, reason, remaining_s}` | `remaining_s` only for thermostat-owned timers (min-off, min-run, changeover, restart lockout); exact, not estimated |
| Held | `hold = {kind: inhibit, reason}` with no time | Reasons include `condensation_backstop`, `humidity_missing`, `power`, `fault` |
| Effect line (§4.2, §4.3) | A pure query: "if setpoint/mode became X, what happens to each call?" | Firmware can answer without acting, so the UI never guesses |
| Profile | `profile ∈ {direct, demand}`, `delivery ∈ {forced_air, radiant}` | Compressor timers only in `direct` |
| Temperature source | `source{id, value, age_s, state ∈ fresh|stale|fallback|none}` | Thresholds defined in control spec |
| Power | `power ∈ {c_mode, c_lost, steal_normal, steal_reduced, steal_critical, steal_floor}`; `c_attested`, `c_voltage_present` | Power manager owns transitions; UI only renders |
| Update | `ota ∈ {idle, downloading(pct), ready_wait_idle, ready_wait_energy, restarting, rolled_back(ver)}` | Restart only with no call active |
| Alerts | `alert{code, severity, started_at, cleared_at?, acked, reported_at?}` persisted in non-volatile storage | Survives restart; `reported_at` set only on HA acknowledgement |
| Remote change | `last_change{source ∈ local|ha|schedule, at}` | — |

HA note: HA's climate `hvac_action` ("heating", "cooling", "fan") will be
fed from **call state**. The integration should label it as the
thermostat's call (attribute or entity description) so HA dashboards don't
imply plant telemetry.

---

## 9. UX acceptance criteria (prototype, Gate 5 bench; proposals)

These need a physical prototype and a person; none is met yet.

| Area | Criterion (proposal) |
|---|---|
| Wake latency | Touch on a dark screen → first frame ≤ 0.5 s; approach → visible ≤ 1 s (far-field option) |
| Wake-only first touch | 0 setting changes from a touch on a dark screen in a 50-touch test |
| Touch accuracy | ≥ 95 % first-try hits on 9 mm targets, ≥ 98 % on 12 mm, bare hand; report gloved results separately |
| Legibility | Glance value read correctly at 2 m by 5 adults with normal/corrected vision, day and night lighting, ±45° horizontal |
| Contrast | Primary text ≥ 7:1, secondary ≥ 4.5:1 (computed from rendered colours; confirmed visually on the panel) |
| Night | At the night cap, screen does not visibly light the hallway (observer judgement, then a luminance number once measured) |
| Tasks | Family member and a first-time guest, unaided: read room temperature, change the setpoint, turn fan on/off (MI), state what "Waiting" means, find what an alert asks them to do |
| Sensor display | Displayed temperature equals the value used by control (same source, same rounding) in firmware screenshots |
| Face temperature | Front face not noticeably warm to touch; numeric limit set with hw-electronics/hw-mechanical together with the sensor self-heating limit |

Sensor accuracy/self-heating, thermal limits and mounting tolerances are
product requirements owned by hw-lead with hw-electronics/hw-mechanical;
UX's part is the last two rows and the mounting-height question (Q3).

---

## Handoffs

- **hw-electronics:** panel/interface (SPI/QSPI with GRAM); backlight and
  touch sleep currents; wake sensor; power tiers incl. minimal-frame reserve;
  `power` states and C-loss behaviour as in §3.6; per-channel read-back;
  optional status LED.
- **hw-mechanical:** 2.8" vs 3.5" face, Nest-mark coverage, matte cover,
  recessed service button, sensor tab away from the backlight.
- **hw-firmware:** §8 signals, especially the effect query, hold reasons with
  exact remaining time, persisted alerts, `hvac_action` = call state, fan
  hidden without G, no compressor timers in the demand profile.
