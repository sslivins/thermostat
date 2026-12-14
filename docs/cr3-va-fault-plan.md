# CR-3 H-VA-FAULT plan rev 4: O2 averaged over-current trip, panel/radar interlock, UI lock

**Status: plan — not applied; awaiting parts review.** UX re-reviews §2.6
(lock causes, counters, ARMING and the no-nuisance analysis). Nothing in the
interface contract, parts-selection, the BOM or the bench deltas changes until
the lead approves this plan. The one exception is the RAD-VA3 alignment
correction (rev 1 finding 6), which corrects already-applied text. Every number
comes from `hardware/power/va_fault_plan.py`, with output in
`hardware/power/va_fault_plan.out.md`. These are calculations, not
measurements.

- Rulings: #8 7679578140 (O2; O1 and O3 rejected), Q-R17 (BRANCH_ON′ variant
  ii), Q-R16, Q-R18 and Q-R19 (#8 7681802664), the FW-UI-LOCK rulings
  (POR-only immediate trial; touch is the unlock trigger), **#8 7682873568**
  (FW-RADAR-WIFI-SEP, RAD-VA6, double fault 5.292 VA out of scope) and the
  **counter ruling #8 7682909049**.
- Review returns answered: #8 7680493133 (rev 1, six findings),
  #8 7681962696 (rev 2, five findings), **#8 7683241457** (rev 3 parts, four
  findings) and **#8 7682902984** (rev 3 UX, items 1–5).
- Rev 1: 4f04e02. Rev 2: 3e8e12a. Rev 3: f0c03bf.
- Baseline: branch `hw/cr3-radar` (CR-3 apply r3, contract v0.9-draft).
- Hold addressed: **H-VA-FAULT** (single fault + Wi-Fi RX + backstop =
  5.737 VA, over the 5.1 VA limit).

**H-VA-FAULT stays open** until the bench rows in §5 pass. **P-CAP3-R** and
the Gate 2b short-dropout hold are unchanged.

## 0. Answers to the rev 3 returns

### 0.1 Parts review #8 7683241457

