# UX and industrial-design direction (draft v2)

Status: **proposal by hw-ux, Gate 1 round 2 (issue #1 delta finding 14;
lead ruling 7595359999).** Design direction only: nothing here has been
built, rendered on a panel or tried by a person. Numbers marked *est.* are
estimates for hw-electronics/hw-mechanical to replace with datasheet
calculations and then bench measurements. Panel families are examples;
**availability, pricing and exact specifications are unverified**.

Inputs read: `docs/control-spec.md` v1 on `docs/gate1-control2` at
`095f957` (§2 shared state map, §3, §5.4, §5.7, §7.3–7.4), and
`requirements.md`, `architecture.md`, `power-stealing-study.md` from
`docs/gate1` at `fb15673`; the delta review (issue #1 comment 7595342773),
the lead ruling (7595359999) and hw-firmware's note (7595569429). Nest is a
usability reference only, not a design to copy.

**Authority:** `control-spec.md` §2 is the single state map for firmware, UI
and HA. This document defines **words and layout only**. Where the two
disagree, control-spec governs behaviour and this document is corrected;
UX concerns about §2 are listed in §8.8, not edited into the spec.

**First bench baseline** (lead ruling): logic rail from isolated DC
injection (`power = dc_injected`). Steal-mode and C-mode screens below
are **[later rev]** like their control-spec states.

Changes from v1: C loss has no fallback to stealing (§3.6); OTA admission
follows control-spec §2.5 (§3.6, §4.13); A10 keeps fan-only (§4.10);
"Calling" needs `on_confirmed`, new "call sent · can't confirm" (§4.0);
Off shows frost protection (§4.1, §4.17); "Reported" needs
`ha_acknowledged` (§4.17); §8 maps one-to-one onto control-spec §2;
steal-mode cooling follows the cooling admission policy (§3.4).

Changes from v0 (kept): status words describe **calls/demands this
thermostat sends**, never equipment running; one profile contract for Mercer
Island (direct) and Sun Peaks (demand); persistent, actionable alerts; UX
acceptance criteria (§9).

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
| Condensation | Not applicable | Mixing valve upstream handles dew point [fact]; thermostat backstop is a configurable secondary that can still trip (§4.16) |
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
| Whether it is **calling** on W1/Y1/G: commanded state, and whether read-back **confirms** the switch is closed with 24 VAC present (`on_confirmed`) or **can't confirm** it (`on_unconfirmed`, no AC reference) | How long the plant takes to respond, whether a zone controller accepted the demand, or whether a load draws current |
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
- Harvest varies with call state; in steal mode a cooling call runs on the
  store under the cooling admission policy (control-spec §3.7, [later rev]). The UI must not show a fault
  just because a call is active; it shows the admission result instead
  (`Cooling held · not set up for this power mode` or `Cooling waiting ·
  charging`, §4.0).
- The tiers map to control-spec `power`: Normal = `steal_normal`, Reduced =
  `steal_reduced`, Critical = `steal_critical` (cooling ends, A20; heat and
  fan continue), Floor = `steal_floor` (calls end Y1, G, W1; dark). All
  are **[later rev]**: the first bench build is `dc_injected` and shows
  `Bench power` with no tiers.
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

Aligned with control-spec §2.4 (power) and §2.5 (OTA admission). The power
mode is a power-manager state. The UI shows it; it does not decide it.

| Behaviour | Bench (`dc_injected`, first build) | Steal mode (Mercer Island) [later rev] | C-wire mode (Sun Peaks) [later rev] |
|---|---|---|---|
| Default display | DARK | DARK | DARK |
| Approach wake | As C mode | Optional, rate-limited, off at night (alerts excepted) | On, no rate limit; off at night (alerts excepted) |
| `T_glance` / `T_active` | 20 s / 60 s | 8 s / 30 s | 20 s / 60 s |
| Settings/pairing screens | Stay on until left | Time out; pause when energy is short | Stay on until left |
| Always-on glance | Offered for bench use, off by default | Not offered unless Stefan accepts cost and display option (§3.5) | Offered, **off by default**: dim Home by day; at night off or very low cap |
| Energy tiers (§3.4) | None (test hooks only) | Apply | Not shown while `c_ok` |
| OTA download | Any time (aborted if it would exceed the blocking budget) | Only when **every channel is Not calling and** the energy check passes (≥ 1.5 × update energy plus call energy). A new demand stops the download; it resumes later. A call is never delayed for an update. | Any time, as bench |
| OTA restart | Only when every channel is Not calling (frost included) | Same energy check, re-tested, and every channel Not calling | Only when every channel is Not calling |
| Settings › Power | `Bench power` (shown also as a small status chip on Home so a bench unit is never mistaken for an installed one) | `Power: from control wires (no C)` · energy level · savings in effect | `Power: C wire (set by installer) · voltage present` |
| C lost / C mismatch | — | — | No OTA download or restart |

Rules that do **not** relax with a C wire or on the bench: dark by default,
static screens, wake-only first touch, control first.

**C wire identity is installer-attested.** Voltage on the C terminal is
corroboration only; the UI never says `C wire detected`. It says
`C wire: set by installer` plus `voltage present` / `no voltage`.

**Loss of C power** (`power = c_lost`: installer set C mode and fitted the
link, no R–C voltage now). There is **no fallback to power stealing**.
Control continues on the energy store and calls follow the store's energy
bands (control-spec §2.4): as the store drains, cooling ends first (A20),
and at the floor every call ends (cooling, then fan, then heat) and the
screen goes dark. The device publishes this alert once if it is connected,
then turns Wi-Fi and Bluetooth off; touch shows only the minimal frame
(§4.12). No update is downloaded or installed. At Sun Peaks losing C most
likely means the transformer is down, so the zone controller is probably
unpowered too; the alert says that.

```
┌──────────────────────────────────────────────┐
│ ⚠ No power on the C wire                A21  │
│ Running on stored energy. It does not        │
│ switch to the heating wires for power.       │
│ Wi-Fi and Bluetooth are off; when the store  │
│ runs out all calls end and the screen goes   │
│ dark.                                        │
│ Check the 24 V transformer and the C wire at │
│ the thermostat and zone controller.          │
│ Since 14:02 · Sent · not confirmed by HA     │
│ [ Details ]                          [ OK ]  │
└──────────────────────────────────────────────┘
```

The reporting line shows exactly one of the §4.17 reporting words; because
the radio turns off right after the single publish, `Sent · not confirmed
by Home Assistant` is the usual best case here. On the minimal frame the
alert is reduced to `⚠ No C power · stored energy`. The device never
silently switches power mode. `c_mismatch` (link and settings disagree)
shows E22 (§4.17) with all outputs off.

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

| Word on screen | Meaning (evidence; control-spec `call` / `out`) | Example |
|---|---|---|
| **Calling for heat / cooling / fan** | `CALLING` **and** `out = on_confirmed`: switch closed and 24 VAC present. Not proof the equipment runs. | `● Calling for heat` |
| **… call sent · can't confirm** | `CALLING` and `out = on_unconfirmed`: commanded on, but there is no 24 V reference to confirm it. Icon is hollow, not filled. After 10 min alert A70. | `◌ Heat call sent · can't confirm` |
| **Not calling** | `NOT_CALLING`, mode on | `○ Not calling · at 20°` |
| **Waiting** | `WAITING`: call needed, held only by **this thermostat's** timer; remaining time is exact | `◔ Waiting · cooling call in about 4 min` |
| **Ending** | `ENDING`: no longer needed, held on by minimum-run, demand minimum-on or fan overrun; exact time | `◔ Ending · heat call ends in about 2 min` |
| **Held** | `HELD`: call needed, blocked by a condition with no fixed end; reason always shown (§8.3) | `⏸ Cooling held · condensation backstop` |
| **Off** | `mode = off` (frost wording §4.1) | `Off`, `Off · frost protection 7°` |
| **Unavailable** | `FAULTED`, or mode not installed / not admitted | `Cooling unavailable · output fault` |
| **Output fault** | `out = contradicted` (read-back disagrees with command) → E12/E13/E14 | §4.14 |
| **No 24 V detected** | Outputs off and `out = off_unknown` on every channel (no AC seen); alert A71 after 60 s | `⚠ No 24 V detected` |

`out = settling` (just after a switch edge) keeps the **previous word** so
the line does not flicker. `out = not_configured` channels are hidden.
When a timer and a condition both apply, the line shows **Held** with the
reason; the timer is in the detail text (`also waiting 3 min for minimum off
time`).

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
- In **Off**: setpoint control replaced by the Off line plus
  `[ Turn on ]` → Mode. The Off line follows `frost`:
  - `disabled`: `Off`
  - `armed`: `Off · frost protection 7°C` (frost setpoint in the device
    unit, e.g. `41°F` at Mercer Island)
  - `active`: `● Off · calling for heat (frost protection)` on the status
    band with the A60 banner (§4.17). Heat is still a confirmed-call word:
    if `out = on_unconfirmed` it reads `◌ Off · heat call sent (frost
    protection) · can't confirm`.
- In **Cool** or **Fan** mode with frost `active`: cooling is shown
  `⏸ Cooling held · frost protection`, the fan keeps its own word, and the
  heat call is shown on a second status line `● Calling for heat (frost
  protection)`.
- In **safe mode** frost protection does not run: the Off line reads
  `All outputs off · safe mode` with E21 (§4.17), never `frost protection`.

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
- **Steal-mode cooling [later rev]:** until Stefan sets the cooling energy
  policy (control-spec §3.7), Cool stays selectable but the call is `⏸
  Cooling held · not set up for this power mode` with an installer hint
  (`Installer: set cooling energy limit`). Once set, a short store shows
  `◔ Cooling waiting · charging` (no countdown; the time is not known).
  Never on bench power or C power.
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
│ ● Calling for fan         [ Stop fan → Heat ]│  returns to previous mode
└──────────────────────────────────────────────┘
```

- `[✣ Fan]` → Fan mode; previous mode remembered; `[Stop fan → Heat]` names
  the mode it returns to. Any heat/cool call ends per the control spec's
  transition rules, shown as in §4.3.
- Optional duration (proposal): `Until stopped · 1 h · 4 h` (Q2).
- `Calling for fan` only when G is `on_confirmed`; otherwise `◌ Fan call
  sent · can't confirm`. Detail text: `The thermostat is calling for the
  fan on G. It can't see whether the blower is running.`
- In Cool mode the fan call comes first. If G is not confirmed within 2 s
  the cooling call is not started: `⏸ Cooling held · fan call not
  confirmed` plus E14 (§4.14).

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
│ (•) Hall (built-in)       21.5°   now        │
│ ( ) Bedroom  BLU H&T      20.1°   6 min ▮▮▮▯ │  battery
│ ( ) Kitchen  BLU H&T      —       2 h ⚠ stale│
│ ( ) Average of selected…                     │
│ If chosen sensor goes quiet: use Hall        │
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
 Condensation backstop: On (mixing valve is primary; backstop can still trip)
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
| Built-in sensor fault, BLE valid | `Built-in sensor fault — using Bedroom` + alert A11 |
| Chosen BLE sensor lost, built-in valid | `Using Hall — Bedroom lost` + alert A12 |
| **No valid temperature** | Persistent alert A10 (below) |

Stale thresholds are the control spec's and differ by power mode (BLE
sensors are read less often in steal mode); the UI shows the age, not the
threshold.

