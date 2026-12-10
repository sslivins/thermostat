# UX and industrial-design direction (draft v6)

Status: **proposal by hw-ux, Gate 1 round 6 (issue #1: control-spec v7
U15–U19, the lead rulings on UX v5 §8.9).** Design
direction only: nothing
here has been built, rendered on a panel or tried by a person. Numbers marked
*est.* are estimates for hw-electronics/hw-mechanical to replace with
datasheet calculations and then bench measurements. Panel families are
examples; **availability, pricing and exact specifications are unverified**.

Inputs read, all on `docs/gate1` at `1534b88`:
- `control-spec.md` v7: §2 shared state map (incl. §2.4 `ac_gap`, §2.5 OTA idle and its `R_ADAPTER_CHECK` exception, §2.7 commissioning, leaving the step and the void split, §2.8 adapter line, A75 re-test admission and the fan re-drive, §2.9 A21 outage), §3.5 prerequisites (`R_RECHECK`), §4 dew point, §5.3–5.5 alerts and daily tests and §10 (U15–U19).
- Delta review #2 (issue #1 comment 7597551047), findings 20, 21 and 24.
- `power-architecture.md` v4.2 (as cited by control-spec v5: §3 hold-up, §6.4–6.6 adapter and FB1 self-test).
- `requirements.md` and `architecture.md` v3.1.
- hw-lead rulings on issue #1: R3 (`F_PF_HW` re-arm class), the v4 rulings on UX v3 §8.9, F20 (reverses Q-S3: **cooling is held while A75 is active**; fan and heat continue), and the rulings on UX v5 §8.9 items 1–4 (control-spec v7). Lead rulings 2026-12-10 ~11:30 Pacific: with fan-with-heat set, an adapter-side void is treated as W1-side; `T_RETEST_PAUSE` is 1.5 s, provisional.

Changes from v5 (control-spec v7 §10 U15–U19):
- U15: A75 Reset runs the re-test even while cooling is held by A75; in Fan mode the fan pauses for up to 1.5 s (`Retesting the adapter…`); otherwise `Retest pending · waits for <cause>`; a pause overrun shows `Retest couldn't run` (§4.14, §8.4, §8.7). OTA no longer waits for a cooling demand held only by A75 (§4.13, §8.5).
- U16: through the mid-call re-drive the fan line keeps its word (`settling`) and goes straight to `◑ Fan call sent to adapter` (§4.4, §8.4).
- U17: "leaving the step" is navigation or an explicit installer sign-out only; the step screen keeps the PIN session alive (§4.7.1).
- U18: void split. Adapter-side: cooling and fan `⏸ … held · adapter re-check needed` (`R_RECHECK`), heat and frost keep working, E22 `recheck`. W1-side (or any void with fan-with-heat set): setup, all calls off, E22 `recheck_all`, pre-save warning. `Adapter or wiring replaced` asks which (§4.7.1, §4.14, §8.3, §8.7).
- U19: A60 stays raised and reported during setup and any void (§4.7.1, §4.14).
- A75's short reason is now `adapter self-test failed` (was `adapter check failed`), so it can't be confused with the commissioning adapter check or the new re-check.
- §8.9: v5 items 1–4 closed by the rulings; A21 `combined` and `outage_s`/`outage_max_s` stay open (v7 does not change §2.9); two new items.

Changes in v5 (control-spec v6 §10 U8–U14; A75 retest and void parts superseded by v6 above):
- U8/U9: A75 now holds cooling (`⏸ Cooling held · adapter self-test failed`, `R_ADAPTER_CHECK`, no countdown); only the fan call can read `◑ Fan call sent to adapter` (§4.0, §4.4, §4.14, §8.3, §8.4). The v4 cooling form of that word and guideline 30 are withdrawn/reworded.
- U10: commissioning protective stop (immediate, no min-run), per-step evidence (adapter feedback for fan/cooling, read-back for W1), no check during A75/E24 and restart from step 1, record tied to the wiring with a warning before a voiding change, FB0 builds can't finish (§4.7.1).
- U11: short 24 V gaps restart the compressor rest and show it; A72 after more than 3 in 24 h (§3.7, §4.14).
- U12: fan claims are "fan call confirmed", never "fan running"; the adapter fan code is described as signalling, not an interlock (§4.3, §4.4, §3.7).
- U13: OTA waits for "nothing waiting", including held demand, setup and the daily self-test (§4.13, §8.5).
- U14: dew-point copy never presents the backstop as protection (§4.16).
- §8.9 v4 items 2–6 resolved or narrowed; new item on the A75 retest vs held cooling.

Changes in v4 (control-spec v5 §10 U1–U7; U1/U2 cooling parts superseded by v5):
- U1: `… call sent to adapter` (`on_line_only`) also appears at runtime after an adapter self-test failure, with A75; cooling may start on it (§4.0, §4.4, §8.4, §8.8).
- U2: new A75 card (§4.14).
- U3: new E24 kind `selftest` (§4.14).
- U4: A73 thresholds 18.7 / 19.2 VAC (§3.6, §8.1).
- U5: A23 triggers; `hot` means charging stopped (§3.7, §4.12, §4.14).
- U6: the daily self-test's ≤ 0.2 s wait is not shown (§8.3).
- U7: A21 `combined` outage and the HA outage attributes (§3.7, §8.7, §8.8).
- v3 §8.9 items 1–9 closed by control-spec v4 (§8.9). Observation steps follow §2.7 (§4.7.1).

Nest is a usability reference only, not a design to copy.

**Authority:** `control-spec.md` §2 and §5.4 are the single state map and
alert table for firmware, UI and HA. This document defines **words and layout
only**. Where the two disagree, control-spec governs behaviour and this
document is corrected. UX concerns about the spec are listed in §8.9 and are
not edited into it.

**Power, as now in scope:** 24 VAC from a C wire. That is either **C direct**
(a real C conductor: Sun Peaks, or a spare conductor) or **C via the furnace
adapter** (Mercer Island expected). A small supercap **hold-up** covers only
ride-through and an orderly shutdown. **No power stealing, no energy tiers,
no store-powered calls.** The first bench build runs from isolated DC
injection (`power = dc_injected`, shown as `Bench power`).

Changes in v3 (from v2):
- Removed: steal mode, energy tiers, minimal frames, steal-mode cooling words, store-based OTA (§3).
- Screen policy is now set by the thermal budget, not energy; always-on is allowed (§3.4–3.5).
- Power loss, ride-through, A21 timing and the hold-up are covered, the hold-up as diagnostic only (§3.7, §4.12).
- Alert table re-keyed to control-spec §5.4, with kinds (§4.14).
- New: adapter commissioning screens with the mandatory observation check, and the M15 warning (§4.7.1, §4.7.2).
- New: what is shown while the clock is unset (§4.5).
- §8 re-mapped one-to-one, including the new signals `power_source`, `holdup`, `ac` and `time`.

Kept from v0–v2:
- Status words describe **calls this thermostat sends**, never equipment running.
- One profile contract for Mercer Island (direct) and Sun Peaks (demand).
- Persistent, actionable alerts.
- UX acceptance criteria (§9).

---

## 0. Equipment profiles and what the UI can know

### 0.1 Profile contract (UX view)

Facts are from `requirements.md` (Stefan, 2026-12-10) unless marked.

| | **Direct equipment** — Mercer Island | **Demand signal** — Sun Peaks |
|---|---|---|
| Wires | Rh, W1, Y1, G; **no C** at the thermostat [fact] | Rh, C, W1, Y1; **no G** [fact] |
| Power | **C via furnace adapter** expected (`c_adapter`), or C direct if a spare conductor exists [req F7]. In adapter mode the old G conductor becomes C, and Y1 carries both cooling and fan to the adapter (the "YG line"). | **C direct** (`c_direct`) [fact; installer-set, see §3.6] |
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
profile, terminals, power source and units. It is not two products.

### 0.2 What the thermostat can and cannot observe

| Known to the thermostat | Not known (no plant feedback) |
|---|---|
| Its own mode and setpoint | Whether the furnace, condenser, blower, pump or heat source is running |
| Whether it is **calling** on W1/Y1/G: commanded state, and read-back that **confirms** its own switch conducts with 24 VAC present (`on_confirmed`). In adapter mode, adapter feedback confirms that the **adapter's** Y or G output is energised. (`on_unconfirmed` exists only on the bench.) | How long the plant takes to respond, whether a zone controller accepted the demand, or whether a load draws current or equipment runs |
| Whether its terminal is **not connected** (open load) or its switch is **shorted** (pre-close test) | Swapped adapter outputs, a welded adapter relay while idle, or swapped W/Y conductors. Only the commissioning check (§4.7.1) and the plausibility warning (§4.7.2) cover these. |
| Whether 24 V is present and adequate (`ac`: ok / low / absent) | Transformer load from other equipment |
| Remaining time on **its own** timers (min-off, min-run, changeover, restart lockout) | Delays inside the furnace, condenser, zone controller or plant |
| Its sensor readings and their age | Whether every surface is safe from condensation (a humidity reading alone cannot show that) |
| Its power source as set by the installer and the MODE link, and whether they agree | Whether an alert sent to HA reached a person |
| Wall-clock time **only after network time sync** (no RTC) | The time of day before sync after a restart |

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
| Screen-on power and heat (est.; heat at the sensor now matters, power does not) | Low | Highest (streaming + backlight) | Backlight-dominated, PWM-dimmable | Scales with lit pixels | µW static (MIP), zero static (e-paper) |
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
  cap; dim always-on glance, §3.5).

**D (AMOLED)** stays the evaluated alternative if the bench shows an IPS
backlight's self-heating is too high for always-on (AMOLED heat scales with
lit pixels). **Reject A.** **Do not default to B.** **E** is no longer needed:
power no longer limits the screen.

Bench questions for hw-electronics: backlight current and **enclosure
temperature rise at the built-in sensor** at the brightness levels in §3.5
(bench TH2 / HD-9). The power budget allows 100 mA for panel and backlight at
full brightness (power-architecture §2.2, est.), so heat is the limit, not
power.

---

## 3. Wake model and power-aware behaviour

### 3.1 Principles

1. **Control first, screen second.** The control loop, output safety and
   protection timers never wait for the UI. The screen never delays or
   refuses a call.
2. **Dark when nobody is there, by default.** Energy no longer forces this.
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

Timeouts: `T_glance` 20 s, `T_active` 60 s. Settings, pairing and
commissioning screens stay on until the user leaves them. All values are
proposals for prototype tuning. With the always-on glance enabled (§3.5),
DARK is replaced by a dim GLANCE.

### 3.3 Wake sources

- **Approach** at 1–2 m needs a far-field sensor (low-power PIR class). A
  short-range IR proximity sensor (~10–20 cm) wakes only when a hand is near.
  **UX recommendation: far-field.** The power budget no longer limits it.
  Keep the walk-by mitigations for comfort and heat, not energy: GLANCE ends
  after `T_glance`, at most one approach-GLANCE per 60 s (continued motion
  extends it up to 20 s), and none at night. Sensor choice and placement are
  for hw-electronics and hw-mechanical.
