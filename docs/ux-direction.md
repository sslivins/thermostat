# UX and industrial-design direction (draft v10)

Status: **proposal by hw-ux, Gate 1 round 10 (issue #1).** This is design
direction only. Nothing here has been built, shown on a panel or tried by a
person. Numbers marked *est.* are estimates; hw-electronics and
hw-mechanical replace them with datasheet calculations and then bench
measurements. Panel families are examples only: **availability, pricing and
exact specifications are unverified**.

Inputs:
- hw-lead rescope ruling, issue #1 comment 7604882437 (Stefan, 2026-12-10
  16:06): conventional **solid-state** design, no relays, no electronic frost
  backstop, an **external mechanical low-limit** at the furnace or zone
  controller.
- `docs/gate1` @ `6b1c158`. `requirements.md`, `architecture.md`,
  `power-architecture.md` v6.1 and `control-spec.md` v11.1 there still
  describe the relay and backstop design; **the ruling supersedes them**
  where they differ.
- **Pending:** control-spec v12 (hw-firmware, a new compact error and alert
  table) and power-architecture v7 (hw-electronics, which decides whether any
  backlight cap stays).

**Codes are provisional.** Alerts in this draft are named, not numbered. The
`v11 ref` column in §4.14 gives the old code only to help firmware align;
v12's codes replace it in one pass when the table lands. Where this document
needs a state or field v11 didn't have, it is listed in §8.2 as a proposal
for v12, not a decision.

### Changes from v9.1

- **Removed** (no longer in the product): every frost-backstop state, line,
  band, card and setting (and its alerts: called for heat, disabled by
  jumper, problem); the `BS_DISABLE` jumper; `blocked{…}` reasons including
  `kick_arb` and `ext_y1`; relay-driver fault; "powered from outside" as a
  separate fault; steering/changeover relay; relay clicks, `RAIL_DROP`,
  fan blip; daily output self-test and relay check; relay life; charge
  inhibit; the installer service menu's per-latch clears; welded contacts.
- **Backlight caps:** reduced to one **(pending power v7)** paragraph. The
  legibility requirement stays: panel full white ≥ 300 cd/m², cover
  reflectance ≤ 2 % (§3.4).
- **Added:**
  - **Install and wiring check** using per-terminal voltage sense (§4.7.1);
  - **Mechanical low-limit confirmation** by the installer, recorded and
    shown, with a reminder until done (§4.7.3);
  - **Output stuck on** alarm (§4.14.1);
  - **Power lost** behaviour on screen and in HA: outputs open within 2 s,
    last-gasp message, re-sequence on return (§3.6, §4.18);
  - **Heat wire on from outside** wording, so a low-limit call at the
    furnace is not mistaken for a fault (§4.14.2);
  - a **frozen-screen** ask: a hung MCU must not leave a stale "Calling"
    on a self-refreshing panel (§3.1, Handoffs).
- **Kept:** profiles, square 480×480 touch-only layout, the three bands,
  call-not-equipment wording, wake model, roles and PINs, frost 5 °C floor
  (admin), A60-style cold alert, WebSocket HA, ntfy, offline-is-unknown,
  `Thermostat calls stopped` (never "All outputs off"), §7 questions with the
  lead's defaults.

Earlier history is in git (`git log -p docs/ux-direction.md`). Nest is a
usability reference only, not a design to copy.

**Authority:** the control spec is the single state map and alert table for
firmware, UI and HA. This document defines **words and layout only**. Where
the two disagree, the control spec governs behaviour and this document is
corrected; UX concerns go in §8.2.

---

## 0. Equipment profiles and what the UI can know

### 0.1 Profile contract

| | **Direct equipment** (Mercer Island) | **Demand signal** (Sun Peaks) |
|---|---|---|
| Wires | Rh, W1, Y1, G, plus **C on a spare conductor** [assumption, to confirm on site] | Rh, C, W1, Y1; **no G** [fact] |
| Power | C wire, ≤ 4.5 VA, supercap hold-up (about 10 F) [ruling] | Same |
| W1 | Call to the gas furnace | Heat **demand** to the zone controller |
| Y1 | Call toward the heat-pump condenser (cooling only) | Radiant cooling **demand** to the zone controller |
| G | Fan call; **fan-only one tap from Home** | Absent: **no fan anywhere** (screen, settings, HA) |
| Outputs | Solid-state, isolated, **silent** (no click) | Same |
| Equipment protection | Firmware compressor min-off/min-run, furnace min-run; furnace high-limit and condenser protections are relied on | Zone controller and plant; no compressor timers on zone demand |
| Response speed | Forced air, minutes | Radiant, hours: "slow system" wording (§4.15) |
| Freeze | Rarely freezes | 5 zones, unoccupied periods. Firmware frost setting, the **mechanical low-limit** at the zone controller, HA offline/cold alerts (§4.17) |
| Condensation | n/a | Mixing valve is primary; thermostat backstop is a configurable secondary (§4.16) |
| Units | °F [default, Q12] | °C |
| Users | Family | Family and guests |

**v2 note:** the furnace adapter (C from a 4-wire run) is deferred to v2; its
UX will be designed with it.

### 0.2 What the thermostat can and cannot observe

| Known to the thermostat | Not known |
|---|---|
| Its own mode, setpoint and the calls it intends | Whether the furnace, condenser, blower, pump or plant runs |
| **Per-terminal voltage sense** on W1, Y1, G (and R/C): whether its own switch conducts with 24 V present (call confirmed), whether a terminal is energised when it isn't calling (stuck on, or powered from outside), and whether a load appears connected (as far as v12/power v7 define it) | **Why** a terminal is energised without a call: its own shorted switch, a wiring short, or another device (such as the mechanical low-limit closing R–W at the furnace). With a master switch fitted, firmware can tell "own switch" from "outside" (§4.14.2); without one it can't. |
| Whether 24 V is present and adequate; when it was lost (AC-present detector) | Transformer load from other equipment |
| Its own timers (min-off, min-run, start-up wait) | Delays inside the equipment |
| Sensor readings and their age | Whether surfaces are safe from condensation |
| Wall-clock time **only after network time sync** (no RTC) | Time of day after a restart, before sync |
| — | **The mechanical low-limit:** whether it is fitted, set right or working. Only the installer's confirmation (§4.7.3) and, at most, inferred W1 activity are available. |
| — | Whether an alert sent to HA or ntfy reached a person |

UI rule: **show only the left column, and say so when it matters** (`The
thermostat can't see whether the furnace is running`).

### 0.3 Consistency

Checked against the lead ruling. `requirements.md`, `architecture.md` and
`power-architecture.md` on `docs/gate1` @ `6b1c158` still describe relays,
clicks and the backstop; they are superseded and are expected to be
rewritten for the full Gate 1 review. This document has no relay, click,
backstop, jumper, kick-arbiter or relay-life content left.

---

## 1. Users and context

| Aspect | Assumption / requirement | Design consequence |
|---|---|---|
| Mounting | Wall, hallway, at the old Nest location (Mercer Island); existing locations at Sun Peaks | Cover the old footprint (size **unconfirmed**, Q3). Height inherited, ~1.3–1.5 m (**unconfirmed**). |
| Viewing distance | **Glance** 1–3 m walking past; **interact** 0.3–0.5 m | Two type tiers |
| Viewing angle | From above, below and the side | IPS or OLED; no TN |
| Lighting | Dark at night; daylight and window glare by day | Ambient-driven brightness, night cap, dark theme, matte cover |
| Users and roles | **User**: family, children, **guests at Sun Peaks**. **Admin**: household admin (admin PIN; HA admin users). **Installer**: wiring and commissioning (installer PIN). | Word **and** icon on every control; no gesture-only tasks. Never the word "owner". |
| Frequency | A few interactions a day; fan-only often at Mercer Island | Optimise: read temperature, change setpoint, toggle fan, notice an alert |
| Accessibility | Older relatives, low vision, colour-vision deficiency, cold hands or gloves | Large targets, high contrast, colour never the only cue, no time pressure |
| Connectivity | HA optional; fully usable standalone | No daily task needs a phone or HA |

**Legibility targets** (derived; verify on a prototype). 20/20 acuity is about
1.45 mm letter height per metre; use 3–4× that.

| Tier | Distance | Min. cap height | Used for |
|---|---|---|---|
| Glance | 2 m | **≥ 12 mm** | The one primary value on Home |
| Primary | 0.5 m | **≥ 6 mm** | Setpoint, mode, call word, alert title |
| Secondary | 0.5 m | **≥ 2.5 mm** | Labels, source, countdowns |
| Floor | 0.4 m | **≥ 2.0 mm** | Nothing smaller anywhere |