Without a valid reading the measured value is `—`, never the last value.

```
┌──────────────────────────────────────────────┐
│ ⚠ No valid temperature reading          A10  │
│ Heat and cooling calls are off. This         │  ← control-spec A10
│ thermostat is not heating or cooling the     │
│ house. Fan-only still works.                 │  ← only if G configured
│ Since 03:12 · Not reported                   │
│ Check: built-in sensor, Bluetooth sensors.   │
│ [ Choose sensor ]   [ Details ]     [ OK ]   │
└──────────────────────────────────────────────┘
```

- In Fan mode the fan call continues (`● Calling for fan`); the alert banner
  sits above it. Without G (Sun Peaks) the `Fan-only still works` line is
  omitted.
- Frost protection needs a temperature, so it cannot act during A10; Details
  says so: `Frost protection can't run without a temperature reading.`
- The UI never promises freeze protection the device does not provide
  (§4.17).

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

### 4.12 Energy (steal mode) [later rev]

Not shown on bench power or C power. Maps to `power = steal_*` (§3.4).

Reduced (`steal_reduced`): energy icon; tap: `Saving energy: screen wakes on
touch only; Wi-Fi reconnects less often; Bluetooth sensors may update less
often; updates wait. Calls are not reduced.`

Critical (`steal_critical`) and C lost (`c_lost`) minimal frame (lowest
brightness, ~3 s, on touch only):