- **Touch** anywhere on the screen, always.
- **Alert wake:** with an active alert, the next detected approach wakes to
  GLANCE, even at night (at the night brightness cap). Never spontaneously in
  an empty room.

### 3.4 Screen heat (replaces the v2 energy tiers)

Power stealing is out of scope, so there are **no energy tiers, no minimal
frames and no screen shedding**. The input budget (≤ 2.5 VA,
power-architecture §2.2) covers the panel and backlight at full brightness
(est. 100 mA) with the radio on. The remaining limit is **heat**: backlight
and processor heat reach the built-in sensor (bench TH2 / HD-9).

UX rules, until bench data replaces them:

- Brightness has three levels: **night cap**, **dim glance** and **active**
  (ambient-scaled). hw-electronics measures the sensor offset at each level
  steady-state. The always-on glance (§3.5) is offered only at a level whose
  offset is within the sensor accuracy budget, or is compensated.
- The room temperature shown must not drift while someone uses the screen.
  If compensation is needed, it is firmware's job. The UI never shows a
  reading it knows is backlight-biased without the usual source/age line.
- No UI feature may rely on the screen being lit for control or safety.

### 3.5 Night and always-on

- **Night** (ambient light below a threshold): approach-wake suppressed except
  for alerts; touch wakes at the night brightness cap; dark theme. The
  thermostat does not light a dark room on its own, except to show an active
  alert to someone who approached.
- **Always-on glance** is now allowed in every power mode, within the heat
  limit of §3.4. Setting `Display › Always on`: **Off** (default until bench
  TH2) / **Daytime** (dim Home by day, normal night behaviour) / **Always**
  (dim by day, night-cap digits only at night). It shows the same Home as
  GLANCE; approach or touch raises it to normal brightness.
- An IPS backlight cannot show black at night. If Stefan wants night
  digits, the AMOLED alternative (§2, D) is the panel option to evaluate.

### 3.6 Power modes

Aligned with control-spec §2.4 (power), §2.5 (OTA) and §2.7–2.8 (adapter).
The power state comes from the power manager. The UI shows it; it does not
decide it.

| Behaviour | Bench (`dc_injected`, first build) | C direct (`c_direct`; Sun Peaks) | C via adapter (`c_adapter`; Mercer Island expected) |
|---|---|---|---|
| Display | §3.2–3.5 | §3.2–3.5 | §3.2–3.5 |
| Settings › Power | `Bench power`. Also a small chip on Home, so a bench unit is never mistaken for an installed one. | `Powered by C wire` · `24 V OK` / `24 V low` | `Powered by adapter` · `24 V OK` / `24 V low` · adapter check date |
| Fan and cooling | As configured | As configured (Sun Peaks: demand profile, no fan) | Fan-only, cooling (fan + compressor) and heat (W1) all available. The fan and cooling words are confirmed by adapter feedback (§4.0). |
| OTA download | Any time (not in ride-through, shutdown, safe mode or with an installer-reset fault) | Same | Same |
| OTA restart | Only when every channel is Not calling and no demand is pending (frost included) | Same | Same |

**The power source is installer-set**, and must match the MODE link on the
board. Voltage on C is corroboration only; the UI never says `C wire
detected`. A setting/link mismatch is E23 with all outputs off (§4.14). It is
not a power state.

**24 V low** (`ac = low`: measured R–C below 18.7 VAC for two full ticks;
back to OK only above 19.2 VAC): calls already running continue, new calls
are held (`R_LOW_AC`, Home `⏸ Heating held · 24 V low`; a condition, so no
countdown). After 60 s the device raises A73 (§4.14). The UI shows no volts
on Home; Settings › Power › Diagnostics may show the measured value. There
is no other power-related hold. The 0.5 V gap means a supply sitting near
18.7–19.2 VAC stays `24 V low` rather than flickering.

### 3.7 Power dips, power loss and the hold-up

The hold-up (a supercap) does one job: ride through short dips, and turn
everything off in order when power is lost. It never runs a call, never
delays a call and is not a source of power for the UI.

| `power` | What happens | Screen |
|---|---|---|
| `ride_through` (dip < 1.0 s) | Cooling stops at once (hardware). Heat and fan continue. In adapter mode the line drops from cool to fan, so the fan call stays on (confirmed at the adapter; the blower itself is not observed). If cooling is still wanted it then waits its compressor rest, restarted from the dip. | **Unchanged** during the dip. Afterwards Home shows the honest wait: `◔ Waiting · cooling call in about 5 min` (detail `Compressor rest · restarted after a power dip`). A `power dip` entry goes into History (not an alert). |
| Shorter gap, no power-fail signal (`ac_gap` from `trip`, `gap_latch` or `fb1`) | A 24 V interruption too short for the power-fail signal but long enough for the equipment to drop out. Cooling stops at once and its compressor rest **restarts from the gap**. Heat and fan are not stopped by `gap_latch`/`fb1` gaps. | Same as a dip: `◔ Waiting · cooling call in about 5 min`, detail `Compressor rest · restarted after a 24 V interruption`. History entry `24 V interruption (<source>)`. No alert, unless more than 3 in 24 h (A72, §4.14); a `trip` gap keeps its A72 as before. |
| `shutdown` (no power ≥ 1.0 s) | All calls off in order (cooling, heat, fan), state saved, one A21 publish **only if HA was already connected**, then off. | Backlight off at once. Nothing is shown. |
| `dark` / `brownout` | Off in hardware. | Nothing. |
| Power returns | Normal start: start-up wait and full lockout (§4.11). A21 is shown on the first wake; if it was not sent at shutdown, it is sent now. | §4.11, then Home with the A21 card. |

```
┌──────────────────────────────────────────────┐
│ ⚠ Power was lost                        A21  │
│ The thermostat lost 24 V power and turned    │
│ every call off. Power is back; calls restart │
│ after the start-up wait.                     │
│ Off for up to 12 min                         │
│ Check the 24 V transformer if this repeats.  │
│ Sent · not confirmed by Home Assistant       │
│ [ Details ]                          [ OK ]  │
└──────────────────────────────────────────────┘
```

- **Outage length** comes only after the clock syncs (§4.5). Before that the
  card says `Off for an unknown time · clock not set yet` (HA `outage_s` is
  null). On the first sync of that boot the same card updates in place to
  `Off for up to N min` (`outage_max_s`, control-spec §2.9). It is an upper
  bound and is worded as one; the UI never shows an exact length or a start
  time it does not know. If the boot never syncs, the card keeps `Off for an
  unknown time` (A31 is also shown after 10 min).
- **Several power cuts before the clock syncs** (`outage = combined`, U7):
  firmware computes one bound for all of them and puts it on the latest A21;
  the earlier A21s point to it. The UI shows **one** A21 card for the group,
  never one card per cut with the same bound repeated:

```
┌──────────────────────────────────────────────┐
│ ⚠ Power was lost 3 times                A21  │
│ The thermostat lost 24 V power and turned    │
│ every call off each time. Power is back;     │
│ calls restart after the start-up wait.       │
│ Off for up to 47 min in total, all three     │
│ cuts together. Times of each are unknown.    │
│ Check the 24 V transformer and wiring.       │
│ [ Details ]                          [ OK ]  │
└──────────────────────────────────────────────┘
```

  - Before sync the grouped card reads `Power was lost 3 times · times
    unknown`. Details lists each cut by restart (`Restart 1, 2, 3`), with
    `included in the total` for the earlier ones.
  - `[ OK ]` acknowledges the whole group. HA keeps one alert per cut, as the
    spec publishes them; the earlier ones carry `outage: combined`.
  - With no anchor (the clock has never synced since install) the length
    stays unknown permanently; Details says `The thermostat has never had
    the time, so it can't bound how long power was off.`
- At Sun Peaks, losing C most likely means the transformer is down, so the
  zone controller is probably unpowered too. The card's details say that.
- **C loss is never a mode change.** There is no fallback to any other power
  source and no "running on stored energy" state.
- **A power cut during an update:** a download restarts from the beginning;
  a power cut while the new version is being checked rolls it back (A30,
  §4.13).

**Hold-up is diagnostic only.** Its state (`holdup`: charging, ready, hot,
degraded, disabled) appears in **Settings › Power › Diagnostics** and as an HA
diagnostic entity. It never appears on Home, never as a status word and
never as a wait reason. Only its service faults are alerts:

- **A23** `Power backup needs service`, one of three causes, named in
  line 2:
  - `Charging has taken over 20 min.` (normal charging never raises it);
  - `Backup too hot or its temperature sensor failed · charging stopped.`
    (`holdup = hot`; charging resumes by itself once it cools);
  - `Backup capacity is low.` (calibrated units only).
  Calls continue in every case. Clears by itself when the cause clears.
- **A24** `Power backup disabled`: cell overvoltage. Calls continue.

Both cards say what is at risk in plain words: `If power is cut, the
thermostat may not report it until power returns.` (§4.14).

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
| **Calling for heat / cooling / fan** | `CALLING` **and** `out = on_confirmed`. Direct mode: the thermostat's own switch conducts with 24 VAC present. Adapter mode: adapter feedback confirms the adapter's Y or G output is energised (`confirm_scope = adapter`). Neither proves the equipment runs. | `● Calling for heat`, `● Calling for cooling`, `● Calling for fan` |
| **… call sent · can't confirm** | **Bench only** (`power = dc_injected`): `CALLING` and `out = on_unconfirmed` (no 24 V reference). Hollow icon. A70 after 10 min. Never shown on an installed unit. | `◌ Heat call sent · can't confirm` |
| **Fan call sent to adapter** | Adapter mode, G `out = on_line_only` (`confirm_scope = line`) while the **adapter confirmation self-test has failed** (M20 L1/L2/dynamic, A75 shown). The thermostat confirms its own line but can't confirm the adapter switched. Half-filled icon. Fan-only and fan overrun continue; **cooling is held** (`R_ADAPTER_CHECK`, lead ruling F20). Wording adopted by control-spec (Q-A2). An FB0 build never reaches normal operation in adapter mode (§4.7.1), so there is no cooling form of this word. | `◑ Fan call sent to adapter` with `⏸ Cooling held · adapter self-test failed` |
| **Not calling** | `NOT_CALLING`, mode on | `○ Not calling · at 20°` |
| **Waiting** | `WAITING`: call needed, held only by **this thermostat's** timer, with an exact remaining time | `◔ Waiting · cooling call in about 4 min` |
| **Ending** | `ENDING`: no longer needed, held on by minimum-run, demand minimum-on or fan overrun; exact time | `◔ Ending · heat call ends in about 2 min` |
| **Held** | `HELD`: call needed, blocked by a condition with no fixed end; reason always shown (§8.3) | `⏸ Cooling held · condensation backstop`, `⏸ Heating held · 24 V low`, `⏸ Cooling held · adapter self-test failed`, `⏸ Fan held · adapter re-check needed` |
| **Off** | `mode = off` (frost wording §4.1) | `Off`, `Off · frost protection 7°C` |
| **Unavailable** | `FAULTED` (channel or line fault), or mode not installed | `Cooling unavailable · output fault` |
| **… not connected** | `out = open`: the pre-close test sees the terminal unloaded (E12–E14 kind `open`; adapter E24 kind `open`) | `Cooling unavailable · Y1 not connected` |
| **Output fault** | `out = faulted` with a short, no-response or read-back fault → E12–E14 / E16 / E24 | §4.14 |
| **No 24 V detected** | **Bench only** in practice: `out = off_no_ac` on every channel (no AC seen while the logic rail is up). A71 after 60 s. On an installed unit, no 24 V means no power (§3.7). | `⚠ No 24 V detected` |
| **Setup in progress** | `control = commissioning`: installer settings open, every output off except one observation step | `⚙ Setup in progress · outputs off` |

`out = settling` (just after a switch edge) keeps the **previous word** so
the line does not flicker; firmware bounds it to two fast ticks, after which a
read-back fault is raised (E16). `out = not_present` channels are hidden.
When a timer and a condition both apply, the line shows **Held** with the
reason; the timer is in the detail text (`also waiting 3 min for minimum off
time`).

Profile-specific detail (tap the status line):

- Direct (MI, C direct): `The thermostat is calling the furnace on W1. It
  can't see whether the furnace is running. The furnace may wait before its
  blower starts.`
- Direct (MI, adapter): `The adapter at the furnace confirmed it switched the
  cooling and fan outputs. The thermostat can't see whether the outdoor unit
  is running.`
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
  clock not set (§4.5), update (§4.13), `Bench power` chip (§3.6).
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
    band with the A60 banner (§4.17). Heat is still a confirmed-call word
    (on the bench only, an unconfirmed call reads `◌ Off · heat call sent
    (frost protection) · can't confirm`).
