# UX and industrial-design direction (draft v7)

Status: **proposal by hw-ux, Gate 1 round 7 (issue #1: control-spec v8
U20–U30, Stefan's answers of 2026-12-10, and the lead rulings since UX
v6).** This is design direction only. Nothing here has been built, shown on
a panel or tried by a person. Numbers marked *est.* are estimates; hw-electronics
and hw-mechanical replace them with datasheet calculations and then bench
measurements. Panel families are examples only: **availability, pricing and
exact specifications are unverified**. Values marked **[pending power5]**
are placeholders until power-architecture v5 (relays, frost backstop) lands.

Inputs read, all on `docs/gate1` at `733c4b8`:
- `control-spec.md` v8:
  - §2: the shared state map, including §2.4 `brownout`, §2.6 frost floor and roles, §2.7 roles and the equipment observation check, §2.8 (adapter moved to v2), §2.9 A21 `combined_into`, and §2.10 frost backstop;
  - §3.4–3.6;
  - §5.3–5.4: blocking scope with the backstop column, and the code list;
  - §7: the WebSocket integration, pairing, report levels and the §7.5 offline/cold alerts;
  - §10: U20–U30.
- `requirements.md` (F4 square touch, F5 WebSocket, F7 C only with the adapter in v2, F9 frost, F10 relays, freeze resilience).
- `architecture.md` v3.1.
- hw-lead rulings, 2026-12-10:
  - UX v6 §8.9 items accepted.
  - Adapter moved to v2.
  - Frost is admin-only, with the floor ruling (`FROST_SP_MIN` = backstop on-threshold upper tolerance + 1 °C, 5 °C today) and a 12 °C maximum.
  - Backstop answers: a dedicated status bit; fixed thresholds of about 4 °C on and 6 °C off, shown read-only; works in safe mode, in all-off E faults, with the screen off and with the MCU hung; blocked only by a detected W1 short or master fault, or by loss of 24 VAC; a latched trip flag.
  - Role names: user, admin, installer.
  - The equipment observation check is prompted at setup and skippable, but a skip is recorded and leaves a low-priority reminder.
  - HA offline (15 min) and cold (7 °C) defaults are configurable in the integration.

### Changes from v6

Control-spec v8 §10:

- **U20, adapter moved to v2.** Removed:
  - the adapter commissioning screens, the mandatory adapter observation check, the void split and `Adapter or wiring replaced`;
  - A74, A75 and A76, E24, E22 `recheck` / `recheck_all`, `R_ADAPTER_CHECK` and `R_RECHECK`;
  - `on_line_only` and `◑ Fan call sent to adapter`;
  - the A75 Reset retest UI, the `Powered by adapter` path, and the terminals layout with the YG line.

  One v2 note remains (§0.1).
- **U21, frost backstop.**
  - `⚠ Frost backstop calling for heat` appears on Home in every state, safe mode included (§4.1).
  - Every E-code card and every all-off screen shows the backstop state (§4.14).
  - New alerts A62, A64 and A65 (§4.14, §4.17).
  - `⏸ Cooling held · frost backstop calling` (`R_BACKSTOP`).
  - HA entities (§8.8).
- **U22:** "frost included" became `Thermostat frost protection off · frost backstop still armed`, except for E10, E26, W1 `short`/`welded`, `brownout` and power loss (§4.14, §4.17).
- **U23:** three roles (user, admin, installer), with separate PIN session timeouts set here (§4.7).
- **U24:** frost settings screen: 5–12 °C, steps below the floor greyed out, the disabled state says the backstop is still armed, and the A65 card (§4.7.2).
- **U25:** E12–E14 kind `welded` (§4.14).
- **U26:** HA through the custom integration over a local WebSocket:
  - 8-digit pairing by an admin or the installer, and `Forget Home Assistant` (§4.8);
  - report levels `not_sent` / `sent` / `ha_acknowledged`;
  - `ha_link` `connected` / `lost` / `never`;
  - MQTT and `ha_ack_pkg` removed (§8.7–8.8).
- **U27:** integration notification texts for offline, cold and cold-sensor-lost (§4.18).
- **U28:** `brownout`: A73 kind `brownout`, all calls stopped, backstop without power (§3.7, §4.14).
- **U29:** A21 `combined_into` / `combined_count`, group acknowledge, `outage` ∈ {unknown, bounded, combined}, and `outage_s` retired (§3.7, §8.7). This closes both items still open from v6.
- **U30:** A72 also after more than 3 short dips in 24 h. The A23 charging time is now "over 25 min".

Stefan's answers and lead rulings:

- **Square touch screen** (about 3.5–4", 480×480 class), touch only, no dial. §2 and §5 are rewritten and every wireframe is re-laid square (§4).
- Mercer Island is assumed `c_direct` on a spare conductor (§0).
- The power-path strap replaces the "MODE link" (E23).
- Frost defaults to 5 °C / 41 °F, admin or installer only. Old Q18 is closed (§7 renumbered).
- The direct-profile **equipment observation check** is prompted at setup and skippable. A skip is recorded and leaves a low-priority reminder (§4.7.1).
- Mapping note: `ac_gap` sources are `gap` / `pf` / `trip`.
- **Phone alerts** (lead, late addition): HA notifications and/or an optional direct **ntfy** push from the device. Admin settings row with server, masked topic, `Send test` and last sent / last error (§4.8.1). Notification titles match the on-screen alert titles (§4.18, rule 34). There is no spec signal yet (§8.9 item 6).

The full v0–v6 change history is in git (`git log -p docs/ux-direction.md`).
These durable decisions carry forward from it:

- Status words describe the **calls this thermostat sends**, never equipment running.
- There is one profile contract for Mercer Island (direct) and Sun Peaks (demand).
- Alerts persist and are actionable.
- "Reported" requires the HA acknowledgement.
- The hold-up is diagnostic only.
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
| Whether a terminal is **not connected** (open load), or a contact is **shorted** or **welded** (pre-close test, read-back) [pending power5] | Swapped W/Y conductors at the furnace, or a G wire that isn't the blower. Only the optional observation check (§4.7.1) covers these. |
| Whether its **hardware frost backstop** is armed, calling, blocked, unpowered or faulted (status bit) and whether it called while firmware wasn't running (latched flag) [pending power5] | The backstop's own temperature reading (it has its own sensor; only its state is exposed) |
| Whether 24 V is present and adequate (`ac`: ok / low / absent) | Transformer load from other equipment |
| Remaining time on **its own** timers (min-off, min-run, changeover, restart lockout) | Delays inside the furnace, condenser, zone controller or plant |
| Its sensor readings and their age | Whether every surface is safe from condensation (a humidity reading alone cannot show that) |
| Its power source as set by the installer, the power-path strap, and whether they agree | Whether an alert sent to HA reached a person |
| Wall-clock time **only after network time sync** (no RTC) | The time of day before sync, after a restart |

UI rule: **show only what is in the left column, and say so when it
matters.** Status words describe the call. Detail screens state the limit
(e.g. `The thermostat can't see whether the furnace is running`).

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
| ST7701S 480×480, 4" IPS with GT911 or similar capacitive touch (several ESP32-S3 development boards use it) | **RGB parallel**, about 16–18 data pins plus SPI init; frame buffer in PSRAM (480×480×2 ≈ 460 KB) | The panel has no frame memory to self-refresh from, so the MCU streams every frame. That costs GPIO (relays, read-back, sensors and wake also need pins) and continuous PSRAM/LCD-peripheral activity. Power is not limited with C direct, but **heat at the built-in sensor** is (§3.4). |
| Square panels with a SPI/QSPI controller that has on-panel frame memory (search needed) | SPI/QSPI, few pins | Would let the MCU render once and idle. Whether a 3.5–4" 480×480 part with integrated capacitive touch exists at hobby quantities is **unverified**. |
| Square AMOLED | QSPI | True black at night and heat that scales with lit pixels, but burn-in and few square sizes. Evaluate only if night digits are wanted (Q11). |

The panel choice is hw-electronics' (GPIO budget, PSRAM, EMI from a
parallel bus near the relays, heat). UX needs a wide viewing angle (IPS or
OLED), smooth backlight dimming to a very low level (night cap, dim
always-on), and a matte or anti-glare cover if one is available.