```
┌──────────────────────────────────────────────┐
│ Low stored energy · screen limited           │  or `No C power · stored energy`
│ Heat to 70°   ·   Inside 68°F                │
│ ● Calling for heat                           │  actual call word (§4.0)
│ ⚠ A20 Cooling stopped: low energy            │  highest active alert
└──────────────────────────────────────────────┘
```

- In Critical, cooling ends as a protective stop and no new cooling call
  starts (A20 `Cooling stopped: not enough stored energy. Heat and fan
  continue.`). Heat and fan calls continue.
- Floor (`steal_floor`): every call ends (cooling, then fan, then heat) and
  the screen stays dark. After recovery, A20 `Calls stopped: power ran
  out at 02:10` is shown until acknowledged.
- No "screen back in N min" unless the power manager gives a time.

### 4.13 Update

Words follow control-spec `ota` (§2.5); admission is the spec's, not the
UI's (§3.6 table).

| `ota` | Settings › Update / status icon |
|---|---|
| `idle` | `Up to date · 1.2.3` |
| `downloading(pct)` | `Downloading update 45%. Calls continue.` Steal mode: if a call starts, `Download paused · resumes when no call is active` |
| `ready_wait_idle` | `Update ready · installs when no call is active` (frost-protection heat counts as a call) |
| `ready_wait_energy` [later rev] | `Update ready · waiting for enough stored energy` |
| `restarting` | Full screen: `Installing update — back in about 1 min. All calls are off during restart.` Direct profile adds `Calls may wait up to 5 min after restart (equipment protection).`; demand profile `… up to 10 min …` (boot starts every min-off timer). |
| `verifying` | Status icon `Checking update…`; Settings: `New version 1.3.0 running · checking (about 10 min)`. Calls work normally; boot timers show as Waiting. |
| `rolled_back(ver)` | Persistent alert A30 `Update didn't pass its checks. Restored version 1.2.3.` until acknowledged |
| any, `power = c_lost` / `c_mismatch` | `Updates paused · power problem` |