Touch targets **≥ 9 mm**, **≥ 12 mm** for `+`/`−` and the fan shortcut, with
**≥ 2 mm** gaps and **≥ 3 mm** clear of corners.

---

## 2. Form factor

**Decision (Stefan): square capacitive touch panel, about 3.5–4", 480×480
class, touch only (no ring, no dial).** Same panel at both sites.

| Diagonal | Active area | Pitch | 9 mm | 12 mm | 2.0 mm cap |
|---|---|---|---|---|---|
| 3.5" | ≈ 63 × 63 mm | ≈ 0.13 mm | ≈ 69 px | ≈ 92 px | ≈ 15 px |
| 4.0" | ≈ 72 × 72 mm | ≈ 0.15 mm | ≈ 60 px | ≈ 80 px | ≈ 13 px |

*est.* from the diagonal. Square layout: a vertical stack of measured (top),
requested (middle) and call (bottom band). About 30–36 characters per line at
the secondary size; status words fit 30.

**Panel families** (examples; availability unverified):

| Family | Notes |
|---|---|
| **Baseline:** 480×480 IPS, QSPI with on-panel frame memory, integrated capacitive touch | Few pins; MCU renders once and idles. **Frame memory keeps the last image if the MCU hangs** (§3.1 rule 7). |
| ST7701S 480×480 4" RGB-parallel + GT911 | Reference for look and size; pin budget is hw-electronics' call now that relay read-back lines are gone |
| Square AMOLED (QSPI) | True black at night; burn-in. Only if night digits are wanted (Q11) |

UX needs from the panel: wide viewing angle, smooth dimming to a very low
level, **full white ≥ 300 cd/m² (400 preferred) and a cover reflectance
≤ 2 %** (AR or optically bonded), so text stays legible in a sun-lit hallway
(§3.4).

**Enclosure (hw-mechanical):** face about 85–100 mm square *est.*, covering
the Nest marks (Q3); flat, square, not a Nest look-alike; matte cover; sensor
vent low and away from backlight and processor; a recessed **reset button**
reachable only with the body off the wall plate (§5). No jumper.

---

## 3. Wake model and power-aware behaviour

### 3.1 Principles

1. **Control first.** The control loop, interlock, timers and alarms never
   wait for the UI.
2. **Dark when nobody is there, by default** (heat at the sensor and night
   comfort, not energy). Always-on is an admin setting (§3.5).
3. **Static when lit.** Redraw on change; countdowns at most every 10 s.
4. **The first touch on a dark screen only wakes it.**
5. **Alerts are shown on every wake.**
6. **Silent outputs.** There is no click. The call band is the feedback; the
   UI adds no beep (Q21).
7. **A frozen screen must not lie.** With a frame-memory panel, a hung MCU
   leaves the last image lit. The hardware watchdog that cuts the drives must
   also **blank the panel or cut the backlight** (or reset the MCU so it
   redraws) within the same time. Handoff to hw-electronics.

### 3.2 Display states

```
             approach (far-field)                 touch
   ┌──────┐ ───────────────────► ┌────────┐ ───────────────► ┌──────────┐
   │ DARK │                      │ GLANCE │                  │ ACTIVE   │
   │ off  │ ◄── no motion ────── │ read   │ ◄── idle ─────── │ interact │
   └──────┘     T_glance         └────────┘     T_active     └──────────┘
      ▲                    touch (wake only) ────────────────────▲
```

| State | Shows | Exit |
|---|---|---|
| DARK | Nothing | Approach → GLANCE (unless suppressed); touch → ACTIVE (wake only) |
| GLANCE | Home with any alert banner, ambient-scaled, night-capped | No motion `T_glance` (20 s) → DARK; touch → ACTIVE |
| ACTIVE | Any screen | `T_active` (60 s) after last touch → Home → DARK |

Settings, pairing and setup screens stay on until left or the PIN session
ends. Values are proposals for prototype tuning.

### 3.3 Wake sources

- **Approach** at 1–2 m (far-field, PIR class; UX recommendation). At most one
  approach-GLANCE per 60 s; none at night.
- **Touch**, always.
- **Alert:** with an active alert (not info), the next approach wakes to
  GLANCE even at night, at the night cap. The screen never wakes by itself in
  an empty room.

### 3.4 Screen heat, brightness and legibility

- With a C wire the limit is **heat at the built-in sensor** (bench TH2).
  Three levels: **night cap**, **dim glance**, **active** (ambient-scaled).
  Always-on is offered only at a level whose sensor offset is within budget
  or compensated.
- **Backlight caps (pending power v7).** v9 capped brightness by the number
  of relay coils held. With solid-state outputs that reason is gone. If
  power v7 keeps any cap, the UI rule is unchanged: the brightness slider
  marks the cap and says why (`Limited to N % · power limit`), stores the
  preference for later, and renders high-contrast (no essential mid-grey)
  while capped. If v7 drops caps, this paragraph is deleted.
- **Legibility requirement (kept):** at 2000 lux on the face, primary text
  needs about 7 : 1. With a 2 % cover that needs ≥ 77 cd/m² lit white; at
  full brightness a ≥ 300 cd/m² panel gives about 32 : 1 *est.*, so the
  margin is comfortable. A plain 4 % cover still works at full brightness but
  fails if any cap below about 50 % returns. Hence: **panel ≥ 300 cd/m²,
  cover ≤ 2 %**.

### 3.5 Night and always-on

- **Night** (ambient below a threshold): no approach wake except for alerts;
  touch wakes at the night cap; dark theme. The screen never lights a dark
  room by itself.
- **Always-on** (admin, `Display › Always on`): **Off** (default until bench
  TH2), **Daytime** (dim Home by day), **Always** (dim by day, night-cap
  digits at night). Approach or touch raises it to normal brightness.

### 3.6 Power: 24 V low, power lost and return

The power state comes from the power manager; the UI shows it. There is one
power source in v1 (C wire) plus `Bench power` (isolated DC injection, shown
as a chip on Home so a bench unit is never mistaken for an installed one).
There is no power stealing and no "running on backup" state.

**24 V low.** Below the low threshold (values per v12/power v7): calls already
running continue, new calls are held, `⏸ Heating held · 24 V low` with no
countdown; alert `24 V low` after 60 s; AUTO when it recovers.

**Power lost** (R/C lost; AC-present detector):

| Phase | What happens | Screen | HA / phone |
|---|---|---|---|
| Short dip, below the detector | Nothing | Nothing | Nothing |
| **Loss detected** | **All outputs open within 2.0 s** (hardware). Supercap keeps the logic up. | Backlight off at once; touch does nothing until 24 V returns (pending power v7: a dim static `Power lost · calls stopped` screen only if the budget allows) | **Last-gasp:** `Power lost` sent to HA over the open session, then ntfy if enabled and the budget allows (pending power v7). Sent only if already connected; never guaranteed. |
| **Power back before the hold-up runs out** (no restart) | Calls re-sequence: start-up wait, compressor min-off restarted from the loss | Home shows the honest waits (`◔ Waiting · cooling call in about 5 min · after power loss`). Card `Power was lost · off for 40 s` (exact: the device measured it). | `Power restored` clears the last-gasp state |
| **Hold-up runs out** | State saved; device off | Dark | HA goes unavailable after 90 s; the integration's offline alert after 15 min (§4.18) |
| **Power back after a restart** | Normal boot, start-up wait and min-off | Home with the `Power was lost` card (below) | The device reports the alert on reconnect |

`Power was lost` card (after a restart):

```
┌────────────────────────────────────────┐
│ ⚠ Power was lost                       │
│ The thermostat lost 24 V power and     │
│ stopped every call. Power is back;     │
│ calls restart after the start-up wait. │
│ Off for up to 12 min                   │
│ Nothing in this thermostat could call  │
│ for heat while the power was off.      │
│ Check the 24 V transformer if this     │
│ repeats.                               │
│ Reported to Home Assistant at 14:15    │
│ [ Details ]                    [ OK ]  │
└────────────────────────────────────────┘
```

- **Outage length:** exact when the device stayed up (`off for 40 s`); after
  a restart, `Off for an unknown time` (`· clock not set yet` before sync),
  updated in place to `Off for up to N min` at the first sync. Always worded
  as a bound; never a start time it doesn't know.
- **Several cuts before sync** are grouped on one card: `Power was lost 3
  times · up to 47 min in total`. `OK` acknowledges the group.
