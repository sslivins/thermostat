# UX and industrial-design direction (draft v9)

Status: **proposal by hw-ux, Gate 1 round 9 (issue #1: control-spec v11
U55–U66, power-architecture v6, design review #3 F7/F8, lead ruling Q-K5
and the lead's ux9 brief).** This is design direction only. Nothing here has
been built, shown on a panel or tried by a person. Numbers marked *est.* are
estimates; hw-electronics and hw-mechanical replace them with datasheet
calculations and then bench measurements. Panel families are examples only:
**availability, pricing and exact specifications are unverified**.

Inputs read, all on `docs/gate1` at `898a4fd`:
- `control-spec.md` v11:
  - §1.4 the charge governor (backlight caps, including the 30 % four-coil cap with the cell ready);
  - §2.1 the state map; §2.3 `out` (`external`, `unknown`); §2.4 power (`RAIL_DROP`); §2.6 frost floor; §2.10 the frost backstop (`no_power`, `blocked{pct_invalid}`); **§2.11 the shared layers and wording rules**;
  - §5.3 blocking scope and the addressed service-menu clears; §5.4 the code table (E27, A60, A64, A68, A72);
  - §7.2–7.6: capabilities (`on_c_room`, `off_c_room`, `a60_limit_c`), entities, integration availability, ntfy;
  - §10: U55–U66, Q-K3–Q-K5.
- `power-architecture.md` v6.1 @ `8bc958f` (coil rail path (b), external-bridge row 21, TS_HI and the open-Y1 limit, `F_KICK_ARB`, §9.1 UX items) and `architecture.md` v4 (system summary; no contradictions found).
- Design review #3 (issue #1 comment 7601134927), F7 (offline is unknown, not unpowered; a dead device can't push) and F8 (one state enum; no "armed" / "outputs off" while blocked, unknown or calling).
- hw-lead ux9 brief, 2026-12-10: Q-K4 (E27 wording) is UX's; Q-K5 ruling: no RAIL_DROP alert, dips count toward A72; remove MQTT references.

### Changes from v8

- **F8, one live backstop line** (§4.1): every card, all-off line, Off line, notification and HA text renders `frost_backstop` live. `still armed` only for `armed`; `blocked: <reason>`, `cannot heat`, `held off`, `no power`, `disabled by jumper`, `unknown`, and HA `offline` each have their own words. No card hard-codes `still armed` (rule 32).
- **F8, calls stopped** (§4.0, rule 38): `All outputs off` is never used. Firmware stops read `Thermostat calls stopped`, followed by `Not confirmed off: …` for any terminal not confirmed off (`frost backstop calling`, `powered from outside`, `state unknown`). Status words come from `call` and `out` only; `req` and `perm` are diagnostics (§8).
- **F7, offline is unknown** (§4.18, §8.8, rule 39): HA offline text never says no power, armed, off or calling; last-known values carry their time; a dead or offline device can't send its own pushes.
- **E27** (U58, Q-K4): `<Terminal> powered from outside the thermostat` card, `out = external`, installer clear (§4.14, §8.4).
- **Relay drop in dips** (U56, Q-K5): dips longer than about 76 ms click the relays off and on with no screen reset; the word is held via `settling`; History entry; counted toward A72, with no alert of its own (§3.7, §8.5).
- **Fan blip** (U55): at most 0.3 s on changeover, not shown (§3.7).
- **Power v6.1** (lead, after the first push of v9): no `Y1 not connected` state (open Y1 found only by the equipment check's cooling step and the proposed `not cooling` alert, M15; §4.7, §4.15); new **E28 (proposed) `Relay driver fault`** for `F_KICK_ARB`, backstop `cannot heat` (§4.14); E27 on Y1 blocks the backstop (§4.14). Names are proposals until control11.1 (§8.9 items 4–6).
- **Service menu** (U57): one `[ Clear ]` per latch, refused while the cause is present, no "Clear all" (§4.14).
- **Caps** (U59): 30 % with four coils when the cell is ready, 25 % while charging. Legible at 30 % in a 2000-lux room with a ≤ 2 % cover and a ≥ 260 cd/m² panel; 25 % and 20 % stay marginal (§3.4a).
- **A68** is a warning, pushed per the ntfy level (U60). **A60** limit default 7 °C / 45 °F, 5–15 °C, admin or installer, a new row in Settings › Frost (U61; §4.7.2, §4.17; old Q16 closed).
- **Room-air thresholds** from `on_c_room` / `off_c_room`, null until TH3 (U62).
- **Backstop** never runs on the cell: `no_power` from `shutdown` on (U64); `blocked{pct_invalid}` `relay check not passed` (U65); A64 `implausible` above 7 °C for 2 min, `selftest` covers an injection left on (U66).
- §8 re-mapped to v11; §8.9 v8 items closed, three new spec-text items.

The full v0–v8 change history is in git (`git log -p docs/ux-direction.md`).
These durable decisions carry forward from it:

- Status words describe the **calls this thermostat sends**, never equipment running.
- There is one profile contract for Mercer Island (direct) and Sun Peaks (demand).
- Alerts persist and are actionable.
- "Reported" requires the HA acknowledgement.
- The hold-up is diagnostic only.
- The frost backstop is always accounted for, and never as a user control.
- §8 maps one-to-one onto the spec.

Nest is a usability reference only, not a design to copy.

**Authority:** `control-spec.md` §2 and §5.4 are the single state map and
alert table for firmware, UI and HA. This document defines **words and layout
only**. Where the two disagree, control-spec governs behaviour and this
document is corrected. UX concerns about the spec go in §8.9; they are not
edited into it.

**Power in v1:** 24 VAC from a real C conductor (`c_direct`). That is Sun
Peaks, and Mercer Island via a spare conductor (assumed; to be confirmed on
site). A small supercap **hold-up** covers only ride-through and an orderly
shutdown. There is no power stealing, no adapter and no store-powered call.
The first bench build runs from isolated DC injection (`power =
dc_injected`, shown as `Bench power`).

---

## 0. Equipment profiles and what the UI can know

### 0.1 Profile contract (UX view)

Facts are from `requirements.md` (Stefan, 2026-12-10) unless marked.

| | **Direct equipment** (Mercer Island) | **Demand signal** (Sun Peaks) |
|---|---|---|
| Wires | Rh, W1, Y1, G, plus **C on a spare conductor** [assumption, to confirm on site] | Rh, C, W1, Y1; **no G** [fact] |
| Power | **C direct** (`c_direct`) [req F7] | **C direct** (`c_direct`) [fact] |
| W1 | Call to the gas furnace [fact] | Heat **demand** to the zone controller [fact] |
| Y1 | Call toward the heat-pump condenser (cooling only) [fact] | Radiant cooling **demand** to the zone controller [fact] |
| G | Fan call; **fan-only one tap from Home** | Absent: **no fan anywhere** (screen, settings, HA) |
| Who protects the equipment | Thermostat: compressor min-off/min-run and furnace min-run [values provisional] | The zone controller and the ECO-0600 plant [fact]. The thermostat applies **no compressor timers** to zone demands. |
| Response speed | Forced air, minutes | Radiant, hours [fact]; shown with "slow system" wording (§4.15) |
| Condensation | Not applicable | A mixing valve upstream handles the dew point [fact]. The thermostat backstop is a configurable secondary (§4.16). |
| Freeze | Rarely freezes [fact] | 5 zones, 5 thermostats, no manual zone heat without one [fact]. The **hardware frost backstop** and the HA offline/cold alerts exist for this (§4.17, §4.18). |
| Outputs | Relays: an audible click per call is accepted [req F10] | Same |
| Units | °F [**assumption**, Q12] | °C [fact] |
| Users | Family | Family and guests |

**v2 note:** the furnace adapter (C from a 4-wire run) is deferred to v2
(requirements F7, control-spec §2.8). Its UX (commissioning check, adapter
words and alerts) will be redesigned with it. Earlier drafts are in git.

Open choices (not facts): exact timer values, auto mode, schedule, panel
model, wake sensor.

The UI is one design whose content follows the installer-configured
profile, terminals, power source and units. It is not two products.

### 0.2 What the thermostat can and cannot observe

| Known to the thermostat | Not known (no plant feedback) |
|---|---|
| Its own mode and setpoint | Whether the furnace, condenser, blower, pump or heat source is running |
| Whether it is **calling** on W1/Y1/G: what it commanded, plus relay read-back confirming that **its own** contact conducts with 24 VAC present (`on_confirmed`). `on_unconfirmed` exists only on the bench. | How long the plant takes to respond, whether a zone controller accepted the demand, whether a load draws current |
| Whether **W1 or G** is **not connected** (open load), or a contact is **shorted** or **welded** (pre-close test, idle weld detectors, read-back) | An open **Y1** wire: Y1 has no test path at idle, and during a cooling call an open wire beyond the terminal reads as conducting (power v6.1). Only the equipment check's cooling step (§4.7.1) or the `not cooling the room` alert (§4.15) finds it. Swapped W/Y conductors at the furnace, or a G wire that isn't the blower. Only the optional observation check (§4.7.1) covers these. A W1 wire that opens **during** a call is seen only when the call ends. |
| Whether its **hardware frost backstop** is armed, calling, testing, blocked (and why), disabled by the installer jumper, unpowered or faulted (status bits), and whether it called while firmware wasn't running (latched flag, with a time window) | The **room-air** temperature at which the backstop acts, until bench TH3 has trimmed that board revision (`room_air_known`). Its two sensors' readings exist as diagnostics only; they read warm inside the enclosure. |
| Whether 24 V is present and adequate (`ac`: ok / low / absent) | Transformer load from other equipment |
| Remaining time on **its own** timers (min-off, min-run, changeover, restart lockout) | Delays inside the furnace, condenser, zone controller or plant |
| Its sensor readings and their age | Whether every surface is safe from condensation (a humidity reading alone cannot show that) |
| Its power source as set by the installer, and which terminals are wired (PRESENT readback) | Whether an alert sent to HA or pushed by ntfy reached a person |
| Wall-clock time **only after network time sync** (no RTC) | The time of day before sync, after a restart |

UI rule: **show only what is in the left column, and say so when it
matters.** Status words describe the call. Detail screens state the limit
(e.g. `The thermostat can't see whether the furnace is running`).

### 0.3 Consistency with architecture v4

Checked against `architecture.md` v4 (`docs/gate1` @ `8bc958f`, including the v6.1 open-Y1 note). No
contradiction remains:

| Architecture v4 | This document |
|---|---|
| No adapter in v1; v1 needs a real C conductor | Adapter screens, words and alerts removed; one v2 note (§0.1); `c_adapter` has no rendering (§8.1) |
| Relays; a click per call is accepted | Rule: the click is expected and the UI adds no sound of its own (§3.1, §5) |
| ESP32-S3 with a square 480×480 **QSPI panel with frame memory**; P4 + C6 the alternative | §2.2 lists that baseline first; the RGB-parallel panel is no longer the reference |
| ≤ 4.5 VA, about 3.5 VA normal; backlight capped with all coils held (control-spec v11: 30 % with the cell ready, 25 % while charging) | §3.4 and §3.4a |
| Backstop on below 3.0 °C, off above 5.0 °C (± 0.7 K at the sensor); room-air thresholds after TH3 | `about 3°C` / `about 5°C` **at its sensor** (§4.7.2) |
| Backstop blocked by a W1 short or weld, a master fault, its own faults, power-loss hold, or the `BS_DISABLE` jumper; an open W1 or K_C coil defeats it | Backstop lines per code (§4.14) and per state (§8.6a). The spec's longer list (E11, E17, Y1 `short`/`welded`) is followed. |
| Frost 5 °C default, 5–12 °C (41–53 °F), admin or installer | §4.7.2 |
| HA custom integration over WebSocket; 2 clients; offline (15 min) and cold (7 °C) alerts; ntfy | §4.8, §4.8.1, §4.18 |
| Roles user, household admin, installer; lockout and recovery-button PIN reset; no "owner" | §4.7, §5 |
| OTA restart only when no channel or backstop is calling | §4.13 (stricter: also waits for held or waiting demand) |
| Recovery button on a non-strapping GPIO with no path to relays or backstop | §5: PIN reset only |

---

## 1. Users and context

| Aspect | Assumption / requirement | Design consequence |
|---|---|---|
| Mounting | Wall, hallway, replacing the Nest at its current location (Mercer Island); existing thermostat locations at Sun Peaks | The enclosure must cover the old Nest footprint and marks (size **unconfirmed**, Q3). Mount height inherited, typically ~1.3–1.5 m (**unconfirmed**). |
| Viewing distance | **Glance:** 1–3 m while walking past. **Interact:** 0.3–0.5 m, standing in front | Two type tiers: one glance value readable at 2 m, everything else at arm's length |
| Viewing angle | From above (tall adults), from below (children, seated), and from the side along a hallway | Wide-angle panel (IPS or OLED); no TN |
| Lighting | Dark at night; mixed daylight and artificial light by day; possible window glare | Ambient-driven brightness, a low night cap, a dark theme; matte/anti-glare cover preferred |
| Users and roles | **User**: family, children and **guests at Sun Peaks** (unfamiliar, metric, may not read English fluently). **Admin**: the household admin (Stefan or a delegate; admin PIN, HA admin users). **Installer**: wiring and commissioning (installer PIN). | Every control has a word **and** an icon; no hidden gestures for user tasks. Frost settings need admin or installer; wiring needs installer (§4.7). |
| Frequency | A few interactions per day; fan-only often at Mercer Island; usually nobody is looking | Optimise for: check the temperature, change the setpoint, toggle the fan (where fitted), notice an alert |
| Accessibility | Older relatives and guests, low vision, colour-vision deficiency, gloves or cold hands at a ski lodge | Large targets, high contrast, colour never the only cue, no time-pressured input, no gesture-only actions |
| Connectivity | Home Assistant optional; the device is fully usable standalone | No daily task needs a phone or HA; setup may offer a phone path |

### Legibility targets (derived; to verify on a prototype)

20/20 acuity resolves about 5 arcmin, which is about 1.45 mm of letter height
per metre. For comfortable reading with reduced vision, use about 3–4× that.

| Tier | Viewing distance | Minimum cap height | Used for |
|---|---|---|---|
| Glance | 2 m | **≥ 12 mm** | The one primary value on Home |
| Primary | 0.5 m | **≥ 6 mm** | Setpoint, mode name, call-state word, alert title |
| Secondary | 0.5 m | **≥ 2.5 mm** | Labels, source name, countdowns |
| Floor | 0.4 m | **≥ 2.0 mm** | Nothing smaller anywhere, including settings |

Touch targets: **≥ 9 mm** square everywhere and **≥ 12 mm** for setpoint
+/− and the fan shortcut, with **≥ 2 mm** between adjacent targets.

---

## 2. Form factor

### 2.1 Decision (Stefan, 2026-12-10)

**Square capacitive touch panel, about 3.5–4" diagonal, 480×480 class,
touch only (no ring, no dial).** The same panel is used for both profiles.
v6 recommended a rectangular 2.8–3.5" panel; that recommendation is
withdrawn.

| Diagonal | Active area (approx.) | Pixel pitch | 9 mm target | 12 mm target | 12 mm glance cap | 2.0 mm floor cap |
|---|---|---|---|---|---|---|
| 3.5" | ≈ 63 × 63 mm | ≈ 0.13 mm | ≈ 69 px | ≈ 92 px | ≈ 92 px | ≈ 15 px |
| 4.0" | ≈ 72 × 72 mm | ≈ 0.15 mm | ≈ 60 px | ≈ 80 px | ≈ 80 px | ≈ 13 px |

*est.*, from the diagonal alone. The real active area and bezel come from
the chosen panel's datasheet.

What square means for the layout:

- **A vertical stack** (§4): measured value at the top, the requested setpoint
  in the middle, and the call status band at the bottom. The three things of
  §4.0 sit in three separate bands.
- **The width for words** is about 63–72 mm. At the 2.5 mm secondary size
  that is about 30–36 characters per line. Status words (§4.0) are written to
  fit 30 characters; longer text goes to a second line or to Details.
- **Targets:** a 4" panel fits a 4×4 grid of 12 mm targets with gaps, or a
  row of four mode buttons at ≥ 15 mm each. A 3.5" panel fits the same with
  less margin.
- **Corner radius:** a square cover with rounded corners. Keep targets ≥ 3 mm
  inside any corner radius or bezel overlap.

### 2.2 Panel families (examples; **availability unverified**)

| Family | Interface | Notes for hw-electronics |
|---|---|---|
| **Baseline (architecture v4):** square 480×480, 3.5–4" IPS with a **QSPI controller that has on-panel frame memory** and an integrated capacitive touch controller (search needed) | QSPI, few pins | The MCU renders once and idles; the panel refreshes itself. Whether a 3.5–4" part with integrated touch exists at hobby quantities is **unverified**. |
| ST7701S 480×480, 4" IPS with GT911 or similar (several ESP32-S3 development boards use it) | RGB parallel, about 16–18 data pins plus SPI init; frame buffer in PSRAM | **Doesn't fit the S3 GPIO budget** with the relays, read-back and backstop status lines (architecture v4). Listed only as a reference for look and size. |
| Same RGB panel on an **ESP32-P4 + C6** (as in the Arctic controller) | MIPI-DSI or RGB | The architecture's fallback if no suitable QSPI panel exists. UX impact: none beyond heat at the sensor (§3.4). |
| Square AMOLED | QSPI | True black at night and heat that scales with lit pixels, but burn-in and few square sizes. Evaluate only if night digits are wanted (Q11). |

The panel choice is hw-electronics' (GPIO budget, PSRAM, EMI near the relays,
heat). UX needs a wide viewing angle (IPS or OLED), smooth backlight dimming
to a very low level (night cap, dim always-on), and **enough luminance and a
low-reflectance cover to stay legible under the backlight caps** (§3.4a: full
white ≥ 300 cd/m², cover reflectance ≤ 2 %).

### 2.3 Enclosure (for hw-mechanical)

- Face roughly **85–100 mm square** *est.* (panel plus bezel). It must cover
  the old Nest marks (Q3).
- The built-in sensor sits away from the backlight and processor, behind a
  vent, low on the enclosure (hot air rises).
- A recessed **recovery button** (§5) and the **`BS_DISABLE` jumper**, both
  reachable only with the body off the wall plate (installer). Neither is a
  user control.
- Not a Nest look-alike: square, flat face, no ring.

Bench questions for hw-electronics: backlight current, and **enclosure
temperature rise at the built-in sensor** at the brightness levels in §3.5
(bench TH2 / HD-9). With C direct, heat is the limit, not power.

---

## 3. Wake model and power-aware behaviour

### 3.1 Principles

1. **Control first, screen second.** The control loop, output safety,
   protection timers and the hardware frost backstop never wait for the
   UI. The screen never delays or refuses a call.
2. **Dark when nobody is there, by default.** Energy doesn't force this.
   Two other things do: a lit screen heats the built-in temperature sensor
   (§3.4), and a glowing hallway panel at night is unwelcome. An always-on
   glance is a setting (§3.5).
3. **Static when lit.** No continuous animation. Redraw only on change, with
   countdowns at most every 10 s. Less redrawing means less heat at the
   sensor and a calmer display.
4. **The first touch on a dark screen only wakes it.** It never changes a
   setting.
5. **Alerts are always shown.** An active alert appears on every wake
   (§4.17).
6. **Relay clicks are expected.** A click means the thermostat switched a
   call. The UI never plays a sound of its own to imitate or hide it.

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
| DARK | Nothing (backlight off, panel asleep) | 0 | Approach → GLANCE (unless suppressed); touch → ACTIVE |
| GLANCE | Home, with any active alert banner | Ambient-scaled, capped at night | No motion for `T_glance` → DARK; touch → ACTIVE |
| ACTIVE | Any screen | Ambient-scaled | `T_active` since the last touch → Home → DARK |

Timeouts: `T_glance` 20 s and `T_active` 60 s. Settings, pairing and
commissioning screens stay on until the user leaves them or the PIN session
ends (§4.7). All values are proposals for prototype tuning. With the
always-on glance enabled (§3.5), DARK is replaced by a dim GLANCE.

### 3.3 Wake sources

- **Approach** at 1–2 m needs a far-field sensor (PIR class). A short-range
  IR proximity sensor (~10–20 cm) wakes only when a hand is near. **UX
  recommendation: far-field.** Walk-by mitigations, for comfort and heat:
  - GLANCE ends after `T_glance`;
  - at most one approach-GLANCE per 60 s (continued motion extends it up
    to 20 s);
  - no approach wake at night.

  Sensor choice and placement belong to hw-electronics and hw-mechanical.
- **Touch** anywhere on the screen, always.
- **Alert wake:** with an active alert, the next detected approach wakes to
  GLANCE, even at night (at the night brightness cap). The screen never
  wakes by itself in an empty room.

### 3.4 Screen heat

The input budget (≤ 4.5 VA worst case, about 3.5 VA in normal use;
power-architecture §2.2, control-spec §1.4) covers the panel and backlight
with the radio on, **under the backlight caps of §3.4a**. Beyond those caps
the remaining limit is **heat**: backlight and processor heat reach the
built-in sensor (bench TH2 / HD-9).

UX rules, until bench data replaces them:

- Brightness has three levels: **night cap**, **dim glance** and **active**
  (ambient-scaled). hw-electronics measures the steady-state sensor offset at
  each level. The always-on glance (§3.5) is offered only at a level whose
  offset is within the sensor accuracy budget, or is compensated.
- The room temperature shown must not drift while someone uses the screen.
  Any compensation is firmware's job.
- No UI feature may rely on the screen being lit for control or safety. The
  hardware frost backstop has its own sensor and doesn't depend on the
  screen or the MCU.

### 3.4a Backlight caps and legibility

The firmware charge governor (control-spec §1.4) caps the backlight by the
number of relay coils held. It is a power-budget rule, not a safety
function, and it never touches a call.

| Coils held | Typical state | Cap | What the UI does |
|---|---|---|---|
| 0 | idle | none | Normal brightness levels (§3.4) |
| 2–3 | heat, fan only, backstop, heat + fan, cool | **≤ 50 %** | ACTIVE is limited to 50 %. Usually not noticeable indoors. |
| 4 | cool + fan, hold-up cell `ready` | **≤ 30 %** | ACTIVE brightness is not available. The high-contrast rendering below is used. |
| 4 | cool + fan, cell still charging (up to about 25 min after power-up or an outage) | **≤ 25 %** | As for 30 %. |
| any, at AC_FAIL (power manager, not the governor) | `ride_through`, then all of `brownout` | **≤ 20 %** | As for 25 %. In `shutdown` the backlight is off. |

**The cap overrides the UI, and the UI shows it.** The brightness control
never silently ignores input:

```
┌────────────────────────────────────────┐
│ Brightness                             │
│ ━━━━━━━━━━━━━━━━━━━━━━━━━━━●┊          │  ← ┊ marks the cap
│ Limited to 30 % while calling for      │
│ cooling and fan (power limit).         │
│ Back to normal when the call ends.     │
└────────────────────────────────────────┘
```

- Cap text by cause:
  - `Limited to 50 % while calling (power limit).`
  - `Limited to 30 % while calling for cooling and fan (power limit).`
  - `Limited to 25 % while calling for cooling and fan, just after a
    power-up (power limit).`
  - `Limited to 20 % · 24 V low.`
  The cell's state is never named (`holdup` is diagnostic only, rule 22):
  the 25 % text says "just after a power-up", which is when it happens.
- The slider may be dragged past the mark. The stored preference is kept and
  applied when the cap lifts; the lit level stops at the mark.
- Home shows no indicator for the cap: dim is not a fault.
- If an installer disables the governor (bench P1), Settings › Power ›
  Diagnostics shows the persisted warning `Brightness power limit off
  (installer test)`. A user never sees that setting.

**Is Home legible at 30 % and 25 % in a bright room? Not assured.** The panel is not
chosen, so these are *est.* figures from a reflected-light model. Full white
is assumed to be 250–400 cd/m² (typical IPS module), IPS black is 1/1000 of
white, and the reflected luminance is `L_r = R × E / π`, where R is the cover
reflectance (2 % with AR or optical bonding; about 4 % for a plain glass or
acrylic front) and E the illuminance on the face.

| Ambient E | Cover R | White at 25 % (full 250 → 400) | Contrast | Verdict |
|---|---|---|---|---|
| 100 lux (dim hallway, evening) | 2–4 % | 62 → 100 cd/m² | 48–137 : 1 | Legible |
| 500 lux (bright interior) | 2 % | 62 → 100 | 20–31 : 1 | Legible |
| 500 lux | 4 % | 62 → 100 | 11–16 : 1 | Legible |
| **2000 lux** (sun-lit hallway, summer: when cool + fan runs) | 2 % | 62 → 100 | **5.9–8.8 : 1** | Marginal: glance digits OK, secondary text weak |
| **2000 lux** | 4 % | 62 → 100 | **3.4–4.9 : 1** | **Fails** the 7 : 1 target for primary text; digits only just readable |
| 2000 lux, **20 % cap** (A73 card) | 2 % / 4 % | 50 → 80 | 4.9–7.2 / 3.0–4.1 : 1 | Marginal / fails |
| **2000 lux, 30 % cap** (cool + fan, cell ready: the usual summer case) | 2 % | 75 → 120 | **6.9–10.4 : 1** | Meets 7 : 1 with a panel ≥ 260 cd/m² full white |
| 2000 lux, 30 % cap | 4 % | 75 → 120 | 3.9–5.7 : 1 | Fails 7 : 1; digits readable |

The need, at 2000 lux, with 7 : 1 for primary text: white ≥ 77 cd/m² at the
cap with R = 2 % (full white ≥ 260 cd/m² at 30 %, ≥ 310 cd/m² at 25 %), or
≥ 154 cd/m² with R = 4 % (full white ≥ 515 / 615 cd/m²). For 4.5 : 1
(secondary text): ≥ 45 / 90 cd/m².

So, under the caps:

- **Normal room light (≤ 500 lux): legible** with either cover.
- **Bright, sun-lit room (≈ 2000 lux), 30 % (the usual cool + fan case):
  legible with an AR cover (≤ 2 %) and a panel ≥ 260 cd/m²; fails 7 : 1
  with a plain cover.** The case is real: cool + fan runs on bright summer
  days.
- **25 % (first ~25 min after a power-up) and 20 % (24 V low):** marginal
  even with an AR cover. Accepted as short, rare states; the high-contrast
  rendering below applies.

UX mitigations (in this document, rule 35):

- Under any cap, render **high-contrast**: near-white on black, no
  essential text in mid-grey, the status band and alert titles at full
  white, the secondary line promoted to primary weight. Glance digits
  (≥ 12 mm) stay readable at about 3–4 : 1.
- Alert cards under a cap use the same rendering. No alert relies on colour
  alone (rule 8).

Asks (handoffs):

- **hw-electronics:** panel full white **≥ 300 cd/m²**, preferably ≥ 400; a
  cover with **reflectance ≤ 2 %** (AR coating or optical bonding); an
  ambient light sensor (already planned for wake).
- The 30 % cap with the cell ready (v8 ask) is adopted in control-spec v11
  (U59); no further firmware ask.
- **Bench (§9):** read Home and an alert card at 30 %, 25 % and 20 % with
  ≥ 2000 lux on the face, by a person at 1.5 m, before the panel and cover
  are frozen.

### 3.5 Night and always-on

- **Night** (ambient light below a threshold):
  - approach wake is suppressed, except for alerts;
  - touch wakes the screen at the night brightness cap;
  - the dark theme is used.

  The thermostat never lights a dark room by itself, except to show an
  active alert to someone who approached.
- **Always-on glance**, within the heat limit of §3.4, is an admin setting
  (`Display › Always on`) with three choices:
  - **Off** (default until bench TH2);
  - **Daytime**: dim Home by day, normal night behaviour;
  - **Always**: dim by day, night-cap digits only at night.

  It shows the same Home as GLANCE. Approach or touch raises it to normal
  brightness.
- An IPS backlight can't show true black at night. If Stefan wants night
  digits, a square AMOLED (§2.2) is the panel option to evaluate.

### 3.6 Power modes

Aligned with control-spec §2.4 (power) and §2.5 (OTA). The power state comes
from the power manager. The UI shows it; it does not decide it.

| Behaviour | Bench (`dc_injected`, first build) | C direct (`c_direct`; both sites) |
|---|---|---|
| Display | §3.2–3.5 | §3.2–3.5 |
| Settings › Power | `Bench power`. A small chip on Home as well, so a bench unit is never mistaken for an installed one. | `Powered by C wire` · `24 V OK` / `24 V low` |
| Fan and cooling | As configured | As configured (Sun Peaks: demand profile, no fan) |
| OTA download | Any time, except in `ride_through`, `brownout`, `shutdown`, safe mode or with an installer-reset fault | Same |
| OTA restart | Only when nothing is waiting (§4.13) | Same |

**The power source is installer-set** (`c_direct` or `dc_injected`). v1
has no power-path strap. Voltage on C only corroborates the setting; the UI
never says `C wire detected`. E23 is only a mismatch between the wired
terminals (PRESENT readback) and the output configuration (§4.14). It is not
a power state.

**24 V low** (`ac = low`):

- Entered when R–C measures below 18.7 VAC for two full ticks; back to OK
  only above 19.2 VAC.
- Calls already running continue. New calls are held (`R_LOW_AC`; Home
  `⏸ Heating held · 24 V low`). This is a condition, so there is no
  countdown.
- After 60 s, A73 kind `low` is raised (§4.14).
- Home shows no volts. Settings › Power › Diagnostics may show the measured
  value.
- The 0.5 V gap means a supply sitting near 18.7–19.2 VAC stays `24 V low`
  rather than flickering.

### 3.7 Power dips, brown-out, power loss and the hold-up

The hold-up (a supercap) does one job: ride through short dips, and turn
everything off in order when power is lost. It never runs a call, never
delays a call and is not a power source for the UI. **The hardware frost
backstop needs 24 VAC too, and never runs on the hold-up cell.** In
`brownout` it is held off (`blocked{pf_hold}`) until 24 V has been back
≥ 1 s at ≥ 19.2 VAC; from `shutdown` on it reads `no_power`, never `armed`.

| `power` | What happens | Screen |
|---|---|---|
| `ride_through` (dip < 1.0 s) | Cooling stops at once (in hardware). Heat, fan and a backstop call continue **for short dips**. A dip longer than about 76 ms (at full load) drops the relay supply: the heat, fan and backstop relays **click off and back on** by themselves when 24 V returns (`RAIL_DROP`). The device doesn't restart. If cooling is still wanted, it waits its compressor rest, restarted from the dip. | No screen reset and no flash of a fault. The backlight is capped at 20 % during the dip (§3.4a). The call word is held through the re-sequence (`out = settling`). Afterwards Home shows the honest wait: `◔ Waiting · cooling call in about 5 min` (detail `Compressor rest · restarted after a power dip`). A `power dip` entry goes into History (`relays restarted` when they dropped); it is not an alert of its own. Dips count toward A72 (below). |
| `ac_gap` event, source `gap` / `pf` / `trip` | A 24 V interruption long enough for the equipment to drop out. Cooling stops at once and its compressor rest **restarts from the gap**. A `gap` event doesn't stop heat or fan. | Same as a dip: `◔ Waiting · cooling call in about 5 min`, detail `Compressor rest · restarted after a 24 V interruption`. History entry `24 V interruption (<source>)`. No alert, except A72 for `trip`, or after **more than 3 short dips in 24 h** (dips that dropped the relays count the same; there is no separate alert for them); `pf` follows A21/E25 (§4.14). |
| `brownout` (24 V absent ≥ 1.0 s, device still up) | Every call stops in order (cooling, heat, fan) as a protective stop. The device stays on and refuses calls until 24 V has been back ≥ 1 s at ≥ 19.2 VAC. The backstop is held off (`blocked{pf_hold}`) until then too; after that it is released even if an installer fault still holds normal calls. | Screen works normally, backlight ≤ 20 %. Each channel with demand shows `⏸ <Channel> held · 24 V low` (no countdown), with the A73 `brownout` card (below). When 24 V returns: `◔ Waiting · … after restart` as at boot, without a reboot. |
| `shutdown` (no power ≥ 1.0 s, running on the hold-up) | Firmware stops its calls in order (cooling, heat, fan) and state saved. The backstop can't call (`no_power`): it never runs on the cell. A21 is sent once **only if a Home Assistant session is already open**. Then off. | Backlight off at once. Nothing is shown. |
| `dark` | Off in hardware (the rail collapsed). | Nothing. |
| Power returns | Normal start: start-up wait and the full lockout (§4.11). A21 is shown on the first wake. If it was not sent at shutdown, it is sent now. | §4.11, then Home with the A21 card. |

A73 `brownout` card:

```
┌────────────────────────────────────────┐
│ ⚠ 24 V too low · all calls stopped A73 │
│ The 24 V supply dropped too low, so    │
│ the thermostat stopped every call.     │
│ The frost backstop is held off too     │
│ until 24 V has been back for a second. │
│ Calls restart by themselves when 24 V  │
│ is back.                               │
│ Since 14:02 · Not reported             │
│ Check the furnace transformer and its  │
│ fuse.                                  │
│ [ Details ]                    [ OK ]  │
└────────────────────────────────────────┘
```

A21 card:

```
┌────────────────────────────────────────┐
│ ⚠ Power was lost                   A21 │
│ The thermostat lost 24 V power and     │
│ turned every call off. Power is back;  │
│ calls restart after the start-up wait. │
│ Off for up to 12 min                   │
│ This thermostat couldn't call for heat │
│ while the power was off, and neither   │
│ could its frost backstop.              │
│ Check the 24 V transformer if this     │
│ repeats.                               │
│ Sent · not confirmed by Home Assistant │
│ [ Details ]                    [ OK ]  │
└────────────────────────────────────────┘
```

- **Outage length** (`outage`, control-spec §2.9):
  - `unknown`: `Off for an unknown time`, plus `· clock not set yet` while
    `time = unknown`.
  - `bounded`: on the first sync of that boot the same card updates in place
    to `Off for up to N min` (`outage_max_s`). It is an upper bound and is
    worded as one. The UI never shows an exact length or a start time it
    doesn't know.
  - If the boot never syncs, the card keeps `Off for an unknown time` (A31
    is also shown after 10 min).
- **Several power cuts before the clock syncs** (`outage = combined`,
  `combined_into`, `combined_count`). Firmware puts one bound for all of
  them on the latest A21, and the earlier A21s point to it. The UI shows
  **one** card for the group:

```
┌────────────────────────────────────────┐
│ ⚠ Power was lost 3 times           A21 │
│ The thermostat lost 24 V power and     │
│ turned every call off each time. Power │
│ is back; calls restart after the       │
│ start-up wait.                         │
│ Off for up to 47 min in total, all     │
│ three cuts together. The time of each  │
│ is unknown.                            │
│ Check the 24 V transformer and wiring. │
│ [ Details ]                    [ OK ]  │
└────────────────────────────────────────┘
```

  - The count is `combined_count` on the latest A21. Before sync the card
    reads `Power was lost 3 times · times unknown`.
  - Details lists each cut by restart (`Restart 1, 2, 3`), with `included in
    the total` for the earlier ones.
  - `[ OK ]` on the group card acknowledges the latest A21, and through the
    spec's group acknowledge, every A21 combined into it. On the device an
    earlier A21 is never shown on its own, so it can't be acknowledged alone
    here. HA can do that (control-spec §2.9).
  - With no anchor (the clock has never synced since install) the length
    stays unknown permanently. Details says `The thermostat has never had
    the time, so it can't bound how long power was off.`
- At Sun Peaks, losing C most likely means the transformer is down, so the
  zone controller is probably unpowered too. The card's Details say that.
- **C loss is never a mode change.** There is no fallback power source and no
  "running on stored energy" state.
- **A power cut during an update:** a download restarts from the beginning.
  A power cut while the new version is being checked rolls it back (A30,
  §4.13).

**The hold-up is diagnostic only.** Its state (`holdup`: charging, ready,
hot, degraded, disabled) appears in **Settings › Power › Diagnostics** and as
an HA diagnostic entity. It never appears on Home, never as a status word and
never as a wait reason. Only its service faults are alerts:

- **A23** `Power backup needs service`. Line 2 names one of three causes:
  - `Charging has taken over 30 min.` Only time in which charging was
    allowed counts. Normal charging never raises it.
  - `Backup too hot or its temperature sensor failed · charging stopped.`
    (`holdup = hot`; charging resumes by itself once it cools.)
  - `Backup capacity is low.` (Calibrated units only.)

  Calls continue in every case. It clears by itself when the cause clears.
- **A24** `Power backup disabled`: cell overvoltage. Calls continue.
- **A25** `Charge-inhibit fault` (warning, acknowledge). The hardware circuit
  that pauses charging during cool + fan disagrees with what firmware
  expects. Calls continue. Line 2 by kind:
  - `stuck_inhibit`: `Charging is blocked.` The risk line below applies,
    and A23 usually follows.
  - `stuck_allow`: `Charging isn't paused when it should be. Only the power
    margin is affected.` No risk line.

  Line 3: `Contact the installer and quote A25.` The condition clears by itself
  when the circuit agrees for 2 s; the card stays until acknowledged.

A23, A24 and A25 `stuck_inhibit` cards state the risk in plain words: `If
power is cut, the thermostat may not report it until power returns.`
(§4.14).

**Fan blip on changeover** (direct profile, G fitted). When the thermostat
switches between a heat call and a cooling call, the fan relay may drop for
up to 0.3 s and pick up again; you may hear two clicks. It is not a fault:
no word, no alert, no History entry. The fan word doesn't change (`out =
settling` holds it).

---

## 4. Screen inventory and states

All wireframes show the **square 480×480 panel**: 40 characters × about 18
rows. They show layout only, not scale. `[ ]` marks a touch target: ≥ 9 mm,
and ≥ 12 mm for `[+]`, `[−]` and the fan shortcut (≥ 92 px on a 3.5"
panel, ≥ 80 px on a 4" panel). Text to the right of a box (`←`) is an
annotation.

### 4.0 Three things that are never confused

The square screen gives each of these its own horizontal band, top to bottom:

| Concept | Visual rule | Example |
|---|---|---|
| **Measured** room temperature | Top band. The largest number, unboxed, labelled with its source. | `21.5°` / `Inside · Hall` |
| **Requested** setpoint | Middle band. Inside a bordered control, introduced by a verb. | `Heat to 20.0°`, `Cool to 24°` |
| **Call** this thermostat is sending | Bottom band. Icon plus fixed words. | `● Calling for heat`, `○ Not calling`, `◔ Waiting · cooling call in about 4 min` |

There is **no "equipment state"** on the thermostat, because the equipment
is not observed (§0.2). The hardware frost backstop is a separate caller
with its own line (below). It is never merged into the thermostat's own
heat word.

**Status vocabulary.** The words are fixed and generic, so they map onto
the control spec (§8). Each word must fit in 30 characters; detail goes
on a second line or behind a tap.

| Word on screen | Meaning (evidence; control-spec `call` / `out`) | Example |
|---|---|---|
| **Calling for heat / cooling / fan** | `CALLING` **and** `out = on_confirmed`: this thermostat's own relay contact conducts with 24 VAC present (read-back). That does not prove the equipment runs. | `● Calling for heat`, `● Calling for cooling`, `● Calling for fan` |
| **… call sent · can't confirm** | **Bench only** (`power = dc_injected`): `CALLING` and `out = on_unconfirmed` (no 24 V reference). Hollow icon. A70 after 10 min. Never shown on an installed unit. | `◌ Heat call sent · can't confirm` |
| **Not calling** | `NOT_CALLING`, with the mode on | `○ Not calling · at 20°` |
| **Waiting** | `WAITING`: a call is needed but held only by **this thermostat's** timer. The remaining time is exact. | `◔ Waiting · cooling call in about 4 min` |
| **Ending** | `ENDING`: no longer needed, but held on by minimum run, demand minimum-on or fan overrun. The time is exact. | `◔ Ending · heat call ends in about 2 min` |
| **Held** | `HELD`: a call is needed but blocked by a condition with no fixed end. The reason is always shown (§8.3). | `⏸ Cooling held · condensation backstop`, `⏸ Heating held · 24 V low`, `⏸ Cooling held · frost backstop calling` |
| **Off** | `mode = off` (frost wording in §4.1) | `Off · frost protection 5°C` |
| **Unavailable** | `FAULTED` (channel fault), or the mode is not installed | `Cooling unavailable · output fault` |
| **… not connected** | `out = open`: the pre-close test sees the terminal unloaded (E12 or E14 kind `open`; **W1 and G only**, an open Y1 can't be seen) | `Heating unavailable · W1 not connected` |
| **Output fault** | `out = faulted`: short, welded, no response or read-back fault (E12–E14, E16) | §4.14 |
| **… state unknown** | `out = unknown`: the status chain can't be trusted (E16). Every channel and the backstop read unknown together; an earlier `Calling`, `off` or `armed` is withdrawn, never held over. | `? Heat output state unknown` |
| **… powered from outside** | `out = external`: the terminal reads energised at idle with the thermostat's master relay open (E27). The thermostat can't switch it off. | `⚠ Y1 powered from outside` |
| **No 24 V detected** | **Bench only** in practice: `out = off_no_ac` on every channel (no AC seen while the logic rail is up). A71 after 60 s. On an installed unit, losing 24 V is `brownout` or a power loss (§3.7). | `⚠ No 24 V detected` |
| **Setup in progress** | `control = commissioning`: installer settings are open, or a configuration change hasn't been finished. Firmware makes no call except an observation step. | `⚙ Setup in progress · thermostat calls stopped` |
| **Frost backstop calling for heat** | `frost_backstop = calling`. The independent hardware circuit is closing W1 itself. Its own line, separate from the call band. A daily self-test (`testing`, under 200 ms) is **not** shown here. | `⚠ Frost backstop calling for heat` |

Display rules:

- **`out = settling`** (just after a switch edge) keeps the **previous word**,
  so the line doesn't flicker. Firmware bounds it to two fast ticks; after
  that a read-back fault is raised (E16). This also covers the daily output
  self-test, which may hold a call off for ≤ 0.2 s and is **never shown**.
- **`out = not_present`** channels are hidden.
- **Four layers, never merged** (control-spec §2.11): what firmware wants
  (`call`), what was asked of the hardware (`req`), whether hardware lets it
  through (`perm`), and what the terminal is confirmed doing (`out`). Words
  come from `call` and `out` only. A raw request or a permission alone never
  produces `Calling`; it reads as `Waiting`, `Held` or `call sent`.
- **"All outputs off" is never used.** Firmware's intent reads `Thermostat
  calls stopped`. If a configured terminal is not `off_confirmed` (or
  `off_no_ac`), a line names it: `Not confirmed off: W1 (welded)`, `Y1
  (powered from outside)`, `all outputs (state unknown)`.
- **A timer and a condition at the same time:** the line shows **Held** with
  the reason, and the detail text gives the timer (`also waiting 3 min for
  minimum off time`).

Profile-specific detail (tap the status line):

- Direct (Mercer Island): `The thermostat is calling the furnace on W1. It
  can't see whether the furnace is running. The furnace may wait before its
  blower starts.`
- Demand (Sun Peaks): `Heat demand sent to the zone controller. The zone
  controller and heating plant decide when the pump and heat source run.`

Countdowns appear only for timers the thermostat owns (§0.2). There are no
estimates of plant delays or of the time to reach the setpoint.

**Units:** °F setpoints in 1 °F steps; °C setpoints in 0.5 °C steps.
Measured values use the same resolution, with display hysteresis so they
don't flicker. The measured value carries the unit symbol. The unit is an
installer setting (it is a site fact), shown read-only to users.

**Colour** is a secondary cue only, always with a word and an icon:

| Meaning | Colour |
|---|---|
| Heat | Warm orange |
| Cool | Blue |
| Fan | Neutral teal |
| Off / not calling | Grey |
| Warnings | Amber |
| Faults | Red outline with ⚠ |
| Frost backstop | Amber band with ⚠, never the heat orange |

Check the palette with a colour-vision simulation and on the prototype.

### 4.1 Home

Mercer Island (direct, G fitted):

```
┌────────────────────────────────────────┐
│ [ HEAT ▾ ]                 Hall · now  │  ← mode chip, source · age
│                                        │
│                 68°F                   │  ← measured, glance tier
│                Inside                  │
│                                        │
│     ┌────────────────────────────┐     │
│     │          Heat to           │     │  ← requested
│     │  [ − ]       70      [ + ] │     │
│     └────────────────────────────┘     │
│                                        │
├────────────────────────────────────────┤
│ ● Calling for heat                     │  ← call band
│                           [ ✣ Fan ]    │  ← fan shortcut (G only)
└────────────────────────────────────────┘
```

Sun Peaks (demand, no G):

```
┌────────────────────────────────────────┐
│ [ HEAT ▾ ]             Living · 3 min  │
│                                        │
│                20.5°C                  │
│                Inside                  │
│                                        │
│     ┌────────────────────────────┐     │
│     │          Heat to           │     │
│     │  [ − ]      21.5     [ + ] │     │
│     └────────────────────────────┘     │
│                                        │
├────────────────────────────────────────┤
│ ● Calling for heat                     │
│   Slow system · hours to warm          │  ← no fan control at all
└────────────────────────────────────────┘
```

Off, with the frost backstop calling (any profile, any control state):

```
┌────────────────────────────────────────┐
│ ⚠ Frost backstop calling for heat      │  ← own band, above everything
│   Its own sensor is cold     [ Info ]  │
│                                        │
│                 2.5°C                  │
│                Inside                  │
│                                        │
│     ┌────────────────────────────┐     │
│     │    Off · frost protection  │     │
│     │    5°C       [ Turn on ]   │     │
│     └────────────────────────────┘     │
├────────────────────────────────────────┤
│ ● Off · calling for heat (frost        │
│   protection)                          │
└────────────────────────────────────────┘
```

- The **mode chip** opens Mode (§4.3).
- The **source** shows the controlling sensor and its age, in amber when stale
  (§4.10).
- **Status-bar icons** appear only when relevant:
  - network problem: no paired Home Assistant client connected (§4.9);
  - clock not set (§4.5);
  - update (§4.13);
  - the `Bench power` chip (§3.6).
- An **active alert** replaces the top line with an amber or red banner until
  the condition clears (§4.17). The backstop band (below) takes priority
  over any alert banner; the alert drops to the line under it.
- The **fan shortcut** appears only when G is configured. Without G the space
  stays empty.
- **In Off**, the setpoint control is replaced by the Off line plus
  `[ Turn on ]` → Mode. The Off line follows `frost` (control-spec §2.6):

  | `frost` | Off line |
  |---|---|
  | `armed` | `Off · frost protection 5°C` (in the device unit: `41°F` at Mercer Island) |
  | `active` | `● Off · calling for heat (frost protection)` on the call band, with the A60 banner (§4.17). This is the confirmed-call word; on the bench an unconfirmed call reads `◌ Off · heat call sent (frost protection) · can't confirm`. |
  | `disabled` | `Off · frost protection off` (an admin or installer turned the thermostat's frost protection off, §4.7.2), second line **the backstop line** (below): `Frost backstop still armed` only while it is `armed`; with the jumper fitted, `Frost backstop disabled by jumper` in amber, so nothing protects the house from freezing and the screen says so; `blocked`, `fault` or `unknown` say so. |
- **In Cool or Fan mode with frost `active`:**
  - cooling shows `⏸ Cooling held · frost protection`;
  - the fan keeps its own word;
  - the heat call appears on a second status line, `● Calling for heat
    (frost protection)`.
- **Frost backstop** (`frost_backstop`, control-spec §2.10). This is rendered
  from the live signal only, never inferred from a temperature or from the
  fault that is showing. **The backstop line** below is the one rendering
  used everywhere a backstop line appears (Home second line, every E-code
  and all-off card, the Off line, A73, A21, HA text). No card or table in
  this document hard-codes `still armed`; they show this line.

  | `frost_backstop` | The backstop line | Home | Elsewhere |
  |---|---|---|---|
  | `armed` | `Frost backstop still armed` | Nothing (shown only with an all-off or Off-frost-off line) | Settings › Frost: `Armed` |
  | `calling` | `Frost backstop calling for heat` | `⚠ Frost backstop calling for heat` band at the top, in **every** control state: normal, Off, commissioning, safe mode, all-off E faults. The screen wakes to GLANCE on the next approach, even at night (§3.3). | A62 is raised (§4.14). Cooling shows `⏸ Cooling held · frost backstop calling` (`R_BACKSTOP`, no countdown). A firmware fan call keeps its own word. |
  | `testing` | `Frost backstop self-test running` (≤ 200 ms; rarely seen) | Nothing new; the line, if shown, updates | Settings › Frost |
  | `disabled_jumper` | `Frost backstop disabled by jumper` (amber) | A63 banner, persistent: `⚠ Frost backstop disabled by jumper`. It can't be acknowledged; it goes when the jumper is removed. | Settings › Frost |
  | `blocked{weld}`, `{master}`, `{sequencer}`, `{uncommanded}`, `{overcurrent}`, `{other}` | `Frost backstop blocked` | On the blocking fault's card; A64 `blocked` after 60 s if no E-code explains it | Settings › Frost: `Blocked · <reason words>` (§4.7.2) |
  | `blocked{pct_invalid}` | `Frost backstop blocked: relay check not passed` | A64 `blocked` card after 60 s | Settings › Frost |
  | `blocked{w1_open}` | `Frost backstop cannot heat: W1 open` | On the E12 card | Settings › Frost |
  | `blocked{w1_no_response}` | `Frost backstop cannot heat: heat relay not responding` | On the E12 card | Settings › Frost |
  | `blocked{kc_coil}` | `Frost backstop cannot heat: relay coil open` | On the E12 card; A64 `blocked` | Settings › Frost |
  | `blocked{pf_hold}` | `Frost backstop held off until 24 V is back` | On the A73 `brownout` card | Settings › Frost |
  | `blocked{kick_arb}` *(proposed name, control11.1)* | `Frost backstop cannot heat: relay driver fault` | On the E28 card | Settings › Frost |
  | `blocked{ext_y1}` *(proposed name, control11.1)* | `Frost backstop blocked: Y1 powered from outside` | On the E27 card | Settings › Frost |
  | `fault{kind}` | `Frost backstop fault · <kind words>` (§4.7.2) | A64 card (§4.14) | Settings › Frost: `Problem · <kind words>` |
  | `no_power` | `Frost backstop has no power` (in practice the screen is already off; the next boot's A21 says it couldn't call) | — | HA: as below |
  | `unknown` | `Frost backstop state unknown` | E16 card | Settings › Frost |
  | HA `offline` (integration only) | `Frost backstop state unknown · thermostat offline since 14:02` | n/a | HA never shows `armed`, `off` or a call as current while offline; last-known values carry their time (§8.8). Offline means unknown, not unpowered. |

  `call[W1]` (the thermostat's own heat word) shows only the firmware's
  call. When the backstop calls and firmware also wants heat, the call band
  says `● Calling for heat` and the backstop band is shown above it. Neither
  is folded into the other.
- **In safe mode** (E21) and in all-scope E faults, the call band shows the
  stopped line, a not-confirmed-off line if any, and the backstop line:

  | Case | Call band | Next lines |
  |---|---|---|
  | Safe mode | `Thermostat stopped · safe mode` | not-confirmed-off line (§4.0), then the backstop line |
  | Any all-scope E fault | `Thermostat calls stopped · <short fault name>` | not-confirmed-off line (e.g. `Not confirmed off: W1 (welded)`), then the backstop line |
  | E12 W1 `open` / `no_response`, K_C coil open | `Heating unavailable · <kind words>` (only W1 and Y1 are off for a K_C coil) | the backstop line (`cannot heat …`) |
  | E27 | `Thermostat calls stopped · <terminal> powered from outside` | `Not confirmed off: <terminal> (powered from outside)`, then the backstop line |
  | `brownout` | `⏸ … held · 24 V low` per channel | the backstop line (`held off until 24 V is back`) |

  Which faults usually block the backstop is in the §4.14 code list
  ("Backstop effect" column). That column is a design reference for
  writing fix text, not a status: the card always shows the live line.
  The thermostat's own frost protection doesn't run in any of these; the
  wording never says it does.

### 4.2 Adjust setpoint

`[+]`/`[−]` change the setpoint by one step per tap. Holding repeats after
0.5 s at about 4 steps per second. While adjusting, the setpoint becomes the
large number:

```
┌────────────────────────────────────────┐
│ Heat to                   Inside 68°F  │
│                                        │
│                                        │
│                 71°F                   │  ← requested, now largest
│                                        │
│                                        │
│   [  −  ]                   [  +  ]    │
│                                        │
│          Will call for heat            │  ← effect on the CALL only
│                                        │
├────────────────────────────────────────┤
│ ○ Not calling             [ Done ]     │
└────────────────────────────────────────┘
```

- The setpoint is saved locally at once. The controller acts after 1.5 s
  without input. The screen returns to Home after 3 s idle or `Done`.
- The **effect line** describes the call, from the control spec's answer:
  - `Will call for heat`
  - `Heat call will end`
  - `Waiting · cooling call in about 4 min (compressor rest)`
  - `No change to calls`

  Sun Peaks adds the slow-system note (§4.15).
- At a limit: `Highest heat setting is 30°C`.
- A remote change is attributed on the next wake: `Set to 20° by Home
  Assistant at 14:05`.

### 4.3 Mode

```
┌────────────────────────────────────────┐
│ Mode                          [  ✕  ]  │
│                                        │
│  ┌────────────────┐┌────────────────┐  │
│  │      ▲         ││      ❄         │  │
│  │     Heat       ││     Cool       │  │  ← current mode outlined
│  └────────────────┘└────────────────┘  │
│  ┌────────────────┐┌────────────────┐  │
│  │      ✣         ││      ⏻         │  │
│  │     Fan        ││      Off       │  │
│  └────────────────┘└────────────────┘  │
│                                        │
│ Cooling call can start in about 4 min  │  ← reason line when relevant
└────────────────────────────────────────┘
```

- **A 2×2 grid** (about 28–32 mm per tile on a 3.5–4" panel). Sun Peaks shows
  three tiles: Heat, Cool, Off, with Off full width on the second row.
- **Modes shown per profile:** Mercer Island **Heat, Cool, Fan, Off**; Sun
  Peaks **Heat, Cool, Off**. A mode whose output isn't configured is
  **hidden**.
- **Configured but currently unavailable** (fault, lockout): the tile is shown
  disabled with a reason line; tapping it shows the reason.
- Selecting a mode applies it (no confirm) and returns to Home.
- **A changeover is never shown as immediate.** The Mode screen shows the
  control spec's answer for both calls, e.g. at Mercer Island:
  - `Heat call ends in about 2 min (minimum run). Cooling call can start in
    about 7 min.`
  - `Heat call ends now. Cooling call can start in about 5 min.`

  Sun Peaks shows only the times the demand profile actually defines. If
  there are none: `Heat demand ends now. Cooling demand starts now.`
- **Heat/cool auto is not offered in v1** (recommendation; Q1).

### 4.4 Fan-only (direct profile with G only)

- **Mercer Island:** one tap from Home in Heat, Cool and Off.
- **Sun Peaks, or any install without G:** Fan mode, the Home shortcut, fan
  settings and HA fan entities are **hidden, not disabled**.

```
┌────────────────────────────────────────┐
│ [ FAN ▾ ]                  Hall · now  │
│                                        │
│                 68°F                   │
│                Inside                  │
│                                        │
│     ┌────────────────────────────┐     │
│     │         Fan only           │     │
│     │       Until stopped        │     │
│     └────────────────────────────┘     │
│                                        │
├────────────────────────────────────────┤
│ ● Calling for fan                      │
│                   [ Stop fan → Heat ]  │  ← returns to previous mode
└────────────────────────────────────────┘
```

- **`[✣ Fan]`** switches to Fan mode and remembers the previous mode.
  `[Stop fan → Heat]` names the mode it returns to. Any heat or cool call
  ends per the control spec's transition rules, shown as in §4.3.
- **Optional duration** (proposal): `Until stopped · 1 h · 4 h` (Q2).
- **`Calling for fan`** appears only when G is `on_confirmed`. Detail: `The
  thermostat is calling for the fan on G. It can't see whether the blower
  is running.` The UI never says `Fan running` or `Blower on`.
- **In Cool mode the fan call comes first.** If G doesn't respond, cooling is
  not started: `⏸ Cooling held · fan not responding` (`R_FAN_FAULT`) plus E14
  kind `no_response`. Heat stays available.
- **Fan with heat** is an installer option. By default the furnace board runs
  the blower in heat (an assumption), so the thermostat makes no fan call
  during heat. Settings › Equipment says which applies.
- **Frost backstop calling:** a firmware fan call (Fan mode or overrun)
  continues and keeps `● Calling for fan`.

### 4.5 Schedule (minimal proposal) and the clock

There is no on-device schedule editor in v1; HA can schedule. For
standalone use there is an optional **Night setback**, off by default:

- one time window, with heat and cool setpoints;
- an **admin** setting.

Home shows `Night setting until 06:30`. A manual change is a hold until the
next transition. On a radiant profile a setback needs early start, which is
a control feature; the UI shows `Warming up for 06:30` only if the controller
does that (Q4).

**Clock not set** (`time = unknown`). This happens on every boot until
network time syncs, because there is no RTC (control-spec §2.9).

- **No clock is shown.** Home's time slot is empty; nothing shows `00:00` or
  a stale time.
- The last mode and setpoint are kept, and **no night-setback transition
  runs**. If night setback is enabled, Home shows `Night setting paused ·
  clock not set` in place of `Night setting until …`.
- **Times on screen are relative until sync** (`since restart`, `12 min
  ago`). Alerts and History entries carry those, then are back-filled with
  clock times after sync.
- **After 10 min unsynced: A31** (info) `Clock not set · schedule paused`,
  with `Holding 20°C until the clock is set. Check the Wi-Fi connection.`
  A small clock-off icon sits in the status bar. Without night setback the
  card still appears (alert times are relative), but says only `Times are
  shown as "ago" until the clock is set.`
- **On sync:**
  - If nobody changed the mode or setpoint since the restart, the current
    period's setpoint is applied and attributed `Set by schedule`.
  - If someone did, their change is a hold until the next transition, as for
    any manual change.
- **Protection timers never use the clock**; countdowns work normally while
  it is unset.

### 4.6 Sensor selection

```
┌────────────────────────────────────────┐
│ Temperature source            [  ✕  ]  │
│                                        │
│ (•) Hall · built-in                    │
│     21.5°        now                   │
│ ( ) Bedroom · BLU H&T                  │
│     20.1°        6 min      ▮▮▮▯       │  ← battery
│ ( ) Kitchen · BLU H&T                  │
│     —            2 h        ⚠ stale    │
│ ( ) Average of selected…               │
│                                        │
│ If the chosen sensor goes quiet:       │
│ use Hall                               │
└────────────────────────────────────────┘
```

- **Two lines per row** on the square screen: the name, then value, age,
  battery (BLE) and any stale or fault badge. Each row is one ≥ 12 mm target.
  More than four sensors scroll.
- The **fallback rule** (from the control spec) is stated on screen.
- **Adding sensors** (Settings): a scan list with the name, MAC suffix and
  live value, so the user can match the physical device.

### 4.7 Settings, roles and setup

**Roles** (control-spec §2.7). These three names are the only role names used
anywhere in the UI.

| Role | How | On the device |
|---|---|---|
| **User** (family, guests) | No PIN | Mode, setpoint, fan (if G), temperature source, brightness and night, and `OK` on alerts of the acknowledge class. Everything else is visible read-only. |
| **Admin** (household) | **Admin PIN**; in HA, HA admin users | Also: frost settings (§4.7.2), night setback, display and lock options (always-on glance, approach wake), HA pairing and `Forget Home Assistant` (§4.8), the `Home Assistant may acknowledge alerts` switch, Wi-Fi |
| **Installer** | **Installer PIN**, on the device only; never from HA | Wiring and commissioning: profile, terminals, delivery type, power source, units, condensation backstop configuration, timers (read-only unless unlocked), setpoint limits, sensor offset, the observation check (§4.7.1), `Reset` on installer-class faults, factory reset, diagnostics. Frost settings too. |

PIN sessions:

- **Entry.** A locked row shows its role (`🔒 Admin` or `🔒 Installer`), and
  tapping it opens a numeric keypad with ≥ 12 mm keys. The PIN is never
  shown, sent over the API or logged.
- **Timeout** (UX-owned; proposals):

  | Session | Timeout | Kept alive by |
  |---|---|---|
  | Admin | 2 min idle | Touch on an admin screen |
  | Installer | 10 min idle | Touch, and any running observation step (§4.7.1) |

  A display timeout to DARK doesn't end a session early, but the screen wakes
  back to Home, not into the settings.
- **Lockout** (control-spec §2.7). Each PIN has its own counter.
  - After 5 consecutive wrong entries, entry is locked for 30 s. Each further
    wrong entry doubles the lock, up to 15 min.
  - The lock survives a restart or power cut. A correct entry resets the
    counter.
  - The lock never affects control, alerts or the backstop: every user
    control and alert `OK` still works.
  - On the tenth consecutive wrong entry, warning A68 `Repeated wrong PIN
    entries` is raised (§4.14). It clears on the next correct entry.

```
┌────────────────────────────────────────┐
│ 🔒 Admin PIN                           │
│                                        │
│ Too many wrong entries.                │
│ Try again in 1 min 50 s.               │
│                                        │
│ Each further wrong entry doubles the   │
│ wait, up to 15 min.                    │
│                                        │
│ Forgot the admin PIN? The installer    │
│ can reset it.                          │
│                                        │
│ [ Back ]                               │
└────────────────────────────────────────┘
```

  For the installer PIN the last lines read `Forgot the installer PIN? See
  the reset button in the installer guide.` The screen never shows the
  number of failures.
- **Signing out.** The session is ended by `Done` / `Sign out`, by returning
  to Home, or by the timeout.
- **Recovery** (control-spec §2.7):
  - **Admin PIN:** the installer resets it in an installer session
    (`Settings › Installer › Reset admin PIN`, confirm, then the admin sets a
    new one or `Later`). There is no recovery from Home Assistant.
  - **Installer PIN:** the recessed reset button (§5). It clears **both PINs
    and nothing else**.

Every change is attributed by role and origin on the next wake and in
History: `Frost set to 7°C by admin at 14:05`, `Set to 20° by Home Assistant
at 14:05`.

**`control = commissioning`.** This is entered whenever wiring settings are
being edited, or when a configuration change (profile, terminals, power
source, a change in the wired terminals seen by the PRESENT readback, board
revision) hasn't been finished (control-spec §2.7).

- Firmware makes no call, except the single output of an observation step.
- Home and HA show `⚙ Setup in progress · thermostat calls stopped`, plus a
  not-confirmed-off line if a terminal isn't confirmed off (§4.0).
- **Commissioning doesn't stop the frost backstop**; its live line is shown
  (§4.1). A60 is still raised.
- Leaving commissioning applies the full start-up wait (§4.11), and Home says
  so: `Setup finished · calls start after the start-up wait`.
- After a configuration change outside first boot (e.g. a board swap), Home
  shows `⚙ Setup needs finishing · thermostat calls stopped`, with `[ Finish setup ]` →
  installer PIN.

**Terminals screen.** Each row distinguishes **set by installer** from
**sensed** (voltage present). Voltage never identifies a wire.

Mercer Island (C direct on a spare conductor; assumed):

```
Terminal  Installer setting           Sensed
 Rh       24 VAC supply               voltage present
 C        Common (spare conductor)    voltage present
 W1       Heat call · gas furnace     —
 Y1       Cool call · heat pump       —
          (cooling only)
 G        Fan call                    —
 Power:   C wire
 Profile: Direct equipment
 Check:   passed 12 Dec 2026 · or "skipped 12 Dec 2026"
```

Sun Peaks:

```
 Rh       24 VAC supply               voltage present
 C        Common (C wire)             voltage present
 W1       Heat demand · zone controller —
 Y1       Cool demand · zone controller —
          (radiant cooling)
 G        Not connected → Fan hidden  —
 Power:   C wire
 Profile: Demand signal · radiant · slow system
 Condensation backstop: On (the mixing valve is primary)
```

**First-boot setup.** Units, profile, terminals and the connection check are
required; the rest can be skipped.

1. Installer PIN (set on first boot), then the admin PIN (set now, or `Later`).
2. Units, °C or °F (and 12/24 h).
3. Profile: `Direct equipment` or `Demand signal to a zone controller`.
4. Terminals and power source, as above. Invalid combinations are refused with
   the reason, never accepted silently:
   - `Direct equipment needs heat (W1) or cooling (Y1).`
   - Demand profile: `No fan in the demand profile.`
   - `The wired terminals don't match these settings.` (PRESENT readback;
     E23 if it happens later.)

   The screen also shows `Heat and cool will never be called together.`
5. **Connection check** for each configured channel (the pre-close test):
   - `W1 connected ✓`
   - `G not connected ✗` (E12 or E14 kind `open`)
   - `Y1 · can't be checked from here: the equipment check's cooling step
     tests it` (there is never a `Y1 not connected` result; power v6.1). In
     the demand profile, which has no equipment check, the line reads `Y1 ·
     can't be checked from here: if cooling never works, check the Y1
     wire`.
   - `Nothing seen with 24 V present` or `R and C may be swapped` → E22.
6. **Equipment observation check** (direct profile; prompted, can be
   skipped, §4.7.1).
7. Frost protection (§4.7.2). The default is shown: `On · 5°C`.
8. Wi-Fi (optional, §4.8): `Skip — control works without Wi-Fi.`
9. Home Assistant (optional).
10. Bluetooth sensors (optional).
11. Summary → Home.

Steps 5–6 switch outputs on real equipment. They must not be run on an
installed system without the authorization defined in the hardware gates.

#### 4.7.1 Equipment observation check (direct profile; prompted, can be skipped)

Behaviour follows control-spec §2.7. The check is **recommended, not
required** in v1. Lead ruling: setup **prompts** for it. The installer may
skip it, but the skip is **recorded** and leaves a **low-priority reminder**.

It is the only check for swapped W/Y conductors at the furnace, for a G
wire that is not the blower, and the only setup check for an **open Y1
wire** (Y1 can't be tested at idle, and during a call an open wire beyond
the terminal still reads as conducting; power v6.1). The connection check (§4.7 step 5) proves only
that each terminal is wired and switches.

Prompt:

```
┌────────────────────────────────────────┐
│ Equipment check                        │
│                                        │
│ Someone stands at the furnace and      │
│ outdoor unit while the thermostat      │
│ calls fan, then cooling, then heat.    │
│ About 25 min.                          │
│                                        │
│ It catches swapped wires and an        │
│ unconnected Y1 (cooling) wire, which   │
│ the connection check can't see.        │
│                                        │
│ [ Start check ]                        │
│ [ Skip for now ]                       │
└────────────────────────────────────────┘
```

Step screen. An example; the steps are fan, then cooling, then heat:

```
┌────────────────────────────────────────┐
│ Equipment check · step 2 of 3          │
│ Cooling                                │
│                                        │
│ ● Calling for cooling (Y1 confirmed)   │  ← own read-back
│ Ends in about 8 min                    │
│                                        │
│ At the equipment, what runs?           │
│ [ Outdoor unit + blower ] (expected)   │
│ [ Blower only ]                        │
│ [ Furnace ]                            │
│ [ Nothing ]                            │
│ [ ■ Stop ]                             │
└────────────────────────────────────────┘
```

- **Expected results:**

  | Step | Expected |
  |---|---|
  | Fan | `Blower only` |
  | Cooling | `Outdoor unit + blower` |
  | Heat | `Furnace, no outdoor unit` |

  Any other answer is an unexpected result.
- **Evidence per step:** the thermostat's read-back (`on_confirmed`) **and**
  the observer's answer. The status line words follow §4.0.
- **Order of a step.** A step waits for its own timers first, with the
  countdown shown (e.g. `Cooling call in about 4 min (compressor rest)`). It
  ends at its duration (5 / 10 / 10 min, installer-editable) or when the good
  answer is recorded, but never before minimum run.
- **Protective stop.** Each of these ends the step **at once**, with no
  minimum run and no fan overrun:
  - `■ Stop`;
  - an unexpected answer;
  - missing read-back;
  - any output fault;
  - leaving the step (Back, Home, closing settings, or the installer session
    ending).

  The screen says `Stopped at once · protective stop`, then shows any rest
  time that applies to the next step. A display timeout, an alert overlay or
  a network event doesn't count as leaving. The step screen keeps the
  installer session alive.
- **Failure:** E22 (`Equipment check failed · <step> · <what was seen>`),
  installer class, thermostat calls stopped. The card carries the live
  backstop line (§4.1). Typical fix text: `Heat and cooling may be swapped at the
  furnace. Check W1 and Y1 there, then run the check again.` For `Nothing`
  at the cooling step: `The Y1 wire may not be connected, or the cooling
  equipment didn't start. Check the Y1 wire at both ends, then run the check
  again.`
- **Record:** each step's result and evidence, the installer and the date.
  While the clock is unset the date reads `date pending` and is filled in on
  sync. Settings › Equipment shows `Equipment check: passed 12 Dec 2026`.
- **Skipped:**
  - Setup finishes normally.
  - The record reads `Equipment check: skipped 12 Dec 2026 (date pending)`.
  - `commissioning_check_due` is true and info alert **A66** `Equipment
    check not done` is raised (control-spec §2.7). It never affects control
    and never wakes the screen (rule 36). Card line 2: `Swapped heat and
    cooling wires at the furnace can't be ruled out.` Line 3: `Ask the
    installer to run the equipment check.` with `[ Run now ]` (installer
    PIN).
  - `OK` hides it from Home for **30 days**; then it returns. It stays in the
    alert list, as a dot on the Settings icon and in HA as a diagnostic
    (`binary_sensor` equipment check due).
  - It is raised again after any configuration change that voids the record,
    and clears when the check passes.
- **After a configuration change** the check is prompted again, with the same
  skip rule.
- **Authorization.** Running the check on live equipment is physical work and
  needs Stefan's authorization for the site, revision and equipment.

#### 4.7.2 Frost protection settings (admin or installer)

Behaviour follows control-spec §2.6 and §2.10 and the lead rulings on the
floor and the maximum.

```
┌────────────────────────────────────────┐
│ Frost protection           🔓 Admin     │
│                                        │
│ Thermostat frost protection    [ On ]  │
│     Heat if the room falls below       │
│     [ − ]        5°C         [ + ]     │
│     Lowest allowed 5°C · highest 12°C  │
│                                        │
├────────────────────────────────────────┤
│ Frost backstop (hardware)              │  ← state word from the live value
│ Armed · heats below about 3°C and      │
│ stops above about 5°C, at its own      │
│ sensor (it reads a little warm)        │
│ Fixed in hardware · can't be changed   │
│ Works even if this thermostat stops.   │
│ [ What is this? ]                      │
└────────────────────────────────────────┘
```

**Frost setpoint:**

- **Range:** `FROST_SP_MIN` to 12 °C. `FROST_SP_MIN` is the backstop's
  on-threshold upper tolerance + 1 °C: **5.0 °C / 41 °F**, the same on the
  screen, in HA and in the API. It is read from `capabilities`, never
  hard-coded in the UI.
- **Default:** 5.0 °C / 41 °F. Steps are 0.5 °C or 1 °F.
- **Below the floor:** `[ − ]` is **greyed out** at the floor. The value is
  refused, not clamped. A tap on the greyed button shows `5°C is the lowest
  setting. Below it, the frost backstop would start heating first.`
- **°F:** the range is 41–53 °F. 54 °F is 12.2 °C, above the maximum, so it
  isn't offered; a stored 12.0 °C displays as 53 °F.
- **Who:** user screens show the setting read-only: `Frost protection 5°C ·
  ask the admin to change`.

**Cold alert limit (A60)**, on the same screen (admin or installer):
`Alert if the room stays below [ − ] 7°C [ + ] for 5 min`. Default 7 °C /
45 °F, range 5–15 °C (41–59 °F), from `capabilities.a60_limit_c`. It only
raises the alert; it never calls for heat. HA's own cold alert (§4.18) is
set separately in the integration; the integration's options show the
device's limit next to its own (`Thermostat cold alert: 7°C`), so the two
can be kept the same.

**On/off switch.** Turning it off affects **only the thermostat's own frost
protection**. It asks for confirmation:

```
Turn off thermostat frost protection?
This thermostat will no longer heat to 5°C while Off.
The frost backstop is still armed. It heats when its
own sensor falls below about 3°C, with no setpoint
control.
[ Turn off ]  [ Cancel ]
```

Lines 3–5 follow the live `frost_backstop` value. The text above is for
`armed` only. Otherwise:

- `calling`: `The frost backstop is calling for heat right now (its own
  sensor is below about 3°C). It keeps working when this is off.`
- `disabled_jumper`: `The frost backstop is disabled by the installer
  jumper, so nothing will heat this house to protect it from freezing.`
- `blocked`, `fault`, `no_power` or `unknown`: `The frost backstop is <state
  words, §4.1> right now, so it may not heat either.`

In both cases the confirm button reads `[ Turn off anyway ]`.

After that, Home's Off line reads `Off · frost protection off` with the
backstop line under it (§4.1). Turning it off never disables the backstop.
The UI has no control for the backstop. **Only the installer jumper
(`BS_DISABLE`) disables it**, and that is always shown (A63, below).

**Backstop block** (read-only, from `frost_backstop` and
`capabilities.frost_backstop`):

- **Thresholds:** `heats below about 3°C, stops above about 5°C, at its own
  sensor` (°F: `about 37°F` / `about 41°F`). The values come from
  `capabilities` (`on_c`, `off_c`, `at: "ntc"`). The word "about" stays
  because of the ± 0.7 K tolerance.
  - While `room_air_known` is false (until bench TH3 trims that board
    revision), the UI **never states a room temperature at which the
    backstop acts**. It adds `(it reads a little warm, so the room may be a
    bit colder when it starts)`.
  - Once `room_air_known` is true, the line uses `on_c_room` / `off_c_room`
    (both `null` until then): `heats when the room falls below about
    <on_c_room>°C`. The NTC values move to installer diagnostics.
- **State words:**

  | `frost_backstop` | Words |
  |---|---|
  | `armed` | `Armed` |
  | `calling` | `Calling for heat now` |
  | `testing` | `Self-test running` (≤ 200 ms; rarely seen) |
  | `disabled_jumper` | `Disabled by jumper · nothing backs up frost protection` (amber) |
  | `blocked{weld}` | `Blocked · a relay contact is stuck closed (E26 / E12–E13)` |
  | `blocked{master}` | `Blocked · master relay fault (E10)` |
  | `blocked{sequencer}` | `Blocked · relay sequencing fault (E11)` |
  | `blocked{uncommanded}` | `Blocked · output on without a call (E12–E14 short)` |
  | `blocked{overcurrent}` | `Blocked · overcurrent (E17)` |
  | `blocked{w1_open}` | `Cannot heat: W1 open (E12)` |
  | `blocked{w1_no_response}` | `Cannot heat: heat relay not responding (E12)` |
  | `blocked{kc_coil}` | `Cannot heat: relay coil open (E12)` |
  | `blocked{pf_hold}` | `Held off until 24 V is back` (brownout; A73) |
  | `blocked{kick_arb}` *(proposed)* | `Cannot heat: relay driver fault (E28)` |
  | `blocked{ext_y1}` *(proposed)* | `Blocked · Y1 powered from outside (E27)` |
  | `blocked{pct_invalid}` | `Blocked · relay check not passed` (A64 `blocked` after 60 s) |
  | `blocked{other}` | `Blocked · see the fault list` (A64 `blocked` after 60 s) |
  | `no_power` | `No power` (published on the way down only; the screen is off then. HA offline afterwards reads `state unknown`, not `no power`) |
  | `fault{open}` | `Problem · sensor open (A64)` |
  | `fault{short_or_hot}` | `Problem · sensor shorted or hot (A64)` |
  | `fault{disagree}` | `Problem · its two sensors disagree (A64)` |
  | `fault{selftest}` | `Problem · daily self-test failed (A64)` |
  | `fault{failon}` | `Problem · it could call without cold (A64)` |
  | `unknown` | `Status unknown · see alert E16` |

  Every blocked and fault row ends with `· fix the fault to restore it` on a
  second line in Settings.
- **Last call:** `Last called 3 Jan, 02:10–05:40, lowest room reading 2.6°C`
  (the minimum T_ctrl in the trip log), or `Called while the thermostat
  wasn't running · between 2 Jan 23:40 and 3 Jan 07:12` (A62
  `after_the_fact`, §4.14).
- **Installer diagnostics** (installer screens and HA diagnostics only):
  - `Sensor 1 4.8°C · Sensor 2 4.9°C` (NTC1/NTC2; `at its sensor`, not room
    air);
  - `Measured trip points: on 3.2°C, off 5.1°C (self-test, 3 Jan)` from
    `trip_on_c_measured` / `trip_off_c_measured`, with `outside its band` in
    amber when A64 `drift` is raised.

  These are never on Home and never presented as the room temperature.
- **`[ What is this? ]`:** `A separate circuit in this thermostat with its own
  temperature sensors. If its sensor gets close to freezing it calls the
  heating directly, even if the thermostat's software has stopped. It can't
  heat without 24 V power (it doesn't run on the thermostat's backup
  power), if the heat wire or a relay contact is shorted or stuck, if the
  heat wire is open (not connected), if its relay check hasn't passed, or if
  the installer has fitted the disable jumper. Each of these is shown as an
  alert.`

**A63 card** (warning; persistent; can't be acknowledged):

```
┌────────────────────────────────────────┐
│ ⚠ Frost backstop disabled by       A63 │
│   jumper                               │
│ The installer jumper is fitted, so the │
│ hardware frost backstop won't heat if  │
│ the house gets near freezing.          │
│ Thermostat frost protection: On · 5°C  │
│ Ask the installer to remove the        │
│ jumper unless this is a bench unit.    │
│ Reported to Home Assistant             │
│ [ Details ]                 [ Close ]  │
└────────────────────────────────────────┘
```

- `[ Close ]` returns to Home; it is not an acknowledgement. The Home banner
  stays while the jumper is fitted, and the alert clears when it is removed.
- If the thermostat's own frost protection is also off, the frost line reads
  `Thermostat frost protection: Off` in amber, and the card adds `Nothing
  protects this house from freezing.`

**A65 card** (info). The boot check found the stored frost setpoint below the
floor, e.g. after a firmware change raised the floor:

```
┌────────────────────────────────────────┐
│ Frost setpoint raised to 5°C       A65 │
│ The stored frost setting (4.5°C) was   │
│ below the lowest allowed value, so the │
│ thermostat uses 5°C.                   │
│ An admin can confirm the new value.    │
│ [ Details ]  [ Confirm ]        [ OK ] │
└────────────────────────────────────────┘
```

`[ Confirm ]` (admin or installer) rewrites the stored value; until then the
thermostat runs at the floor without rewriting it. `[ OK ]` only dismisses
the card on the device; the alert stays until a confirm.

### 4.8 Wi-Fi and Home Assistant pairing

- **Wi-Fi:** provisioning from a phone is preferred (BLE provisioning,
  Improv-style, or a SoftAP portal), with an on-screen **QR code** and a short
  code. The on-screen keyboard is the fallback (Q7). This is an admin or
  installer task.
- **Home Assistant** pairs through the custom integration (HACS) over a local
  WebSocket (control-spec §7.3). An admin or installer starts pairing on the
  device:

```
┌────────────────────────────────────────┐
│ Pair with Home Assistant   🔓 Admin     │
│                                        │
│ In Home Assistant, add the             │
│ "Thermostat" integration and enter:    │
│                                        │
│            4831 · 0726                 │  ← 8 digits, single use
│                                        │
│ Code valid for 4:12                    │
│ Device name: Hall thermostat           │
│ Paired: 1 of 2                         │
│                         [ Cancel ]     │
└────────────────────────────────────────┘
```

- **The code:** 8 digits, valid 5 min, single use, shown only on the device.
  It is grouped 4·4 at the primary text size. The countdown updates every
  second; this is the only screen with a per-second update. The screen stays
  on until paired, cancelled or expired.
- **Wrong codes:** after 5 wrong codes the device shows `Pairing locked ·
  too many wrong codes · try again in 5 min` with a countdown. No new code can
  be shown until then.
- **Success:** `Paired with Home Assistant (homeassistant.local)`.
- **Clients:** at most 2 paired clients (e.g. a main HA and a backup). A third
  pairing is refused with `Already paired with 2 Home Assistant servers.
  Forget one first.`
- **Settings › Home Assistant** lists each client, its state and when it was
  last seen. The **primary** client (the first one paired) is tagged; only
  it drives the Home icon (§4.9):

```
┌────────────────────────────────────────┐
│ Home Assistant             🔓 Admin     │
│                                        │
│ homeassistant.local · Primary          │
│   Connected                            │
│ ha-test.local                          │
│   Not connected since 14:02            │
│   [ Make primary ]                     │
│                                        │
│ Alerts confirmed by either count as    │
│ reported.                              │
│ [ Pair another ]  [ Forget all ]       │
└────────────────────────────────────────┘
```

  | `ha_link` | Words |
  |---|---|
  | `connected` | `Connected` |
  | `lost` | `Not connected since 14:02` |
  | `never` | `Paired · never connected` |

  - `[ Make primary ]` (admin or installer) asks `Make ha-test.local the
    primary? The status icon will follow it.` An HA admin user can do the
    same from that client (`set_primary`).
  - Forgetting the primary makes the remaining client primary.
- **`[ Forget Home Assistant ]`** (admin or installer) revokes **every** token,
  after a confirmation: `Home Assistant will lose access until you pair
  again. Temperature control keeps working.`
- **The `Home Assistant may acknowledge alerts` switch** is admin-only. It
  is shown here and on each alert's Details.
- **No HA package** to install; the v6 `ha_ack_pkg` text is gone. "Reported"
  needs only the integration's acknowledgement (§4.17).

#### 4.8.1 Phone push through ntfy (optional; admin)

Alerts reach phones in two ways, either or both (lead, 2026-12-10):

- **Home Assistant notifications.** HA sends them through its integration;
  the texts are in §4.18.
- **Direct ntfy push from the device.** This is optional and off by
  default. It doesn't need HA, but it does need the device to be powered,
  on Wi-Fi, with internet access, and the ntfy server to be up.

Settings › Notifications › Phone push (ntfy). Admin or installer:

```
┌────────────────────────────────────────┐
│ Phone push (ntfy)          🔓 Admin     │
│                                        │
│ Send alerts by ntfy            [ On ]  │
│ Server   ntfy.example.net        [ › ] │
│ Topic    ••••••••••k3            [ › ] │  ← masked
│ Access token  set                [ › ] │  ← optional, masked
│ Send     Warnings and faults     [ › ] │
│                                        │
│ [ Send test ]                          │
├────────────────────────────────────────┤
│ Last sent: 14:05 · accepted by server  │
│ Last error: 3 Dec 09:12 · server       │
│   unreachable                          │
└────────────────────────────────────────┘
```

- **Server:** an `https://` URL, typed or entered by QR from a phone. There is
  no hidden default. Setup suggests a self-hosted server or an access
  token, because anyone who knows a topic on a public server can read it.
- **Topic and token are masked.** After saving, only the last 2 characters of
  the topic are shown. Editing replaces the whole value; there is no
  reveal. They are never shown in HA entities or logs, and never sent
  anywhere except to the configured server. HA sees only the server, the
  masked topic and `token set`. They are stored encrypted (control-spec
  §7.6). A PIN reset by the button keeps them; a factory reset erases them.
- **From Home Assistant:** an HA admin user can set these fields
  write-only (`set_ntfy`) and run `Send test` (`test_ntfy`, at most once per
  30 s). HA never reads the secrets back.
- **Send** chooses which alerts are pushed:

  | Choice | Pushes |
  |---|---|
  | `Warnings and faults` (default) | warning, degraded, service and untrustworthy alerts (A63, A67 and A68 included), plus resolved notices |
  | `Faults only` | untrustworthy alerts and the frost alerts A60 and A62 (frost alerts are always included) |
  | `Everything` | also info alerts (A30, A31, A65, A66, A64 `drift`) |

  A69 `Push notifications failing` is never pushed (it could not be).
- **`[ Send test ]`** sends `Test from Hall thermostat · <time>`. The result
  shows in place:
  - `Test accepted by the server at 14:05. Check that your phone received it.`
  - `Test failed · <reason>`, where the reason is one of `server
    unreachable`, `not authorised (check the token)`, `topic rejected`, `no
    internet`, `Wi-Fi not connected` or `rate limited by the server`.

  While the clock is unset, certificate checks can't be trusted, so pushes
  are queued with the reason `clock not set` and sent after sync, frost
  alerts first.
- **Status lines** (device `ntfy` ∈ off / ok / failing{reason}, with
  `last_sent_at`, `last_error_at`, `last_error`):
  - `Off`, or `Working · last sent <time> · accepted by server`;
  - `Failing · <reason> since <time>`;
  - `Last error: <time> · <reason>`, or `none`.

  When pushes have failed for 1 h, or 5 in a row, info alert **A69** `Push
  notifications failing` is raised (§4.14). It clears on the next success.

  "Accepted by server" is the strongest claim the device can make. It never
  says `delivered` or `notified`.
- **On the alert card** a push is a separate line under the HA reporting
  word, from the alert's `push` and `pushed_at`, shown only when ntfy is on:

  | `push` | Line |
  |---|---|
  | `off` | (none: ntfy off, or the alert is below the Send level) |
  | `not_sent` | `ntfy push waiting` (`· clock not set` when that is the reason) |
  | `failed` | `ntfy push failed · will retry` (retries back off up to 30 min, for 24 h) |
  | `accepted` | `Pushed by ntfy at 14:05` |

  It never replaces or upgrades the HA word: `Reported` still means only
  the HA acknowledgement (§4.17).
- **Wording** is the same as the HA notifications (§4.18):
  - title: the on-screen alert title and code;
  - body: the card's line 2, then the device name and the start time.

  Priority:

  | Alerts | ntfy priority |
  |---|---|
  | A60, A62 | urgent |
  | E-codes, A73 `brownout` | high |
  | Other degraded, alarm and service alerts | default |
  | Info alerts | low |
- **Sends:** one push per alert raise and one per clear (`Resolved: <title>`).
  A combined A21 group is one push. An update that only refines a field
  (e.g. the A21 bound) is not pushed again.
  - **Rate limits:** the same code at most once per 30 min; at most 10
    pushes an hour, then one summary push `N more alerts on Hall
    thermostat`.
  - **No push during shutdown or a brown-out.** An A21 raised at shutdown
    is pushed after the next boot.
- **Limits** (shown in `[ What is this? ]`): `The thermostat can only push
  while it has power, Wi-Fi and internet. If it is off or offline, it can't
  tell you. Use the Home Assistant offline alert for that.`

### 4.9 Offline

- **Home's crossed-network icon** follows the **primary client only**
  (control-spec §7.3): it shows when the primary has been `lost` for more
  than 90 s. It is not shown when nothing is paired, or when the primary is
  `never` connected: those are setup states and live in Settings. The
  secondary client's state never changes the icon; Settings lists it
  (§4.8).
- **Tapping the icon:** `Not connected to Home Assistant (homeassistant.local) since 14:02.
  Temperature control runs on this thermostat and doesn't need Home
  Assistant. Alerts can't be reported until it reconnects.` Wi-Fi down adds
  `Wi-Fi not connected.`
- **Not an error colour,** unless it causes stale sensors (§4.10) or blocks
  reporting of an active alert (the card then shows `Not reported`, §4.17).
- **HA's view:** HA marks the thermostat unavailable after 90 s without a
  heartbeat (control-spec §7.3). After 15 min (configurable) the integration
  raises its own offline alert (§4.18). That alert is made by HA, not by the
  thermostat.

### 4.10 Sensor stale or missing

| Situation | Home shows |
|---|---|
| Chosen BLE sensor older than its stale threshold (control spec) | Source in amber: `Bedroom · 32 min ⚠` |
| Past the fallback threshold | `Using Hall — Bedroom not heard since 13:30` |
| BLE battery low | Badge on Sensors; HA attribute |
| Built-in sensor fault, BLE valid | `Built-in sensor fault — using Bedroom`, plus alert A11 |
| Chosen BLE sensor lost, built-in valid | `Using Hall — Bedroom lost`, plus alert A12 |
| **No valid temperature** | Persistent alert A10 (below) |

Stale thresholds are the control spec's; the UI shows the age, not the
threshold. Without a valid reading the measured value is `—`, never the last
value.

```
┌────────────────────────────────────────┐
│ ⚠ No valid temperature reading     A10 │
│ Heat and cooling calls stopped. This   │
│ thermostat is not calling for heat or  │
│ cooling.                               │
│ Fan-only still works.                  │  ← only if G configured
│ Frost backstop still armed (it has its │  ← live backstop line
│ own sensor).                           │
│ Since 03:12 · Not reported             │
│ Check: built-in sensor, Bluetooth      │
│ sensors.                               │
│ [ Choose sensor ]                      │
│ [ Details ]                    [ OK ]  │
└────────────────────────────────────────┘
```

- **In Fan mode** the fan call continues (`● Calling for fan`), with the alert
  banner above it. Without G (Sun Peaks) the `Fan-only still works` line is
  left out.
- **Thermostat frost protection** needs a temperature, so it can't act during
  A10. Details says: `The thermostat's frost protection can't run without a
  temperature reading. The frost backstop has its own sensor.` followed by
  its live state; `(it has its own sensor)` is appended only to the
  `armed` and `calling` lines.

### 4.11 Timer holds (direct profile)

- **Compressor min-off:** `◔ Waiting · cooling call in about 4 min`, detail
  `Compressor rest (protects the equipment).`
- **Min-run:** `◔ Ending · cooling call ends in about 2 min`.
- **Furnace min-run:** the same pattern for heat.
- **Restart lockout.** This applies at every boot, including after a power
  cut, update, rollback, leaving commissioning or recovery from `brownout`
  (control-spec §3.8): `◔ Waiting · cooling call in about 5 min · after
  restart`. Timers restart at every boot.
- **24 V low** is a condition, not a timer: `⏸ Heating held · 24 V low`, with
  no countdown. Calls already running continue, and A73 is raised after 60 s.
- **Frost backstop calling** holds cooling, a condition with no countdown:
  `⏸ Cooling held · frost backstop calling`.
- **Countdowns** are in whole minutes, rounded up, with `less than 1 min` in
  the last minute. They update at most every 10 s, and times come only from
  the thermostat's own timers.
- **The setpoint is shown as set.** A hold never rolls it back or greys it
  out.
- **Demand profile: no compressor timers.** Sun Peaks shows Waiting or Ending
  only for timers the demand profile defines (e.g. a minimum cycle, if any).

### 4.12 Power (Settings › Power) and hold-up diagnostics

Nothing about power appears on Home except:
- the `Bench power` chip (bench only);
- the `24 V low` hold (§4.11);
- the power alerts (§4.14).

```
┌────────────────────────────────────────┐
│ Power                         [  ✕  ]  │
│                                        │
│ Powered by C wire                      │
│ 24 V OK                                │
│                                        │
├────────────────────────────────────────┤
│ Diagnostics                            │
│ Power backup: ready                    │
│ Last power cut: 3 Dec,                 │
│   off up to 12 min                     │
│ Power dips (30 days): 2                │
│ 24 V: 26.1 V                           │
└────────────────────────────────────────┘
```

- **Top part, for everyone:**
  - power source (`Powered by C wire` / `Bench power`);
  - 24 V state (`ac`): `24 V OK` / `24 V low` / `No 24 V`.
- **Diagnostics** (below the line; also HA diagnostic entities):
  - The hold-up state in plain words:

    | `holdup` | Words |
    |---|---|
    | `charging` | `Power backup: charging` |
    | `ready` | `ready` |
    | `hot` | `too hot · charging stopped` (also covers a temperature-sensor fault) |
    | `degraded` | `needs service` |
    | `disabled` | `disabled · needs service` |

  - The last power cut (its bounded length, §3.7), the power-dip and 24 V
    interruption counts, and the measured 24 V.
  - `Charge pause circuit: OK` / `fault (A25)` (`CHG_INH_HW` cross-check).
  - `Brightness power limit: on` (normal), or the persisted warning
    `Brightness power limit off (installer test)` in amber when an
    installer disabled the governor (§3.4a).
- **The hold-up** is never a status word, never a wait reason and never on
  Home. Its only alerts are A23, A24 and A25.

### 4.13 Update

The words follow control-spec `ota` (§2.5). Admission is decided by the spec,
not the UI. There is **no energy test**:

- **Download:** allowed on bench power or C power.
- **Restart:** waits until nothing is waiting. That means:
  - no call;
  - no demand waiting on a timer or held, including a cooling hold for the
    frost backstop (`R_BACKSTOP`);
  - no frost demand and no fan overrun;
  - no setup and no daily self-test;
  - **the frost backstop not calling**.

| `ota` | Settings › Update and the status icon |
|---|---|
| `idle` | `Up to date · 1.2.3` |
| `downloading(pct)` | `Downloading update 45%. Calls continue.` |
| `ready_wait_idle` | `Update ready · installs when nothing is waiting`. Details names what it is waiting for: a call or an ending call; a call waiting on a timer or held (`Cooling held · …` counts); frost protection or fan overrun; `the frost backstop is calling`; setup; or the daily self-test. |
| `restarting` | Full screen: `Installing update — back in about 1 min. Thermostat calls stop during the restart.` The direct profile adds `Calls may wait up to 5 min after restart (equipment protection).`; the demand profile says `… up to 10 min …` (every boot starts the min-off timers). |
| `verifying` | Status icon `Checking update…`. Settings: `New version 1.3.0 running · checking (about 10 min)`. Calls work normally; boot timers show as Waiting. |
| `rolled_back(ver)` | Persistent alert A30, `Update didn't pass its checks. Restored version 1.2.3.`, until acknowledged |
| any, during `ride_through`, `brownout`, `shutdown`, safe mode or an installer-class fault | `Updates paused · <reason>` (`power problem`, `24 V too low`, `safe mode`, `fault needs installer`) |

- **A power cut while downloading:** the download starts again from the
  beginning after power returns: `Update download restarted after a power
  cut.` No alert.
- **A power cut while verifying:** the previous version is restored (A30,
  with `A power cut interrupted the check.` in Details).
- **An update never delays a call.**
- Automatic versus tap-to-install: Q5.

### 4.14 Faults

Template, used by all faults and alerts:

```
┌────────────────────────────────────────┐
│ ⚠ Heat output not responding       E12 │  ← title · code
│ Heat calls are off for safety.         │  ← what the device did
│ Cooling and fan calls still work.      │  ← what still works
│ Frost backstop still armed.            │  ← live backstop line (§4.1)
│ Since 14:02                            │
│ Reported to Home Assistant at 14:03    │  ← HA report word
│ Pushed by ntfy at 14:03                │  ← only if ntfy is on
│ Fix: check the W1 wire, then press     │  ← one next step
│ Reset.                                 │
│ [ Details ]                            │
│ [ Reset ]                      [ OK ]  │
└────────────────────────────────────────┘
```

Card lines:

1. **Title and code.** The title is the exact text used in HA and ntfy
   notifications (§4.18).
2. **What the device did.**
3. **What still works.** List only functions the control spec keeps enabled
   in that fault's scope (§5.3). Faults whose scope is **all** say
   `Thermostat calls stopped.`, followed by the not-confirmed-off line if a
   configured terminal isn't `off_confirmed` (§4.0). Never `All outputs
   off` or `everything is off`.
4. **Backstop line** (every E-code, and every all-off screen): the live
   backstop line of §4.1, rendered from `frost_backstop` at the moment of
   drawing, never from the code. `still armed` appears only while the value
   is `armed`; `blocked`, `fault`, `unknown`, `no_power` and
   `disabled_jumper` each say what they are. While it is calling, the
   backstop band (§4.1) is also shown. The "Backstop effect" column in the
   code list below is a design reference for line 3 and the fix text, not a
   status.

   The line never says `frost included`. The thermostat's own frost
   protection is off in every all-scope fault, and the card says so only in
   Details: `The thermostat's frost protection is off.`
5. **Since when**, and the reporting word (§4.17), plus the ntfy line if ntfy
   is on (§4.8.1).
6. **One concrete next step**, matched to the re-arm class:

   | Class | Next-step line | Buttons |
   |---|---|---|
   | AUTO | `Clears by itself when <condition>.` | None |
   | ACK | `Fix: <check>, then press Reset.` | `[ Reset ]` for any role on the device. HA shows a reset button only if an admin or the installer enabled `Home Assistant may acknowledge alerts`. |
   | INSTALLER | `Installer reset needed. Contact the installer and quote <code>.` | No reset button for users or admins; HA shows none |

   At Sun Peaks the admin can set a site contact line, e.g. `Call Stefan`
   (Q18).

**Installer service menu** (installer PIN; control-spec §5.3). It lists each
latched fault with its own `[ Clear ]`. **There is no "Clear all".** Each
Clear acts on that one latch only, and is refused while its cause is still
present:

```
┌────────────────────────────────────────┐
│ Service · latched faults   🔧 Installer│
│                                        │
│ E26 Relay contact closed while idle    │
│   since 14:02 · cause gone  [ Clear ]  │
│ E17 Wiring short (too much current)    │
│   since 14:02 · cause present  Clear ✕ │
│ A64 Backstop sensor fault (failon)     │
│   since 3 Jan · cause gone  [ Clear ]  │
│                                        │
│ Each fault is cleared on its own.      │
│ [ Fault log ]                 [ Done ] │
└────────────────────────────────────────┘
```

- A refused Clear says `Can't clear E17: the cause is still present.`
- After a Clear the boot-style self-test runs; the row then reads `Cleared ·
  self-test passed` or returns with the new result.
- Clearing one fault never changes another row. An ACK-class card's
  `[ Reset ]` on the card is separate from this menu.

Further rules:

- **Escalation is shown, not hidden.** After an escalation the card changes
  from `Reset` to `Installer reset needed`, and Details says why (`2nd time
  in 24 h`).
- **Codes are documented** so a guest can read one to Stefan by phone.

**Fault kinds** (E12–E14) change the title and the fix, not the code:

| Kind | Title pattern | Fix line |
|---|---|---|
| `open` (W1 and G only; E13 has no `open` kind) | `<Channel> not connected` (`W1 not connected`) | `Check the <W1> wire at both ends.` |
| `no_response`, relay `relay_coil` | `<Channel> output not responding` · Details `The <heat> relay coil isn't responding.` | `Contact the installer and quote <code>.` |
| `no_response`, relay `steering` | `<Channel> output not responding` · Details `The heat/cool changeover relay or its supply isn't responding.` | `Contact the installer and quote <code>.` |
| `short` | `<Channel> output stuck on` | `Installer: check the wiring for a short to R.` |
| `welded` | `<Channel> relay stuck closed` | `Installer reset needed. The relay may need replacing. Quote <code>.` |

Channel words:
- W1 is `Heat` (Sun Peaks: `Heat demand`);
- Y1 is `Cooling` (`Cooling demand`);
- G is `Fan`.

Backstop effects by kind (control-spec §5.3):

- A W1 or **Y1** `short` or `welded` fault adds `Frost backstop blocked too:
  a contact in its heat path may be closed.`
- A W1 `open` or `no_response` fault, or an open K_C coil, adds `Frost
  backstop cannot heat: <W1 open / heat relay not responding / relay coil
  open>.` and line 3 adds `Nothing can heat this house until this is fixed.`
- E13 `no_response` `steering` (the changeover relay stuck on the heat side,
  or its supply failed) loses **cooling only**: heat, fan, frost and the
  backstop continue.

**E25, power-fail detector fault** (acknowledge class on the first
occurrence, installer class after 3 within 7 days):

```
┌────────────────────────────────────────┐
│ ⚠ Power-fail detector fault        E25 │
│ Thermostat calls stopped. It can't be  │
│ sure it would turn calls off safely if │
│ power were cut.                        │
│ Frost backstop still armed.            │  ← live backstop line
│ Since 14:02                            │
│ Sent · not confirmed by Home Assistant │
│ Press Reset to retest. If it fails     │
│ again, contact the installer and quote │
│ E25.                                   │
│ [ Details ]                            │
│ [ Reset ]                      [ OK ]  │
└────────────────────────────────────────┘
```

After the third occurrence in 7 days (op_time), the card reads `Installer
reset needed. This has happened 3 times in 7 days.`

**A62, Frost backstop called for heat** (degraded; ACK, so any role on the
device; persists after the call ends until acknowledged):

```
┌────────────────────────────────────────┐
│ ⚠ Frost backstop called for heat   A62 │
│ Its own sensor fell below about 3°C,   │
│ so the backup frost circuit called for │
│ heat.                                  │
│ 02:10–05:40 · room lowest 2.6°C        │  ← from the trip log
│ The heating may not be keeping up, or  │
│ the thermostat wasn't controlling.     │
│ Check the heating system and why the   │
│ room got this cold.                    │
│ Reported to Home Assistant at 02:11    │
│ [ Details ]                    [ OK ]  │
└────────────────────────────────────────┘
```

- **While the backstop is still calling:** line 4 reads `Since 02:10 ·
  still calling`, and the Home band (§4.1) is shown.
- **The card never states the room temperature at which the backstop
  acted.** Line 2 names its own sensor; the room figure on line 5 is the
  lowest valid room reading (T_ctrl) in the trip log, or `no room reading`.
  Details adds the backstop sensor's lowest reading, labelled `its own
  sensor (reads a little warm)`. Once `room_air_known` is true, line 2 may
  read `The room fell below about 3°C`.
- **Kind `after_the_fact`.** The backstop called while the thermostat's
  software wasn't running (found from the latched flag at boot). The time of
  the call is unknown, and the UI never invents one.
  - Line 5 reads `Found at 07:12 after a restart · time of the call
    unknown`.
  - The `window` gives the bound: `It called at some time between 23:40
    (last check) and 07:12`, or `in the 7 h 32 min before 07:12` from
    `window_max_s`. While `window_max_s` is null (clock not set), it reads
    `at some time before 07:12 · how long before is known once the clock is
    set`.
  - With an `outage_ref`, Details adds `The thermostat was off for up to
    47 min then (A21)` and a link to that card.
  - `The thermostat's own log can't show when, or for how long.`
- **`[ OK ]`** acknowledges the alert (any role). Firmware has already
  recorded the trip and cleared its latch (control-spec §2.10), so OK has no
  hardware effect. The trip stays in History with its start, end and lowest
  room and sensor readings. Pushed by ntfy at `urgent`.
- The card never says the room is now safe.

**A64, Frost backstop problem** (kind in the title's Details; control-spec
§2.10):

| Kind | Class | Line 2 | Next step |
|---|---|---|---|
| `implausible` | alarm, ACK | `The backup frost circuit has been calling for heat for 2 minutes while the room reads above 7°C.` | `It may be faulty and could keep heating. Contact the installer and quote A64.` |
| `blocked` | alarm, ACK | `The backup frost circuit has been blocked for over a minute.` (K_C coil: `…can't heat: relay coil open.`; `pct_invalid`: `…blocked: relay check not passed.`) | `It can't heat if the house gets cold. Contact the installer and quote A64.` |
| `sensor` (`fault{open}`, `fault{short_or_hot}`) | installer | `The backup frost circuit's sensor has a fault. It may not heat if the house gets cold.` | `Installer reset needed. Quote A64.` |
| `disagree` | installer | `The backup frost circuit's two sensors disagree.` | As `sensor` |
| `selftest` | installer | `The backup frost circuit failed its daily self-test. It may not heat if the house gets cold.` (Injection left on outside a test: `Its test switch is stuck on. It may not heat if the house gets cold.`) | As `sensor` |
| `failon` | installer | `The backup frost circuit tried to heat when it wasn't cold. A cut-out stopped it.` | As `sensor` |
| `drift` | info, AUTO | `The backup frost circuit switches at a slightly different temperature than stated (on at 3.9°C at its own sensor).` | `It still works. Mention A64 at the next service.` |

Every kind except `drift` says `The thermostat's own frost protection still
works while the thermostat is running.`, unless that is also off (Off with
frost disabled, or a fault), in which case it says so. `drift` is info: it
never wakes the screen and isn't pushed at the default Send level.

**A63, Frost backstop disabled by jumper** (warning; persistent; not
acknowledgeable): card and Home banner in §4.7.2 and §4.1.

**A66, Equipment check not done** (info): §4.7.1.

**A67, PINs reset with the reset button** (warning; ACK, any role):

```
┌────────────────────────────────────────┐
│ ⚠ PINs reset with the reset button A67 │
│ Someone held the reset button after a  │
│ restart. The admin and installer PINs  │
│ were cleared; nothing else changed.    │
│ The installer must set a new PIN.      │
│ 14:02 · Reported to Home Assistant     │
│ If this wasn't you, check who had      │
│ access to the thermostat.              │
│ [ Details ]                    [ OK ]  │
└────────────────────────────────────────┘
```

**A68, Repeated wrong PIN entries** (warning; any role may OK; pushed by
ntfy per the `level` setting like any other warning): `10 wrong
<admin/installer> PIN entries in a row. Entry is locked for <time>.` Next
step: `If this wasn't someone in the house, check who has access to the
thermostat.` It clears on the next correct entry. It never shows the PIN
digits tried, or the count beyond "10 … in a row".

**E27, A terminal is powered from outside the thermostat** (untrustworthy;
installer; Q-K4 wording):

```
┌────────────────────────────────────────┐
│ ⚠ Y1 powered from outside the      E27 │
│   thermostat                           │
│ Y1 has 24 V on it while the thermostat │
│ isn't calling. The thermostat can't    │
│ switch it off: cooling may be running  │
│ by itself.                             │
│ Thermostat calls stopped.              │
│ Not confirmed off: Y1 (powered from    │
│ outside)                               │
│ Frost backstop blocked: Y1 powered     │  ← live backstop line
│ from outside.                          │
│ Since 14:02 · Reported to Home         │
│ Assistant at 14:02                     │
│ Turn off power to the equipment if it  │
│ shouldn't be running. Installer: check │
│ the Y1 wire for a short to R or 24 V   │
│ from another control, then reset.      │
│ [ Details ]                    [ OK ]  │
└────────────────────────────────────────┘
```

- The title names the terminal (`W1`, `Y1` or `G`) with the channel in
  Details: `Y1 is the cooling call wire.`
- Line 2 by terminal: W1 `heating may be running by itself`; Y1 `cooling
  may be running by itself`; G `the fan may be running by itself`. At Sun
  Peaks (demand): `the zone controller may see a heat / cooling demand`.
- `may` because the thermostat can't see the equipment (rule 31).
- Details: `Something other than this thermostat is powering this wire: a
  wiring short to R, a wire from another control, or a jumper. Until it is
  fixed the thermostat refuses every call.` The thermostat's frost
  protection is off; Details says so.
- **Backstop line.** With Y1 powered from outside, the hardware won't let
  the backstop call on W1 (power v6.1, `BS_EN` needs Y1 not energised), so
  the line reads `Frost backstop blocked: Y1 powered from outside` (reason
  name pending control11.1; until then it renders as `blocked{other}`,
  `Frost backstop blocked`). For W1 or G the line is whatever
  `frost_backstop` reads, usually `still armed`.
- `[ OK ]` collapses it to a banner; it stays until an installer clears it
  in the service menu once the wiring is fixed and the idle check passes.
- Pushed by ntfy at `high`, like other E-codes.

**E28 (proposed number), Relay driver fault** (`F_KICK_ARB`, power v6.1
§5.4; untrustworthy; installer). The circuit that lets one relay switch at a
time is stuck, so **no relay can switch**: not the thermostat's calls and not
the frost backstop.

```
┌────────────────────────────────────────┐
│ ⚠ Relay driver fault               E28 │
│ No relay in this thermostat can switch │
│ on, so it can't call for heat, cooling │
│ or fan.                                │
│ Thermostat calls stopped.              │
│ Frost backstop cannot heat: relay      │  ← live backstop line
│ driver fault.                          │
│ Nothing in this thermostat can protect │
│ the house from freezing. Watch the     │
│ room temperature.                      │
│ Since 14:02 · Reported to Home         │
│ Assistant at 14:02                     │
│ Contact the installer and quote E28.   │
│ [ Details ]                    [ OK ]  │
└────────────────────────────────────────┘
```

- Every channel reads `<Channel> unavailable · relay driver fault`. Mode
  and setpoint stay settable (they take effect after repair), with the
  reason shown.
- Relays that were already on drop off (fail-off). If read-back doesn't
  confirm a terminal off, the `Not confirmed off:` line follows (rule 38).
- Frost alerts still work: A60 is raised if the room gets cold, and its line
  2 reads `Not calling for heat: relay driver fault (E28).` At Sun Peaks the
  configured site recovery line (§4.18) is added to A60 while E28 is active.
- Details: `A part that schedules the relays is stuck busy. The relays are
  off and can't be switched until it is repaired. The thermostat can still
  measure, show alerts and report to Home Assistant.`
- Pushed by ntfy at `high`; an alarm-class card (red outline), because the
  frost backstop is out too.
- Code number, class and backstop reason name are proposals until firmware's
  control11.1 assigns them (§8.9).

**A69, Push notifications failing** (info): `Phone push by ntfy has failed
since 14:05 · <reason>.` Next step: `Check Settings › Notifications.`
`[ Open ]` (admin). It is never pushed itself; HA shows it.

**A65, Frost setpoint raised to the minimum** (info): see the card in
§4.7.2.

**A73, 24 V low:**

| Kind | Title | Behaviour |
|---|---|---|
| `low` | `24 V low · new calls held` | Calls already running continue, and the frost backstop can still call. AUTO, once above 19.2 VAC. Details shows the measured voltage. |
| `brownout` | `24 V too low · all calls stopped` | Card in §3.7. Every call is stopped, and the frost backstop is held off until 24 V has been back ≥ 1 s at ≥ 19.2 VAC. AUTO then. |

**Bench-only alerts** (`power = dc_injected`; never on an installed unit):

- **A70 `Can't confirm calls`:** `The heat call has been sent for 10 min, but
  the thermostat can't see 24 V to confirm it. It keeps calling.` The status
  line reads `◌ Heat call sent · can't confirm` from the first second.
- **A71 `No 24 V detected on the wires`:** `Outputs are off and no 24 V is
  seen. Calls can't reach the equipment.`

**Code list.** The wording is owned here; numbering, class and scope come
from control-spec §5.3–5.4. "Backstop effect" says whether that fault
**blocks** the backstop (§5.3). It is a design reference for line 3 and the
fix text; the card itself always shows the live backstop line (§4.1), so a
fault marked "not blocked" can still show `blocked`, `fault` or `unknown`
if something else is wrong.

| Code | Title on screen | What still works (line 3) | Backstop effect | Clears / reset |
|---|---|---|---|---|
| A10 | No valid temperature reading | Fan-only (if G) | Unaffected (own sensor) | AUTO |
| A11 | Built-in sensor fault | Control on a Bluetooth sensor, if one is valid | — | AUTO |
| A12 | Bluetooth sensor lost | Control on the built-in sensor | — | AUTO |
| A20 | *(retired; not shown)* | — | — | — |
| A21 | Power was lost (`… 3 times` when combined) | Everything, after the start-up wait | No power during the outage (`no_power`; it never runs on the backup cell): the card says it couldn't call either | Shown until OK. On the group card, OK acknowledges the group. |
| A23 | Power backup needs service (line 2 names the cause: charging over 30 min, too hot · charging stopped, or capacity low; §3.7) | Everything. `If power is cut, the thermostat may not report it until power returns.` | — | AUTO |
| A24 | Power backup disabled | Everything. Same risk line as A23. | — | Installer (service) |
| A25 | Charge-inhibit fault (kind `stuck_inhibit`: risk line as A23; `stuck_allow`: power margin only) | Everything | — | OK (ACK), once the circuit agrees |
| A30 | Update rolled back | Everything, on the previous version | — | OK |
| A31 | Clock not set · schedule paused | Everything except the night setting | — | AUTO on sync |
| A40 | Cooling held · condensation backstop | Heat, Off | — | AUTO |
| A41 | Cooling held · humidity reading too old | Heat, Off | — | AUTO |
| A50 | Restarted 3 times in 30 min | Per control state. Safe mode follows if it repeats (E21). | — | — |
| A60 | Room is cold / frost protection heating (raised after 5 min below the cold limit, default 7°C / 45°F, `a60_limit_c`; clears 1 °C / 2 °F above it) | Shows the heat call word. Raised in setup and in faults too. | Live line shown | AUTO |
| A61 | Heat call not warming the room | The heat call continues | — | AUTO |
| A62 | Frost backstop called for heat (kind `after_the_fact`: `found after a restart`) | Everything | The card is about it | OK (ACK) |
| A63 | Frost backstop disabled by jumper | Everything | The card is about it | Persistent; clears when the jumper is removed |
| A64 | Frost backstop problem (kind per the table above; `blocked` includes `relay check not passed`) | Everything | The card is about it | `implausible`/`blocked`: OK (ACK). `sensor`/`disagree`/`selftest`/`failon`: installer. `drift`: AUTO (info). |
| A65 | Frost setpoint raised to 5°C | Everything, at the floor | — | `Confirm` (admin or installer); info |
| A66 | Equipment check not done | Everything | — | Clears when the check passes; OK hides it from Home for 30 days (info) |
| A67 | PINs reset with the reset button | Everything | — | OK (ACK) |
| A68 | Repeated wrong PIN entries | Everything | — | AUTO on a correct entry; any role may OK (warning; pushed per the ntfy level) |
| A69 | Push notifications failing | Everything | — | AUTO on the next successful push (info) |
| A70 | Can't confirm calls *(bench only)* | Calls continue, unconfirmed | — | AUTO |
| A71 | No 24 V detected on the wires *(bench only)* | — | — | AUTO |
| A72 | 24 V interrupted during a call (also: more than 3 short 24 V dips in 24 h, including dips that made the relays click off and on; Details lists them) | Calls restart after the start-up wait; cooling waits its restarted compressor rest | — | AUTO; Reset after more than 3 in 24 h |
| A73 | 24 V low · new calls held / 24 V too low · all calls stopped | `low`: calls already running. `brownout`: nothing. | `low`: not blocked. `brownout`: held off until 24 V is back (`pf_hold`). | AUTO |
| E10 | Master relay fault | Nothing: thermostat calls stopped | **Blocked** | Installer |
| E11 | Relay sequencing fault | Nothing: thermostat calls stopped | **Blocked** | Installer |
| E12 | Heat output fault (kind as above) | `open`: cooling and fan. `no_response`: fan, plus cooling when the relay is `steering`. `short`/`welded`: nothing. | `short`/`welded`: **blocked**. `open`/`no_response`/K_C coil: **cannot heat**. | `open`/`no_response`: Reset. `short`: Reset, installer on the 2nd in 24 h. `welded`: installer. |
| E13 | Cooling output fault (kind `no_response`, naming `relay_coil` or `steering`, `short` or `welded`; no `open`: an open Y1 is found only by the equipment check or the `not cooling` alert) | `no_response`: heat, fan, frost. `short`/`welded`: nothing. | `short`/`welded`: **blocked**. Otherwise not blocked. | As E12 |
| E14 | Fan output fault (kind); also `Fan stopped responding during cooling` | Heat and frost; cooling held while G is faulted | Not blocked | Reset. The mid-cooling case clears by itself; Reset after 2 in 24 h. |
| E15 | Safety self-test failed | Nothing: thermostat calls stopped | Not blocked | Installer |
| E16 | Output check hardware fault | Nothing: thermostat calls stopped | **Status unknown** | Installer |
| E17 | Wiring short (too much current) | Nothing: thermostat calls stopped | **Blocked** | Installer |
| E18 | *(retired; not shown)* | — | — | — |
| E19 | Safety timer self-test failed | Nothing: thermostat calls stopped | Not blocked | Installer |
| E20 | Installer settings invalid | Nothing: thermostat calls stopped | Not blocked | Installer |
| E21 | Safe mode | Nothing: `Thermostat stopped` | Not blocked | Installer |
| E22 | Setup check failed (`No equipment seen with 24 V present` / `R and C may be swapped` / `Equipment check failed · <step>`) | Nothing: thermostat calls stopped; A60 still raised | Not blocked | Installer (re-run setup) |
| E23 | Wired terminals don't match the settings | Nothing: thermostat calls stopped | Not blocked | Installer |
| E24 | *(reserved for v2; not shown)* | — | — | — |
| E25 | Power-fail detector fault | Nothing: thermostat calls stopped | Not blocked; **blocked** if the AC sense is stuck "absent" (the card then is an alarm) | Reset; installer after 3 in 7 days |
| E26 | Relay contact closed while idle | Nothing: thermostat calls stopped | **Blocked** | Reset after the check passes; installer on the 2nd in 24 h |
| E27 | `<Terminal>` powered from outside the thermostat | Nothing: thermostat calls stopped. The named terminal **stays on**; the thermostat can't switch it off. | **Y1: blocked** (hardware won't join a backstop W1 call to a powered Y1; power v6.1). W1 or G: not blocked, unless the outside power trips a latch. | Installer, after the wiring is fixed and an idle check passes |
| E28 *(proposed number; firmware assigns it in control11.1)* | Relay driver fault (`F_KICK_ARB`) | **Nothing can switch**: thermostat calls stopped and no relay can operate | **Cannot heat** (the backstop needs a relay too) | Installer |

### 4.15 Slow systems (radiant, Sun Peaks)

- **Status:** `● Calling for heat`, with the second line `Slow system ·
  hours to warm`. Detail: `Radiant heat warms the room over several hours. A
  higher setting won't make it faster.`
- **Effect line when adjusting:** `Will call for heat. Rooms warm slowly,
  over hours.` No time-to-target is shown.
- **A large jump** (proposal: more than 2 °C above the room temperature in
  one adjustment) shows the slow-system note once, with no confirm.
- **Turning heat off:** `Heat demand off. Radiant floors keep giving off heat
  for a while.`
- **If the controller ends demand early** (a later predictive stop, a
  reserved reason in the control spec), the status line shows the actual
  call state with that reason, e.g. `○ Not calling · stopping early, floor
  still warm`. It never shows `Calling` while the output is off.
- **`A61 Heat call not warming the room`** is raised after the control spec's
  limit (6 h radiant, 45 min forced air): `The heat call has been on for 6 h
  and the room has not warmed. The plant may not be responding. Check the
  zone controller and heat source.`
- **Cooling not cooling the room** (proposed: A61 kind `cool`, the same M15
  plausibility row; firmware sets the limit in control11.1). Title `Cooling
  call not cooling the room`. Line 2: `The cooling call has been on for
  <time> and the room has not cooled.` Next step: `The cooling equipment may
  not be responding, or the Y1 wire may not be connected. Check the Y1 wire
  at both ends and the cooling equipment.` (Sun Peaks: `… check the Y1 wire
  and the zone controller.`) This is the only way an open Y1 shows up after
  setup; there is no `Y1 not connected` state (power v6.1). The call
  continues and keeps its word (`● Calling for cooling` means this
  thermostat's contact conducts, not that the wire reaches anything).

### 4.16 Condensation backstop (radiant cooling)

At Sun Peaks the mixing valve keeps the supply water above the dew point and
is the primary protection. The thermostat's backstop is a configurable
secondary. It **can** trip on humid days that the valve handles, and it trips
whenever its inputs are too old. It is treated as an alert so that repeats
are noticed, but nothing implies that something is broken.

```
┌────────────────────────────────────────┐
│ ⚠ Cooling held · condensation      A40 │
│   backstop                             │
│ Room 26.0°C, 64% RH: above the         │
│ condensation limit set for this floor, │
│ so the thermostat stopped its cooling  │
│ call. The mixing valve is the          │
│ protection; this is a rough check.     │
│ Cooling demand resumes when the        │
│ backstop clears. Tell the admin if     │
│ this repeats.                          │
│ Since 15:20                            │
│ Sent · not confirmed by Home Assistant │
│ [ Details ]                    [ OK ]  │
└────────────────────────────────────────┘
```

- **Status line while active:** `⏸ Cooling held · condensation backstop`.
- **Stale or missing humidity or surface input** with the backstop enabled:
  `⏸ Cooling held · humidity reading too old`, plus A41.
- **No override:** neither A40 nor A41 can be overridden from the screen or
  HA. Heating is never affected.
- **The UI never says surfaces are safe or dry**, and never presents the
  backstop as protection against condensation (control-spec §4). It reports
  only whether the backstop is holding the call. There is no `Protected`, no
  `Condensation prevented` and no green tick for the backstop, on the device,
  in setup or in HA. Setup describes it as `A rough check from room air; it
  can't see the floor surface. The mixing valve is the protection.`
- **Thresholds and margins** are the control spec's. Details shows the inputs
  used (temperature, RH, their sources and ages) and the configured limit.

### 4.17 Alerts: persistence and freeze risk

**Model** (applies to every ⚠ above):

| Property | Rule |
|---|---|
| Persistent | Stored across restarts and power loss. Shown on Home and at every wake until the condition clears. |
| Acknowledge | `OK` collapses the full card to a Home banner. It does **not** clear an active condition. The roles that may acknowledge are in control-spec §5.3. |
| Cleared | When the condition clears, the banner becomes `Resolved 16:40` for the next wake, then moves to Settings › Alerts history. |
| Times | The start and clear times as recorded by the device. Before the clock syncs, `since restart` / `N min ago`, back-filled with clock times after sync (§4.5). No predictions. |
| Reporting to HA | Exactly one word, from control-spec `report`. "Reported" is used only with the HA acknowledgement, and the acknowledgement never means a person saw it. Cards may shorten "Home Assistant" to "HA". Never claims that a person was notified ("Stefan was told"). |
| Push (ntfy) | A separate line from `push`, only if ntfy is on (§4.8.1): `Pushed by ntfy at 14:05` / `ntfy push failed · will retry` / `ntfy push waiting`. It never changes the HA word. |
| Actionable | Every alert states what the device did, what still works, the backstop state (E-codes), and one concrete next step. |
| Wake | Active alerts allow approach-wake at night (§3.3), **except info alerts** (A30, A31, A64 `drift`, A65, A66, A69), which wait for the next ordinary wake (rule 36). |
| Repeated restarts | `Restarted 3 times in 30 min` (alert A50), with the last reset reason. |

| `report` | Word |
|---|---|
| `not_sent` | `Not reported` |
| `sent` | `Sent · not confirmed by Home Assistant` |
| `ha_acknowledged` | `Reported to Home Assistant at 14:05` |

**Low room temperature / frost protection (A60).** One code has two
triggers:

- the room has been below the cold limit for 5 min (`a60_limit_c`,
  **default 7 °C / 45 °F**, range 5–15 °C, set on the device by an admin or
  the installer; it clears 1 °C / 2 °F above the limit);
- the thermostat's frost floor (control-spec §2.6; **default 5 °C / 41 °F**,
  admin-set, §4.7.2) is calling for heat while the mode is Off, Cool or Fan.

```
┌────────────────────────────────────────┐
│ ⚠ Room is cold: 4.5°C              A60 │
│ Mode is Off. Frost protection is       │  ← actual call word and
│ calling for heat until the room        │  ← and why it is calling
│ reaches 5.5°C.                         │
│ The house may be losing heat faster    │
│ than it is being heated, or the        │
│ heating isn't responding. Check the    │
│ heating system.                        │
│ Frost backstop still armed.            │  ← live backstop line
│ Since 02:40                            │
│ Reported to Home Assistant at 02:41    │
│ [ Details ]                    [ OK ]  │
└────────────────────────────────────────┘
```

**Line 2 always gives the real call state and its reason**, one of the
following, and the card's backstop line is always the live one (§4.1),
never written into line 2:

- `Calling for heat.` (mode Heat; `out[W1] = on_confirmed`)
- `Mode is Off. Frost protection is calling for heat…`
- `Not calling for heat: safe mode (E21).`
- `Not calling for heat: output fault (E10, E11, E17, E26, E27).`
- `Not calling for heat: no valid temperature (A10).`
- `Not calling for heat: heat output fault (E12).`
- `Not calling for heat: setup not finished (E22 or commissioning).`
- `Not calling for heat: thermostat frost protection is off. [ Turn heat
  on ]`
- `Not calling for heat: 24 V too low (A73).`
- `Heat output state unknown (E16).` (never `not calling`: it isn't known)

When the backstop is calling, the A60 card adds `Frost backstop calling for
heat`. A62 follows.

A cooling or fan fault of kind `open` or `no_response`, or an intermittent G
short, does not stop frost heat (control-spec §5.3).

- **In Cool mode**, frost protection first holds cooling (`⏸ Cooling held ·
  frost protection`), then calls for heat. Fan mode keeps calling for fan.
- **HA** shows `hvac_mode` off with `hvac_action` heating, `call_reason`
  `frost`, and the `frost protection active` binary sensor. The screen never
  shows `Heat` mode while frost protection runs. When only the backstop
  calls, HA shows `call_reason` `backstop` and the backstop binary sensor,
  not the frost protection sensor.

**Limits of the device**, stated in Details and the docs:

```
Frost protection in three layers:
1. This thermostat's frost setting (5°C) - needs the thermostat running
   with a temperature reading.
2. The frost backstop (about 3°C at its own sensor) - a separate circuit
   in this thermostat. Works even if the software stops. Can't heat
   without 24 V power (it doesn't run on the backup cell), if the heat
   wire or a relay contact is shorted or stuck, if the heat wire is open,
   if its relay check hasn't passed, or if the installer's disable jumper
   is fitted.
3. Home Assistant alerts if this thermostat goes offline or an
   independent sensor reads cold - needs Home Assistant, the network
   and the internet. A thermostat that is off or offline can't send its
   own alerts or phone pushes.
None of these can heat the house if the heating plant itself fails.
```

Never use `guaranteed`, `freeze-proof` or `protected`. The Sun Peaks site
recovery instruction (manual R–W switch at the zone controller) goes in
Details as a site-configured line (§4.18).

### 4.18 Home Assistant notification texts (integration-owned alerts)

These come from the HA integration (control-spec §7.5), not from the
thermostat, so they work when the thermostat can't speak. UX owns the
words.

**Thresholds** (configurable in the integration's options, lead ruling):

| Setting | Default | Range |
|---|---|---|
| Offline after | 15 min | 5–120 min |
| Cold at | 7 °C | Configurable |
| Cold clears at | Cold threshold + 1 °C | — |
| Cold sensor lost after | 60 min | — |

**Titles match the on-screen alert titles**, so the same event reads the same
everywhere. Thermostat alerts forwarded by HA and pushed by ntfy (§4.8.1) use
the card title, code, line 2, device name and start time:

```
⚠ Frost backstop called for heat (A62) · Bedroom 2
Its own sensor fell below about 3°C, so the backup frost circuit called
for heat.
Since 02:10 · still calling
```

**Offline** (`binary_sensor.<name>_offline`):

```
⚠ Thermostat offline · Bedroom 2
Home Assistant hasn't heard from this thermostat since 02:14 (15 min).
It may have lost power, Wi-Fi or its network: Home Assistant can't tell
which. Its state, including whether it or its frost backstop is calling
for heat, is unknown. If it lost 24 V power, its frost backstop can't run
either. It can't send its own alerts or phone pushes while offline.
<site recovery line, if configured>
```

- The text never says the backstop is running or that the room is safe.
- **Site recovery line** (optional, set by the admin in the integration's
  options), e.g. Sun Peaks: `If the room is getting cold: at the zone
  controller, switch zone 3's manual R–W switch to ON. Turn it off again
  when the thermostat is back.`

**Offline, cleared:**

```
✓ Thermostat back online · Bedroom 2
Offline for 2 h 5 min (02:14–04:19).
While offline: power was lost (A21) · it restarted repeatedly (A50) ·
the frost backstop called for heat (A62).
```

- The `While offline:` part lists only the alerts that arrived on reconnect
  among A21, A50 and A62. With none, it reads `No power cut, restart or
  frost backstop call was reported.`

**Cold** (`binary_sensor.<zone>_cold`):

```
⚠ Room is cold: 6.5°C · Bedroom 2
An independent sensor (Bedroom 2 H&T) reads below 7°C.
Thermostat: <Calling for heat | Off · frost protection 5°C | offline
since 02:14 · state unknown>.
Check the heating system.
<site recovery line, if configured>
```

- The thermostat line is the thermostat's own status word (§4.0) if it is
  connected, or `offline since <t> · state unknown` if not. A last-known
  word is never shown as current. It is never inferred.
- **Cleared:** `✓ Room warming again: 8.1°C · Bedroom 2 · was cold for 3 h
  10 min.`

**Cold sensor lost** (`binary_sensor.<zone>_cold_sensor_lost`):

```
⚠ Cold-check sensor not heard · Bedroom 2
Home Assistant hasn't heard from Bedroom 2 H&T for over 60 min, so it
can't check this room for cold. Check the sensor's battery and range.
```

**Not independent.** The integration's setup page and the `What is this?`
text on these alerts say: `These alerts need Home Assistant, your network
and its internet connection to be working. They don't replace someone
checking an unoccupied house in winter.`

---

## 5. Physical interaction

**Decision (Stefan, 2026-12-10): touch only.** There is no dial, ring or
physical up/down buttons. A recessed **reset button** exists for PIN
recovery only.

| Concern | How touch-only handles it |
|---|---|
| Not usable by feel | Large fixed targets in fixed places: `[−]` bottom left and `[+]` bottom right of the setpoint box, the fan shortcut bottom right. Nothing moves between screens. |
| Gloves and cold hands (Sun Peaks) | ≥ 12 mm primary targets. Touch sensitivity is to be tuned for thin gloves on the prototype; thick ski gloves are not expected to work (Q8). |
| Accidental touches | The first touch on a dark screen only wakes it. Swipes do nothing on Home. A hold-repeat needs 0.5 s. |
| Children | An optional `Display › Lock` (admin): `+`/`−` and Mode need a 2 s hold, shown as `Hold to change`. Alerts can still be read. |
| No tactile confirmation | A visible change within 100 ms (target highlight). The relay click confirms a call change; the UI adds no beep of its own (§3.1). |
| Wet or dirty screen | Matte cover; palm rejection (large-area touches ignored). |

**Recessed reset button** (control-spec §2.7; reachable by the installer
only, §2.3). It has **one function in v1: clearing both PINs**. It doesn't
wake the screen, restart the device, factory-reset, or touch any output or
the backstop. A press outside the window below does nothing and shows
nothing.

Firmware accepts it only if all of these hold:

1. 24 VAC is present (an installed, powered unit);
2. the press starts within **120 s** of boot;
3. it is held **continuously for 10 s** (any release restarts the count).

Screens. During the first 120 s after boot, a press shows:

```
┌────────────────────────────────────────┐
│ Reset PINs?                            │
│                                        │
│ Keep holding the reset button.         │
│                                        │
│ ━━━━━━━━━━━━━━━━━━━━━━━──────── 7 s    │
│                                        │
│ This clears the admin and installer    │
│ PINs. Settings, Home Assistant pairing │
│ and alerts are kept.                   │
│                                        │
│ Release to cancel.                     │
└────────────────────────────────────────┘
```

- Release before 10 s: `Cancelled · nothing changed` for 3 s, then back.
- Press after 120 s: nothing on screen. The installer guide says `Restart
  the thermostat (remove it from the wall plate and put it back), then hold
  the button within 2 minutes.`
- No 24 VAC (bench `dc_injected`): `Reset button works only on an installed
  thermostat with 24 V.`
- After 10 s: `PINs cleared`. The next installer screen forces a new
  installer PIN (`Set a new installer PIN`); the admin PIN is set again
  from there or `Later`. A67 is raised (§4.14) and sent to HA and ntfy.

It never changes the mode or setpoint.

---

## 6. Draft project UX guidelines

1. **Measured, requested and call are always visually distinct.**
   - Measured: the biggest number, unboxed, with its source, in the top band.
   - Requested: boxed, with a verb, in the middle band.
   - Call: the bottom band, with an icon and a fixed word.
2. **Never claim equipment is running.**
   - Status words describe what this thermostat is calling for.
   - `Calling for …` is used only when this thermostat's read-back confirms
     its own call (its relay conducts with 24 V present).
   - Unconfirmed wording exists only on the bench.
   - Detail text says what the device can't see.
3. **Only real times.** Countdowns are shown only for the thermostat's own
   timers, and alert times are recorded times. No plant delays and no
   time-to-target.
4. **Waiting, Ending, Held.**
   - A timer hold before a call is **Waiting**.
   - A timer hold keeping a call on is **Ending**.
   - A condition hold is **Held**, with its reason and no time.
5. **Control first.** Nothing on screen delays or refuses a call.
6. **Dark when nobody is there (unless always-on is chosen); static when
   lit.** Redraw on change only. Brightness stays within the heat limit at
   the sensor and under the power caps (§3.4a).
7. **The first touch on a dark screen only wakes it.**
8. **Words and icons, never colour alone.**
9. **Sizes, measured on the glass:**
   - glance cap height ≥ 12 mm, primary ≥ 6 mm, secondary ≥ 2.5 mm, and
     nothing smaller than 2 mm;
   - targets ≥ 9 mm (≥ 12 mm for `+`/`−` and Fan), with ≥ 2 mm gaps and
     ≥ 3 mm clear of the corners.
10. **No gesture-only actions** for user tasks.
11. **The profile drives content.**
    - Hide what isn't configured: no G means no fan anywhere, HA included.
    - Explain what is configured but unavailable.
    - Where G exists, the fan is one tap from Home.
12. **Show staleness.** A value past its threshold shows `—`, not the last
    value.
13. **Alerts persist and are actionable.** Each says what happened, what the
    device did, what still works, the next step, since when, and whether it
    was reported. OK hides the card; only the condition clearing resolves it.
14. **Don't over-promise.** No claims of freeze protection, condensation
    safety or notification delivery beyond what the device has done. Never
    `guaranteed`, `freeze-proof`, `protected` or `delivered`.
15. **Works without Wi-Fi or Home Assistant.** Offline is information, not
    an error.
16. **Installer-attested versus sensed.** Wiring and the power source show who
    said so. Voltage never names a wire.
17. **Units are a site setting** (°C in 0.5 steps, °F in 1 steps), set by the
    installer.
18. **Night-safe.** The screen never lights a dark room on its own, except to
    show an active alert to someone who approached.
19. **Slow systems set expectations** (radiant): say the system is slow and
    that a higher setting won't speed it up.
20. **Changes are attributed** by origin and role.
21. **Three roles, named consistently: user, admin, installer.**
    - Frost settings need admin or installer; wiring needs the installer.
    - Locked controls are visible, read-only, and name the role that can
      change them.
    - Never write "owner".
22. **Power is shown, not narrated.**
    - Home shows power only when it changes what the user sees: the
      `24 V low` hold, power alerts and `Bench power`.
    - The hold-up is diagnostic only: never a status word or a wait reason.
23. **Evidence labels.** UX reviews state whether they inspected a mockup, a
    firmware screenshot, prototype photos or video, or a person using it.
    Legibility, glare, touch and tactility are confirmed only on hardware.
24. **"Reported" means the Home Assistant integration acknowledged it.**
    - Writing to the socket is `Sent · not confirmed by Home Assistant`.
    - No session is `Not reported`.
    - A push accepted by an ntfy server is `Pushed by ntfy`, on its own line.
    - Neither means a person saw it.
25. **Off is honest about frost.** Off shows whether the thermostat's frost
    protection is armed, calling or off, and the frost backstop's live line
    (§4.1).
26. **The UI renders the shared state map and derives nothing.** Words map
    one-to-one from control-spec signals (§8). A state without a word is a
    finding, not something the UI invents.
27. **Some faults only a person can see.** Where the device can't detect a
    wiring error (swapped W/Y at the furnace), setup offers a person-at-the-
    equipment check. The result, or the fact that it was skipped, is stored
    and shown.
28. **No clock, no clock face.** Until time syncs, show no time of day, use
    relative times, and pause the schedule visibly.
29. **Bounds are said as bounds.**
    - A value the device knows only as a limit (an outage length) reads
      `up to`.
    - One shared bound is shown once for the group it covers.
    - Unknown times stay unknown (`time of the call unknown`).
30. **A protective stop is immediate and says so.** Stop, an abort or an
    unexpected result in a check turns the output off at once and reads
    `Stopped at once · protective stop`, never `Ending`. Restart protection
    is still shown as a countdown.
31. **Claims are about calls.**
    - Fan, cooling and heat words say what the thermostat called and
      confirmed (`fan call confirmed`), never that equipment runs (`fan
      running`, `blower on`).
    - Protections the thermostat can't verify (the condensation backstop) are
      never described as guarantees.
32. **The frost backstop is always accounted for.**
    - When it calls, it is on Home in every state.
    - Every all-off screen and E-code card carries its **live** line
      (§4.1): armed, calling, testing, blocked (with the reason), faulted
      (with the kind), no power, disabled by the jumper or unknown. No
      screen, card or notification hard-codes `still armed`; `armed` is
      said only while the hardware reads `armed`.
    - It is never merged into the thermostat's own heat word.
    - It is never described as something the user can turn off. Only the
      installer jumper disables it, and that is a persistent warning that
      can't be acknowledged away.
33. **Limits are refused visibly, not clamped silently.** Steps beyond a hard
    limit (the frost floor) are greyed out, and a tap explains why.
34. **Notifications use the screen's words.** HA and ntfy notification titles
    are the on-screen alert titles and codes, so one event reads the same
    everywhere.
35. **Limits on the screen itself are shown, not hidden.** When a power cap
    limits brightness, the brightness control marks the cap and says why.
    Under any cap, text is rendered high-contrast: no essential information
    in mid-grey.
36. **Info alerts don't light the room.** Info alerts (setup reminders,
    clock, push failures, drift) never trigger an approach-wake
    at night and never wake the screen by themselves; they appear on the
    next ordinary wake.
37. **Say where a value was measured.** A temperature the device doesn't
    know in room air (the frost backstop's own sensor) is labelled `at its
    own sensor` and is never presented as the room temperature.
38. **Calls stopped is not outputs off.** Words come from the thermostat's
    intent and the confirmed terminal state, never from the raw request or
    the hardware permission alone.
    - When firmware stops its calls, say `Thermostat calls stopped`. Never
      `All outputs off`.
    - Any configured terminal not confirmed off is listed after it:
      `Not confirmed off: W1 (frost backstop calling)`, `Y1 (powered from
      outside)`, `all outputs (state unknown)`.
    - `state unknown` withdraws every earlier word; nothing is held over.
39. **Offline is unknown, not off.** Home Assistant shows a thermostat it
    can't reach as offline with its state unknown. Last-known values carry
    their time and are never shown as current; offline is never worded as
    `no power`, `armed`, `off` or `calling`. A thermostat that is off or
    offline can't send its own alerts or pushes, and no text implies it
    can.

---

## 7. Open questions for Stefan

Stefan has not answered these yet. **Each one has a default that this
document uses until he does** (lead, ux8 brief); the default is marked as
such and is not a decision.

Decided (removed from the list):

| Earlier Q (v6/v7 numbering) | Decision |
|---|---|
| v6 Q10 | Touch only |
| v6 Q12 | Square, about 3.5–4" |
| v6 Q18 | Frost 5 °C at both sites; guests can't change it (admin-only) |
| v7 Q19 | Equipment check reminder: A66, raised after a skip or a voiding configuration change; acknowledging hides it from Home for 30 days, then it returns (control-spec §2.7) |
| v6 Q20 | No HA package: acknowledgement is built into the integration |
| v6 Q21 | C direct at Mercer Island; adapter in v2 |
| v6 Q22, Q23 | Adapter questions moved to v2 |
| v8 Q16 | Device low-temperature alert limit (A60): control-spec v11 default 7 °C / 45 °F, range 5–15 °C, set by an admin or the installer (§4.7.2) |

| # | Question | Default until Stefan answers |
|---|---|---|
| 1 | **Auto (heat/cool) mode** in v1? | Not offered in v1. |
| 2 | **Fan-only at Mercer Island:** until stopped, or a timer (1 h / 4 h)? Fan-with-heat or fan-with-cooling ever wanted? | Until stopped, with `1 h` / `4 h` offered; fan-with-heat as configured by the installer (off). |
| 3 | **Mounting:** keep the Nest location? Size of the marks and holes to cover? Mount height? Near a window, heat source or bedroom door? | Same location; face 85–100 mm square; height as found. |
| 4 | **Schedule:** none (HA does it), or the minimal night setback (§4.5)? | Night setback available, off by default. |
| 5 | **Updates:** automatic when allowed, or only on tap? | Tap to install; download automatic. |
| 6 | **Wake:** should walking past light the screen, or only a hand or touch? | Far-field approach by day, none at night. |
| 7 | **Wi-Fi setup** from a phone (QR or BLE), keyboard fallback? | Phone first, keyboard fallback. |
| 8 | **Gloves at Sun Peaks:** is bare-hand or thin-glove use enough? | Thin gloves; ski gloves not supported. |
| 9 | **Guests (Sun Peaks):** setpoint limits? Reset after a stay? Languages? | Installer setpoint limits; no reset; English only. |
| 10 | **PINs:** who holds the admin PIN at each site? Installer PIN Stefan's alone? Child lock at Mercer Island? | Stefan holds both PINs at both sites; child lock off. |
| 11 | **Always-on:** default `Off` until the bench measures screen heat, then `Daytime` or `Always`? AMOLED for night digits? | `Off` until bench TH2; IPS panel. |
| 12 | **Units at Mercer Island:** °F? | °F at Mercer Island, °C at Sun Peaks. |
| 13 | **Sun Peaks radiant type:** slab, thin floor or panels? Floor sensor? | Slab; no floor sensor (slowest case). |
| 14 | **Sun Peaks mount locations:** sun, fireplace, entry drafts, boot area? | Existing locations; checked at install. |
| 15 | **Who gets notifications** (Stefan's phone, a property manager)? Through HA, ntfy, or both? | Stefan, through HA; ntfy off. |
| 16 | *(Decided: see above.)* | — |
| 17 | **Site recovery line** for the HA offline and cold notifications at Sun Peaks: is the zone controller's manual R–W switch the right instruction, and who may operate it? | No line until confirmed. |
| 18 | **Site contact line** on installer-class fault cards (e.g. `Call Stefan`), per site? | `Contact the installer` with no name. |
| 19 | **ntfy:** self-hosted server or ntfy.sh with an access token? Which alerts? | Off. When on: a self-hosted server or a token, Send `Warnings and faults`. |
| 20 | **Clock after a power cut:** if nobody changed anything since the restart, apply the night setting as soon as the clock syncs? | Yes (UX and firmware both propose it; control-spec Q-S1 still open). |

---

## 8. Mapping onto control-spec §2 (shared state map)

`control-spec.md` v11, §1.4, §2 (including the §2.11 layers and wording
rules), §3.5, §5.3, §5.4 and §7.2–7.6 (hw-firmware, `docs/gate1` @
`898a4fd`), is the single state map and alert table. The UI renders these
signals and derives nothing (rule 26).

- Every value below has exactly one UI rendering.
- `—` means "nothing shown", by design.
- A spec value missing here, or a word here without a spec value, is a
  finding.
- **Layers (§2.11).** Status words come from `call[ch]` (intent) and
  `out[ch]` (confirmed terminal) only. `req[ch]` and `perm[ch]` are not
  rendered as status: they appear only in Settings › Diagnostics (installer)
  as `Request: on/off` and `Hardware: allowed / gated (<reason>) / blocked
  (<latch>)`. HA exposes them as diagnostic attributes, never as state.
- **Wording rule 2.** The spec allows "All outputs off" when every
  configured terminal is confirmed off. UX doesn't use it at all (rule 38):
  every case reads `Thermostat calls stopped`, with a `Not confirmed off:`
  line when one applies. This is stricter than the spec, never looser.

### 8.1 Top-level signals (§2.1)

| Signal | Value | UI |
|---|---|---|
| `profile` | `direct` | Mercer Island wording: "calling the furnace / heat pump / fan". Compressor timers shown (§4.11). |
| | `demand` | Sun Peaks wording: "demand sent to the zone controller". No compressor timers. |
| `delivery` | `forced_air` | — |
| | `radiant` | Second line `Slow system · hours to warm` under heat and cool call words; §4.15 notes |
| `power_source` | `c_direct` | Settings › Power `Powered by C wire` |
| | `dc_injected` (bench) | `Bench power` chip on Home and in Settings › Power |
| | `c_adapter` | Reserved for v2: no rendering in v1 |
| `terminals` | W1 / Y1 / G present | Heat / Cool / Fan mode shown. Absent → hidden everywhere, HA included. |
| `mode` | `off` / `heat` / `cool` / `fan` | Mode chip `OFF` / `HEAT` / `COOL` / `FAN`. Off line per §8.6. |
| `control` | `normal` | — |
| | `safe_mode` | E21 card. Home `Thermostat stopped · safe mode · thermostat calls stopped`, the not-confirmed-off line if any, and the live backstop line (§4.1). Setpoint and mode controls are disabled with the reason. |
| | `commissioning` | Setup screens (§4.7). Home and HA `⚙ Setup in progress · thermostat calls stopped`, or `⚙ Setup needs finishing · thermostat calls stopped` after a configuration change; live backstop line. |
| `power` | §8.5 | |
| `holdup` | `charging` / `ready` / `hot` / `degraded` / `disabled` | **Diagnostic only**: Settings › Power › Diagnostics (§4.12). Never on Home. Alerts A23 and A24 only. |
| `CHG_INH_HW` cross-check (§1.4) | agrees / `F_CHG_INH_HW` | Diagnostics `Charge pause circuit: OK` / `fault (A25)`; A25 kind `stuck_inhibit` / `stuck_allow` |
| Backlight cap (§1.4) | none / 50 % (2–3 coils) / 30 % (4 coils, cell `ready`) / 25 % (4 coils, charging) / 20 % (AC_FAIL) | Brightness control marks the cap with its reason (§3.4a); Home shows nothing |
| Governor disabled (installer diagnostic) | persisted flag | Diagnostics `Brightness power limit off (installer test)` in amber |
| `commissioning_check_due` | `true` / `false` | A66 while true (§4.7.1); Settings dot; HA `binary_sensor` equipment check due |
| `pin_lockout` (device-local; HA sees `active` only) | per PIN `{locked_until, failures}` | Lockout screen with the remaining time, never the count (§4.7); HA shows `PIN entry locked` while active; A68 (warning) at 10 |
| `ntfy` | `off` / `ok` / `failing{reason}` + `last_sent_at`, `last_error_at`, `last_error` | Settings › Notifications status lines (§4.8.1); A69 |
| `capabilities.frost_backstop` | `present`, `on_c`, `off_c`, `tol_k`, `confirm_c`, `at`, `room_air_known`, `on_c_room`, `off_c_room` | Settings › Frost thresholds `about 3°C` / `about 5°C` `at its own sensor` while `room_air_known` is false (the `_room` fields are null then and are never shown); after TH3 `about <on_c_room>°C in the room` (§4.7.2) |
| `capabilities.a60_limit_c` | 7.0 (5–15 °C) | Settings › Frost `Alert if the room stays below 7°C for 5 min` (admin or installer, §4.7.2); A60 trigger |
| `capabilities` frost limits | `FROST_SP_MIN` 5.0 °C, max 12 °C | Frost setpoint range; 41–53 °F (§4.7.2) |
| `ac` | `ok` | Settings › Power `24 V OK` |
| | `low` (< 18.7 VAC; back to `ok` above 19.2 VAC) | Settings › Power `24 V low`. New calls `⏸ <Channel> held · 24 V low` (`R_LOW_AC`, no countdown). A73 `low` after 60 s. |
| | `absent` | Not rendered by itself: `power` governs (§8.5) |
| | `unknown` (bench) | Settings › Power `No 24 V reference (bench)`. Calls render as `… call sent · can't confirm`. |
| `time` | `unknown` | No clock shown; relative times; `Night setting paused · clock not set` (if enabled); A31 after 10 min (§4.5) |
| | `synced` | Clock shown, stamps back-filled, schedule evaluated |
| `frost` | `disabled` / `armed` / `active` (+ `setpoint`, floor) | §8.6. Floor and setpoint in §4.7.2. |
| `frost_backstop` | §8.6a | |
| `call[ch]` | §8.2 | |
| `out[ch]` | §8.4 | |
| `hold[ch]` | §8.2, §8.3 | |
| `source` | `fresh` | `Hall · now` / `Bedroom · 6 min` |
| | `stale` | Amber age `Bedroom · 32 min ⚠` |
| | `fallback` | `Using Hall — Bedroom not heard since 13:30` |
| | `none` | Measured `—`, plus A10 |
| `ota` | §8.5 | |
| `alerts[]` | §8.7 | |
| `ha_link` | §8.7 | |
| `last_change.origin` | `local` | — (with a non-user role, see `role`) |
| | `ha` | `Set to 20° by Home Assistant at 14:05` (next wake); frost changes `… by Home Assistant (admin) …` |
| | `frost` | `Heat call started by frost protection at 02:40` (detail) |
| | `schedule` | `Set to 17° by the night setting at 22:00` (detail; Home shows `Night setting until 06:30`) |
| | `installer` | `Changed by installer at 09:12` |
| `last_change.role` | `user` / `admin` / `installer` | `… by admin` / `… by installer` in attributions and History; `user` is not named |
| `preview(mode', sp')` | result | Effect line (§4.2) and Mode reason line (§4.3). Words per §8.2 in the future tense (`Will call for heat`, `Cooling call can start in about 4 min`, `Cooling would be held · frost backstop calling`). |

### 8.2 `call[ch]` (§2.2) with `hold[ch]`

| `call` | `hold` | UI status word |
|---|---|---|
| `NOT_CALLING` | none | `○ Not calling · at 20°` (or the Off line if `mode = off`) |
| `WAITING` | timer, `remaining_s` | `◔ Waiting · cooling call in about 4 min` (+ reason detail, §8.3) |
| `HELD` | condition, reason (+ longest timer as secondary) | `⏸ <Channel> held · <reason word>` (§8.3); the timer goes in the detail only |
| `CALLING` | none | Word per `out[ch]` (§8.4) |
| `ENDING` | timer, `remaining_s` | `◔ Ending · heat call ends in about 2 min` |
| `FAULTED` | — | `<Channel> unavailable · <fault title>`, plus its E-code (§4.14) |

### 8.3 Hold reasons → words (control-spec §3.5)

| Reason | Kind | Word | Alert |
|---|---|---|---|
| `R_NOT_READY` | condition | `⏸ <Channel> held · starting up` (boot self-test; ARM not yet set). In safe mode or setup the `control` line replaces it (§8.1). | — |
| `R_FAULT` | condition | `<Channel> unavailable · <fault title>` | the fault's E-code |
| `R_LOW_AC` | condition | `⏸ <Channel> held · 24 V low` (also in `brownout`) | A73 `low` after 60 s; A73 `brownout` |
| `R_OTHER_ON` | condition | `⏸ <Channel> held · waiting for <other> call to end` | — |
| `R_NO_TEMP` | condition | `⏸ <Channel> held · no temperature reading` | A10 |
| `R_DP_RISK` | condition | `⏸ Cooling held · condensation backstop` | A40 |
| `R_DP_INPUT` | condition | `⏸ Cooling held · humidity reading too old` | A41 |
| `R_FROST` | condition | Cooling: `⏸ Cooling held · frost protection`. W1 calling for frost: `● Calling for heat (frost protection)`. | A60 |
| `R_FAN_FAULT` | condition | `⏸ Cooling held · fan not responding` | E14 `no_response` |
| `R_READBACK` | condition | `⏸ Cooling held · output check fault` | E16 |
| `R_BACKSTOP` | condition (no time) | `⏸ Cooling held · frost backstop calling` | A62 |
| `R_FAN_FIRST` | sequence (≤ 2 s) | `◔ Waiting · fan starts first` (no countdown; transient) | — |
| `R_BOOT` | timer | Waiting detail `After restart` | — |
| `R_MIN_OFF` | timer | Waiting detail `Compressor rest` (Y1), `Furnace rest` (W1), `Minimum off time` (demand); after an `ac_gap`, `restarted after a 24 V interruption` | — |
| `R_CHANGEOVER` | timer | Waiting detail `Switching heat/cool` | — |
| `R_CYCLES` | timer | Waiting detail `Too many starts this hour (protects the compressor)` | — |
| Ending timers (`Y_MIN_RUN`, `W_MIN_RUN`, `D_MIN_ON`, `FAN_OVERRUN`) | timer | Ending detail `Minimum run`, `Minimum on time`, `Fan overrun` | — |
| `R_PREDICTIVE_STOP` | reserved | `○ Not calling · stopping early, floor still warm` | — |
| Daily self-test hold (≤ 0.2 s; no reason code) | — | — (not shown; the previous word holds) | — |

`R_ADAPTER_CHECK` and `R_RECHECK` are reserved for v2 and have no v1
wording.

### 8.4 `out[ch]` (§2.3)

| `out` | UI |
|---|---|
| `on_confirmed` | `● Calling for heat / cooling / fan` |
| `on_unconfirmed` (bench only) | `◌ Heat call sent · can't confirm`; A70 card after 10 min |
| `faulted` | `<Channel> unavailable · <fault title>` → E10–E26 per kind (§4.14) |
| `open` | `<Channel> unavailable · <Channel> not connected` (E12 / E14 `open`; W1 and G only. `out[Y1]` never reads `open`: power v6.1) |
| `off_confirmed` | — (the call word comes from `call`) |
| `off_no_ac` | `⚠ No 24 V detected`; A71 after 60 s (bench). During a ride-through or `brownout`: nothing extra (§3.7). |
| `settling` | The previous word is held, bounded (E16 after `T_SETTLE_MAX`). Also during a `RAIL_DROP` re-sequence (§8.5). |
| `external` | `⚠ <Channel> powered from outside` and the E27 card (§4.14); every other channel `unavailable · E27`; `Not confirmed off: <terminal> (powered from outside)` |
| `unknown` | `? <Channel> output state unknown` on every channel together with the backstop's `unknown`; earlier words withdrawn (E16) |
| `not_present` | Hidden |

W1 conducting because of the backstop is not shown through `out[W1]` or
`call[W1]`; `frost_backstop` renders it (§8.6a).

### 8.5 `power` (§2.4) and `ota` (§2.5)

| `power` | UI |
|---|---|
| `dc_injected` | `Bench power` chip on Home and in Settings › Power |
| `c_ok` | Settings › Power `Powered by C wire` |
| `ride_through` | Display unchanged except the backlight is capped at 20 %. Afterwards a `power dip` History entry and the Y1 compressor-rest wait (§3.7). |
| `RAIL_DROP` (dip > about 76 ms at full load; no reset) | No screen reset and no new screen. Relays click off and back on; affected channels hold their word via `out = settling` while hardware re-sequences; the backstop may briefly read `armed` (not shown on Home). History `Power dip · relays dropped and restarted`. Counted toward A72 (more than 3 dips in 24 h); **no alert of its own** (lead ruling Q-K5). |
| `ac_gap{t, source}` (event) | No screen change at the event. History `24 V interruption (gap / power-fail / trip)`. Y1 `WAITING (R_MIN_OFF)` with the restarted countdown. A72 for `trip`, or after more than 3 dips in 24 h. `pf` follows A21/E25. |
| `brownout` | Screen normal, backlight ≤ 20 %. Every channel with demand `⏸ … held · 24 V low`. A73 `brownout` card. `frost_backstop = blocked{pf_hold}` until 24 V has been back ≥ 1 s at ≥ 19.2 VAC. Recovery without a reboot: boot-rule waits as `◔ Waiting · … after restart`. |
| `shutdown` | Backlight off. A21 is published once, only if HA was already connected; otherwise at the next boot. |
| `dark` | Nothing (no UI is possible); A21 at the next boot |

After `shutdown` or `dark`: the boot screen `Starting · calls wait for safety
checks`, then Home with Waiting `After restart` and the A21 card (§3.7).

| `ota` | UI (§4.13) |
|---|---|
| `idle` | `Up to date · <ver>` |
| `downloading(pct)` | `Downloading update <pct>%. Calls continue.` |
| `ready_wait_idle` | `Update ready · installs when nothing is waiting`. Details: a call or an ending call, waiting or held demand (`R_BACKSTOP` included), frost, fan overrun, setup, the daily self-test, or the frost backstop calling. |
| `restarting` | Full-screen `Installing update…` |
| `verifying` | `Checking update…` |
| `rolled_back(ver)` | A30 card `Restored version <ver>` |
| Blocked (`ride_through`, `brownout`, `shutdown`, safe mode, installer-class fault) | `Updates paused · <reason>` |

### 8.6 Off, frost and safe mode (§2.6)

| State | Home / status line | Alert |
|---|---|---|
| `mode = off`, `frost = disabled` | `Off · frost protection off`, with the backstop line (§8.6a) | — (A63 if the jumper is fitted) |
| `mode = off`, `frost = armed` | `Off · frost protection 5°C` (device unit; °C stored, shown in 0.5 °C / 1 °F steps) | — |
| `mode = off`, `frost = active`, W1 `on_confirmed` | `● Off · calling for heat (frost protection)` | A60 |
| `mode = off`, `frost = active`, W1 `on_unconfirmed` (bench only) | `◌ Off · heat call sent (frost protection) · can't confirm` | A60 (+ A70 after 10 min) |
| `mode = cool` / `fan`, `frost = active` | Cooling `⏸ Cooling held · frost protection`; the fan keeps its word; second line `● Calling for heat (frost protection)` | A60 |
| `control = safe_mode` (any mode) | `Thermostat stopped · safe mode · thermostat calls stopped`, with the live backstop line | E21 |
| All-scope fault | `Thermostat stopped · <fault> · thermostat calls stopped`, the not-confirmed-off line if any, and the live backstop line (§4.1 table). Never `All outputs off`. | the E-code |
| `power = brownout` | Per-channel `24 V low` holds; `Frost backstop held off until 24 V is back` | A73 `brownout` |
| `power` ∈ `shutdown` / `dark` | Dark. Backstop `no_power` (it never runs on the cell). | A21 |
| `out[ch] = external` | `Thermostat calls stopped · <terminal> powered from outside`, `Not confirmed off: <terminal>`, live backstop line | E27 |
| `out = unknown` | `? Output state unknown · thermostat calls stopped`, `Not confirmed off: all outputs (state unknown)`, `Frost backstop state unknown` | E16 |

The thermostat's frost protection never runs in safe mode or an all-scope
fault, and no frost-protection word is shown there. HA shows `hvac_mode` off,
`hvac_action` heating, `call_reason` frost, and
`binary_sensor.<name>_frost_protection_active` on.

### 8.6a `frost_backstop` (§2.10)

| Value | UI |
|---|---|
| `armed` | Settings › Frost `Armed`; on Off-frost-off, all-off and E-code lines `Frost backstop still armed`. Used **only** for this value (spec §2.11 rule 3): never during `unknown`, `no_power`, HA `offline` or any `blocked` value, and never hard-coded in a card. |
| `calling` | Home band `⚠ Frost backstop calling for heat` in every `control` state. Y1 `⏸ Cooling held · frost backstop calling`. A62. |
| `testing` | Not on Home or cards (≤ 200 ms); Settings › Frost `Self-test running` |
| `disabled_jumper` | Persistent Home banner and A63 card `Frost backstop disabled by jumper`; all-off lines say it |
| `blocked{weld}` / `{master}` / `{sequencer}` / `{uncommanded}` / `{overcurrent}` | On the blocking fault's card and all-off line: `Frost backstop blocked` (weld M5, master M5b, sequencer M4/E11, uncommanded M6, overcurrent M8/E17; card per the §4.14 code list); Settings › Frost reason words (§4.7.2) |
| `blocked{w1_open}` | E12 card and line `Frost backstop cannot heat: W1 open` |
| `blocked{w1_no_response}` | E12 card and line `Frost backstop cannot heat: heat relay not responding` |
| `blocked{kc_coil}` | E12 card and line `Frost backstop cannot heat: relay coil open` |
| `blocked{pf_hold}` | A73 `brownout` card `Frost backstop held off until 24 V is back` (also E25 with the AC sense stuck "absent": `Frost backstop blocked`) |
| `blocked{pct_invalid}` | `Frost backstop blocked: relay check not passed` (after 1 s); A64 `blocked` after 60 s; Settings › Frost `Blocked · relay check not passed` |
| `blocked{kick_arb}` *(proposed, control11.1)* | E28 card and line `Frost backstop cannot heat: relay driver fault` |
| `blocked{ext_y1}` *(proposed, control11.1)* | E27 card and line `Frost backstop blocked: Y1 powered from outside` |
| `blocked{other}` | `Frost backstop blocked`; A64 `blocked` after 60 s if no E-code says it (includes M7 on K_M) |
| `no_power` | From `shutdown` on (24 V gone; it never runs on the hold-up cell, never `armed`). The screen is dark; the next boot's A21 says it couldn't call. HA shows the last value `No power` with its time, then the integration's `offline` row below. |
| HA `offline` (integration, §2.11) | HA only: `Frost backstop state unknown · thermostat offline since <t>`. Never armed, calling or no power: offline means unknown. |
| `fault{open}` / `{short_or_hot}` | A64 `sensor` card; Settings › Frost `Problem · sensor …` |
| `fault{disagree}` / `{selftest}` / `{failon}` | A64 card of that kind; Settings › Frost problem words |
| `unknown` | E16 card `Frost backstop status unknown` |

Thresholds `about 3°C on / 5°C off at its own sensor` are shown read-only
from `capabilities.frost_backstop` (§8.1). NTC1/NTC2 readings and
`trip_on_c_measured` / `trip_off_c_measured` are installer and HA
diagnostics only (§4.7.2).

### 8.7 `alerts[]` (§5.4) and `ha_link` (§7.3)

| Field | UI |
|---|---|
| `code`, `kind`, `severity` | Title and fix per §4.14 (the kind changes the title, not the code). Severity sets amber (info/service/degraded) or a red outline (channel/untrustworthy). |
| `started_at` / `cleared_at` | `Since 14:02` / `Resolved 16:40`. Before sync `since restart` / `N min ago`, then back-filled. |
| `acked`, `ack_role` | Card collapsed to a banner; condition not cleared. History `Acknowledged by admin at …`. |
| A21 `outage = unknown` | `Off for an unknown time` (+ `· clock not set yet` while `time = unknown`) |
| A21 `outage = bounded`, `outage_max_s` | `Off for up to N min` (rounded up; ≥ 120 min as `up to N h`), updated in place |
| A21 `combined_count` (latest) | Group card `Power was lost N times`, `Off for up to N min in total` (§3.7). OK acknowledges the group. |
| A21 `outage = combined`, `combined_into` (earlier) | Not shown as its own card; in the group's Details as `included in the total` |
| A62 kind `after_the_fact` | `Found at <t> after a restart · time of the call unknown` |
| A62 `window`, `window_max_s`, `outage_ref` | `between <start> and <found>` / `in the <N h> before <found>`; null `window_max_s` → `how long before is known once the clock is set`; link to the A21 (§4.14) |
| A64 kind `implausible` / `blocked` / `sensor` / `disagree` / `selftest` / `failon` / `drift` | §4.14 A64 table |
| A25 kind `stuck_inhibit` / `stuck_allow` | §3.7 |
| A63, A66, A67, A68 (warning), A69 | §4.7.2, §4.7.1, §4.14 |
| A72 | `Repeated short power dips`: more than 3 in 24 h, including `RAIL_DROP` dips (§4.14) |
| E27 (`F_EXT_ENERGISED`) | §4.14 E27 card: `<Terminal> powered from outside the thermostat`; installer; service-menu clear after the wiring is fixed |
| Service-menu clears (§5.3, addresses 1–14) | Installer service menu (§4.14): one `[ Clear ]` per latch, refused while the cause is present; no "Clear all" |
| `push`, `pushed_at` | ntfy line on the card (§4.8.1): `off` none; `not_sent` `ntfy push waiting`; `failed` `ntfy push failed · will retry`; `accepted` `Pushed by ntfy at <t>` |
| A73 kind `low` / `brownout` | §4.14 table |
| E12–E14 kind `open` (E12, E14 only) / `no_response` (`relay_coil` / `steering`) / `short` / `welded` | §4.14 kinds table |
| A61 (and proposed kind `cool`, M15) | §4.15: `Heat call not warming the room` / `Cooling call not cooling the room` |
| E28 *(proposed number)* `F_KICK_ARB` | §4.14 E28 card `Relay driver fault`; installer; backstop `cannot heat` |
| E22 | `Setup check failed · <reason>`, including `Equipment check failed · <step>` |
| `report = not_sent` | `Not reported` |
| `report = sent` | `Sent · not confirmed by Home Assistant` |
| `report = ha_acknowledged` + `reported_at` | `Reported to Home Assistant at 14:05` |

| `ha_link` (per paired client) | UI |
|---|---|
| `connected` | — on Home. Settings `Connected`. |
| `lost` | Home crossed-network icon **only if it is the primary client and `lost` > 90 s** (§4.9). Settings `Not connected since 14:02`. |
| primary flag | Settings tag `Primary`; `[ Make primary ]` on the other (admin, installer; HA `set_primary`) |
| `never` | Settings `Paired · never connected`. No Home icon. |

Pairing (§7.3): the code, lockout and client count render as in §4.8. They are
device-local screens, not published signals.

### 8.8 HA entities and attributes (§7.4, §7.5)

The custom integration uses a local WebSocket only.

- **Availability (§2.11, F7).** When the session closes or no frame
  arrives for 90 s, every entity goes `unavailable` and the device reads
  `Offline since <t> · state unknown`. Last-known values are shown only with
  their time (`Last reported 02:14: Off · frost protection 5°C`), never as
  current; never `armed`, `off`, `calling` or `no power` while offline.

- **`climate`**:
  - `hvac_action` comes from `call = CALLING` or the backstop calling.
  - `call_reason` (`demand` / `frost` / `backstop`) is mandatory when calling.
  - `call_confidence` is `confirmed`; `unconfirmed` exists on the bench only.
  - HA descriptions say "thermostat call", never equipment state.
- **Frost:**
  - `binary_sensor.<name>_frost_protection_active`;
  - `binary_sensor.<name>_frost_backstop_calling` (device class heat; name
    `Frost backstop calling for heat`);
  - an enum `sensor` for `frost_backstop`, with the §8.6a words;
  - a last-backstop-call sensor (a timestamp, or `Called while the thermostat
    was off · time unknown`);
  - the frost switch and number (min = floor from `capabilities`, max 12 °C;
    writable by HA admin users only).

  Refusals map to HA error text:

  | Refusal | HA error text |
  |---|---|
  | `rejected_below_floor` | `Lowest frost setting is 5°C` |
  | `rejected_out_of_range` | `Highest frost setting is 12°C` |
  | `rejected_not_permitted` | `Only Home Assistant admin users can change frost protection` |
- **A21 attributes:** `outage` (`unknown` / `bounded` / `combined`),
  `outage_max_s`, `combined_into`, `combined_count`. HA text uses "up to" and
  never an exact duration.
- **Diagnostic entities:** `power`, `power_source`, `holdup`, `ac`, `time`,
  `ota`, `control`, the paired-client count and which one is primary, the
  commissioning record (passed / failed / skipped, date or `date pending`),
  backstop NTC1 / NTC2 and `trip_on_c_measured` / `trip_off_c_measured`
  (named `Frost backstop sensor 1/2` and `… measured switch-on / switch-off`,
  never "room"), and the `ntfy` push status (off / ok / failing).
- **`binary_sensor` equipment check due** (`commissioning_check_due`), and
  `PIN entry locked` while `pin_lockout` is active (no counts).
- **Commands with UI wording:** `set_primary` (`Make primary`), `set_ntfy`
  (write-only; the reply shows the server, `••••` plus the last 2 topic
  characters and `token set / not set`), `test_ntfy` (result `Test sent` or
  the §4.8.1 reason; once per 30 s).
- **Integration-side:**
  - `binary_sensor.<name>_offline`;
  - `binary_sensor.<zone>_cold`;
  - `binary_sensor.<zone>_cold_sensor_lost`.

  Texts are in §4.18; thresholds are configurable in the integration's
  options.
- **No fan** entity, fan mode or fan attribute without G.

### 8.9 UX concerns about control-spec (for hw-firmware and hw-lead; not edited here)

**Closed by v9/v10** (v7 items):

1. Skipped observation check: `commissioning_check_due` and A66 (U38).
2. °F frost range: FROST_SP_MIN 5.0 °C / 41 °F, max 12 °C shown as 53 °F;
   UI and HA cap °F entry at 41–53 (U36).
3. Offline icon with two clients: follows the primary client (U42).
4. Admin PIN recovery: the installer resets it; no HA recovery; the reset
   button clears both PINs (U34, U35).
5. PIN lockout: 5 wrong → 30 s doubling to 15 min, persisted (U33).
6. ntfy signals: §7.6 (U40).
7. A62 `after_the_fact`: `window`, `window_max_s`, `outage_ref` (U45).
8. W1 open and the backstop: `blocked{w1_open}`, "cannot heat" (U32).

**Closed by v11** (v8 items):

1. Backlight caps: the 30 % four-coil cap with the cell `ready` is adopted
   (U59); 25 % stays while charging. The electronics asks (panel ≥ 300
   cd/m², ≤ 2 % cover, ambient light sensor) remain open, under Handoffs.
2. A68 is a warning, pushed per the ntfy `level` (U60).
3. A welded G contact at idle blocks the backstop (E26; §5.3, pa row 1).
   E14 `welded` at the release check follows the §5.3 scope; the UI trusts
   the signal and shows the live line.
4. `on_c_room` / `off_c_room` added, null until TH3 (U62).
5. A60 limit: `a60_limit_c` default 7 °C / 45 °F, 5–15 °C, admin or
   installer (U61; §4.7.2, §4.17).
6. Q-S1 closed: the night setting is applied at clock sync.
7. Q-K4 (E27 wording): answered in §4.14 (E27 card) and §8.4.
8. Q-K5 (RAIL_DROP alerting): lead ruling, no alert of its own; dips count
   toward A72 (§3.7, §8.5).

**Still open:**

1. **Q-HA2** (guest locks): UX's default is mode and setpoint only, within
   installer limits (§7 Q9).

**New in v9** (spec text that conflicts with §2.11's wording rules; UX
renders §2.11 and asks firmware to align the text):

1. **§2.6 situation table, `F_EXT_ENERGISED` row:** "E27; 'frost backstop
   still armed'" is fixed text. Under rule 3 it is the live line (a W1 or G
   bridge can also latch M5 and block it, per Q-K3). Please reword to
   "E27; the backstop line (§2.11 rule 3)".
2. **§2.10 `no_power` row:** "after that HA infers 'unpowered' from the
   device being offline". §2.11 and review F7 say offline means unknown, not
   unpowered. UX's HA text says `state unknown` (§4.18, §8.8). Please align
   the row.
3. **E27 with a W1 or G bridge** (Q-K3 derivation, v11): power v6.1 makes
   `F_EXT_ENERGISED` (TS_HI) and M16 disjoint, so this may be moot. Please
   confirm in control11.1 whether a W1 or G bridge raises E27 only.

**For control11.1** (power v6.1 §9.1 items affecting the UI; UX's
assumptions until firmware names them):

4. **`F_KICK_ARB`:** UX assumes a new E-code (proposed **E28**, `Relay driver
   fault`), installer class, untrustworthy/alarm severity, ntfy `high`, all
   channels `FAULTED`, and a backstop reason `blocked{kick_arb}` rendered
   `cannot heat: relay driver fault`. Please assign the code, class and
   reason name.
5. **E27 on Y1 blocks the backstop** (power v6.1 `BS_EN` gains
   ¬TS_HI_Y1). v11 says the backstop "continues" for E27. UX assumes a
   reason `blocked{ext_y1}` (or `blocked{other}` until named). This also
   replaces v9 item 1's "still armed" for the Y1 case.
6. **No open Y1.** `F_OPEN_Y1` can't occur; E13 loses its `open` kind and
   `out[Y1]` never reads `open`. Open Y1 is found by the equipment check's
   cooling step and by M15. v11's A61 covers heat only: UX proposes an A61
   kind `cool` (`Cooling call not cooling the room`, §4.15) with a
   firmware-set limit; the demand profile (no equipment check) depends on
   it entirely.

## 9. UX acceptance criteria (prototype, Gate 5 bench; proposals)

These need a physical prototype and a person. None is met yet.

| Area | Criterion (proposal) |
|---|---|
| Wake latency | Touch on a dark screen → first frame ≤ 0.5 s. Approach → visible ≤ 1 s (far-field option). |
| Wake-only first touch | 0 setting changes from a touch on a dark screen, in a 50-touch test |
| Touch accuracy | ≥ 95 % first-try hits on 9 mm targets and ≥ 98 % on 12 mm targets, bare hand, including targets near the square's corners. Gloved results reported separately. |
| Legibility | The glance value is read correctly at 2 m by 5 adults with normal or corrected vision, in day and night lighting, at ±45° horizontal |
| Contrast | Primary text ≥ 7:1, secondary ≥ 4.5:1 (computed from the rendered colours; confirmed visually on the panel) |
| Night | At the night cap the screen doesn't visibly light the hallway (observer judgement, then a luminance number once measured) |
| Legibility under caps | At the 30 % cap (four coils, cell ready), the 25 % cap (four coils, charging) and the 20 % AC_FAIL cap, in a room lit to ≥ 2000 lux on the face (and ≤ 500 lux), a person at 1.5 m reads the glance value, the call word and an alert title correctly; measured contrast reported (§3.4a target 7 : 1 primary) |
| PIN lockout | 5 wrong → 30 s countdown; 6th wrong → 60 s; survives a power cycle; A68 at 10; a correct entry clears it |
| Reset button | Held 10 s within 120 s of boot on 24 VAC: both PINs cleared, settings and pairing kept, A67 shown, new installer PIN forced. Outside 120 s or on bench DC: nothing changes. Release at 7 s: `Cancelled · nothing changed`. |
| Jumper | With BS_DISABLE fitted: the A63 banner on Home in every state, no OK button, the Off line and all-off lines say `disabled by jumper` |
| Primary client | Primary HA client stopped: the Home offline icon after 90 s; secondary stopped: no icon |
| Tasks | A family member and a first-time guest, unaided: read the room temperature, change the setpoint, turn the fan on and off (Mercer Island), say what "Waiting" means, and find what an alert asks them to do |
| Sensor display | The displayed temperature equals the value used by control (same source, same rounding) in firmware screenshots |
| Backstop shown | With `BACKSTOP_CALL` injected on the bench: the band is on Home in normal, Off, commissioning and safe mode, and with an all-off E fault (firmware screenshots of each). Cooling shows `held · frost backstop calling`. A62 persists after release until OK. An `after_the_fact` A62 appears after a power cycle with the latch set. |
| Backstop line on faults | Every E-code card in firmware screenshots carries the **live** backstop line from `frost_backstop` (`still armed` / `calling` / `blocked: <reason>` / `cannot heat` / `held off until 24 V is back` / `disabled by jumper` / `unknown`), checked by injecting a different backstop state under the same E-code: the text follows the value, never the code. No screen reads `All outputs off`. |
| Relay drop in a dip | A bench 24 V dip longer than about 76 ms at full load with W1 calling: the relays click off and on, the screen doesn't reset or change, the call word is held, a History entry appears, and the fourth such dip in 24 h raises A72 (no other alert) |
| E27 | Bench T-F17 (R jumpered to Y1 at idle): the E27 card names Y1, says calls stopped and the live backstop line (`blocked: Y1 powered from outside`; a backstop call injected meanwhile doesn't close W1); the service menu refuses the clear while the jumper is fitted and allows it after removal and an idle check |
| Relay driver fault | With `F_KICK_ARB` injected on the bench (KICK_BUSY held): the E28 card, every channel unavailable, the backstop line `cannot heat: relay driver fault`, and A60 still raised when the room is cold (firmware screenshots) |
| Open Y1 | With Y1 disconnected at the bench load: setup shows no `Y1 not connected` result; the equipment check's cooling step answered `Nothing` gives the Y1 fix text; in normal use the `not cooling` alert appears after firmware's limit |
| Service menu | One `[ Clear ]` per latch; no "Clear all" anywhere (firmware screenshot) |
| HA offline | With the integration's session cut: every entity unavailable within 90 s, the device reads `Offline since <t> · state unknown`, and no entity or card shows armed, off, calling or no power as current |
| Frost floor | Frost `−` is greyed out at 5 °C / 41 °F, a tap explains why, and 53 °F is the top in °F. An HA admin set below the floor shows `Lowest frost setting is 5°C`; an automation is refused. |
| Roles | A user can't reach frost or wiring settings. An admin can't reach wiring. Sessions time out at 2 / 10 min; an observation step keeps the installer session alive. |
| Observation check | An installer (not the designer) completes it from the screens alone on a simulated load. A deliberately swapped W1/Y1 on the bench is caught at step 2. A skip shows the reminder in Settings and not on Home. |
| Protective stop | Stop and an unexpected answer turn the output off at once on the bench load (logic-analyser trace with the screenshot). The screen reads `Stopped at once · protective stop`, and the next step shows its rest countdown. |
| Brownout | 24 V lowered below the dropout on the bench with the device kept up: the A73 `brownout` card, all calls stopped, held words without a countdown, then recovery with boot waits and no reboot |
| Several power cuts | Three power cycles with the network blocked, then the network restored: one grouped A21 card, `unknown` before sync and `up to N min in total` after (firmware screenshots) |
| Clock unset | After a power cycle with the network blocked: no time of day anywhere, the schedule shown paused, A31 at 10 min, and stamps back-filled after the network returns |
| Pairing | Code shown for 5 min, single use. 5 wrong codes show the lockout countdown. A third client is refused. Forget revokes both clients (HA shows unavailable). |
| HA notifications | With HA test instances: the offline notification after 15 min (configurable), clear text with the alerts received, cold at 7 °C, and cold-sensor-lost at 60 min. The texts match §4.18. |
| ntfy | `Send test` succeeds against a test server, and a bad token shows `not authorised`. Alert pushes carry the on-screen title and code. The topic is never visible after saving (screenshot plus a log grep). |
| Face temperature | The front face isn't noticeably warm to touch. The numeric limit is set with hw-electronics and hw-mechanical, together with the sensor self-heating limit. |

Sensor accuracy and self-heating, thermal limits and mounting tolerances are
product requirements owned by hw-lead with hw-electronics and hw-mechanical.
UX's part is the last row and the mounting-height question (Q3).

---

## Handoffs

- **hw-electronics:**
  - **Panel:** square 480×480, about 3.5–4", QSPI with frame memory
    (§2.2); full white **≥ 300 cd/m² (400 preferred)**.
  - **Cover:** AR-treated or optically bonded, reflectance **≤ 2 %**,
    matte or anti-glare (§3.4a).
  - **Ambient light sensor**, so caps and day brightness track the room.
  - **Heat:** sensor self-heating at the three brightness levels (TH2),
    which decides the always-on default.
  - **Backstop:** a bench injection that causes a backstop call, and the
    jumper, for the §9 screenshots; TH3 for the room-air thresholds.
- **hw-mechanical:**
  - square face about 85–100 mm *est.*, covering the Nest marks;
  - matte cover;
  - the recessed reset button and BS_DISABLE jumper reachable by the
    installer only (off the wall);
  - the sensor vent low and away from the backlight and processor;
  - corner radius versus touch targets (≥ 3 mm clear).
  - **Bench:** a 24 V dip longer than about 76 ms at full load
    (`RAIL_DROP`) and the T-F17 jumper, for the §9 rows.
- **hw-firmware:**
  - §8 is mapped one-to-one against control-spec v11 §1.4, §2 (with §2.11),
    §3.5, §5.3, §5.4 and §7.
  - Please align the spec text in §8.9 "New in v9" items 1–3: the §2.6 E27
    row's fixed `still armed`, the §2.10 `no_power` "HA infers unpowered"
    note, and whether a W1/G bridge raises E26, E27 or both.
  - control11.1: §8.9 items 4–6: the `F_KICK_ARB` code, class and backstop
    reason (UX proposes E28, `blocked{kick_arb}`); the E27/Y1 backstop
    reason (`blocked{ext_y1}`); E13 without `open`; an A61 `cool` kind.
- **hw-lead:**
  - Stefan's §7 questions (all on defaults);
  - Q-HA2 (§8.9);
  - the legibility verdict in §3.4a (legible at the 30 % cap with a
    ≥ 260 cd/m² panel and a ≤ 2 % cover; 25 % and 20 % stay marginal), and
    whether the panel/cover asks are accepted.
