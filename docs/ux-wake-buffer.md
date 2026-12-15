# Gate 2a UX: screen wake, sleep and the energy buffer (draft v1.21)

> **v1.3 (CR-3, issue #8): radar replaces the PIR.** The PIR is removed
> entirely. Screen wake now comes from the A121 radar's **WAKE** output:
> someone in front, within 0.4–1.5 m, approaching or stopped. Its rules,
> timing, side approach, `unknown` handling and pets are in
> `docs/ux-direction.md` §3.3 (v10.10), which wins where the two differ.
> Elsewhere in this document, read "PIR approach" or "PIR wake" as **radar
> WAKE**. The PIR placement notes in §3.1 and Q-W6 are closed. The rows
> changed here are §1 item 2, §2 DARK, §3.1, §3.3 re-arm and §7.

v1.1: §5.2a answers Q-B4 (dimmer minimum while the backup charges at low
line); Q-W8 added.

v1.2: §8.1 answers the FPC-up window offset (mechanical study 7637895214
on #6). §8 now uses the drawing's active area and pixel pitch. Q-W9 and
Q-W10 added, and two prototype checks.

Issue #6, hw-ux section. Owner: hw-ux. Status: **proposal for hw-lead and
hw-reviewer review**. This is UX direction in words and numbers. It
contains no schematic, firmware or CAD.

**Inputs read (2026-12-11):**

| Input | Where |
|---|---|
| Issue #6: line-draw cap ≤ 3.0 VA (stretch 2.0 VA), energy buffer, screen sleep | issue body |
| Gate 1 UX: §1 legibility, §2 form factor, §3 wake model, §5 touch | `docs/ux-direction.md` v10.9 on `main` @ 0befcca |
| Option E: ESP32-S31 driving the Newhaven NHD-4.0-480480AF-ASXP-CTP over RGB (no panel frame memory), FT5426G touch, EKMC1603111 PIR; 6.87 / 5.76 / 3.61 VA rows; hardware low-line shed; Q-E14, Q-E18, Q-E24 | `docs/parts-selection.md` v0.5 on `hw/g2a-parts` @ 45afacd |
| Touch-latency path estimate 40–80 ms; Q-S31-2 | `docs/firmware-mcu-eval.md` on `fw/g2a-s31-eval` |
| Face 100 / 109 / 101 mm (P35 / P40 / P40U), PIR window (Q-M2, O7), antenna route B | `docs/mechanical-concept.md` v1.1 on `mech/g2a-concept` |

**Evidence types used here:**
- **[est]**: a UX estimate from the datasheet figures above, shown only to give
  the scale. Electronics owns every energy and power number.
- **[proposal]**: a value to tune on the prototype.

Nothing here has been seen on hardware.

---

## 1. Summary of recommendations

1. **Dark is the normal state.**
   - The panel sleeps: backlight off, RGB scan-out stopped, panel in sleep.
   - The touch controller stays in its low-power monitor mode, and the PIR
     stays on.
   - Nothing is lit when nobody is there. That includes the optional
     always-on mode, which is not offered at power-capped sites (§3.5).
2. **Wake sources:**
   - **Touch** always wakes the screen.
   - **Radar approach** (CR-3 WAKE output) wakes it to a read-only glance,
     at most once per 60 s and once per approach, never at night except
     with an alert.
   - Without an approach wake the "read it as you walk up" task fails,
     and guests think a dark unit is dead. The radar takes over that job,
     within 1.5 m.
3. **Timing:**
   - A glance stays lit 15 s with no touch.
   - An interactive session lasts until 30 s after the last touch.
   - Settings and setup screens last until 120 s after the last touch.
   - Each timer starts with a 2 s fade.
4. **Brightness:** the awake through-cover luminance floor is kept: **full
   white ≥ 300 cd/m² measured through the cover**, available whenever the
   buffer is above its UI floor. Lower levels are ambient-scaled (night
   cap) and are never a power measure by themselves.
5. **Buffer sizing:** electronics sizes the buffer for the session profile
   in §4. Its key point:
   - The size is set by the **longest continuous session**, which is
     **3 min at the floor brightness**, not by the daily total.
   - The daily total is small: about 35 min lit per day [proposal]
     (§4.3).
6. **Low buffer degrades in steps, never to a dead UI** (§5):
   - shorter timeouts first;
   - then no PIR wake;
   - then a **minimum sustainable UI** that runs from line power within the
     cap, below the brightness floor and labelled as such.
   - Touch always produces a visible response within 0.3 s.
7. **Q-E24 (dark screen at the low-line shed):**
   - **Acceptable for transients** (seconds), with four conditions (§6).
   - **Not acceptable as a steady state.** With the line cap the shed
     must not hold the screen dark at any steady supply ≥ 17.5 VAC.
8. **Touch latency (Q-S31-2):** touch-to-pixel ≤ 100 ms p95 when lit;
   touch-to-first-frame from dark ≤ 300 ms p95; PIR wake lit before
   arrival (§7).
9. **Face:**
   - **109 mm is acceptable for v1, but not preferred.**
   - Pursue the 101 mm route (P40U: external antenna, mechanical route B).
   - Decide 101 vs 109 with a printed face on the wall at both sites, not
     from a render (§8).
   - **FPC-up panel (§8.1):** the 2.88 mm offset is not acceptable as
     it stands. Centre the visible window on the face by moving the
     module up (it may sit up to 1 mm high, never low). Do not compensate
     with an asymmetric face graphic or by blanking pixels.

---

## 2. What the user sees

| State | Panel | What the user sees | Leaves by |
|---|---|---|---|
| **DARK** | Backlight off, scan-out stopped, panel asleep; CTP monitor mode; radar on (DARK schedule) | Nothing: a plain black glass face | Radar WAKE → GLANCE; touch → ACTIVE |
| **GLANCE** | Lit at the ambient level (§3) | Home, read-only, with any alert banner | 15 s with no touch → fade → DARK; touch → ACTIVE |
| **ACTIVE** | Lit at the ambient level | Any user screen | 30 s after the last touch → Home → DARK |
| **LONG** | Lit | Settings, Wi-Fi/HA pairing, frost, PIN entry, installer setup and wiring check | 120 s after the last touch → DARK. Partial entries are kept for 10 min; the next wake returns to the same step |
| **SAVING** (low buffer, §5) | Reduced | Home with `Saving power` | As §5 |
| **SHED** (low line, §6) | Backlight forced off by hardware | Nothing | Hardware releases and firmware re-lights (§6) |

Rules carried over from Gate 1 (ux-direction §3.1), unchanged:
- The first touch on a dark screen only wakes it.
- Alerts show on every wake.
- A frozen MCU never leaves a stale image lit.
- No sound.

**The fade is the warning.** The screen dims to half over 2 s before going
dark. A touch during the fade restores it and counts as a touch, not a
wake. No countdown is shown.

**No always-visible minimal state (recommendation).**
- An RGB panel without frame memory needs scan-out and backlight to show
  anything, so a "dim clock" costs about the same as the lit panel's
  logic and part of its backlight [est]. That is the wrong place to spend
  a capped budget.
- The PIR gives the same result when someone is actually there.
- **Optional, for Stefan (Q-W1):** a single low-current alarm LED behind
  the chin, lit only while an alarm-class alert is active (for example a
  2 % duty blink). It is not in the baseline. It would need an electronics
  current figure and a mechanical window.

---

## 3. Wake, brightness and timing

### 3.1 Wake sources

| Source | Wakes to | Limits |
|---|---|---|
| **Touch** (CTP INT from monitor mode) | ACTIVE. The waking touch is consumed (it only wakes) | Always, in every state except SHED. In SHED it is queued for nothing: it is discarded (§6) |
| **Radar WAKE** (CR-3; ux-direction §3.3) | GLANCE | Someone within 0.4–1.5 m, approaching or stopped (contract §3.3). At most one per 60 s, and a new wake needs a new approach or a dwell after the window has been empty ≥ 5 s. None at night (ambient below the night threshold) unless an alert other than info is active. None in SAVING level 2 or deeper (§5.1). None while presence is `unknown` (touch only). Settings: `Display › Wake on approach` `On` (default), `Alerts only` or `Off`; `Display › Wake distance` 1.5 m (default) or 1.0 m (admin) |
| **Alert raised** | Nothing by itself. The screen never lights an empty room; the next approach or touch shows it | — |
| **Remote change** (HA, schedule) | Nothing | — |

**Radar placement and range** (contract v0.9-draft §2.1, cr3-radar §3.3):
- The A121 sits behind a flush radome at (+31, −45.1) in the chin. Its
  beam is 53° vertical and 65° horizontal at −3 dB.
- The screen wakes only within 1.5 m, so it is lit as the person arrives.
  Someone walking past at 2–3 m no longer wakes it.
- Side approach, pets and the `unknown` state: see ux-direction §3.3.2–§3.3.4.

**Hallway walk-pasts** are the main energy risk, and the profile budgets for
them (§4). The 60 s limit and night suppression keep them bounded.

### 3.2 Brightness levels

| Level | Through-cover white | Used for | Power to size [est] |
|---|---|---|---|
| **Floor** (bright room) | **≥ 300 cd/m²** | Awake, bright ambient. The capability must exist whenever the buffer is above its UI floor | Size at this level |
| **Ambient-scaled** | Down to about 80 cd/m² as ambient falls | Awake in ordinary indoor light | Lower; electronics may take credit only when measured |
| **Night cap** | About 10–20 cd/m² [proposal] | Awake at night | Small |
| **L_min** (minimum sustainable UI, §5) | **≈ 80 cd/m²** | SAVING level 3 only | Must fit inside the line cap (§5.2) |

- **Why 80 cd/m².** At 2000 lux on the face with a 2 % cover, 7 : 1 primary
  text needs about 77 cd/m² (ux-direction §3.4). So 80 cd/m² is legible
  in a bright room, though not in direct sun.
- **The floor stays as stated.** Q-E14 stands: any LED limit below what
  gives 300 cd/m² through the cover on a minimum-luminance panel breaks it.
- **Floor LED current [est].** Newhaven minimum is 595 cd/m² at 140 mA. An
  assumed 0.9 cover transmission gives **≈ 78 mA LED** at the floor and
  **≈ 21 mA** at L_min.
- The fade to DARK and the wake ramp each take ≤ 150 ms (no flash at full).

### 3.3 Timing (all [proposal]; tune on the prototype)

| Timer | Value | Gate 1 value | Why changed |
|---|---|---|---|
| `T_glance` (PIR, no touch) | **15 s** | 20 s | Enough to read Home and an alert title; saves 25 % per walk-past |
| `T_active` (after the last touch) | **30 s** | 60 s | A setpoint change takes 5–15 s; 30 s covers a pause to think |
| `T_long` (Settings, pairing, setup) | **120 s** | until left | A dead-man timer; entries are kept, so nothing is lost |
| Fade before dark | 2 s to half | — | Warning without a countdown |
| Approach re-arm | 60 s, and a new approach or a dwell after the window was empty ≥ 5 s | 60 s | CR-3: someone or a pet staying in front gets one glance, not one a minute |
| Return to Home | at `T_active` | same | Same |

**Installer setup** is the one long flow. Each step saves on completion, and
the dark screen resumes at the same step. The wiring and equipment checks
keep running while the screen is dark: the check never depends on the
screen (control first, ux-direction §3.1 rule 1).

### 3.4 Panel dark-state requirements (for electronics and firmware)

- **Backlight:** off, at 0 mA.
- **Panel:** in sleep (ST7701 sleep-in). The RGB pixel clock and PSRAM
  scan-out are stopped.
- **Touch:** the FT5426G is in monitor mode, with INT wired to a
  wake-capable GPIO.
- **Radar (CR-3):** `RADAR_WAKE` is latched by the companion (≥ 40 ms, until acked) and read at the 10 ms status poll (contract §1.2). The UX need is only the §7 latency.
- **Dark draw:** these four drive the dark-state draw. Electronics states
  the figures (the CTP monitor and radar DARK-schedule currents are not in the 3.61 VA
  row's breakdown).
- **Wake path:**
  1. panel sleep-out (the ST7701 needs about 120 ms [datasheet value to be
     confirmed]);
  2. draw the first frame from current state;
  3. then the backlight comes on.
- Firmware never lights the backlight before a fresh frame (Gate 1 rule
  kept).

### 3.5 Always-on

- Gate 1 offered `Display › Always on` (Off / Daytime / Always).
- **At a power-capped install it is hidden.** That is every install until
  electronics shows the cap leaves headroom for it.
- If a future install has headroom, it returns as an admin setting at the
  night-cap level only, and is shown with its line-draw cost.
- Default **Off** everywhere.

---

## 4. Session profile for sizing the buffer

This replaces the issue's placeholder (2 min × 20 sessions, 10 min
continuous). Electronics sizes against **design points A–D**; §4.3 shows
the scale only.

### 4.1 Session types

| Type | Lit time each | Level to size at | Per day (typical) |
|---|---|---|---|
| **G** Glance (PIR, no touch) | 15 s + 2 s fade + ≈ 0.3 s wake | Floor | 60 (busy hallway; the 60 s limit caps it) |
| **I** Interactive (setpoint, mode, fan) | 45 s (≈ 15 s of use + 30 s) | Floor | 20 |
| **L** Long (Settings, pairing, frost, alerts reading) | 3 min continuous | Floor | 2 |
| **S** Installer setup | 15 min, steps separated by short darks | Floor for the first 3 min, then may degrade (§5) | Rare (commissioning, repairs) |

### 4.2 Design points

| # | Requirement on the buffer | Must / should |
|---|---|---|
| **A** | From **Full**, one L session (3 min continuous at the floor) ends with the buffer **above Low** (§5.1). No degradation is visible | **Must** |
| **B** | **Busy hour** (12 G + 4 I + 1 L within 60 min), repeated three times a day with normal days between, never reaches Low | **Must** |
| **C** | **Recharge** from the UI floor to Full within **30 min** of dark, within the line cap, without delaying a call or an alert | **Must** |
| **D** | Installer setup S (15 min) completes. The first 3 min are at the floor; after that the UI may step down to SAVING levels 1–3, and the minimum sustainable UI must carry the rest indefinitely | **Must** (degraded is acceptable) |
| E | A 10 min continuous session at the floor with no degradation | Should; report the brightness that 10 min can sustain |

**What sets the size:** design point A, the longest continuous session. Daily
energy is not the limit: recharge (C) between sessions is easy at a few
hundred mW of headroom.

### 4.3 Scale [est; electronics replaces every number]

- **Awake power over dark, at the floor:** ≈ 0.8–1.0 W rail. This is
  ≈ 0.53 W of LED, ≈ 0.25 W of panel logic and touch, plus the MCU's
  scan-out delta (not known).
- **Per-session energy:** G ≈ 15 J, I ≈ 40 J, L ≈ 160 J. A 10 min session
  is ≈ 540 J.
- **Usable UI energy for design point A:** ≈ 220–250 J above the UI floor.
  That is **in addition to** the Gate 1 hold-up reserve, which the UI
  never touches.
- **Daily lit time:** 60 G + 20 I + 2 L ≈ 35 min, or ≈ 2 kJ/day. That is
  ≈ 25 mW averaged over the day.
- **Busy hour:** ≈ 0.5 kJ, ≈ 0.14 W averaged over the hour.

---

## 5. Low buffer: degrade in steps, never a dead UI

### 5.1 Levels

The buffer thresholds are expressed as **seconds of awake time at the floor
left above the UI floor**, so electronics can set the energy and UX keeps
the meaning. Values are [proposal].

| Level | Threshold | What changes | What the user sees |
|---|---|---|---|
| **Full / OK** | > 120 s | Nothing | Normal |
| **1 · Low** | ≤ 120 s | `T_glance` 8 s, `T_active` 15 s, `T_long` 60 s; ambient-scaled brightness is not raised above what the ambient needs; the floor is still available | Nothing on Home. Settings › Power: `Power reserve low · saving` |
| **2 · Very low** | ≤ 45 s | **No PIR wake** (touch only); `T_active` 10 s. The floor is still available | Home chip `◐ Saving power` (bottom band, info style, not amber) |
| **3 · Minimum UI** | ≤ 10 s (the UI floor) | Brightness **L_min (≈ 80 cd/m²)**, below the floor (the one exception, §5.2); touch wakes only a static Home with setpoint `−`/`+`, Mode and Fan; Settings shows `Screen is saving power · changes are still saved` and stays usable; 10 s timeout | `◐ Saving power · screen dimmed` |
| **Recovering** | back above Low + 30 s of hysteresis | Normal timers return | Chip clears; nothing is announced |

- **Calls and alerts are never delayed** by any level. The buffer is a UI
  budget, not a control input.
- **The UI floor is above the hold-up reserve.** The UI never draws on the
  reserve; the Gate 1 guarantees (outputs off, persist, ≥ 25 % reserve)
  are untouched.
- **A session already in progress** at a level change stays lit. It only
  dims or shortens, never cuts to dark mid-use, except for a shed (§6).

### 5.2 The minimum sustainable UI (the "never dead" contract)

- **Need.** When the buffer is at the UI floor, a touch must still give a
  readable, usable Home. **Requirement for electronics:** the line cap
  minus the dark-state draw leaves enough headroom to run the panel
  logic, touch, scan-out and the backlight at L_min **continuously from
  the line**, with the buffer neither charging nor discharging.
- **Scale [est].** About 0.4–0.6 W rail: ≈ 0.14 W LED, ≈ 0.25 W panel and
  touch, and the MCU delta.
- **Fallback if headroom is short.** If electronics shows the cap cannot
  carry L_min, the fallback is a **protected UI slice**: a small part of
  the buffer, above the hold-up reserve, kept for touch wakes only. It
  must allow at least 20 × 10 s at L_min (about 1–1.5 kJ [est]). If even
  that is not possible, UX needs to know before the cap is frozen. A
  touch that gives no visible response fails the requirement.
- **Below the floor.** L_min is the only place the UI goes below the
  300 cd/m² floor. It is labelled. It is legible indoors (§3.2) but not
  in sun.
  - **Question for the lead and the reviewer:** is this exception
    accepted? The alternative at the UI floor is a dark screen.

### 5.2a Backup charging at low line (Q-B4, lead ruling 7637749006)

**Situation.** At a steady 17.5 VAC, while the hold-up cell is not yet
ready after an outage, the line can't carry the full L_min. Firmware caps
the LED at:
- **≤ 0.78 × L_min**, about **62 cd/m²**;
- **≤ 0.56 × L_min**, about **45 cd/m²**, while Wi-Fi TX runs at its 5 %
  airtime.

The cap lifts when the cell is ready.

**UX answer: accepted, on the conditions below.**

**Legibility [calculated].** With a 2 % cover the reflected luminance is
E × 0.02 / π, about 12.7 cd/m² at 2000 lux. White-on-black contrast is then:

| Level | 500 lux (typical hallway) | 1000 lux | 2000 lux (bright, not sun) |
|---|---|---|---|
| 80 cd/m² (L_min) | 26 : 1 | 13.6 : 1 | 7.3 : 1 |
| **62 cd/m² (0.78×)** | 20 : 1 | 10.7 : 1 | **5.9 : 1** |
| **45 cd/m² (0.56×)** | 15 : 1 | 8.0 : 1 | **4.5 : 1** |
| **40 cd/m² (L5 rev 7, §6.1.4)** | 13.6 : 1 | 7.3 : 1 | **4.1 : 1** |

Both levels stay legible indoors, but 45 cd/m² is only marginal in a bright
room (4.5 : 1, below the 7 : 1 primary target). That is acceptable only
because the state is short and labelled. The figures ignore the panel's own
black level, so they are upper bounds; bench check L_min in §11.

**Conditions:**

1. **Time-bounded.**
   - Electronics states the worst-case duration at 17.5 VAC.
   - UX accepts **≤ 30 min**.
   - If the duration is over 60 min, it comes back to UX. Between 30 and
     60 min the lead decides.
2. **Never dark from this cause** (lead ruling). Touch always gives a frame
   within 300 ms (§7).
3. **No visible pumping.** The backlight must not step between 0.78× and
   0.56× with each radio burst.
   - Firmware holds one level for the whole lit session. The preferred
     level is 0.56× whenever TX may run while lit, or firmware defers
     non-urgent TX while lit.
   - Any change ramps over ≥ 1 s, at most once per 10 s.
   - Alerts and HA reports are never delayed to keep the level.
4. **High-contrast rendering** while the cap is on:
   - primary text pure white on black;
   - secondary text raised from grey to white;
   - no gradients or thin weights.
   - The glance and primary tiers are unchanged in size.
5. **Applies only to its cause.** At normal line, or once the cell is
   ready, the floor returns at once.
   - If the buffer is also low (§5.1), the lower of the two brightness
     limits applies.
   - The label shows the cause that dims the screen more (if equal, this
     one).

**What the UI shows.**
- **Home chip** (bottom band, info style, not amber, never an alert or a
  push): `◐ Screen dimmed · power backup charging`.
- **Details** (tap the chip): `After a power cut the thermostat recharges
  its power backup first. The screen is dimmer until it's ready (usually
  under N min). Heating and cooling are not affected.` N comes from
  electronics' worst case, rounded up.
- **Settings › Power:** the `Power backup` row reads `charging · screen
  dimmed`.
- **HA:**
  - `display_state = limited`, with attribute `limit_reason =
    backup_charging`;
  - diagnostic only, no alert.
  - If the state outlasts the stated worst case, raise A7 `Power backup
    needs service` (`not charging`) as today. No new code.

**What is suppressed** while the cap is on (each item shortens the state by
not spending line power):

| Suppressed | Why |
|---|---|
| PIR approach wake (touch still wakes) | Walk-pasts would slow the recharge |
| Ambient brightness raise above the cap | Not available |
| Always-on (where enabled) | Line headroom |
| Timers: `T_active` 15 s, `T_long` 60 s (entries kept, as §3.3) | Shorter lit time |
| Animations and the 2 s fade (the screen cuts to dark after a 0.5 s fade) | Fewer redraws |

**Not suppressed:**
- `−`/`+`, Mode, Fan, alerts and their details, Settings, installer setup;
- alerts shown on every wake;
- the A4 `Power was lost` card.

### 5.3 HA and diagnostics

- **New diagnostic entities** (names for firmware to set):
  - `display_state`: `dark`, `glance`, `active`, `saving`, `limited`
    (§5.2a), `shed`.
  - `ui_reserve`: `ok`, `low`, `very_low`, `minimum`.
  - Both are diagnostic only; no alert.
- **Warning alert, proposed:** if `ui_reserve` reaches `minimum` more than
  3 times in 24 h, raise `Screen power reserve often low` (warning, not
  pushed). The line-2 text points to Settings › Power. Firmware assigns
  the code.
- **Power screen** (ux-direction §4.12) gains a row: `Screen reserve: ready
  / low / saving / minimum`.

---

## 6. Q-E24: dark screen when the hardware low-line shed acts

**What happens** (parts-selection §14.4.2):
- Below V_bus ≈ 18.0 V (band 16.95–19.05 V) the hardware shed forces the
  backlight off and pauses charging.
- It is latched until firmware re-enables with LL_OK = 1, and it is the
  reset default.
- On the dcea504 load it could act below about 21–22 VAC under a heavy load.

**Answer:**
- **Acceptable as a transient protective action** (a sag of seconds, and
  every boot until firmware clears it), on four conditions.
- **Not acceptable as a steady state.** A weak transformer that keeps the
  screen dark makes the thermostat unusable.

**Conditions:**

1. **It must not act at any steady supply ≥ 17.5 VAC with the new line
   cap.**
   - With the draw capped, the bus load no longer rises with the
     backlight, so this should hold by design.
   - Electronics to confirm with the cap in the model.
   - If the buffer feeds the backlight, the shed should only pause
     charging and leave the backlight on from the buffer. It should force
     the backlight off only when the buffer is also at the UI floor.
     *Preferred; electronics to judge.*
2. **No blind input.**
   - Touches during a shed are discarded, never queued.
   - A session in progress returns to the same screen when the shed ends,
     with nothing changed.
3. **Re-light at once.**
   - Firmware re-enables within 0.5 s of LL_OK = 1 if a session is open,
     or if a touch or PIR wake arrived during the shed.
   - Afterwards the screen shows an info line: `Screen was off · 24 V was
     low` (Details: time and length).
4. **Visible elsewhere.**
   - HA `display_state = shed` while it lasts.
   - A shed longer than 10 s, or more than 3 in 24 h, raises the existing
     24 V-low path (A6 `24 V low · Check the C wire`) rather than a new
     code.
   - The shed is logged with its time and length.

**Boot:** the shed is the reset default, which is consistent with the Gate 1
rule that the screen stays dark until a fresh frame is drawn. The "about
2–3 s dark at power-up" wording (ux-direction §5) covers it if firmware
clears the shed at the first frame.

### 6.1 FW-UI-LOCK: display locked by a branch or low-line fault (v1.4)

**Source.** H-VA-FAULT plan rev 2, §2.6 and §3.5 (`docs/cr3-va-fault-plan.md`
on hw/cr3-radar @ 3e8e12a; #8 7681792735).

**When it locks.** On (a) a failed DU8 retry, (b) a repeated quick shed, or
(c) a branch over-current (OC_OK = 0). The backlight and the radar go off
≤ 1.47 s after onset.

**What stays alive.**
- Thermostat control.
- The touch controller and the panel logic, which are on VBUCK, not
  gated.
- HA.

**Unlock.** One trial at the next wake after ≥ 30 s of SHED = 0. The light
comes up 0.46–1.19 s later. Each re-lock within 2 s doubles the hold-off,
up to 1 h.

**UX answer: acceptable as a protective fault mode,** like Q-E24. A
display fault must never stop heating, and in the plan it doesn't. It is
acceptable on these conditions:

1. **What the user sees.**
   - The face goes black, the same as asleep. A session in progress is
     cut, which is the only allowed exception to "never cut mid-use",
     as for SHED.
   - Every committed change is kept, and nothing half-entered is
     applied.
   - The wall light (§9 of ux-id-futuristic) is off while locked.
2. **Touch while locked.**
   - Touches are discarded, never queued, and they never change a
     setting.
   - **Touch is the wake source for the unlock trial,** because the
     radar is off. A touch during the hold-off doesn't extend it.
   - After a successful trial, the screen opens on **Home** and the
     waking-touch rule applies: the 300 ms window starts at the first
     visible frame.
   - Approach does nothing, because presence is unknown.
3. **After a trial succeeds, show the cause once:**
   - (a)/(b), low line: info, `Screen was off · 24 V was low`. This is
     the same text and path as the Q-E24 shed. ≥ 3 locks in 24 h raise
     A6 `24 V low · Check the C wire`.
   - (c), over-current: an alert (amber, kept in Alerts until
     acknowledged), `Display power fault · Screen may switch off ·
     Heating and cooling still work`. Details: the time, the count and
     "Have the thermostat checked if this repeats".
   - "Thermostat control was unaffected" is stated only if firmware has
     confirmed it. Never claim that a heat call ran if it was blocked
     (XC_BLOCKED_INH is shown as itself).
4. **Home Assistant (the fallback UI while it is dark):**
   - **HA must distinguish the cause,** so nobody replaces a good display
     for a weak supply.
   - `binary_sensor.<dev>_display_fault` (problem) is on while locked.
     Attributes:
     - `cause`: `low_line` (a/b) or `display_overcurrent` (c);
     - `since`;
     - `next_trial_after`;
     - `locks_24h`.
   - `display_state = locked`, alongside the existing `shed`.
   - Presence is `unknown`, never `away`, as for RADAR_FAULT.
   - The climate entity keeps working, and HA remains a full control
     path.
   - **A repair or notification is raised** for any (c) lock, or for a
     lock lasting > 10 min. Text:
     - (c): `Thermostat screen switched off by a display power fault.
       Heating and cooling still work; use Home Assistant to change
       settings.`
     - low line: `Thermostat screen switched off because 24 V is low.
       Check the transformer and C wire.`
   - It is logged with the time, cause and length. Delivery is best
     effort, like every HA event.
5. **Recovery a person can do without HA.**
   - A **power cycle** (lift the body off the plate and refit it, or
     switch the breaker) must give **one immediate trial**. The hold-off
     and the doubling are **not persisted across a reboot**. The counters
     are persisted for diagnostics only.
   - Rule (c) still locks at once if the fault is real. That is correct,
     and the HA repair explains it.
6. **The hold-off resets.** After 10 min unlocked with no re-lock, the
   hold-off goes back to 30 s. A single bad hour must not leave a
   1 h dark wait for good.

**Weak-line case (no fault, 17.5 VAC corners).** Rules (a)/(b) can lock
there. The screen is already ~84 % shed in those corners, so the lock adds
little. Condition 3's low-line wording and A6 carry the message, and heat
blocking shows as XC_BLOCKED_INH. That is acceptable on the same terms as
Q-E24: a transient protective action, not a steady state. A steady weak
line is already the A6 path.

**State rows (ux-direction §4, to add at the next ux-direction apply):**

| State | Meaning | On device | HA |
|---|---|---|---|
| **Display locked: low line** | FW-UI-LOCK (a)/(b) | Dark. After a trial: info `Screen was off · 24 V was low` | `display_state = locked`, `display_fault` with cause `low_line` |
| **Display locked: power fault** | FW-UI-LOCK (c) | Dark. After a trial: alert `Display power fault · Screen may switch off · Heating and cooling still work` | `display_state = locked`, `display_fault` with cause `display_overcurrent`, plus a repair |

#### 6.1.1 FW-UI-LOCK rev 3 (v1.5): READY / ARMING / LOCKED / STUCK_OFF, starve

**Source.** H-VA-FAULT plan rev 3, §2.6, §3.6 and §6
(`docs/cr3-va-fault-plan.md` on hw/cr3-radar @ f0c03bf; #8 7682865934).
Lead rulings accepted: only a cold power-up (POR) gets the immediate
trial; a touch is the unlock trigger.

**UX decision: RETURNED.** The state machine is sound for heating. These
items are needed before apply; they're the UX conditions for rev 3 and
add to conditions 1–6 above.

7. **No permanent dark from the re-enable cap.** "≤ 4 releases, then
   LOCKED until POR" can leave a working thermostat dark for weeks, and
   only a power cycle fixes it. That breaks condition 6 and "never a dead
   UI".
   - Define the session the lock counters belong to. DU1 is the degraded
     awake session, which ends when the screen sleeps, so it can't hold a
     count across locks as written.
   - STUCK_OFF trials don't use the cap. They're already rate-limited by
     the 30 s hold-off and a touch, and they draw from the store only as
     STARVE counts it.
   - The count resets with the hold-off (condition 6: 10 min in READY
     with no counted lock).
   - If the lead keeps "until POR" for the hung-firmware case, then when
     it is reached: HA cause `retry_limit`, an immediate repair `Thermostat
     screen is off until it is restarted. Turn the thermostat's power
     off for at least 10 s (breaker or transformer), or remove it from
     the wall plate for at least 10 s. Heating and
     cooling still work.` Touches stay discarded.
8. **A user's power cycle must be a POR.** Condition 5 depends on it. If
   the store or hold-up cell keeps the RTC domain alive, the RTC lock state
   survives. Electronics states the minimum off time for a guaranteed
   POR (body off the plate, or the breaker). The HA repair text uses that
   time (v1.6: ≥ 4.3 s guaranteed, about 6.5 s with hung firmware;
   the text says 10 s, see §6.1.2).
9. **STARVE never trips in legal operation.** Show that a normal awake
   session never reaches 50 ms of SHED = 0 store draw, then add the
   result as an IL5 "no nuisance" bench row (0 starve locks). Cover:
   - the Mercer Island buffered wake (power stealing, store feeding the
     awake session by design);
   - the Q-B4 backup-charging cap;
   - P-QB4 DU1–DU10;
   - DU5 late-ready;
   - first light after power-up.
   If a legal case can reach it, the design is wrong, not the user's
   wiring.
10. **Messages and HA for the two new causes.** One
    `binary_sensor.<dev>_display_fault`, with one `cause` enum:
    `low_line`, `display_overcurrent`, `branch_not_ready`, `starve`
    (and `retry_limit` if item 7 keeps it). Firmware's internal flags
    map onto it (UI_BRANCH_FAULT, UI_OC_FAULT, UI_SHED_PERSIST,
    UI_BR_NOT_READY). `UI_LOCK_FAIL` is not a display fault: the screen
    may still be lit. It's a separate diagnostic with its own repair,
    `Thermostat screen protection circuit fault. Have the thermostat
    checked.`

| Cause | On device, after a successful trial | HA repair |
|---|---|---|
| `branch_not_ready` (STUCK_OFF) | Alert, same as (c): `Display power fault · Screen may switch off · Heating and cooling still work` | On the 2nd STUCK_OFF in a row, or > 10 min: `Thermostat screen could not power on (display power circuit). Heating and cooling still work; use Home Assistant to change settings.` |
| `starve` | Info: `Screen was off · power supply was weak`. ≥ 3 in 24 h: the same alert as (c) | ≥ 3 in 24 h, or > 10 min: `Thermostat screen switched off to protect its power supply. Heating and cooling still work. Check the transformer and C wire; have the thermostat checked if this repeats.` |

For `branch_not_ready`, HA also gets `next_trial_after`. STUCK_OFF
doesn't double the hold-off, so the attribute stays at the 30 s cadence.

11. **ARMING is invisible, and touches are discarded.**
    - The first touch after the hold-off starts ARMING and nothing else.
    - Further touches during ARMING (≤ T_ARM; 1.35 s from rev 7, §6.1.4) are discarded and don't
      restart it.
    - The backlight comes up only at READY, on a complete Home frame.
    - This trial path is the one labelled exception to the §7 dark-touch
      target (≤ 300 ms): it can take up to T_ARM (1.35 s from rev 7) + the
      first frame. Normal wakes keep §7.

**State rows to add (ux-direction §4, next apply):**

| State | Meaning | On device | HA |
|---|---|---|---|
| **Display locked: not ready** | STUCK_OFF (ARMING timeout) | Dark. After a later successful trial: the power-fault alert | `display_fault`, cause `branch_not_ready`; repair per item 10 |
| **Display locked: supply weak** | FW-UI-STARVE cap (s) | Dark. After a trial: info `Screen was off · power supply was weak` | `display_fault`, cause `starve`; repair per item 10 |

#### 6.1.2 FW-UI-LOCK rev 4 (v1.6): re-review

**Source.** H-VA-FAULT plan rev 4, §0.2, §2.6.2, §2.6.4, §2.6.5 and §6
(`docs/cr3-va-fault-plan.md` on hw/cr3-radar @ fa7e821; #8 7684289335).
Text only.

**UX decision: APPROVED.** Items 7–11 are met:

| Item | Rev 4 | Result |
|---|---|---|
| 7 Counters | Per lock episode, in RTC with a CRC. Only READY read-back trips (c) count; STUCK_OFF and ARMING timeouts never do. Reset after 10 continuous minutes in READY; a screen sleep doesn't reset it. 4 trips → `retry_limit`, locked until a cold start, immediate repair | Met |
| 8 Cold start | POR reset reason; ≥ 4.3 s off with live firmware, about 6.5 s hung [E]. A shorter ride-through doesn't clear it | Met |
| 9 STARVE no-nuisance | STARVE is active only in DU1. Legal radio and paced radar are excused (LEGAL-RF with an overrun check); DU5, DU7 and first light have BL_EN low; plus an IL5 no-nuisance row (0 locks). The rev 3 nuisance case is disclosed | Met |
| 10 Causes and HA | One `display_fault` with the five causes, mapped from the firmware flags. UI_LOCK_FAIL is separate | Met |
| 11 ARMING | First touch starts ARMING only; later touches discarded; light only at READY on a full Home frame; DU8 labels the ≤ 1.30 s + one frame exception | Met |

**F-R4-6 (low_line and starve don't count toward `retry_limit`):
confirmed.**
- low_line is the supply, not the device. Counting it would leave a
  thermostat on a weak transformer dark until someone power-cycles it,
  and a power cycle doesn't fix a weak line. The A6 path and the low_line
  repair already carry it.
- starve has its own cap per DU1 session, and its trials are paced by
  the user's touch after the 30 s hold-off. The ≥ 3 in 24 h escalation
  to an alert and repair reports a recurring cause.

**Power-cycle repair text: confirmed at 10 s.** That's more than 2 × the
guaranteed 4.3 s and 1.5 × the hung-firmware 6.5 s [E], and it's easy to
count. The text names both ways (power off, or body off the plate),
because the hold-up cell is in the body and collapses either way:

> Thermostat screen is off until it is restarted. Turn the thermostat's
> power off for at least 10 s (breaker or transformer), or remove it from
> the wall plate for at least 10 s. Heating and cooling still work.

At Sun Peaks, one transformer feeds five thermostats. Removing the
body from the plate is the better instruction there, since it cycles
only the one unit.

**Apply-time nits (no re-review):**
1. **A warm reset with an invalid RTC CRC** goes to LOCKED (counter
   = 3) with no cause. Report `display_state = locked` and
   `display_fault` with cause `branch_not_ready`, so HA isn't silent
   during the hold-off.
2. **The cause message after a cold start.** The hold-off isn't kept
   across a POR (condition 5), but the last lock cause should be. Keep
   it in flash with the diagnostic counters, so the first successful
   trial after a `retry_limit` power cycle shows the power-fault alert
   once (condition 2).

#### 6.1.3 FW-UI-LOCK rev 5 (v1.7): confirmations

Plan rev 5 at hw/cr3-radar @ 1d4b524 (§0.2, §2.6.2, §2.6.4, §7), text
only. The user-facing behaviour is unchanged from rev 4. Nit 1 from
§6.1.2 is applied in the plan (an invalid RTC CRC reports
`branch_not_ready`).

- **F-R5-2, a poll-gap drop while READY: confirmed.** An OC_OK drop seen
  more than 20 ms after the previous valid poll may be a forced
  POLL_ALLOW, not proof of over-current. Going to STUCK_OFF with cause
  `branch_not_ready`, uncounted, with the 30 s hold-off plus touch and no
  doubling, is the right call. Reporting "not ready" is more honest than
  an over-current lock the hardware didn't prove. Repeated firmware stalls
  still surface: the HA repair fires on the 2nd `branch_not_ready` in a
  row or after > 10 min (§6.1.1 cause table).
- **F-R5-4, the ledgers reset only at a new DU1 session: confirmed.** A
  second starve lock in the same session stays dark until the screen
  sleeps, and the next wake starts a new session. This is bounded and
  safe: the screen is already dark, heating, cooling and the protection
  timers are unaffected, and HA reports the state throughout. The starve
  info message still shows after the next successful trial. The
  escalation at 3 or more in 24 h is unchanged. Resetting at a supply
  recovery or unlock would allow a draw-lock-recover loop inside one
  session, which is worse for the user.
- **F-R5-3, the 100 ms LEGAL-RF cap: acceptable from the UX side, on one
  condition.** A starve lock caused only by legal radio or radar draw is
  a nuisance lock: a dark screen in a normal session. The existing IL5
  (viii) stop condition (any starve lock in a legal scenario) must stay a
  **gate stop**, not a disclosed limitation. If P-QB4 shows steady
  in-window store draw, budget legal radio draw in DU6 (the lead's
  question) rather than accept the lock. Which of the two to choose is
  the lead's call. UX needs only the no-nuisance result.

No new state rows or messages.

#### 6.1.4 H-VA-FAULT rev 7 margin options D2 and A1 (v1.8)

Source: #8 7687782643 (electronics options) and 7687792756 (lead
rulings); contract DU1 and parts-selection L5 on hw/cr3-radar @ 61537a2.
Text only.

**What L5 is.** L5 is the degraded UI session (DU1): the screen is awake,
the store is at or below V_RES and **the line still carries the LED**.
It is not AC loss: when the 24 V is gone the backlight goes off at once
(ux-direction §3.6), and the hold-up cell never feeds the UI. Contract
and firmware text should say "degraded session", not "hold-up".

**D2, L5 backlight 45 → 40 cd/m²: accepted.** Contrast with a 2 % cover,
ignoring panel black, so these are upper bounds:

| Ambient on the face | 45 cd/m² | 40 cd/m² | Primary target 7 : 1 |
|---|---|---|---|
| 500 lux (hallway) | 15 : 1 | 13.6 : 1 | met |
| 1000 lux | 8.0 : 1 | 7.3 : 1 | still met |
| 2000 lux (bright, not sun) | 4.5 : 1 | 4.1 : 1 | below, as at 45 |
| Direct sun | not legible | not legible | the labelled L_min exception already covers this |

- **Day.** 7 : 1 holds up to about 1000 lux, which covers ordinary MI and
  SP hallway light. Only the bright-room case drops, from 4.5 to 4.1 : 1;
  the large glance numerals stay above 3 : 1 there. An 11 % step is hard
  to notice between sessions, and the level is fixed within a session.
- **Night.** No issue. 40 is still above the night cap (10–20 cd/m²), so
  it is readable and slightly less glaring than 45. Optional, not a
  condition: a lower LED draw only adds DU6 margin, so firmware may use
  min(40, night cap) when the ALS is dark at session entry, keeping one
  level per session.
- The §5.2a conditions still apply unchanged: labelled, time-bounded, one
  fixed level with no pumping, high-contrast rendering, alerts and HA
  reports never deferred, never dark from this cause.
- **Bench:** the §11 L_min row adds 40 cd/m² (Home legible at 0.5 m at
  2000 lux; glance value at 1.5 m at 1000 lux).

**A1, T_ARM 1.30 → 1.35 s: accepted.** FW-UI-LOCK condition 11 still
holds:
- ARMING is invisible, later touches are discarded, and the light comes
  up only at READY on a complete Home frame;
- the trial path stays the one labelled exception to §7, now ≤ 1.35 s +
  one frame (about 1.4 s), and STUCK_OFF is declared 50 ms later;
- 50 ms on about 1.4 s is not perceptible. The path is reached only after
  a lock and a hold-off of 30 s or more, and touches during ARMING can't
  act twice;
- normal wakes keep ≤ 300 ms.

DU8 and the ux-direction §4 row should say "≤ T_ARM + one frame" rather
than a number, so a later constant change needs no UX text edit.

No new state rows or messages.

#### 6.1.5 H-VA-FAULT rev 7 F-R7-1: backlight after an AC dip (v1.9)

Source: plan rev 7, `docs/cr3-va-fault-plan.md` §2.6.2 (SUPPLY_WAIT),
§6 and §7 on hw/cr3-radar @ ed7cf8a; #8 7690320263. Text only.

**What changes.** During a ridden-through AC dip the backlight is already
off at once (ux-direction §3.6, `lost`). In rev 7 it comes back
≤ T_ARM + one frame (about 1.4 s) after the AC returns, instead of at
once, through SUPPLY_WAIT → auto-ARMING. That is uncounted, needs no
touch and shows no lock message. More than 10 entries in 10 min send the
display to STUCK_OFF.

**Accepted in principle.** The screen is already dark through the dip, so
the user sees only about 1.4 s more dark time. That is less than the
watchdog restart a longer outage already causes (≈ 2 s). No lock message
is right: this isn't a display fault. The §3.6 dip handling stays as it is:
the next-wake `◔ Waiting · … (after power dip)` line, `last_dip` and
`dips_24h`, and A5 above 3 in 24 h. The 10-in-10-min limit is acceptable.

**UX decision: RETURNED** for two items (blockers) and one nit:

1. **(Blocker) Cause of the 10-in-10-min STUCK_OFF.** Rev 7 reports
   `branch_not_ready`, whose HA repair says "could not power on (display
   power circuit)". When the dips are real, that sends the user to the
   thermostat instead of the transformer or wiring. Rule:
   - if every SUPPLY_WAIT entry in the window saw a real supply loss
     (MODE = 1 or SUP_OK = 0 observed), report cause **`low_line`**. On the
     device, after the next trial: info `Screen was off · 24 V kept
     dropping out`. A5 already covers the dips;
   - if any entry had no supply loss observed (the U134A or U135 fault
     cases), report **`branch_not_ready`** with the existing repair.
   - Recovery is unchanged: the 30 s hold-off plus touch, not counted.
2. **(Blocker) No wake from AC return alone.** Auto-ARMING may restore
   the backlight only if the awake session is still live at the return:
   the sleep timeout has not expired, counting the dark time. Otherwise the
   branch re-arms with the backlight off, or stays off until the next wake,
   whichever firmware prefers. Either way the screen must never light by
   itself after a dip at night or in an empty room. Add an IL10 case: a dip
   with the screen asleep, and a dip that outlasts the session timeout.
3. **(Nit) Return state.** Touches during SUPPLY_WAIT and auto-ARMING are
   discarded and never act on the hidden frame (as condition 11). The light
   returns on the screen the user was on, with any unsaved edit kept, if
   the session is still live. It returns on Home only if the session
   ended. Say so in DU8.

**State row (ux-direction §4, next apply):**

| State | Meaning | On device | HA |
|---|---|---|---|
| **Display returning after a power dip** | SUPPLY_WAIT → auto-ARMING | Dark ≤ T_ARM + one frame after the AC returns, then the same screen if the session is live; no message (the §3.6 dip line shows on the next wake) | `display_state` unchanged (not a fault); `last_dip` / `dips_24h` as today |

#### 6.1.6 H-VA-FAULT rev 8: SUPPLY_WAIT re-check (v1.10)

Source: plan rev 8, `docs/cr3-va-fault-plan.md` §0, §2.6.2 and §6–§7 on
hw/cr3-radar @ 9f6acbc; #8 7692797641. Text only.

**UX decision: APPROVED.**

| Item | Rev 8 | Result |
|---|---|---|
| B1 cause | A 10-in-10-min run reports `low_line` ("Screen was off · 24 V kept dropping out") if any entry was witnessed by SUPPLY_SEEN. `branch_not_ready` only if none was, and for unwitnessed drops with no P3 overlap. Hold-off plus touch, not counted | Met |
| B2 no self-wake | Awake state and t_sleep are recorded at entry. The branch always re-arms (radar), but the backlight rises at READY only if the screen was awake and now < t_sleep. Otherwise it stays dark, the session ends and the next wake goes to Home. IL10 (c)–(e) | Met |
| Nit, return state | Touches are discarded while dark. The same screen with edits kept if the session is live, otherwise Home. Recorded for DU8 | Met |

**F-R8-4: both rules confirmed.**
- **(a) T_SW_MAX 5 s.** With AC back (MODE = 0, SHED = 0) but SUPPLY_SEEN
  still 1 for 5 s, the cause is inside the device: the V_SYS supervisor or a
  stuck U136. So `branch_not_ready` (have it checked) is the right message,
  not the 24 V one. Five seconds is long enough to ride out a slow
  supervisor recovery and short enough that an awake user isn't left with a
  dark screen and no explanation. Recovery is the usual hold-off plus touch.
- **(b) A mixed run reports `low_line`.** An unwitnessed entry exists only
  through the shared-P3 rule, so it is a dip cleared unseen and not
  evidence of a board fault. One witnessed real dip is enough to point the
  user at the transformer and wiring. The hardware fault cases (U134A stuck
  low, U136 stuck 1, U135 stuck 0 without P3 overlap) still reach
  `branch_not_ready` by T_SW_MAX or the direct unwitnessed path.

**Nit, apply-time (non-blocking).** The rev 7 apply bullet "rev 7 AC
return (F-R7-1)" in §6 and the §7 F-R7-1 flag still say the backlight
returns after the AC return, and STUCK_OFF is `branch_not_ready`. The rev
7 SUPPLY_WAIT bullet ("SUP_OK = 1, > 10 in 10 min → STUCK_OFF") is stale
the same way. Replace them with the rev 8 B1/B2 wording, or mark them
superseded, so the contract doesn't take the older rule.

### 6.2 H-VA-FAULT simplification study: UX flags (v1.11)

Source: `docs/studies/va-fault-simplify.md` on hw/cr3-radar @ 22e04ba
(§2, §4.5, §4.7, §5, §6); #8 7696008753. Contract cross-check:
`docs/interface-contract.md` @ 22e04ba, RADAR_EN row (U117 CLR̅ =
BRANCH_ON). Text only; the study's numbers are calculated.

**Flag 1, S1 versus S1r: S1r is preferred (accept with conditions). S1 is
the second choice (accept with conditions).**

Why S1r is preferred:
- **Sun Peaks has guests and no one on site.** Under S1, the only fix is
  to lift the body off its plate, or cut HVAC power, which on the shared
  transformer turns off all 5 zones. HA can't fix it remotely, so a single
  nuisance trip can leave a guest with a dark thermostat for days.
- **The radar probably goes down with the branch.** The contract clears
  the radar island with BRANCH_ON. If so, a latched branch also loses
  presence and home/away, which contradicts "radar keeps running". S1r
  limits that to about a minute.
- A 30–60 s self-recovery matches what users expect from a glitch.

Conditions for S1r:
1. **No flashing on a retry.** The backlight rises after an auto-retry
   only once the branch has held through the confirmation window (S3,
   about 1.3 s). With a real fault that retries every 30–60 s, the screen
   stays dark and never blinks.
2. **No self-wake.** The rev 8 B2 rule carries over: a retry lights the
   screen only if a session is still live. Otherwise it stays dark until
   the next wake.
3. **Messages.** `display_fault` with cause `display_overcurrent`, plus
   the attributes `trips_24h` and `last_trip_context`.
   - On the device, after a recovery: the existing alert `Display power
     fault · Screen may switch off · Heating and cooling still work`.
   - HA repair, on ≥ 3 trips in 24 h or dark > 10 min: `Thermostat screen
     keeps switching off (display power fault). Heating and cooling still
     work; use Home Assistant to change settings. Have the thermostat
     checked.`
4. **Presence.** If the radar is off while the branch is off, presence is
   reported as `unknown` (the ux-direction §3.3 RADAR_FAULT handling), not
   `away`.

Conditions if S1 is chosen instead:
1. **Presence.** As S1r condition 4, for the whole lock. The repair text
   adds "Presence sensing is also off."
2. **Repair at once** (no 2nd-event wait), with:
   `Thermostat screen is off after a display power fault. Heating and
   cooling still work; use Home Assistant to change settings. To reset it,
   lift the thermostat off its wall plate for 10 seconds and refit it, or
   switch off the heating system's power for 10 seconds. If the screen
   goes off again, have the thermostat checked.` At Sun Peaks the repair
   says to lift the body, because one transformer feeds 5 units (§6.1.2).
3. **The device is dark, and touch does nothing**, because the touch
   controller is on the branch. No new on-device text is possible; HA is
   the only channel.
4. **The nuisance-trip gate is release-blocking** (below).

Handling the residual nuisance-trip risk (both options; release-blocking
for S1):
- **Quiet enable window.** On every enable, the S3 ceiling applies:
  backlight held at the reduced ceiling, radar off and Wi-Fi TX within the
  window rule, for the first ≥ 100 ms. Then the "max backlight + inrush +
  TX" stack in §4.5 cannot occur. Electronics should state the margin with
  this rule.
- **Bench soak.** Measure the inrush and the filtered peak, then run
  ≥ 1000 enables (boot, DU8 re-arm, retry) at the adverse corner with the
  maximum requested backlight and TX. Pass = 0 trips. Any trip under S1
  means a move to S1r.
- **Trip context logging.** Firmware logs the time since the last enable,
  the backlight level and the TX state at each trip, and sends it to HA as
  `last_trip_context`, so a nuisance trip can be told from a real fault.

**Flag 2, S2a: accept with conditions.** A blank of ≤ 373 ms (≤ 816 ms
worst) at a shed is acceptable only below V_RES (cold boot, after a long
outage, a degraded session). Above V_RES, DU8 "no blank" is unchanged.
1. **The frame and session are kept.** Same screen, edits kept (including
   setup and Wi-Fi entry at first install, when the store is empty), and
   no change to the sleep timer. Touches during a blank are discarded and
   never act on hidden controls.
2. **Rate limit.** At most 1 blank per 10 s. If sheds would come faster,
   firmware steps the backlight down to a level the line can carry,
   instead of blinking repeatedly. Never more than 6 blanks per minute; this
   stays well under the 3 flashes per second photosensitivity threshold.
3. **Label.** No text per blank. After ≥ 3 blanks in a session, the
   existing degraded label reads `◐ Saving power · screen may blink`. In
   HA, add a `display_blanks_24h` diagnostic that feeds the existing
   low-line alert; no new repair.
4. **Bench.** Run a shed with the store below V_RES. Measure the blank
   length, check that the frame and edits are kept, and check the rate
   limit.

**Flag 3, S3 ceiling: accept with conditions.**
1. **The −20 mW only bites near the top of the range.** At night and at
   the degraded ceiling it changes nothing. Electronics states the cd/m²
   at the reduced ceiling: it must still meet the ≥ 300 cd/m² floor on a
   minimum panel, or the question comes back to UX.
2. **The raise ramps over ≥ 1 s,** with no visible step (§5.2a).
3. **If the confirmation never comes, staying at the reduced ceiling is
   acceptable** (fail-safe), logged as a diagnostic.
4. **Radar blind for about 1.3 s.** Enables happen only at boot, DU8
   re-arms and retries, not at each wake, because the radar is already
   running to wake the screen. So there is no wake-latency cost. In that
   window the radar output is held, not "absent":
   - it doesn't end an awake session;
   - it doesn't count toward away;
   - it doesn't raise RADAR_FAULT.
   Touch remains the wake path.

### 6.3 Store upsize (#9): UX-1 to UX-3 (v1.12)

Source: `docs/studies/store-upsize.md` round 2 on study/store-upsize @
3fdc6df (§2, §2a, §4 recharge table, §5 V_RES); #9 7711619399. Text
only; the study's numbers are calculated.

- **UX-1, backlight on the store = min(user, floor): accepted with
  conditions.**
  - The cap is the **300 cd/m² floor measured through the cover** on a
    minimum panel, so the requirement in ux-direction §3.4 is still met.
  - Brightness is min(user, ALS auto, night cap, floor), and the ALS and
    night rules are unchanged.
  - Any change ramps over ≥ 1 s. There is no label: indoors, auto
    brightness is normally below 300 anyway.
  - If the margin allows 400 cd/m² (the preferred figure), electronics
    states the runtime at 400 and the lead decides.
  - This replaces the "no backlight cap" line for store-powered time only.
- **UX-2, recharge: confirmed.**
  - ≥ 5 min of screen is restored in ≤ 10 min dark, in every dark state
    including DK-RX.
  - Full in ≤ 60 min, measured from the end of a 15 min session.
  - From the hardware cut-off, full is best effort. Condition: electronics
    states the time from the cut-off to "≥ 5 min restored", and UX accepts
    **≤ 30 min**.
  - Until then the UI runs as DU7: line only, the degraded ceiling and the
    `Saving power` label, never dark. This also covers first install with
    a self-discharged cell.
- **UX-3, a ≥ 60 s degraded reserve: accepted.** It is stated at the
  ruled **40 cd/m²** degraded ceiling, not 45, so the reserve is a little
  longer. Conditions:
  - entry shows the `Saving power` label at once;
  - pending setpoint and mode edits are applied as they are made, so a UV
    cut-off never loses an edit;
  - after the UV trip the UI continues on the line alone (DU7), not a hard
    dark.
- **No runtime or "battery" readout on Home.** The store stays a
  diagnostic under Settings › Power.
  - The below-minimum service alert uses: `Backup power cell needs
    service · Heating and cooling still work`.
  - The HA repair reads: `Thermostat backup power cell is worn or faulty.
    Heating and cooling still work; the screen may stay dim. Have the
    thermostat serviced.`

### 6.4 H-VA-FAULT plan rev 9: §6.2 conditions re-check (v1.13)

Source: `docs/cr3-va-fault-plan.md` rev 9 on hw/cr3-radar @ 0253714 (§0,
§2.3–§2.7, §3.5, §4 firmware rules, §6, §8 bench); #8 7712490400. Text
only; calculated.

**UX decision: APPROVED**, with two apply-time nits.

| §6.2 condition | Rev 9 | Result |
|---|---|---|
| S1r retry | TPL5111 hardware retry every 29.1–32.0 s; firmware can't clear the latch | Met |
| No flash on a retry | BL_HOLD (U131) needs a fresh BL_EN edge after the confirmation; U130 CTRL gate; P-OC11 includes hung firmware with BL_EN high | Met |
| No self-wake | FW-BL-HOLD lights the screen only if the session is live, ramping over ≥ 1 s | Met |
| HA and repair | FW-OC-REPORT: `display_fault` (`display_overcurrent`), `trips_24h`, `last_trip_context`; repair at ≥ 3 in 24 h or dark > 10 min; UX texts; P-OC12 | Met |
| Presence | The radar island is on BRANCH_ON, not BRANCH_ON′, so a display trip doesn't cut it. Frames are held ≤ 2.07 s per retry and ≤ 1.01 s per enable, as held output (not away, not RADAR_FAULT); RAD-VA9 | Met |
| Quiet enable window | WIN ≥ 796 ms on every U90 enable (ceiling and frame hold) | Met |
| Nuisance soak | P-OC3 ≥ 1000 enables per type, 0 trips, release-blocking; headroom +9.6 % | Met |
| S2a | Blank only below V_RES (STORE_OK); FW-S2A-RATE ≤ 1 per 10 s, then step down, ≤ 6 per min; `display_blanks_24h`; label after ≥ 3; P-S2A | Met |
| S3 ceiling | It lasts only WIN (≤ 1.006 s) while the backlight is still dark, so there is no visible cost. Above V_RES the store covers the 20 mW | Met |
| No confirmation | FW-CEIL-LOG | Met |

**Line-only luminance (257 against 267 cd/m², 166 against 175 at max
rest).** Accepted. Line-only happens only below V_RES or with no store, and
there the degraded ceiling of 40 cd/m² applies anyway. So the 300 cd/m²
floor is a store-assisted capability, consistent with #9 UX-1. A
configuration with no store would never meet the floor; that is a #9
question, not a rev 9 one.

**Nits (apply-time):**
1. **Sheds are "off by rule", not RADAR_FAULT.** §6 says sheds "use the
   existing RADAR_FAULT handling". Under ux-direction §3.3.3 a shed (low
   line, AC loss, boot) is **off by rule**: touch-only wake, no alert. An
   island re-enable after a shed (FW-RADAR-S3) must not count as a radar
   recovery toward the "3 in a rolling hour" RADAR_FAULT rule. Otherwise
   repeated low-line sheds would raise `Approach wake not working`.
2. **§3.5 (d) says "DU1 holds 45 cd/m²".** The ruled value is 40 cd/m²,
   and min(40, night cap) when the ALS reads dark (D2, §6.1.4).

### 6.5 H-VA-FAULT plan rev 10: four UX flags (v1.14)

Source: `docs/cr3-va-fault-plan.md` rev 10 on hw/cr3-radar @ 7cf9eb7
(§0.3, §2.3 E7, §2.7, §3.1, §3.3, §3.5, §4 FW rules, §6, §8 P-OC4,
P-OC8, P-OC11, P-OC12); #8 7719821412. Text only; calculated.

**UX decision: RETURNED** (one HA blocker; the rest are rules to write
in). The rev 9 nits are fixed: shed re-enables are off by rule (§2.4,
FW-RADAR-S3), and DU1/DU8 is min(40 cd/m², night cap).

**Flag 1, retry off 29.1–64.0 s: accepted.** It is about 4 s past the
30–60 s I asked for, which doesn't matter to a user. None of my texts
promise a time. Control, HA and presence keep running.
- **Blocker:** FW-OC-REPORT and E7/P-OC8 still raise "retry timer
  fault" at OC_OK = 0 > 40 s, the rev 9 number. Under rev 10 a healthy
  retry can take 64 s, so the diagnostic would fire on a good timer in
  roughly a third of trips. The threshold must be above 2·t_IP max plus
  margin (e.g. > 70 s), in FW-OC-REPORT, E7, P-OC8 and P-OC12.

**Flag 2, −40 mW ceiling: accepted.** It applies only during WIN
(≤ 1.006 s), when the backlight is dark in normal sequencing. Above
V_RES the boost covers it. Line-only 247 / 156 cd/m² is below 300, but
300 is store-assisted anyway (§6.4). Nothing changes for the user. If WIN
sticks high (FW-CEIL-LOG), the lit level is 247 line-only: acceptable as a
logged fail-safe.

**Flag 3, relight-then-re-trip: the proposal is accepted, with rules.**
A relight that goes dark again 2–5 s later, every 30–60 s, would look
like a broken screen. Rules:
1. **Episode.** It starts at a relight-retrip, meaning a trip within
   the first 60 s after a post-retry relight. It ends only when a
   relight holds ≥ 10 min with no trip, or at a cold power-up. A new
   wake session does not end it.
2. **During an episode, retries stay dark.** Radar approach does not
   relight. **Only a touch does**, which works once the branch is back up
   after the confirmation, because the touch controller is on the
   branch. The ramp is still ≥ 1 s.
3. **A touch relight shows the existing alert banner first**:
   `Display power fault · Screen may switch off · Heating and cooling
   still work`. If the screen goes dark again, the user already knows
   why.
4. **HA:** a relight-retrip raises the repair **at once** (it is a real
   fault, not a nuisance trip, which would happen within about 100 ms of an
   enable). `display_fault` gains the attribute `relight_held: true`
   while the episode holds the screen dark.
5. **Rate:** at most one relight per retry interval (≥ 29 s), even with
   repeated touches. That keeps it far from any flicker concern.
6. **P-OC11** asserts rules 1–5 with the slow (2–5 s) fault.

**Flag 4, FW-AC-RET / rev 10b +300 ms before relight after an AC
return: accepted.** The first light after a return becomes about
300 ms + 1.3 s confirmation + one frame, ≈ 1.65 s. That replaces the
"≤ T_ARM + one frame (about 1.4 s)" in §6.1.5. Conditions:
1. **State a bound.** First light ≤ 2.0 s after RUN_ON_AC returns,
   including the hardware delay tolerance in rev 10b. If rev 10b's delay
   can exceed 0.6 s, it comes back to UX.
2. The §6.1.5 rules carry over: only with a live session; the same
   screen and edits; touches during the dark are discarded; no message.
3. **The sleep timer doesn't run during the dark,** so a short dip
   doesn't eat the user's session.
4. The DU8 100 ms low-line path is unchanged, as the plan says.

#### 6.5.1 H-VA-FAULT plan rev 10b: re-check (v1.15)

Source: `docs/cr3-va-fault-plan.md` rev 10b on hw/cr3-radar @ 749ab35
(§0, §2.1, §2.3 E7, §2.7, §2.11 R-E1 … R-E9, §4 FW-BL-HOLD /
FW-OC-REPORT, §6, §8 P-OC8, P-OC11, P-OC12, P-OC13); #8 7721090236.
Text only; calculated.

**UX decision: APPROVED**, with one apply-time nit.
- **Item 1 met.** The retry-timer fault threshold is 70 s in §2.1, E7,
  FW-OC-REPORT, P-OC8 and P-OC12. P-OC8 and P-OC12 assert no report on a
  healthy retry ≤ 64 s.
- **Item 4 met.** Rules a–e are in §2.7 as written, and in FW-BL-HOLD,
  FW-OC-REPORT and P-OC11. P-OC11 checks that an episode survives a new
  wake session.
- **Item 5 met.** A hardware RUN_Q delay of 398–504 ms gives first light
  ≤ 1.92 s after an AC return. That is under the 2.0 s bound and the
  0.6 s delay flag. The session rules and the paused sleep timer are in
  FW-BL-HOLD and tested in P-OC11 and P-OC13.
- **R-E6b (one delay resistor open → about 2.4 s): accepted.** It's a
  single component fault, the cost is about 0.4 s of extra dark after a
  power dip, and it is reported.

**Apply-time nit.** R-E6 (U143 stuck low, C101 short, both resistors
open) leaves the display dark permanently. The "AC-return delay fault"
must surface in HA as `display_fault` with its own cause (e.g.
`display_supply`), and the existing "dark > 10 min" repair must fire for
it, not only a diagnostic.

### 6.6 Store backlight cap 275 cd/m² (#9 Q-UX-CAP, v1.16)

Source: `docs/studies/store-upsize.md` round 8 on study/store-upsize @
3620e1c (§0, §1.1, §1.2, §10.3); #9 7721936379, lead rulings 7721946184.
Text only; calculated.

**Scope, as I read §1.1.** The cap applies "while the store supplies the
session". On a power-stealing install that is every awake session at
active brightness, not only a power loss: the line carries ≤ 1.232 W and
the store covers the rest. On a C-wire install the store doesn't supply
sessions, so there is no cap. Line-only (store below V_RES) is uncapped,
but it only reaches 267 cd/m² anyway (§6.4). In practice, then, a
power-stealing unit (Mercer Island) peaks at about 267–275 cd/m² in every
state. A C-wire unit (Sun Peaks) keeps the full range.

**Q1, is 275 acceptable, including daylight? Yes, with conditions.**
- The legibility rule in ux-direction §3.4 is about 7 : 1 at 2000 lux on
  the face, which needs ≥ 77 cd/m² lit white with a 2 % cover. 275 gives
  about 29 : 1 [est.] against 32 : 1 at 300. The 300 figure was a panel
  spec with margin for ageing and the ALS-scaled level, not the
  legibility threshold.
- 275 is 8 % below 300. Perceived brightness scales roughly as L^0.33, so
  that's about 3 % less apparent brightness, below what anyone notices
  side by side.
- Direct sun on the face (≥ 10 000 lux) is marginal at 300 and at 275
  alike (≈ 5.3 vs 5.7 : 1 [est.]). It doesn't change the conclusion.

Conditions:
1. **275 is measured through the cover on a minimum panel**, the same
   basis as the 300 floor. It is a ceiling, not a target.
2. **The panel spec stays ≥ 300 cd/m²** (400 preferred). The cap is a
   firmware ceiling on store-supplied sessions, so a C-wire unit uses the
   full panel.
3. **Re-derivation after B-E1:** a cap down to **250 cd/m²** is accepted
   without coming back to UX. Below 250 it comes back to UX.
4. Prototype check: read the home screen at 1.5 m with about 2000 lux on
   the face at the cap. A physical question, not a render one.

**Q2, silent or indicated? Silent.**
- No label, icon or banner. The difference is below perception, and a
  label would only worry people.
- The **brightness setting does not move**. 100 % still shows 100 %; the
  cap simply limits the output.
- In HA, no entity, attribute or repair. The diagnostic dump may log the
  active ceiling for support.

**Q3, interactions with the v1.15 wake and dim rules: none that change
behaviour, under these rules:**
1. **Order of limits:** lit level = min(user, ALS auto, night cap,
   store cap 275, degraded 40 when that applies). The transient WIN
   ceiling and S2a blanks sit on top as before. The night cap, the dim
   glance level and the degraded 40 cd/m² are all far below 275, so they
   don't change.
2. **No step at a supply change.** Entering or leaving a store-supplied
   session (AC loss, AC return, store crossing V_RES) changes the level
   only by a ≥ 1 s ramp, like every other level change (§5.2a). Since
   line-only peaks at about 267, the change is ≤ 3 %.
3. The wake timings, FW-BL-HOLD confirmation and ramp, S2a rate limits,
   AC-return first light (≤ 1.92 s) and relight-retrip rules are
   unchanged.
4. The wall light (ux-id-futuristic §9) is unaffected: 0.25 × 275 = 69
   is above its own 20 cd/m² cap.
5. The B-L1/B-L2 bench rows measure luminance through the cover at the
   cap, with a photometer, against condition 1.

**Apply at the next ux-direction edit:** §3.4 "No backlight cap in any
state" becomes "On a store-supplied session the backlight is capped at
275 cd/m² (silent). Elsewhere, no cap beyond night and degraded levels."

### 6.7 H-VA-FAULT plan rev 11: three UX items (v1.17)

Source: `docs/cr3-va-fault-plan.md` rev 11 on hw/cr3-radar @ 5d70c27
(§0, §2.3 E7, §2.5, §2.6, §2.7 between-poll transients, §3.4 rows
J–S/A–M, §3.5, §4 FW-OC-REPORT, §6, §8 P-OC4/P-OC8/P-OC10/P-OC12); #8
7723388538. Text only; calculated.

**UX decision: APPROVED with conditions.** None of them blocks the plan.
The rev 10b nit is applied (`supply_path`, `min_off_stuck`, with the
dark > 10 min repair).

**Item 1, retry timing and the 70 s / 120 s split.** Healthy retries are
now about 31–93 s nominal, with no production limit on the TPL5111. That
is past the 29–64 s I accepted in §6.5. It's still acceptable: it only
follows a trip, the soak requires 0 nuisance trips, and control, HA and
presence keep running. But a healthy retry at 70–93 s would trip a
"retry delayed" message, so the split needs these conditions:
1. **No "delayed" wording at 70 s.** Below the fault threshold, report
   only a neutral diagnostic, e.g. attribute `retry_wait_s` (elapsed
   seconds). There's no notification, no device text and no repair,
   because a healthy retry can reach 93 s.
2. **"Retry timer fault" (repair) at 120 s: accepted**, provided P-OC4
   shows the healthy maximum ≤ 100 s on every board and temperature.
   If it doesn't, the threshold becomes the measured max × 1.2, and the
   new value comes back to UX if it exceeds 150 s.
3. The **dark > 10 min repair** and relight-retrip rule e (≥ 29 s) are
   unchanged.

**Item 2, short-gap WIN exception (< 0.5 ms glitch → W 0–347 ms):
accepted.** A sub-millisecond glitch isn't a firmware enable, and the
scored margin is ≥ +75.5 mVA. A 0.5 ms dip is far below what the eye
sees. Conditions:
1. **Include the glitches in the nuisance soak.** P-OC3/P-OC10 include
   0.2 and 0.5 ms BRANCH_ON′ glitches at maximum backlight and TX, with
   0 trips required.
2. **No garbage frame.** A glitch that firmware may never see must
   still not leave the panel or the touch controller corrupted. Either
   show on the bench that they ride through ≤ 0.5 ms, or firmware checks
   the panel/touch state after every WIN rise or U117 clear, and redraws
   or re-inits with the backlight off. Add to P-OC10, with a camera on
   the panel.
3. **The radar re-enable after a glitch is off by rule**, like a shed. It
   doesn't count toward RADAR_FAULT.

**Item 3, luminance at P_CAP 1.28 W, and which limit governs where.**
The lead's brief quotes a "265" store cap. My ruling on #9 (§6.6) is
**275 cd/m²**, pre-accepted down to 250.

| Supply state | Governing limit | Peak lit white (minimum panel) |
|---|---|---|
| **Store-supplied session** (power stealing, store ≥ V_RES) | **Store cap 275** (§6.6). The boost covers P_CAP (§3.5 b), so P_CAP doesn't bind | 275 |
| **Line only** (store below V_RES, or no store) | Degraded ceiling **40** (DU1/DU8) when that applies. Otherwise P_CAP: **257** rest awake / **166** rest max | 40 in practice; 166–257 as a transient |
| **During WIN** (≤ 1.006 s after an enable) | Ceiling **209 / 117**, but the backlight is dark through WIN in normal sequencing (BL_HOLD and the 1.3 s confirmation). The DU8 relight at 40 fits under it | Not visible |
| **C wire** | No store cap. **Electronics must state whether P_CAP binds here** | See condition 3a |

Conditions:
- a. **C wire.** If P_CAP 1.28 W also limits a C-wire unit's display
  branch, a C-wire unit would peak at 166–257 cd/m², below my 250
  pre-accept at rest max. Electronics states which it is. If P_CAP binds
  on C-wire, it comes back to UX before apply.
- b. The line-only 166 at rest max is accepted, because line-only active
  use only happens in the transient between a store-supplied session and
  the degraded label. The 300 / 275 figures are store-assisted, as before.
- c. The WIN 209 / 117 values are not user-visible, provided BL_HOLD
  keeps the backlight dark through WIN (P-OC11). Nothing more is
  required.
- d. No new UI. The 275 cap stays silent, and every change between these
  limits ramps over ≥ 1 s (§6.6).

#### 6.7.1 H-VA-FAULT plan rev 11a: re-check and the rail-restart first light (v1.18)

Source: `docs/cr3-va-fault-plan.md` rev 11a on hw/cr3-radar @ c2af17f
(§0 UX rows, §2.4, §2.7, §2.11 first light, §3.5, §4 FW-PANEL-VERIFY /
FW-OC-REPORT / FW-RADAR-S3, §6, §8 P-OC3, P-OC4, P-OC11, P-OC12, P-IR,
RAD-VA9); #8 7724937460. Text only; calculated.

**UX decision: APPROVED with conditions.**

**My rev 11 conditions in 11a: all reflected.**
- 1a: `retry_wait_s` only, with no text.
- 1b: T_RF is 120 s, or 1.2 × the P-OC4 healthy max.
- 2a: the 0.2 and 0.5 ms glitches are in P-OC3.
- 2b: FW-PANEL-VERIFY, with "never light a frame that has not been
  redrawn since the last EN_LOST", camera-checked.
- 2c: off by rule in FW-RADAR-S3 and RAD-VA9.
- 3a: answered.
- 3c and 3d are carried from rev 11.

**First light 3.21 s after a rail restart: accepted, as a boot.**
- A rail restart means V_SYS restarted, so the MCU rebooted too. That is
  the boot path, not a return to a session. The ux-direction boot row
  already says the screen is dark through about 2 s of self-test, with no
  splash, and the first lit frame is `Starting up`.
- The ≤ 2.0 s bound stays for the held-up case (1.79 s), where a session
  can be live.
- Conditions:
  1. Bound ≤ 3.3 s from AC return to first light after a rail restart,
     photodiode-checked in P-IR.
  2. The first lit frame is `Starting up` (or the live current state),
     never a stale or garbage frame. FW-PANEL-VERIFY's
     never-unredrawn-frame rule covers it.
  3. Touches before first light are discarded.
  4. At apply, ux-direction §3.6's "0.47–1.18 s" boot row becomes "up to
     about 3.3 s after power returns, dark, no splash".

**C wire: P_CAP applies, 257 cd/m² at rest awake. Accepted.** It meets
the 250 floor, so no exemption is needed. Raising it would change the
3.25 VA limit, and UX does not ask for that. Condition:
- **No burst pumping.** 166 cd/m² "with max TX bursts" must never show as
  brightness dips that follow the radio. Above V_RES the store covers the
  bursts, and the backlight stays steady. Line-only (below V_RES) runs at
  the degraded level, or firmware holds a steady level it can carry. A
  photodiode check in P-OC10: no TX-correlated luminance dip > 5 % during
  a session.

**Store cap.** The lead says store round 9 retuned it to 265, and round
10a settles it at ≥ 250 under the §6.6 pre-acceptance. With a C-wire peak
of 257 and a store cap of 250–275, the brightest setting is about the same
at every site. I'll check the final value when it's sent.

#### 6.7.2 H-VA-FAULT plan rev 11b + 11c: re-check (v1.19)

Source: `docs/cr3-va-fault-plan.md` rev 11c on hw/cr3-radar @ f9add28
(§0.2, §0.3, §2.0.2, §2.11, §4 FW-OC-REPORT / FW-PANEL-VERIFY, §6, §8
P-OC3/P-OC4/P-OC10/P-IR); #8 7729396374 and 7734040553. Text only;
calculated.

**UX decision: APPROVED with conditions.** None of them blocks the plan.

**Confirmed in the plan:**
- Rail-restart first light is 2.78 s (bound ≤ 3.3 s). The first lit
  frame is `Starting up` or the live state, and touches before first
  light are discarded (§0.2, §6, P-IR photodiode).
- Held-up first light is 1.94 s (bound ≤ 2.0 s, P-IR). The margin is
  only 0.06 s, so P-IR measures it and any miss comes back to UX. A
  widened bound is not pre-accepted.
- P-OC10: no radio-burst-correlated dip > 5 % during a session;
  257 cd/m² at rest awake on line only (P_CAP 1.28 W).
- Rev 11 items 1a, 1b, 2a, 2b and 2c are all carried (FW-OC-REPORT,
  FW-PANEL-VERIFY, FW-RADAR-S3, P-OC3 camera). 2c is now also
  structural (U117).
- §0.3: a minimum off of ≥ 0.36 s after a trip is invisible next to the
  31–93 s retry. No UX change.

**Conditions:**
1. **Stale §2.11 first-light table.** It still shows the rev 11a sums
   (1.79 / 3.21 s, U152 1.417 s, "FLAG to UX"). §0 says §2.0
   supersedes it, but the derivation of 1.94 / 2.78 s should replace it
   at the next edit so P-IR tests the right sum.
2. **`supply_path` (commanded, not conducting, the BPF latch) text.**
   §2.11 gives "power-cycle the thermostat at the breaker". Use the §6.1
   power-cycle wording instead: power off ≥ 10 s, or the body off the
   plate ≥ 10 s. At Sun Peaks, body off the plate is the instruction,
   because one transformer feeds five units.
3. **Don't claim "Heating and cooling still work" for the BPF latch
   unless it's true.** BPF holds the buck off until AC removal, so the
   unit runs on the store and then stops. That differs from a display
   fault. Electronics must state what keeps running, for how long, and
   what the HVAC outputs do when the store is flat. The text then says,
   e.g., `Thermostat power fault · It will shut down soon · Turn its
   power off for 10 s or lift it off the wall plate`. The HA repair is
   urgent (raised at once, not after 10 min dark), while the store can
   still report it.

#### 6.7.3 H-VA-FAULT rev 11e: line-only cap and the BPF shutdown (v1.20)

Source: #8 7739639887 (rev 11e author, hw/cr3-radar @ 996cfc3, probes
only) and lead rulings #8 7739664011. Text only; calculated.

**1. Line-only backlight cap: pre-accepted down to 245 cd/m², silent.**
- 245 is about 5 % below 257, which isn't visible across sessions. It is
  still more than 3 × the 77 cd/m² that gives about 7 : 1 at 2000 lux.
- The same rules as the store cap apply: silent (no label, no HA
  entity, the slider doesn't move); measured through the cover on a
  minimum panel; it is a ceiling; the panel spec stays ≥ 300; ≥ 1 s
  ramp at supply changes; limit order min(user, ALS, night, cap,
  degraded 40).
- This covers C-wire units too, because P_CAP also binds there.
- **Lowest I'd accept: 225 cd/m²**, as long as it is reported to UX
  with the final P_CAP and margin. It is still about 2.9 × the need, and
  the line/store step stays ≤ 12 % behind the ramp. Below 225 comes back
  to UX. The 229 of option (A) would be inside this range.
- The P-OC10 criterion (no radio-burst-correlated dip > 5 %) stays.
- Electronics states whether the store cap (255) shares P_CAP. If it
  does, the store cap may follow, with the same 225 lower bound.

**2. Condition 3 (BPF latch) settled with the rev 11e data.**
Data: the MCU is up on the cell ≤ 2.26 s after BPF; all HVAC outputs
open and a call in progress drops; the cell phase lasts about 37 s
typical, **3.1 s guaranteed**. So this is a **shutdown**, not a display
fault, and the user-facing rules are:
1. **The HA report goes first.** On the cell, firmware publishes the
   `supply_path` cause (retained) before any screen work. 3.1 s is only
   enough if Wi-Fi is already connected; no reconnect is attempted for
   a lit screen.
2. **The cause persists.** It is written to non-volatile memory, so after
   the power cycle the device shows `Restarted after a power fault` once
   and HA records it.
3. **The device text** (only if a session is already lit; no self-wake):
   `Power fault · Thermostat shutting down · Heating and cooling are
   off`. Never "still work".
4. **The HA repair** is raised at once: `Thermostat shut down after a
   power-supply fault. Heating and cooling are off until it is
   restarted. Turn its power off for at least 10 s, or lift it off the
   wall plate for at least 10 s, then refit it. If this happens again,
   have it serviced.` At Sun Peaks, only the wall-plate instruction is
   given.
5. **The heat risk is HA-side.** Heat relies on the alert, so HA must
   send a notification, not only a repair, when the thermostat becomes
   unavailable with `supply_path` as its last cause. That is an HA
   automation (Stefan's), noted here as a question.

**3. Flag: a nuisance shutdown after power returns.** Rev 11e item 2
says that power-up plus one legitimate sag re-arm within the count
window leaves the unit dark until AC is removed. With the accepted Q13
fix, that window is about 68 s. A flickering supply after an outage,
or equipment restarting and sagging the 24 VAC, falls exactly in that
window. Under condition 3 the result is a thermostat that stays off
with heating off. At Sun Peaks in winter that is a freeze risk.
- UX does not accept that as designed behaviour without evidence.
- Either a legitimate sag re-arm must not count toward BPF, or
  electronics must show it can't happen on a real 24 VAC transformer
  under equipment start.
- In either case P-IR / P-OC3 must include an outage-return sequence
  with a sag inside 68 s and require no latch.
- The lead rules; this is not a UX authority call.

#### 6.7.4 H-VA-FAULT rev 11e in full: line-only cap and condition 3 (v1.21)

Source: #8 7747026368 (rev 11e, hw/cr3-radar @ d744b75, "UX answers"),
lead rulings #8 7739719581 and 7747049033. Text only; calculated.

**1. Line-only cap 236 cd/m² (233 with P_ADD): ACCEPTED with conditions.**
- **233 is the design value.** It is about 3 × the 77 cd/m² need at
  2000 lux, and about 9 % below 257, which isn't visible between sessions.
  It replaces the 245 pre-acceptance.
- **P-OC10 photometer:** ≥ 225 cd/m² rest awake through the cover on
  a minimum panel. Anything below 225 comes back to UX.
- **The store session cap is separate: 275 cd/m²** (boost and store
  budget, doesn't share P_CAP). That is within my §6.6 ruling. #9
  round 10a had 255; whichever value #9 finalises in 250–275 is
  accepted, and the lead states which one is operative.
- **Line/store step.** The step is now about 15 % (275 → 233). It is
  allowed only behind the ≥ 1 s ramp. If the supply flips back and
  forth, the level changes at most once per 10 s, so it never pumps.
- The silent rules stay, as does P-OC10's no-dip > 5 % criterion.

**2. Condition 3 data (a)–(d): accepted, with the order corrected.**
The unit cold-boots on the cell after ≤ 2.26 s dark, outputs open and
stay open (the lead's agreed fail-safe), and the HA report is best
effort. My §6.7.3 rule "HA report first, raised at once" assumed a
running MCU, so it becomes:
1. **Boot order on the cell:** detect the BPF condition, then write the
   cause to non-volatile memory (milliseconds; guaranteed inside 3.1 s),
   then Wi-Fi and a retained `supply_path` publish if they fit. The
   screen is not lit unless touched; no self-wake.
2. **A touch during the cell phase** shows `Power fault · Thermostat
   shutting down · Heating and cooling are off`, never `Starting up` or
   the normal home screen.
3. **After the power cycle,** the stored cause gives `Restarted after a
   power fault` once on the device and a `supply_path` history entry
   plus the repair text (§6.7.3) in HA. If the bypass really failed, it
   latches again and the same text recurs ("have it serviced").
4. **What's missing:** the only guaranteed signal is HA seeing the
   thermostat go *unavailable*. Because heat stays off until someone
   acts, an HA notification on `unavailable for > 5 min` (`Thermostat
   offline · heating may be off`) is the real safety net, not the
   repair. That is HA configuration with no owner yet. It is a question
   for the lead and Stefan, not a blocker for the plan.

---

## 7. Touch latency target (Q-S31-2, for gate G-E4)

| Measure | Target (p95) | Hard limit (max) | Notes |
|---|---|---|---|
| **Touch to visible feedback, screen lit** (pressed state or value change) | **≤ 100 ms** | 150 ms | Gate 1 §5 "visible change within 100 ms". The firmware estimate of 40–80 ms fits |
| **Touch to first frame, from DARK** (panel sleep-out, frame, backlight) | **≤ 300 ms** | 500 ms | Includes the ST7701 sleep-out. A user must never touch twice to see whether it is alive |
| **Radar WAKE decision to lit** (CR-3) | **≤ 300 ms** | 500 ms | The same path as touch from dark. With the P-RAD2 decision ≤ 0.5 s after crossing 1.5 m, the screen is lit ≤ 0.8 s after crossing, at about 0.5 m from the face at a 1.2 m/s walk. Dwell: lit ≤ 2.3 s after the person stops |
| **Hold-repeat on `−`/`+`** | Starts at 0.5 s, then 5 steps/s | — | Unchanged |
| **Setpoint change to control** | Effective at the next control tick; shown as requested at once | — | The call word still follows evidence (ux-direction §4.0) |

**How to measure (G-E4):**
- Use a 240 fps or faster camera on the face, with a touch marker (a finger
  with a contrasting tip, or an LED driven from the CTP INT line).
- Run 50 touches per measure, in every SAVING level and after a shed
  release.
- Report the distribution, not only the mean.
- This is a firmware measurement with the UX criteria above. A render or a
  host screenshot does not count.

---

## 8. The face: about 109 mm against the 100 mm target

**What the numbers say** (mechanical §3.3, §14.3):
- The 4" panel's height sets the face at **109 mm** with the internal
  antenna band (P40).
- With the external antenna, route B, it is **101 mm** (P40U).
- The 3.5" panel (P35) is 100 mm, but Stefan has chosen the 4" panel.

**UX view:**

- **The 4" panel is better for users.**
  - It has about 71 × 70 mm of active area, against 63 mm on the 3.5" panel.
  - It meets every Gate 1 legibility and target size with room to spare:
    12 mm targets are about 80 px.
  - It suits gloves at Sun Peaks.
- **109 mm is acceptable for v1, but not preferred.**
  - It is 9 % wider and 19 % more area than the target.
  - On a hallway wall it reads as a "panel" rather than a "thermostat".
  - It is still smaller than the trim plates mechanical already rules out
    covering.
  - It covers a Nest 4th gen (Ø 98 mm) with full margin, which 100 mm
    does not.
- **Prefer P40U (101 mm).** Ask electronics to accept antenna route B
  (mechanical §14.3, RF1) mainly for this reason. The cost: mechanical
  says only P40 covers a Nest 4th gen with full margin. Mercer Island's
  Nest model is still open (ux-direction Q3); if it is a 4th gen, the
  wall mock-up decides.
- **Either way:**
  - Keep the bezel equal on the top and sides, with the chin no taller than
    the PIR/ALS/vent needs.
  - Keep the depth ≤ 30 mm.
  - Use a flat, matte face.
  - Make no part of the extra width look like a frame around the glass.
- **The decision needs a physical check, not a render.**
  - Print P40 and P40U faces (FDM, the right colour) and tape each one
    over the Nest location at Mercer Island and at one Sun Peaks location
    (mechanical F3/F8).
  - Stefan picks, looking from 2 m and from the hallway approach.
  - Until then the UX face range becomes **≤ 101 mm preferred, ≤ 109 mm
    accepted**.

**Pixel pitch.** The Newhaven drawing gives the active area as
**71.86 × 70.18 mm** [cited by mechanical, 7637895214]. Parts-selection
§3.1 gave 72.68 × 71.18 mm, which may be the viewing area; the drawing
wins, and electronics should correct §3.1. At 480 × 480 the pixels are
slightly non-square (≈ 0.150 × 0.146 mm) [calculated]. This is invisible
in text. Circles and the layout grid should use the measured pitch, and
firmware should take the pitch from the panel's numbers, not assume
square pixels. A 12 mm target is about 80 px wide and 82 px tall.

### 8.1 FPC-up mounting: where the window sits on the face

**Inputs** [cited or calculated by mechanical, 7637895214]:
- Module 77.86 × 81.84 mm (not 81 × 81).
- Active area 71.86 × 70.18 mm, centred in x (3.00 mm borders).
- In y the glass borders are 2.95 mm on one edge and 8.71 mm on the
  FPC edge.
- Mounted FPC-up, the active area sits 2.88 mm below the module centre.
- The skeleton puts the module centre at y +0.5.
- The window is the active area + 1 mm, under a printed bezel lip
  (mechanical §10), so the window is 72.86 × 71.18 mm.

**Visible borders on a 109 mm face** [calculated; assumes the face is
centred on the plate origin, which mechanical should confirm (Q-W9)]:

| Layout | Window centre y | Top border | Bottom border (chin) | Sides |
|---|---|---|---|---|
| Native, FPC down, module at +0.5 | +3.38 | 15.5 | 22.3 | 18.1 |
| **FPC-up, module at +0.5 (as proposed)** | **−2.38** | **21.3** | **16.5** | 18.1 |
| **FPC-up, module moved up 2.88 → +3.38** | **0.00** | **18.9** | **18.9** | 18.1 |
| FPC-up, module moved up 3.88 → +4.38 (1 mm high) | +1.00 | 17.9 | 19.9 | 18.1 |

**UX answer** (rule 2 is the design target; rule 5 is the fallback):

1. **The offset as proposed is not acceptable.**
   - It leaves the top border 4.8 mm taller than the chin.
   - The window then looks as if it has slipped down the face. It is the
     opposite of the usual layout, where the bottom band is the larger
     one, and it reads as an assembly error.
   - On a dark face the only visible line is the window edge, so the eye
     judges the borders directly. A few millimetres is noticeable from
     the 0.5–1 m use distance.
2. **Centre the window on the face. Correct it mechanically, not with
   graphics.**
   - Move the module up so that the window centre sits at the face
     centre: about 2.88 mm on the skeleton, giving a module centre of
     ≈ +3.38.
   - **Tolerance:** the window centre may sit 0 to +1.0 mm above the
     face centre, which is optical centring. It must **never sit below**
     it by more than 0.3 mm (the print tolerance class).
   - The borders then come out nearly even (18.9 / 18.9 / 18.1). That
     matches the §8 rule of equal top and sides, with the chin no
     smaller than the top.
   - What this means for mechanical:
     - The lip is asymmetric over the glass: about 8.2 mm at the FPC
       edge and 2.45 mm at the other. Users don't see this, and it meets
       the ≥ 1.0 mm lip rule.
     - The module top edge rises to about y +44.3.
     - The likely LED zone moves up with it, which also adds margin to
       the EDLC (≈ 23.6 mm against 20.7) [calculated].
     - Whether the top band, the S31 module and the antenna checks still
       fit inside 109 mm is mechanical's call (Q-W9).
3. **No asymmetric face graphic.**
   - Do not add a printed frame, a contrasting ring or a step to the face
     to "balance" the borders. Any extra line makes the asymmetry easier
     to see, and §8 already says no part of the face should read as a
     frame.
   - The face stays one flat, matte, uniform colour up to the window
     edge.
4. **No software compensation.**
   - Don't blank pixel rows to recentre the lit image. It would lose
     about 39 px (5.8 mm) of the active area.
   - Unlit rows inside the window would also show as a dark band that
     doesn't match the lip.
   - The UI is laid out on the active area. The window is centred on it
     to within the lip tolerance, so layout needs no offset.
5. **If mechanical can't move the module the full 2.88 mm** without
   growing the face:
   - Up to 1.0 mm low (top border ≤ 2 mm taller than the chin) is
     acceptable.
   - Beyond that, it comes back to UX and the lead with two options
     side by side: the face growth that centring needs, or the remaining
     offset. Decide with the printed-face mock-up (§8), not from a render.
   - Do not grow the face by default; 109 mm is already above the target.
6. **The same rule applies to P40U (101 mm).** Mechanical should check
   that the shifted module still fits that face's top band.
7. **The 180° rotation must be invisible** (firmware/electronics, Q-W10):
   - Touch coordinates rotate with the image.
   - No tearing.
   - The §7 latency targets still hold. Use a hardware scan-direction
     flip if the ST7701S allows it. Software rotation is acceptable only
     if the bench still meets §7.
   - Boot and recovery screens (before LVGL runs) are also the right way
     up.

---

## 9. Changes to existing UX documents

- **`ux-direction.md`:**
  - §3.2 and §3.3 timers: replaced by §3.3 here.
  - §3.5 always-on: hidden at power-capped installs (§3.5 here).
  - §2 face range: becomes ≤ 101 mm preferred, ≤ 109 mm accepted.
  - §4.12 gains the `Screen reserve` row.
  - The next ux-direction revision folds this file in. Until then this file
    wins where they differ.
- **Interface-contract inputs** (for the lead):
  - CTP INT on a wake-capable GPIO; `RADAR_WAKE` per contract v0.9 §1.2.
  - Backlight driver able to reach the L_min current (≈ 21 mA) with
    stable dimming.
  - Ambient light sensor kept (it is needed for the night cap and ambient
    scaling).
  - A readable "UI reserve" level from the buffer.
  - Shed status (bit 3 `LL_SHED`, already in the status byte) readable by
    firmware.

---

## 10. Open questions

| # | For | Question | UX default |
|---|---|---|---|
| Q-W1 | Stefan | Alarm LED on a dark face (§2)? | None |
| Q-W2 | Stefan | Wake on approach in a busy hallway: `On` or `Alerts only` by default at Sun Peaks (guests)? | `On` |
| Q-W3 | lead / reviewer | Is L_min (≈ 80 cd/m²) accepted as the one labelled exception to the 300 cd/m² floor at the UI floor (§5.2)? | Yes |
| Q-W4 | electronics | Can the cap carry the minimum sustainable UI from the line (§5.2)? If not, the protected UI slice size | Line-carried |
| Q-W5 | electronics | With a buffer, can the shed pause charging only and leave the backlight on from the buffer (§6, condition 1)? | Preferred |
| Q-W6 | electronics | ~~PIR detection pattern and a shorter-range variant~~ **Closed by CR-3** (PIR removed; radar window 0.4–1.5 m) | — |
| Q-W7 | Stefan | Face P40U (101 mm) or P40 (109 mm), after the wall mock-up (§8) | P40U |
| Q-W8 | electronics | Worst-case duration of the backup-charging cap at 17.5 VAC (§5.2a); UX accepts ≤ 30 min | — |
| Q-W9 | mechanical | With FPC-up, can the module move up ≈ 2.88 mm so that the window is centred on the face (0 to +1.0 mm high), inside 109 mm and 101 mm? Is the face centred on the plate origin? (§8.1) | Centred, no face growth |
| Q-W10 | firmware / electronics | 180° rotation: hardware scan flip or software; touch rotated; §7 latency still met; boot screens upright (§8.1) | Hardware flip |

---

## 11. Prototype usability checks (need hardware)

| Check | Pass |
|---|---|
| Walk-up | Screen lit before arrival at 1.5 m from three approach directions; no wake from 4 m walk-pasts in ≥ 8 of 10 trials |
| Dark-touch | First touch on a dark screen shows a frame within 300 ms; 10 naïve users never touch twice to "check" |
| Fade | 5 of 5 users notice the fade and touch to keep it; nobody reads the fade as a fault |
| Floor | ≥ 300 cd/m² through the cover (meter on a full-white patch), and Home legible at 2 m at 2000 lux |
| L_min | Home legible at 0.5 m at 2000 lux; `Saving power` understood by 4 of 5 users |
| Backup-charging cap | At 0.56× and 0.78× L_min (meter through the cover): Home primary values readable at 0.5 m at 1000 and 2000 lux; no visible brightness pumping during Wi-Fi traffic; the chip understood by 4 of 5 users |
| Shed | A simulated 3 s sag during a setpoint change: no change applied, screen returns to the same screen, `Screen was off` line shown |
| Installer setup | A full setup runs to the end with the buffer starting at Low (design point D), with no lost steps |
| Face | Stefan's choice between the 101 mm and 109 mm printed faces at both sites, with photos |
| Window centring | On the printed face, measured with calipers: window centre 0 to +1.0 mm above the face centre; nobody of 5 viewers at 1 m calls the window "off-centre" |
| Rotation | Touch accuracy within 1.5 mm at the four corners and the centre of the rotated panel; no tearing on a scroll; boot screen upright |