### 2.3 Enclosure (for hw-mechanical)

- Face roughly **85–100 mm square** *est.* (panel plus bezel). It must cover
  the old Nest marks (Q3).
- The built-in sensor sits away from the backlight and processor, behind a
  vent, low on the enclosure (hot air rises).
- A recessed service button (§5).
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

The input budget (≤ 2.5 VA, power-architecture §2.2) covers the panel and
backlight at full brightness with the radio on. The remaining limit is
**heat**: backlight and processor heat (and RGB streaming, §2.2) reach the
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

**The power source is installer-set**, and it must match the **power-path
strap** on the board [pending power5]. Voltage on C only corroborates it;
the UI never says `C wire detected`. A mismatch between the setting and the
strap is E23, with all outputs off (§4.14). It is not a power state.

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
backstop needs 24 VAC too: it has no power in `brownout`, `shutdown` or
`dark`.**

| `power` | What happens | Screen |
|---|---|---|
| `ride_through` (dip < 1.0 s) | Cooling stops at once (in hardware). Heat and fan continue. If cooling is still wanted, it waits its compressor rest, restarted from the dip. | **Unchanged** during the dip. Afterwards Home shows the honest wait: `◔ Waiting · cooling call in about 5 min` (detail `Compressor rest · restarted after a power dip`). A `power dip` entry goes into History; it is not an alert. |
| `ac_gap` event, source `gap` / `pf` / `trip` | A 24 V interruption long enough for the equipment to drop out. Cooling stops at once and its compressor rest **restarts from the gap**. A `gap` event doesn't stop heat or fan. | Same as a dip: `◔ Waiting · cooling call in about 5 min`, detail `Compressor rest · restarted after a 24 V interruption`. History entry `24 V interruption (<source>)`. No alert, except A72 for `trip`, or after **more than 3 short dips in 24 h**; `pf` follows A21/E25 (§4.14). |
| `brownout` (24 V absent ≥ 1.0 s, device still up) | Every call stops in order (cooling, heat, fan) as a protective stop. The device stays on and refuses calls until 24 V has been back ≥ 1 s at ≥ 19.2 VAC [pending power5]. The backstop has no power. | Screen works normally. Each channel with demand shows `⏸ <Channel> held · 24 V low` (no countdown), with the A73 `brownout` card (below). When 24 V returns: `◔ Waiting · … after restart` as at boot, without a reboot. |
| `shutdown` (no power ≥ 1.0 s, running on the hold-up) | All calls off in order (cooling, heat, fan) and state saved. A21 is sent once **only if a Home Assistant session is already open**. Then off. | Backlight off at once. Nothing is shown. |
| `dark` | Off in hardware (the rail collapsed). | Nothing. |
| Power returns | Normal start: start-up wait and the full lockout (§4.11). A21 is shown on the first wake. If it was not sent at shutdown, it is sent now. | §4.11, then Home with the A21 card. |

A73 `brownout` card:

```
┌────────────────────────────────────────┐
│ ⚠ 24 V too low · all calls stopped A73 │
│ The 24 V supply dropped too low, so    │
│ the thermostat stopped every call.     │
│ The frost backstop has no power        │
│ either.                                │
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
│ Nothing heated this room while the     │
│ power was off, the frost backstop      │
│ included.                              │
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
  - `Charging has taken over 25 min.` Normal charging never raises it.
  - `Backup too hot or its temperature sensor failed · charging stopped.`
    (`holdup = hot`; charging resumes by itself once it cools.)
  - `Backup capacity is low.` (Calibrated units only.)

  Calls continue in every case. It clears by itself when the cause clears.
- **A24** `Power backup disabled`: cell overvoltage. Calls continue.

Both cards state the risk in plain words: `If power is cut, the thermostat
may not report it until power returns.` (§4.14).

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
| **… not connected** | `out = open`: the pre-close test sees the terminal unloaded (E12–E14 kind `open`) | `Cooling unavailable · Y1 not connected` |
| **Output fault** | `out = faulted`: short, welded, no response or read-back fault (E12–E14, E16) | §4.14 |
| **No 24 V detected** | **Bench only** in practice: `out = off_no_ac` on every channel (no AC seen while the logic rail is up). A71 after 60 s. On an installed unit, losing 24 V is `brownout` or a power loss (§3.7). | `⚠ No 24 V detected` |
| **Setup in progress** | `control = commissioning`: installer settings are open, or a configuration change hasn't been finished. Every thermostat output is off except an observation step. | `⚙ Setup in progress · outputs off` |
| **Frost backstop calling for heat** | `frost_backstop = calling`. The independent hardware circuit is closing W1 itself. Its own line, separate from the call band. | `⚠ Frost backstop calling for heat` |

Display rules:

- **`out = settling`** (just after a switch edge) keeps the **previous word**,
  so the line doesn't flicker. Firmware bounds it to two fast ticks; after
  that a read-back fault is raised (E16). This also covers the daily output
  self-test, which may hold a call off for ≤ 0.2 s and is **never shown**.
- **`out = not_present`** channels are hidden.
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
│   Room is near freezing      [ Info ]  │
│                                        │
│                 3.5°C                  │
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
  | `disabled` | `Off · frost protection off`, second line `Frost backstop still armed` (an admin or installer turned the thermostat's frost protection off, §4.7.2) |
- **In Cool or Fan mode with frost `active`:**
  - cooling shows `⏸ Cooling held · frost protection`;
  - the fan keeps its own word;
  - the heat call appears on a second status line, `● Calling for heat
    (frost protection)`.
- **Frost backstop** (`frost_backstop`, control-spec §2.10). This is rendered
  from the signal only, never inferred from a temperature:

  | `frost_backstop` | Home | Elsewhere |
  |---|---|---|
  | `armed` | Nothing | Details and Settings › Frost: `Frost backstop armed` |
  | `calling` | `⚠ Frost backstop calling for heat` band at the top, in **every** control state: normal, Off, commissioning, safe mode, all-off E faults. The screen wakes to GLANCE on the next approach, even at night (§3.3). | A62 is raised (§4.14). Cooling shows `⏸ Cooling held · frost backstop calling` (`R_BACKSTOP`, no countdown). A firmware fan call keeps its own word. |
  | `blocked` | Shown on the fault card that blocks it: `Frost backstop blocked` with that code (E10, E12 W1 `short`/`welded`, E26) | Settings › Frost |
  | `no_power` | Shown on the A73 `brownout` card and in Settings › Frost: `Frost backstop has no power` | — |
  | `fault` | A64 card (§4.14) | Settings › Frost: `Frost backstop problem` |
  | `unknown` | — (E16 is shown) | Settings › Frost: `Frost backstop status unknown` |

  `call[W1]` (the thermostat's own heat word) shows only the firmware's
  call. When the backstop calls and firmware also wants heat, the call band
  says `● Calling for heat` and the backstop band is shown above it. Neither
  is folded into the other.
- **In safe mode** (E21) and in all-off E faults, the call band shows an
  all-off line and a second line with the backstop state:

  | Case | Call band | Second line |
  |---|---|---|
  | Safe mode | `Thermostat stopped · safe mode` | `Frost backstop still armed` (or `calling` with the band above) |
  | E10, E26, E12 W1 `short`/`welded` | `All outputs off · output fault` | `Frost backstop blocked` |
  | Any other all-off E fault (E11, E13, E14, E15–E17, E19, E20, E22, E23, E25) | `All outputs off · <short fault name>` | `Frost backstop still armed` (E17: per power5) |
  | `brownout` | `⏸ … held · 24 V low` per channel | `Frost backstop has no power` |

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
- **Lockout.** After 5 wrong PINs, entry is locked for 5 min, with a
  countdown on screen (proposal; same as pairing, §4.8).
- **Signing out.** The session is ended by `Done` / `Sign out`, by returning
  to Home, or by the timeout.
- **Recovery.** Admin PIN recovery: §8.9 item 4. The installer can reset the admin
  PIN.

Every change is attributed by role and origin on the next wake and in
History: `Frost set to 6°C by admin at 14:05`, `Set to 20° by Home Assistant
at 14:05`.

**`control = commissioning`.** This is entered whenever wiring settings are
being edited, or when a configuration change (profile, terminals, power
source, strap reading, board revision) hasn't been finished (control-spec
§2.7).

- Every thermostat output is off, except the single output of an observation
  step.
- Home and HA show `⚙ Setup in progress · outputs off`.
- **The frost backstop still works** and is shown (§4.1). A60 is still raised.
- Leaving commissioning applies the full start-up wait (§4.11), and Home says
  so: `Setup finished · calls start after the start-up wait`.
- After a configuration change outside first boot (e.g. a board swap), Home
  shows `⚙ Setup needs finishing · outputs off`, with `[ Finish setup ]` →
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
 Power:   C wire · strap: C ✓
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
 Power:   C wire · strap: C ✓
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
   - `The power-source setting doesn't match the power strap on the board.`
     (E23 if it happens later.)

   The screen also shows `Heat and cool will never be called together.`
5. **Connection check** for each configured channel (the pre-close test):
   - `W1 connected ✓`
   - `Y1 not connected ✗` (E12–E14 kind `open`)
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

It is the only check for swapped W/Y conductors at the furnace and for a G
wire that is not the blower. The connection check (§4.7 step 5) proves only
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
│ It catches swapped wires that the      │
│ connection check can't see.            │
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
  installer class, all thermostat outputs off. The card says `Frost backstop
  still armed`. Typical fix text: `Heat and cooling may be swapped at the
  furnace. Check W1 and Y1 there, then run the check again.`
- **Record:** each step's result and evidence, the installer and the date.
  While the clock is unset the date reads `date pending` and is filled in on
  sync. Settings › Equipment shows `Equipment check: passed 12 Dec 2026`.