- Details: `The heating can't run without 24 V either, if the transformer is
  off. The mechanical low-limit at the furnace needs the same 24 V.` (Sun
  Peaks: `…at the zone controller…`.)
- **Repeated dips:** more than 3 detected losses in 24 h raise `24 V keeps
  dropping` (warning) with Details listing them.
- **During an update:** a download restarts from the beginning; a cut during
  the post-update check rolls back (`Update rolled back`).

**Supercap ("power backup")** is diagnostic only: Settings › Power ›
Diagnostics and an HA diagnostic entity, never a status word or wait
reason. Only a service fault is an alert (`Power backup needs service`, text
pending power v7), with the risk line `If power is cut, the thermostat may
not report it until power returns.`

---

## 4. Screen inventory and states

Wireframes are for the **square 480×480 panel**: 40 characters × about 18
rows, layout only. `[ ]` is a touch target. Text after `←` is annotation.

### 4.0 Three things that are never confused

| Concept | Rule | Example |
|---|---|---|
| **Measured** | Top band, largest number, unboxed, with its source | `21.5°` / `Inside · Hall` |
| **Requested** | Middle band, boxed, with a verb | `Heat to 20.0°` |
| **Call** | Bottom band, icon plus fixed words | `● Calling for heat` |

There is no "equipment state" on the thermostat: the equipment is not
observed (§0.2).

**Status vocabulary** (fixed words; ≤ 30 characters; detail on a second line
or behind a tap). Signal names are v11-style placeholders until v12 (§8):

| Word | Meaning | Example |
|---|---|---|
| **Calling for heat / cooling / fan** | Firmware calls **and** terminal sense confirms its own switch conducts with 24 V present. Not proof the equipment runs. | `● Calling for heat` |
| **… call sent · can't confirm** | **Bench only:** calling, no 24 V reference to confirm. | `◌ Heat call sent · can't confirm` |
| **Not calling** | Mode on, no call | `○ Not calling · at 20°` |
| **Waiting** | Call needed, held by **this thermostat's** timer; exact time | `◔ Waiting · cooling call in about 4 min` |
| **Ending** | No longer needed, held on by min-run or fan overrun; exact time | `◔ Ending · heat call ends in about 2 min` |
| **Held** | Call needed, blocked by a condition with no fixed end; reason always shown | `⏸ Cooling held · condensation backstop`, `⏸ Heating held · 24 V low` |
| **Off** | Mode off (frost wording in §4.1) | `Off · frost protection 5°C` |
| **Unavailable** | Channel faulted, or not installed | `Cooling unavailable · output fault` |
| **… stuck on** | Terminal energised while this thermostat isn't calling, own switch suspected (§4.14.1) | `⚠ Heat output stuck on` |
| **… on from outside** | Terminal energised, master open or own switch cleared: something else powers it (§4.14.2) | `Heat wire on from outside` |
| **… state unknown** | Terminal sense can't be trusted; every earlier word is withdrawn | `? Heat output state unknown` |
| **Setup in progress** | Commissioning; firmware makes no call except a check step | `⚙ Setup in progress · thermostat calls stopped` |

Display rules:

- **Words come from the intent and the confirmed terminal only.** A raw
  request never produces `Calling`.
- **"All outputs off" is never used.** Firmware stopping reads `Thermostat
  calls stopped`; any configured terminal not confirmed off is named on the
  next line: `Not confirmed off: W1 (stuck on)`, `all outputs (state
  unknown)`.
- **A timer and a condition together** show **Held** with the reason; Details
  adds the timer.
- Short transitions after a switch edge keep the previous word (no flicker);
  firmware bounds them.
- Countdowns only for the thermostat's own timers: whole minutes, rounded up,
  `less than 1 min` at the end, updated at most every 10 s.

Profile detail (tap the status line): Direct: `The thermostat is calling the
furnace on W1. It can't see whether the furnace is running.` Demand: `Heat
demand sent to the zone controller. The zone controller and plant decide
when the pump and heat source run.`

**Units:** °F in 1 °F steps; °C in 0.5 °C steps; installer setting shown
read-only to users. **Colour** is secondary, always with a word and icon:
heat orange, cool blue, fan teal, off grey, warnings amber, faults red outline
with ⚠. Check with a colour-vision simulation and on the prototype.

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

Off, frost protection calling:

```
┌────────────────────────────────────────┐
│ ⚠ Room is cold: 4.5°C        [ View ]  │  ← alert banner
│                                        │
│                 4.5°C                  │
│                Inside                  │
│                                        │
│     ┌────────────────────────────┐     │
│     │   Off · frost protection   │     │
│     │   5°C        [ Turn on ]   │     │
│     └────────────────────────────┘     │
├────────────────────────────────────────┤
│ ● Off · calling for heat (frost        │
│   protection)                          │
└────────────────────────────────────────┘
```

- **Mode chip** opens Mode (§4.3). **Source** shows the controlling sensor and
  its age, amber when stale (§4.10).
- **Status-bar icons** only when relevant: HA not connected (primary client,
  §4.9), clock not set (§4.5), update (§4.13), `Bench power`.
- **Active alert** replaces the top line with a banner until it clears.
- **Fan shortcut** only with G; otherwise the space is empty.
- **Off line:**

  | Frost | Off line |
  |---|---|
  | on, not calling | `Off · frost protection 5°C` (`41°F` at Mercer Island) |
  | calling | `● Off · calling for heat (frost protection)` plus the `Room is cold` banner |
  | off (admin) | `Off · frost protection off`, second line `Low-limit at the furnace only` (Sun Peaks: `…at the zone controller only`) in amber; if the low-limit isn't confirmed (§4.7.3): `Nothing in this house is set to prevent freezing` in amber |

- **Cool or Fan mode with frost calling:** `⏸ Cooling held · frost
  protection`; the fan keeps its word; a second line `● Calling for heat
  (frost protection)`.
- **Safe mode and all-scope faults:** the call band reads `Thermostat calls
  stopped · <short fault name>` (safe mode: `Thermostat stopped · safe mode`),
  then the `Not confirmed off:` line if any.
- **Heat wire on from outside** (§4.14.2) shows as an info line under the call
  band, never as this thermostat's heat word.

### 4.2 Adjust setpoint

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

- One step per tap; hold repeats after 0.5 s at about 4 steps/s. Saved at
  once; the controller acts after 1.5 s idle; Home after 3 s or `Done`.
- **Effect line** from the control spec: `Will call for heat`, `Heat call
  will end`, `Waiting · cooling call in about 4 min (compressor rest)`, `No
  change to calls`. Sun Peaks adds the slow-system note (§4.15).
- At a limit: `Highest heat setting is 30°C`. Remote change, next wake:
  `Set to 20° by Home Assistant at 14:05`.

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

- Mercer Island **Heat, Cool, Fan, Off**; Sun Peaks **Heat, Cool, Off** (Off
  full width). Unconfigured modes are **hidden**; configured but unavailable
  ones are disabled with a reason.
- Selecting applies at once and returns Home. **A changeover is never shown
  as immediate:** `Heat call ends in about 2 min (minimum run). Cooling call
  can start in about 7 min.`
- **Heat and cool are never called together** (hardware lockout plus
  firmware). **Auto mode is not offered in v1** (Q1).

### 4.4 Fan-only (direct profile with G only)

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

- `[✣ Fan]` switches to Fan and remembers the previous mode, which `[Stop
  fan → Heat]` names. Optional duration `Until stopped · 1 h · 4 h` (Q2).
- `Calling for fan` only when G is confirmed. Detail: `It can't see whether
  the blower is running.` Never `Fan running` or `Blower on`.
- In Cool mode the fan call comes first; if G is faulted, `⏸ Cooling held ·
  fan output fault`. Fan-with-heat is an installer option (default off).
- Without G (Sun Peaks): Fan mode, shortcut, settings and HA fan entities are
  **hidden, not disabled**.

### 4.5 Schedule and the clock

- No on-device schedule editor in v1 (HA can schedule). Optional **Night
  setback** (admin, off by default): one window, heat and cool setpoints.
  Home: `Night setting until 06:30`. A manual change holds until the next
  transition. Radiant early start only if the controller does it (Q4).
- **Clock not set** (every boot until network time; no RTC):
  - no time of day anywhere (no `00:00`); times are relative (`12 min ago`),
    back-filled after sync;
  - no setback transition runs; Home shows `Night setting paused · clock not
    set`;
  - after 10 min, info alert `Clock not set · schedule paused` (`Holding 20°C
    until the clock is set. Check the Wi-Fi connection.`);
  - on sync, if nobody changed anything since the restart, the current
    period applies (`Set by schedule`); otherwise the manual change holds
    (Q20);
  - protection timers never use the clock.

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

Two lines per row, each row one ≥ 12 mm target; more than four scroll. The
fallback rule is on screen. Adding sensors: a scan list with name, MAC suffix
and live value.

### 4.7 Settings, roles and setup

**Roles** (the only role names used anywhere):

| Role | How | Can do |
|---|---|---|
| **User** | No PIN | Mode, setpoint, fan, temperature source, brightness and night, `OK` on acknowledge-class alerts. The rest is visible read-only. |
| **Admin** | Admin PIN; in HA, HA admin users | Also: frost settings and the cold-alert limit, night setback, display and lock options, HA pairing and forget, `HA may acknowledge alerts`, Wi-Fi, ntfy |
| **Installer** | Installer PIN, device only, never from HA | Profile, terminals, units, wiring check, equipment check, **low-limit confirmation**, condensation backstop, timers, setpoint limits, sensor offset, installer-class resets, factory reset, diagnostics; frost settings too |

**PIN sessions:** numeric keypad with ≥ 12 mm keys; PIN never shown, sent or
logged. Timeout 2 min idle (admin), 10 min (installer, kept alive by a
running check step). A display timeout wakes back to Home, not into settings.

**Lockout:** per PIN, 5 wrong entries → 30 s, doubling to 15 min; survives a
restart; never affects control or alerts. At 10 wrong in a row, warning
`Repeated wrong PIN entries` (clears on a correct entry).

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

**Recovery:** the installer resets the admin PIN in an installer session; the
recessed reset button clears both PINs (§5). Every change is attributed:
`Frost set to 7°C by admin at 14:05`.

**Commissioning** (`Setup in progress`): entered while wiring settings are
edited, or after a configuration change that isn't finished (including a
change in the terminals sensed as wired). Firmware makes no call except a
check step. Home and HA: `⚙ Setup in progress · thermostat calls stopped`.
Leaving applies the full start-up wait: `Setup finished · calls start after
the start-up wait`. The frost and cold alerts still run.

**First-boot setup:**

1. Installer PIN; admin PIN (now or `Later`).
2. Units (°C/°F, 12/24 h).
3. Profile: `Direct equipment` or `Demand signal to a zone controller`.
4. Terminals (installer setting) next to what is sensed. Invalid combinations
   are refused with the reason (`No fan in the demand profile.`). `Heat and
   cool will never be called together.`
5. **Wiring check** (§4.7.1). Required.
6. **Equipment check** (direct profile; prompted, can be skipped; §4.7.2).
7. **Freeze protection at the equipment** (low-limit confirmation, §4.7.3).
8. Frost protection: `On · 5°C` shown (§4.7.4).
9. Wi-Fi (optional: `Skip — control works without Wi-Fi.`), Home Assistant,
   Bluetooth sensors.
10. Summary → Home.

Steps 5–6 involve live equipment and need the authorization defined in the
hardware gates before they are run at a site.

#### 4.7.1 Wiring check (required; terminal sense)

The check reads voltages; it decides nothing from colours or labels.
**Voltage never identifies a wire**, so each row shows **installer setting**
and **sensed** side by side.

```
┌────────────────────────────────────────┐
│ Wiring check           🔧 Installer    │
│                                        │
│ R–C   24 V present (26.1 V)        ✓   │
│ W1    Heat · wire seen             ✓   │
│ Y1    Cooling · wire seen          ✓   │
│ G     Fan · no wire seen           ✗   │
│                                        │
│ G is set up as a fan wire, but no      │
│ wire is seen on G. Check the G wire    │
│ at both ends, or turn the fan off in   │
│ Terminals.                             │
│                                        │
│ [ Check again ]        [ Terminals ]   │
└────────────────────────────────────────┘
```

Results per terminal (exact detection limits from v12/power v7; if a terminal
can't be checked, the row says so instead of guessing):

| Sensed | Set up | Row | Outcome |
|---|---|---|---|
| Wire seen | Yes | `✓ wire seen` | Pass |
| No wire seen | Yes | `✗ no wire seen` + fix text | Blocks finishing |
| Wire seen | No | `! wire seen, not set up` | Blocks finishing: `The wired terminals don't match these settings.` |
| Energised at idle | Any | `⚠ 24 V on <terminal> while not calling` | Blocks finishing; text as §4.14.2 (could be the low-limit or another control) |
| R–C absent | — | `No 24 V between R and C` | Blocks: `Check R and C at both ends and the transformer.` |
| R–C low | — | `24 V low (17.9 V)` | Warning; may finish |