| # | Finding | Rev 4 answer | Where |
|---|---|---|---|
| 1 | State D reaches 3.2533 VA with the TX separation | The AWAKE frame is now the **real envelope**: the island at its full peak 311 mW for **T_FR 8.02 ms** (Medium nominal frame + hibernate exit at the peak current) once a second, with its 12.9 mW average not credited. Frame phase ψ is swept 0–0.975 s (25 ms steps, then 2.5 ms around the worst) against Wi-Fi offsets δ 0 / 50 / 100 / 150 ms; FW-RADAR-WIFI-SEP is **not** credited. The reviewer's counterexample reproduces at **3.2533 VA**. New **FW-RADAR-EN-HOLD**: before any S31-initiated branch enable, the companion must confirm a hold (no frame running and the last frame ended ≥ 210 ms earlier) and then starts no frame until OC_OK = 1 is seen + 215 ms (auto-expiry 2.0 s); an unconfirmed hold drops RADAR_EN. With the hold every frame/TX/inrush combination gives **3.2334 VA** (the no-frame value; margin 0.0166 VA). Without it (forbidden) 3.2648 VA. WIFI-SEP stays as ruled but is not load-bearing. **RAD-VA6** logs RF start, the companion FRAME pad and U90 EN and scores the real sliding VA; P-OC7 is reworded to match. | §3.3, §5 RAD-VA6, P-OC7 |
| 2 | A warm reset without WDO keeps UI_ALLOW = 1 and SHED cleared | U126's WDO input moves to **PANEL_RST_out** (= PANEL_RST ∧ WDO, the existing 1G08 that drives RESETX): **FORCE = ¬(SUP_OK ∧ PANEL_RST_out ∧ UI_ALLOW)**. PANEL_RST (GPIO24, 10 k pull-down) is low from **every system reset edge**, so the latch is forced, the branch, LED and store boost are off, and BRANCH_ON′ = 0 clears the radar latch, whatever U127 kept. A bootloader hook drives PANEL_RST, BL_EN and RADAR_EN low. The app releases PANEL_RST only after a **confirmed** UI_ALLOW = 0 write (input register plus byte 2 bit 3 from a poll started after the write); a failed or stale write is not a confirmed lock and keeps PANEL_RST low (dark, UI_LOCK_FAIL). The reset-class table covers POR, brownout, WDO, every system reset (software, panic, IWDT, TWDT, MWDT, RTC-WDT), deep-sleep wake (not used) and CPU-only resets (forbidden). Scored in IL5 (warm-reset charge, RTC counter), IL7 (stale writes) and the new **IL9** reset-class row. | §2.4, §2.6.3, §2.8, §5 |
| 3 | STARVE accounting gaps | **FW-UI-STARVE rev 4**: clear only after a 1; each charged span runs from the previous clear (or snapshot) to this clear, so the **snapshot→clear gap** is charged; interval classes DU8 / BL-OFF / LEGAL-RF / STARVE, with **mixed SHED or BL_EN spans charged to STARVE in full**; the DU8 per-shed bound now includes the 2 ms post-clear recovery. **IL5 phase sweep**: 2700 cases at 0.5 ms phase steps, **0 with charged < true**, lock at ≤ 44.5 ms true draw (bound 78 ms). Reserve recomputed: e_starve **≤ 9.42 mJ**, DU8 per shed 98.84 mJ, allocation 0.7153 → 0.7165 J, margin **+53.1 mJ**. The rev 3 rule nuisance-tripped in legal DU1 radio; that is disclosed and fixed. | §2.6.4, §3.6, §5 IL5 |
| 4 | A force pulse at the clear gives 0.245 s off-time | **Two timing origins.** The trip origin (C_T held at 0 V while running) sets every retry spacing: ≥ 4.8 ms + 0.462 s (stress 0.92 ms + 0.451 s). The force-release origin is not a retry spacing: a force arriving δ after a clear leaves C_T partly charged; the out §3 table gives **0.246 s for a 0.19 ms force at the clear** (the reviewer's case) and 0.462 s from 2.06 ms. Firmware forces are ≥ 5 ms (lock writes; PANEL_RST pulses by rule), so they always give a full T_off. T_off max is now **1.199 s** (V_SYS min 3.176 V), so **T_ARM 1.30 s**. DU6 hardware retries use the trip origin (n_hw 4). P-OC4 tests pulses of 0.1 / 1 / ≥ 2.1 ms at the clear and at +5 / +50 ms. | §2.4, §3.7, §5 P-OC4 |

### 0.2 UX review #8 7682902984 and the counter ruling #8 7682909049

| # | Item | Rev 4 answer | Where |
|---|---|---|---|
| 1 | Counters | **Per lock episode, in RTC** (with a CRC). Only READY read-back trips count; STUCK_OFF and ARMING timeouts never count. The counter resets after **10 continuous minutes in READY with no READY trip**; a screen sleep does not reset it. After **4** trips: LOCKED until a cold power-up, `display_fault = retry_limit`, an immediate repair; heating unaffected. | §2.6.2 |
| 2 | Minimum off time that guarantees a cold start | Cold = the POR reset reason (V_SYS collapsed). With live firmware the hold-up runs the last gasp (≤ 4.2 s) after AC_FAIL detection (63 ms), then releases RUN_HOLD: **≥ 4.3 s** off guarantees a cold start; with hung firmware ≈ 6.5 s [E]. The repair text says **"off for at least 10 s"**. | §2.6.5 |
| 3 | No-nuisance STARVE analysis and an IL5 row | Per-scenario table (MI buffered wake, Q-B4 cap, P-QB4 DU1–DU10, DU3/DU9 radio, DU5 late-ready, DU7, DU8, first light, paced radar): each is outside DU1, excused by class, or has BL_EN low. New **IL5 no-nuisance** sub-row: 0 starve locks across the legal scenarios. | §2.6.4, §5 IL5 |
| 4 | Causes and HA wiring | One `display_fault` sensor, cause ∈ {low_line, display_overcurrent, branch_not_ready, starve, retry_limit}, mapped from UI_SHED_PERSIST, UI_OC_FAULT, UI_BR_NOT_READY and UI_BRANCH_FAULT, with the repair and alert rules of ux-wake-buffer v1.5 §6.1.1 @ dc8a2ac. UI_LOCK_FAIL is a separate diagnostic. The two ux-direction §4 rows are in the touch list. | §2.6.2, §6 |
| 5 | ARMING touch | The first touch after the hold-off starts ARMING only; further touches are discarded and do not restart it; the backlight comes up only at READY (after a valid VBR_OK = 1) on a full Home frame. DU8 labels this path (≤ T_ARM 1.30 s + one frame) as the exception to the ≤ 300 ms dark-touch target. | §2.6.2, §6 |

### 0.3 Rev 3 answers to return 7681962696 (kept for the record)

| # | Finding | Rev 3 answer | Where |
|---|---|---|---|
| 1 | U127 default and lock qualification | The **4.7 k UI_ALLOW pull-down** keeps the locked, dark power-up default (checked against PCA9536 I_IL −100 µA max, SCPS125H). FW-UI-LOCK rev 3 is a state machine: **LOCKED → ARMING → READY**. A trip counts **only** as a valid READY poll with OC_OK = 0 and the UI_ALLOW read-back = 1, i.e. an OC_OK drop latched while the branch was enabled and past its ready window. ARMING (T_off running after a release, OC_OK = 0 expected) is never counted; if OC_OK has not come up by **T_ARM 1.25 s** the branch goes to **STUCK_OFF** (cause branch_not_ready): not counted, no hold-off doubling. A timeout is never a trip. The I²C write is bounded (≤ 12 ms incl. NACK retries and bus recovery) and confirmed by read-back; a failed write falls back to BL_EN low and the hardware T_off retry. | §2.6 |
| 2 | Physical LED shutoff, IL3, 17 VA | **TPS61169 CTRL = BL_PWM ∧ BL_EN_out** through a new **U130 SN74LVC1G08**. CTRL is the TPS61169's only enable: CTRL low removes the LED current reference at once and shuts the boost down after 2.5 ms (SNVSA40B). This closes the rev-2 E gap, where BL_PWM reached CTRL directly. The interlock still earns **zero line-VA credit** (it gates only the LED and store boost). BL_PERMIT is pulled low by **Q99 BSS138 from the latch Q** (replaces D96) or the companion pin. **IL3** now runs a forbidden radar state (island at peak, unconfirmed) with BL_EN high and no second fault: **16.01 VA first second ≤ 17**, **3.659 VA from 1 s ≤ 5.1**. Chain timing for status byte 2 is given. | §2.5, §2.7, §3.3, §5 IL3 |
| 3 | Live normal VA; heating model through unlock with HU5 | The normal first second and state D are rebuilt with the post-radar rest (REST_MAX + radar AWAKE 12.9 mW + plan parts 5 mW): **15.84 VA / 3.175 VA**, state D **3.227 VA**. A radar-step sensitivity on D gives **3.292 VA (> 3.25, flagged)**. The heating model now runs to **46 s**: onset, lock, 30 s hold-off, the earliest unlock trial and the re-lock, with HU11 CHG_INH, MODE and **HU5 acquisitions** (111 ms windows with Q_CELL closed and MODE = 0) scored per origin, instead of SHED-free time. With the lock: **0 rows worse**; 0 origins lost in any phase. | §3.3, §3.5 |
| 4 | DU6 for intermittent draw and repeated enables | A new **U131 VBR_LOW_SEEN latch** (set by any VBR_OK low, cleared by firmware through PCA9536 P1, read as byte 2 bit 4) catches store draw of any length between polls. **FW-UI-STARVE** charges each such poll interval (≤ 15 ms) to a per-session total and locks at **50 ms**. The bound **≤ 7.98 mJ per session** covers trips, re-enables, unlock trials and warm resets regardless of their number (re-enables are capped at 4 per session in RTC anyway). Margin **+55.7 mJ**. | §2.6, §3.6 |
| 5 | Latch preset/clear overlap; missed edge | The latch is now **level-set**: PRE̅ = NOR(TRIP, FORCE) (**U128 SN74LVC1G02**) and CLR̅ = NAND(T_UP, PRE̅) (**U125**), so a clear needs PRE̅ = 1 and the two can never be active together except for a gate skew of a few ns, during which Q = 1 (dark). PRE̅ also enters the **U121 AND3** directly, so TRIP or FORCE removes the branch even if U124 fails. There is no edge to miss. A late set of 10 ms is still modelled at T_off min: **≤ 4.904 VA**. P-OC4 is reconciled: the off interval from the set or the first force assertion is ≥ T_off min for every force pulse. | §2.4, §3.2, §5 P-OC4 |

## 1. Summary

| Item | Plan result | Requirement |
|---|---|---|
| Trip current (min / nom / max) | **562 / 592 / 623 mA**; release 540–598 mA | above the normal peak |
| Filter τ (min / nom / max) | **28.7 / 30.2 / 31.7 ms** | averages TX bursts and inrush |
| Worst legal normal filtered peak (τ min) | **526.0 mA**, margin **+6.9 %**; sensitivity (every throttle settle 19 ms) 552.3 mA (+1.8 %) | no nuisance trip |
| Worst single fault from 1 s (closed loop) | **4.992 VA** (was 5.737); late set 10 ms ≤ 4.904 VA | ≤ 5.1 VA |
| First second, single fault | **16.66 VA** | ≤ 17 VA |
| First second, normal (live loads, new I_OS) | **15.84 VA**; from 1 s **3.175 VA**; with the real AWAKE frame train **15.91 / 3.203 VA** | ≤ 16 / ≤ 3.25 VA |
| IL3 ordering error (radar forbidden state, BL_EN high) | **16.01 VA** first second; **3.659 VA** from 1 s | ≤ 17 / ≤ 5.1 VA |
| State D from 1 s (live loads, new I_OS) | no frames, Wi-Fi δ sweep **3.233 VA**; real AWAKE frames with FW-RADAR-EN-HOLD **3.2334 VA** (margin 0.0166); without the hold (forbidden) 3.2648, reviewer counterexample 3.2533 | ≤ 3.25 VA |
| U90 backstop minimum | RILIM 76.8 k → **64.9 k**: I_OS **360 / 406 / 459 mA** (1.127 × the 320 mA need) | ≥ 1.10 × 320 mA |
| R_S replica, corrected pre-O2 / with O2 | **0.972 W** / **0.474 W** (margin +0.526 W) | < 1.0 W trip min |
| Rework §4 state G / heating path | sustained G load **unreachable**; through lock, hold-off and unlock with FW-UI-LOCK rev 4 **no worse than baseline (0 rows)**; without the lock 8 rows worse | unreachable or fixed |
| Off-time T_off | **0.462–1.199 s** from the trip origin; a force at the clear 0.246 s (0.19 ms pulse; not a retry spacing); T_ARM **1.30 s** | — |
| Reset-class permit | FORCE from PANEL_RST_out at every system reset edge; branch, LED, store boost and radar off until a confirmed UI_ALLOW = 0 write | every reset class |
| Lock counter | per lock episode in RTC; READY trips only; 4 → retry_limit until a cold power-up | counter ruling |
| DU6 debit | **≤ 9.42 mJ** per session (margin **+53.1 mJ**); DU8 per shed 98.84 mJ | 0.779 J reserve unchanged |
| R96 drop / V_SYS min | **≤ 23.9 mV** / **3.176 V** | ≥ P8 3.15 V |
| New S31 pins | **none** (UI_ALLOW and STARVE_CLR̅ on a new PCA9536 I²C expander; there is no spare GPIO) | none |
| Interlock | **0 new gates** for the permit (spare input of the existing BL_EN_out AND3); +1 1G08 (U130) closes the E CTRL gap; the U126 input moves from WDO to the existing PANEL_RST_out net | ≤ one gate, no new S31 pin |
| Cost Δ per unit (qty 1 / 2 / 10 / 100) | **+47.60 / +23.80 / +9.98 / +5.70** | — |

## 2. Circuit

### 2.1 Sense and trip

```
LMR38020 out (FB node) ──R96 20 mΩ── VBUCK (all loads: U90 branch, radar island, rest)
R96 ──U118 INA186A3 (100 V/V)──Rt 715 k──┬──Rb 523 k── GND
                                          C96 100 nF C0G (τ = R_par · C)
                                          └── U119 TLV4041R5 IN → TRIP (high above the trip)
```

- R96 senses the **total** VBUCK current. The independence argument from rev 1
  is unchanged: O2 shares no part with the §17.2 single-fault list. Its own
  failures are in §2.8.
- **BRANCH_ON′ = BRANCH_ON ∧ OC_OK ∧ PRE̅** (Q-R17 variant ii; U121 is now an
  **SN74LVC1G11 AND3**, BRANCH_ON = ¬SHED ∧ RUN_ON_AC). It replaces BRANCH_ON
  at U90 EN, at the throttle zero and at the U117 radar latch clear. The PRE̅
  input removes the branch directly whenever TRIP or FORCE is high, even with
  U124 failed. SHED, HU5, Q_CELL and DU8 are untouched.

### 2.2 Tolerance stack (out §1)

| Term | Value | Source |
|---|---|---|
| R96 WSLP1206R0200FEA | ±1.5 % (1 % + 75 ppm/K × 65 K) | Vishay WSLP [verify TCR] |
| U118 INA186A3 gain | ±1.0 %; V_OS ±50 µV | TI SBOS318B §7.5 |
| Rt/Rb 0.1 % | ratio ±0.2 % | Yageo RT0603BRD07 |
| U119 V_IT+ / V_IT− | 0.490–0.510 / 0.4704–0.4896 V | TI SNVSB04C §6.5 |
| C96 | 100 nF C0G ±5 % | Murata GRM31C5C1H104JA01L |

The model pairs the trip and release from the same part: trip max 623 mA with
release max 598 mA for VA, and trip min 562 mA for nuisance trips. The
hysteresis can be ≈ 0; the latch, not the hysteresis, makes each trip a single
event.

### 2.3 Backstop minimum (U90 RILIM)

RILIM 76.8 k gives I_OS 303 / 345 / 392 mA, **below the 320 mA need**.
**RILIM → 64.9 k** gives 360 / 406 / 459 mA. Every VA case uses the new I_OS
max.

### 2.4 OC latch (level-set) and off-time timer

```
FORCE   = ¬(SUP_OK ∧ PANEL_RST_out ∧ UI_ALLOW)   U126 SN74LVC1G10 (NAND3), active high
PANEL_RST_out = PANEL_RST ∧ WDO               existing 1G08 (also RESETX); rev 4: replaces WDO at U126
PRE̅     = ¬(TRIP ∨ FORCE)                   U128 SN74LVC1G02 (NOR)   → U124 PRE̅ and U121 input
CLR̅     = ¬(T_UP ∧ PRE̅)                     U125 SN74LVC1G00 (NAND)  → U124 CLR̅
U124 SN74LVC1G74: CLK = GND, D = GND;  Q = OFF,  Q̅ = OC_OK
Q ──R_T 453 k── C_T 10 µF (C97) ── U120 TLV4041R5 IN → T_UP
Q97 BSS138 + R_D 10 Ω across C_T; gate = OC_OK ∨ FORCE   (U129 SN74LVC1G32)
```

- **Set is level-sensitive and dominant.** Q = 1 whenever TRIP or FORCE is
  high; there is no clock edge, so there is no edge to miss.
- **Clear needs PRE̅ = 1.** CLR̅ can only go low while PRE̅ = 1, so PRE̅ and
  CLR̅ are never low together in steady state. The only overlap is the U125
  propagation skew (≤ 5 ns [verify LVC t_pd at 3.3 V]) when TRIP or FORCE rises
  during a clear, and the '74 resolves PRE̅ ∧ CLR̅ low as Q = Q̅ = 1: OC_OK = 1
  for ≤ 5 ns while U121 already sees PRE̅ = 0, so **the branch is never
  permitted**, not even briefly.
- Q98 and the 100 k CLR̅ pull-up are removed (rev 2). A 100 k T_UP pull-up is
  fitted only if the TLV4041R5 output is open-drain [verify SNVSB04C §7].

| State | TRIP | FORCE | PRE̅ | CLR̅ | Q (OFF) | OC_OK | U121 (branch) | Q97 (C_T) |
|---|---|---|---|---|---|---|---|---|
| Forced (SUP_OK, PANEL_RST_out or UI_ALLOW low; any S31 reset, §2.6.3) | any | 1 | 0 | 1 | 1 | 0 | off | on (held 0 V) |
| Run, no trip | 0 | 0 | 1 | 1 | 0 | 1 | BRANCH_ON | on (held 0 V) |
| TRIP high | 1 | 0 | 0 | 1 | 1 | 0 | off | off (charging from Q) |
| T_off running, TRIP low | 0 | 0 | 1 | 1 | 1 | 0 | off | off (charging) |
| C_T > V_IT+, TRIP low | 0 | 0 | 1 | 0 | → 0 | → 1 | BRANCH_ON | on: C_T below V_IT− in ≤ 0.52 ms, CLR̅ releases |
| C_T > V_IT+, TRIP or FORCE high | 1 / any | 0 / 1 | 0 | 1 | 1 | 0 | off | off / on |
| Power-up (V_SYS rising) | any | 1 (SUP_OK low, UI_ALLOW pull-down) | 0 | 1 | 1 | 0 | off | on |

- **Minimum off-time (out §3).** T_off is **0.462 s** at R_T −1 %, C_T −30 %,
  V_SYS max, +0.10 µA charging leakage and V_IT+ min. The maximum is
  **1.199 s** (V_SYS min 3.176 V after the R96 drop; rev 3 used 3.200 V and
  1.188 s). A legal re-trip after a clear takes ≥ 4.8 ms (19 τ_d), so the next
  T_off starts from ≈ 0 V. The stress re-trip (radar at peak continuously)
  takes ≥ 0.92 ms, leaving ≤ 13.01 mV and T_off ≥ **0.451 s**.
- **Two timing origins (rev 4, P-OC4).** The **trip origin** sets every retry
  spacing (C_T is held at 0 V while the branch runs). A force arriving at or
  just after a clear is a **force-release origin**: it can leave C_T partly
  charged, so the branch can come back sooner after the release (0.246 s for
  a 0.19 ms force at the clear), but it only removes an enable the clear had
  already granted and is not a retry spacing. Firmware forces are ≥ 5 ms and
  always give a full T_off. Table and budgets: §3.7.
- **Power-up, brownout and warm resets.** UI_ALLOW is low from POR (4.7 k
  pull-down) and PANEL_RST is low from every S31 reset edge (10 k pull-down)
  until firmware confirms the UI_ALLOW write after the first valid poll, so
  FORCE holds through the whole S31 boot (≫ the 2.06 ms discharge) and the
  first T_off starts from ≤ 1 mV (§2.6.3). A SUP_OK pulse shorter than 2.06 ms
  leaves a residual that shortens T_off (T_off(0.1/0.2/0.3 V) =
  0.373/0.282/0.187 s); §3.2 covers every residual down to T_off = 0 as a
  fault variant. The SUP_OK release delay is [verify] (TPS3430/supervisor
  datasheet at apply).
- The TRIP release with the branch off takes ≤ 20 ms. The filtered rest is
  ≤ 443 mA (legal) and 535 mA (stress), both below the release min of 540 mA,
  so the clear is never blocked.

### 2.5 Panel/radar interlock and the physical LED shutoff

E wiring: BL_EN = GPIO23 (on/off) and BL_PWM = GPIO22 (dimming). The existing
AND3 output BL_EN_out = BL_EN ∧ WDO has a spare input (SHED̅ was dropped by
Q-W5). **BL_EN_out = BL_EN ∧ WDO ∧ BL_PERMIT.** The DU8 latch CLK stays on the
raw BL_EN↑, so the ≤ 20 µs re-arm pulse still works with BL_PERMIT = 0.

**Physical shutoff path (rev 3).** **TPS61169 CTRL = BL_PWM ∧ BL_EN_out**
through a new **U130 SN74LVC1G08**. In rev 2 BL_PWM reached CTRL directly,
which left the boost on whenever PWM was high; that gap is closed.
- CTRL is the TPS61169's only enable (TI SNVSA40B §7.3/§7.4; 300 kΩ internal
  pull-down). CTRL low removes the LED current reference at once (PWM dimming
  chops the reference), so the LED current falls within the loop response;
  the device shuts down after t_SD 2.5 ms low. The part that removes the LED
  current is **the TPS61169 itself, commanded through U130**.
