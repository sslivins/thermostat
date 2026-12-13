# UX and industrial-design direction (draft v10.10)

Status: **proposal by hw-ux, Gate 1 round 10.9 (issue #1).** This is design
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
- **control-spec v12.4** (`docs/control12` @ `5dcc34c`; v12.3 aligned it
  to power v7.1, v12.4 closed this document's §8.12 F2–F12, issue #1
  comment 7605601727). Its §10.3 UX change list is applied in full; §8 maps
  every v12.4 value.
- **power-architecture v7.1** (`docs/power7` @ `dccae10`; issue #1 comments
  7605232509, 7605416207): 12 F hold-up cell, `WDT_RST` reset latch,
  master switch always fitted, watchdog resets the MCU and the panel stays
  dark until a fresh frame is drawn, **no backlight cap in any state**.
- Lead rulings (comments 7605242783, 7605366507): G stuck on is an alarm
  only; Y1 powered from outside holds heat and leaves the fan available; W1
  stuck on in a cold house keeps heating; guests change mode and setpoint
  only; last gasp with the backlight off; ≈ 2 s watchdog self-test at boot;
  the Q-E5 default (§7 Q23).
- Lead rulings on §8.12 F1/F5/F6/F10 (comment 7605563575): the G stuck-on
  wording stands; display and brightness are user settings, temperature
  source is admin; fan-only is a mode anyone may set, fan on/auto during
  heat and cool is admin; A5 is shown only above 3 dips in 24 h.
- **control-spec v13** (`docs/control13` @ `83eddaa`) and full review #5
  item 8 (issue #1 comment 7605729958): three layers per terminal (intent
  `call`/`drv`, voltage evidence `out`, inferred source `src`), `sense`,
  new `master` values, E1–E3 kind `ambiguous`, the start-up admission
  wait. Codes are unchanged from v12.4.
- **control-spec v13.1** (`docs/control13` @ `be16a63`), §10.3 UX list:
  power v7.2 terminal states for `out`, `src` `unresolved`, E1–E3
  `half_output` and `ambiguous`, E11, E10 `rc_swapped`, A6 at 18.7 VAC,
  `master = probing`, `R_ADMISSION`.
- Delta review #6 items 2 and 8 (issue #1 comment 7606441004) and the lead
  ruling on R/C: live terminals at start-up don't prove R/C reversal; one
  installer message. control-spec v13.2 (`docs/control13` @ `9ff884f`)
  still calls it `F_RC_SWAPPED` / E10 `rc_swapped`; firmware is renaming
  it (e.g. `F_UNEXPECTED_LIVE`). This document uses kind
  `unexpected_live`.
- **control-spec v13.4** (`docs/control13` @ `5c6b974`; §10.3 v13.4 and
  §10.3a v13.3 UX lists): `F_UNEXPECTED_LIVE` / E10 `unexpected_live`
  final (scope `multiple` / `single_first`), E1–E3 kinds converged on
  `src` with a `cause` field, rendering predicates (§2.3.2), E5
  `sense_ref`, `T_BLANK` reported as `unknown`, path B (`T_AMB` 2.0 s),
  `R_ADMISSION` on every close while the Y1 gate is on, `y1_load` /
  `y1_restart_protection`, `wdo_follow`, 15 F last gasp.
- `requirements.md` and `architecture.md` on `docs/gate1` @ `6b1c158` still
  describe the relay design; the ruling and v12.4 supersede them.

**Codes** are control-spec v13.1's (§5.3): A1–A21 and E1–E11. Titles and
wording are this document's (§4.14.3). The code is shown on every card and
in HA and ntfy, so a guest can read it out over the phone.

### Changes in v10.10

CR-3, issue #8. Stefan chose radar only, so **the PIR is removed**. An
Acconeer A121 sits behind a flush radome in the chin at (+31, −45.1).
Contract v0.9-draft and `docs/cr3-radar.md` are on `hw/cr3-radar` @
733e0c9.

- **§3.3 is rewritten for the radar.** It covers:
  - wake distance 0.4–1.5 m, approach or dwell;
  - timing targets;
  - a new re-arm rule, so someone who stays in front doesn't re-wake the
    screen every 60 s;
  - approach from the side;
  - presence `unknown` (RADAR_FAULT, or radar off by rule);
  - pets (Q-R6, a recommendation for Stefan to decide).
- §1 glance distance: the screen no longer lights for someone walking past
  at 2–3 m. Once lit, the glance tier still serves a reader at 1–1.5 m.
- ID consequences are in `docs/ux-id-render-brief.md` §11. Wake-buffer
  consequences are in `docs/ux-wake-buffer.md` v1.3.
- New guidelines 39 (presence never drives the screen) and 40 (the radar
  window is blank).

### Changes in v10.9

Delta review #9 item 8 (issue #1 comment 7607833742) and the lead ruling
(comment 7607839279); docs/gate1 @ f35fba9:

- **The HA last-gasp event is best effort.** Only outputs off and the
  saved state are assured; the thermostat makes one HA attempt when the
  cell allows. Every power-loss and restart string says "attempt" or
  "if it got through", never delivery (§3.6, §4.8.1, §4.18, §9).
- **Return after the shutdown commit restarts** (watchdog reset, ≈ 2 s
  dark); "no restart" now applies only to a dip under 1 s (§3.6).
- **OPEN is a wiring alarm, never verified off.** An `open` terminal is
  `not connected · no voltage check`, is listed on the `Not confirmed off`
  line when calls stop, and never counts toward an "off" word (§4.0, §8.5).
- §9 acceptance separates "attempt made" (device log) from "received"
  (HA test instance).

### Changes in v10.8

Delta review #8 item 8 (issue #1 comment 7607555659), docs/gate1 @ 941cae0:

- Compressor rest after a dip or outage counts **from AC return**, not
  from the loss (§3.6, §4.11; control-spec §2.4/§3.7).
- Last gasp: the thermostat makes **one HA attempt**, then a best-effort
  ntfy push; nothing implies delivery (§3.6, §4.8.1, §9).

### Changes in v10.7

Delta review #7 (issue #1 comment 7607116191), control-spec v13.4.1 on
docs/gate1 @ cc0d79a:

- **#8:** the heat wait wording keys on `R_ADMISSION.cause` (`boot`,
  `ac_return`, `check`, `release`), not on the UI's own boot state
  (§4.11, §8.2, §8.5). N8 closed.
- **#6 (lead ruling):** the last gasp is one HA attempt (v10.8 wording);
  ntfy is best effort and skipped when the cell is short (§3.6, §4.8.1).
  The "≥ 3.5 s" wording is removed.

### Changes in v10.6

- **E10 `unexpected_live` final** (scope `multiple` / `single_first`);
  `single_first` releases itself with no low-limit history; N6, N7 closed.
- **E1–E3 kinds** are `stuck_on`, `unresolved`, `ext_energised`,
  `unrequested`, `not_responding`, `open`; `half_output` and `ambiguous`
  are now `cause` lines under `not_responding` / `unresolved` (§4.14.3).
- **Intent words** during blanking, checks, probe and proof: `call sent`,
  `call stopping`, `checking` (§4.0, §8.5); blanking is never `Power
  interrupted`.
- **Path B:** an ambiguous reading may take up to 2.3 s before the master
  opens; nothing affirmative meanwhile; a running call continues (§4.14.1).
- **E5 `sense_ref`** `Wiring sense fault` (§4.14.3).
- **Heat wait after a check or release** (`R_ADMISSION` outside start-up):
  `◔ Heat resumes shortly · compressor rest` (§4.11); new installer fields
  for the Y1 load and restart protection (§4.7.1).
- **Restarts:** planned restarts (update, Settings) also take ≈ 2 s longer;
  `wdo_follow` in Diagnostics (§8.6). **Last gasp:** 15 F cell, ≈ 5 s typical
  (one HA attempt, ntfy best effort); A7 `capacity low` below 8.0 F (§3.6).

### Changes in v10.5

- **No R/C swap claim.** E10 `unexpected_live` (was `rc_swapped`) has one
  installer message: `Unexpected voltage on wires at start-up. Check wiring with a meter. Nothing will run until it's fixed.` A single heat wire adds `(possibly the
  low-limit)`. `R and C are swapped` / `may be swapped` and the
  "swap the wires" step are gone (§4.7.1, §4.14.3, §8.9).
- **No affirmative status while evidence is invalid.** During sense
  blanking and checks the band shows intent only (`◌ Heat call sent`,
  `○ Not calling`), never `Calling`, `on`, `off` or `connected`; the
  previous word is no longer kept (§4.0, §8.2–8.5).
- **`lost` then `shutdown`** stated in order, consistent with W1/G
  ride-through (§3.6, §8.6).
- N5 closed by the ruling.

### Changes in v10.4

- **E10 `rc_swapped`** (superseded in v10.5).
- **`out` uses the v13.1 terminal states** (`full`, `half_pos`/`half_neg`,
  `off`, `open`, `ambiguous`, `no_ac`, `unknown`, …); Diagnostics uses the
  installer words connected / not connected / powered / unknown (§8.5).
- **`src ambiguous` → `unresolved`** (`… output may be stuck on`); new
  E1–E3 kinds `half_output` (`… output faulty`) and `ambiguous` (`…
  output reading unclear`); new **E11** `Output stuck on · which one
  unknown` (§4.14.1, §4.14.3).
- **A6** at 18.7 VAC with `Check the C wire` (§3.6, §4.7.1).
- **Start-up wait** keys on `R_ADMISSION` (timer); `master = probing`
  added; N3 and N4 closed by v13.1 (§8.2, §8.4, §8.12).

### Changes in v10.3

- **Want, measured, source kept apart** (control-spec v13): §8.5 is now an
  `out` table and a `src` table; Diagnostics shows the three side by side;
  new rule 38.
- **Outside W1 is never attributed:** A20 is `Heat wire powered from
  outside`, line `Heat wire powered from outside the thermostat (possibly
  the low-limit)`, everywhere (Home, cards, hold reason, update, wiring
  check, history, HA).
- **Power interrupted:** during an AC loss or ride-through (`out = no_ac`)
  nothing is shown as off, confirmed off or calling (§3.6, §4.0, §8.5).
- **Start-up admission:** on Mercer Island heat may wait up to 5 min after a
  restart or power return; the band reads `◔ Starting up · heat resumes
  shortly`, not an error (§4.11, §8.2, §8.4).
- **E1–E3 kind `ambiguous`** (`… output may be stuck on`), handled as stuck
  on; **a Y1 stuck on blocks heat across restarts until the installer
  clears it** (E2 card); **`heat_on_master` vetoes** (§4.14.1).
- §8.12 gains two spec-text notes (N3, N4).

### Changes in v10.2

- **§8.12 closed** (control-spec v12.4 and lead rulings); §8 rebuilt against
  v12.4. Two small spec-text notes for the Gate 1 review are in §8.12.
- **Roles:** users also set display, brightness and always-on; temperature
  source stays admin; the admin `fan` setting is `Auto · On` (fan with every
  heat and cool call); fan-only stays a mode for everyone (§4.4, §4.7).
- **New E3 kind `unrequested`** `Fan on without a request`: the running
  call continues, G is checked after it (§4.14.2).
- **New E4 kind `F_WDT_LATCH`** `Reset-cause record unreliable` (warning,
  no control effect).
- **Cooling starts on a live faulted fan** (stuck on, from outside,
  unrequested); a dead faulted fan holds cooling (§4.4).
- **A5** is logged for every dip during a call and shown and pushed only
  above 3 dips in 24 h; it clears by itself (§3.6).
- **Rest-time cause** shown: `· after power dip`, `· after a protective
  stop`, `· after a fault` (§8.4).
- **`heat_on_master`** words keyed to the v12.4 state map (§8.3);
  **re-arm per code** from the v12.4 table (§4.14.3); **HA `power`**
  `ok`/`low`/`lost`/`bench` per spec (§8.6).

### Changes in v10.1

- **Codes:** every alert carries its v12 code; the provisional `v11 ref`
  column is gone (§4.14.3).
- **§8 rebuilt** one-to-one against v12.2: top-level signals, call states,
  hold reasons, terminal states, power, hold-up, `last_reset`, OTA, frost,
  low-limit, wiring check, alerts, report and push. Findings in §8.12.
- **No backlight cap** (power v7). The legibility requirement stays: panel
  ≥ 300 cd/m², cover ≤ 2 % (§3.4).
- **Master switch always fitted:** the "without a master" cards and the
  ambiguity note are gone.
- **Power lost** (§3.6): a dip under 1 s stops only cooling (Y1 opens in
  hardware); heat and fan ride through. At 1 s every call stops, the last
  gasp (one HA attempt; ntfy best effort) goes out with the
  backlight off, and the device turns off
  unless power returns first.
- **Stuck on, per channel** (§4.14.1): W1 keeps a heat call while heat is
  wanted (`heat_on_master`); Y1 stops every call; G is an alarm only, heat
  and cooling stay available.