- **Skipped:**
  - Setup finishes normally.
  - The record reads `Equipment check: skipped 12 Dec 2026 (date pending)`.
  - A **low-priority reminder** appears. It is not an alert card and never
    wakes the screen. It shows as a line in Settings and a dot on the
    Settings icon (admin or installer screens only): `Equipment check not
    done · [ Run now ]`.
  - It appears again after any configuration change, and once more 30 days
    later if still not done (proposal; Q19).
  - In HA it is a diagnostic attribute only.
  - The spec has no signal for this yet (§8.9 item 1).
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
│ Frost backstop (hardware)              │
│ Armed · heats below about 4°C,         │
│ stops above about 6°C                  │
│ Fixed in hardware · can't be changed   │
│ Works even if this thermostat stops.   │
│ [ What is this? ]                      │
└────────────────────────────────────────┘
```

**Frost setpoint:**

- **Range:** `FROST_SP_MIN` to 12 °C. `FROST_SP_MIN` is the backstop's
  on-threshold upper tolerance + 1 °C: 5 °C today, **[pending power5]**. It
  is read from `capabilities`, never hard-coded in the UI.
- **Default:** 5.0 °C / 41 °F. Steps are 0.5 °C or 1 °F.
- **Below the floor:** `[ − ]` is **greyed out** at the floor. The value is
  refused, not clamped. A tap on the greyed button shows `5°C is the lowest
  setting. Below it, the frost backstop would start heating first.`
- **°F:** the range is 41–53 °F. 54 °F is 12.2 °C, above the maximum, so it
  isn't offered (§8.9 item 2).
- **Who:** user screens show the setting read-only: `Frost protection 5°C ·
  ask the admin to change`.

**On/off switch.** Turning it off asks for confirmation:

```
Turn off thermostat frost protection?
This thermostat will no longer heat to 5°C while Off.
The frost backstop is still armed and heats below
about 4°C, with no setpoint control.
[ Turn off ]  [ Cancel ]
```

After that, Home's Off line reads `Off · frost protection off · frost
backstop still armed` (§4.1). Turning it off never disables the backstop.
The UI has no control for the backstop.

**Backstop block** (read-only, from `frost_backstop` and power5):

- **Thresholds:** `heats below about 4°C, stops above about 6°C`,
  **[pending power5]**: final values and tolerances come from power5. The
  word "about" stays because of the tolerance.
- **State words:**

  | `frost_backstop` | Words |
  |---|---|
  | `armed` | `Armed` |
  | `calling` | `Calling for heat now` |
  | `blocked` | `Blocked by <fault> · fix the fault to restore it` |
  | `no_power` | `No power · 24 V too low` |
  | `fault` | `Problem · see alert A64` |
  | `unknown` | `Status unknown · see alert E16` |

- **Last call:** `Last called 3 Jan, 02:10–05:40, lowest 3.6°C`, or
  `Called while the thermostat was off · found 3 Jan 07:12` (A62
  `after_the_fact`).
- **`[ What is this? ]`:** `A separate circuit in this thermostat with its own
  temperature sensor. If the room gets close to freezing it calls the
  heating directly, even if the thermostat's software has stopped. It can't
  work without 24 V power or if the heat wire is shorted.`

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
  last seen:

  | `ha_link` | Words |
  |---|---|
  | `connected` | `Connected` |
  | `lost` | `Not connected since 14:02` |
  | `never` | `Paired · never connected` |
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
  anywhere except to the configured server. Treat them as a secret
  (hw-firmware to confirm storage; §8.9 item 6).
- **Send** chooses which alerts are pushed:

  | Choice | Pushes |
  |---|---|
  | `Warnings and faults` (default) | degraded, service and untrustworthy alerts, plus resolved notices |
  | `Faults only` | untrustworthy alerts and the frost alerts A60 and A62 (frost alerts are always included) |
  | `Everything` | also info alerts (A30, A31, A65) |
- **`[ Send test ]`** sends `Test from Hall thermostat · <time>`. The result
  shows in place:
  - `Test accepted by the server at 14:05. Check that your phone received it.`
  - `Test failed · <reason>`, where the reason is one of `server
    unreachable`, `not authorised (check the token)`, `topic rejected`, `no
    internet`, `Wi-Fi not connected` or `rate limited by the server`.

  While the clock is unset, an HTTPS send may fail certificate checks. The
  reason is then `clock not set`, and queued pushes are sent after sync.
- **Status lines:**
  - `Last sent: <time> · accepted by server`;
  - `Last error: <time> · <reason>`, or `none`.

  "Accepted by server" is the strongest claim the device can make. It never
  says `delivered` or `notified`.
- **On the alert card** a push is a separate line under the HA reporting
  word, shown only when ntfy is on:
  - `Pushed by ntfy at 14:05` (accepted);
  - `ntfy push failed · will retry`;
  - `ntfy push not sent` (no connection).

  It never replaces or upgrades the HA word: `Reported` still means only
  the HA acknowledgement (§4.17). The spec has no signal for this yet (§8.9
  item 6).
- **Wording** is the same as the HA notifications (§4.18):
  - title: the on-screen alert title and code;
  - body: the card's line 2, then the device name and the start time.

  Priority:

  | Alerts | ntfy priority |
  |---|---|
  | A60, A62, A73 `brownout`, E-codes | high (`urgent` for A62 and A60) |
  | Other degraded and service alerts | default |
  | Info alerts | low |
- **Sends:** one push per alert raise and one per clear (`Resolved: <title>`).
  A combined A21 group is one push. Repeats inside an escalation window
  (e.g. A72 dips) update nothing until the alert itself changes.
- **Limits** (shown in `[ What is this? ]`): `The thermostat can only push
  while it has power, Wi-Fi and internet. If it is off or offline, it can't
  tell you. Use the Home Assistant offline alert for that.`

### 4.9 Offline

- **Home's crossed-network icon** shows when **no paired client is
  `connected`** (all `lost`). It is not shown when nothing is paired, or when
  every client is `never`: those are setup states and live in Settings. With
  two clients and one connected, the icon is not shown, but Settings lists
  the other as `Not connected` (mapping assumption; §8.9 item 3).
- **Tapping the icon:** `Not connected to Home Assistant since 14:02.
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
│ Heat and cooling calls are off. This   │
│ thermostat is not heating or cooling   │
│ the house.                             │
│ Fan-only still works.                  │  ← only if G configured
│ Frost backstop still armed (it has its │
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
  temperature reading. The frost backstop has its own sensor and is
  unaffected.`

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
│ Power strap: C ✓ (matches setting)     │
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
  - 24 V state (`ac`): `24 V OK` / `24 V low` / `No 24 V`;
  - whether the power strap agrees with the setting.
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
- **The hold-up** is never a status word, never a wait reason and never on
  Home. Its only alerts are A23 and A24.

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
| `restarting` | Full screen: `Installing update — back in about 1 min. All calls are off during restart.` The direct profile adds `Calls may wait up to 5 min after restart (equipment protection).`; the demand profile says `… up to 10 min …` (every boot starts the min-off timers). |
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
│ Frost backstop still armed.            │  ← backstop line (E only)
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
   in that fault's scope (§5.3). Faults whose scope is **all** say `All
   calls are off.`
4. **Backstop line** (every E-code, and every all-off screen), from
   `frost_backstop` (control-spec §5.4):
   - `Frost backstop still armed.` for `armed` and `calling`. While it is
     calling, the backstop band (§4.1) is also shown.
   - `Frost backstop blocked too.` for `blocked`: E10, E26, and E12 W1
     `short`/`welded`.
   - `Frost backstop has no power.` for `no_power`.
   - `Frost backstop status unknown.` for `unknown` (E16).
   - E17 (wiring short): the line follows the live signal. power5 decides
     whether it is blocked.

   The line never says `frost included`. The thermostat's own frost
   protection is off in every all-off fault, and the card says so only in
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

Further rules:

- **Escalation is shown, not hidden.** After an escalation the card changes
  from `Reset` to `Installer reset needed`, and Details says why (`2nd time
  in 24 h`).
- **Codes are documented** so a guest can read one to Stefan by phone.

**Fault kinds** (E12–E14) change the title and the fix, not the code:

| Kind | Title pattern | Fix line |
|---|---|---|
| `open` | `<Channel> not connected` (`W1 not connected`) | `Check the <W1> wire at both ends.` |
| `no_response` | `<Channel> output not responding` | `Check the <W1> wire, then press Reset.` |
| `short` | `<Channel> output stuck on` | `Installer: check the wiring for a short to R.` |
| `welded` | `<Channel> relay stuck closed` | `Installer reset needed. The relay may need replacing. Quote <code>.` |

Channel words:
- W1 is `Heat` (Sun Peaks: `Heat demand`);
- Y1 is `Cooling` (`Cooling demand`);
- G is `Fan`.

A W1 `short` or `welded` fault adds `Frost backstop blocked too: it uses the
same heat wire.`

**E25, power-fail detector fault** (acknowledge class on the first
occurrence, installer class after 3 within 7 days):

```
┌────────────────────────────────────────┐
│ ⚠ Power-fail detector fault        E25 │
│ All calls are off. The thermostat      │
│ can't be sure it would turn calls off  │
│ safely if power were cut.              │
│ Frost backstop still armed.            │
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
│ The room fell to about 4°C, so the     │
│ backup frost circuit called for heat.  │
│ 02:10–05:40 · lowest 3.6°C             │  ← from the trip log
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
- **Kind `after_the_fact`.** The backstop called while the thermostat's
  software wasn't running (found from the latched flag at boot). The time of
  the call is unknown, and the UI never invents one. Line 4 reads `Found at
  07:12 after a restart · time of the call unknown`. Details adds `It
  happened while the thermostat was off for up to 47 min` (the outage
  bound, if known), and `The thermostat's own log can't show when.`
- **`[ OK ]`** acknowledges the alert. Firmware has already recorded the trip
  and cleared its latch (control-spec §2.10), so OK has no hardware effect.
  The trip stays in History with its start, end and lowest temperature.
- The card never says the room is now safe.

**A64, Frost backstop problem** (service; ACK):

| Kind | Line 2 | Next step |
|---|---|---|
| `implausible` | `The backup frost circuit is calling for heat, but every sensor reads 10°C or more.` | `It may be faulty and could keep heating. Contact the installer and quote A64.` |
| `sensor` | `The backup frost circuit's sensor has a fault. It may not heat if the room gets cold.` | `Contact the installer and quote A64.` [pending power5] |

Both say `The thermostat's own frost protection still works while the
thermostat is running.`, unless that is also off (Off with frost disabled,
or a fault), in which case they say so.

**A65, Frost setpoint raised to the minimum** (info): see the card in
§4.7.2.

**A73, 24 V low:**

| Kind | Title | Behaviour |
|---|---|---|
| `low` | `24 V low · new calls held` | Calls already running continue. AUTO, once above 19.2 VAC. Details shows the measured voltage. |
| `brownout` | `24 V too low · all calls stopped` | Card in §3.7. Every call is stopped, and the frost backstop has no power. AUTO when 24 V is back. |

**Bench-only alerts** (`power = dc_injected`; never on an installed unit):

- **A70 `Can't confirm calls`:** `The heat call has been sent for 10 min, but
  the thermostat can't see 24 V to confirm it. It keeps calling.` The status
  line reads `◌ Heat call sent · can't confirm` from the first second.
- **A71 `No 24 V detected on the wires`:** `Outputs are off and no 24 V is
  seen. Calls can't reach the equipment.`

**Code list.** The wording is owned here; numbering, class and scope come
from control-spec §5.3–5.4. "Backstop" is the card's backstop line.

| Code | Title on screen | What still works (line 3) | Backstop | Clears / reset |
|---|---|---|---|---|
| A10 | No valid temperature reading | Fan-only (if G) | Unaffected (own sensor) | AUTO |
| A11 | Built-in sensor fault | Control on a Bluetooth sensor, if one is valid | — | AUTO |
| A12 | Bluetooth sensor lost | Control on the built-in sensor | — | AUTO |
| A20 | *(retired; not shown)* | — | — | — |
| A21 | Power was lost (`… 3 times` when combined) | Everything, after the start-up wait | Card says it had no power either | Shown until OK. On the group card, OK acknowledges the group. |
| A23 | Power backup needs service (line 2 names the cause: charging over 25 min, too hot · charging stopped, or capacity low; §3.7) | Everything. `If power is cut, the thermostat may not report it until power returns.` | — | AUTO |
| A24 | Power backup disabled | Everything. Same risk line as A23. | — | Installer (service) |
| A30 | Update rolled back | Everything, on the previous version | — | OK |
| A31 | Clock not set · schedule paused | Everything except the night setting | — | AUTO on sync |
| A40 | Cooling held · condensation backstop | Heat, Off | — | AUTO |
| A41 | Cooling held · humidity reading too old | Heat, Off | — | AUTO |
| A50 | Restarted 3 times in 30 min | Per control state. Safe mode follows if it repeats (E21). | — | — |
| A60 | Room is cold / frost protection heating | Shows the heat call word. Raised in setup and in faults too. | Stated | AUTO |
| A61 | Heat call not warming the room | The heat call continues | — | AUTO |
| A62 | Frost backstop called for heat (kind `after_the_fact`: `found after a restart`) | Everything | The card is about it | OK (ACK) |
| A64 | Frost backstop problem (kind `implausible` / `sensor`) | Everything | The card is about it | OK (ACK) |
| A65 | Frost setpoint raised to 5°C | Everything, at the floor | — | `Confirm` (admin or installer); info |
| A70 | Can't confirm calls *(bench only)* | Calls continue, unconfirmed | — | AUTO |
| A71 | No 24 V detected on the wires *(bench only)* | — | — | AUTO |
| A72 | 24 V interrupted during a call (also: more than 3 short 24 V dips in 24 h; Details lists them) | Calls restart after the start-up wait; cooling waits its restarted compressor rest | — | AUTO; Reset after more than 3 in 24 h |
| A73 | 24 V low · new calls held / 24 V too low · all calls stopped | `low`: calls already running. `brownout`: nothing. | `brownout`: no power | AUTO |
| E10 | Safety cut-off fault | Nothing: all calls off | **Blocked** | Installer |
| E11 | Interlock fault | Nothing: all calls off | Still armed | Installer |
| E12 | Heat output fault (kind as above) | `open`/`no_response`: cooling and fan. `short`/`welded`: nothing. | `short`/`welded`: **blocked**. Otherwise: still armed, but the W1 path may not work (Details). | `open`/`no_response`: Reset. `short`: Reset, installer on the 2nd in 24 h. `welded`: installer. |
| E13 | Cooling output fault (kind) | `open`/`no_response`: heat, fan, frost. `short`/`welded`: nothing. | Still armed | As E12 |
| E14 | Fan output fault (kind); also `Fan stopped responding during cooling` | Heat and frost; cooling held while G is faulted | Still armed | Reset. The mid-cooling case clears by itself; Reset after 2 in 24 h. |
| E15 | Safety self-test failed | Nothing: all calls off | Still armed | Installer |
| E16 | Output check hardware fault | Nothing: all calls off | **Status unknown** | Installer |
| E17 | Wiring short (too much current) | Nothing: all calls off | Per the signal (power5) | Installer |
| E18 | Output switch too hot | Nothing: all calls off | Still armed | Reset once below 70 °C |
| E19 | Safety timer self-test failed | Nothing: all calls off | Still armed | Installer |
| E20 | Installer settings invalid | Nothing: all calls off | Still armed | Installer |
| E21 | Safe mode | Nothing: `Thermostat stopped` | Still armed | Installer |
| E22 | Setup check failed (`No equipment seen with 24 V present` / `R and C may be swapped` / `Equipment check failed · <step>`) | Nothing: all calls off; A60 still raised | Still armed | Installer (re-run setup) |
| E23 | Settings don't match the board (outputs or power strap) | Nothing: all calls off | Still armed | Installer |
| E24 | *(reserved for v2; not shown)* | — | — | — |
| E25 | Power-fail detector fault | Nothing: all calls off | Still armed | Reset; installer after 3 in 7 days |
| E26 | Output stuck on · channel unknown | Nothing: all calls off | **Blocked** (it may be the heat wire) | Reset after the check passes; installer on the 2nd in 24 h |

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
| Push (ntfy) | A separate line, only if ntfy is on (§4.8.1): `Pushed by ntfy at 14:05` / `ntfy push failed · will retry` / `ntfy push not sent`. It never changes the HA word. |
| Actionable | Every alert states what the device did, what still works, the backstop state (E-codes), and one concrete next step. |
| Wake | Active alerts allow approach-wake at night (§3.3). |
| Repeated restarts | `Restarted 3 times in 30 min` (alert A50), with the last reset reason. |

| `report` | Word |
|---|---|
| `not_sent` | `Not reported` |
| `sent` | `Sent · not confirmed by Home Assistant` |
| `ha_acknowledged` | `Reported to Home Assistant at 14:05` |

**Low room temperature / frost protection (A60).** One code has two
triggers:

- the room is below the cold limit (installer-set, Q16);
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
│ Frost backstop still armed.            │
│ Since 02:40                            │
│ Reported to Home Assistant at 02:41    │
│ [ Details ]                    [ OK ]  │
└────────────────────────────────────────┘
```

**Line 2 always gives the real call state and its reason**, one of:

- `Calling for heat.` (mode Heat)
- `Mode is Off. Frost protection is calling for heat…`
- `Not calling for heat: safe mode (E21). Frost backstop still armed.`
- `Not calling for heat: output fault (E10/E26). Frost backstop blocked
  too.`
- `Not calling for heat: no valid temperature (A10). Frost backstop still
  armed.`
- `Not calling for heat: heat output fault (E12).` followed by the backstop
  state for that kind.
- `Not calling for heat: setup not finished (E22 or commissioning). Frost
  backstop still armed.`
- `Not calling for heat: thermostat frost protection is off. Frost backstop
  still armed. [ Turn heat on ]`
- `Not calling for heat: 24 V too low (A73). Frost backstop has no power
  either.`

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
2. The frost backstop (about 4°C) - a separate circuit in this
   thermostat. Works even if the software stops. Doesn't work without
   24 V power or if the heat wire is shorted.
3. Home Assistant alerts if this thermostat goes offline or an
   independent sensor reads cold - needs Home Assistant, the network
   and the internet.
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
The room fell to about 4°C, so the backup frost circuit called for heat.
Since 02:10 · still calling
```

**Offline** (`binary_sensor.<name>_offline`):

```
⚠ Thermostat offline · Bedroom 2
Home Assistant hasn't heard from this thermostat since 02:14 (15 min).
It may have lost power, Wi-Fi or its network. Home Assistant can't tell
whether it is heating. If it lost 24 V power, its frost backstop can't
run either.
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
Thermostat: <Calling for heat | Off · frost protection 5°C | offline>.
Check the heating system.
<site recovery line, if configured>
```

- The thermostat line is the thermostat's own status word (§4.0) if it is
  connected, or `offline` if not. It is never inferred.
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
physical up/down buttons. A recessed **service button** remains for
recovery, as before.

| Concern | How touch-only handles it |
|---|---|
| Not usable by feel | Large fixed targets in fixed places: `[−]` bottom left and `[+]` bottom right of the setpoint box, the fan shortcut bottom right. Nothing moves between screens. |
| Gloves and cold hands (Sun Peaks) | ≥ 12 mm primary targets. Touch sensitivity is to be tuned for thin gloves on the prototype; thick ski gloves are not expected to work (Q8). |
| Accidental touches | The first touch on a dark screen only wakes it. Swipes do nothing on Home. A hold-repeat needs 0.5 s. |
| Children | An optional `Display › Lock` (admin): `+`/`−` and Mode need a 2 s hold, shown as `Hold to change`. Alerts can still be read. |
| No tactile confirmation | A visible change within 100 ms (target highlight). The relay click confirms a call change; the UI adds no beep of its own (§3.1). |
| Wet or dirty screen | Matte cover; palm rejection (large-area touches ignored). |

**Recessed service button** (pin-press, side or bottom):

| Press | Action |
|---|---|
| Short | Wake |
| 10 s | Restart |
| 30 s at boot | Recovery menu (installer PIN) |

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
   the sensor.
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
    protection is armed, calling or off, and whether the frost backstop is
    still armed.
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
    - Every all-off screen and E-code card says whether it is armed, blocked
      or without power.
    - It is never merged into the thermostat's own heat word.
    - It is never described as something the user can turn off.
33. **Limits are refused visibly, not clamped silently.** Steps beyond a hard
    limit (the frost floor) are greyed out, and a tap explains why.
34. **Notifications use the screen's words.** HA and ntfy notification titles
    are the on-screen alert titles and codes, so one event reads the same
    everywhere.

---

## 7. Open questions for Stefan

Decided since v6 (removed from the list):

| Old Q | Decision |
|---|---|
| Q10 | Touch only |
| Q12 | Square, about 3.5–4" |
| Q18 | Frost 5 °C at both sites; guests can't change it (admin-only) |
| Q20 | No HA package: acknowledgement is built into the integration |
| Q21 | C direct at Mercer Island; adapter in v2 |
| Q22, Q23 | Adapter questions moved to v2 |

1. **Auto (heat/cool) mode:** leave it out of v1? (Recommend yes.)
2. **Fan-only at Mercer Island:** until stopped, or a timer (1 h / 4 h)? Is
   fan-with-heat or fan-with-cooling ever wanted?
3. **Mounting:** keep the Nest location? What size of marks and holes must be
   covered? Mount height? Is it near a window, a heat source or a bedroom
   door?
4. **Schedule:** none (HA does it), or the minimal night setback (§4.5)?
5. **Updates:** automatic when allowed, or only on tap?
6. **Wake:** should walking past light the screen, or only a hand or touch?
   The trade-off is light in the hallway and screen heat.
7. **Wi-Fi setup** from a phone (QR or BLE), with the keyboard as a fallback?
8. **Gloves at Sun Peaks:** is bare-hand or thin-glove use enough?
9. **Guests (Sun Peaks):** setpoint limits? Reset after a stay? Languages?
10. **PINs:** who holds the admin PIN at each site? Should the installer PIN
    be Stefan's alone? Is a child lock (`Hold to change`) wanted at Mercer
    Island?
11. **Always-on:** default `Off` until the bench measures screen heat at the
    sensor, then `Daytime` or `Always`? Night digits would favour an AMOLED
    panel (§2.2).
12. **Units at Mercer Island:** °F assumed. Correct?
13. **Sun Peaks radiant type:** slab, thin floor or panels? Is there a floor
    sensor?
14. **Sun Peaks mount locations:** sun, fireplace, entry drafts, boot area?
15. **Who gets notifications** (Stefan's phone, a property manager)? Through
    HA, ntfy, or both?
16. **Low-temperature alert limit** on the device (A60) per site? The HA cold
    alert defaults to 7 °C (§4.18).
17. **Site recovery line** for the HA offline and cold notifications at Sun
    Peaks: is the zone controller's manual R–W switch the right instruction,
    and who may operate it?
18. **Site contact line** on installer-class fault cards (e.g. `Call
    Stefan`), and should it differ per site?
19. **Equipment observation check reminder:** after a skip, remind again at
    30 days, or only after configuration changes?
20. **ntfy:** a self-hosted server or ntfy.sh with an access token? Which
    alerts (§4.8.1 `Send` default)?
21. **Clock after a power cut:** if nobody changed anything since the
    restart, apply the night setting as soon as the clock syncs? (UX and
    firmware both propose yes.)

---

## 8. Mapping onto control-spec §2 (shared state map)

`control-spec.md` v8, §2, §3.5, §5.4 and §7.3–7.5 (hw-firmware, `docs/gate1`
@ `733c4b8`), is the single state map and alert table. The UI renders these
signals and derives nothing (rule 26).

- Every value below has exactly one UI rendering.
- `—` means "nothing shown", by design.
- A spec value missing here, or a word here without a spec value, is a
  finding.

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
| | `safe_mode` | E21 card. Home `Thermostat stopped · safe mode` with `Frost backstop still armed`. Setpoint and mode controls are disabled with the reason. |
| | `commissioning` | Setup screens (§4.7). Home and HA `⚙ Setup in progress · outputs off`, or `⚙ Setup needs finishing` after a configuration change. |
| `power` | §8.5 | |
| `holdup` | `charging` / `ready` / `hot` / `degraded` / `disabled` | **Diagnostic only**: Settings › Power › Diagnostics (§4.12). Never on Home. Alerts A23 and A24 only. |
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
| `open` | `<Channel> unavailable · <Channel> not connected` (E12–E14 `open`) |
| `off_confirmed` | — (the call word comes from `call`) |
| `off_no_ac` | `⚠ No 24 V detected`; A71 after 60 s (bench). During a ride-through or `brownout`: nothing extra (§3.7). |
| `settling` | The previous word is held, bounded (E16 after `T_SETTLE_MAX`) |
| `not_present` | Hidden |

W1 conducting because of the backstop is not shown through `out[W1]` or
`call[W1]`; `frost_backstop` renders it (§8.6a).

### 8.5 `power` (§2.4) and `ota` (§2.5)

| `power` | UI |
|---|---|
| `dc_injected` | `Bench power` chip on Home and in Settings › Power |
| `c_ok` | Settings › Power `Powered by C wire` |
| `ride_through` | Display unchanged. Afterwards a `power dip` History entry and the Y1 compressor-rest wait (§3.7). |
| `ac_gap{t, source}` (event) | No screen change at the event. History `24 V interruption (gap / power-fail / trip)`. Y1 `WAITING (R_MIN_OFF)` with the restarted countdown. A72 for `trip`, or after more than 3 dips in 24 h. `pf` follows A21/E25. |
| `brownout` | Screen normal. Every channel with demand `⏸ … held · 24 V low`. A73 `brownout` card. `frost_backstop = no_power`. Recovery without a reboot: boot-rule waits as `◔ Waiting · … after restart`. |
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
| `mode = off`, `frost = disabled` | `Off · frost protection off`, with `Frost backstop still armed` | — |
| `mode = off`, `frost = armed` | `Off · frost protection 5°C` (device unit; °C stored, shown in 0.5 °C / 1 °F steps) | — |
| `mode = off`, `frost = active`, W1 `on_confirmed` | `● Off · calling for heat (frost protection)` | A60 |
| `mode = off`, `frost = active`, W1 `on_unconfirmed` (bench only) | `◌ Off · heat call sent (frost protection) · can't confirm` | A60 (+ A70 after 10 min) |
| `mode = cool` / `fan`, `frost = active` | Cooling `⏸ Cooling held · frost protection`; the fan keeps its word; second line `● Calling for heat (frost protection)` | A60 |
| `control = safe_mode` (any mode) | `Thermostat stopped · safe mode`, with the backstop line | E21 |
| All-scope fault | `All outputs off · <fault>`, with the backstop line (§4.1 table) | the E-code |
| `power = brownout` | Per-channel `24 V low` holds; `Frost backstop has no power` | A73 `brownout` |
| `power` ∈ `shutdown` / `dark` | Dark | A21 |

The thermostat's frost protection never runs in safe mode or an all-scope
fault, and no frost-protection word is shown there. HA shows `hvac_mode` off,
`hvac_action` heating, `call_reason` frost, and
`binary_sensor.<name>_frost_protection_active` on.

### 8.6a `frost_backstop` (§2.10)

| Value | UI |
|---|---|
| `armed` | Detail screens only: `Frost backstop armed` (Settings › Frost; all-off screens `still armed`) |
| `calling` | Home band `⚠ Frost backstop calling for heat` in every `control` state. Y1 `⏸ Cooling held · frost backstop calling`. A62. |
| `blocked` | On the blocking fault's card and all-off line: `Frost backstop blocked` (E10, E26, E12 W1 `short`/`welded`) |
| `no_power` | A73 `brownout` card (`… has no power either`); `shutdown` is dark, so the next boot's A21 says it |
| `fault` | A64 card; Settings › Frost `Problem` |
| `unknown` | E16 card `Frost backstop status unknown` |

Thresholds `about 4°C on / 6°C off` are shown read-only from `capabilities`
**[pending power5]**.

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
| A64 kind `implausible` / `sensor` | §4.14 table |
| A73 kind `low` / `brownout` | §4.14 table |
| E12–E14 kind `open` / `no_response` / `short` / `welded` | §4.14 kinds table |
| E22 | `Setup check failed · <reason>`, including `Equipment check failed · <step>` |
| `report = not_sent` | `Not reported` |
| `report = sent` | `Sent · not confirmed by Home Assistant` |
| `report = ha_acknowledged` + `reported_at` | `Reported to Home Assistant at 14:05` |

| `ha_link` (per paired client) | UI |
|---|---|
| `connected` | — on Home. Settings `Connected`. |
| `lost` | Home crossed-network icon **only if no client is `connected`** (§4.9). Settings `Not connected since 14:02`. |
| `never` | Settings `Paired · never connected`. No Home icon. |

Pairing (§7.3): the code, lockout and client count render as in §4.8. They are
device-local screens, not published signals.

### 8.8 HA entities and attributes (§7.4, §7.5)

The custom integration uses a local WebSocket; there is no MQTT.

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
  `ota`, `control`, the paired-client count, and the commissioning record
  (passed / failed / skipped, date or `date pending`).
- **Integration-side:**
  - `binary_sensor.<name>_offline`;
  - `binary_sensor.<zone>_cold`;
  - `binary_sensor.<zone>_cold_sensor_lost`.

  Texts are in §4.18; thresholds are configurable in the integration's
  options.
- **No fan** entity, fan mode or fan attribute without G.

### 8.9 UX concerns about control-spec (for hw-firmware and hw-lead; not edited here)

**Closed by v8:**
- the v6 A21 `combined` reference and group acknowledgement (U29);
- `outage_s` versus `outage_max_s` (U29);
- the v6 new items 1 (A75 retest status) and 2 (`R_RECHECK` OTA), both void
  with the adapter (U20).

**New in v7:**

1. **No signal for a skipped observation check.**
   - Lead ruling: the check is prompted and skippable, the skip is recorded,
     and a low-priority reminder appears.
   - control-spec §2.7 defines only a pass/fail record.
   - Proposal:
     - a record `result ∈ {passed, failed, skipped}` with the date or
       `date_pending`;
     - a published `commissioning_check_due: bool`, set after a skip and
       after any configuration change, and cleared by a pass;
     - in HA, a diagnostic attribute only (not an alert).
   - Until then the UI keeps the skip and the reminder locally.
2. **°F maximum for frost.**
   - 12 °C displays as 54 °F (53.6 rounds half up), but 54 °F entered is
     12.2 °C, which the device rejects (`rejected_out_of_range`).
   - UX caps °F entry at 53 °F.
   - Proposal: the spec states that °F entry converts and then compares
     with tolerance. Or capabilities publishes `frost_max_f = 53` and
     `frost_min_f = ceil(floor in °F)`, so that the UI and HA agree.
   - The same check applies to the floor if power5 moves it off a whole °F
     (e.g. 5.5 °C = 41.9 °F → minimum 42 °F).
3. **Home's offline icon with two clients.** UX shows it only when no client
   is `connected` (§4.9). Please confirm, or add a device-level summary
   (`ha_any_connected`) so HA and UI agree.
4. **Admin PIN recovery** isn't specified. Proposal: the installer can reset
   the admin PIN; there is no recovery from HA. A factory reset clears both,
   but keeps nothing of the installer configuration, so the unit goes back
   to commissioning.
5. **PIN lockout** (5 wrong → 5 min) is UX's proposal for both PINs. The spec
   only says the PINs are never sent or logged. Please confirm, and that
   lockout survives a restart.
6. **ntfy direct push** (lead, 2026-12-10) has no spec signals. Proposal:
   - an admin settings record `ntfy{enabled, server, topic (secret), token
     (secret), level}`;
   - a per-alert `push ∈ {off, not_sent, failed, accepted}` with `pushed_at`,
     kept separate from `report`;
   - a device-level `ntfy_status{last_sent_at, last_error_at, last_error}`;
   - a `test` command.

   Also:
   - Topic and token are stored as secrets: never published, never in logs
     or `snapshot`, only `set` / `not set`.
   - Whether HA admin users may set them through the integration (UX: yes,
     write-only) is a firmware/lead decision.
   - TLS needs the clock, so pushes queue until `time = synced`.
7. **A62 `after_the_fact` wording** relies on the outage bound in the alert.
   Please confirm A62 carries `outage_max_s` (or a reference to the A21 of
   the same boot), so the UI doesn't have to join them.
8. **E12 W1 `open` / `no_response`** and the backstop: the backstop drives W1
   through the same terminal, so an open W1 likely defeats it too, though
   §5.3 says "continues". UX shows `still armed` with a Details caveat
   (`the heat wire may not be connected`). Please confirm with power5.

---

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
| Tasks | A family member and a first-time guest, unaided: read the room temperature, change the setpoint, turn the fan on and off (Mercer Island), say what "Waiting" means, and find what an alert asks them to do |
| Sensor display | The displayed temperature equals the value used by control (same source, same rounding) in firmware screenshots |
| Backstop shown | With `BACKSTOP_CALL` injected on the bench: the band is on Home in normal, Off, commissioning and safe mode, and with an all-off E fault (firmware screenshots of each). Cooling shows `held · frost backstop calling`. A62 persists after release until OK. An `after_the_fact` A62 appears after a power cycle with the latch set. |
| Backstop line on faults | Every E-code card in firmware screenshots carries the right backstop line (`still armed` / `blocked` / `no power` / `unknown`) per the §4.14 table |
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
  - **Panel:** square 480×480, about 3.5–4". The RGB parallel interface's GPIO
    count against relays, read-back, sensors and the wake sensor; PSRAM frame
    buffer; EMI near the relays; heat. Is there a SPI/QSPI square option with
    frame memory (§2.2)?
  - **Heat:** backlight current and **sensor self-heating at the three
    brightness levels** (TH2 / HD-9), which decides the always-on default.
  - **Backstop status:** bits and latch (`BACKSTOP_CALL`, `BACKSTOP_TRIPPED`,
    the sensor fault), with thresholds and tolerances (they set the frost
    floor and the read-only text). A bench injection that causes a backstop
    call, so the §9 screenshots can be captured.
  - **Wake:** far-field wake sensor.
- **hw-mechanical:**
  - square face about 85–100 mm *est.*, covering the Nest marks;
  - matte cover;
  - a recessed service button;
  - the sensor vent low and away from the backlight and processor;
  - corner radius versus touch targets (≥ 3 mm clear).
- **hw-firmware:**
  - §8 is mapped one-to-one against control-spec v8 §2, §3.5, §5.4 and §7.
  - Please answer §8.9 items 1–8: the skipped-check record, the °F frost max,
    the offline icon with two clients, admin PIN recovery, PIN lockout, ntfy
    signals, the A62 outage bound, and W1 `open` with the backstop.
- **hw-lead:**
  - Stefan questions Q8, Q10, Q15–Q20 (§7);
  - the ntfy spec items (§8.9 item 6);
  - the power5 placeholders: backstop thresholds and tolerances, the frost
    floor, E17 backstop scope, and the power strap.