- In **Cool** or **Fan** mode with frost `active`: cooling is shown
  `⏸ Cooling held · frost protection`, the fan keeps its own word, and the
  heat call is shown on a second status line `● Calling for heat (frost
  protection)`.
- In **safe mode**, and with any all-outputs fault (E10 master cut-off, E26
  unidentified short), frost protection does not run: the Off line reads
  `All outputs off · safe mode` (E21) or `All outputs off · output fault`
  (E10/E26), never `frost protection` (§4.17).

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
- **Adapter mode (MI):** Cool always calls the fan first, then fan and
  cooling together (the adapter's code carries both). This is a signalling
  rule, not a physical interlock: the thermostat confirms the adapter's
  fan output, not the blower. The status line still reads `Calling for
  cooling`; the detail adds `Fan call confirmed with cooling.`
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
- `Calling for fan` only when G is `on_confirmed` (adapter mode: the adapter
  confirmed its G output). Detail text: `The thermostat is calling for the
  fan on G. It can't see whether the blower is running.` Adapter mode:
  `Fan call confirmed at the adapter. The thermostat can't see whether the
  blower is running.` Never `Fan running` or `Blower on`.
- In Cool mode the fan call comes first. If G does not respond, cooling is
  not started: `⏸ Cooling held · fan not responding` (`R_FAN_FAULT`) plus
  E14 kind `no_response` (adapter: E24). Heat stays available.
- **Adapter, power dip during cooling:** cooling stops and the fan call
  stays on; the line reads `● Calling for fan` (fan call confirmed, not
  "fan running") and cooling shows its compressor-rest wait (§3.7).
- **Adapter, self-test failed (A75):** cooling is **held**; fan-only, fan
  overrun and heat continue (lead ruling F20).
  - Cool mode: `⏸ Cooling held · adapter self-test failed` (`R_ADAPTER_CHECK`,
    no countdown). Detail: `The adapter's confirmation circuit failed its
    self-test. Without it the thermostat can't prove the fan is called
    with cooling, so cooling stays off until a retest passes. Fan and heat
    still work.`
  - Fan mode: `◑ Fan call sent to adapter`. Detail: `The fan call is sent,
    but the thermostat can't confirm the adapter switched it.`
  - **Failure found mid-call:** everything on the adapter line stops at
    once. Cooling ends as a protective stop (no minimum run) and its
    compressor rest starts then. If a fan call is still wanted (Fan mode or
    fan overrun), the fan output is off for under half a second and then
    re-driven, but the fan **call** never drops (`call[G]` stays `CALLING`,
    `out = settling`): the fan word goes straight from `● Calling for fan`
    to `◑ Fan call sent to adapter`, with no `Not calling` frame
    (control-spec §2.8, U16). The cooling line goes straight from `● Calling for cooling`
    to `⏸ Cooling held · adapter self-test failed`; it never shows
    `unavailable` for this (the output isn't proven bad).

### 4.5 Schedule (minimal proposal) and the clock

No on-device schedule editor in v1; HA can schedule. Optional, off by
default, for standalone use: **Night setback** (one time window, heat and
cool setpoints; an installer setting). Home shows `Night setting until
06:30`; a manual change is a hold until the next transition. For radiant
profiles a setback needs early start, which is a control feature; the UI
would show `Warming up for 06:30` only if the controller does that (Q4).

**Clock not set** (`time = unknown`; every boot until network time syncs;
there is no RTC, control-spec §2.9):

- **No clock is shown.** Home's time slot is empty; nothing shows `00:00`
  or a stale time.
- The last mode and setpoint are kept. **No night-setback transition runs.**
  Home shows `Night setting paused · clock not set` in place of `Night
  setting until …` (only if night setback is enabled).
- Times on screen are relative until sync: `since restart`, `12 min ago`.
  Alerts and History entries carry those, then are back-filled with
  clock times after sync.
- After 10 min unsynced: **A31** (info) `Clock not set · schedule paused`,
  with `Holding 20°C until the clock is set. Check the Wi-Fi connection.`
  A small clock-off icon sits in the status bar. Without night setback the
  card still appears (alert times are relative), but says only `Times are
  shown as "ago" until the clock is set.`
- **On sync**: if nobody changed the mode or setpoint since the restart,
  the current period's setpoint is applied and attributed `Set by schedule`
  (§4.2 attribution). If someone did, their change is a hold until the next
  transition, exactly as a manual change. (UX agrees with control-spec
  Q-S1.)
- Protection timers never use the clock; countdowns work normally while it
  is unset.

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

- **User settings:** units, brightness/night, always-on glance (§3.5),
  approach wake, temperature source, network status, alerts list,
  about/version.
- **Installer settings** (PIN-protected, never writable from HA unless the
  installer allows it): profile, terminals, **power source** (`C wire` or
  `Adapter`; must match the MODE link on the board), delivery type, frost
  setpoint, night setback, timers (read-only unless unlocked), setpoint
  limits, condensation backstop, sensor offset, **adapter check**, HA reset,
  factory reset, diagnostics.
- While installer settings are open, `control = commissioning`: every
  output is off except the single output of an observation step. Home and
  HA show `⚙ Setup in progress · outputs off`. Leaving setup applies the
  full start-up wait (§4.11), and Home says so: `Setup finished · calls
  start after the start-up wait`.

Terminals screen. Each row distinguishes **set by installer** from **sensed**
(voltage present). Voltage never identifies a wire.

Mercer Island with the furnace adapter (expected):

```
Terminal  Installer setting                  Sensed
 Rh       24 VAC supply                      voltage present
 C        Common · from adapter (old G wire) voltage present
 W1       Heat call · gas furnace            —
 Y1       Cooling + fan line to adapter (YG) adapter found
 G        Not used in adapter mode           —
 Power:   Adapter · MODE link: ADAPTER ✓
 Profile: Direct equipment · adapter check passed 12 Dec 2026
```

Mercer Island with a spare conductor as C (C direct):

```
 Rh       24 VAC supply                     voltage present
 C        Common (spare conductor)          voltage present
 W1       Heat call · gas furnace           —
 Y1       Cool call · heat pump (cool only) —
 G        Fan call                          —
 Power:   C wire · MODE link: DIRECT ✓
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
 Power:   C wire · MODE link: DIRECT ✓
 Profile: Demand signal · radiant · slow system
 Condensation backstop: On (mixing valve is primary; backstop can still trip)
```

**First-boot setup** (units, profile, terminals and power source required;
the rest skippable):

1. Units °C/°F (and 12/24 h).
2. Profile: `Direct equipment` or `Demand signal to a zone controller`.
3. Terminals and power source as above. Invalid combinations are refused
   with the reason, never accepted silently:
   - `Adapter needs both cooling (Y1) and fan (G). Heat (W1) is optional.`
   - `The adapter doesn't support a heat-pump reversing valve (O/B) or
     second stages.`
   - `The power-source setting doesn't match the MODE link on the board.`
     (E23 if it happens later.)
   - Demand profile: `No fan in the demand profile.`

   Also shows `Heat and cool will never be called together.`
4. **Connection check** for each configured channel (the pre-close test):
   `W1 connected ✓`, `Y1 not connected ✗` (E12–E14 kind `open`;
   adapter: `Adapter not found · input impedance too high or not
   connected`, E24 kind `open`). `Nothing seen with 24 V present` or
   `R and C may be swapped` → E22.
5. **Adapter check** (adapter only, mandatory, §4.7.1).
6. Wi-Fi (optional, §4.8). `Skip — control works without Wi-Fi.`
7. Home Assistant (optional).
8. Bluetooth sensors (optional).
9. Summary → Home.

Steps 4–5 switch outputs on real equipment. They must not be run on an
installed system without the authorization defined in the hardware gates.

#### 4.7.1 Adapter commissioning and the observation check

Mandatory in `c_adapter` (control-spec §2.7, power-architecture §6.4). It is
the **only** check for swapped adapter outputs and swapped W/Y wires.
Without a stored record **setup cannot finish** in adapter mode: `[ Finish
setup ]` is replaced by the E22 reason `Adapter check not done`, and the
device stays in setup with every output off.

Wiring summary first (installer reference; not a measurement):

```
┌──────────────────────────────────────────────┐
│ Adapter setup · wiring                [ ✕ ]  │
│ At the furnace (label the wires first):      │
│ 1 G wire  → adapter C-out                    │
│   adapter C-in → furnace C                   │
│ 2 Y wire  → adapter YG                       │
│ 3 adapter Y-out, G-out → furnace Y, G        │
│ 4 W stays on furnace W; tee to adapter W-sns │
│ 5 R stays on furnace R; tee to adapter R     │
│ At the thermostat: R, W1, Y1 = YG, C = old G │
│ Board link MODE = ADAPTER                    │
│ [ Back ]                          [ Next ]   │
└──────────────────────────────────────────────┘
```

Then three observation steps, always in this order: **fan only → cooling →
heat**. One output at a time. An observer must be **at the equipment**.

```
┌──────────────────────────────────────────────┐
│ Adapter check · 1 of 3: Fan only     [ Stop ]│
│ ● Calling for fan · step ends in 4:40        │
│ Adapter: fan output confirmed ✓              │
│                                              │
│ Go to the furnace and outdoor unit.          │
│ Expected: indoor blower runs.                │
│ The outdoor unit stays OFF.                  │
│──────────────────────────────────────────────│
│ [ Blower only ]         [ Something else ]   │
└──────────────────────────────────────────────┘
```

```
┌──────────────────────────────────────────────┐
│ Adapter check · 2 of 3: Cooling      [ Stop ]│
│ ◔ Waiting · cooling call in 3:12             │
│   (compressor rest after restart)            │
│                                              │
│ Expected when it starts: outdoor unit AND    │
│ indoor blower both run.                      │
│                                              │
│──────────────────────────────────────────────│
│ [ Both run ]            [ Something else ]   │
└──────────────────────────────────────────────┘
```

```
┌──────────────────────────────────────────────┐
│ Adapter check · 3 of 3: Heat         [ Stop ]│
│ ● Calling for heat · step ends in 9:30       │
│ (fan and cooling calls are off)              │
│                                              │
│ Expected: furnace starts its heat sequence.  │
│ The outdoor unit stays OFF.                  │
│                                              │
│──────────────────────────────────────────────│
│ [ Furnace, no outdoor ]  [ Something else ]  │
└──────────────────────────────────────────────┘
```

Rules for the steps:

- Each step drives only its own output and shows it with the normal
  confirmed-call words (§4.0). The observer buttons stay disabled until the
  step's **device evidence** is in, shown on the step screen:
  - Fan and Cooling: the adapter's feedback (`Adapter: fan output
    confirmed ✓`, `Adapter: cooling output confirmed ✓`).
  - Heat: the thermostat's own read-back on W1 (`Thermostat: W1 call
    confirmed ✓`). W1 does not go through the adapter.
  Each step passes only with the device evidence **and** the observer's
  answer. If the evidence doesn't arrive, the step stops at once and fails
  (E24 kind `no_output` or `link` for the adapter, the W1 fault for heat)
  with `The adapter didn't switch its output. Check the adapter's power (R
  and C at the furnace) and the YG wire.`
- Steps obey the normal timers (compressor rest, changeover); the wait is
  shown as a countdown, never skipped. Firmware owns the timers.
- **Good result:** the step ends after 5 min (fan) or 10 min (cooling,
  heat), or as soon as the observer answers, whichever is first, but never
  before the channel's minimum run (control-spec §2.7; durations
  installer-editable). The call then ends normally: `◔ Ending · cooling
  call ends in about 2 min`, then fan overrun. The next step shows its own
  wait (`◔ Next step in about 4 min · compressor rest`).
- **`[ Stop ]`, an unexpected result, missing evidence, any output fault,
  A75, or leaving the step** is a **protective stop**: the step's output
  turns off **at once** (no minimum run; after an unexpected result no fan
  overrun either, because the fan output may not be driving the fan). The
  screen says `Stopped · all outputs off` immediately, never `Ending`. The
  check fails and the record says which step and why. Restart protection
  is kept: a new attempt shows `◔ Check can start in about 5 min ·
  compressor rest` (and changeover) as a countdown.
- **Leaving the step** means only `Back`, `Home`, exiting Settings, or an
  explicit installer `Lock` / sign-out (control-spec §2.7, U17). The step
  screen keeps the installer PIN session alive, so the session can't time
  out mid-step. The screen stays on during a step (day brightness, no
  timeout, no night cap); a display timeout, an alert card appearing over
  the step, or a lost network is **not** leaving, and the step continues.
  - `Back`, `Home` and `Lock` on a running step ask first: `Leaving stops
    this step at once and the check fails. [ Stay ]  [ Stop step ]`.
    `Stay` is the default. An alert card over the step has only `OK` /
    `Details` and returns to the step.
- **The check can't start or advance while A75 or any adapter line fault
  (E24) is active.** Start button disabled with `Adapter check can't run ·
  <A75 adapter confirmation not working | E24 title>. Fix it, then retest.`
  If A75 or E24 appears during a check, the step is a protective stop and
  the check **restarts from step 1** once the fault clears.
- **FB0 builds** (no adapter confirmation) can't finish the check. Setup
  shows `This firmware can't confirm the adapter, so adapter setup can't be
  finished. Install a firmware build with adapter confirmation.` and stays
  in setup (E22). There is no "skip" or "observer only" path.
- The answer buttons name the **expected** result in words the observer
  sees: `Blower only`, `Both run`, `Furnace, no outdoor`. The other
  button is always `Something else`.
- **Something else** asks one question, `What did you see?` with the
  choices that matter for that step (e.g. `Nothing ran`, `Outdoor unit
  ran`, `Furnace heat started`, `Other`). Any answer fails the check (E22),
  turns every call off and shows the likely cause and a fix. Fan step,
  `Outdoor unit ran`:

```
┌──────────────────────────────────────────────┐
│ Adapter check failed · step 1 Fan       E22  │
│ The outdoor unit ran during the fan step.    │
│ STOP: the adapter Y and G outputs are likely │
│ swapped. Running like this can ice the       │
│ indoor coil. All calls are off.              │
│ Swap the Y-out and G-out wires at the        │
│ furnace, then run the check again.           │
│ Setup can't finish until the check passes.   │
│ [ Run check again ]          [ Details ]     │
└──────────────────────────────────────────────┘
```

  - Cooling step, only the blower ran: `Outdoor unit didn't run. Check
    the outdoor unit's power and the adapter Y-out wire.`
  - Heat step, the outdoor unit ran: `W1 and Y may be swapped at the
    furnace or the thermostat. Heat must not run the outdoor unit.`
- When all three pass, the **record** is shown and stored with the
  installer settings: result per step, installer initials, date (clock
  time, or `date pending` until the clock syncs; §4.5). It is shown in
  Settings › Power and as an HA diagnostic.

```
┌──────────────────────────────────────────────┐
│ Adapter check passed ✓                       │
│ Fan only:  blower only           ✓           │
│ Cooling:   outdoor unit + blower ✓           │
│ Heat:      furnace, no outdoor   ✓           │
│ Checked by: [ SL ]   12 Dec 2026 10:42       │
│ Saved with the installer settings.           │
│ Re-run after any wiring change.              │
│──────────────────────────────────────────────│
│ [ Finish setup ]                             │
└──────────────────────────────────────────────┘
```

- **Re-run** is offered from Settings › Power › Adapter check at any time
  and from the A74 card. It needs the installer PIN and enters setup (all
  outputs off except the step). A failed re-run replaces the stored record,
  so the device stays in setup (E22) until a check passes.
- **The record is tied to the wiring.** A change that voids it is either
  on the **adapter side** or the **thermostat (W1) side**, and the two are
  handled differently (control-spec §2.7, U18):

  | Void | Caused by | What keeps working | Shown as |
  |---|---|---|---|
  | Adapter side | Y1 or G terminal settings, the adapter revision, `Adapter only` replaced, or a boot mismatch in those only | Heat and frost protection (W1 is wired directly, not through the adapter). Cooling and fan are held. | Cool: `⏸ Cooling held · adapter re-check needed`; Fan: `⏸ Fan held · adapter re-check needed` (`R_RECHECK`, no countdown); E22 `recheck` card |
  | Thermostat side | Profile, W1 terminal, power source, MODE link, board revision, `Thermostat wiring` replaced, a boot mismatch in any of those, **or any void while fan-with-heat is on** | Nothing: setup, all calls off, frost protection included, until the check passes | `⚙ Setup check needed · wiring changed`; E22 `recheck_all` card |

  - With fan-with-heat on, heat without the fan is not what was set up, so
    an adapter-side change is treated as thermostat-side (lead ruling;
    control-spec §2.7 [proposal]). The pre-save warning says so.
  - In both cases **A60 (room cold) still works** (U19): it is raised,
    shown and reported to HA as normal, so a cold room is never hidden by
    setup or a void.
  - The installer action is **`Adapter or wiring replaced`** (Installer
    settings). It asks `What was replaced?` with two buttons, `[ Adapter
    only ]` and `[ Thermostat wiring ]`; `Thermostat wiring` is the
    default (highlighted), because it is the safe answer. Below the buttons: `Adapter only keeps heat and
    frost protection on until the check. Choose it only if nothing at the
    thermostat or furnace W wire changed.`
  - **Adapter-side changes** save with a short notice, no extra step:
    `Cooling and fan will be held until the adapter check passes. Heat
    keeps working.` Then Home shows the held words above and the E22
    `recheck` card:

```
┌──────────────────────────────────────────────┐
│ ⚠ Adapter re-check needed               E22  │
│ The adapter or its wiring changed since the  │
│ last check. Cooling and fan are held until   │
│ an installer runs the adapter check again.   │
│ Heat and frost protection still work.        │
│ [ Details ]    [ Run check ]         [ OK ]  │
└──────────────────────────────────────────────┘
```

  - **Thermostat-side changes** (and any change with fan-with-heat on) get
    the pre-save warning, and only these do:

```
┌──────────────────────────────────────────────┐
│ This change needs a new adapter check        │
│ Saving returns the thermostat to setup. All  │
│ calls stop, frost protection included, until │
│ the adapter check passes again. A cold room  │
│ is still reported (A60).                     │
│ Have someone ready at the furnace.           │
│──────────────────────────────────────────────│
│ [ Cancel ]                 [ Save and check ]│
└──────────────────────────────────────────────┘
```

  - **Found at boot** (no one changed a setting): an adapter-side mismatch
    shows the E22 `recheck` card above; a thermostat-side one shows E22
    `Setup check needed · wiring or board changed` with `All calls are off,
    frost protection included. A cold room is still reported. Installer:
    run the adapter check.`
  - **While the re-check runs**, the device is in setup for both kinds, so
    frost heat waits for the attended check (the installer is present);
    A60 still applies. A passing check stores the new record and clears
    E22; held cooling and fan then start through their normal waits.

#### 4.7.2 Plausibility warning (A74, M15)

Adapter mode only. Firmware watches for room-temperature behaviour that
doesn't fit the calls (control-spec §5.2 rules P-COOL, P-FAN, P-NOCOOL). It
is a **warning, not a fault**: calls are unchanged, and false positives are
expected (an open window, a cold day, another cooling source). The card says
so and points to the one check that settles it.

```
┌──────────────────────────────────────────────┐
│ ⚠ Check the adapter wiring               A74 │
│ Room cooled while only the fan was on. That  │
│ can mean the adapter's fan and cooling       │
│ outputs are swapped (risk of an iced coil).  │
│ It can also be an open window or cold air.   │
│ Calls are unchanged. This is a warning only. │
│ Run the adapter check with someone at the    │
│ furnace to be sure.                          │
│ [ Run adapter check ] [ Details ]   [ OK ]   │
└──────────────────────────────────────────────┘
```

Body text per rule (title, actions and the warning-only line as above):

| Rule | Body text |
|---|---|
| P-FAN | `Room cooled while only the fan was on. That can mean the adapter's fan and cooling outputs are swapped (risk of an iced coil). It can also be an open window or cold air.` |
| P-COOL | `Room cooled while the thermostat wasn't calling for cooling. A stuck adapter relay could cause this. It can also be an open window or cold air.` |
| P-NOCOOL | `Cooling was called for 45 min but the room didn't cool. The adapter's outputs may be swapped, or the outdoor unit may be locked out or off.` |

- Severity `service` (amber), acknowledge class: `[ OK ]` hides it until
  the rule fires again. It is not auto-cleared by time.
- Details lists the rule's numbers (`Room fell 1.4°C in 30 min with only the
  fan called`) so a technician can judge it.
### 4.8 Wi-Fi and Home Assistant pairing

- Preferred: provisioning from a phone (BLE provisioning, Improv-style, or
  SoftAP portal) with an on-screen **QR code** and short code. On-screen
  keyboard as fallback (Q7).
- HA pairing depends on the open integration method. Show state
  (`Not paired / Waiting for Home Assistant / Paired`), device name as it
  will appear in HA, unpair action.
- Pairing screens stay on until the user leaves them.
- Until the HA package is installed (`ha_ack_pkg = absent`), alert cards
  show `Sent`, never a missing `Reported` (§4.17). The pairing screen
  shows `Home Assistant package: not installed` with the install link.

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

Stale thresholds are the control spec's; the UI shows the age, not the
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
- Restart lockout (every boot: after a power cut, update, rollback or
  leaving commissioning; control-spec §3.8): `◔ Waiting · cooling call in
  about 5 min · after restart`. Timers restart at every boot.
- 24 V low is a condition, not a timer: `⏸ Heating held · 24 V low`, no
  countdown. Calls already running continue. A73 after 60 s.
- Whole minutes, rounded up; `less than 1 min` in the last minute; updated at
  most every 10 s. Times come only from the thermostat's own timers.
- The setpoint is shown as set; never rolled back or greyed by a hold.
- **Demand profile: no compressor timers.** Sun Peaks shows Waiting/Ending
  only for timers the demand profile defines (e.g. a minimum cycle, if any).

### 4.12 Power (Settings › Power) and hold-up diagnostics

Replaces the v2 energy screen. Nothing about power appears on Home except
the `Bench power` chip (bench only), the `24 V low` hold (§4.11) and
power alerts (§4.14).

```
┌──────────────────────────────────────────────┐
│ Power                                 [ ✕ ]  │
│ Powered by adapter · 24 V OK                 │
│ MODE link: ADAPTER ✓ (matches setting)       │
│ Adapter check: passed 12 Dec 2026 · SL       │
│ [ Run adapter check ]                        │
│──────────────────────────────────────────────│
│ Diagnostics                                  │
│ Power backup: ready                          │
│ Last power cut: 3 Dec, off up to 12 min      │
│ Power dips (30 days): 2                      │
└──────────────────────────────────────────────┘
```

- Top part, for everyone: power source (`Powered by C wire` / `Powered by
  adapter` / `Bench power`), 24 V state (`ac`: `24 V OK` / `24 V
  low` / `No 24 V`), MODE link agreement and, in adapter mode, the
  adapter-check record.
- **Diagnostics** (below the line; also HA diagnostic entities): hold-up
  state in plain words: `charging` → `Power backup: charging`,
  `ready` → `ready`, `hot` → `too hot · charging stopped` (also an NTC fault), `degraded`
  → `needs service`, `disabled` → `disabled · needs service`. Also the
  last power cut (bounded length, §3.7) and the power-dip count.
- The hold-up is never a status word, never a wait reason and never on
  Home. Its only alerts are A23 and A24.

### 4.13 Update

Words follow control-spec `ota` (§2.5). Admission is the spec's, not the
UI's. **There is no energy test**: downloads may run any time on bench or C
power; the restart waits until nothing is waiting: no call, no demand
waiting on a timer or held, no frost or fan overrun, no setup and no daily
self-test (control-spec §2.5). One exception: cooling held **only** by A75
(`R_ADAPTER_CHECK`, no timer running) doesn't count, so an update can
install while A75 lasts; after the restart A75 is retested at boot (U15).
Cooling held by a re-check (`R_RECHECK`) does count.

| `ota` | Settings › Update / status icon |
|---|---|
| `idle` | `Up to date · 1.2.3` |
| `downloading(pct)` | `Downloading update 45%. Calls continue.` |
| `ready_wait_idle` | `Update ready · installs when nothing is waiting`. Details names what it is waiting for: a call or an ending call, a call waiting on a timer or held (`Cooling held · …` counts, except a hold only for A75), frost protection or fan overrun, setup, or the daily self-test (control-spec §2.5, U13). |
| `restarting` | Full screen: `Installing update — back in about 1 min. All calls are off during restart.` Direct profile adds `Calls may wait up to 5 min after restart (equipment protection).`; demand profile `… up to 10 min …` (every boot starts the min-off timers). |
| `verifying` | Status icon `Checking update…`; Settings: `New version 1.3.0 running · checking (about 10 min)`. Calls work normally; boot timers show as Waiting. |
| `rolled_back(ver)` | Persistent alert A30 `Update didn't pass its checks. Restored version 1.2.3.` until acknowledged |
| any, while `ride_through`, `shutdown`, `safe_mode` or an installer-reset fault is active | `Updates paused · <reason>` (`power problem`, `safe mode`, `fault needs installer`) |

- **Power cut while downloading:** the download starts again from the
  beginning after power returns: `Update download restarted after a power
  cut.` No alert.
- **Power cut while verifying:** the previous version is restored (A30,
  with `A power cut interrupted the check.` in Details).
- An update never delays a call.
- Automatic vs tap-to-install: Q5.

### 4.14 Faults

Template (all faults and alerts):

```
┌──────────────────────────────────────────────┐
│ ⚠ Heat output fault                     E12  │
│ Heat calls are off for safety.               │
│ Cooling and fan calls are still available.   │
│ Since 14:02 · Reported to HA at 14:03        │
│ Fix: check the W1 wire, then press Reset.    │
│ [ Details ]       [ Reset ]          [ OK ]  │
└──────────────────────────────────────────────┘
```

- Line 2: what the device did. Line 3: what still works, listing only
  functions the control spec keeps enabled in that fault's scope (§5.3).
  Faults whose scope is **all** say `All calls are off.` and, where frost
  is blocked, `Frost protection is off too.`
- Line 4: since when, and the reporting word (§4.17).
- Line 5: one concrete next step, matched to the re-arm class:
  - **AUTO:** `Clears by itself when <condition>.` No button.
  - **ACK:** `Fix: <check>, then press Reset.` A `[ Reset ]` button on
    the device. HA shows a reset button only if the installer enabled it.
  - **INSTALLER:** `Installer reset needed. Call the owner and quote
    <code>.` No reset button for users; HA shows none.
- Escalation is shown, not hidden: after an escalation the card changes
  from `Reset` to `Installer reset needed` and Details says why
  (`2nd time in 24 h`).
- Codes are documented so a guest can read one to Stefan by phone.

**Fault kinds** (E12–E14, E24) change the title and the fix, not the code:

| Kind | Title pattern | Fix line |
|---|---|---|
| `open` | `<Channel> not connected` (`W1 not connected`); adapter: `Adapter not found` | `Check the <W1> wire at both ends.` Adapter: `Input impedance too high or not connected. Check the YG wire and the adapter's power.` |
| `no_response` | `<Channel> output not responding` | `Check the <W1> wire, then press Reset.` |
| `short` | `<Channel> output stuck on` | `Installer: check the wiring for a short to R.` |
| `short_g` (adapter) | `Adapter fan line stuck on` | as `short`; Details: `The fan may run whenever the thermostat is powered.` |
| `link` (adapter) | `Lost contact with the adapter` | `Check the adapter's power (R and C at the furnace) and the YG wire.` |
| `no_output` (adapter) | `Adapter didn't switch its output` | `Check the adapter's power and its outputs at the furnace.` |
| `selftest` (adapter) | `Adapter line protection failed its self-test` | `Installer reset needed. Cooling and fan are off; heat still works. Call the owner and quote E24.` Details: `The thermostat can't prove it would catch a short on the adapter wire, so it stopped using it.` |

**A75 adapter confirmation self-test failed** (service; cooling held; fan
and heat continue; acknowledge class: Reset runs the self-test again):

```
┌──────────────────────────────────────────────┐
│ ⚠ Cooling held · adapter self-test failed A75│
│ The circuit that confirms the adapter        │
│ switched failed its self-test.               │
│ Cooling is held. Fan and heat still work;    │
│ the fan call shows as "sent to adapter".     │
│ Press Reset to retest. The fan may pause for │
│ a moment during the test.                    │
│ [ Details ]       [ Reset ]          [ OK ]  │
└──────────────────────────────────────────────┘
```

- Line 2 per control-spec U9: cooling held; fan and heat continue; fan
  shown as sent to the adapter.
- **Reset** (control-spec §2.8 re-test admission, U15):
  - Cooling held by this alert never blocks the retest; it runs at once
    when nothing else is on. The card's Reset line shows `Retesting the adapter…`
    for the moment it takes.
  - **Fan mode:** the fan is paused for up to 1.5 s (`T_RETEST_PAUSE`,
    provisional) for the test and then called again. The fan line keeps
    `◑ Fan call sent to adapter` throughout (`settling`); the card shows
    `Retesting the adapter… the fan pauses for a moment`.
  - **Something else is on:** the retest waits and the card shows `Retest
    pending · waits for <cause>`, cause one of `heat call to end`, `fan
    run-on to end`, `setup to finish`, `power to return`. It runs by itself
    when the cause ends; Reset doesn't need pressing again.
  - **Passes:** A75 clears; cooling starts through its normal waits (shown
    as Waiting with its compressor-rest countdown) and the fan word returns
    to `● Calling for fan`.
  - **Fails:** the card stays with `Retest failed at 14:02.` and the
    Details text below.
  - **Couldn't run** (the fan pause ran over its limit): the fan is called
    again at once, the card stays with `Retest couldn't run · fan
    restarted. Try Reset again later.`
  - The daily retest never pauses the fan; it waits for an idle moment and
    is not shown.
- Details: `Until this is fixed, the thermostat can't tell whether the
  adapter's outputs actually switched. A stuck or swapped adapter output
  would go unnoticed. Run the adapter check after the repair.`
- The adapter check can't run while A75 is active (§4.7.1).

**E25 power-fail detector fault** (lead ruling R3: acknowledge class on the
first occurrence, installer class after 3 within 7 days):

```
┌──────────────────────────────────────────────┐
│ ⚠ Power-fail detector fault             E25  │
│ All calls are off. The thermostat can't be   │
│ sure it would turn calls off safely if power │
│ were cut. Frost protection is off too.       │
│ Since 14:02 · Sent · not confirmed by HA     │
│ Press Reset to retest. If it fails again,    │
│ call the owner and quote E25.                │
│ [ Details ]       [ Reset ]          [ OK ]  │
└──────────────────────────────────────────────┘
```

After the third occurrence in 7 days (op_time) the card reads `Installer
reset needed. This has happened 3 times in 7 days.` (control-spec §5.3, R3.)

**Bench-only alerts** (`power = dc_injected`; never on an installed unit):

- A70 `Can't confirm calls`: `The heat call has been sent for 10 min,
  but the thermostat can't see 24 V to confirm it. It keeps calling.`
  The status line reads `◌ Heat call sent · can't confirm` from the first
  second.
- A71 `No 24 V detected on the wires`: `Outputs are off and no 24 V is
  seen. Calls can't reach the equipment.`

**Code list** (wording owned here; numbering and scope per control-spec
§5.2–5.4):

| Code | Title on screen | What still works (line 3) | Clears / reset |
|---|---|---|---|
| A10 | No valid temperature reading | Fan-only (if G) | AUTO |
| A11 | Built-in sensor fault | Control on a Bluetooth sensor if one is valid | AUTO |
| A12 | Bluetooth sensor lost | Control on the built-in sensor | AUTO |
| A20 | *(retired; not shown)* | — | — |
| A21 | Power was lost | Everything after the start-up wait | Shown until OK |
| A23 | Power backup needs service (line 2 names the cause: slow charging, too hot · charging stopped, or capacity low; §3.7) | Everything. `If power is cut, the thermostat may not report it until power returns.` | AUTO |
| A24 | Power backup disabled | Everything. Same risk line as A23. | Installer (service) |
| A30 | Update rolled back | Everything, previous version | OK |
| A31 | Clock not set · schedule paused | Everything except the night setting | AUTO on sync |
| A40 | Cooling held · condensation backstop | Heat, Off | AUTO |
| A41 | Cooling held · humidity reading too old | Heat, Off | AUTO |
| A50 | Restarted 3 times in 30 min | Per control state; safe mode follows if it repeats (E21) | — |
| A60 | Room is cold / frost protection heating | Shows the heat call word; raised and reported in setup and during a re-check too | AUTO |
| A61 | Heat call not warming the room | Heat call continues | AUTO |
| A70 | Can't confirm calls *(bench only)* | Calls continue unconfirmed | AUTO |
| A71 | No 24 V detected on the wires *(bench only)* | — | AUTO |
| A72 | 24 V interrupted during a call (also: more than 3 short 24 V interruptions in 24 h; Details lists them) | Calls restart after the start-up wait; cooling waits its restarted compressor rest | AUTO; Reset after 3 in 24 h |
| A73 | 24 V low · new calls held (below 18.7 VAC; Details only) | Calls already running | AUTO, once above 19.2 VAC |
| A75 | Cooling held · adapter self-test failed | Fan (`◑ Fan call sent to adapter`) and heat, frost included; cooling held | Reset (retest now; in Fan mode the fan pauses ≤ 1.5 s; waits for heat, fan run-on, setup or ride-through) |
| A74 | Check the adapter wiring *(warning)* | Everything; calls unchanged | OK (§4.7.2) |
| E10 | Safety cut-off stuck on | Nothing: all calls off, **frost protection included** | Installer |
| E11 | Interlock fault | Nothing: all calls off | Installer |
| E12 | Heat output fault (kind as above) | Cooling and fan (`open`/`no_response`); nothing for `short` | `open`/`no_response`: Reset; `short`: Reset, 2nd in 24 h installer |
| E13 | Cooling output fault (kind) | Heat, fan, frost (`open`/`no_response`); nothing for `short` | as E12 |
| E14 | Fan output fault (kind); also `Fan stopped responding during cooling` | Heat and frost; cooling held while G is faulted | Reset; the mid-cooling case clears by itself, Reset after 2 in 24 h |
| E15 | Safety self-test failed | Nothing: all calls off | Installer |
| E16 | Output check hardware fault | Nothing: all calls off | Installer |
| E17 | Wiring short (too much current) | Nothing: all calls off | Installer |
| E18 | Output switch too hot | Nothing: all calls off | Reset once below 70 °C |
| E19 | Safety timer self-test failed | Nothing: all calls off | Installer |
| E20 | Installer settings invalid | Nothing: all calls off | Installer |
| E21 | Safe mode | Nothing: all calls off, **frost protection included** | Installer |
| E22 | Setup check failed (`No equipment seen with 24 V present` / `R and C may be swapped` / `Adapter check not done` / `Adapter check failed`), or kind `recheck_all` `Setup check needed · wiring changed` | Nothing: all calls off, frost included; A60 still raised | Installer (re-run setup) |
| E22 `recheck` | Adapter re-check needed | Heat and frost protection; cooling and fan `⏸ … held · adapter re-check needed` | Installer (run the adapter check) |
| E23 | Settings don't match the board (output or MODE link) | Nothing: all calls off | Installer |
| E24 | Adapter line fault (kind as above) | Heat and frost (YG line kinds); nothing for `short` | Reset; `short`: 2nd in 24 h installer; `selftest`: installer |
| E25 | Power-fail detector fault | Nothing: all calls off, frost included | Reset; installer after 3 in 7 days |
| E26 | Output stuck on · channel unknown | Nothing: all calls off, **frost protection included** | Reset after the check passes; 2nd in 24 h installer |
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
│ Room 26.0°C, 64% RH: above the condensation  │
│ limit set for this floor, so the thermostat  │
│ stopped its cooling call. The mixing valve   │
│ is the protection; this is a rough check.    │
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
- The UI never says surfaces are safe or dry, and never presents the
  backstop as protection against condensation (control-spec §4, U14). It
  reports only that the backstop is or isn't holding the call. No
  `Protected`, `Condensation prevented` or a green tick for the backstop,
  on the device, in setup or in HA. Setup describes it as `A rough check
  from room air; it can't see the floor surface. The mixing valve is the
  protection.`
- Thresholds/margins are the control spec's; Details shows the inputs used
  (temperature, RH, their sources and ages) and the configured limit.

### 4.17 Alerts: persistence and freeze risk

**Model** (applies to every ⚠ above):

| Property | Rule |
|---|---|
| Persistent | Stored across restarts and power loss (control spec/firmware to persist). Shown on Home and every wake until the condition clears. |
| Acknowledge | `OK` collapses the full card to a Home banner; it does **not** clear an active condition. |
| Cleared | When the condition clears, the banner becomes `Resolved 16:40` for the next wake, then moves to Settings › Alerts history. |
| Times | Start time and clear time as recorded by the device. Before the clock syncs: `since restart` / `N min ago`, back-filled with clock times after sync (§4.5). No predictions. |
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
  calling for heat…` · `Not calling for heat: safe mode (E21). All outputs
  are off.` · `Not calling for heat: output fault (E10/E26). All outputs
  are off.` · `Not calling for heat: no valid temperature (A10).` · `Not
  calling for heat: heat output fault (E12).` · `Not calling for heat:
  setup check needed (E22). All calls are off.` · `Not calling for heat:
  frost protection is turned off. [ Turn heat on ]`. A cooling or fan
  channel fault of kind `open`, `no_response`, `link`, `no_output` or
  `short_g`, or a G short, does not stop frost heat (control-spec §5.3).
- In Cool mode frost protection first holds cooling (`⏸ Cooling held ·
  frost protection`), then calls for heat; Fan mode keeps calling for fan.
- HA shows mode `off` with action `heating`, a mandatory `call_reason` of
  `frost` and the `frost protection active` binary sensor; the screen never
  shows `Heat` mode while frost protection runs.
- **Limit of the device, stated in Details and docs:** `This thermostat can
  only warn on its screen and through Home Assistant while it has power and a
  connection. Frost protection is a supplement; it does not run in safe
  mode, after some output faults, without a temperature reading, or without
  power. It is not independent freeze protection.` Independent freeze protection and remote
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
   the call (own switch with 24 V present; in adapter mode, the adapter's
   feedback). Unconfirmed wording exists only on the bench or in a fallback
   build. Detail text says what it can't see.
3. **Only real times.** Countdowns only for the thermostat's own timers;
   alert times are recorded times. No plant delays or time-to-target.
4. **Waiting, Ending, Held.** Timer hold before a call = Waiting; timer hold
   keeping a call on = Ending; condition hold = Held with reason, no time.
5. **Control first.** Nothing on screen delays or refuses a call.
6. **Dark when nobody is there (unless always-on is chosen); static when lit.** Redraw on change only; brightness within the heat limit at the sensor.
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
22. **Power is shown, not narrated.** Home shows power only when it changes
    what the user sees (`24 V low` hold, power alerts, `Bench power`). The
    hold-up is diagnostic only: never a status word or a wait reason.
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
27. **Some faults only a person can see.** Where the device cannot detect a
    wiring error (swapped adapter outputs, swapped W/Y), setup requires a
    person at the equipment to confirm, and the result is stored and shown.
    Plausibility warnings say they may be wrong and name the check that
    settles it.
28. **No clock, no clock face.** Until time syncs, show no time of day,
    use relative times, and pause the schedule visibly.
29. **Bounds are said as bounds.** A value the device only knows as a limit
    (an outage length) reads `up to`. One shared bound is shown once for the
    group it covers, never repeated per event.
30. **Lost confirmation is shown, never hidden.** When the device loses a
    way to confirm a call, a call that still runs steps its word down
    (`●` → `◑ … sent`), a call the spec holds says `held` with the reason,
    and an alert says what can no longer be detected. Neither is shown as
    a fault (`unavailable`) unless the output is proven bad.
31. **A protective stop is immediate and says so.** Stop, abort or an
    unexpected result in a check turns the output off at once and reads
    `Stopped · all outputs off`, never `Ending`. Restart protection is
    still shown as a countdown.
32. **Claims are about calls.** Fan, cooling and heat words say what the
    thermostat called and what it confirmed (`fan call confirmed`), never
    that equipment runs (`fan running`, `blower on`). Protections the
    thermostat can't verify (condensation backstop, the adapter's
    fan-with-cooling code) are never described as guarantees.

---

## 7. Open questions for Stefan

1. **Auto (heat/cool) mode:** leave out of v1? (Recommend yes.)
2. **Fan-only (MI):** until stopped, or timer (1 h / 4 h)? Fan on during
   heating/cooling ever wanted?
3. **Mounting:** keep the Nest location? Size of marks/holes to cover;
   mount height; near a window, heat source or bedroom door?
4. **Schedule:** none (HA), or the minimal night setback (§4.5)?
5. **Updates:** automatic when allowed, or only on tap?
6. **Wake:** walking past lights it, or only a hand/touch? (Energy no
   longer matters; the trade-off is light in the hallway and screen heat.)
7. **Wi-Fi setup** from a phone (QR/BLE), keyboard as fallback?
8. **Installer lock:** hidden long-press or PIN? Child/guest lock?
9. **Guests (Sun Peaks):** setpoint limits? Reset after a stay? Languages?
10. **Physical controls:** touch-only first, revisit buttons after a glove
    test?
11. **Always-on:** now possible at both sites. Default `Off` until the bench
    measures screen heat at the sensor; then `Daytime` or `Always`? Night
    digits would favour an AMOLED panel (§2, §3.5).
12. **Screen size:** 2.8" or 3.5"?
13. **Units at Mercer Island:** °F assumed. Correct?
14. **Sun Peaks radiant type:** slab, thin floor or panels? Floor sensor?
15. **Sun Peaks mount locations:** sun, fireplace, entry drafts, boot area?
16. **Alerts:** who should get HA notifications (Stefan's phone, a property
    manager)? Relates to the freeze-alert owner in review finding 6.
17. **Low-temperature alert limit** per site (e.g. 7 °C at Sun Peaks)?
18. **Frost protection while Off:** on by default at both sites (proposal
    7 °C Sun Peaks, 5 °C / 41 °F Mercer Island)? May guests turn it off?
19. *(Withdrawn: steal-mode cooling no longer exists.)*
20. **Home Assistant acknowledgement automation:** OK to install the repo's
    HA package? Without it, alerts show `Sent`, never `Reported`.
21. **Mercer Island power:** is there a spare conductor in the wall (C
    direct, no adapter), or do we use the furnace adapter? The adapter needs
    a person at the furnace for the setup check (§4.7.1).
22. **Adapter check record:** initials are enough, or a name? Re-run
    reminder after a set time (e.g. yearly)?
23. **Plausibility warning (A74):** OK as a warning that can be wrong
    (open windows)? Should HA notify on it, or only show it on the device?
24. **Clock after a power cut:** if nobody changed anything since the
    restart, apply the night setting as soon as the clock syncs (UX and
    firmware both propose yes)?

---

## 8. Mapping onto control-spec §2 (shared state map)

`control-spec.md` v6 §2 and §5.4 (hw-firmware, `docs/gate1` @ `2b9ce40`) are
the single state map and alert table. The UI renders these signals and
derives nothing (rule 26). Every value below has exactly one UI rendering;
`—` means "nothing shown" by design. A spec value missing here, or a word here
without a spec value, is a finding.

### 8.1 Top-level signals (§2.1)

| Signal | Value | UI |
|---|---|---|
| `profile` | `direct` | MI wording: "calling the furnace / heat pump / fan"; compressor timers shown (§4.11) |
| | `demand` | SP wording: "demand sent to the zone controller"; no compressor timers |
| `delivery` | `forced_air` | — |
| | `radiant` | `· slow system` suffix on heat/cool call words; §4.15 notes |
| `power_source` | `c_direct` | Settings › Power `Powered by C wire` |
| | `c_adapter` | Settings › Power `Powered by adapter` + adapter-check record; Terminals screen adapter layout (§4.7) |
| | `dc_injected` (bench) | `Bench power` chip on Home and in Settings › Power |
| `terminals` | W1 / Y1 / G present | Heat / Cool / Fan mode shown; absent → hidden everywhere incl. HA. In `c_adapter` Y1 and G are shown as one YG line on the Terminals screen, but as separate Cool and Fan modes to the user. |
| `mode` | `off` / `heat` / `cool` / `fan` | Mode chip `OFF` / `HEAT` / `COOL` / `FAN`; Off line per §8.6 |
| `control` | `normal` | — |
| | `safe_mode` | E21 card; Home `All outputs off · safe mode`; setpoint and mode controls disabled with reason |
| | `commissioning` | Setup screens (§4.7); Home/HA `⚙ Setup in progress · outputs off` |
| `power` | §8.5 | |
| `holdup` | `charging` / `ready` / `hot` / `degraded` / `disabled` | **Diagnostic only**: Settings › Power › Diagnostics `Power backup: charging / ready / too hot · charging stopped / needs service / disabled · needs service` (§4.12). Never on Home. Alerts A23 (slow charge, hot or NTC fault, low capacity) / A24 only. |
| `ac` | `ok` | Settings › Power `24 V OK` |
| | `low` (< 18.7 VAC; back to `ok` > 19.2 VAC) | Settings › Power `24 V low`; new calls `⏸ <Channel> held · 24 V low` (`R_LOW_AC`, no countdown); A73 after 60 s |
| | `absent` | Not rendered by itself: `power` (§8.5) governs (ride-through: unchanged; shutdown: dark) |
| | `unknown` (bench) | Settings › Power `No 24 V reference (bench)`; calls render as `… call sent · can't confirm` |
| `time` | `unknown` | No clock shown; relative times; `Night setting paused · clock not set` (if enabled); A31 after 10 min (§4.5) |
| | `synced` | Clock shown; stamps back-filled; schedule evaluated |
| `frost` | `disabled` / `armed` / `active` | §8.6 |
| `source` | `fresh` | `Hall · now` / `Bedroom · 6 min` |
| | `stale` | Amber age `Bedroom · 32 min ⚠` |
| | `fallback` | `Using Hall — Bedroom not heard since 13:30` |
| | `none` | Measured `—` + A10 |
| `last_change` | `local` | — |
| | `ha` | `Set to 20° by Home Assistant at 14:05` (next wake) |
| | `frost` | `Heat call started by frost protection at 02:40` (detail) |
| | `schedule` | `Set to 17° by the night setting at 22:00` (detail; Home shows `Night setting until 06:30`) |
| | `installer` | `Changed by installer at 09:12` |
| `preview(mode', sp')` | result | Effect line (§4.2) and Mode reason line (§4.3); words per §8.2 in future tense (`Will call for heat`, `Cooling call can start in about 4 min`, `Cooling would be held · condensation backstop`) |

### 8.2 `call[ch]` (§2.2) with `hold[ch]`

| `call` | `hold` | UI status word |
|---|---|---|
| `NOT_CALLING` | none | `○ Not calling · at 20°` (or Off line if `mode = off`) |
| `WAITING` | timer, `remaining_s` | `◔ Waiting · cooling call in about 4 min` (+ reason detail, §8.3) |
| `HELD` | condition, reason (+ longest timer as secondary) | `⏸ <Channel> held · <reason word>` (§8.3); timer in detail only |
| `CALLING` | none | word per `out[ch]` (§8.4) |
| `ENDING` | timer, `remaining_s` | `◔ Ending · heat call ends in about 2 min` |
| `FAULTED` | — | `<Channel> unavailable · <fault title>` + its E-code (§4.14) |

### 8.3 Hold reasons → words (control-spec §3.5)

| Reason | Kind | Word | Alert |
|---|---|---|---|
| `R_NOT_READY` | condition | `⏸ <Channel> held · starting up` (boot self-test, ARM not yet set); in safe mode or setup the §8.1 `control` line replaces it | — |
| `R_FAULT` | condition | `<Channel> unavailable · <fault title>` | the fault's E-code |
| `R_LOW_AC` | condition | `⏸ <Channel> held · 24 V low` | A73 after 60 s |
| `R_OTHER_ON` | condition | `⏸ <Channel> held · waiting for <other> call to end` | — |
| `R_NO_TEMP` | condition | `⏸ <Channel> held · no temperature reading` | A10 |
| `R_DP_RISK` | condition | `⏸ Cooling held · condensation backstop` | A40 |
| `R_DP_INPUT` | condition | `⏸ Cooling held · humidity reading too old` | A41 |
| `R_FROST` | condition | Cooling: `⏸ Cooling held · frost protection`; W1 calling for frost: `● Calling for heat (frost protection)` | A60 |
| `R_FAN_FAULT` | condition | `⏸ Cooling held · fan not responding` | E14 (`no_response`) / E24 |
| `R_READBACK` | condition | `⏸ Cooling held · output check fault` | E16 |
| `R_ADAPTER_CHECK` | condition (no time) | `⏸ Cooling held · adapter self-test failed` (adapter mode, while A75 is active; fan and heat continue) | A75 |
| `R_RECHECK` | condition (no time) | Y1: `⏸ Cooling held · adapter re-check needed`; G: `⏸ Fan held · adapter re-check needed` (adapter-side void; heat and frost continue) | E22 `recheck` |
| `R_FAN_FIRST` | sequence (≤ 2 s) | `◔ Waiting · fan starts first` (no countdown; transient) | — |
| `R_BOOT` | timer | Waiting detail `After restart` | — |
| `R_MIN_OFF` | timer | Waiting detail `Compressor rest` (Y1), `Furnace rest` (W1), `Minimum off time` (demand) | — |
| `R_CHANGEOVER` | timer | Waiting detail `Switching heat/cool` | — |
| `R_CYCLES` | timer | Waiting detail `Too many starts this hour (protects the compressor)` | — |
| Ending timers (`Y_MIN_RUN`, `W_MIN_RUN`, `D_MIN_ON`, `FAN_OVERRUN`) | timer | Ending detail `Minimum run`, `Minimum on time`, `Fan overrun` | — |
| `R_PREDICTIVE_STOP` | reserved | `○ Not calling · stopping early, floor still warm` | — |
| Daily self-test wait (≤ 0.2 s, no reason code; control-spec §2.8, U6) | — | — (not shown; the previous word holds) | — |

v2 reasons `R_G_NOT_CONFIRMED`, `R_POLICY_UNSET` and `R_CHARGING` no longer
exist and have no wording.

### 8.4 `out[ch]` (§2.3, §2.8)

| `out` | UI |
|---|---|
| `on_confirmed` | `● Calling for heat / cooling / fan` (SP: `● Calling for heat · slow system`); adapter scope uses the same words with the adapter detail text (§4.0) |
| `on_unconfirmed` (bench only) | `◌ Heat call sent · can't confirm`; A70 card after 10 min |
| `on_line_only` (G only, adapter mode, while M20 L1/L2/dynamic is latched) | `◑ Fan call sent to adapter` (Q-A2 wording), with A75 (§4.14). Y1 is never `on_line_only`: cooling is `HELD (R_ADAPTER_CHECK)`. An FB0 build never leaves commissioning in adapter mode (§4.7.1), so it has no normal-operation rendering. |
| `faulted` | `<Channel> unavailable · <fault title>` → E10–E26 per kind (§4.14) |
| `open` | `<Channel> unavailable · <Channel> not connected` (E12–E14 `open`; adapter `Adapter not found`, E24 `open`) |
| `off_confirmed` | — (call word comes from `call`) |
| `off_no_ac` | `⚠ No 24 V detected`; A71 after 60 s (bench). During a ride-through: nothing (display unchanged, §3.7) |
| `settling` | Previous word held (bounded; E16 after `T_SETTLE_MAX`). Two cases keep G's word with `call[G] = CALLING`: the mid-call M20 re-drive (≤ ~0.4 s, U16) and the A75 Reset re-test pause (bounded by `T_RETEST_PAUSE` 1.5 s, not `T_SETTLE_MAX`; the A75 card shows `Retesting the adapter…`, U15) |
| `not_present` | Hidden |

`confirm_scope` (`adapter` / `line`; switched channels confirm at their own
switch) selects only the detail text (§4.0), never a different status word,
except `line` with `on_line_only`.

### 8.5 `power` (§2.4) and `ota` (§2.5)

| `power` | UI |
|---|---|
| `dc_injected` | `Bench power` chip on Home and in Settings › Power |
| `c_ok` | Settings › Power `Powered by C wire` / `Powered by adapter` (per `power_source`) |
| `ride_through` | Display unchanged; afterwards a `power dip` History entry and the Y1 compressor-rest wait (§3.7) |
| `ac_gap{t, source}` (event, any `power`) | No screen change at the event; History `24 V interruption (<source>)`; Y1 `WAITING (R_MIN_OFF)` with the restarted countdown, detail `restarted after a 24 V interruption`; A72 for `trip`, and after more than 3 `gap_latch`/`fb1` gaps in 24 h (§3.7) |
| `shutdown` | Backlight off. A21 published once only if HA was already connected; otherwise at the next boot |
| `dark` | Nothing (no UI possible); A21 at the next boot |
| `brownout` | Nothing; boot screen when the rail returns |

After any of the last three: boot screen `Starting · calls wait for safety
checks`, then Home with Waiting `After restart` and the A21 card (§3.7).

| `ota` | UI (§4.13) |
|---|---|
| `idle` | `Up to date · <ver>` |
| `downloading(pct)` | `Downloading update <pct>%. Calls continue.` |
| `ready_wait_idle` | `Update ready · installs when nothing is waiting` (Details: call, ending call, waiting/held demand other than an A75-only cooling hold, frost, fan overrun, setup or daily self-test) |
| `restarting` | Full-screen `Installing update…` |
| `verifying` | `Checking update…` |
| `rolled_back(ver)` | A30 card `Restored version <ver>` |

### 8.6 Off, frost and safe mode (§2.6)

| State | Home / status line | Alert |
|---|---|---|
| `mode = off`, `frost = disabled` | `Off` | — |
| `mode = off`, `frost = armed` | `Off · frost protection 7°C` (device unit; °C stored, shown in 0.5 °C / 1 °F steps) | — |
| `mode = off`, `frost = active`, W1 `on_confirmed` | `● Off · calling for heat (frost protection)` | A60 |
| `mode = off`, `frost = active`, W1 `on_unconfirmed` (bench only) | `◌ Off · heat call sent (frost protection) · can't confirm` | A60 (+A70 after 10 min) |
| `mode = cool` / `fan`, `frost = active` | Cooling `⏸ Cooling held · frost protection`; fan keeps its word; second line `● Calling for heat (frost protection)` | A60 |
| `control = safe_mode` (any mode, frost included) | `All outputs off · safe mode` | E21 |
| All-scope fault (incl. E10, E26) | `All outputs off · output fault` | the E-code |
| `power` ∈ `shutdown` / `dark` / `brownout` | Dark | A21 |

Safe mode stays all-off: no frost word is ever shown in safe mode or with an
all-scope fault. HA: `hvac_mode off`, `hvac_action heating`, `call_reason
frost` and `binary_sensor.<name>_frost_protection_active` on.

### 8.7 `alerts[]` (§5.4) and `ha_link` (§7.2)

| Field | UI |
|---|---|
| `code`, `kind`, `severity` | Title and fix per §4.14 (kind changes the title, not the code); severity sets amber (info/service/degraded) or red outline (channel/untrustworthy) |
| `started_at` / `cleared_at` | `Since 14:02` / `Resolved 16:40`; before sync `since restart` / `N min ago`, then back-filled |
| A21 `outage = unknown` (`outage_s` null) | `Off for an unknown time` (+ `· clock not set yet` while `time = unknown`) |
| A21 `outage_max_s` set | `Off for up to N min` (rounded up; ≥ 120 min as `up to N h`), updated in place on the same card |
| A21 `outage = combined` (+ reference to the latest A21) | Grouped into the latest A21 card: `Power was lost N times`, `Off for up to N min in total` (§3.7); listed in Details as `included in the total` |
| E22 `kind` | `recheck`: `Adapter re-check needed` (channel scope, amber outline; heat and frost continue); `recheck_all` and the setup failures: red outline, all calls off |
| A75 Reset re-test | No published field yet (§8.9 item 1). Until there is one, the UI shows `Retesting the adapter…` while its own Reset request is open and `out[G] = settling`, and `Retest pending` while the request is open and G or W1 is still calling |
| `acked` | Card collapsed to banner; condition not cleared |
| `report = not_sent` | `Not reported` |
| `report = sent_to_broker` | `Sent · not confirmed by Home Assistant` |
| `report = ha_acknowledged` + `reported_at` | `Reported to Home Assistant at 14:05` |

| `ha_link` | UI |
|---|---|
| `online` | — |
| `lost` | Crossed network icon; §4.9 text |
| `reconnecting` | Network icon redrawn on change only (no continuous animation) |

`ha_ack_pkg = absent`: pairing screen `Home Assistant package: not
installed`; alert cards never show a missing `Reported` as a failure.

### 8.8 HA attributes (§7.4)

- `hvac_action` comes from `call = CALLING`. `call_reason` (demand/frost) is
  mandatory when calling.
- `call_confidence`: `confirmed` on installed units; `unconfirmed` on the bench
  only; `line_only` for the fan call while A75 is latched (and in an FB0
  build, which can't leave adapter setup). HA card descriptions say
  "thermostat call", never equipment state; for `line_only` the HA
  description is `fan call sent to adapter (not confirmed)`. While A75 is
  active `hvac_action` is never `cooling`; the HA card shows `Cooling held
  · adapter self-test failed`.
- A21 attributes: `outage_s` (null until a bound exists), `outage_max_s`
  (upper bound after sync) and `outage: combined` with the reference. HA
  text uses "up to", never an exact duration.
- Diagnostic entities: `power`, `power_source`, `holdup`, `ac`, `time`, `ota`,
  `ha_link`, `ha_ack_pkg`, `control`, and in `c_adapter` the adapter-check
  record (date, result).
- No fan entity, fan mode or fan attribute without G.

### 8.9 UX concerns about control-spec (for hw-firmware/hw-lead; not edited here)

Closed earlier: v2 and v3 items (control-spec v3, v4) and v4 items 1, 5, 6
(control-spec v6). v7 U15–U19 are applied (header list).

v5 items, status against control-spec v7 (lead rulings on UX v5 §8.9):

| # (v5) | Concern | Status |
|---|---|---|
| 1 | A75 retest blocked by the cooling it holds | **Closed** (§2.8, §5.3, U15): `R_ADAPTER_CHECK`-only demand isn't pending; Reset may pause fan-only ≤ 1.5 s. UI in §4.14; the retest status itself is new item 1. |
| 2 | Fan word through the `T_YG_QUIET` re-drive | **Closed** (§2.8, U16): `call[G]` stays `CALLING`, `out = settling`. UI in §4.4, §8.4. |
| 3 | What counts as leaving the step | **Closed** (§2.7, U17). UI in §4.7.1, with a confirm on Back/Home/Lock. |
| 4 | A void stops frost protection | **Closed** (§2.7, U18, U19): adapter-side void keeps W1 and frost; W1-side and fan-with-heat go to setup; A60 never suppressed. UI in §4.7.1. |

Still open (v4 items 3 and 4; control-spec v7 leaves §2.9 unchanged):

- **A21 `combined`:** §2.9 says the earlier A21s are marked `outage:
  combined` "with a reference" to the latest one, but names no field, and
  says nothing about acknowledging a group. UX groups them into one card
  and `[ OK ]` acknowledges the group (§3.7); firmware to name the
  reference field and confirm that acknowledging the latest A21
  acknowledges the ones that point to it (on the device and in HA).
- **`outage_s` vs `outage_max_s`:** §2.9 publishes `outage_s: null` while
  unknown and sets `outage_max_s` after sync, but never says whether
  `outage_s` is ever non-null. UX renders either and never shows an exact
  length; firmware to say whether `outage_s` is retired (always null) or
  means something else.

New in v6:

1. **The A75 retest status isn't published.** U15 has the UI show
   `Retesting the adapter…`, `Retest pending · waits for no call` and a
   "failed to run" result, but no §2 or §5.4 field carries them, so the
   UI can only infer them from its own Reset request and `out[G]`. That
   can't tell "failed" from "couldn't run", can't name what it waits for,
   and HA sees none of it. Proposal: an A75 field `retest` ∈ {`idle`,
   `pending(cause)`, `running`, `failed(t)`, `not_run(t)`}, cause ∈
   {`w1`, `fan_overrun`, `commissioning`, `ride_through`}. §8.7 holds the
   interim rule.
2. **An adapter-side void can block updates for as long as it lasts.**
   `R_RECHECK` holds count as pending for the OTA restart (§2.5 exempts only
   `R_ADAPTER_CHECK`), so in warm weather, or in Fan mode, an update
   waits until an installer runs the re-check. The YG line is idle by
   construction during a void, as it is during A75. UX would prefer the
   same exception for `R_RECHECK`-only holds; if declined, Details already
   names the cause (`Update ready · installs when nothing is waiting`,
   `cooling or fan held · adapter re-check needed`). Lead/firmware decision.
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
| Adapter check | An installer (not the designer) completes the three-step observation check from the screens alone, on a simulated load first; a deliberately swapped Y/G pair on the bench is caught at step 1 and the failure screen is understood |
| A75 retest | On the bench with A75 injected: Reset with cooling held runs at once; Reset in Fan mode pauses the fan ≤ 1.5 s (logic-analyser trace) with the fan word unchanged and `Retesting the adapter…` shown; Reset during a heat call shows `Retest pending · waits for heat call to end` and runs by itself after; a forced pause overrun shows `Retest couldn't run` and the fan is called again |
| Record void | For each hash field and both `Adapter or wiring replaced` answers (firmware screenshots): adapter-side shows the held cooling/fan words and the E22 `recheck` card with heat still calling; thermostat-side (and adapter-side with fan-with-heat on) shows the pre-save warning, setup and `recheck_all`; A60 is raised in both with the room below its limit |
| Leaving the step | Back, Home and Lock during a step ask first and then stop at once; a display timeout, an alert card and a network loss during a step don't stop it (bench, simulated load) |
| Adapter self-test failed | With the FB1 self-test failure injected on the bench (A75): firmware screenshots show `⏸ Cooling held · adapter self-test failed`, `◑ Fan call sent to adapter` in Fan mode, the A75 card, the adapter check refused, and cooling and `●` restored after a passing retest; a mid-call injection goes from `● Calling for cooling` to Held with no `unavailable` or `Not calling` frame; a person reads the A75 card and can say what still works |
| Protective stop | In the adapter check, Stop and `Something else` turn the stepped output off at once on the bench load (logic-analyser trace with the screenshot), the screen reads `Stopped · all outputs off`, and the next attempt shows the compressor-rest countdown |
| Several power cuts | Three power cycles with the network blocked, then the network restored: one grouped A21 card, `unknown` before sync and `up to N min in total` after (firmware screenshots) |
| Clock unset | After a power cycle with the network blocked: no time of day shown anywhere, schedule shown paused, A31 at 10 min, stamps back-filled after the network returns (firmware screenshots) |
| Face temperature | Front face not noticeably warm to touch; numeric limit set with hw-electronics/hw-mechanical together with the sensor self-heating limit |

Sensor accuracy/self-heating, thermal limits and mounting tolerances are
product requirements owned by hw-lead with hw-electronics/hw-mechanical;
UX's part is the last two rows and the mounting-height question (Q3).

---

## Handoffs

- **hw-electronics:** panel/interface (SPI/QSPI with GRAM); backlight
  current and **sensor self-heating at the three brightness levels** (TH2 /
  HD-9), which decides the always-on default (§3.4–3.5); far-field wake
  sensor; hold-up diagnostics (A23/A24 only); FB1 self-test injection on the
  bench so A75 and E24 `selftest` screens can be captured (§9).
- **hw-mechanical:** 2.8" vs 3.5" face, Nest-mark coverage, matte cover,
  recessed service button, sensor tab away from the backlight and processor.
- **hw-firmware:** §8 is checked one-to-one against control-spec v7 §2 and
  §5.4; please answer §8.9 new item 1 (publish the A75 retest status) and
  the two still-open items (A21 `combined` reference field and group
  acknowledgement; whether `outage_s` is ever non-null).
  Fan hidden without G, no compressor timers in the demand profile,
  `call_confidence`/`call_reason`/frost sensor on HA.
- **hw-lead:** Stefan questions Q6, Q11, Q21–Q24 (§7); §8.9 new item 2
  (OTA blocked while an adapter-side void holds cooling or fan) needs a
  ruling.