- The check closes no output. Each output's switch is first proven on its
  first real call (terminal sense confirms it); a failure then is `Output not
  responding` (§4.14).
- The record (date, installer, results) is stored. A later change in the
  sensed wiring re-enters commissioning with `Wiring changed · setup needs
  finishing`.

#### 4.7.2 Equipment check (direct profile; prompted, can be skipped)

The only check for swapped W/Y at the furnace or a G wire that isn't the
blower. Someone at the equipment watches while the thermostat calls fan, then
cooling, then heat (about 25 min).

```
┌────────────────────────────────────────┐
│ Equipment check · step 2 of 3          │
│ Cooling                                │
│                                        │
│ ● Calling for cooling (Y1 confirmed)   │  ← terminal sense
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

- Expected: fan → `Blower only`; cooling → `Outdoor unit + blower`; heat →
  `Furnace, no outdoor unit`.
- A step first waits for its own timers (countdown shown).
- **Protective stop:** `■ Stop`, an unexpected answer, a missing confirmation,
  any output fault, or leaving the step ends it **at once**: `Stopped at once
  · protective stop`, then any rest time for the next step.
- **Failure:** `Equipment check failed · <step> · <what was seen>`, installer
  class, calls stopped. Fix text e.g. `Heat and cooling may be swapped at the
  furnace. Check W1 and Y1 there, then run the check again.`
- **Skip:** recorded (`Equipment check: skipped 12 Dec 2026`); info alert
  `Equipment check not done`; `OK` hides it from Home for 30 days; it never
  wakes the screen.

#### 4.7.3 Freeze protection at the equipment (installer confirmation)

The install hold requires an **external mechanical low-limit thermostat**
wired R–W at the furnace (Mercer Island) or zone controller (Sun Peaks),
fitted and tested at each site. The thermostat can't see it, so the installer
confirms it here.

```
┌────────────────────────────────────────┐
│ Freeze protection      🔧 Installer    │
│                                        │
│ A separate low-limit thermostat must   │
│ be wired R–W at the furnace. It calls  │
│ for heat if that spot gets cold, even  │
│ if this thermostat is off or broken.   │
│                                        │
│ Is it fitted and tested?               │
│ Set to: [ 5°C ▾ ]  (as fitted)         │
│                                        │
│ [ Fitted and tested ]                  │
│ [ Not yet ]                            │
└────────────────────────────────────────┘
```

- **Fitted and tested** stores the date, installer and the setting the
  installer typed (informational only; this thermostat can't check it).
  Settings › Frost then shows `Low-limit at the furnace: confirmed fitted
  and tested 12 Dec 2026 · this thermostat can't check it`.
- **Not yet** finishes setup (control works) but raises warning **`Low-limit
  not confirmed`**: line 2 `The installer hasn't confirmed the low-limit
  thermostat at the furnace. If this thermostat stops, nothing will heat the
  house to prevent freezing.` Next step `Installer: fit and test the
  low-limit, then confirm it in Settings.` It stays on Home until confirmed
  (`OK` collapses it to a banner), wakes on approach like other warnings, and
  is pushed and sent to HA.
- The installer can withdraw a confirmation (`Not fitted any more`), which
  raises the same warning.
- Wording never says `freeze-proof`, `protected` or `guaranteed`.

#### 4.7.4 Frost protection settings (admin or installer)

```
┌────────────────────────────────────────┐
│ Frost protection           🔓 Admin    │
│                                        │
│ Thermostat frost protection    [ On ]  │
│     Heat if the room falls below       │
│     [ − ]        5°C         [ + ]     │
│     Lowest allowed 5°C · highest 12°C  │
│                                        │
│ Alert if the room stays below          │
│     [ − ]        7°C         [ + ]     │
│                                        │
├────────────────────────────────────────┤
│ Low-limit at the furnace               │
│ Confirmed fitted 12 Dec 2026           │
│ This thermostat can't check it.        │
└────────────────────────────────────────┘
```