- Steal mode never says `downloading` while a call is active, and an update
  never delays a call.
- Automatic vs tap-to-install: Q5.

### 4.14 Faults

Template (all faults and alerts):

```
┌──────────────────────────────────────────────┐
│ ⚠ Heat output fault                     E12  │  what, words + code
│ Heat calls are off for safety.               │  what the device did
│ Cooling and fan calls are still available.   │  what still works
│ Since 14:02 · Reported to HA at 14:03        │  when; reporting state
│ Call the owner and quote E12.                │  what to do
│ [ Details ]                          [ OK ]  │
└──────────────────────────────────────────────┘
```

- "Still available" lists only functions the control spec keeps enabled in
  that fault. Untrustworthy-class faults (E10, E11, E15, E20, E21, E22)
  say `All outputs are off.` and nothing is listed as available.
- Codes are documented so a guest can read one to Stefan by phone.
- Latched output faults are re-armed **only by the installer on the
  device**; the card says `Installer reset needed` and HA shows no reset.

**Confidence alerts** (control-spec §2.3):

```
┌──────────────────────────────────────────────┐
│ ⚠ Can't confirm calls                   A70  │
│ The heat call has been sent for 10 min, but  │
│ the thermostat can't see 24 V to confirm it. │
│ It keeps calling. Heating may or may not be  │
│ running.                                     │
│ Since 14:12 · Not reported                   │
│ Check the 24 V transformer and wiring.       │
│ [ Details ]                          [ OK ]  │
└──────────────────────────────────────────────┘
```

- The status line already reads `◌ Heat call sent · can't confirm` from
  the first second; A70 only adds the persistent card after 10 min.
- A71 `No 24 V detected on the wires`: `Outputs are off and no 24 V is
  seen. The heating/cooling transformer may be off or a fuse blown. Calls
  can't reach the equipment.` Next step: check the transformer, the
  furnace door switch (MI), or the zone controller power (SP).

**Code list (wording owned here; numbering per control-spec §5.4):**

| Code | Title on screen | What still works (line 3) |
|---|---|---|
| A10 | No valid temperature reading | Fan-only (if G) |
| A11 | Built-in sensor fault | Control on a Bluetooth sensor if one is valid |
| A12 | Bluetooth sensor lost | Control on the built-in sensor |
| A20 | Calls stopped: low stored energy [later rev] | Heat and fan (Critical); nothing (Floor) |
| A21 | No power on the C wire [later rev] | Calls on stored energy, until it runs out |
| A30 | Update rolled back | Everything, previous version |
| A40 | Cooling held · condensation backstop | Heat, Off |
| A41 | Cooling held · humidity reading too old | Heat, Off |
| A50 | Restarted 3 times in 30 min | Per control state; safe mode follows if it repeats (E21) |
| A60 | Room is cold / frost protection heating | Shows the heat call word |
| A61 | Heat call not warming the room | Heat call continues |
| A70 | Can't confirm calls | Calls continue unconfirmed |
| A71 | No 24 V detected on the wires | — |
| E10 | Safety cut-off fault | Nothing: all outputs off |
| E11 | Interlock fault | Nothing: all outputs off |
| E12/E13/E14 | Heat / cooling / fan output fault | The other configured outputs (E14 also holds cooling on MI) |
| E15 | Safety self-test failed | Nothing: all outputs off |
| E20 | Installer settings invalid | Nothing: all outputs off |
| E21 | Safe mode | Nothing: all outputs off, **frost protection included** |
| E22 | C wire setting mismatch / commissioning failed | Nothing: all outputs off |