- **On from outside** (§4.14.2): W1 is A20 (title changed in v10.3)
  (info, warning when the room is warm); Y1 is E2 (alarm, heat held, fan
  available); G is E3 (fan unavailable).
- **Watchdog:** every power-up includes a ≈ 2 s deliberate reset before
  `Starting up`; a stalled control task shows `Thermostat not responding`
  within 5 s; resets are attributed, including `safety watchdog` (§3.1, §5).
- **Roles:** users change mode (including Fan) and setpoint only; temperature
  source, display options and the fan setting move to admin (§4.7).
- **ntfy priorities** follow the spec severity: A13 and stuck-on `urgent`.
- **§7:** Q9 decided; Q23 added (where each low-limit senses; lead default).

### Changes in v10 (from v9.1)

- **Removed:** every frost-backstop state, line, card and setting and its
  alerts; the `BS_DISABLE` jumper; `blocked{…}` reasons; relay-driver fault;
  steering relay; relay clicks, `RAIL_DROP`, fan blip; the daily output
  self-test and relay check; relay life; charge inhibit; per-latch service
  clears; welded contacts.
- **Added:** install and wiring check (§4.7.1); mechanical low-limit
  confirmation (§4.7.3); output stuck on alarm (§4.14.1); power lost on
  screen and in HA (§3.6, §4.18); outside-power wording (§4.14.2); the
  frozen-screen rule (§3.1).
- **Kept:** profiles, square 480×480 touch-only layout, the three bands,
  call-not-equipment wording, wake model, roles and PINs, frost 5 °C floor
  (admin), cold alert, WebSocket HA, ntfy, offline-is-unknown, `Thermostat
  calls stopped` (never "All outputs off"), §7 questions with the lead's
  defaults.

Earlier history is in git (`git log -p docs/ux-direction.md`). Nest is a
usability reference only, not a design to copy.

**Authority:** the control spec is the single state map and alert table for
firmware, UI and HA. This document defines **words and layout only**. Where
the two disagree, the control spec governs behaviour and this document is
corrected; UX concerns go in §8.12.

---

## 0. Equipment profiles and what the UI can know

### 0.1 Profile contract

| | **Direct equipment** (Mercer Island) | **Demand signal** (Sun Peaks) |
|---|---|---|
| Wires | Rh, W1, Y1, G, plus **C on a spare conductor** [assumption, to confirm on site] | Rh, C, W1, Y1; **no G** [fact] |
| Power | C wire, ≤ 4.5 VA, 15 F hold-up cell [ruling] | Same |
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
| **Per-terminal voltage sense** on W1, Y1, G (and R/C): whether its own switch conducts with 24 V present (call confirmed), whether a terminal is live when it isn't calling, and whether a wire and load are connected at idle (every terminal) | **Which** outside device powers a live terminal. The master switch (always fitted) tells "own switch stuck on" (§4.14.1) from "powered from outside" (§4.14.2); on W1 the likely outside source is the low-limit, but firmware can't prove it. An open wire past the terminal during a call (A14 is the cover). |
| Whether 24 V is present and adequate; when it was lost (AC-present detector) | Transformer load from other equipment |
| Its own timers (min-off, min-run, start-up wait) | Delays inside the equipment |
| Sensor readings and their age | Whether surfaces are safe from condensation |
| Wall-clock time **only after network time sync** (no RTC) | Time of day after a restart, before sync |
| — | **The mechanical low-limit:** whether it is fitted, set right or working. Only the installer's confirmation (§4.7.3) and W1 live from outside while it calls (A20) are available. |
| — | Whether an alert sent to HA or ntfy reached a person |

UI rule: **show only the left column, and say so when it matters** (`The
thermostat can't see whether the furnace is running`).

### 0.3 Consistency

Checked against the lead rulings, control-spec v12.4 and the power v7.1
summary. `requirements.md` and `architecture.md` on `docs/gate1` @
`6b1c158` still describe relays, clicks and the backstop; they are
superseded and are expected to be rewritten for the full Gate 1 review.
This document has no relay, click, frost-backstop, jumper, kick-arbiter,
relay-life or backlight-cap content left.

---

## 1. Users and context

| Aspect | Assumption / requirement | Design consequence |
|---|---|---|
| Mounting | Wall, hallway, at the old Nest location (Mercer Island); existing locations at Sun Peaks | Cover the old footprint (size **unconfirmed**, Q3). Height inherited, ~1.3–1.5 m (**unconfirmed**). |
| Viewing distance | **Glance** 1–3 m walking past; **interact** 0.3–0.5 m | Two type tiers. The radar wakes the screen only within 1.5 m (§3.3), so the glance tier serves someone who stops at 1–1.5 m. A dark screen does not light for someone passing at 2–3 m |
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
| **Baseline:** 480×480 IPS, QSPI with on-panel frame memory, integrated capacitive touch | Few pins; MCU renders once and idles. A hung MCU can't leave a stale image lit: the watchdog resets it and the backlight and panel reset are pulled off until a fresh frame is drawn (power v7; §3.1 rule 7). |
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