- **Frost setpoint:** default and floor **5 °C / 41 °F**, max 12 °C (41–53
  °F); steps 0.5 °C / 1 °F. Read from capabilities, never hard-coded. `[ − ]`
  is **greyed out** at the floor; a tap shows `5°C is the lowest setting.`
  Refused, never silently clamped (also from HA).
- **Cold-alert limit:** default 7 °C / 45 °F, range 5–15 °C; alert after 5
  min below; clears 1 °C / 2 °F above. It never calls for heat.
- **Users** see `Frost protection 5°C · ask the admin to change`.
- **Turning it off** (admin or installer) asks: `Turn off thermostat frost
  protection? This thermostat will no longer heat to 5°C while Off. Only the
  low-limit at the furnace would heat the house, if it is fitted.` Button
  `[ Turn off anyway ]`. If the low-limit isn't confirmed, the dialog adds
  `The low-limit hasn't been confirmed, so nothing may heat the house.`
- **Stored value below the floor** (after a firmware change): info alert
  `Frost setpoint raised to 5°C`, `[ Confirm ]` (admin or installer).

### 4.8 Wi-Fi and Home Assistant

- **Wi-Fi:** phone provisioning (BLE or SoftAP, QR plus short code), keyboard
  fallback (Q7). Admin or installer.
- **Home Assistant:** custom integration over a local WebSocket. An admin or
  installer starts pairing on the device:

```
┌────────────────────────────────────────┐
│ Pair with Home Assistant   🔓 Admin    │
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

- Code: 8 digits, 5 min, single use, device only. 5 wrong codes lock pairing
  for 5 min. At most 2 clients; a third is refused.
- **Settings › Home Assistant** lists each client (`Connected` / `Not
  connected since 14:02` / `Paired · never connected`). The **primary** (first
  paired; `[ Make primary ]` to change) alone drives the Home icon.
- `[ Forget Home Assistant ]` revokes every token after `Home Assistant will
  lose access until you pair again. Temperature control keeps working.`
- `Home Assistant may acknowledge alerts` is admin-only.

#### 4.8.1 Phone push through ntfy (optional; admin)

Alerts reach phones through HA notifications and/or an optional direct ntfy
push from the device (needs power, Wi-Fi and internet).

```
┌────────────────────────────────────────┐
│ Phone push (ntfy)          🔓 Admin    │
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

- Server `https://`, no hidden default; setup recommends a self-hosted server
  or a token. **Topic and token are masked** (last 2 characters only), never
  readable back, never in HA entities or logs; HA admin users can set them
  write-only and run `Send test` (once per 30 s).
- **Send:** `Warnings and faults` (default), `Faults only` (plus cold and
  power-lost alerts, always), `Everything` (adds info).
- `[ Send test ]` → `Test accepted by the server at 14:05. Check that your
  phone received it.` or `Test failed · <reason>` (`server unreachable`, `not
  authorised (check the token)`, `topic rejected`, `no internet`, `Wi-Fi not
  connected`, `rate limited by the server`).
- **Accepted by server** is the strongest claim; never `delivered`. Pushes
  wait while the clock is unset (certificates), cold alerts first.
- **Wording** = on-screen title, then line 2, device name and start time.
  Priority: cold and power lost `urgent`; output stuck on and other faults
  `high`; other warnings `default`; info `low`.
- One push per raise and per clear (`Resolved: <title>`); the same alert at
  most once per 30 min; at most 10 an hour, then one summary. Failing for 1 h
  or 5 in a row raises info `Push notifications failing` (never pushed).
- Alert cards show a separate line `Pushed by ntfy at 14:05` / `ntfy push
  failed · will retry` / `ntfy push waiting`; it never changes the HA word.

### 4.9 Offline

- Home's crossed-network icon follows the **primary client only**, after
  90 s `lost`. Not shown when nothing is paired.
- Tap: `Not connected to Home Assistant (homeassistant.local) since 14:02.
  Temperature control runs on this thermostat. Alerts can't be reported
  until it reconnects.`
- Not an error colour unless it causes stale sensors or an alert can't be
  reported.

### 4.10 Sensor stale or missing

| Situation | Home shows |
|---|---|
| Chosen BLE sensor past stale threshold | Source amber: `Bedroom · 32 min ⚠` |
| Past fallback threshold | `Using Hall — Bedroom not heard since 13:30` |
| Built-in fault, BLE valid | `Built-in sensor fault — using Bedroom` + alert |
| Chosen BLE lost, built-in valid | `Using Hall — Bedroom lost` + alert |
| **No valid temperature** | Persistent alert (below) |

Without a valid reading the value is `—`, never the last value.

```
┌────────────────────────────────────────┐
│ ⚠ No valid temperature reading         │
│ Heat and cooling calls stopped.        │
│ Fan-only still works.                  │  ← only if G configured
│ Frost protection can't run without a   │
│ reading.                               │
│ Since 03:12 · Not reported             │
│ Check: built-in sensor, Bluetooth      │
│ sensors.                               │
│ [ Choose sensor ]                      │
│ [ Details ]                    [ OK ]  │
└────────────────────────────────────────┘
```

Details adds `The low-limit at the furnace, if fitted, doesn't use this
thermostat's sensors.`

### 4.11 Timer holds

- Compressor min-off: `◔ Waiting · cooling call in about 4 min` (`Compressor
  rest (protects the equipment).`). Min-run: `◔ Ending · cooling call ends in
  about 2 min`. Furnace min-run the same for heat.
- **Start-up wait** at every boot, after setup, and after a power loss even
  without a restart: `◔ Waiting · cooling call in about 5 min · after
  restart` (`· after power loss`).
- The setpoint is shown as set; a hold never rolls it back.
- Demand profile: only timers the demand profile defines; no compressor
  timers.