### 4.15 Slow systems (radiant, Sun Peaks)

- Status: `● Calling for heat · slow system`. Detail: `Radiant heat warms
  the room over several hours. A higher setting won't make it faster.`
- Effect line on adjust: `Will call for heat. Rooms warm slowly, over
  hours.` No time-to-target.
- Large jump (proposal: > 2 °C above room temperature in one adjustment):
  show the slow-system note once; no confirm.
- Turning heat off: `Heat demand off. Radiant floors keep giving off heat
  for a while.`
- If the controller ends demand early (later predictive stop, reserved
  reason in the control spec), the status line shows the actual call state
  with that reason (e.g. `○ Not calling · stopping early, floor still
  warm`), never `Calling` while the output is off.
- `A61 Heat call not warming the room` after the control spec's limit (6 h
  radiant, 45 min forced air): `The heat call has been on for 6 h and the
  room has not warmed. The plant may not be responding. Check the zone
  controller and heat source.`

### 4.16 Condensation backstop (radiant cooling)

At Sun Peaks the mixing valve keeps supply water above the dew point and is
the primary protection; the thermostat's backstop is a configurable
secondary. It **can** trip on humid days that the valve handles, and it
trips whenever its inputs are too old. Treat it as an alert so repeats are
noticed, but do not imply that something is broken.

```
┌──────────────────────────────────────────────┐
│ ⚠ Cooling held · condensation backstop  A40  │
│ Room 26.0°C, 64% RH. The thermostat stopped  │
│ calling for cooling to avoid condensation.   │
│ The mixing valve is the main protection;     │
│ this is a second check.                      │
│ Cooling demand resumes when the backstop     │
│ clears. Tell the owner if this repeats.      │
│ Since 15:20 · Sent · not confirmed by HA     │
│ [ Details ]                          [ OK ]  │
└──────────────────────────────────────────────┘
```

- Status line while active: `⏸ Cooling held · condensation backstop`.
- Stale/missing humidity or surface input with the backstop enabled:
  `⏸ Cooling held · humidity reading too old` plus A41. Neither A40 nor A41
  can be overridden from the screen or HA; heating is never affected.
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
| Reporting | Exactly one of, per control-spec `report`: `not_sent` → `Not reported`; `sent_to_broker` → `Sent · not confirmed by Home Assistant`; `ha_acknowledged` → `Reported to Home Assistant at 14:05`. "Reported" only with the HA acknowledgement. Cards may shorten "Home Assistant" to "HA". Never "owner notified" or "Stefan was told". |
| Actionable | Every alert states what the device did, what still works, and one concrete next step. |
| Wake | Active alerts allow approach-wake at night (§3.3). |
| Repeated restarts | `Restarted 3 times in 30 min` (alert A50) with the last reset reason. |

**Low room temperature / frost protection (A60).** Two triggers, one code:
the room is below the cold limit (installer-set, Q17), or the frost floor
(control-spec §2.6/§3.6; proposal 7 °C Sun Peaks, 5 °C Mercer Island) is
calling for heat while the mode is Off, Cool or Fan.

```
┌──────────────────────────────────────────────┐
│ ⚠ Room is cold: 6.5°C                   A60  │
│ Mode is Off. Frost protection is calling for │  ← actual call word and
│ heat until the room reaches 7.5°C.           │    why it is calling
│ The house may be losing heat faster than it  │
│ is being heated, or the heating plant isn't  │
│ responding. Check the heating system.        │
│ Since 02:40 · Reported to Home Assistant at  │
│ 02:41                                        │
│ [ Details ]                          [ OK ]  │
└──────────────────────────────────────────────┘
```