> **Gate 2a (issue #6):** `docs/ux-wake-buffer.md` revises this section's
> timers, always-on, low-buffer behaviour and the face range (§2) for the
> line-draw cap and energy buffer. Where they differ, it wins until the next
> revision of this file folds it in.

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
7. **A frozen screen must not lie.** Answered by power v7 and spec §1.3: the
   watchdog resets the MCU, the backlight and panel stay dark until a frame
   is drawn from current state (the first says `Starting up`), and the
   display shows a call word only from a control snapshot < 5 s old;
   otherwise `Thermostat not responding` with the setpoint controls hidden.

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

### 3.3 Wake sources (radar, CR-3)

**Inputs:**
- Contract v0.9-draft and `docs/cr3-radar.md` §2.1, §3.3, §3.4 and §7, on
  `hw/cr3-radar` @ 733e0c9.
- Stefan on #8: radar only, and the PIR is removed. Pets count as
  presence. Neither site has ceiling fans.

The A121 has two outputs:
- **PRESENCE** goes to HA for home/away. It is maximally sensitive and
  counts people through walls and pets. **It never wakes the screen.**
- **WAKE** (`RADAR_WAKE`) is the only screen source. It means someone is in
  front, within 1.5 m, and approaching or has stopped.

The radar measures range only: it has no angle of arrival. "In front" comes
from the beam, the range window and the front/back budget. It is **not
verified until P-RAD2 passes**.

| Source | Wakes to | Limits |
|---|---|---|
| **Touch** | ACTIVE. The waking touch only wakes | Always, whatever the radar is doing |
| **Radar WAKE** | GLANCE | All the rules in §3.3.1. Never at night unless an alert other than info is active. Never in SAVING level 2 or deeper (ux-wake-buffer §5) |
| **Alert raised** | Nothing by itself. The next WAKE or touch shows it, even at night, at the night cap | The screen never lights an empty room by itself |
| **PRESENCE, remote change, schedule** | Nothing | — |

#### 3.3.1 Distance and timing

- **Range window 0.4–1.5 m.** This is the contract §3.3 value. The admin
  setting `Display › Wake distance` offers `1.5 m` (default) and `1.0 m`.
  - Nothing beyond 1.5 m: the front/back budget is built on 1.5 m.
  - Nothing below 0.4 m is needed, because someone that close is already
    reaching for the glass.
- **Path F fallback (H-CR3-ISO; Q-R16) [UX recommendation].** This
  applies only if P-RAD2 Path N misses the rear/through-wall target.
  - First apply **F-R**: the range floor goes to **0.5 m**, and nothing
    nearer wakes the screen. It adds no latency.
  - Add **F-C** (confirmed approach, T_c ≤ 0.30 s) only if the T1–T6
    rerun still shows a rear wake with F-R. It is never used alone.
  - Lit ≤ 0.8 s after crossing 1.5 m holds in both cases. With F-C it
    has no margin.
  - Someone already inside 0.5 m wakes the screen by touch. That is a
    rare case, and the screen was never meant to light for them first.
- **Approach branch:** the nearest target moves in by ≥ 0.3 m within 2 s.
  - Wake decision ≤ 0.5 s after the person crosses 1.5 m (P-RAD2 limit).
  - Decision to lit ≤ 300 ms p95, the same path as touch from dark
    (ux-wake-buffer §7).
  - **Lit ≤ 0.8 s after crossing 1.5 m.** At a 1.2 m/s walk the person is
    then about 0.5 m away, so the screen is lit before the hand reaches it.
- **Dwell branch:** a target holds in the window for ≥ 1.5 s. Lit ≤ 2.3 s
  after the person stops (the 2.0 s P-RAD2 limit plus 0.3 s).
- **Re-arm (new) [proposal].** Two rules apply together:
  - at most one radar GLANCE per 60 s (unchanged);
  - another wake needs a new approach, or a dwell that starts after the
    window has been empty for ≥ 5 s.

  Someone, or a pet, who stays at the counter beside the thermostat
  therefore gets one GLANCE, not one every 60 s. Touch is never rate
  limited.
- **Touch during the wake.** A touch that lands before the first frame has
  been visible for 300 ms counts as a waking touch (wake only). It never
  becomes a `−`/`+` press the person did not see.
- `T_glance` 15 s, `T_active` 30 s and the 2 s fade are unchanged
  (ux-wake-buffer §3.3).

#### 3.3.2 Approach from the side

The beam is 53° in the E-plane and 65° in the H-plane (−3 dB). The contract
sets the **E-plane vertical**, giving **±26.5° vertical** and ±32.5°
horizontal. The axis is still marked "verify". If it turns out the other
way, the horizontal is ±26.5° and the side numbers below shrink by about
20 %. The −3 dB edge is a soft edge, not a cut-off.

Vertical coverage, ±26.5° about the sensor height h (the mount height minus
about 45 mm):

| Range | −3 dB band | Who is in it at h ≈ 1.4 m |
|---|---|---|
| 1.5 m | h ± 0.75 m (0.65–2.15 m) | Adults and children from chest height up; a large dog's back is near the lower edge |
| 1.0 m | h ± 0.50 m (0.9–1.9 m) | Adults; a 1.1 m child's head |
| 0.5 m | h ± 0.25 m (1.15–1.65 m) | Adult head and shoulders only; children and pets are below |

A child or someone in a wheelchair right in front may be below the main
beam. That is acceptable because touch always wakes the screen, and the
glass is within reach.

**Walking along the wall.** Someone walking along the wall at a distance d
from it enters the ±32.5° cone only at 0.64 d to the side of the device:
- 0.3 m to the side when d = 0.5 m, at a range of about 0.6 m;
- 0.25 m to the side when d = 0.5 m and the cone is ±26.5°.

Before that they are off-axis, so the approach branch may not reach the
wake threshold. The expected behaviour is:

1. **They walk up and stop in front.** The wake usually comes from the
   dwell branch, lit ≤ 2.3 s after they stop. Many people touch first;
   the first touch wakes the screen within 300 ms and does nothing else.
   **Accepted.** Nobody is ever stuck: a guest who touches a dark screen
   gets a response.
2. **They walk past without stopping.** Range falls, then rises. An
   off-axis passer-by may or may not produce a GLANCE. If one does, it is
   bounded by the 60 s rule and budgeted like the walk-pasts in
   ux-wake-buffer §4. **Accepted.**

**Request to electronics for P-RAD2:** add an informative (not pass/fail)
trajectory **T7**: along the wall at 0.5 m, then stop in front. Report the
time from stopping to WAKE and how many passes fire with no stop. The UX
target is the dwell limit above.

**Q-R10 (if P-RAD2 fails the front/back budget).** UX ranks the options:
1. Raise the window minimum to 0.5 m. There is no visible cost: an
   approacher still crosses 1.5 m, and someone closer than 0.5 m touches.
2. Raise it to 0.7 m. The only cost is that someone who walks right up and
   stops gets no dwell wake, so they touch.
3. ABS-T.
4. Last: accept wakes from behind an open doorway or glass. Those light
   the screen with nobody in front of it, which breaks §3.1 principle 2.

#### 3.3.3 Presence unknown (RADAR_FAULT, or the radar off by rule)

The radar has nothing to do with safety. The thermostat controls exactly as
before (contract FW-RADAR-PRES). The UI states are:

| Radar state (firmware) | Screen wake | Shown where |
|---|---|---|
| Working | Radar WAKE and touch | `Display › Wake on approach`: `Working` |
| **Off by rule**: L5, degraded session, AC loss, the first second and the arm wait after AC return | **Touch only** | Nothing new. The reason already has its own UI: `Saving power` (ux-wake-buffer §5), `Power interrupted` and `Starting up` (§3.6). The settings line reads `Paused to save power` |
| **RADAR_FAULT**: 3 recoveries in a rolling hour, presence `unknown` | **Touch only** | An **info** alert, listed only (no banner, not shown to guests): `Approach wake not working`. Body: `The screen will only wake when touched. Presence shows as unknown in Home Assistant. It retries every hour.` The settings line reads `Not working (retrying)`. Control-spec assigns the code; this document proposes none |

Rules:
- **Never show `Working`, `Home`, `Away` or `Occupied` while presence is
  `unknown`.** The thermostat screen has no home/away display in v1. HA
  receives `unknown` and must treat it as "no change", never as away. That
  is a note for the HA integration, and it is Stefan's automation.
- No banner and no every-wake alert. A guest can't act on it, and touch
  still works.
- Recovery clears the info alert silently. Each fault episode is one log
  entry.
- A watchdog or power restart never shows a radar message. The radar
  simply joins once it is armed (≤ 5 s after the enable).

#### 3.3.4 Pets (Q-R6, decided)

**Stefan (#8 7678969413): pets count as presence, with no classification.**
This matches the recommendation below, which now stands as the rule.

The contract counts pets as PRESENCE, which Stefan wants. For WAKE it says
"a pet approaching within 1.5 m **may** wake the screen".

**UX recommendation: do not try to classify pets. Keep the contract as
written, and bound pet wakes with geometry and rules instead.**
- **Geometry.** A pet is mostly below the −3 dB beam at the ranges that
  matter: the band's lower edge is about 0.9 m at 1 m and 1.15 m at
  0.5 m. Its return is also smaller than a person's. The wake threshold
  (≥ 6 dB above the worst rear target) will reject many pet approaches
  without any pet logic [est; confirm on the bench].
- **Rules.** The 60 s rule, the re-arm rule in §3.3.1 and night
  suppression bound the cost of the pet wakes that do get through. A dog
  lying in front gets one GLANCE, not one a minute.
- **Why not a pet filter.** Any threshold or height rule strict enough to
  reject a medium dog will also miss a small child. That fails the
  family-and-guests users (§1), and children matter more than pets here.
- **Household lever.** `Display › Wake on approach` (`On` / `Alerts only` /
  `Off`, admin) already exists. A home with a pet that keeps waking the
  screen sets `Alerts only`.
- **Bench, informative:** add a pet-sized target trajectory, about
  0.3–0.6 m high, approaching to 0.5 m, to P-RAD2 or P-RAD5. Report the
  wake rate.

**Alternative for Stefan:** "pets must never wake the screen". That needs
firmware gating on the approach speed and amplitude profile. It can't be
promised without bench data, and it risks missing children. UX does not
recommend it.

### 3.4 Screen heat, brightness and legibility

- With a C wire the limit is **heat at the built-in sensor** (bench TH2).
  Three levels: **night cap**, **dim glance**, **active** (ambient-scaled).
  Always-on is offered only at a level whose sensor offset is within budget
  or compensated.
- **No backlight cap** in any state (power v7). During a power loss the
  backlight is simply off (§3.6).
- **Legibility requirement:** at 2000 lux on the face, primary text needs
  about 7 : 1. With a 2 % cover that needs ≥ 77 cd/m² lit white; at full
  brightness a ≥ 300 cd/m² panel gives about 32 : 1 *est.*, so the margin is
  comfortable and covers ageing and a dimmer ambient-scaled level. Hence:
  **panel ≥ 300 cd/m², cover ≤ 2 %**.

### 3.5 Night and always-on

- **Night** (ambient below a threshold): no approach wake except for alerts;
  touch wakes at the night cap; dark theme. The screen never lights a dark
  room by itself.
- **Always-on** (user, `Display › Always on`): **Off** (default until bench
  TH2), **Daytime** (dim Home by day), **Always** (dim by day, night-cap
  digits at night). Approach or touch raises it to normal brightness.

### 3.6 Power: 24 V low, power lost and return

The UI renders `power` and `holdup` from the control spec (§8.6). There is
one source in v1 (C wire). `Bench power` (`dc_injected`) shows as a chip on
Home so a bench unit is never mistaken for an installed one. There is no
power stealing and no "running on backup" state.

**24 V low** (`power = low`: below 18.7 VAC for 10 s). Running calls
continue; new calls are held: `⏸ Heating held · 24 V low`, no countdown.
Alert **A6** `24 V low · new calls held` is raised at the same time and
clears by itself. Line 2 `The 24 V supply is abnormal.`; next step `Check
the C wire and the transformer.` (A call wire landed on C puts the supply
through that equipment.)

**Power lost** (24 V gone; the hold-up cell keeps the logic up for the
last gasp). Two phases, in this order: **`lost`** (0–1 s): cooling stops in
hardware, heat and fan **ride through** (their calls continue), nothing is
claimed off and nothing is published; then **`shutdown`** (at 1 s): every
thermostat call stops, state is saved (assured, with a reserve) and the
thermostat makes one last-gasp attempt to HA if the cell allows (best
effort). `Power interrupted` is
the terminal word in both phases (no evidence); it never means "off".

| Phase | Device (control-spec §2.4) | Screen | HA / phone |
|---|---|---|---|
| **24 V gone** (`lost`) | Cooling (Y1) opens in hardware at once; heat (W1) and fan (G) ride through. No terminal reading is evidence now (`out = no_ac`): nothing is claimed off | Backlight off at once; touch does nothing | Nothing yet |
| **Back within 1 s** (a dip) | Heat and fan never stopped. Cooling waits its full rest time, counted from when power returns | Next wake: `◔ Waiting · cooling call in about 5 min (compressor rest · after power dip)` | Dip recorded with its exact length (`last_dip`, `dips_24h`); A5 only above 3 in 24 h |
| **Still gone at 1 s** (`shutdown`) | Every thermostat call stopped (this can't stop a low-limit or an outside feed); state saved; **last gasp** (best effort): one attempt to send A4 to HA on the open session, then one ntfy push if enabled, each only if the cell has time beyond the reserve. Neither is assured to be sent or to arrive | Dark (no "Power lost" frame: lead ruling) | If the attempt got through: `Power lost at 14:02 (reported by the thermostat)`; otherwise nothing yet (offline after 15 min, §4.18). Terminals `power interrupted`, never off; ntfy `Power lost` if sent |
| **Back before the cell runs out** | The device restarts (watchdog reset, ≈ 2 s dark), then the start-up wait; every rest time counts from when power returns | `Power was lost · off for 40 s` (exact) | A4 on reconnect (`exact`); `power` back to `ok` |
| **Cell runs out** | Device off | Dark | Unavailable after 90 s; integration offline alert after 15 min (§4.18) |
| **Back after a restart** | ≈ 2 s watchdog self-test reset, then `Starting up`, the start-up wait and every rest time from boot (§5); Mercer Island heat may wait up to 5 min (§4.11) | Home with the A4 card; `◔ Starting up · heat resumes shortly` while heat waits | A4 on reconnect: `Off for an unknown time`, then `up to N min` after sync |

A4 card (after a restart):

```
┌────────────────────────────────────────┐
│ ⚠ Power was lost                   A4  │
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

- **Outage length** (`outage`): `exact` → `Off for 40 s`; `unknown` → `Off
  for an unknown time · clock not set yet`; `bounded` → `Off for up to 12
  min`, updated in place at the first sync. Always a bound; never a start
  time the device doesn't know.
- **Several cuts before sync** (`combined`): one card, `Power was lost 3
  times · up to 47 min in total`; `OK` acknowledges the group.
- Details: `The heating can't run without 24 V either, if the transformer is
  off. The low-limit at the furnace needs the same 24 V.` (Sun Peaks:
  `…at the zone controller…`.)
- **A5 `24 V interrupted`** (warning). Every dip during a call is logged
  (Settings › Power and HA diagnostics); A5 is shown and pushed only when
  there are **more than 3 dips in 24 h**, and clears by itself when the
  count falls to 3. Line 2: `24 V dropped 4 times in 24 h, the last for 0.4
  s at 14:02. Cooling stopped each time and waited its rest time; heat and
  fan carried on.` Next step: `Check the 24 V transformer and the R and C
  wires.` Details lists the dips with their lengths. A single dip shows only
  as the cooling rest countdown and the diagnostics line.
- **During an update:** a download restarts from the beginning; a cut during
  the post-update check rolls back (A8 `Update rolled back`).

**Hold-up cell ("power backup")** is diagnostic only: Settings › Power ›
Diagnostics and an HA diagnostic entity, never a status word or wait reason
(`holdup` words in §8.6). Its faults raise **A7** `Power backup needs
service` (info) with the kind on line 2 (`not charging`, `capacity low`
(estimated capacity below 8.0 F; a phone push may be skipped on a cut),
`too hot · charging paused`, `disconnected (over-voltage)`) and the risk
line `If power is cut, the thermostat may not report it until power
returns.` Calls are never delayed by the cell.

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
or behind a tap). Every word maps to a control-spec v12.4 value in §8:

| Word | Meaning | Example |
|---|---|---|
| **Calling for heat / cooling / fan** | `CALLING` **and** `on_confirmed`: the drive is on, the terminal measures live and the source is this thermostat. Not proof the equipment runs. | `● Calling for heat` |
| **… call sent · can't confirm** | **Bench only** (`out = bench`): calling, no 24 V reference to confirm. | `◌ Heat call sent · can't confirm` |
| **Not calling** | Mode on, no call | `○ Not calling · at 20°` |
| **Waiting** | Call needed, held by **this thermostat's** timer; exact time | `◔ Waiting · cooling call in about 4 min` |
| **Ending** | No longer needed, held on by min-run or fan overrun; exact time | `◔ Ending · heat call ends in about 2 min` |
| **Held** | Call needed, blocked by a condition with no fixed end; reason always shown | `⏸ Cooling held · condensation backstop`, `⏸ Heating held · 24 V low` |
| **Off** | Mode off (frost wording in §4.1) | `Off · frost protection 5°C` |
| **Unavailable** | Channel faulted, or not installed | `Cooling unavailable · output fault` |
| **… stuck on** | Terminal live while not driven; it dropped when the master opened, so this thermostat's own switch is stuck (§4.14.1) | `⚠ Heat output stuck on` |
| **… may be stuck on** | Same, but the check couldn't tell its own switch from outside power (`unresolved`); handled as stuck on | `⚠ Heat output may be stuck on` |
| **Heat call continues** | W1 stuck on while heat is wanted; the master switch carries the call (`heat_on_master`) | `⚠ Heat call continues · output stuck on` |
| **… powered from outside** / **… on from outside** | Terminal stays live with the master proven open: something else powers it (§4.14.2). The cause is inferred, never stated as known | `Heat wire powered from outside the thermostat (possibly the low-limit)` |
| **… state unknown** | Terminal sense can't be trusted; every earlier word is withdrawn | `? Heat output state unknown` |
| **Power interrupted** | 24 V reference gone (`no_ac`): no terminal reads as off or calling; heat and fan may be riding through. HA and Diagnostics (the screen is dark) | `Power interrupted` |
| **Setup in progress** | Commissioning; firmware makes no call except a check step | `⚙ Setup in progress · thermostat calls stopped` |
| **Starting up** | First frame after every boot, before the start-up wait. The backlight can't light until **0.47–1.18 s after power-up** (display-branch over-current soft start). Until then the screen stays dark, with no splash expected. The first lit frame is `Starting up`, never a stale, garbage or white frame. A touch before first light is ignored, with no state change; on Mercer Island heat may then wait up to 5 min for the cooling rest time (§4.11) | `Starting up`, `◔ Starting up · heat resumes shortly` |
| **Thermostat not responding** | The control snapshot is ≥ 5 s old; setpoint controls hidden | `? Thermostat not responding` |

Display rules:

- **Three layers, never merged:** what the thermostat wants (`call`,
  `drv`), what its terminal sense measures (`out`) and the inferred source
  (`src`). A status word needs the intent **and** the measured evidence; a
  raw request never produces `Calling`. An inferred source is a separate
  line and is said as `possibly` (§8.5).
- **"All outputs off" is never used.** Firmware stopping reads `Thermostat
  calls stopped`; any configured terminal not confirmed off is named on the
  next line: `Not confirmed off: W1 (stuck on)`, `Y1 (not connected)`,
  `all outputs (state unknown)`. A terminal reading `open` (no load seen)
  is a wiring alarm, not a verified-off reading: it is always listed here
  and never shown as `off`. During a power interruption no terminal is listed as off or
  not off; the line is `Power interrupted`.
- **A timer and a condition together** show **Held** with the reason; Details
  adds the timer.
- **While evidence is invalid** (sense blanking after a command, a check,
  probe or proof, `out` = `unknown`/`ambiguous`, or sense unqualified), no
  affirmative status is shown: no `Calling`, `on`, `off` or `connected`,
  and no earlier word is kept. The band shows intent only: `◌ <Heat> call
  sent` (drive just turned on), `◌ <Heat> call stopping` (drive just turned
  off), otherwise `◌ Checking outputs`; Diagnostics `Measured` reads
  `checking`. Blanking is never `Power interrupted` (that is `no_ac`
  only). Normally under 1 s; an unclear reading may last up to 2.3 s (path
  B); the next valid reading sets the word.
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
  then the `Not confirmed off:` line if any. The one exception is a stuck W1
  with heat wanted: `⚠ Heat call continues · output stuck on` (§4.14.1),
  also in safe mode.
- **Heat wire powered from outside** (A20, §4.14.2) shows as an info line
  under the call band (`… (possibly the low-limit)`), never as this
  thermostat's heat word and never as a known low-limit call.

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

- `[✣ Fan]` switches to fan-only mode (`mode = fan`; any user, guests too)
  and remembers the previous mode, which `[Stop fan → Heat]` names. A
  fan-only timer (`Until stopped · 1 h · 4 h`) is Q2; it needs a spec field
  before it is offered (§8.12 N1), so v1 shows `Until stopped`.
- **Fan with heating and cooling** (`fan`, admin, Settings › Fan): `Auto`
  (default: the fan runs with cooling, and with heat as the furnace decides)
  or `On` (the fan is called for the whole of every heat and cool call,
  overrun included). Users see it read-only.
- `Calling for fan` only when G is confirmed. Detail: `It can't see whether
  the blower is running.` Never `Fan running` or `Blower on`.
- In Cool mode the fan call comes first. If G is faulted **but live** (stuck
  on, on from outside, or on without a request), the fan already has power,
  so cooling starts on it and the fault card says so. If G is faulted and
  not live: `⏸ Cooling held · fan output fault`.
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
  - after 10 min, info alert A9 `Clock not set · schedule paused` (`Holding 20°C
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
| **User** (family, guests) | No PIN | **Mode (including fan-only) and setpoint**, within installer limits; **display**: brightness, night cap and always-on; `Reset`/`OK` on acknowledge-class alerts. Everything else is visible read-only with `Ask the admin to change`. |
| **Admin** | Admin PIN; in HA, HA admin users | Also: fan with heating and cooling (`fan` Auto/On), temperature source, frost settings and the cold-alert limit (A13), night setback, lock options, HA pairing, primary client and forget, `HA may acknowledge alerts`, Wi-Fi, ntfy |
| **Installer** | Installer PIN, device only, never from HA | Profile, terminals, units, wiring check, equipment check, **low-limit confirmation**, condensation backstop, timers, setpoint limits, sensor offset, installer-class resets (one per service-menu item), admin PIN reset, factory reset, diagnostics; frost, A13 and ntfy too |

Roles follow control-spec v12.4 §2.7 (lead rulings F5, F6). The child lock
(`Display › Lock`) is admin, so a guest can't turn it on or off.

**PIN sessions:** numeric keypad with ≥ 12 mm keys; PIN never shown, sent or
logged. Timeout 2 min idle (admin), 10 min (installer, kept alive by a
running check step). A display timeout wakes back to Home, not into settings.

**Lockout:** per PIN, 5 wrong entries → 30 s, doubling to 15 min; survives a
restart; never affects control or alerts. At 10 wrong in a row, warning
A18 `Repeated wrong PIN entries` (clears on a correct entry).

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

**Commissioning** (`control = commissioning`, `Setup in progress`): entered
while wiring settings are edited, after a configuration change that isn't
finished, or when the sensed wiring changes (E10 `wiring_changed`, after
10 min stable at idle). Firmware makes no call except a check step. Home and
HA: `⚙ Setup in progress · thermostat calls stopped`. Leaving applies the
full start-up wait: `Setup finished · calls start after the start-up wait`.
The frost and cold (A13) alerts still run.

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

Results per terminal (control-spec §2.7; every terminal can be checked at
idle with the master closed; values in §8.9):

| Sensed | Set up | Row | Outcome |
|---|---|---|---|
| Wire seen | Yes | `✓ wire seen` | Pass |
| No wire seen | Yes | `✗ no wire seen` + fix text | Blocks finishing (E10 `no_wire_seen`) |
| Wire seen | No | `! wire seen, not set up` (`A wire is connected to G but G is not set up.`) | Blocks finishing: configure it, or remove and insulate the wire |
| No wire seen | No | `– not set up · no wire` | Pass (an unused G reads "open"; not an error) |
| 24 V at idle | Any | `⚠ 24 V on <terminal> while not calling` | Blocks finishing; the master check then shows stuck on (§4.14.1) or from outside (§4.14.2). **W1 from outside** may finish if the installer records `Heat wire powered from outside now (possibly the low-limit)`; the check repeats once it stops |
| R–C absent | — | `✗ No 24 V between R and C` | Blocks: `Check R and C at both ends and the transformer.` |
| R–C low | — | `! 24 V low (17.9 V) · check the C wire` (below 18.7 V) | Warning; may finish |
| Voltage on every loaded terminal at start-up | — | `✗ Unexpected voltage at start-up` (E10 `unexpected_live`) | Blocks: `Unexpected voltage on wires at start-up. Check wiring with a meter. Nothing will run until it's fixed.` Single heat wire: `Unexpected voltage on wires at start-up (possibly the low-limit). Check wiring with a meter. Nothing will run until it's fixed.` Never tells anyone to swap wires. Scope `single_first` clears by itself when that wire reads off, with no low-limit history (the release doesn't prove a cause); scope `multiple` needs the installer |

- **Cooling equipment (installer, Settings › Wiring):** `Y1 load:
  Contactor (tested type) · Electronic · Not known` (default `Not known`)
  and `Compressor restart protection: Verified · Not verified`. Help line:
  `Unless both the board and this load are qualified, heat waits up to 5
  min after a restart so the compressor's rest time is kept.` No user
  sees these.
- The check closes no output. Each output's switch is first proven on its
  first real call (terminal sense confirms it); a failure then is E1/E2/E3
  `Output not responding` (§4.14.3).
- The record (date, installer, results) is stored. At later boots the same
  observations raise the normal alerts, not a block. A later change in the
  sensed wiring re-enters commissioning with E10 `Wiring changed · setup
  needs finishing`; calls on that channel stop (W1 or Y1: all calls).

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
- **Failure** (E10 `observation`): `Equipment check failed · <step> · <what
  was seen>`, installer class, calls stopped. Fix text e.g. `Heat and
  cooling may be swapped at the furnace. Check W1 and Y1 there, then run the
  check again.`
- **Skip:** recorded (`Equipment check: skipped 12 Dec 2026`); info alert
  A16 `Equipment check not done`; `OK` hides it from Home for 30 days; it
  never wakes the screen.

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
│ Set to: [ 4°C ▾ ]  (as fitted)         │
│                                        │
│ [ Fitted and tested ]                  │
│ [ Not yet ]                            │
└────────────────────────────────────────┘
```

- **Fitted and tested** stores the date, installer and the setting the
  installer typed (informational only; this thermostat can't check it).
  Settings › Frost then shows `Low-limit at the furnace: confirmed fitted
  and tested 12 Dec 2026 · this thermostat can't check it`.
- **The typed setting must be below the frost setting** (so this
  thermostat's frost call acts first). A setting at or above it is refused:
  `The low-limit must be set below the frost setting (5°C). Turn the
  low-limit down, or raise the frost setting.` Lowering the frost setting to
  or below the typed setting is refused the same way.
- **Not yet** finishes setup (control works) but raises warning A21
  **`Low-limit not confirmed`**: line 2 `The installer hasn't confirmed the
  low-limit thermostat at the furnace. If this thermostat stops, nothing
  will heat the house to prevent freezing.` Next step `Installer: fit and
  test the low-limit, then confirm it in Settings.` It stays on Home until
  confirmed (`OK` collapses it to a banner), wakes on approach like other
  warnings, and is pushed and sent to HA. A factory reset returns it to
  `not confirmed`.
- The installer can withdraw a confirmation (`Not fitted any more`), which
  raises the same warning.
- **Low-limit history** (Settings › Frost, last 20): each time W1 was
  powered from outside (A20), with start, end and room temperatures:
  `3 Dec 02:10–04:40 · room 4.8 → 6.1°C (lowest 4.6°C)`. Labelled `Heat
  wire powered from outside · possibly the low-limit`.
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
- **Cold-alert limit** (A13): default 7 °C / 45 °F, range 5–15 °C; alert
  after 5 min below, or while frost protection calls; clears 1 °C / 2 °F
  above. It never calls for heat. Provisional until bench TH3.
- **Users** see `Frost protection 5°C · ask the admin to change`.
- **Turning it off** (admin or installer) asks: `Turn off thermostat frost
  protection? This thermostat will no longer heat to 5°C while Off. Only the
  low-limit at the furnace would heat the house, if it is fitted.` Button
  `[ Turn off anyway ]`. If the low-limit isn't confirmed, the dialog adds
  `The low-limit hasn't been confirmed, so nothing may heat the house.`
- **Stored value below the floor** (after a firmware change, or at boot):
  info alert A15 `Frost setpoint raised to 5°C`, `[ Confirm ]` (admin or
  installer).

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
- **Send** (`level`): `Warnings and faults` (default), `Faults only`,
  `Everything` (adds info). A13 `Room is cold` is always sent.
- `[ Send test ]` → `Test accepted by the server at 14:05. Check that your
  phone received it.` or `Test failed · <reason>` (`server unreachable`, `not
  authorised (check the token)`, `topic rejected`, `no internet`, `Wi-Fi not
  connected`, `rate limited by the server`).
- **Accepted by server** is the strongest claim; never `delivered`. Pushes
  wait while the clock is unset (certificates), cold alerts first.
- **Wording** = on-screen title and code, then line 2, device name and start
  time. Priority from the spec severity: A13 and E1–E3 `stuck_on` `urgent`;
  other alarms `high`; warnings `default`; info `low`.
- **Last gasp (best effort):** after one HA attempt, one ntfy `Power was lost` (A4) on
  the connection kept open for it, **best effort**: the thermostat skips it
  when the cell's remaining time is short, and a push can fail. Neither
  attempt implies delivery. If the push didn't go, A4 is pushed after power
  returns.
- One push per raise and per clear (`Resolved: <title>`); the same alert at
  most once per 30 min; at most 10 an hour, then one summary. Failing for 1 h
  or 5 in a row raises info A19 `Push notifications failing` (never pushed).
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
| Built-in fault, BLE valid | `Built-in sensor fault — using Bedroom` + A2 |
| Chosen BLE lost, built-in valid | `Using Hall — Bedroom lost` + A3 |
| **No valid temperature** | Persistent A1 (below) |

Without a valid reading the value is `—`, never the last value.

```
┌────────────────────────────────────────┐
│ ⚠ No valid temperature reading     A1  │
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
- **Start-up wait** at every boot and after setup: `◔ Waiting · cooling call
  in about 5 min · after restart`. After a power dip without a restart only
  cooling waits, with its compressor rest counted from when power returns (§3.6).
- **Heat after a restart or power return (Mercer Island, direct):** the
  master switch closes only after the cooling output's 5 min rest, so heat
  may wait up to 5 min. Band: `◔ Starting up · heat resumes shortly`, no
  countdown, no amber, no card. Details: `After a restart or power return,
  heat waits up to 5 minutes so the cooling equipment's rest time is
  respected first.` Sun Peaks: its 10 min rest time already applies; no
  extra line. Not an error, never pushed.
- The same gate applies to **every** master close while it is on. The band
  follows `R_ADMISSION.cause` (control-spec §2.3.2 step 3), never the UI's
  own boot state:

  | `cause` | Band | Details |
  |---|---|---|
  | `boot` | `◔ Starting up · heat resumes shortly` | As above |
  | `ac_return` | `◔ Power back · heat resumes shortly` | `Power came back. Heat waits up to 5 minutes so the cooling equipment's rest time is respected first.` |
  | `check` | `◔ Heat resumes shortly · compressor rest` | `After an output check, heat waits about N min for the cooling equipment's rest time.` |
  | `release` | `◔ Heat resumes shortly · compressor rest` | `The unexpected voltage has gone. Heat waits about N min for the cooling equipment's rest time.` |

  No countdown in the band, no amber, no card, never pushed. An unknown
  `cause` value shows the `check` wording.
- The setpoint is shown as set; a hold never rolls it back.
- Demand profile: only timers the demand profile defines; no compressor
  timers. Every hold reason's words are in §8.4.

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
│ Last dip: 0.4 s at 14:02 · 1 in 24 h   │
│ Last restart: power on                 │
│ 24 V: 26.1 V                           │
└────────────────────────────────────────┘
```

Top for everyone: source and `24 V OK` / `24 V low` / `No 24 V`. Diagnostics
(and HA diagnostic entities): backup state (§8.6), last loss with its bound,
last dip and dips in 24 h, last restart reason (`last_reset`, §8.6),
measured 24 V. Nothing about power on Home except `Bench power`, the `24 V
low` hold and power alerts.

### 4.13 Update

- Download: any time except while 24 V is low or lost, in safe mode or with
  an installer-class fault (`Updates paused · <reason>`).
- **Restart only when nothing is waiting:** no call, no waiting or held
  demand, no frost demand, no fan overrun, not in setup or a check step, and
  the heat wire isn't powered from outside (A20). `Update ready ·
  installs when nothing is waiting`; Details names what it waits for.
- Restarting: `Installing update — back in about 1 min. Thermostat calls stop
  during the restart. Calls may wait up to 5 min after restart (equipment
  protection).`
- Verifying: `New version 1.3.0 running · checking (about 10 min)`.
- Rolled back: persistent A8 `Update rolled back · restored 1.2.3` until OK.
- An update never delays a call. Automatic vs tap-to-install: Q5.

### 4.14 Faults and alerts

**Card template** (every alert; the v12 code sits right of the title):

```
┌────────────────────────────────────────┐
│ ⚠ Heat output not responding       E1  │  ← title and code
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

1. **Title and code:** identical in HA and ntfy.
2. **What the device did.**
3. **What still works**, only what the spec keeps enabled. All-scope faults
   say `Thermostat calls stopped.` plus `Not confirmed off: …` if needed.
   Never `All outputs off`. If thermostat frost protection can't run,
   Details says so and names the low-limit as the remaining layer (with its
   confirmation state).
4. **Since**, the HA report word, the ntfy line.
5. **One next step**, by re-arm class (control-spec §5.1):

   | Class | Next step | Buttons |
   |---|---|---|
   | AUTO | `Clears by itself when <condition>.` | none |
   | ACK | `Fix: <check>, then press Reset.` | `[ Reset ]` any role; in HA only if `HA may acknowledge` is on |
   | INSTALLER | `Installer reset needed. Contact the installer and quote <code>.` | none for users and admins |

   Escalation (ACK → installer after the 3rd in 7 days) changes the card and
   Details says why. Codes are documented so a guest can read one by phone.

**Severity** (spec §5.3) sets the look: **alarm** red outline with ⚠, wakes
on approach at night; **warning** amber, wakes on approach at night;
**info** no icon colour, never wakes the screen (rule 33).

#### 4.14.1 Output stuck on (E1 / E2 / E3 kind `stuck_on`, alarm)

Terminal sense shows W1, Y1 or G live while this thermostat isn't driving
it. Firmware opens the master switch for 0.8 s. If the terminal drops, its
own switch is stuck on (this section). If it stays live, something else
powers it (§4.14.2). Any other result can't be told apart (kind
`unresolved`, below) and is handled as stuck on. What follows depends on the channel (control-spec
§2.3.1, lead rulings):

| Channel | Device | Call band | Still works |
|---|---|---|---|
| W1, heat wanted (`heat_on_master`) | Master closes while heat is wanted and opens when it isn't, with the heat timers | `⚠ Heat call continues · output stuck on` | Heat (through the master); cooling and fan unavailable |
| W1, heat not wanted | Master open | `⚠ Thermostat calls stopped · heat output stuck on` | Heat again when it is wanted |
| Y1 | Master open, across restarts and power cuts, until the installer clears it | `⚠ Thermostat calls stopped · cooling output stuck on` | Nothing from this thermostat, heat included; a fitted low-limit works on its own |
| G | Master re-closed; G stays live | `⚠ Fan output stuck on · the fan may keep running` | Heat and cooling (cooling starts on the live fan, §4.4) |

W1 (heat wanted):

```
┌────────────────────────────────────────┐
│ ⚠ Heat output stuck on             E1  │
│ W1 stayed on while the thermostat      │
│ wasn't calling: its heat switch may be │
│ shorted. Heat is still needed, so the  │
│ master switch keeps the heat call on   │
│ and ends it when the room is warm.     │
│ Cooling and fan are unavailable.       │
│ Since 14:02                            │
│ Reported to Home Assistant at 14:02    │
│ Installer reset needed. Leave the heat │
│ on if the house is cold.               │
│ [ Details ]                    [ OK ]  │
└────────────────────────────────────────┘
```

Y1:

```
┌────────────────────────────────────────┐
│ ⚠ Cooling output stuck on          E2  │
│ Y1 was on while the thermostat wasn't  │
│ calling: its cooling switch may be     │
│ shorted. The master switch is open.    │
│ Thermostat calls stopped, heat too.    │
│ This stays after a restart or power    │
│ cut until the installer clears it.     │
│ The low-limit at the furnace can still │
│ call for heat.                         │
│ Since 14:02                            │
│ Reported to Home Assistant at 14:02    │
│ Installer reset needed. Contact the    │
│ installer and quote E2.                │
│ [ Details ]                    [ OK ]  │
└────────────────────────────────────────┘
```

G:

```
┌────────────────────────────────────────┐
│ ⚠ Fan output stuck on              E3  │
│ G is on while the thermostat isn't     │
│ calling, and it can't switch it off.   │
│ The fan may keep running.              │
│ Heat and cooling still work.           │
│ Not confirmed off: G (stuck on)        │
│ Since 14:02                            │
│ Reported to Home Assistant at 14:02    │
│ Installer reset needed. Contact the    │
│ installer and quote E3.                │
│ [ Details ]                    [ OK ]  │
└────────────────────────────────────────┘
```

- Titles: `Heat output stuck on` (Sun Peaks `Heat demand stuck on`),
  `Cooling output stuck on` (`Cooling demand stuck on`), `Fan output stuck
  on`.
- `may` because the equipment isn't observed (rule 2). The W1 heat call is
  `Heat call continues`, not `heating continues`: the thermostat can't see
  the furnace. Call-band words for each `heat_on_master` state are in §8.3.
  HA's climate card shows its standard `Heating` action while the master is
  closed and W1 is live (control-spec §2.3.1); the HA alert carries the E1
  wording.
- **Low-limit line** on the Y1 card only if the low-limit is confirmed (§4.7.3);
  otherwise `Nothing else is set to heat the house.` in amber.
- **`confirmed_off` false** (the terminal later reads live again with the
  master open): add `Not confirmed off: <terminal>`; for Y1 also `If it
  shouldn't run, turn off power at the outdoor unit.` Never advise cutting
  furnace power for W1 (rule 36).
- Persistent across restarts and power cuts; installer reset after the
  switch passes an idle check; pushed `urgent`.
- **Kind `unresolved`** (`Heat / Cooling / Fan output may be stuck on`):
  the check's readings didn't fit either answer (for example the master
  side stayed powered, or the reading was lost), so the thermostat can't
  tell its own switch from outside power. Same
  handling, card layout and persistence as stuck on; line 2 `<T> stayed on
  and the thermostat couldn't tell whether its own switch or something else
  is powering it.`
- **`heat_on_master` stops at once** (min-run ignored) when any veto
  applies: 24 V not OK, terminal sense not trusted, Y1 not confirmed off,
  another installer fault (E2, E4, E6, E7, E8, E10) or a protective stop.
  Band `⚠ Thermostat calls stopped · heat output stuck on`; Details names
  the veto. In safe mode the heat call continues only with no veto.
- **Unclear reading (path B):** an unrequested W1/Y1 that reads unclear is
  treated as possibly powered; the master opens after up to 2.3 s. A
  running call continues meanwhile and nothing affirmative is shown. If
  it is still unclear with the master open: kind `unresolved`, cause
  `ambiguous`, line 2 `The thermostat couldn't read <T> clearly enough to
  tell.`
- **Found at the master close** (`found_at` = proof): Details adds `Found
  when the master switch closed; the start-up check couldn't see it.`
- **A half-wave stuck switch** (class `HALF_POS`/`HALF_NEG`) uses the same
  stuck-on text.

**E11 `Output stuck on · which one unknown`** (alarm, installer). Found
before the master closes (the pre-close probe); hardware can't say which
output. Line 2 `One of the thermostat's output switches is stuck on, and
it can't tell which. The master switch stays open, so no thermostat call
reaches the equipment.` With one configured terminal the spec names it:
title `<Heat> output stuck on`, as E1–E3. Then, as for E2: `This stays
after a restart or power cut until the installer clears it.`, the
low-limit line, and `Installer reset needed. The installer finds the
output with a meter; quote E11.` Never `All equipment is switched off`
(the thermostat can't see a low-limit or an outside feed).

#### 4.14.2 A terminal powered from outside

The master is proven open and the terminal stays live, so something other
than this thermostat powers it. The screen says what was measured; it never
names the cause as known.

| Terminal | Code, severity | Device | Screen |
|---|---|---|---|
| W1 | **A20** `Heat wire powered from outside`, info; **warning** when the room is above 10 °C for 10 min | Master re-closed; cooling held (`R_W1_EXTERNAL`); fan allowed; this thermostat doesn't call W1 | Info line under the call band; `⏸ Cooling held · heat wire powered from outside` |
| Y1 | **E2** `Cooling wire on from outside`, alarm, installer | Master re-closed; heat held while Y1 is live and for 0.3 s after (`R_Y1_EXTERNAL`); fan available | `⏸ Heating held · cooling wire on from outside` |
| G | **E3** `Fan wire on from outside`, alarm, installer | Master re-closed; fan output unavailable; heat and cooling available (cooling starts on the live fan) | `Fan unavailable · fan wire on from outside` |
| G during a heat or cool call | **E3** `Fan on without a request` (`unrequested`), alarm; clears itself when refined | The running call is **not** interrupted; G isn't requested. At the first moment with no heat or cool call, the master check runs and turns this into stuck on (§4.14.1) or from outside (above) | `Fan on without a request · checked after this call` |

**A20 is expected, not a fault.** Where a low-limit is wired R–W, W1 reads
live while it calls, but the thermostat can't tell that from any other
outside feed. It must not look like a fault, name the low-limit as the
known cause, or tell anyone to turn the heat off.

- Info line: `Heat wire powered from outside the thermostat (possibly the
  low-limit)`. Details: `Something other than this thermostat is powering
  W1. The low-limit at the furnace is the expected cause, but the
  thermostat can't tell. It isn't calling for heat itself and can't see
  whether the furnace runs.` (Sun Peaks: `…zone controller…`.)
- With the room cold, the A13 `Room is cold` card carries it as line 3.
- **Warm escalation** (warning; rests on the Q23 default that the low-limit
  senses in the zone it protects): line 2 `…and the room is 21°C, so a
  low-limit shouldn't be calling.` Next step `Installer: check the
  low-limit's setting and where its sensor is, and the W1 wiring.`
- Settings › Frost lists each low-limit event (§4.7.3).

**E2 card** (Y1 from outside):

```
┌────────────────────────────────────────┐
│ ⚠ Cooling wire on from outside     E2  │
│ Y1 is on, but not from this            │
│ thermostat. The cooling equipment may  │
│ be running by itself.                  │
│ Heat is held while Y1 is on: heat and  │
│ cooling are never called together.     │
│ The fan still works.                   │
│ Since 14:02                            │
│ Reported to Home Assistant at 14:02    │
│ Installer reset needed. Contact the    │
│ installer and quote E2.                │
│ [ Details ]                    [ OK ]  │
└────────────────────────────────────────┘
```

E3 reads the same for G: `G is on, but not from this thermostat. The fan
may be running by itself. Heat and cooling still work.`

E3 `unrequested` line 2: `G came on while this thermostat wasn't calling
for the fan. The <heat / cooling> call carries on; the thermostat checks G
when it ends.` Next step: `No action needed now. If this card changes to
"stuck on" or "from outside", contact the installer.` It is replaced (not
stacked) by the refined E3 card.

#### 4.14.3 Alert list (control-spec v13.4 §5.3)

| Code | Title | Severity | What still works | Clears |
|---|---|---|---|---|
| A1 | No valid temperature reading | warning | Fan-only (if G); frost can't run | AUTO |
| A2 | Built-in sensor fault | warning | Control on a Bluetooth sensor | AUTO |
| A3 | Bluetooth sensor lost | warning | Control on the built-in sensor | AUTO |
| A4 | Power was lost (`… 3 times`) | warning | Everything, after the start-up wait | OK (group) |
| A5 | 24 V interrupted (shown only above 3 dips in 24 h) | warning | Everything | AUTO (≤ 3 in 24 h) |
| A6 | 24 V low · new calls held (next step `Check the C wire.`) | warning | Running calls | AUTO |
| A7 | Power backup needs service | info | Everything; risk line (§3.6) | AUTO |
| A8 | Update rolled back | info | Everything | OK |
| A9 | Clock not set · schedule paused | info | All but the night setting | AUTO |
| A10 | Cooling held · condensation backstop | warning | Heat, Off | AUTO |
| A11 | Cooling held · humidity reading too old | warning | Heat, Off | AUTO |
| A12 | Restarted 3 times in 30 min (Details names the reason, incl. `safety watchdog`) | warning | Per state; safe mode if it continues | AUTO |
| A13 | Room is cold: <T> | **alarm** | Shows the real heat call | AUTO |
| A14 | Heat call not warming the room / Cooling call not cooling the room | warning | The call continues | AUTO |
| A15 | Frost setpoint raised to 5°C | info | Everything | Confirm |
| A16 | Equipment check not done | info | Everything | When it passes; OK hides 30 days |
| A17 | PINs reset with the reset button | warning | Everything | OK |
| A18 | Repeated wrong PIN entries | warning | Everything | Next correct entry |
| A19 | Push notifications failing | info | Everything | AUTO |
| A20 | Heat wire powered from outside | info / warning (§4.14.2) | Heat from the outside feed, fan; cooling held | AUTO |
| A21 | Low-limit not confirmed | warning | Everything | When confirmed |
| E1 / E2 / E3 `stuck_on` | Heat / Cooling / Fan output stuck on | alarm | Per §4.14.1 | Installer |
| E1 / E2 / E3 `unresolved` | Heat / Cooling / Fan output may be stuck on | alarm | As `stuck_on` (§4.14.1); line 2 by `cause` (`backfeed`, `ambiguous`) | Installer |
| E1 / E2 / E3 `not_responding` | Heat / Cooling / Fan output not responding | alarm | Other channels (cooling held if the fan output fails). Line 2 by `cause`: `no_output` `The <heat> call isn't reaching <W1>, so <heat> calls are stopped.`; `half_output` `The <heat> switch only half works, so <heat> calls are stopped. The equipment's relay may chatter.`; `ambiguous` `The thermostat can't read <W1> clearly, so it stopped the <heat> call.` | Reset; installer on the 3rd in 7 days |
| E1 / E2 / E3 `open` | Heat / Cooling / Fan wire not connected | alarm | Other channels | Reset; installer on the 3rd in 7 days |
| E2 / E3 `ext_energised` | Cooling / Fan wire on from outside | alarm | Per §4.14.2 | Installer |
| E3 `unrequested` | Fan on without a request | alarm | Everything; the running call continues | AUTO (refined or cleared) |
| E4 `F_WDT_SELFTEST`, `F_ARM_STUCK` | Safety watchdog check failed | alarm | Nothing: `Thermostat calls stopped` | Installer |
| E4 `F_WDT_LATCH` | Reset-cause record unreliable | warning | Everything (restart reasons may be wrong) | OK |
| E5 | Output check fault · state unknown | alarm | Nothing: `? Output state unknown` | Reset; installer on the 3rd in 7 days |
| E5 `sense_ref` | Wiring sense fault | alarm | Nothing: `Thermostat calls stopped`; every terminal `? state unknown`. Line 2 `The thermostat can't trust its wire readings, so it stopped every heating and cooling call.` Next step `Service needed. Contact the installer and quote E5.` | Per the E5 row |
| E6 | Power-loss detector fault | alarm | Nothing | Installer |
| E7 `stuck_open` | Master switch not closing | alarm | Nothing | Installer |
| E7 `stuck_closed` | Master switch can't open | alarm | Everything, but a stuck output couldn't be cut | Installer |
| E8 | Installer settings invalid | alarm | Nothing: safe mode | Installer |
| E9 | Safe mode | alarm | Nothing except a stuck heat call continuing (§4.14.1): `Thermostat stopped · safe mode` | Installer |
| E11 | Output stuck on · which one unknown | alarm | Nothing from this thermostat, heat included (§4.14.1) | Installer, after a passing probe |
| E10 | Setup or wiring problem, by kind: `No 24 V between R and C`, `<T> wire not seen`, `Wire on <T> not set up`, `24 V on <T> while not calling`, `Wiring changed · setup needs finishing`, `Equipment check failed`, `unexpected_live`: `Unexpected voltage at start-up` (line 2 `Unexpected voltage on wires at start-up. Check wiring with a meter. Nothing will run until it's fixed.`; a single heat wire adds `(possibly the low-limit)`) | alarm | Nothing (`wiring_changed`: the affected channel; W1 or Y1: all) | Installer |

Bench only, no alert: `Bench power` chip (`dc_injected`) and `◌ <Ch> call
sent · can't confirm` (`out = bench`).

E7 `stuck_closed` line 2: `The master switch didn't open in its daily
check. Everything works, but if an output stuck on, the thermostat couldn't
cut it.` E4 line 2: `The safety watchdog didn't restart the thermostat in
its start-up check, so it won't switch any output.` E4 `F_WDT_LATCH` line
2: `The record of why the thermostat last restarted can't be trusted.
Heating and cooling are not affected.` Next step: `Tell the installer at
the next visit.`

Re-arm words come from the spec's per-code table (control-spec §5.3): `OK`
(ACK), `Reset` (ACK on a fault), `Installer` (INSTALLER), `AUTO` (clears
by itself).

### 4.15 Slow systems (radiant, Sun Peaks)

- `● Calling for heat` with `Slow system · hours to warm`. Detail: `Radiant
  heat warms the room over several hours. A higher setting won't make it
  faster.` No time-to-target.
- A jump of more than 2 °C above the room shows the note once, no confirm.
- Heat off: `Heat demand off. Radiant floors keep giving off heat for a
  while.`
- **Heat call not warming the room** (A14) after 6 h (radiant) / 45 min
  (forced air): `Check the zone controller and heat source.`
- **Cooling call not cooling the room** (A14): less than 0.2 °C fall in 45
  min (direct) / 6 h (demand); installer-adjustable 30 min–12 h. `The
  cooling equipment may not be responding, or the Y1 wire may not be
  connected.`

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

**Room is cold (A13, alarm).** Raised after 5 min below the cold-alert limit
(default 7 °C / 45 °F) or while frost protection calls; evaluated in every
mode, never suppressed by setup or a fault.

```
┌────────────────────────────────────────┐
│ ⚠ Room is cold: 4.5°C              A13 │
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
Frost protection is calling…`, `Heat call continues through the master
switch (heat output stuck on).`, `Not calling for heat: <safe mode / output
fault / no valid temperature / setup not finished / frost protection off /
24 V too low / cooling wire on from outside>`, or `Heat output state
unknown.` (never `not calling`). With A20 active, line 3: `Heat wire
powered from outside the thermostat (possibly the low-limit).`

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

**Entities:** a `power` diagnostic (`ok` / `low` / `lost`, plus `bench`)
with `lost_at` (§8.6). `lost` is set **only by the thermostat's
own last-gasp message**; HA never infers it from silence and never shows
"dark". A reconnect sets `ok`. Also: `binary_sensor` **Heat wire powered from
outside** (`binary_sensor.<name>_w1_external`, A20; attribute `possible_cause: low_limit`), low-limit confirmation and history, wiring-check results,
`last_reset` and `last_dip` (diagnostic). No frost-backstop entities.

| HA sees | Thermostat card in HA | Notification |
|---|---|---|
| Last-gasp attempt received, then silence | `Power lost at 14:02 (reported by the thermostat) · state unknown since`; terminals `power interrupted`, never off | Immediately: `⚠ Power was lost (A4) · Hall thermostat` — `The thermostat reported losing 24 V at 14:02 and stopped its own calls. Until power returns it can't call for heat or send alerts. If the 24 V transformer is off, the heating can't run either.` |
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
installer PIN forced, warning A17 `PINs reset with the reset button` raised.

**Every power-up and every planned restart (update, Settings) starts dark
for about 2–3 s** (the boot watchdog self-test deliberately resets the
controller once, about 2 s), then shows `Starting
up`, then Home with the start-up wait (§4.11; on Mercer Island heat may
read `◔ Starting up · heat resumes shortly` for up to 5 min). A user switching the breaker
back on sees a short dark gap; that is normal and Details on the power
screen shows `Last restart: power on`.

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
    During a power interruption nothing is off or calling: `Power
    interrupted`.
35. **Offline is unknown, not off.** `Power lost` only from the thermostat's
    own last message, with its time.
36. **Never advise switching off heat in a way that defeats freeze
    protection.** A W1 problem's next step accounts for the low-limit and a
    cold house.
37. **A stale screen is a lie.** Call words come only from a control snapshot
    less than 5 s old; otherwise `Thermostat not responding`, and a hung
    controller is reset with the panel dark.
38. **Want, measured and source stay separate.** What the thermostat wants,
    what it measures at the terminal and what it infers about the source
    are never merged into one word. An inferred cause is said as
    `possibly`, never as known.
39. **Presence never drives the screen.** The PRESENCE output (through
    walls, still people, pets) goes to HA only. Only the WAKE output lights
    the screen: something approaching or stopping in front within the wake
    distance. One glance per approach, and touch is never rate limited.
    While presence is `unknown`, the screen wakes by touch only and never
    claims `Working`, `Home` or `Away`.
40. **The radar window is blank.** No logo, mark, label, icon, texture or
    hole in the Ø18 zone round the radar. There is no front logo, and
    regulatory marks go on the back and the e-label.

---

## 7. Open questions for Stefan

Not yet answered; **each default is used until he does** (lead's defaults).

| # | Question | Default |
|---|---|---|
| 1 | Auto (heat/cool) mode in v1? | Not offered |
| 2 | Fan-only: until stopped or a timer? Fan with every heat/cool call? | Until stopped, `1 h`/`4 h` offered once the spec has a fan-only end time (§8.12 N1); `fan` = Auto |
| 3 | Mounting: Nest location, size of marks, height, nearby heat sources? | Same location; face 85–100 mm; height as found |
| 4 | Schedule: none (HA) or minimal night setback? | Night setback available, off |
| 5 | Updates: automatic or tap? | Tap to install; download automatic |
| 6 | Wake: walking past, or hand/touch only? | Far-field by day, none at night |
| 7 | Wi-Fi setup from a phone, keyboard fallback? | Phone first |
| 8 | Gloves at Sun Peaks? | Thin gloves; not ski gloves |
| 9 | Guests: setpoint limits, reset after a stay, languages? (Q-HA2: guest locks from HA) | Installer limits; no reset; English (guest rights decided: mode and setpoint only) |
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
| 22 | **New:** low-limit set point at each site (shown as installer-typed info; must be below the frost setting)? | About 4 °C (39 °F) at the Mercer Island furnace / Sun Peaks zone controller, as fitted |
| 23 | **New (Q-E5):** where does each low-limit sense? | In the zone it protects, at its coldest spot, on its own cable to the furnace or zone controller. W1 powered from outside in a warm room escalates A20 to a warning |

(Decided: Q16 device cold-alert limit 7 °C / 45 °F, 5–15 °C; guests change
mode and setpoint only.)

---

## 8. Mapping onto the control spec (v13.4)

### 8.1 Rules

- Every spec value has exactly one rendering, or `—` (nothing shown) by
  design. A spec value without a word, or a word without a value, is a
  finding (§8.12).
- Three layers per terminal, never merged (spec §2.3): intent (`call`,
  raw request `drv`), voltage evidence (`out`) and inferred source (`src`).
  Status words come from intent plus the spec's predicates
  (`on_confirmed`, `off_confirmed`); `src` adds its own line; `drv` alone
  is a diagnostic.
- `no_ac`, `ambiguous`, `unknown` and offline never read as off or calling;
  during `no_ac` the words are `Power interrupted`.
- UX never uses `All outputs off`, even where the spec allows it.
- `off_confirmed` includes `open` in the spec's interlock; UX never shows
  an `open` terminal as off or verified off. It is a wiring alarm (`not
  connected`) and appears on the `Not confirmed off` line.
- A call word ("Calling for …", "Waiting", "Ending") is shown only from a
  snapshot whose control-tick stamp is < 5 s old; otherwise `Thermostat not
  responding` with the setpoint controls hidden (spec §1.3).

### 8.2 Top-level signals (spec §2.1)

| Signal | Value | Rendering |
|---|---|---|
| `profile` | `direct` / `demand` | Content per §0.1; Settings › Wiring shows `Direct equipment` / `Demand signal to a zone controller` |
| `delivery` | `forced_air` / `radiant` | `radiant` adds the slow-system line (§4.15); `forced_air` — |
| `power_source` | `c_direct` | Settings › Power `Powered by C wire` |
| | `dc_injected` | `Bench power` chip on Home |
| `terminals` | set ⊆ {W1, Y1, G} | Modes and controls shown per §4.3–4.4; no G: no fan anywhere |
| `master` | `closed` | — |
| | `check{stuck_check}`, `check{recheck}`, `check{daily_test}` | Intent-only band (`◌ Checking outputs`, §4.0), Diagnostics `checking` |
| | `open{fault}` | Carried by the E1/E2 card (`The master switch is open.`) |
| | `open{ac_loss}` | — (screen dark, §3.6); HA terminals `power interrupted` |
| | `open{arm}` | `Starting up` (boot hold and self-test) |
| | `admitting` | Heat wanted: band by `R_ADMISSION.cause` (§4.11); nothing wanted: — |
| | `probing`, `proving` | ≈ 0.25 s each: intent-only band, Diagnostics `checking` |
| | `closed{heat_on_master}` | Call band per §8.3; card §4.14.1 |
| `sense` | `qualified` | — |
| | `unqualified{reason}` | Terminals `out = unknown`: `? <Heat> output state unknown` (§8.5); Details gives the reason |
| `mode` | `off` / `heat` / `cool` / `fan` | Mode chip `OFF` / `HEAT` / `COOL` / `FAN`; `fan` (fan-only) only with G |
| `fan` | `auto` | Settings › Fan `Fan with heating and cooling: Auto`; only with G |
| | `on` | `… : On`; while a heat or cool call runs the band adds `· fan on` once G is confirmed |
| `control` | `normal` | — |
| | `safe_mode` | `Thermostat stopped · safe mode` (E9) |
| | `commissioning` | `⚙ Setup in progress · thermostat calls stopped` |
| `power`, `holdup`, `last_reset` | | §8.6 |
| `time` | `unknown` | Clock icon; relative times only; `Night setting paused · clock not set`; A9 after 10 min |
| | `synced` | — |
| `frost`, `low_limit` | | §8.8 |
| `w1_external` | `none` | — |
| | `energised` (= `src[W1] = external`) | A20 `Heat wire powered from outside` (§4.14.2); the low-limit is the expected cause only |
| `wiring_check` | | §8.9 |
| `commissioning_check_due` | `true` | A16 if skipped; Settings › Wiring `Equipment check due` |
| | `false` | — |
| `ntfy` | `off` | Settings row `Send alerts by ntfy [ Off ]` |
| | `ok` | `Last sent: 14:05 · accepted by server` |
| | `failing{reason}` | `Last error: <time> · <reason>`; A19 per its rule |
| `pin_lockout` | locked | Lockout screen (§4.7) |
| | not locked | — |
| `call`, `hold`, `out`, `src` | | §8.3–8.5 |
| `drv` | `0` / `1` | Settings › Diagnostics and HA diagnostic only: `drive on` / `drive off` |
| `source.state` | `fresh` | `Hall · now` (source · age) |
| | `stale` | Amber age with ⚠ (`Bedroom · 32 min ⚠`) |
| | `fallback` | `Using Hall — Bedroom not heard since 13:30` |
| | `none` | Value `—`; A1 card |
| `ota` | | §8.7 |
| `alerts[]` | | §8.10 |
| `ha_link` | | §8.11 |
| `last_change` | `origin` `local` | `Set to 20° at 14:05` (with role when admin or installer) |
| | `ha` | `Set to 20° by Home Assistant at 14:05` |
| | `frost` | `Set by frost protection` |
| | `schedule` | `Set by schedule` |
| | `installer` | `Changed by the installer at 14:05` |

### 8.3 Call state (`call[ch]`, spec §2.2)

| `call` | Condition | Call band |
|---|---|---|
| `NOT_CALLING` | | `○ Not calling` (`· at 20°` when at setpoint) |
| `WAITING` | timer reason | `◔ Waiting · <heat/cooling/fan> call in about N min` + reason (§8.4) |
| `HELD` | condition reason | `⏸ <Heating/Cooling/Fan> held · <reason>` (§8.4), no time |
| `CALLING` | `on_confirmed` (`drv` = 1, `out = live`, `src = thermostat`) | `● Calling for heat / cooling / fan` |
| | `out = bench` | `◌ <Heat> call sent · can't confirm` (bench) |
| | `out` ∈ {`unknown`, `ambiguous`}, `src = checking` or sense unqualified | `◌ <Heat> call sent` (intent only; §4.0) |
| | `out = no_ac` | — (screen dark); HA `power interrupted` |
| | other | Per §8.5 |
| `ENDING` | `on_confirmed` | `◔ Ending · heat call ends in about N min` |
| | other | Per §8.5 |
| `FAULTED` | | `<Heating/Cooling/Fan> unavailable · <fault title>` |

**With `master = closed{heat_on_master}`** (spec §2.3.2 state map:
`drv[W1]` = 0; `out[W1]` powered (`full`) while the master is closed and
`off`/`open` while open; `src[W1]` = `stuck_on`), the W1 words key on
`call[W1]` and `master`:

| `call[W1]` | `master` | Call band |
|---|---|---|
| `CALLING` | `closed{heat_on_master}` | `⚠ Heat call continues · output stuck on` |
| `ENDING` | `closed{heat_on_master}` | `⚠ Heat call continues · ends in about N min (output stuck on)` |
| `WAITING (R_MIN_OFF)` | `open{fault}` | `◔ Waiting · heat call in about N min (furnace rest) · output stuck on` |
| `NOT_CALLING` | `open{fault}` | `⚠ Thermostat calls stopped · heat output stuck on` |

`src[W1] = stuck_on` never enables `Calling for heat` by itself. A veto
(§4.14.1) opens the master at once: `NOT_CALLING` row, Details names the
veto.

### 8.4 Hold reasons (`hold.reason`, spec §2.2, §3.5)

| Reason | Kind | Words (after `Waiting · … call in about N min` or `… held ·`) |
|---|---|---|
| `R_BOOT` | timer | `· after restart` |
| `R_ADMISSION` | timer (`remaining_s`) | Replaces the `Waiting` form; band by `cause` (§4.11 table: `boot` `◔ Starting up · heat resumes shortly`, `ac_return` `◔ Power back · heat resumes shortly`, `check`/`release` `◔ Heat resumes shortly · compressor rest`) (no countdown in the band); Details `Heat resumes in about N min` (§4.11) |
| `R_MIN_OFF` | timer | `(compressor rest)` (Y1 direct), `(furnace rest)` (W1 direct), `(rest time)` (demand); with `cause`, a suffix inside the brackets: `call_end` none; `boot` `· after restart`; `power_dip` `· after power dip`; `protective_stop` `· after a protective stop`; `fault` `· after an output problem` (also the end of an outside feed, or trust regained). No `cause`: no suffix |
| `R_CHANGEOVER` | timer | `(changeover from heating / cooling)` |
| `R_CYCLES` | timer | `(start limit)`; Details `Too many compressor starts this hour.` |
| `R_NOT_READY` | condition | `starting up` |
| `R_FAULT` | condition | Shown as `FAULTED` (§8.3) or the all-scope fault line |
| `R_NO_AC` | condition | `24 V low` |
| `R_OTHER_ON` | condition | `heat wire still on` / `cooling wire still on` |
| `R_CHECKING` | condition | `◌ Checking outputs` (intent only); never `Calling` |
| `R_W1_EXTERNAL` | condition | `heat wire powered from outside` |
| `R_Y1_EXTERNAL` | condition | `cooling wire on from outside` |
| `R_NO_TEMP` | condition | `no temperature reading` |
| `R_DP_RISK` | condition | `condensation backstop` |
| `R_DP_INPUT` | condition | `humidity reading too old` |
| `R_FROST` | condition | `frost protection` (cooling) |
| `R_FAN_FAULT` | condition | `fan output fault` (G faulted and not live) |
| `R_FAN_FIRST` | sequence (≤ 2 s, until `TS_G` powered 1 s) | `◌ Fan call sent · cooling next` |

A timer and a condition together: `HELD` with the condition; Details adds
the timer.

### 8.5 Terminal state (`out[ch]` and `src[ch]`, spec §2.3)

**`out`, voltage evidence** (what is measured; Diagnostics uses the
installer word in brackets):

| `out` | Rendering |
|---|---|
| `full` | No word by itself; the word comes from `call` and `src` (`powered`) |
| `half_pos` / `half_neg` | Counts as powered; no word by itself; requested → E1–E3 `not_responding` cause `half_output` (`powered · half-wave`) |
| `off` | — (`connected`); with `drv` = 1 see `src = not_responding` |
| `open` | Configured, master closed: E1/E2/E3 `open` `<Heat> wire not connected` (wiring alarm). Not configured: — (`not connected`). Never `off` or verified off: Diagnostics `not connected · no voltage check`; listed on `Not confirmed off` (§4.0), even though control-spec's interlock treats it as unpowered |
| `ambiguous` | Intent only (§4.0); never off or calling (`unknown`). Requested → E1–E3 `not_responding` cause `ambiguous`; unrequested W1/Y1 for `T_AMB` (2.0 s, ≤ 2.3 s) → the stuck-on check (path B); every terminal with `F_SENSE_REF` → E5 `sense_ref` |
| `no_ac` | Screen dark; HA and Diagnostics `power interrupted`; never off, confirmed off or calling |
| `unknown` | Blanking after a command (power's `NO_AC` for that reason; **not** `Power interrupted`), checking, probing, proving: intent only (§4.0), Diagnostics `checking`. Sense unqualified for longer: `? <Heat> output state unknown` (`unknown`) |
| `not_present` | Hidden |
| `bench` | `◌ … call sent · can't confirm` |

**`src`, inferred source** (what the thermostat concludes; always its own
line, never folded into the call word):

| `src` | Rendering |
|---|---|
| `none` | — |
| `thermostat` | With `drv` = 1 and `out = full` (`on_confirmed`): `Calling for …` / `Ending` |
| `unrequested` | — (≤ 1 s, then the check); G: E3 `Fan on without a request` |
| `checking` | Intent only (§4.0); Diagnostics `checking` |
| `stuck_on` | §4.14.1 |
| `unresolved` | §4.14.1 kind `unresolved` (`… may be stuck on`), cause `backfeed` / `ambiguous` |
| `external` | §4.14.2: W1 A20 `Heat wire powered from outside the thermostat (possibly the low-limit)`; Y1 E2; G E3 |
| `not_responding` | E1/E2/E3 `not_responding` |
| `unknown` | No source line; the word comes from `out` |

`Not confirmed off: …` names every configured terminal whose `out` isn't
`off` with sense qualified (so `open` is listed, as `not connected`)
whenever calls are stopped. During `no_ac` the line is
`Power interrupted` instead; no terminal is listed either way.

**Settings › Diagnostics › Outputs** (and the matching HA diagnostic
attributes) show the three layers in separate columns, never one word:

```
Terminal  Wants     Measured        Source
W1        off       powered         outside · possibly the low-limit
Y1        off       connected       —
G         on        powered         this thermostat
```

During `no_ac` every `Measured` cell reads `power interrupted` and
`Source` reads `—`.

### 8.6 Power, hold-up and resets (spec §1.3, §2.4)

| Signal | Value | Screen | HA |
|---|---|---|---|
| `power` | `dc_injected` | `Bench power` chip | `bench` |
| | `ok` | — | `ok` |
| | `low` | `⏸ … held · 24 V low` + A6 | `low` |
| | `lost` | Backlight off, no frame | — (never published; ≤ 1 s, shows afterwards as `last_dip`); terminals `no_ac`, nothing claimed off |
| | `shutdown` | Dark | `lost` with `lost_at` if the last-gasp attempt got through (A4); terminals `power interrupted` |
| `last_dip` | `{at, duration_s}` | A5 Details; Settings › Power `Last dip 0.4 s at 14:02` | diagnostic |
| `dips_24h` | n | A5 shown when > 3; Settings › Power `· N in 24 h` | diagnostic |
| `outage` (A4) | `exact` | `Off for 40 s` | same |
| | `bounded` | `Off for up to 12 min` | same |
| | `unknown` | `Off for an unknown time` | same |
| | `combined` | Grouped card (§3.6) | grouped |
| `holdup` | `charging` | Diagnostics `Power backup: charging` | diagnostic |
| | `ready` | `Power backup: ready` | diagnostic |
| | `degraded` | `Power backup: capacity low` + A7 | diagnostic + A7 |
| | `hot` | `Power backup: too hot · charging paused` + A7 | diagnostic + A7 |
| | `fault` | `Power backup: disconnected` + A7 | diagnostic + A7 |
| `last_reset` | `power_on` | Diagnostics `Last restart: power on` | diagnostic |
| | `ac_loss` | `after power loss` + A4 | diagnostic |
| | `watchdog_test` | — (every power-up; `power on` shown) | diagnostic |
| | `safety_watchdog` | `safety watchdog`; A12 when repeated | diagnostic |
| | `panic` | `software error`; counts toward A12 | diagnostic |
| | `task_wdt` | `screen stopped responding`; counts toward A12 | diagnostic |
| | `brownout` | `24 V dip (brown-out)` | diagnostic |
| | `ota` | `update` (≈ 2 s longer: a deliberate watchdog reset follows) | diagnostic |
| | `user` | `restarted from Settings` | diagnostic |
| | `wdo_follow = true` | Details adds `· followed by the watchdog check` to the reason above; not counted as a safety watchdog | diagnostic |
| | log `wdt_latch_at_por` | Diagnostics log only | diagnostic |
| | `unexplained` | `unexplained restart`; counts toward A12 | diagnostic |

HA never shows "dark"; with no session it shows unknown/offline, never
`lost`. A `WDT_RST` latch that won't clear or set is E4 `F_WDT_LATCH`
(§4.14.3); a latch read at a cold start stays `power on`.

### 8.7 Update (`ota`, spec §2.5)

| `ota` | Rendering |
|---|---|
| `idle` | — |
| `downloading(pct)` | Settings › Update `Downloading 42 %`; status icon |
| `ready_wait_idle` | `Update ready · installs when nothing is waiting`; Details names what it waits for, including `the heat wire is powered from outside` (`w1_external`) |
| `restarting` | `Installing update — back in about 1 min…` (§4.13) |
| `verifying` | `New version 1.3.0 running · checking (about 10 min)` |
| `rolled_back(ver)` | A8 `Update rolled back · restored 1.2.3` |

### 8.8 Frost and the low-limit (spec §2.6, §2.7, §3.6)

| Signal | Value | Rendering |
|---|---|---|
| `frost` | `disabled` | Off line `Off · frost protection off` + amber low-limit line (§4.1) |
| | `armed` | `Off · frost protection 5°C` |
| | `active` | `● Off · calling for heat (frost protection)` (or `⏸ Cooling held · frost protection`); A13 |
| `frost.setpoint` | °C | Shown in the site unit, 5–12 °C / 41–53 °F; refusals per §4.7.4 |
| `low_limit.state` | `confirmed` | Settings › Frost `Low-limit at the furnace: confirmed fitted and tested <date> · set to 5°C (as typed)` |
| | `not_confirmed` | A21 |
| low-limit record | per event | Settings › Frost › `Low-limit history`: `3 Dec 02:10–04:40 · room 4.8 → 6.1°C (lowest 4.6°C)` |
| `rejected_low_limit_above_frost` | | `The low-limit must be set below the frost setting (5°C).` |
| `a13_limit_c` | | Alert threshold in §4.7.4 |

### 8.9 Wiring check (spec §2.7)

| Item | Result | Row (§4.7.1) | Finishing |
|---|---|---|---|
| R–C | `present{v}` | `✓ 24 V present (26.1 V)` | — |
| | `low{v}` | `! 24 V low (17.9 V) · check the C wire` | May finish |
| | `absent` | `✗ No 24 V between R and C` (E10 `absent`) | Blocks |
| | `unexpected_live` | `✗ Unexpected voltage at start-up` (E10 `unexpected_live`); scope `single_first` on W1 adds `(possibly the low-limit)` | Blocks |
| per terminal | `wire_seen` | `✓ wire seen` | — |
| | `no_wire_seen` | `✗ no wire seen` + fix text | Blocks |
| | `wire_seen_not_set_up` | `! wire seen, not set up` | Blocks |
| | `energised_idle` | `⚠ 24 V on <T> while not calling` → stuck on (§4.14.1) or from outside (§4.14.2) | Blocks; W1 from outside may finish with `Heat wire powered from outside now (possibly the low-limit)` recorded |
| | `not_present` | `– not set up · no wire` | — |

### 8.10 Alerts (spec §5.3)

Every code and kind in spec §5.3 has exactly one title in §4.14.3; the
severity column there is the spec's. No other alert titles exist.

| Field | Rendering |
|---|---|
| `class` | Next step by re-arm, from the spec's per-code table (§4.14.3) |
| `severity` | Look, wake and ntfy priority (§4.14, §4.8.1) |
| `kind` | Title variant (E1–E4, E7, E10, A7, A14) |
| `acked` | Card collapses to a Home banner |
| `cleared_at` | `Resolved 16:40` for the next wake, then History |
| `fields` | Line 2 and Details (stuck-on fields, A4 outage, A5 dips, A20 `room_c`) |

### 8.11 Report, push and the HA link (spec §7.3, §7.6)

| Signal | Value | Rendering |
|---|---|---|
| `report` | `not_sent` | `Not reported` |
| | `sent` | `Sent · not confirmed by Home Assistant` |
| | `ha_acknowledged` | `Reported to Home Assistant at 14:05` |
| `push` | `off` | No line |
| | `not_sent` | `ntfy push waiting` |
| | `failed` | `ntfy push failed · will retry` |
| | `accepted` | `Pushed by ntfy at 14:05` |
| `ha_link` (primary) | `connected` | — |
| | `lost` > 90 s | Crossed-network icon (§4.9) |
| | `never` | No icon |

### 8.12 Findings (closed)

All twelve v10.1 findings are closed: F2–F4, F7–F9, F11 and F12 by
control-spec v12.4 (issue #1 comment 7605601727), and F1, F5, F6 and F10 by
the lead (comment 7605563575). This document now follows each answer.

| # | Topic | Closed by | Where applied |
|---|---|---|---|
| F1 | G stuck-on wording | Lead: `the fan may keep running` accepted | §4.14.1 |
| F2 | `heat_on_master` state map | Spec §2.3.1 | §8.3 table, §4.14.1 |
| F3 | `last_reset` list | Spec §2.1 = §1.3 | §8.6 |
| F4 | `R_CHECKING` | Spec §2.2 | §8.4 |
| F5 | Roles for display and source | Lead: display and brightness user; source admin | §4.7, §3.5 |
| F6 | `set_fan` scope | Lead: fan-only is a mode (anyone); `fan` auto/on admin | §4.4, §8.2 |
| F7 | Faulted G and cooling | Spec §3.5: cooling starts on a live G; dead G holds | §4.4, §4.14, §8.4 |
| F8 | HA `power` | Spec §7.4: ok/low/lost/bench | §8.6, §4.18 |
| F9 | Re-arm per code | Spec §5.3 table | §4.14.3 |
| F10 | A5 on a single dip | Lead: logged always, shown above 3 in 24 h | §3.6, §4.14.3 |
| F11 | `R_MIN_OFF` cause | Spec §2.2 | §8.4 |
| F12 | A20 title | Spec §5.3 | §4.14.2 |

**Two spec-text notes for the Gate 1 review** (not blocking; UX shows the
behaviour described here until they are settled):

- **N1 Fan-only timer.** §7 Q2's default offers `1 h`/`4 h` for fan-only,
  but the spec has no fan-only end time, and the UI derives nothing (rule
  26). Until the spec adds one (or Stefan drops the timer), v1 shows
  `Until stopped` only.
- **N2 Fan with heat.** Control-spec §3.2 still says G runs with heat "only
  if the installer sets fan with heat", while §2.1 and §2.7 make `fan`
  (auto/on) an admin setting. UX shows only the admin `fan` setting and no
  separate installer option.

**v10.3 spec-text notes:** N3 (A20 title, entity
`binary_sensor.<name>_w1_external`) and N4 (`R_ADMISSION` with
`remaining_s`) are closed by control-spec v13.1.

**v10.4 note N5** (`rc_swapped` certainty) is closed by the lead's ruling
(v10.5): live terminals at start-up never prove an R/C reversal, so the UI
needs only `swap = single` with the terminal (to add `(possibly the
low-limit)` on W1) and shows one message otherwise.

**v10.5 spec-text notes** (for firmware):

**v10.6:** N6 and N7 are closed by control-spec v13.3 (`F_UNEXPECTED_LIVE`;
`lost` = `Power interrupted`, W1/G riding through). New note:

- **N8 `R_ADMISSION` cause.** The gate now applies to every close, not only
  start-up. A `cause` field (`boot`, `ac_return`, `check`, `release`) on
  `R_ADMISSION` would let screen, HA and ntfy share one word. **Closed in
  v10.7:** control-spec v13.4.1 adds it; §4.11 keys on it.

Closed v10.5 notes, for reference:

- **N6** rename `F_RC_SWAPPED` / E10 `rc_swapped` (e.g. `F_UNEXPECTED_LIVE`
  / `unexpected_live`) and drop the `certain` text `R and C appear
  swapped`; the R–C wiring-check result `swapped` likewise.
- **N7** control-spec §3.4 precedence item 2 says `power` ∈ {`lost`,
  `shutdown`} → all off; `lost` rides W1/G through (§2.4). UX follows §2.4.

---

## 9. UX acceptance criteria (prototype; proposals)

These need a physical prototype and a person. None is met yet.

| Area | Criterion |
|---|---|
| Wake | Touch on dark → first frame ≤ 0.5 s; approach → visible ≤ 1 s. 0 setting changes from touches on a dark screen in a 50-touch test. |
| Boot | Power-up: dark through the ≈ 2 s watchdog self-test, then `Starting up` drawn from current state; never a cached screen. Mercer Island with heat wanted: `◔ Starting up · heat resumes shortly` until the heat call (≤ 5 min), no error look; 5 people asked say nothing is wrong |
| Touch | ≥ 95 % first-try hits on 9 mm and ≥ 98 % on 12 mm targets, bare hand, incl. corners; gloves reported separately |
| Legibility | Glance value read at 2 m by 5 adults, day and night, ±45°; at ≥ 2000 lux on the face, call word and alert title read at 1.5 m |
| Contrast | Primary ≥ 7 : 1, secondary ≥ 4.5 : 1 |
| Night | The night cap doesn't visibly light the hallway |
| Frozen screen | Control task halted on the bench: `Thermostat not responding` within 5 s; MCU halted: watchdog reset, panel dark until a fresh frame; no lit "Calling" left |
| Stuck on | Bench switch shorted (simulated) per channel: the §4.14.1 card within about 1 s (up to about 3 s through an unclear reading, path B); W1 with heat wanted shows `Heat call continues`; Y1 stops every call; G leaves heat and cooling working, and cooling starts on the stuck fan |
| Outside power | W1 energised from a bench "low-limit" switch: A20 info line, cooling held, no fault card while the room is cold; warning above 10 °C after 10 min. Y1 energised: E2, heat held, fan works. G energised during a heat call: E3 `Fan on without a request`, the call continues, the card is refined after it |
| Power lost | 24 V removed for 0.5 s during a cooling call: cooling stops, heat and fan continue, rest countdown `· after power dip`, no A5 card; a 4th dip in 24 h shows A5. Removed for > 1 s: every output off (scope trace), backlight off, the device log shows one last-gasp HA attempt was made when the cell allowed it (pass/fail), and separately the HA test instance records whether it arrived (`Power lost at …`; characterise only, not a pass criterion; A4 must arrive after power returns); return before the cell runs out: one restart (≈ 2 s dark), `off for N s`; return after: `Off for up to N min` after sync |
| Wiring check | Each §8.9 row produced on a bench load (missing G, extra wire, R–C absent, W1 live from outside); finishing blocked where stated |
| Low-limit | `Not yet` raises A21 on Home; `Fitted and tested` clears it and Settings › Frost shows the date; a low-limit setting at or above the frost setting is refused |
| Equipment check | An installer completes it from the screens alone; a swapped W1/Y1 caught at step 2; a protective stop turns the output off at once |
| PIN lockout / reset | 5 wrong → 30 s, doubling, survives a power cycle; reset button within 120 s, 10 s hold, clears PINs only |
| Frost floor | `−` greyed at 5 °C / 41 °F; HA below the floor refused |
| HA offline | Session cut: entities unavailable in 90 s, `state unknown`; no `no power` without a last gasp |
| ntfy | `Send test` works on a test server; bad token → `not authorised`; topic never visible after save |
| Tasks | A family member and a first-time guest, unaided: read the temperature, change the setpoint, toggle the fan (Mercer Island), explain "Waiting", find an alert's next step; a guest finds the settings locked and knows who to ask |
| Wording | 5 people shown the A20, E2 and stuck-on cards explain in their own words what the thermostat did and what (if anything) they should do; nobody turns off a furnace in a cold house; for A20 they say "something else, maybe the low-limit", not "the low-limit is on" |
| Face temperature | Front not noticeably warm; numeric limit with hw-electronics/mechanical |

---

## Handoffs

- **hw-electronics:** panel 480×480 3.5–4", ≥ 300 cd/m² (400 preferred);
  cover ≤ 2 % reflectance; ambient light sensor; sensor self-heating at three
  brightness levels (TH2). Power v7 answers the frozen screen (watchdog reset,
  `BL_PWM`/`PANEL_RST` pull-downs), the caps (none) and the master (always
  fitted); v7.1 adds `WDT_RST` and matches Q-E8 and FM3. Open at Gate 2 only:
  the `WDT_RST` value after a cold start (HD-3).
- **hw-mechanical:** square face about 85–100 mm *est.* covering the Nest
  marks; matte cover; recessed reset button reachable only off the wall;
  sensor vent low and away from heat; ≥ 3 mm target clearance from the corner
  radius. No jumper.
- **hw-firmware:** nothing open from UX; §8.12 N1 and N2 are spec-text notes
  for the Gate 1 review.
- **hw-lead:** Stefan's §7 questions (defaults in use; Q21–Q23 open, Q2
  tied to N1); low-limit confirmation as part of the install hold.