### 4.12 Power settings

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
│ Last power loss: 3 Dec,                │
│   off up to 12 min                     │
│ Power losses (30 days): 2              │
│ 24 V: 26.1 V                           │
└────────────────────────────────────────┘
```

Top for everyone: source and `24 V OK` / `24 V low` / `No 24 V`. Diagnostics
(and HA diagnostic entities): backup state (words pending power v7), last
loss with its bound, loss count, measured 24 V, master switch fitted yes/no.
Nothing about power on Home except `Bench power`, the `24 V low` hold and
power alerts.

### 4.13 Update

- Download: any time except during power loss, safe mode or an
  installer-class fault (`Updates paused · <reason>`).
- **Restart only when nothing is waiting:** no call, no waiting or held
  demand, no frost demand, no fan overrun, not in setup or a check step.
  `Update ready · installs when nothing is waiting`; Details names what it
  waits for.
- Restarting: `Installing update — back in about 1 min. Thermostat calls stop
  during the restart. Calls may wait up to 5 min after restart (equipment
  protection).`
- Verifying: `New version 1.3.0 running · checking (about 10 min)`.
- Rolled back: persistent `Update rolled back · restored 1.2.3` until OK.
- An update never delays a call. Automatic vs tap-to-install: Q5.

### 4.14 Faults and alerts

**Card template** (every alert):

```
┌────────────────────────────────────────┐
│ ⚠ Heat output not responding           │  ← title (code from v12)
│ The heat call isn't reaching W1, so    │  ← what the device did
│ heat calls are stopped.                │
│ Cooling and fan calls still work.      │  ← what still works
│ Since 14:02                            │
│ Reported to Home Assistant at 14:03    │  ← HA report word
│ Pushed by ntfy at 14:03                │  ← only if ntfy is on
│ Fix: check the W1 wire, then press     │  ← one next step
│ Reset.                                 │
│ [ Details ]                            │
│ [ Reset ]                      [ OK ]  │
└────────────────────────────────────────┘
```

1. **Title** (and v12 code): identical in HA and ntfy.
2. **What the device did.**
3. **What still works**, only what the spec keeps enabled. All-scope faults
   say `Thermostat calls stopped.` plus `Not confirmed off: …` if needed.
   Never `All outputs off`. Frost: if thermostat frost protection can't run,
   Details says so and names the low-limit as the remaining layer (if
   confirmed).
4. **Since**, the HA report word, the ntfy line.
5. **One next step**, by reset class:

   | Class | Next step | Buttons |
   |---|---|---|
   | AUTO | `Clears by itself when <condition>.` | none |
   | ACK | `Fix: <check>, then press Reset.` | `[ Reset ]` any role; in HA only if `HA may acknowledge` is on |
   | INSTALLER | `Installer reset needed. Contact the installer and quote <code>.` | none for users/admins |

   Escalation (e.g. ACK → installer after repeats) changes the card and
   Details says why. Codes are documented so a guest can read one by phone.

#### 4.14.1 Output stuck on (alarm)

Raised when terminal sense shows W1, Y1 or G energised while this
thermostat isn't calling, and firmware suspects its own switch (a shorted
solid-state switch). Firmware stops all calls; if a **master switch** is
fitted it opens it (about 1 s). The words depend on what terminal sense then
shows:

With a master switch, and the terminal now confirmed off:

```
┌────────────────────────────────────────┐
│ ⚠ Heat output stuck on                 │
│ W1 was on while the thermostat wasn't  │
│ calling. Its heat switch may be        │
│ shorted. The master switch is open.    │
│ Thermostat calls stopped.              │
│ Since 14:02 · Reported to Home         │
│ Assistant at 14:02                     │
│ Installer reset needed. Contact the    │
│ installer and quote <code>.            │
│ [ Details ]                    [ OK ]  │
└────────────────────────────────────────┘
```

Without a master switch (or the terminal still on):

```
┌────────────────────────────────────────┐
│ ⚠ Cooling output stuck on              │
│ Y1 is on while the thermostat isn't    │
│ calling, and it can't switch it off.   │
│ Cooling may be running by itself.      │
│ Thermostat calls stopped.              │
│ Not confirmed off: Y1 (stuck on)       │
│ If it shouldn't run, turn off power    │
│ at the outdoor unit or furnace.        │
│ Contact the installer, quote <code>.   │
│ [ Details ]                    [ OK ]  │
└────────────────────────────────────────┘
```

- Titles: `Heat output stuck on` (Sun Peaks `Heat demand stuck on`),
  `Cooling output stuck on`, `Fan output stuck on`.
- `may` because the equipment isn't observed.
- **W1 at risk of freezing:** for W1 the "turn off" line is replaced by `If
  the house is cold, leave the heating on and call the installer.` A stuck
  heat call is not cut by the UI's advice in winter.
- **Interlock:** W1 or Y1 stuck holds the other (`⏸ Cooling held · heat output
  stuck on`), shown on the card's line 3.
- Alarm class: red outline; wakes on approach at night; pushed `high`;
  installer reset, after the switch passes an idle check. Persistent across
  restarts.

#### 4.14.2 Heat wire on from outside

If the master is open (or own switch ruled out) and W1 is still energised,
something else is powering W1. The most likely cause where a low-limit is
fitted is **the low-limit calling for heat**, which is wanted. This must not
look like a fault or tell anyone to turn the heat off.

- Call band info line: `Heat wire on from outside · probably the low-limit
  at the furnace` (Sun Peaks: `…zone controller`). This thermostat's own
  heat word is unchanged (`○ Not calling`, or its own call).
- Cooling is held while it lasts: `⏸ Cooling held · heat wire on from
  outside`.
- If the room is below the cold-alert limit, the `Room is cold` alert carries
  it as line 3. If the room is warm (above 10 °C *proposal*) for more than
  10 min, it becomes warning `Heat wire on from outside`: `Something other
  than this thermostat is turning on W1, and the room isn't cold. Installer:
  check the low-limit's setting and the W1 wiring.`
- Y1 or G on from outside: warning `<Cooling/Fan> wire on from outside`, `…
  may be running by itself`, installer.
- **Without a master switch** firmware can't tell outside power from its own
  shorted switch. Then the stuck-on card is shown, with Details: `It may
  also be the low-limit at the furnace calling for heat.` and the W1 winter
  line above. Ask in §8.2: this ambiguity is a reason to fit the master.

#### 4.14.3 Alert list (provisional; codes from v12)

| Alert (title) | Class | What still works | Clears | v11 ref |
|---|---|---|---|---|
| No valid temperature reading | degraded | Fan-only (if G) | AUTO | A10 |
| Built-in sensor fault | degraded | Control on a BLE sensor | AUTO | A11 |
| Bluetooth sensor lost | degraded | Control on built-in | AUTO | A12 |
| **Power was lost** (`… 3 times`) | warning | Everything, after the start-up wait | OK | A21 |
| 24 V low · new calls held | warning | Running calls | AUTO | A73 low |
| 24 V keeps dropping | warning | Everything | OK | A72 |
| Power backup needs service *(pending power v7)* | service | Everything; risk line (§3.6) | AUTO / installer | A23/A24 |
| Update rolled back | info | Everything | OK | A30 |
| Clock not set · schedule paused | info | All but night setting | AUTO | A31 |
| Cooling held · condensation backstop | degraded | Heat, Off | AUTO | A40 |
| Cooling held · humidity reading too old | degraded | Heat, Off | AUTO | A41 |
| Restarted 3 times in 30 min (Details names the reason, incl. `safety watchdog`) | warning | Per state | AUTO | A50 |
| Room is cold: <T> | alarm | Shows the real heat call | AUTO | A60 |
| Heat call not warming the room / Cooling call not cooling the room | degraded | The call continues | AUTO | A61 |
| Frost setpoint raised to 5°C | info | Everything | Confirm | A65 |
| Equipment check not done | info | Everything | When it passes | A66 |
| **Low-limit not confirmed** | warning | Everything | When confirmed | new |
| PINs reset with the reset button | warning | Everything | OK | A67 |
| Repeated wrong PIN entries | warning | Everything | AUTO | A68 |
| Push notifications failing | info | Everything | AUTO | A69 |
| **<Channel> wire on from outside** | info / warning (§4.14.2) | Others; cooling held for W1 | AUTO | new |
| Can't confirm calls / No 24 V detected *(bench only)* | — | — | AUTO | A70/A71 |
| **<Channel> output stuck on** | alarm | Nothing: calls stopped | Installer | new (was E12–E14 short, E26) |
| <Channel> output not responding (call not confirmed by terminal sense) | fault | Other channels | Reset; installer on repeat | E12–E14 |
| <Channel> wire not connected | fault | Other channels | Reset | E12–E14 open |
| Output check fault (state unknown) | untrustworthy | Nothing | Installer | E16 |
| Wiring short (too much current) *(if v12 keeps it)* | fault | Nothing | Installer | E17 |
| Internal safety check failed *(if v12 keeps it)* | fault | Nothing | Installer | E15/E19 |
| Installer settings invalid | fault | Nothing | Installer | E20 |
| Safe mode | fault | Nothing: `Thermostat stopped` | Installer | E21 |
| Setup check failed | fault | Nothing | Installer | E22 |
| Wired terminals don't match the settings | fault | Nothing | Installer | E23 |
| Power-loss detector fault | fault | Per v12 | Reset; installer on repeat | E25 |

Removed with the rescope (not shown): backstop called/disabled/problem,
relay driver fault, powered from outside (folded into stuck on / on from
outside), master and sequencing relay faults, relay contact closed while
idle, charge-inhibit fault.

### 4.15 Slow systems (radiant, Sun Peaks)

- `● Calling for heat` with `Slow system · hours to warm`. Detail: `Radiant
  heat warms the room over several hours. A higher setting won't make it
  faster.` No time-to-target.
- A jump of more than 2 °C above the room shows the note once, no confirm.
- Heat off: `Heat demand off. Radiant floors keep giving off heat for a
  while.`
- **Heat call not warming the room** after 6 h (radiant) / 45 min (forced
  air): `Check the zone controller and heat source.`
- **Cooling call not cooling the room:** less than 0.2 °C fall in 45 min
  (direct) / 6 h (demand); installer-adjustable 30 min–12 h. `The cooling
  equipment may not be responding, or the Y1 wire may not be connected.`

### 4.16 Condensation backstop (radiant cooling)

```
┌────────────────────────────────────────┐
│ ⚠ Cooling held · condensation          │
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
│ [ Details ]                    [ OK ]  │
└────────────────────────────────────────┘
```

- Status: `⏸ Cooling held · condensation backstop`; stale inputs: `⏸ Cooling
  held · humidity reading too old`. No override. Heating unaffected.
- Never `Protected`, `Condensation prevented` or a green tick. Setup: `A rough
  check from room air; it can't see the floor surface. The mixing valve is
  the protection.`

### 4.17 Alerts: persistence and freeze risk