- Line 2 always gives the real call state and reason, one of:
  `Calling for heat.` (mode Heat) · `Mode is Off. Frost protection is
  calling for heat…` · `Heat call sent · can't confirm (A70).` · `Not calling
  for heat: safe mode (E21). All outputs are off.` · `Not calling for heat:
  no valid temperature (A10).` · `Not calling for heat: heat output fault
  (E12).` · `Not calling for heat: frost protection is turned off. [ Turn
  heat on ]`.
- In Cool mode frost protection first holds cooling (`⏸ Cooling held ·
  frost protection`), then calls for heat; Fan mode keeps the fan on.
- HA shows mode `off` with action `heating` and reason `frost`; the screen
  never shows `Heat` mode while frost protection runs.
- **Limit of the device, stated in Details and docs:** `This thermostat can
  only warn on its screen and through Home Assistant while it has power and a
  connection. Frost protection is a supplement; it does not run in safe
  mode, without a temperature reading, or without power. It is not
  independent freeze protection.` Independent freeze protection and remote
  alerting for an unoccupied cold site are outside this device (control-spec
  §5.7; owner: hw-lead).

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
   thermostat is calling for. `Calling for …` only when read-back confirms
   the switch closed with 24 V present; otherwise `… call sent · can't
   confirm`. Detail text says what it can't see.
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
24. **"Reported" means Home Assistant acknowledged.** Broker receipt is
    `Sent · not confirmed by Home Assistant`; no connection is `Not
    reported`.
25. **Off is honest about frost protection.** Off shows whether frost
    protection is armed or calling; safe mode says all outputs are off,
    frost included.
26. **The UI renders the shared state map; it derives nothing.** Words map
    one-to-one from control-spec signals (§8). A state without a word is a
    finding, not something the UI invents.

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
18. **Frost protection while Off:** on by default at both sites (proposal
    7 °C Sun Peaks, 5 °C / 41 °F Mercer Island)? May guests turn it off?
19. **Steal-mode cooling at Mercer Island [later rev]:** until you set the
    cooling energy limit, Cool shows `Cooling held · not set up for this
    power mode`. Acceptable as the shipped default?
20. **Home Assistant acknowledgement automation:** OK to install the repo's
    HA package? Without it, alerts never show `Reported`.

---

## 8. Mapping onto control-spec §2 (shared state map)

`control-spec.md` §2 (hw-firmware, `docs/gate1-control2` @ `095f957`) is the
single state map. The UI renders these signals and derives nothing (rule
26). Every value below has exactly one UI rendering; `—` means "nothing
shown" by design. A spec value missing here, or a word here without a spec
value, is a finding.

### 8.1 Top-level signals (§2.1)

| Signal | Value | UI |
|---|---|---|
| `profile` | `direct` | MI wording: "calling the furnace / heat pump / fan"; compressor timers shown (§4.11) |
| | `demand` | SP wording: "demand sent to the zone controller"; no compressor timers |
| `delivery` | `forced_air` | — |
| | `radiant` | `· slow system` suffix on heat/cool call words; §4.15 notes |
| `terminals` | W1 / Y1 / G present | Heat / Cool / Fan mode shown; absent → hidden everywhere incl. HA |
| | `c_attested` | Settings › Terminals `C wire: set by installer` |
| | `c_link` | Settings › Terminals `link fitted` / `link not fitted` (installer view only) |
| `mode` | `off` / `heat` / `cool` / `fan` | Mode chip `OFF` / `HEAT` / `COOL` / `FAN`; Off line per §8.6 |
| `control` | `normal` | — |
| | `safe_mode` | E21 card; Home `All outputs off · safe mode`; setpoint and mode controls disabled with reason |
| | `commissioning` | Full screen `Installer setup · all outputs off` |
| `frost` | `disabled` / `armed` / `active` | §8.6 |
| `source` | `fresh` | `Hall · now` / `Bedroom · 6 min` |
| | `stale` | Amber age `Bedroom · 32 min ⚠` |
| | `fallback` | `Using Hall — Bedroom not heard since 13:30` |
| | `none` | Measured `—` + A10 |
| `last_change` | `local` | — |
| | `ha` | `Set to 20° by Home Assistant at 14:05` (next wake) |
| | `frost` | `Heat call started by frost protection at 02:40` (detail) |
| | `installer` | `Changed by installer at 09:12` |
| `preview(mode', sp')` | result | Effect line (§4.2) and Mode reason line (§4.3); words per §8.2 in future tense (`Will call for heat`, `Cooling call can start in about 4 min`, `Cooling would be held · condensation backstop`) |

### 8.2 `call[ch]` (§2.2) with `hold[ch]`