- With the boost off, the DC path V_BR → inductor → diode → LED string stays.
  It carries no current as long as the string's low-current V_F exceeds V_BR
  max 3.5 V [verify the Newhaven backlight V_F at 10 µA; the string is ≥ 2
  white LEDs in series per E]. Flag F-R3-1.
- The same BL_EN_out drives the **U94 store boost EN**, so the store stops
  feeding V_BR too.
- **What it blocks:** the LED string (CTRL) and the store boost (EN). The panel
  logic, the RGB interface and the touch controller are non-branch REST loads
  on VBUCK and are **not** gated. The interlock therefore earns **zero line-VA credit**.
  The normal 3.25 VA bound from 1 s still relies on FW-RADAR-VA
  ordering. **Q-R18 ruled (#8 7681802664):** an S31 ordering error is a single
  fault, judged against the single-fault limits (≤ 5.1 VA from 1 s, ≤ 17 VA in
  the first second); IL3 scores it (§3.3).

**BL_PERMIT node:**
- 10 k pull-up to V_SYS;
- **47 k pull-down** (an open pull-up fails dark; rev 2 used 1 M);
- **Q99 BSS138, gate = U124 Q** (replaces D96 BAT54WS + 470 Ω): any latch set
  or force pulls the permit low;
- a companion STM32L431 FT open-drain pin with internal pulls off. Not SWD,
  not PA11/PA12, not PC3; chosen at schematic.

Levels (V_SYS 3.200–3.533 V; R96 drop gives 3.176 V min):
- **High:** 3.176 × 47/(47 + 10) − 6.65 µA × 8.25 k = **≥ 2.56 V**, above
  LVC V_IH 2.0 V. Upward leakage budget 6.65 µA = LVC1G11 I_I 5 µA + HC165
  1 µA + STM32 FT 0.15 µA [verify each]. With an unpowered companion FT pin at
  20 µA [verify DS11453 injection]: ≥ 2.40 V.
- **Low via Q99:** 0.35 mA × R_DS(on) ≤ 10 Ω ≈ **3.5 mV**.
- **Low via the companion pin:** ≤ 0.4 V at 0.35 mA.
- **Floating (pull-up open):** 47 k to GND with ≤ 6.65 µA leakage = **≤ 0.31 V**,
  below V_IL 0.8 V: fail-dark.
- **A121 ENABLE:** 100 k pull-down. V_IL ≤ 0.10 × VIO = 0.18 V, and I_IL
  < 1 µA gives ≤ 0.1 V (A121 datasheet v1.1, ENABLE F10).

**Permit truth table (deterministic across reset, power-up and hang):**

| Condition | Companion pin | U124 Q | BL_PERMIT | BL_EN_out | CTRL / U94 EN | Note |
|---|---|---|---|---|---|---|
| V_SYS off | — | — | 0 | 0 | 0 | |
| Power-up, SUP_OK low or T_off running | any | 1 | 0 | 0 | 0 | the latch is forced |
| S31 in reset (any class: WDO, BOD, software, panic, WDT) | any | 1 (PANEL_RST_out low forces) | 0 | 0 | 0 | BL_EN pull-down; PANEL_RST pull-down; §2.6.3 |
| PANEL_RST low (boot until the confirmed write; lock-write fallback; panel re-init) | any | 1 | 0 | 0 | 0 | rev 4 |
| S31 hung (WDO asserted) | any | 1 | 0 | 0 | 0 | WDO in BL_EN_out and in FORCE |
| RADAR_EN low (island and companion unpowered) | high-Z | 0 | 1 | BL_EN | BL_EN ∧ PWM | normal dark-radar state |
| Companion in reset (NRST low) | high-Z | 0 | 1 | BL_EN | BL_EN ∧ PWM | A121 off by the ENABLE pull-down |
| Companion running, radar not in LP | low | 0 | 0 | 0 | 0 | asserted before A121 ENABLE |
| Companion running, LP confirmed | high-Z | 0 | 1 | BL_EN | BL_EN ∧ PWM | |
| Companion hung, pin low | low | 0 | 0 | 0 | 0 | fail-dark; FW-RADAR-EN recovery |
| Companion hung, pin released, A121 active | high-Z | 0 | 1 | BL_EN | BL_EN ∧ PWM | **not gated**: FW-RADAR-VA (unconfirmed → RADAR_EN low); IL3 bounds the error |
| OC trip | any | 1 | 0 | 0 | 0 | the LED is gated before U90 opens (3 ms) |
| UI_ALLOW low (FW-UI-LOCK) | any | 1 | 0 | 0 | 0 | |
| Pull-up open | any | any | 0 (47 k) | 0 | 0 | fail-dark, detectable (byte 2 bit 1) |
| Q99 open | any | 1 | as the companion | BL_EN | BL_EN ∧ PWM | detected: byte 2 OC_OK = 0 with BL_PERMIT = 1 → firmware drops BL_EN; U90 is still off (U121) |
| Q99 short (D–S) | any | any | 0 | 0 | 0 | fail-dark |
| U130 output stuck high | any | any | any | any | 1 | LED follows the branch supply only: U90 off by U121 on a trip, store boost off by BL_EN_out; P-OC8 |

### 2.6 UI_ALLOW, STARVE_CLR̅, reset classes and FW-UI-LOCK rev 4

#### 2.6.1 U127 and the lock write

- **Pin.** E has **0 spare GPIO** (GPIO43 is DCX, GPIO37 a reserved strap,
  §14.7). **U127 PCA9536DGKR on the existing MCU I²C at 0x41**: P0 =
  UI_ALLOW, **P1 = STARVE_CLR̅** (10 k pull-up), P2/P3 unused (inputs, tied).
- **Q-R19 ruled (#8 7681802664): U127 accepted, subject to the address map and
  a fail-safe power-up default.**
  - **Address map** (MCU I²C): FT5426G 0x38, **U127 PCA9536 0x41** (fixed),
    SHT45 0x44, OPT3001 0x45–0x47 (all three reserved), companion 0x52. No
    collision. To record in parts §14.7.
  - **Fail-safe power-up default = locked.** The PCA9536 powers up with all
    I/O as inputs. UI_ALLOW has a **4.7 k pull-down**, so at power-up FORCE = 1:
    the latch is forced, U90 is off and BRANCH_ON′ = 0 (radar off) until
    firmware drives P0 high. Lead confirmed this locked, dark default.
  - **Pull-down value, verified** against TI SCPS125H (rev H, March 2022),
    §6.5 and §8.3, read 2026-12-13: input-mode P-port pull-up 100 kΩ typical,
    guaranteed I_IL ≤ 100 µA at V_I = GND. A 10 k pull-down gives 1.0 V worst
    case (above LVC1G10 V_IL 0.8 V) and fails; **4.7 k gives ≤ 0.47 V**.
    Driven high: V_OH ≥ 2.6 V at 8 mA; load 0.70 mA (≈ 2.3 mW, inside the
    5 mW plan-parts allowance in the model rest).
  - **POR errata (SCPS125H §10.1).** U127 can miss its POR if V_CC ramps
    outside Figure 10-1; the port state is then undefined. Stuck low is
    fail-dark; stuck high is now also fail-dark through PANEL_RST (§2.6.3,
    §2.8). Gate 2b: check the 3.3 V ramp against Figure 10-1 [verify].
- **I²C bound.** A one-byte output-register write is ≈ 73 µs at 400 kHz. On a
  NACK: 3 attempts, then bus recovery (9 SCL + STOP), then 3 more. The effect
  is **≤ T_LOCK_W 12 ms** after the deciding poll; the PCA9536 output is valid
  ≤ 200 ns after the ACK.
- **Confirmed write (rev 4).** A write is confirmed only by the input register
  **and** byte 2 bit 3 from a 165 poll that **started after** the write ACK. A
  NACK, a timeout, a mismatch or a read-back from a poll that started before
  the ACK is **not** a confirmed write.
- **Fallback on an unconfirmed lock write (rev 4):** PANEL_RST low (U126 forces
  the latch through PANEL_RST_out, independent of U127), BL_EN low, UI_LOCK_FAIL
  to HA, the write repeated every poll. PANEL_RST is released only after a
  confirmed write. The panel is held in reset meanwhile (dark; re-init after
  release). This replaces rev 3's "BL_EN low and the hardware T_off retry", so
  a failed lock write no longer falls back to the no-lock retry rows.

#### 2.6.2 FW-UI-LOCK rev 4 state machine

Polls every 10 ms; "valid poll" per DU8; a confirmed write per §2.6.1.

| State | Entry | UI_ALLOW | Exit |
|---|---|---|---|
| BOOT | any reset (§2.6.3) | 0 (pull-down or retained, forced by PANEL_RST low) | after the first valid poll: write UI_ALLOW = 0, confirm, release PANEL_RST; then **cold (POR)** → ARMING once (the immediate trial, no touch); **warm, RTC LOCKED** → LOCKED (hold-off and counter continue, no trial); **warm, RTC not locked** → ARMING at the next branch request; **RTC CRC invalid and not POR** → LOCKED with counter = 3 |
| READY | a valid poll in ARMING with OC_OK = 1 | 1 | **counted trip** (c): a valid poll with OC_OK = 0 and the UI_ALLOW read-back = 1 (the drop was latched while the branch was enabled and past its ready window) → LOCKED; uncounted locks: (a) a DU8 failed retry read-back and (b) the second recurrence of a shed ≤ 1 s after the previous clean read-back (cause low_line); (s) the FW-UI-STARVE cap (cause starve) |
| LOCKED | any lock, STUCK_OFF, power-up | 0 | hold-off expired (continuous SHED = 0 with valid polls for the hold-off, 30 s initially) **and then a touch** → ARMING; with the counter at 4, no exit until a cold power-up (cause retry_limit) |
| ARMING | the release write, confirmed (read back 1) | 1 | a valid poll with OC_OK = 1 → READY; **T_ARM 1.30 s** without one → STUCK_OFF |
| STUCK_OFF | ARMING timeout | 0 | cause branch_not_ready; **not counted**, no hold-off doubling; next trial at the next 30 s hold-off + touch |

- **T_ARM 1.30 s** ≥ T_off max 1.199 s + U90 t_on 3 ms + 5 polls + the poll
  watchdog 15 ms = 1.267 s (out §3). ARMING is never counted: OC_OK = 0
  during T_off is expected. A fault that trips again faster than a poll after
  the clear also lands in STUCK_OFF (fail-dark, not counted). ARMING also
  sends FW-RADAR-EN-HOLD before the release write (§3.3).
- **Lock counter (counter ruling #8 7682909049).**
  - Kept **per lock episode in RTC** with a CRC. An episode starts at the
    first counted trip.
  - **Only READY read-back trips (c) count.** STUCK_OFF and ARMING timeouts
    never count; low_line (a/b) and starve (s) locks do not count either,
    since they have their own bounds (DU8 per shed, the STARVE cap) [UX/lead
    to confirm; flag F-R4-6].
  - **Reset:** after **10 continuous minutes in READY with no READY trip**.
    A screen sleep does not reset the counter; the 10 min restarts at the next
    READY.
  - **4 trips** → LOCKED until a cold power-up, `display_fault = retry_limit`,
    an immediate HA repair. Heating is unaffected.
  - **Abnormal warm resets** (panic, any WDT, BOD, WDO) with the RTC record
    showing ARMING or READY at the reset count as one trip in the episode;
    `esp_restart` (OTA, configuration) does not. This keeps the earlier
    ruling ("a warm reset counts against the 4-re-enable cap") for resets
    that can be fault-induced, so a reset loop under a display fault stays
    capped at 4 enables per episode, the assumption behind the §3.5 "with the
    lock" rows [lead to confirm; flag F-R4-5].
  - A warm reset never gets the immediate trial (lead ruling). The
    hold-off is not kept across a POR (UX condition 5).
- **Hold-off.** 30 s; a counted trip within 2 s of a trial doubles it (cap
  1 h); it resets to 30 s after 10 min unlocked (UX condition 6).
- **ARMING and touch (UX item 5).** Touches while LOCKED are discarded and do
  not extend the hold-off. The first touch after the hold-off starts ARMING
  and does nothing else; touches during ARMING are discarded and do not
  restart it. The backlight comes up only at READY, after a valid VBR_OK = 1
  (DU5), on a fully rendered Home frame. **DU8 records this path (≤ T_ARM
  1.30 s + one frame) as the labelled exception to the ≤ 300 ms dark-touch
  target.**
- **While locked:** the latch is forced, U90 is off independent of SHED;
  BRANCH_ON′ = 0, so U117 clears (radar off, presence "unknown"); the panel is
  dark; **thermostat control is unaffected**; DU8 re-arms continue with the
  branch off.
- **Causes and HA (UX item 4; ux-wake-buffer v1.5 §6.1.1 @ dc8a2ac).**
  `display_state = locked`, presence `unknown`, one `display_fault` sensor:

| display_fault cause | Firmware event | Lock rule | HA |
|---|---|---|---|
| low_line | UI_SHED_PERSIST | (a), (b) | per §6.1.1; repair if locked > 10 min |
| display_overcurrent | UI_OC_FAULT | (c), counted | repair (UX condition 4) |
| branch_not_ready | UI_BR_NOT_READY | STUCK_OFF, not counted | repair on the 2nd STUCK_OFF in a row or > 10 min; after a later successful trial, the (c) power-fault alert |
| starve | UI_BRANCH_FAULT (starve) | (s) | info "Screen was off · power supply was weak"; ≥ 3 in 24 h escalates to the alert and a repair |
| retry_limit | UI_BRANCH_FAULT (retry_limit) | 4th counted trip | immediate repair; locked until a cold power-up ("off for at least 10 s", §2.6.5) |

  UI_LOCK_FAIL (an unconfirmed lock write, §2.6.1) is a separate diagnostic,
  not a `display_fault` cause, with the repair "have the thermostat checked".
  After an unlock the cause message is shown once (UX condition 2).
- **UX impact (flag to UX, unchanged).** In a genuinely weak line with no
  fault (baseline 17.5 VAC corners), rules (a) and (b) can lock the display
  with a 30 s hold-off; heating is already XC_BLOCKED_INH there in the
  baseline.

#### 2.6.3 Reset classes (parts finding 2)

**Hardware.** FORCE = ¬(SUP_OK ∧ PANEL_RST_out ∧ UI_ALLOW), PANEL_RST_out =
PANEL_RST ∧ WDO (existing 1G08, also RESETX). PANEL_RST is S31 GPIO24 with a
10 k pull-down (parts §14.7 row 24). Every S31 **system** reset returns the
GPIO matrix to its default (input) [verify S31 TRM reset scope], so the pull-down
takes PANEL_RST low from the reset edge, FORCE goes high and:
- the latch sets (PRE̅ = 0): U121 removes U90 EN (off ≤ 3 ms), Q99 pulls
  BL_PERMIT low, so CTRL and the U94 store boost EN are low at once;
- BRANCH_ON′ = 0 clears U117: the radar island is off; RADAR_EN also has its
  pull-down;
- C_T is held at 0 V for the whole boot (≫ 2.06 ms), so the first enable after
  the release starts a full T_off ≥ 0.462 s;
- BL_EN has its pull-down; SHED is the reset default.

This holds whatever U127 retained, so a warm reset with UI_ALLOW = 1 and SHED
cleared is no longer a permit. **Level check:** if the pad's default pull is a
pull-up (≈ 45 kΩ typ [verify S31]), the node sits at ≈ 3.3 × 10/(10 + 45) =
0.60 V, below LVC V_IL 0.8 V but thin (flag F-R4-4). The fallback is 4.7 k:
0.31 V, +2.3 mW while driven high; with U127's 2.3 mW and BL_PERMIT's 0.19 mW
that is 4.8 mW of the 5 mW plan-parts allowance.

**Firmware rules.**
- A **bootloader hook** drives PANEL_RST, BL_EN and RADAR_EN low before
  anything else (defence in depth; the hardware does not depend on it).
- **App boot:** (1) the first valid poll; (2) read the reset reason and the
  RTC record (CRC); (3) write UI_ALLOW = 0 and confirm it (§2.6.1); (4)
  release PANEL_RST; (5) the FSM decides (BOOT row). An unconfirmed write keeps
  PANEL_RST low (dark, UI_LOCK_FAIL).
- No `gpio_hold` on PANEL_RST, BL_EN, RADAR_EN or the I²C pins; **no deep
  sleep**; **CPU-only resets are not used**: every WDT stage is configured for
  a system reset [verify IDF `esp_restart` is a system reset on the S31].
- PANEL_RST pulses (panel re-init) are **≥ 5 ms**, so they always start a full
  T_off. Coupling (flag F-R4-3): a run-time panel re-init forces the branch
  off, so the display is dark for ≤ T_ARM 1.30 s and goes through ARMING.

| Reset class | From the reset edge | U127 | Branch / LED / store boost / radar until the confirmed write | Counter (§2.6.2) |
|---|---|---|---|---|
| V_SYS POR (cold) | SUP_OK low and PANEL_RST low force | POR: inputs, 4.7 k → UI_ALLOW 0 | off / off / off / off | new episode; one immediate trial |
| S31 brownout (BOD) | system reset: PANEL_RST low | may retain P0 (U127 POR only below its V_POR [verify SCPS125H]) | off | abnormal: counts if ARMING/READY |
| TPS3430 WDO | WDO low: PANEL_RST_out low and the S31 reset | retained | off | abnormal: counts if ARMING/READY |
| System resets: software (`esp_restart`), panic, IWDT, TWDT, MWDT, RTC-WDT | system reset: PANEL_RST low | retained | off | panic/WDT count; `esp_restart` does not |
| Deep-sleep wake | not used (firmware rule) | — | — | — |
| CPU-only reset | not used (WDT configured for system reset) | — | — | — |

RTC CRC invalid without a POR reason: LOCKED with counter = 3 (one trial
left; flag F-R4-7). Bench: IL9 (each class), IL5 (iii) and IL7.

#### 2.6.4 FW-UI-STARVE rev 4 (parts finding 3, UX item 3)

U131 VBR_LOW_SEEN (SN74LVC1G74: PRE̅ = VBR_OK, CLR̅ = STARVE_CLR̅, D = CLK =
GND, Q → byte 2 bit 4) latches any store draw (VBR_OK low) since the last
clear, however short. The store feeds V_BR only while V_BR is below the boost
set point (3.106 V), i.e. exactly while VBR_OK is low.

**Rev 3 disclosure.** Rev 3 charged every poll with bit 4 = 1, BL_EN high and
SHED = 0 in any session. That nuisance-trips in legal operation: the DU3 legal
radio patterns in DU1 take V_BR to 2.81–3.11 V (below VBR_OK 3.17 V
falling), and a radar frame in DU1 can sag V_BR for its 8 ms. Rev 4 replaces
it. Counter in RTC, per DU1 session; inactive outside DU1, where the DU6
reserve does not exist.

1. **Clear only after a 1.** STARVE_CLR̅ is pulsed only after a snapshot that
   read bit 4 = 1; its completion time c_k (≤ 12 ms after the snapshot, S31
   timestamp after the write ACK) is recorded.
2. **Charge span.** An observation with bit 4 = 1 at snapshot s_k charges
   c_k − (c_(k−1) if the previous snapshot read 1, else s_(k−1)). Every
   instant since the last effective clear is inside some charged span,
   including the snapshot→clear gap. A single span is ≤ 15 + 12 ms.
3. **Interval class** (one per span, by its two bounding snapshots): **DU8** if
   SHED = 1 at either end (including the post-clear recovery ≤ 2 ms [E], now
   in the DU8 per-shed bound); **BL-OFF** if BL_EN is low at both (no LED, no
   draw; firmware drops BL_EN at the first poll with OC_OK = 0 and raises it
   only at READY after a valid VBR_OK = 1); **LEGAL-RF** if the span lies wholly
   inside a scheduled DU3/DU9 radio block or an S31-paced radar frame, each
   extended by T_REC_RF 20 ms [E], and bit 4 reads 0 at the first snapshot
   after the extended window (an overrun charges the span); **STARVE**
   otherwise. **Mixed spans** (SHED or BL_EN changed between the snapshots)
   go to STARVE in full unless SHED = 1 at either end.
4. **Cap.** At 50 ms charged: BL_EN low at that poll, LOCKED (cause starve).
5. **Warm reset.** If bit 4 = 1 at the first poll after a reset, charge the
   poll watchdog + T_CLR (BL_EN was low from the reset edge).

**FW-RADAR-DU1-PACE.** In DU1 the companion runs AWAKE frames only on an S31
FRAME_GO (the EN-HOLD command set), which S31 issues ≥ 19 ms clear of its
radio blocks, so radar sag is excused by schedule.

**No-nuisance analysis (UX item 3).**

| Legal scenario | Why it cannot charge STARVE |
|---|---|
| MI buffered wake (healthy line) | not DU1: STARVE inactive; and BL_EN stays low until a valid VBR_OK = 1 (DU5) |
| Q-B4 charge cap, P-QB4 DU1–DU10 | the cap limits store charging, not V_BR draw; in DU1 CHG_INH holds the charger; outside DU1 STARVE is inactive |
| DU3 / DU9 legal radio in DU1 | LEGAL-RF class (excused, with the overrun check) |
| Paced radar frames in DU1 | FW-RADAR-DU1-PACE: LEGAL-RF |
| DU8 shed and re-arm | DU8 class, its own per-shed budget |
| DU5 late-ready, DU7 | BL_EN low until a valid VBR_OK = 1: BL-OFF |
| First light (store at 0 V) | BL_EN low until VBR_OK; not DU1 |

**IL5 model** (U131 flip-flop and the rules above; polls 10 ms with every
third 15 ms; clear completion 0.5 / 6 / 12 ms after the snapshot; single
pulses and trains every 7 / 10 / 23 / 100 ms of 0.2 / 1 / 5 ms at 0.5 ms phase
steps over 30 ms, run to the lock): 2700 cases, **0 with charged < true at any
snapshot**, true draw at the lock ≤ **44.5 ms** (bound 78 ms), worst
charged/true ratio 1.36.

**Residuals (flags).** Draw strictly inside an excused LEGAL-RF window is
uncounted (F-R4-1); a branch-side single fault is not radio-correlated, and
IL5 injects a radio-correlated periodic droop to show the overrun check
catches anything that outlasts the window. P_LED assumes the LED is the only
V_BR load in DU1; a V_BR-side load fault could draw up to the TPS61021A switch
limit (3 A typ [verify max, SLVSDM0]), outside the O2 fault set and
pre-existing (F-R4-2).

#### 2.6.5 Cold power-up (UX item 2)

A cold power-up is the POR reset reason (V_SYS below the supervisor). After
the mains goes off, AC_FAIL is detected in ≤ 63 ms, the last gasp (steps 1–4)
runs ≤ 4.2 s on the hold-up cell, and step 5 releases RUN_HOLD so V_SYS
collapses. **An off time ≥ 4.3 s guarantees a cold start** with live firmware;
with hung firmware, WDO (1.84 s) + boot + the last gasp gives ≈ 6.5 s [E]. The
retry_limit repair says **"turn the power off for at least 10 s"**. A shorter
interruption that the hold-up rides through is not a power-up and does not
clear retry_limit.

### 2.7 Status byte 2 (third SN74HC165, U123, at the far end of the chain)

| Bit | Signal | Valid |
|---|---|---|
| 0 | OC_OK | 1 = branch permitted |
| 1 | BL_PERMIT | node level |
| 2 | TRIP | comparator, raw |
| 3 | UI_ALLOW (read-back of the U127 output) | |
| 4 | **VBR_LOW_SEEN** (U131 Q) | 1 = store drew since the last STARVE_CLR̅ |
| 5 | GND | unused input tied low |
| 6 | 1 (V_SYS) | reference |
| 7 | 0 (GND) | reference |

- U123 is the last stage: its QH feeds the existing chain's SER input end, so
  byte 2 is shifted out **after** the existing 16 bits and **no existing bit
  position moves**. U123 SER is tied to GND.
- Timing: +8 SCLK on SPI3 (shared with the ADC; clock per the existing HAL
  setting [verify]). SN74HC165 f_max is 5 MHz at V_CC 2 V and higher at 3.3 V
  (TI SCLS116H §6), so the existing clock is within limits. At 1 MHz the
  extra byte costs 8 µs per 10 ms poll.
- The poll period (10 ms), the poll watchdog (15 ms) and the validity rules
  are unchanged. A byte 2 with bit 6 ≠ 1 or bit 7 ≠ 0 invalidates the whole
  poll (stuck chain).

### 2.8 Front-end, latch and lock fault states

| Fault | Fail state | Detection |
|---|---|---|
| U118 stuck high, U119 stuck high, Rb open, C96 open | trips at once: branch off, fail-dark | byte 2 TRIP = 1 at rest; FW-UI-LOCK (c) or STUCK_OFF |
| U118 stuck low, Rt open, C96 short | no trip: back to the pre-O2 state (latent; second fault) | P-OC1 at manufacture |
| U120 stuck high, U125 stuck low, C_T open | fast retry (T_off ≈ 0): the T_off = 0 variant, ≤ 4.992 VA | P-OC4 |
| Q97 short, U120 stuck low, U125 stuck high | stays off: fail-dark | byte 2 OC_OK = 0 with TRIP = 0; STUCK_OFF |
| Q97 open, U129 stuck low | T_off starts from the residual: covered by the T_off = 0 variant | P-OC4 |
| U129 stuck high | C_T held: stays off, fail-dark | STUCK_OFF |
| U124 Q stuck 1 / OC_OK stuck 0 | fail-dark | byte 2 |
| U124 OC_OK stuck 1 | U121 still sees PRE̅: the branch is off while TRIP or FORCE is high, then on at once (T_off = 0 retry) | byte 2 OC_OK = 1 with TRIP = 1; P-OC8 |
| U128 stuck high (PRE̅ = 1) | no set and no PRE̅ gating: pre-O2 (latent; second fault) | P-OC8 |
| U128 stuck low (PRE̅ = 0) | fail-dark | byte 2 OC_OK = 0 |
| U126 stuck high (FORCE) | fail-dark | byte 2 UI_ALLOW = 1 with OC_OK = 0 |
| U126 stuck low | lock, SUP_OK and PANEL_RST_out forcing lost; trip still works | P-OC8; IL7; IL9 |
| U121 stuck high | U90 EN on regardless: TPS2553 I_OS backstop only (the pre-O2 state; latent) | P-OC8 |
| R96 open | VBUCK loads lose supply: board reset (same class as a buck output-open fault [verify in the §17.2 list]) | — |
| R96 short | no sense: pre-O2 (latent) | P-OC1 |
| Q99 / pull-up faults | §2.5 | byte 2 |
| U127 stuck low | locked: fail-dark | byte 2 bit 3 |
| U127 stuck high | the confirmed write fails: PANEL_RST stays low, so FORCE holds the branch off (fail-dark, panel in reset) | byte 2 bit 3 mismatch; UI_LOCK_FAIL |
| PANEL_RST pull-down open | at a reset the pad default decides [verify S31]; the bootloader hook drives it low; WDO still forces | IL9 |
| U131 stuck low (never sets) | STARVE count lost (latent) | IL5 injection |
| U131 stuck high | STARVE cap in ≤ 4 polls: fail-dark | byte 2 bit 4 |

### 2.9 R96 placement and the downstream rail

R96 sits between the LMR38020 output node, where FB senses VBUCK (regulated
3.391–3.509 V), and every VBUCK load; it is outside the loop.
- Drop: ≤ **23.9 mV** at I_abs 1177 mA (R96 +1.5 %), and 14.2 mV at the
  rail_e V_SYS-min case (0.698 A).
- V_SYS min 3.200 → **3.176 V** using I_abs: +26 mV to P8 3.15 V, and +39 mV
  to the supervisor max 3.137 V.
- The downstream VBUCK min of 3.367 V must be checked against each load's
  minimum input at apply [verify U90, U112, TPS61169].

## 3. Behaviour

### 3.1 No nuisance trip (out §4)

| Case | Filtered peak (τ min) | Margin to 562 mA |
|---|---|---|
| N1 B10: 10 ms 21 dBm burst / 200 ms, TX overshoot 3 ms | 463.2 mA | +21.4 % |
| N2 N1 + U90 enable inrush at I_OS max | 499.0 mA | +12.7 % |
| N3 N2 + radar step 88 mA unthrottled 19 ms at each block | **526.0 mA** | **+6.9 %** |
| N4/N5 DU3 patterns + radar 19 ms + inrush | 496.2 / 485.0 mA | +13.3 / +15.9 % |
| S1 sensitivity: N3 with every throttle settle 19 ms | 552.3 mA | +1.8 % |
| S2/S3 stress: radar at peak continuously (illegal overlap) | 518.9 / 525.2 mA | +8.3 / +7.0 % |

### 3.2 Closed-loop single-fault envelope from 1 s (out §5)

The model runs the filter at τ max 31.7 ms, the trip at its max 623 mA and the
release at its max 598 mA; the level-set latch with T_off min, a clear only
with TRIP low, branch off 3 ms after the set and on at once after the clear;
the radar island on through trips (U117 not credited). Coverage is 24 corners
(17.5–33 VAC, C ±20 %, R_S ±5 %) × 4 phases, 6528 runs, over near / slow
(1.002–1.2 × trip max) / hard (I_OS max) / pulsed / extremal fault shapes.

| Family / variant | Worst VA from 1 s |
|---|---|
| near (no trip, sustained) | 4.825 |
| slow (incl. T_off = 0 and late set) | 4.904 |
| hard (incl. T_off = 0) | **4.992** |
| pulsed | 4.752 |
| extremal | 4.783 |
| late set 10 ms at T_off min (the missed/late-edge model) | ≤ 4.904 |
| *double fault: late set 10 ms + T_off = 0 (not scored)* | *5.292* |

All single-fault rows ≤ 5.1 VA. The late-set variant keeps the branch on for
10 ms after the trip, which the level-set latch cannot do (there is no edge);
it is the reviewer's missed-edge case at a nonzero off-time. Combining it with
T_off = 0 needs two independent failures, so it is reported but not scored.
The sustained rework §4 G load (I_OS max held) is no longer reachable.

### 3.3 First second, live normal loads, IL3 and state D (out §6)

The fault is applied from the event: cold start and 0.3/0.5/1.0 s dropouts,
17.5–33 VAC, C +20 %, R_S −5 %, 8 phases, power-up force ignored
(conservative).
- Fault, first second: hard **16.66**, near 16.31, extremal 16.65 VA (all
  ≤ 17); from 1 s ≤ 4.412 VA.
- **Normal (live).** Rest 873 mW = REST_MAX 855 + radar AWAKE average 12.9 +
  plan parts 5 mW; new I_OS max inrush; cold and 0.3–5 s returns: first second
  **15.84 ≤ 16** VA, from 1 s **3.175 ≤ 3.25** VA.
- **IL3 (ordering error, single fault per Q-R18).** BL_EN raised with the
  radar in a forbidden state (island at peak 311 mW continuously, its AWAKE
  average replaced), no second fault: first second **16.01 ≤ 17** VA, from 1 s
  **3.659 ≤ 5.1** VA.
- **Normal with the real AWAKE frame train (rev 4).** The same 288 runs ×
  frame phase ψ 0…0.9 s after the event, the island at its full peak 311 mW
  for T_FR 8.02 ms once a second on top of the rest (the AWAKE average not
  credited), no EN-HOLD (power-up and AC-return enables are hardware, not
  S31-initiated): first second **15.91 ≤ 16** VA, from 1 s **3.203 ≤ 3.25** VA.
- **State D (rev 4, parts finding 1).** Base max(P_CAP, rest with continuous
  RX) = 1300 mW, 21 dBm burst 10 ms / 200 ms at offset δ 0 / 50 / 100 /
  150 ms, new inrush 1611 mW at 1.5 s, 24 corners × 4 phases, from 1 s. The
  AWAKE frame is the real envelope: island at 311 mW for **T_FR 8.02 ms**
  (Medium nominal frame + hibernate exit at the peak current; the 12.9 mW
  average in the rest is not credited) at 1 Hz, ψ 0…0.975 s in 25 ms steps
  then 2.5 ms around the worst; Wi-Fi bursts at any phase to the frames
  (FW-RADAR-WIFI-SEP not credited).

| Case | Worst sliding 200 ms VA from 1 s | Worst corner | Result |
|---|---|---|---|
| No frames (Wi-Fi δ sweep) | **3.2334** | 33.0 VAC, C ×0.8, R_S ×0.95, phase 0, δ 100 ms | pass |
| AWAKE frames with FW-RADAR-EN-HOLD (all ψ, δ) | **3.2334** | same, ψ 0.280 s | pass, margin 0.0166 VA (thin, F-R4-8) |
| AWAKE frames without the hold (forbidden) | 3.2648 | same, ψ 0.4975 s | > 3.25: forbidden by EN-HOLD |
| Reviewer counterexample (8 ms at peak, 73.3 ms after a burst end; no hold) | 3.2533 | phase 3, δ 0 | > 3.25: excluded by EN-HOLD inside the window |

- **FW-RADAR-EN-HOLD (new, firmware + companion).** Before any S31-initiated
  branch enable (the UI_ALLOW release write, a SHED clear / DU8 re-arm, the
  boot release, a PANEL_RST release), S31 writes HOLD to the companion over
  I²C. The companion ACKs HOLD only when no frame is running and the last
  frame ended ≥ **210 ms** earlier; it then starts no frame until RELEASE, or
  until a 2.0 s auto-expiry. S31 reads the hold state back; **an unconfirmed
  hold drops RADAR_EN** (unconfirmed = off, as RAD-VA3). S31 sends RELEASE at
  OC_OK = 1 seen + **215 ms**; a frame that fell due inside runs at the
  release. Modelled window: [t_en − 0.210, t_en + 0.003 + 0.209] s. Frames
  ≥ 200 ms from the inrush cannot share a 200 ms window with it, and TX alone
  with the inrush is the no-frame row, so every allowed frame/TX/inrush
  combination is ≤ 3.2334 VA. ARMING timing: the hold expiry (2.0 s) exceeds
  the release write + T_ARM + a poll (H_POST + T_ARM + POLL_WD, asserted in
  the model).
- **FW-RADAR-WIFI-SEP** (ruled, #8 7682873568) stays: no radar frame within
  19 ms after a 21 dBm TX burst and no TX while a frame settles. ACKs,
  retries and beacons are not schedulable, so it is **not load-bearing** for
  state D. A hardware PTA coexistence line is optional [verify the S31/C6
  support] (F-R4-9).
- Power-up and AC-return enables are hardware (no hold); they are the
  "normal with the frame train" row above, which passes without the hold.
- **F-R3-3 closed** by EN-HOLD (rev 3 recommended option (i); the hold
  replaces it with an enforceable, acknowledged rule). Bench: **RAD-VA6**.


### 3.4 R_S replica (out §7)

τ 10 s, 40 s runs, 17.5/24/33 VAC, C ±20 %, steady, cold and 0.3 s dropout:
pre-O2 sustained **0.972 W**; with O2, worst **0.474 W**, margin **+0.526 W**.

### 3.5 State G and the heating path through lock and unlock (out §8)

Model (46 s runs: onset at 1.0 s, lock, 30 s hold-off, earliest unlock with an
immediate touch, trial, re-lock, + 10 s deadline):
- LL latch at the band ends 16.33 / 16.62 V; PRE̅ wins;
- DU8 re-arm with the worst delays, one retry, then the persistent path;
- **baseline realistic:** the same corner and AC phase with no fault, the
  branch conducting and the throttle filling it to the set point;
- **HU11** CHG_INH from the half-cycle valley (< 17.0 V for 1 s enters,
  > 17.4 V for 10 s exits); **Q_CELL closed** = SHED = 0 and CHG_INH released;
  **MODE** = V_bus < PF max 13.905 V (upper bound);
- **HU5 acquisition** = a 111 ms window with Q_CELL closed and MODE = 0
  (100 ms + poll + scan); **HU13** = an acquisition within 10 s of each origin
  (origins every 0.1 s, 1.0–36 s); **HU7** = a MODE episode starting with no
  acquisition since the previous one;
- FW-UI-LOCK rev 4 (§2.6.2) including ARMING, T_ARM 1.30 s and the 12 ms write bound (the model output still labels it rev 3; the T_ARM change leaves every G result unchanged).

A fault row is **worse** if it loses any origin its baseline keeps, adds an
HU7 event, has a longer MODE episode ≥ 1.0 s, a LOWPK run ≥ 3 and longer, or a
terminal peak newly below PFB 8.37 V.

| Firmware | Rows worse than baseline | Notes |
|---|---|---|
| today (no lock) | **8** of 64 | a display fault would stop heating (HU5 lost, HU13 opens the outputs) |
| FW-UI-LOCK rev 4 | **0** of 64 | origins lost: P1 onset→lock 0; P2 locked 0; P3 unlock trial 0; P4 after re-lock 0. First lock ≤ 1.47 s after onset; earliest unlock ≥ 30.03 s after it; LOWPK run 0; terminal peak ≥ 15.89 V |

**Moot rows (flagged F-R3-4; OCP-G-MOOT: 2 rows, the same corner with and without
the lock).** At 17.5 VAC, C −20 %, F1 at bound, V_LL 16.33, I_OS max, 90° phase, the fault adds one MODE episode at onset (bus ≥ 12.15 V for
< 17 ms) before the LL shed lands, with or without the lock. That corner's
baseline has no HU5 window at any origin (CHG_INH), so HU13 opens the outputs
there in the baseline too; the HU7 term can bring that forward by ≤ 10 s. The
lock cannot change it because the LL shed, not the OC trip, ends the dip. It is
reported as moot, not scored worse, and flagged for the lead.

### 3.6 DU6 per-session store bound (out §9)

| Interval | Store draw | Bound |
|---|---|---|
| Branch over-current until the trip (any trip time) | STARVE class if V_BR sags | ≤ the STARVE cap |
| Trip → branch off (≤ 3 ms) | the latch set drops BL_PERMIT (Q99) → BL_EN_out → CTRL and U94 EN low before U90 opens | gate order; any residue is STARVE or BL-OFF |
| Snapshot → clear gap | inside the charged span (rule 2) | ≤ the STARVE cap |
| SHED rise / clear, DU8 recovery (≤ 2 ms) | DU8 class | DU8 per-shed bound (now incl. recovery) |
| BL_EN edges (mixed spans) | STARVE in full | ≤ the STARVE cap |
| Each re-enable (OC retries, unlock trials, warm resets) | BL_EN low until READY + VBR_OK: BL-OFF; residue STARVE | ≤ the STARVE cap; the count does not enter |
| Re-enables per lock episode | ≤ 4 READY trips (RTC; then retry_limit until a cold power-up) | does not change the bound |
| Warm reset | BL_EN low from the reset edge; bit 4 at the first poll charged (rule 5) | ≤ the STARVE cap |
| Firmware hung | ≤ **4** hardware retries before WDO (1.84 s / trip-origin spacing 0.463 s, + 1), inside the existing hang allowance 0.2223 J | existing |
| **All STARVE-class draw, firmware alive** | ≤ (50 + 15 + 12 + 1) ms × P_LED 120.8 mW = **9.42 mJ** per session | FW-UI-STARVE cap |
| LEGAL-RF class | not charged (residual F-R4-1) | the DU3/DU9 rows of DU6 as today |
| Radar re-edges | 0 J: the island is on VBUCK, not the store | power path |

DU8 per shed (0.816 s + 2 ms recovery) × P_LED = **98.84 mJ** (was 98.6).
The worst DU6 allocation goes 0.7153 → **0.7165 J** of 0.779 J; the per-session
O2 debit is **≤ 9.42 mJ**, independent of the trip deadline, the retry count
and the episode pattern; **margin after O2 +53.1 mJ**.

### 3.7 Off-time origins, power-up, brownout and the residual charge (out §3)

- **Trip origin (retry spacing).** While the branch runs, Q97 holds C_T at
  ≈ 0 V, so every trip starts a full T_off: enable-to-enable spacing under a
  fault ≥ 4.8 ms + **0.462 s** (stress 0.92 ms + 0.451 s, i.e. ≥ 452 ms). All
  retry budgets (§3.2 retry cases, DU6 n_hw = 4) use this origin.
- **Force-release origin (not a retry spacing).** A force that starts δ after
  a clear finds C_T near V_IT+ (≤ 0.510 V) and discharges it only for its own
  width t_p; after the release the latch is set and the branch comes back
  T_off(v) later. It only removes an enable the clear had already granted.

| δ after the clear | Force width t_p | C_T left | Branch back after the release |
|---|---|---|---|
| 0 ms | 0.01 ms | 490.0 mV | 0.000 s |
| 0 ms | 0.10 ms | 341.9 mV | 0.147 s |
| 0 ms | 0.19 ms | 238.5 mV | **0.246 s** (the reviewer's case) |
| 0 ms | 0.50 ms | 69.0 mV | 0.401 s |
| 0 ms | 1.00 ms | 9.3 mV | 0.454 s |
| 0 ms | 2.06 ms | 0.1 mV | 0.462 s |
| 5 / 50 ms | 0.10 ms | 0.0 mV | 0.462 s |

- **Firmware forces are ≥ 5 ms** (a lock lasts ≥ the 30 s hold-off; PANEL_RST
  pulses are ≥ 5 ms by rule; every reset holds PANEL_RST low through boot),
  so each gives a full T_off ≥ 0.462 s. A sub-2 ms SUP_OK glitch is a hardware
  event covered by the T_off = 0 variant (§3.2).
- **Longest healthy off time** from any release: T_off max **1.199 s** (C_T
  from 0 V at V_SYS min 3.176 V), which sets **T_ARM 1.30 s** (§2.6.2).
- **Power-up and brownout.** SUP_OK, UI_ALLOW (4.7 k) and PANEL_RST (10 k) are
  all low from POR until the confirmed write, so FORCE holds through the
  whole S31 boot and the first T_off starts from ≤ 1 mV. A residual (Q97 open,
  a short SUP_OK pulse) is bounded below by T_off = 0, which §3.2 covers.

## 4. Pins, parts, stock and cost

**Pins:** no new S31 pin. One companion FT open-drain pin (BL_PERMIT). Two
PCA9536 outputs (UI_ALLOW, STARVE_CLR̅). Status on the existing 165 chain
(+1 byte).

| Ref | Part | LCSC / stock (JLC 2026-12-13T20:41Z) | Price 10 / 100 | Alternate |
|---|---|---|---|---|
| R96 | Vishay WSLP1206R0200FEA | C441558 / 5517 | 0.3426 / 0.2686 | any 1206 20 mΩ 1 % ≤ 75 ppm/K [verify] |
| U118 | TI INA186A3IDCKR | C2058245 / **429 (thin)** | 0.62 / 0.55 | INA186A3IDDFR C2873306 (SOT-23-8 second footprint) |
| U119, U120 | TI TLV4041R5DBVR | C2873273 / 1860 | 1.33 / 1.04 | TLV3011AIDBVR C2870632 (second footprint, divider re-pick) [verify] |
| Q97, Q99 | onsemi BSS138 | C52895 | 0.071 / 0.059 | MDD BSS138 C427380 |
| C96 | GRM31C5C1H104JA01L | C97946 | 0.207 / 0.155 | — |
| C97 | CL21B106KOQNNNE | C95841 | 0.040 / 0.031 | — |
| R97, R98 | RT0603BRD07 715 k / 523 k 0.1 % | JLC | ~0.04 | — |
| U121 | SN74LVC1G11DBVR AND3 (+1, BOM line 30) | C22046 | — | — |
| U124, U131 | SN74LVC1G74DCUR (+2, BOM line 28) | (line 28) | — | — |
| U125 | SN74LVC1G00DBVR NAND | [verify LCSC] | ~0.06 (est) | 74LVC1G00GV |
| U126 | SN74LVC1G10DBVR NAND3 | [verify LCSC] | ~0.07 (est) | 74LVC1G10GV [verify] |
| U128 | SN74LVC1G02DBVR NOR | [verify LCSC] | ~0.06 (est) | 74LVC1G02GV |
| U129 | SN74LVC1G32DBVR OR (+1, BOM line 31b) | (line 31b) | — | 74LVC1G32GV |
| U130 | SN74LVC1G08DBVR AND (+1, BOM line 29) | C7666 | — | 74LVC1G08GV |
| U123 | SN74HC165PWR (+1, BOM line 33) | C43420 / **15 (thin)** | — | SN74LV165APWR C201716 / 6057 |
| U127 | TI PCA9536DGKR (I²C 0x41) | [verify LCSC/stock] | ~0.45 / 0.35 (est) | NXP PCA9536DP [verify] |
| MISC32 | R_T 453 k, R_D 10 Ω, 10 k + 47 k BL_PERMIT, 4.7 k UI_ALLOW pull-down (fail-safe locked), 10 k STARVE_CLR̅ pull-up, 100 k ENABLE pull-down, 100 k T_UP pull-up [if open-drain], 9 × 100 nF | basic | ~0.09 | — |
| RILIM | 76.8 k → 64.9 k 1 % | value change | — | — |
| ~~D96~~ | ~~BAT54WS~~ removed (Q99 instead) | — | — | — |
| ~~Q98~~ | ~~BSS138~~ removed (level-set clear) | — | — | — |

Cost uses the frozen estimator bom_totals.py, variant e, against a baseline of
1048.47 / 617.00 / 400.24 / 301.74. The delta is **+47.60 / +23.80 / +9.98 /
+5.70** per unit at qty 1 / 2 / 10 / 100. Unique extended parts go from 90 to
101, which dominates qty 1.

## 5. Bench rows (to add to the bench delta at apply)

| Row | Setup | Pass | Stop |
|---|---|---|---|
| P-OC1 trip threshold | electronic load after R96, ramp 1 mA/s from 450 mA, 25 °C and chamber corners | trip 562–623 mA; release 540–598 mA | VBUCK < 3.30 V |
| P-OC2 trip time / latch | steps to 1.002 / 1.05 / 1.2 × trip max and I_OS max from the B10 rest | one set per step; Q set within the modelled time (+10 %); U121 output low while TRIP is high | no trip within 1 s at ≥ 1.05 × |
| P-OC3 no nuisance | N1–N5 legal cases and S1 (C96 −5 % part for τ min); 1000 cycles each, radar running, 21 dBm bursts | 0 trips | any trip |
| P-OC4 T_off, force, power-up, brownout | (i) trip, measure OC_OK low from the set; (ii) force pulses on UI_ALLOW **at the clear** (δ 0: 0.1 / 1 / ≥ 2.1 ms) and **after it** (δ +5 / +50 ms, 0.1 ms), measure the branch-back time from the release; (iii) V_SYS ramp and SUP_OK pulses 0.1–5 ms; (iv) re-trip at I_abs (trip-origin spacing); (v) Q97 open (fault) | (i) 0.451–1.199 s; (ii) the out §3 force table ±10 % (0.1 ms at the clear ≈ 0.147 s, ≥ 2.1 ms or δ ≥ 5 ms ≥ 0.451 s); (iii) OC_OK 0 through the S31 boot; (iv) enable-to-enable ≥ 0.451 s; (v) the VA row is P-OC5 T_off = 0 | OC_OK high < 0.45 s after a set |
| P-OC5 single-fault VA (closed loop) | near (just under the trip max, 60 s), slow 1.002/1.02/1.2 ×, hard, pulsed 4.4 ms/20 ms; T_off = 0 (U120 output forced high); radar running, Wi-Fi RX, 21 dBm bursts; 17.5–33 VAC | ≤ 5.1 VA sliding 200 ms from 1 s; ≤ 17 VA first second | > 5.6 VA |
| P-OC6 replica and heating path through unlock | 17.5 VAC through 4.0 Ω, C −20 % and +20 %; I_OS max and ½ I_OS max branch faults, DU8 re-arm running, lock on and off; run ≥ 46 s through the hold-off and one touch-started trial; **observe SHED, CHG_INH, Q_CELL gate, MODE, HU5 acquisitions, HU13 origin/deadline, PF_OK, PFB_OK, AC_OK, lock state** | replica ≤ 0.55 W; with the lock: an HU5 acquisition by origin + 10 s at every origin where the no-fault run has one, in all four phases; no extra HU7; AC_OK stays 1 | outputs open (HU13) in a corner where the baseline passes |
| P-OC7 U90 RILIM and D | I_OS at 64.9 k; state D from 1 s with the radar running, frames per FW-RADAR-WIFI-SEP and FW-RADAR-EN-HOLD, TX on real traffic | I_OS 360–459 mA; D ≤ 3.25 VA | — |
| P-OC8 front end and latch | inject each §2.8 fault (lifted pin / jumper), including U121/U126/U128/U129/U130 stuck states | fail state and byte-2 detection as in §2.8 | branch on with TRIP or FORCE high |
| P-OC9 R96 drop | VBUCK at the R96 load side at 0.70 A and 1.18 A | drop ≤ 24 mV; V_SYS ≥ 3.176 V | V_SYS < 3.15 V |
| IL1 companion unpowered / in reset | RADAR_EN low; then NRST held low | BL_PERMIT ≥ 2.40 V; A121 ENABLE ≤ 0.1 V | A121 ENABLE high |
| IL2 companion ordering | enable sequence, scope BL_PERMIT and A121 ENABLE | BL_PERMIT low before ENABLE high; released only in LP | A121 on with permit 1 outside LP |
| IL3 S31 ordering error (forbidden radar state) | test build raises BL_EN with the radar island in a forbidden state (AWAKE unconfirmed, measuring continuously at peak), no second fault; panel, RGB and touch running | **≤ 17 VA first second and ≤ 5.1 VA sliding 200 ms from 1 s** (single fault, Q-R18); CTRL follows BL_PWM ∧ BL_EN_out | > 17.5 VA first second or > 5.6 VA |
| IL4 hung companion | debugger halt with the pin low; then with the pin released and the A121 active | low: panel dark, RADAR_EN low ≥ 10 ms restores the permit; released: S31 drops RADAR_EN (FW-RADAR-VA) before the panel rises | panel up with the A121 active and unconfirmed |
| IL5 store draw (STARVE) and re-enable cap | (i) P-OC5 slow and hard shapes with BL_EN high over one session; (ii) **phase sweep**: V_BR droop pulses 0.2 / 1 / 5 ms in 0.5 ms phase steps across the 165 snapshot, the STARVE_CLR̅ pulse, SHED rise and clear, BL_EN edges and warm-reset edges; (iii) a radio-correlated periodic droop that outlasts the LEGAL-RF window; (iv) 5 abnormal warm S31 resets under a branch fault; (v) U131 stuck low injected; (vi) **no-nuisance**: P-QB4 DU1–DU10, DU3/DU9 radio and paced radar frames in DU1, DU5 late-ready, DU7, the MI buffered wake, first light | (i)–(iii) firmware charged ≥ the true store draw (store coulomb count) at every snapshot, lock at ≤ 78 ms true draw, debit ≤ 9.5 mJ per session; (iv) ≤ 4 counted enables, then LOCKED (retry_limit) until a cold power-up; RTC counter survives each reset; (v) detected at P-OC8; (vi) **0 starve locks** | debit > 20 mJ; any starve lock in (vi) |
| IL6 permit defaults and levels | pull-up open; Q99 open and short; U127 stuck; power-up ramp; S31 reset | as the §2.5 truth table; byte-2 detection | BL_EN_out high with permit 0 |
| **IL7 I²C lock path** | (i) NACK injection on U127 (address jumper); (ii) SDA held low (bus stuck); (iii) U127 output forced against the register (stale read-back); (iv) a read-back from a poll that started before the ACK; measure from the deciding poll to UI_ALLOW, PANEL_RST and BL_EN | write effect ≤ 12 ms incl. recovery; on an unconfirmed write PANEL_RST and BL_EN low ≤ 1 poll (branch forced through PANEL_RST_out), UI_LOCK_FAIL raised, write retried each poll; (iv) not accepted as confirmation; ARMING timeouts land in STUCK_OFF and are not counted | BL_EN high or PANEL_RST released with an unconfirmed UI_ALLOW write |
| IL8 LED shutoff path | BL_PWM high, BL_EN_out driven low by each source (BL_EN, WDO, Q99, companion pin); measure LED current and TPS61169 SW | LED current < 1 mA within 1 ms; SW stops ≤ 3 ms; no DC LED current with the boost off at V_BR max | LED current > 1 mA after 5 ms |
| IL9 reset classes | with UI_ALLOW = 1 and SHED clear in READY, a branch fault present and absent: V_SYS POR, S31 BOD (supply dip), WDO (WDI stopped), `esp_restart`, panic, IWDT, TWDT, MWDT, RTC-WDT; PANEL_RST pull-down open (fault); scope PANEL_RST, FORCE, OC_OK, U90 EN, CTRL, U94 EN, RADAR_EN, U117 Q from the reset edge to the first confirmed read-back | for every class: FORCE high ≤ 1 µs after the pad releases; U90 EN low ≤ 3 ms; CTRL and U94 EN low; radar island off; none rise before the confirmed UI_ALLOW write and PANEL_RST release; then a full T_off ≥ 0.451 s; counter per §2.6.2 (abnormal classes count, `esp_restart` not) | any branch, LED or radar enable before the confirmed write |
| IL10 lock FSM, counter and ARMING (UX) | 5 OC trips within 10 min; 4 trips then 10 clean minutes; screen sleep between trips; STUCK_OFF twice in a row; touches during LOCKED, at the hold-off end and during ARMING; panel re-init (PANEL_RST pulse) in READY | counter per episode in RTC, READY trips only; 4 → retry_limit until a cold power-up (≥ 4.3 s off); reset after 10 min in READY; sleep does not reset it; first touch after the hold-off = ARMING only, further touches discarded, no restart; backlight at READY on a full Home frame ≤ T_ARM 1.30 s + one frame; `display_fault` causes and HA repairs per §2.6.2 | backlight before READY; a timeout counted |
| RAD-VA6 state D with real frames and TX | state D (P_CAP, continuous RX), Wi-Fi at max traffic (iperf), radar AWAKE free-running, branch enables from every S31 path (unlock, DU8 re-arm, boot, PANEL_RST release); RF detector or near-field probe on the 2.4 GHz antenna, companion FRAME debug pad, U90 EN pad; terminal V/I true-RMS sliding 200 ms | every window ≤ 3.25 VA from 1 s; no frame start inside [EN − 210 ms, OC_OK seen + 215 ms]; an unACKed HOLD drops RADAR_EN before the enable | > 3.35 VA |

P-CAP3-R is kept as written.

## 6. Apply touch list (after approval)

- **Contract:**
  - §11 radar/VA rows;
  - §12 BRANCH_ON′ (AND3 with PRE̅), BL_EN_out, TPS61169 CTRL = BL_PWM ∧ BL_EN_out, **FORCE = ¬(SUP_OK ∧ PANEL_RST_out ∧ UI_ALLOW)** (U126 input from PANEL_RST_out, not WDO) and the level-set latch;
  - §11a status byte 2 (bit 4 VBR_LOW_SEEN; far-end stage, existing bits unmoved);
  - DU6 (O2 debit ≤ 9.42 mJ; DU8 per shed 98.84 mJ incl. the 2 ms recovery; allocation 0.7165 J);
  - DU8: FW-UI-LOCK rev 4 (BOOT/LOCKED/ARMING/READY/STUCK_OFF, T_ARM 1.30 s, confirmed-write rule, PANEL_RST fallback), FW-UI-STARVE rev 4 with U131 and the no-nuisance classes, the reset-class table and boot sequence, and **the ARMING path (≤ T_ARM 1.30 s + one frame) as the labelled exception to the ≤ 300 ms dark-touch target**;
  - H-VA-FAULT closure criteria (P-OC/IL rows, RAD-VA6).
- **Contract DU8, firmware rulings Q-FW-61/62 (#5 7680535536):**
  - a watchdog-expiry dark is not a persistent shed;
  - one dark attempt, then the persistent path;
  - SHED = 1 read while dark does not start T_BL_MAX;
  - the poll watchdog is armed after any valid poll;
  - the backlight stays low before the first valid poll.
- **Contract DU8 / firmware, FW-UI-LOCK UX conditions (UX approval #8
  7681831744; ux-wake-buffer v1.4 §6.1, ux/g2a-wake @ 03f7f98):**
  1. touches while locked are discarded (no UI action) and do not extend the
     hold-off;
  2. after unlock, the lock cause message is shown once;
  3. HA gets display_state = locked and a display_fault sensor carrying the
     cause; presence is reported as unknown;
  4. HA raises a repair for an over-current lock (rule c) or any lock longer
     than 10 min;
  5. a power cycle gives one immediate trial; the hold-off is not kept across
     reboot;
  6. the hold-off resets to 30 s after 10 min unlocked.

  Lead rulings on the two conflicts (#8, 2026-12-13):
  - **Condition 5:** only a **cold power-up (POR)** gets the immediate trial;
    that starts a new DU1 session, so the DU6 per-session bound holds. A
    **warm S31 reset** gets no immediate trial; lock state, hold-off and
    counter are kept in **RTC memory** (cleared only by POR). Rev 4: abnormal
    warm resets count as a trip in the episode, `esp_restart` does not
    (F-R4-5).
  - **Condition 1 / unlock trigger:** a touch is the unlock trigger. Touches
    before the hold-off expires are discarded; the first touch after expiry
    starts the trial and causes no other action (matches UX's text).
- **Contract DU8 / firmware / HA, rev 3 UX review (#8 7682902984) and the
  counter ruling (#8 7682909049):**
  - counters per lock episode in RTC; READY trips only; reset after 10
    continuous minutes in READY; sleep does not reset; 4 → retry_limit until a
    cold power-up, immediate repair, heating unaffected;
  - one `display_fault` sensor, cause ∈ {low_line, display_overcurrent,
    branch_not_ready, starve, retry_limit}, mapped from UI_SHED_PERSIST,
    UI_OC_FAULT, UI_BR_NOT_READY and UI_BRANCH_FAULT; branch_not_ready repair
    on the 2nd STUCK_OFF in a row or > 10 min, then the (c) power-fault alert
    after a later successful trial; starve info "Screen was off · power supply
    was weak", ≥ 3 in 24 h → alert + repair; UI_LOCK_FAIL a separate
    diagnostic with the repair "have the thermostat checked" (ux-wake-buffer
    v1.5 §6.1.1 @ dc8a2ac);
  - ARMING touch rule (§2.6.2);
  - cold power-up: "off for at least 10 s" (§2.6.5);
  - **ux-direction §4:** add the rows "Display locked: not ready"
    (branch_not_ready) and "Display locked: supply weak" (starve) — UX owns
    the text; electronics only lists them.
- **Firmware (new rules):**
  - **FW-RADAR-EN-HOLD** (§3.3): HOLD before every S31-initiated branch
    enable; ACK only with no frame running and ≥ 210 ms since the last frame;
    RELEASE at OC_OK seen + 215 ms; auto-expiry 2.0 s; unconfirmed → RADAR_EN
    low. Companion protocol change in cr3-radar.md.
  - **FW-RADAR-WIFI-SEP** (ruled #8 7682873568): recorded as not load-bearing.
  - **FW-RADAR-DU1-PACE** (§2.6.4): DU1 frames only on S31 FRAME_GO, ≥ 19 ms
    clear of radio blocks.
  - Boot and reset rules (§2.6.3): bootloader hook, confirmed write before the
    PANEL_RST release, no gpio_hold, no deep sleep, no CPU-only resets,
    PANEL_RST pulses ≥ 5 ms.
- **Q-R16:**
  - F-R first (range floor 0.5 m);
  - F-C (dwell ≤ 0.30 s) only if the T1–T6 rerun with F-R still shows a rear
    wake.

  Record this in the contract §12a and parts hold registers and in the P-RAD2
  Path F text.
- **Parts:**
  - §14.2 gate list (U121 1G11, U124 and U131 1G74, U125 1G00, U126 1G10 with
    inputs SUP_OK, PANEL_RST_out, UI_ALLOW, U128 1G02, U129 1G32, U130 1G08;
    PANEL_RST_out gains the U126 load; the stale "BL_EN_out = BL_EN ∧ WDO ∧
    SHED̅" row at line 1898 → BL_PERMIT);
  - §14.7 I²C map (U127 0x41, address map per Q-R19; P0 UI_ALLOW, P1
    STARVE_CLR̅); U127 power-up default locked (4.7 k UI_ALLOW pull-down;
    ≈ 2.3 mW inside the 5 mW plan-parts allowance); GPIO24 PANEL_RST row
    notes the FORCE role (10 k, F-R4-4);
  - §17.2 single-fault table (O2 column);
  - §17.8 truth table;
  - §18.11;
  - §31 cost.
- **BOM:**
  - quantities on lines 28, 29, 30 and 33;
  - RILIM value;
  - rows OC1–OC12 (D96 and Q98 not added).
- **Bench delta v9.0:** P-OC1…9, IL1…10 and RAD-VA6.
- **cr3-radar.md:**
  - FW-RADAR-VA cites the interlock (no credit);
  - FW-RADAR-EN: fresh edge after OC_OK, not counted;
  - FW-RADAR-EN-HOLD and FW-RADAR-DU1-PACE in the companion command set;
  - §1.3 spare GPIO stays 0 (consistent).
- **RAD-VA3:** already corrected in this commit (alignment).

## 7. Open items and flags

- **Q-R18 (lead): ruled** (#8 7681802664). An S31 ordering error is a single
  fault, judged against the single-fault limits. IL3 is scored that way with a
  forbidden radar state (§3.3).
- **Q-R19 (lead): ruled** (#8 7681802664). U127 PCA9536 accepted, subject to
  the address map (§2.6.1: no collision) and a fail-safe power-up default
  (§2.6.1: 4.7 k pull-down, locked until the first confirmed write; value
  checked against SCPS125H I_IL).
- **UX:** FW-UI-LOCK approved with 6 conditions (#8 7681831744); the rev 3
  review items 1–5 (#8 7682902984) are answered in §0.2 and §2.6. **UX
  re-review of §2.6 is required before apply.**
- **Flags for the lead (rev 4):**
  - **F-R4-1** LEGAL-RF residual: draw strictly inside an excused radio or
    paced-frame window is uncounted; IL5 (iii) checks the overrun path.
  - **F-R4-2** P_LED power basis: a V_BR-side load fault (outside the O2 fault
    set, pre-existing) could draw up to the TPS61021A switch limit (3 A typ
    [verify max, SLVSDM0]).
  - **F-R4-3** PANEL_RST coupling: a panel re-init forces the branch off, so
    the display goes through ARMING (≤ 1.30 s dark).
  - **F-R4-4** PANEL_RST level: 10 k against a possible ≈ 45 k pad pull-up
    gives 0.60 V < V_IL 0.8 V (thin) [verify S31]; 4.7 k fallback at +2.3 mW.
  - **F-R4-5** Warm-reset counting: abnormal warm resets count as a trip,
    `esp_restart` does not. This reconciles "a warm reset counts against the
    cap" with "only READY trips count"; lead to confirm.
  - **F-R4-6** low_line and starve locks do not increment the retry_limit
    counter; UX/lead to confirm.
  - **F-R4-7** RTC CRC invalid without a POR reason → LOCKED with counter = 3.
  - **F-R4-8** State D margin 0.0166 VA with EN-HOLD (thin; RAD-VA6).
  - **F-R4-9** Optional hardware PTA coexistence [verify]; not required.
  - Hung-firmware cold-start time ≈ 6.5 s is an estimate [E]; the user text
    uses 10 s.
  - The rev 3 STARVE rule would have nuisance-locked in legal DU1 radio
    (disclosed in §2.6.4; fixed in rev 4).
- **Rev 3 flags:**
  - **F-R3-1** TPS61169 DC path: with the boost off, V_BR → L → D → LED
    string must not conduct; needs the backlight string's low-current V_F
    > 3.5 V [verify Newhaven]. IL8 tests it.
  - **F-R3-2** UX re-review of the HA causes: superseded by §2.6.2 (rev 4) and
    the UX re-review above.
  - **F-R3-3** State D radar-step sensitivity: **closed** by FW-RADAR-EN-HOLD
    (§3.3; 3.2334 VA with real frames).
  - **F-R3-4** Moot G row: an onset MODE episode in a corner whose baseline
    already has no HU5 window (§3.5).
  - The E CTRL gap is closed by +1 gate (U130). The permit itself still uses 0
    new gates.
- **Gate 2b:** SUP_OK release delay; U90 t_on min; R96 downstream minimums;
  PCA9536 POR ramp (SCPS125H Fig. 10-1) against the 3.3 V rail; TLV4041R5
  output type (push-pull or open-drain → T_UP pull-up); SPI3 clock for the
  third 165; S31 GPIO reset scope and pad default pull (F-R4-4).
- **[verify]:**
  - STM32 FT pin with V_DD = 0 (injection leakage) and V_OL;
  - BSS138 R_DS(on) at V_GS 3.2 V and its leakage [E];
  - LVC t_pd skew (≤ 5 ns) and I_I; HC165 I_I;
  - WSLP TCR;
  - TLV3011 alternate;
  - PCA9536, 1G00, 1G02 and 1G10 LCSC stock; PCA9536 V_POR;
  - R96 open in the §17.2 list;
  - IDF `esp_restart` reset scope on the S31;
  - A121 datasheet revision (docs cite "DS v1.8"; this plan read v1.1;
    reconcile).
- **Thin stock:** U118 (429) and U123 SN74HC165PWR (15); alternates in §4.
- **Thin margins:** state D 0.0166 VA (EN-HOLD); normal with frames 0.047 VA
  from 1 s; S1 sensitivity +1.8 %; single fault from 1 s 0.108 VA.
- **H-VA-FAULT stays open** until P-OC5, P-OC6, IL3, IL5, IL7, IL9 and RAD-VA6
  pass on the bench.