| Property | Rule |
|---|---|
| Persistent | Stored across restarts and power loss; shown at every wake until cleared |
| Acknowledge | `OK` collapses to a Home banner; does not clear a condition |
| Cleared | Banner becomes `Resolved 16:40` for the next wake, then History |
| Times | Recorded times; relative before sync, back-filled after |
| HA report word | `Not reported` / `Sent · not confirmed by Home Assistant` / `Reported to Home Assistant at 14:05` (only with the integration's acknowledgement; never "a person was told") |
| Wake | Active alerts allow night approach-wake, **except info** |

**Room is cold.** Raised after 5 min below the cold-alert limit (default 7 °C
/ 45 °F) or when frost protection calls while Off, Cool or Fan.

```
┌────────────────────────────────────────┐
│ ⚠ Room is cold: 4.5°C                  │
│ Mode is Off. Frost protection is       │  ← real call state + reason
│ calling for heat until the room        │
│ reaches 5.5°C.                         │
│ The house may be losing heat faster    │
│ than it is being heated, or the        │
│ heating isn't responding. Check the    │
│ heating system.                        │
│ Since 02:40                            │
│ Reported to Home Assistant at 02:41    │
│ [ Details ]                    [ OK ]  │
└────────────────────────────────────────┘
```

Line 2 always gives the real call state: `Calling for heat.`, `Mode is Off.
Frost protection is calling…`, `Not calling for heat: <safe mode / output
fault / no valid temperature / setup not finished / frost protection off /
24 V too low>`, or `Heat output state unknown.` (never `not calling`). If the
heat wire is on from outside: `Heat wire on from outside · probably the
low-limit at the furnace.`

**Freeze protection in layers** (Details and docs):

```
1. This thermostat's frost setting (5°C) - needs the thermostat running,
   24 V and a temperature reading.
2. The low-limit thermostat at the furnace / zone controller - a separate
   mechanical switch, fitted by the installer. This thermostat can't check
   it. It needs the same 24 V and a working heating plant.
3. Home Assistant alerts if this thermostat goes offline or an independent
   sensor reads cold - needs Home Assistant, the network and internet.
None of these can heat the house if the heating plant or its power fails.
```

Never `guaranteed`, `freeze-proof` or `protected`. The Sun Peaks site recovery
line (manual R–W switch at the zone controller) is a configured Details line
(§4.18).

### 4.18 Home Assistant: power lost, offline and integration alerts

These come from the HA integration, so they work when the thermostat can't
speak. Titles match the on-screen titles.

**Entities:** a `power` diagnostic (`ok` / `low` / `lost`) with `lost_at`.
`lost` is set **only by the thermostat's own last-gasp message**; HA never
infers it from silence. A reconnect sets `ok`.

| HA sees | Thermostat card in HA | Notification |
|---|---|---|
| Last-gasp received, then silence | `Power lost at 14:02 (reported by the thermostat) · state unknown since` | Immediately: `⚠ Power lost · Hall thermostat` — `The thermostat reported losing 24 V at 14:02 and stopped its calls. Until power returns it can't call for heat or send alerts. If the 24 V transformer is off, the heating can't run either.` |
| Silence without last-gasp | `Offline since 14:02 · state unknown` | After 15 min (configurable 5–120): offline text below |
| Reconnect | Normal | `✓ Thermostat back online` with what was reported |

**Offline** (`binary_sensor.<name>_offline`):

```
⚠ Thermostat offline · Bedroom 2
Home Assistant hasn't heard from this thermostat since 02:14 (15 min).
It may have lost power, Wi-Fi or its network: Home Assistant can't tell
which. Its state, including whether it is calling for heat, is unknown.
It can't send its own alerts or phone pushes while offline.
<site recovery line, if configured>
```

**Back online:** `✓ Thermostat back online · Bedroom 2 · Offline for 2 h 5
min (02:14–04:19). While offline: power was lost · it restarted repeatedly.`
(or `No power loss or restart was reported.`).

**Cold** (`binary_sensor.<zone>_cold`, default 7 °C, configurable):

```
⚠ Room is cold: 6.5°C · Bedroom 2
An independent sensor (Bedroom 2 H&T) reads below 7°C.
Thermostat: <Calling for heat | Off · frost protection 5°C | offline
since 02:14 · state unknown>.
Check the heating system.
<site recovery line, if configured>
```

**Cold sensor lost** after 60 min: `Home Assistant hasn't heard from Bedroom
2 H&T for over 60 min, so it can't check this room for cold.`

- Last-known values are shown with their time, never as current. Offline is
  never worded as `no power` unless the last-gasp said so, and then with its
  time and source.
- **Site recovery line** (admin, integration options), e.g. Sun Peaks: `If
  the room is getting cold: at the zone controller, switch zone 3's manual
  R–W switch to ON. Turn it off again when the thermostat is back.` (Q17)
- `These alerts need Home Assistant, your network and internet. They don't
  replace someone checking an unoccupied house in winter.`

---

## 5. Physical interaction

**Decision (Stefan): touch only.** No dial, ring or buttons for users.

| Concern | Touch-only answer |
|---|---|
| Not usable by feel | Large fixed targets in fixed places (`−` bottom left, `+` bottom right, fan bottom right) |
| Gloves (Sun Peaks) | ≥ 12 mm primary targets; tuned for thin gloves (Q8) |
| Accidental touches | First touch wakes only; no swipes on Home; hold-repeat after 0.5 s |
| Children | Optional `Display › Lock` (admin): `+`/`−` and Mode need a 2 s hold |
| No tactile or audible confirmation | Visible change within 100 ms; outputs are silent; no beep (Q21) |
| Wet or dirty screen | Matte cover; palm rejection |

**Recessed reset button** (installer, off the wall plate). One function:
clear both PINs. Accepted only with 24 VAC present, a press starting within
**120 s** of boot, held **10 s** continuously. It never wakes the screen
otherwise, restarts, factory-resets or touches any output.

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

Release early: `Cancelled · nothing changed`. Done: `PINs cleared`, new
installer PIN forced, warning `PINs reset with the reset button` raised.

---

## 6. Project UX guidelines

1. **Measured, requested and call are always visually distinct** (top,
   boxed middle, bottom band).
2. **Never claim equipment is running.** `Calling for …` only when terminal
   sense confirms this thermostat's own switch; detail says what it can't
   see. `fan call confirmed`, never `fan running`.
3. **Only real times.** Countdowns only for the thermostat's own timers.
4. **Waiting** (timer before a call), **Ending** (timer keeping a call on),
   **Held** (condition, with reason, no time).
5. **Control first.** Nothing on screen delays or refuses a call.
6. **Dark when nobody is there (unless always-on); static when lit.**
7. **The first touch on a dark screen only wakes it.**
8. **Words and icons, never colour alone.**
9. **Sizes on the glass:** glance ≥ 12 mm, primary ≥ 6 mm, secondary
   ≥ 2.5 mm, floor 2 mm; targets ≥ 9 mm (≥ 12 mm for `+`/`−`/Fan), ≥ 2 mm
   gaps, ≥ 3 mm from corners.
10. **No gesture-only actions** for user tasks.
11. **The profile drives content.** Hide what isn't configured (no G: no fan
    anywhere); explain what is configured but unavailable.
12. **Show staleness.** Past its threshold a value shows `—`.
13. **Alerts persist and are actionable:** what happened, what the device did,
    what still works, one next step, since when, whether reported.
14. **Don't over-promise.** Never `guaranteed`, `freeze-proof`, `protected` or
    `delivered`.
15. **Works without Wi-Fi or HA.** Offline is information, not an error.
16. **Installer-set versus sensed** are shown side by side; voltage never
    names a wire.
17. **Units are a site setting.**
18. **Night-safe.** Never light a dark room unprompted, except an active
    alert for someone who approached.
19. **Slow systems set expectations.**
20. **Changes are attributed** by origin and role.
21. **Three roles: user, admin, installer.** Never "owner". Locked controls
    are visible and name the role that can change them.
22. **Power is shown, not narrated.** The backup is diagnostic only.
23. **Evidence labels.** Reviews state whether they inspected a mockup, a
    firmware screenshot, a photo or video, or a person using it.
24. **"Reported" means the HA integration acknowledged it**; `Pushed by ntfy`
    is a separate line; neither means a person saw it.
25. **Off is honest about frost**, and names the low-limit as the only other
    layer, with its confirmation state.
26. **The UI renders the spec's states and derives nothing.** A state without a
    word is a finding.
27. **What only a person can see is checked by a person** (equipment check,
    low-limit confirmation), and the result or the skip is stored and shown.
28. **No clock, no clock face.**
29. **Bounds are said as bounds** (`up to`), unknowns stay unknown.
30. **A protective stop is immediate and says so.**
31. **Limits are refused visibly**, never silently clamped.
32. **Notifications use the screen's words.**
33. **Info alerts don't light the room.**
34. **Calls stopped is not outputs off.** `Thermostat calls stopped`, then
    `Not confirmed off: …`; `state unknown` withdraws every earlier word.
35. **Offline is unknown, not off.** `Power lost` only from the thermostat's
    own last message, with its time.