| `call` | `hold` | UI status word |
|---|---|---|
| `NOT_CALLING` | none | `○ Not calling · at 20°` (or Off line if `mode = off`) |
| `WAITING` | timer, `remaining_s` | `◔ Waiting · cooling call in about 4 min` (+ reason detail, §4.11) |
| `HELD` | condition, reason (+ longest timer as secondary) | `⏸ <Channel> held · <reason word>` (§8.3); timer in detail only |
| `CALLING` | none | word per `out[ch]` (§8.4) |
| `ENDING` | timer, `remaining_s` | `◔ Ending · heat call ends in about 2 min` |
| `FAULTED` | — | `<Channel> unavailable · output fault` + E12/E13/E14 |

### 8.3 Hold reasons → words

| Reason | Word after `held ·` | Alert |
|---|---|---|
| `R_DP_RISK` | `condensation backstop` | A40 |
| `R_DP_INPUT` | `humidity reading too old` | A41 |
| `R_FROST` | `frost protection` (cooling only) | A60 |
| `R_G_NOT_CONFIRMED` | `fan call not confirmed` | E14 |
| `R_POLICY_UNSET` [later rev] | `not set up for this power mode` | — (installer hint) |
| `R_CHARGING` [later rev] | rendered as `◔ Cooling waiting · charging` (no countdown) | — |
| `R_PREDICTIVE_STOP` [reserved] | `○ Not calling · stopping early, floor still warm` | — |
| Timer reasons (`Y_MIN_OFF`, `W_MIN_OFF`, changeover, `BOOT_HOLD`, `D_MIN_OFF`) | Waiting detail: `Compressor rest`, `Furnace rest`, `Switching heat/cool`, `After restart`, `Minimum off time` | — |
| Timer reasons (`Y_MIN_RUN`, `W_MIN_RUN`, `D_MIN_ON`, fan overrun) | Ending detail: `Minimum run`, `Minimum on time`, `Fan overrun` | — |

`R_CHARGING` is a condition in the spec but rendered with the Waiting icon
and the word `waiting`, because to a user "charging" reads as temporary and
self-resolving. No countdown is shown since the spec gives no time (flag in
§8.7).

### 8.4 `out[ch]` (§2.3) when `call = CALLING` or after it ends

| `out` | UI |
|---|---|
| `on_confirmed` | `● Calling for heat / cooling / fan` (SP: `● Calling for heat · slow system`) |
| `on_unconfirmed` | `◌ Heat call sent · can't confirm`; A70 card after 10 min |
| `contradicted` | `<Channel> output fault` → E12/E13/E14 card (§4.14) |
| `off_confirmed` | — (call word comes from `call`) |
| `off_unknown` | All channels: `⚠ No 24 V detected` + A71 after 60 s; single channel: detail text only |
| `settling` | Previous word held (no flicker) |
| `not_configured` | Hidden |

### 8.5 `power` (§2.4) and `ota` (§2.5)

| `power` | UI |
|---|---|
| `dc_injected` | `Bench power` chip on Home and in Settings › Power; no energy tiers |
| `c_ok` [later rev] | Settings › Power `C wire: set by installer · voltage present` |
| `c_lost` [later rev] | A21 card (§3.6); minimal frame only; Wi-Fi/BLE icons off |
| `c_mismatch` [later rev] | E22 card; all outputs off |
| `steal_normal` [later rev] | — |
| `steal_reduced` [later rev] | Energy icon (§4.12) |
| `steal_critical` [later rev] | Minimal frame; A20 when cooling ends |
| `steal_floor` [later rev] | Dark; A20 after recovery |
| `uvlo` | Dark (no UI possible) |
| `restart` | Boot screen `Starting · calls wait for safety checks`; A20 if the restart followed a power stop |

| `ota` | UI (§4.13) |
|---|---|
| `idle` | `Up to date · <ver>` |
| `downloading(pct)` | `Downloading update <pct>%` |
| `ready_wait_idle` | `Update ready · installs when no call is active` |
| `ready_wait_energy` [later rev] | `Update ready · waiting for enough stored energy` |
| `restarting` | Full-screen `Installing update…` |
| `verifying` | `Checking update…` |
| `rolled_back(ver)` | A30 card `Restored version <ver>` |

### 8.6 Off, frost and safe mode (§2.6)

| State | Home / status line | Alert |
|---|---|---|
| `mode = off`, `frost = disabled` | `Off` | — |
| `mode = off`, `frost = armed` | `Off · frost protection 7°C` (device unit) | — |
| `mode = off`, `frost = active`, W1 `on_confirmed` | `● Off · calling for heat (frost protection)` | A60 |
| `mode = off`, `frost = active`, W1 `on_unconfirmed` | `◌ Off · heat call sent (frost protection) · can't confirm` | A60 (+A70 after 10 min) |
| `mode = cool` / `fan`, `frost = active` | Cooling `⏸ Cooling held · frost protection`; fan keeps its word; second line `● Calling for heat (frost protection)` | A60 |
| `control = safe_mode` (any mode, frost included) | `All outputs off · safe mode` | E21 |
| `power = steal_floor` / `uvlo` | Dark | A20 after recovery |

Safe mode stays all-off: no frost word is ever shown in safe mode.

### 8.7 `alerts[]` (§5.4) and `ha_link` (§7.2)

| Field | UI |
|---|---|
| `code`, `severity` | Title and code per §4.14 code list; severity sets amber (degraded/info) or red outline (channel/untrustworthy) |
| `started_at` / `cleared_at` | `Since 14:02` / `Resolved 16:40` |
| `acked` | Card collapsed to banner; condition not cleared |
| `report = not_sent` | `Not reported` |
| `report = sent_to_broker` | `Sent · not confirmed by Home Assistant` |
| `report = ha_acknowledged` + `reported_at` | `Reported to Home Assistant at 14:05` |

| `ha_link` | UI |
|---|---|
| `online` | — |
| `shed` | Network icon with `Wi-Fi off to save energy` (steal / C lost) |
| `lost` | Crossed network icon; §4.9 text |
| `reconnecting` | Network icon animated only on redraw (no continuous animation) |

HA: `hvac_action` comes from `call` = `CALLING`. The attributes
`call_confidence` (confirmed/unconfirmed) and `call_reason` (demand/frost)
must be shown on the HA card description so dashboards do not imply plant
telemetry.

### 8.8 UX concerns about control-spec §2 (for hw-firmware/hw-lead; not edited here)

1. **G unconfirmed blocks cooling.** A G output that is `on_unconfirmed`
   (no AC reference) also blocks Y1. The spec raises E14, but the user
   sees only `Cooling held · fan call not confirmed`. Proposed: confirm
   the reason code and that E14 is raised for `on_unconfirmed` as well as
   for `contradicted`, or give it a separate reason so the card can say
   "can't confirm" instead of "fault".
2. **A70 delay.** The status line shows `can't confirm` immediately, but
   the persistent alert arrives after 10 min. Fine for the screen; HA
   automations should not key on the status before A70.
3. **`R_CHARGING` has no time.** "Cooling waiting · charging" can't have a
   countdown; the spec could expose an energy fraction or a coarse ETA if
   it wants one shown.
4. **HA `off` + `heating`.** Some HA dashboards may render this as an
   error. Keep `call_reason: frost` mandatory and test with the default
   thermostat card.
5. **Frost setpoint units.** §2.6 shows "Off · frost protection 7°" with
   no unit; the UI shows it in the device unit. The spec value should be
   stored in °C and converted, with a 1 °F / 0.5 °C display step.
6. **"Reported" depends on the HA package.** Without the repo's HA
   acknowledgement automation, no alert ever shows `Reported`. That
   dependency should be in the HA install checklist (Q20).
7. **`settling` holds the previous word.** If settling never ends
   (stuck switch), the spec should bound `t_settle` so the UI doesn't hold
   a stale word indefinitely.
8. **Single-channel `off_unknown`.** §2.3 defines `off_unknown` per
   channel, but A71 reads as a system state. The UI shows `No 24 V
   detected` only when every configured channel is `off_unknown`; confirm
   this matches firmware's A71 trigger.
9. **Code numbering.** The spec says hw-ux may renumber; this document
   keeps the spec's numbers unchanged to avoid drift.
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
  `power` states and C-loss behaviour as in §3.6 (no fallback to stealing);
  per-channel read-back and AC reference (drives confirmed vs can't
  confirm); optional status LED.
- **hw-mechanical:** 2.8" vs 3.5" face, Nest-mark coverage, matte cover,
  recessed service button, sensor tab away from the backlight.
- **hw-firmware:** §8 is checked one-to-one against control-spec §2;
  please answer the §8.8 concerns (G-unconfirmed reason, `t_settle` bound,
  A71 trigger scope, `R_CHARGING` time). Fan hidden without G, no compressor
  timers in the demand profile, `call_confidence`/`call_reason` on HA.