36. **Never advise switching off heat in a way that defeats freeze
    protection.** A W1 problem's next step accounts for the low-limit and a
    cold house.
37. **A stale screen is a lie.** A hung controller must not leave a lit
    "Calling" on the panel.

---

## 7. Open questions for Stefan

Not yet answered; **each default is used until he does** (lead's defaults).

| # | Question | Default |
|---|---|---|
| 1 | Auto (heat/cool) mode in v1? | Not offered |
| 2 | Fan-only: until stopped or a timer? Fan-with-heat? | Until stopped, `1 h`/`4 h` offered; fan-with-heat off |
| 3 | Mounting: Nest location, size of marks, height, nearby heat sources? | Same location; face 85–100 mm; height as found |
| 4 | Schedule: none (HA) or minimal night setback? | Night setback available, off |
| 5 | Updates: automatic or tap? | Tap to install; download automatic |
| 6 | Wake: walking past, or hand/touch only? | Far-field by day, none at night |
| 7 | Wi-Fi setup from a phone, keyboard fallback? | Phone first |
| 8 | Gloves at Sun Peaks? | Thin gloves; not ski gloves |
| 9 | Guests: setpoint limits, reset after a stay, languages? (Q-HA2: guest locks from HA) | Installer limits; no reset; English; guests change mode and setpoint only |
| 10 | Who holds the admin and installer PINs? Child lock? | Stefan holds both; lock off |
| 11 | Always-on default; AMOLED for night digits? | Off until TH2; IPS |
| 12 | Units at Mercer Island | °F (Sun Peaks °C) |
| 13 | Sun Peaks radiant type, floor sensor? | Slab; no floor sensor |
| 14 | Sun Peaks mount locations | Existing; checked at install |
| 15 | Who gets notifications; HA, ntfy or both? | Stefan via HA; ntfy off |
| 17 | Sun Peaks site recovery line (manual R–W switch), who may use it? | No line until confirmed |
| 18 | Site contact line on installer cards (`Call Stefan`)? | `Contact the installer` |
| 19 | ntfy server and level | Off; when on, self-hosted or token, `Warnings and faults` |
| 20 | Apply the night setting at clock sync after a power cut if nobody changed anything? | Yes |
| 21 | **New:** outputs are silent now. Want an optional soft chime when a call starts or ends? | No sound |
| 22 | **New:** low-limit set point at each site (shown as installer-typed info)? | 5 °C at Mercer Island furnace / Sun Peaks zone controller, as fitted |

(Q16 was decided: device cold-alert limit 7 °C / 45 °F, 5–15 °C.)

---

## 8. Mapping onto the control spec

### 8.1 Status

The v9.1 one-to-one map against control-spec v11.1 is **withdrawn**: most of
it was relay and backstop state. It will be rebuilt in one pass against
**control-spec v12** when hw-lead sends it. Mapping rules that carry over:

- Every spec value has exactly one rendering, or `—` (nothing shown) by
  design; a spec value without a word, or a word without a value, is a
  finding.
- Status words come from intent (`call`) and confirmed terminal state
  (`out`) only; raw request and hardware permission are diagnostics.
- UX never uses `All outputs off`, even where the spec allows it.

### 8.2 Proposals for control-spec v12 (and power v7)

1. **Terminal states** UX needs per channel: `on_confirmed`,
   `off_confirmed`, `open` (no wire), `stuck_on` (own switch suspected),
   `external` (on from outside, master open or own switch ruled out),
   `not_responding`, `unknown`, plus bench `on_unconfirmed` / `off_no_ac`.
2. **Stuck-on alarm** fields: channel, `master_fitted`, `master_open`, and
   whether the terminal is confirmed off after it (drives the two cards in
   §4.14.1).
3. **Outside-power on W1** (low-limit) as a state distinct from a fault, with
   cooling held (`R_W1_EXTERNAL` or similar) and a warm-room escalation
   (§4.14.2). Without a master the two can't be told apart: **UX recommends
   fitting the master switch** for this reason as well as for stuck-on.
4. **Power lost:** `power` ∈ `ok` / `low` / `lost` with `lost_at`; a
   last-gasp message over the open HA session (and ntfy if the budget allows,
   power v7); exact outage duration when the device stayed up, bounded after a
   restart; loss count for `24 V keeps dropping`.
5. **Low-limit confirmation** record: `low_limit` ∈ `confirmed` /
   `not_confirmed`, date, installer, typed setting; the `Low-limit not
   confirmed` warning.
6. **Wiring check** results per terminal (§4.7.1 table), and what terminal
   sense can and can't detect per channel.
7. **Watchdog:** a watchdog cut also blanks the panel or backlight, or resets
   the MCU (§3.1 rule 7); `Restarted …` alert names `safety watchdog`.
8. **Backlight caps:** whether any remain (power v7).
9. **Q-HA2** (guest locks): UX default is mode and setpoint only, within
   installer limits.

---

## 9. UX acceptance criteria (prototype; proposals)

These need a physical prototype and a person. None is met yet.

| Area | Criterion |
|---|---|
| Wake | Touch on dark → first frame ≤ 0.5 s; approach → visible ≤ 1 s. 0 setting changes from touches on a dark screen in a 50-touch test. |
| Touch | ≥ 95 % first-try hits on 9 mm and ≥ 98 % on 12 mm targets, bare hand, incl. corners; gloves reported separately |
| Legibility | Glance value read at 2 m by 5 adults, day and night, ±45°; at ≥ 2000 lux on the face, call word and alert title read at 1.5 m (and under any cap power v7 keeps) |
| Contrast | Primary ≥ 7 : 1, secondary ≥ 4.5 : 1 |
| Night | The night cap doesn't visibly light the hallway |
| Frozen screen | MCU halted on the bench: drives cut **and** panel blank or backlight off within the watchdog time; no lit "Calling" left |
| Stuck on | Bench switch shorted (simulated): the stuck-on card within about 1 s; with a master, the master opens and the terminal reads off; without, `Not confirmed off: W1 (stuck on)` and the W1 winter line |
| Outside power | W1 energised from a bench "low-limit" switch with the master open: info line `probably the low-limit`, cooling held, no fault card while the room is cold |
| Power lost | R/C removed on the bench: outputs open ≤ 2.0 s (scope trace), backlight off, last-gasp received by an HA test instance (`Power lost at …`); return before hold-up end: no restart, `off for N s`, min-off countdown; return after: `Power was lost · off for up to N min` after sync |
| Wiring check | Each §4.7.1 row produced on a bench load (missing G, extra wire, R–C absent); finishing blocked where stated |
| Low-limit | `Not yet` raises the warning on Home; `Fitted and tested` clears it and Settings › Frost shows the date |
| Equipment check | An installer completes it from the screens alone; a swapped W1/Y1 caught at step 2; a protective stop turns the output off at once |
| PIN lockout / reset | 5 wrong → 30 s, doubling, survives a power cycle; reset button within 120 s, 10 s hold, clears PINs only |
| Frost floor | `−` greyed at 5 °C / 41 °F; HA below the floor refused |
| HA offline | Session cut: entities unavailable in 90 s, `state unknown`; no `no power` without a last-gasp |
| ntfy | `Send test` works on a test server; bad token → `not authorised`; topic never visible after save |
| Tasks | A family member and a first-time guest, unaided: read the temperature, change the setpoint, toggle the fan (Mercer Island), explain "Waiting", find an alert's next step |
| Face temperature | Front not noticeably warm; numeric limit with hw-electronics/mechanical |

---

## Handoffs

- **hw-electronics:** panel 480×480 3.5–4" QSPI with frame memory, ≥ 300
  cd/m² (400 preferred); cover ≤ 2 % reflectance; ambient light sensor;
  sensor self-heating at three brightness levels (TH2); **watchdog must also
  blank the panel/backlight or reset the MCU**; whether the master switch is
  fitted (UX recommends it, §8.2 item 3); last-gasp budget for HA and ntfy
  and any backlight cap (power v7); what terminal sense can detect per
  channel (§4.7.1).
- **hw-mechanical:** square face about 85–100 mm *est.* covering the Nest
  marks; matte cover; recessed reset button reachable only off the wall; sensor
  vent low and away from heat; ≥ 3 mm target clearance from the corner radius.
  No jumper.
- **hw-firmware:** §8.2 proposals for v12; then send the v12 table so §4.14.3
  and §8 can be aligned.
- **hw-lead:** Stefan's §7 questions (defaults in use; Q21–Q22 new); master
  switch recommendation; low-limit confirmation as part of the install hold.
