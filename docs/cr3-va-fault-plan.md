# CR-3 H-VA-FAULT plan rev 2: O2 averaged over-current trip, panel/radar interlock, UI lock

**Status: plan — not applied; awaiting parts review.** Nothing in the
interface contract, parts-selection, the BOM or the bench deltas changes until
the lead approves this plan. The one exception is the RAD-VA3 alignment
correction (finding 6), which corrects already-applied text. Every number
comes from `hardware/power/va_fault_plan.py`, with output in
`hardware/power/va_fault_plan.out.md`. These are calculations, not
measurements.

- Rulings: #8 7679578140 (O2; O1 and O3 rejected), Q-R17 (BRANCH_ON′ variant
  ii) and Q-R16.
- Review return answered: **#8 7680493133** (six findings).
- Rev 1: 4f04e02.
- Baseline: branch `hw/cr3-radar` (CR-3 apply r3, contract v0.9-draft).
- Hold addressed: **H-VA-FAULT** (single fault + Wi-Fi RX + backstop =
  5.737 VA, over the 5.1 VA limit).

**H-VA-FAULT stays open** until the bench rows in §5 pass. **P-CAP3-R** and
the Gate 2b short-dropout hold are unchanged.

## 0. Answers to return 7680493133

| # | Finding | Rev 2 answer | Where |
|---|---|---|---|
| 1 | Interlock on the actual E wiring | The interlock uses the spare input of the existing E AND3, **BL_EN_out = BL_EN ∧ WDO ∧ BL_PERMIT**. The SHED̅ term was dropped by Q-W5, so this needs 0 new gates. WDO dominance, reset (BL_EN pull-down) and the DU8 CLK (raw BL_EN↑) are unchanged. BL_PERMIT is a deterministic node: 10 k pull-up plus a 1 M pull-down, so an open pull-up fails dark. A permit truth table covers reset, power-up and hang, with levels, unpowered-companion and A121 ENABLE defaults. **It gates only the TPS61169 LED (boost/CTRL)**, so it earns **zero line-VA credit**. IL rows cover the remaining panel loads. Byte 2 of the 165 chain is fully defined. | §2.5, §2.7 |
| 2 | VA/thermal worst-case bounds | Closed-loop filter, hysteresis, latch and timer model with the live load: 24 corners × 4 phases × 50 shapes (near/slow just above trip max, hard, pulsed, extremal), T_off = 0 variants, legal TX/RX/radar overlap with the 19 ms settling. Results from 1 s: worst **4.992 VA** (≤ 5.1). First second: fault **16.66 VA** (≤ 17), normal **15.84 / 3.172 VA**. No nuisance trips (legal **+6.9 %**). R_S replica **0.474 W** (< 1.0 W). | §3.1–§3.4 |
| 3 | State G | LL band 16.33–16.62 V. DU8 re-arm modelled under a continuing fault. Each fault row is scored against the **no-fault baseline of the same corner**, on HU5 window, time below PF, LOWPK run and terminal peak versus PFB. With FW-UI-LOCK rev 2: **0 corners worse**. Without it: **4 worse**, so the lock is required. The sustained rework §4 G load is unreachable (§3.2). | §3.5 |
| 4 | DU6 with the slowest trip and a per-session cap | By the power path, the branch carries the fault until the trip (0 J from the store at any trip time). FW-UI-LOCK rule (c) caps re-enables at **0 per session** with the firmware alive, and **≤ 4** with it hung (inside the hang allowance). FW-UI-STARVE bounds non-branch over-currents. Store debit **≤ 8.7 mJ** per session, margin **+55.0 mJ**. | §3.6 |
| 5 | Off-time and R96 | T_off **0.462–1.188 s** from the latch set. C_T is held at 0 V while ON or forced. Re-trip after a clear takes ≥ 4.8 ms (stress 0.99 ms), leaving ≤ 9.9 mV and **T_off ≥ 0.454 s**. Brownout and residual cases are bounded and covered by the T_off = 0 variants. Signed leakage is included. R96 is outside the FB loop: ≤ 23.9 mV drop, V_SYS min **3.176 V** (+26 mV to P8). The front-end fault table gives each actual fail state. | §2.4, §2.8, §2.9, §3.7 |
| 6 | RAD-VA3 alignment | Bench delta corrected: on invalidation RADAR_EN goes low ≤ 10 ms with no AWAKE re-command. A re-enable happens only via the scored FW-RADAR-EN recovery, and no stale ACK may authorise a panel rise. | bench delta RAD-VA3 |

## 1. Summary

| Item | Plan result | Requirement |
|---|---|---|
| Trip current (min / nom / max) | **562 / 592 / 623 mA**; release 540–598 mA | above the normal peak |
| Filter τ (min / nom / max) | **28.7 / 30.2 / 31.7 ms** | averages TX bursts and inrush |
| Worst legal normal filtered peak (τ min) | **525.7 mA**, margin **+6.9 %**; sensitivity (every throttle settle 19 ms) 552.3 mA (+1.8 %) | no nuisance trip |
| Worst single fault from 1 s (closed loop) | **4.992 VA** (was 5.737) | ≤ 5.1 VA |
| First second, single fault | **16.66 VA** | ≤ 17 VA |
| First second, normal (new I_OS) | **15.84 VA**; from 1 s **3.172 VA** | ≤ 16 / ≤ 3.25 VA |
| State D from 1 s (new I_OS) | **3.225 VA** | ≤ 3.25 VA |
| U90 backstop minimum | RILIM 76.8 k → **64.9 k**: I_OS **360 / 406 / 459 mA** (1.127 × the 320 mA need) | ≥ 1.10 × 320 mA |
| R_S replica, corrected pre-O2 / with O2 | **0.967 W** / **0.474 W** (margin +0.526 W) | < 1.0 W trip min |
| Rework §4 state G / heating path | sustained G load **unreachable**; low-line effect with FW-UI-LOCK rev 2 **no worse than baseline (0 corners)**; without the lock 4 corners worse | unreachable or fixed |
| Off-time T_off | **0.462–1.188 s**; after a stress re-trip ≥ 0.454 s | — |
| DU6 debit | **≤ 8.7 mJ** per session (margin **+55.0 mJ**) | 0.779 J reserve unchanged |
| R96 drop / V_SYS min | **≤ 23.9 mV** / **3.176 V** | ≥ P8 3.15 V |
| New S31 pins | **none** (UI_ALLOW on a new PCA9536 I²C expander; there is no spare GPIO) | none |
| Interlock | **0 new gates** (spare input of the existing BL_EN_out AND3) | ≤ one gate, no new S31 pin |
| Cost Δ per unit (qty 1 / 2 / 10 / 100) | **+43.19 / +21.59 / +9.04 / +5.14** | — |

## 2. Circuit

### 2.1 Sense and trip

```
LMR38020 out (FB node) ──R96 20 mΩ── VBUCK (all loads: U90 branch, radar island, rest)
R96 ──U118 INA186A3 (100 V/V)──Rt 715 k──┬──Rb 523 k── GND
                                          C96 100 nF C0G (τ = R_par · C)
                                          └── U119 TLV4041R5 IN → TRIP (high above the trip)
TRIP ── U124 SN74LVC1G74 CLK (D = 1);  Q = OFF,  Q̅ = OC_OK
```

- R96 senses the **total** VBUCK current. The independence argument from rev 1
  is unchanged: O2 shares no part with the §17.2 single-fault list. Its own
  failures are in §2.8.
- **BRANCH_ON′ = ¬SHED ∧ RUN_ON_AC ∧ OC_OK** (Q-R17 variant ii; +1
  SN74LVC1G08, U121). It replaces BRANCH_ON at U90 EN, at the throttle zero
  and at the U117 radar latch clear. SHED, HU5, Q_CELL and DU8 are untouched.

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

### 2.4 OC latch and off-time timer

```
FORCE̅ = SUP_OK ∧ WDO ∧ UI_ALLOW      (U126 SN74LVC1G11)  → U124 PRE̅
Q ──R_T 453 k── C_T 10 µF (C97) ── U120 TLV4041R5 IN → T_UP
Q97 BSS138 + R_D 10 Ω across C_T; gate = NAND(Q, FORCE̅)  (U125 SN74LVC1G00)
Q98 BSS138: gate = T_UP, source = TRIP, drain = U124 CLR̅ (100 k pull-up to V_SYS)
```

| State | PRE̅ | CLR̅ | Q (OFF) | OC_OK | Q97 (C_T) | Note |
|---|---|---|---|---|---|---|
| Forced (SUP_OK, WDO or UI_ALLOW low) | 0 | 1 | 1 | 0 | on (held 0 V) | the timer starts at the release |
| Run, no trip | 1 | 1 | 0 | 1 | on (held 0 V) | |
| TRIP↑ (CLK) | 1 | 1 | 1 | 0 | off (charging from Q) | T_off starts at the set |
| C_T > V_IT+, TRIP high | 1 | 1 | 1 | 0 | off | Q98 V_GS ≈ 0: no clear until TRIP falls |
| C_T > V_IT+, TRIP low | 1 | 0 | 0 | 1 | on | discharge below V_IT− ≤ 0.52 ms ends the clear (self-terminating) |
| Force during the ≤ 0.52 ms clear window | 0 | 0 | 1 | **1** (both high) | on | CLR̅ releases first, then Q = 1 and OC_OK = 0. The ≤ 0.52 ms OC_OK glitch is shorter than U90 t_on [verify t_on min], and the LED is gated by BL_EN |
| Power-up (V_SYS rising) | 0 (SUP_OK) | 1 | 1 | 0 | on | TLV4041 output is low below 1.45 V, so there is no spurious clear. First branch enable 0.46–1.19 s after SUP_OK (accepted, Q-R17) |

- **Minimum off-time (out §3).** T_off is **0.462 s** at R_T −1 %, C_T −30 %,
  V_SYS max, +0.10 µA charging leakage and V_IT+ min. The maximum is 1.188 s
  (−1.05 µA discharging leakage, i.e. BSS138 + MLCC). C_T is at V_IT+ when the
  clear begins, and Q97 discharges it with τ_d 0.25 ms. A legal re-trip takes
  ≥ 4.8 ms (19 τ_d), so the next T_off starts from ≈ 0 V. The stress re-trip
  (radar at peak continuously) takes ≥ 0.99 ms, leaving ≤ 9.9 mV and T_off
  ≥ **0.454 s**.
- **Brownout.** SUP_OK low forces the latch, and Q97 discharges C_T within
  ≤ 2.06 ms from V_SYS + 0.3 V. If SUP_OK releases sooner, the residual only
  shortens T_off (T_off(0.1/0.2/0.3 V) = 0.373/0.282/0.187 s). §3.2 covers
  every residual down to T_off = 0 as a fault variant, still ≤ 5.1 VA. The
  SUP_OK release delay is [verify] (TPS3430/supervisor datasheet at apply).
- The TRIP release with the branch off takes ≤ 20 ms. The filtered rest is
  ≤ 442 mA (legal) and 534 mA (stress), both below the release min of 540 mA,
  so the clear is never blocked.

### 2.5 Panel/radar interlock (0 new gates, no new S31 pin)

E wiring: BL_EN = GPIO23 (on/off) and BL_PWM = GPIO22 (dimming). The existing
AND3 output BL_EN_out = BL_EN ∧ WDO has a spare input (SHED̅ was dropped by
Q-W5). **BL_EN_out = BL_EN ∧ WDO ∧ BL_PERMIT.** The DU8 latch CLK stays on the
raw BL_EN↑, so the ≤ 20 µs re-arm pulse still works with BL_PERMIT = 0.

**What it gates:** only the TPS61169 enable and therefore the LED string, which
is on V_BR (branch or store). The panel logic, the RGB interface and the touch
controller are non-branch REST loads on VBUCK and are **not** gated. The
interlock therefore earns **zero line-VA credit**. The normal 3.25 VA bound
from 1 s still relies on FW-RADAR-VA ordering (an overlap of 3.649 VA
otherwise). Question for the lead (Q-R18): classify an S31 ordering error as a
single fault, which O2 bounds at ≤ 5.1 VA. IL3 and IL6 test the remaining
panel loads.

**BL_PERMIT node:**
- 10 k pull-up to V_SYS;
- 1 M pull-down (an open pull-up fails dark);
- a companion STM32L431 FT open-drain pin with internal pulls off. Not SWD,
  not PA11/PA12, not PC3; chosen at schematic.
- **D96 BAT54WS + 470 Ω** from OC_OK (cathode at OC_OK).

Levels:
- **Low via D96:** ≤ 0.1 + 0.30 + 0.16 = **≤ 0.59 V**, below the LVC V_IL of
  0.8 V.
- **Low via the companion pin:** ≤ 0.4 V at 0.35 mA.
- **High:** ≥ 3.200 × 0.99 − 100 µA × 10 k = **≥ 2.17 V**, above V_IH 2.0 V,
  with a 100 µA total leakage tolerance.
- **D96 short:** 3.533 / 470 = 7.5 mA into the companion pin, which still
  holds V_OL ≤ 0.4 V [verify STM32 V_OL at 8 mA, DS11453 Rev 3].
- **Unpowered companion:** the FT pin abs max is V_DD + 4.0 V = 4.0 V, above
  the node max of 3.533 V [verify the FT injection leakage with V_DD = 0].
- **A121 ENABLE:** 100 k pull-down. V_IL ≤ 0.10 × VIO = 0.18 V, and I_IL
  < 1 µA gives ≤ 0.1 V (A121 datasheet v1.1, ENABLE F10). I/O is at 0 V when
  VIO falls (the island loses both together).

**Permit truth table (deterministic across reset, power-up and hang):**

| Condition | Companion pin | OC_OK | BL_PERMIT | BL_EN_out | Note |
|---|---|---|---|---|---|
| V_SYS off | — | — | 0 | 0 | |
| Power-up, SUP_OK low or T_off running | any | 0 | 0 | 0 | the latch is forced |
| S31 in reset (WDO / RESETX) | any | 0 (WDO forces) | 0 | 0 | BL_EN pull-down; WDO dominates |
| S31 hung (WDO asserted) | any | 0 | 0 | 0 | WDO in BL_EN_out and in FORCE̅ |
| RADAR_EN low (island and companion unpowered) | high-Z | 1 | 1 | BL_EN | normal dark-radar state |
| Companion in reset (NRST low) | high-Z (reset = analog) | 1 | 1 | BL_EN | A121 off by the ENABLE pull-down |
| Companion running, radar not in LP | low | 1 | 0 | 0 | the companion asserts it before A121 ENABLE |
| Companion running, LP confirmed | high-Z | 1 | 1 | BL_EN | |
| Companion hung, pin low | low | 1 | 0 | 0 | fail-dark; FW-RADAR-EN recovery |
| Companion hung, pin released, A121 active | high-Z | 1 | 1 | BL_EN | **not gated**: FW-RADAR-VA (unconfirmed → RADAR_EN low) covers it, hence zero credit |
| OC trip | any | 0 | 0 | 0 | the LED is gated before U90 opens (§3.6) |
| UI_ALLOW low (FW-UI-LOCK) | any | 0 | 0 | 0 | |
| Pull-up open | any | any | 0 (1 M) | 0 | fail-dark, detectable (byte 2) |
| D96 open | any | 0 | as the companion | BL_EN | detected: byte 2 OC_OK = 0 with BL_PERMIT = 1 → firmware drops BL_EN; U90 is still off by BRANCH_ON′ |

**Rev-2 Gate 2b flag (E BL_PWM).** BL_PWM (GPIO22) reaches the TPS61169 CTRL
pin directly. The CTRL shutdown takes 2.5 ms low; a PWM low phase is shorter.
Gating is by BL_EN_out on the boost EN, which is how E is wired today. At
Gate 2b, confirm that the boost EN, not CTRL, is the gated pin. If E routes
BL_EN_out into CTRL ∧ PWM, that needs +1 1G08 [verify at schematic].

### 2.6 UI_ALLOW and FW-UI-LOCK rev 2

- **Pin.** E has **0 spare GPIO**: GPIO43 is DCX and GPIO37 is a reserved
  strap (§14.7). The rev-2 draft's "GPIO43 spare" was wrong. **UI_ALLOW
  comes from U127 PCA9536DGKR on the existing MCU I²C at 0x41** (free: SHT45
  0x44, OPT3001 0x45–0x47, FT5426G 0x38, companion 0x52). It has a 100 k
  pull-up. The PCA9536 powers up with all I/O as inputs, so the default is
  UI_ALLOW = 1. An S31 reset does not reset U127, so firmware rewrites the
  output register at boot, before the first valid poll. A hung S31 is covered
  by WDO in FORCE̅. Q-R19 for the lead: accept the I²C part (no new S31 pin)
  or name a different pin.
- **Lock (UI_ALLOW low) at the first of:**
  - (a) a DU8 failed retry read-back, from any cause;
  - (b) the second recurrence of a shed that starts ≤ 1 s after the previous
    clean read-back;
  - (c) the first valid poll with OC_OK = 0 (any session).
- **While locked:**
  - the latch is forced, so U90 is off independent of SHED;
  - BRANCH_ON′ = 0, so U117 is cleared: radar off, presence "unknown";
  - the panel is dark and UI_BRANCH_FAULT / UI_OC_FAULT go to HA;
  - **thermostat control is unaffected**;
  - DU8 re-arms continue with the branch off.
- **Unlock.**
  - Only at a later wake, after ≥ 30 s of SHED = 0 with valid polls since the
    lock, as one trial. T_off runs from the release, so the branch comes on
    0.46–1.19 s later.
  - If (a), (b) or (c) occur within 2 s of the trial, the branch re-locks and
    the hold-off doubles (cap 1 h).
- **UX impact (flag to UX).** In a genuinely weak line with no fault (baseline
  17.5 VAC corners, already ~84 % shed), rules (a) and (b) can lock the
  display with a 30 s hold-off. In those corners heating is already
  XC_BLOCKED_INH in the baseline.
- **FW-UI-STARVE (new).** In a DU1 session, VBR_OK = 0 with SHED = 0 for
  ≥ 50 ms of valid polls → BL_EN low. This gives the enforceable store
  deadline for non-branch over-currents (§3.6).

### 2.7 Status byte 2 (third SN74HC165, U123, at the far end of the chain)

| Bit | Signal | Valid |
|---|---|---|
| 0 | OC_OK | 1 = branch permitted |
| 1 | BL_PERMIT | node level |
| 2 | TRIP | comparator, raw |
| 3 | UI_ALLOW (read-back of the U127 output) | |
| 4, 5 | GND | unused inputs tied low |
| 6 | 1 (V_SYS) | reference |
| 7 | 0 (GND) | reference |

The existing byte 0/1 bit positions, the poll period (10 ms), the poll
watchdog (15 ms) and the validity rules are unchanged. A byte 2 with bit6 ≠ 1
or bit7 ≠ 0 invalidates the whole poll (stuck chain). The poll reads one more
byte (+8 SCLK, within the 10 ms period).

### 2.8 Front-end and timer fault states

| Fault | Fail state | Detection |
|---|---|---|
| U118 stuck high, U119 stuck high, Rb open, C96 open | trips at once: branch off, fail-dark | byte 2 TRIP = 1 at rest; FW-UI-LOCK (c) |
| U118 stuck low, Rt open, C96 short | no trip: back to the pre-O2 state (latent; second fault) | P-OC1 at manufacture |
| U120 stuck high, C_T open, Q98 short | fast retry (T_off ≈ 0): the T_off = 0 variant, ≤ 4.992 VA | P-OC4 |
| Q97 short, U120 stuck low | stays off: fail-dark | byte 2 OC_OK = 0 with TRIP = 0 |
| Q97 open | T_off starts from the residual: covered by the T_off = 0 variant | P-OC4 |
| U124 stuck | Q = 1: fail-dark. Q = 0: pre-O2 (latent) | P-OC2 |
| R96 open | VBUCK loads lose supply: board reset (the same class as a buck output-open fault [verify in the §17.2 list]) | — |
| R96 short | no sense: pre-O2 (latent) | P-OC1 |
| D96 open / short, pull-up open | §2.5 | byte 2 |
| U127 stuck low | locked: fail-dark | byte 2 bit 3 |
| U127 stuck high | the lock is ineffective: rule (c) is lost and re-enables follow T_off (≤ 4.992 VA, hardware) | byte 2 bit 3 mismatch |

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
| N1 B10: 10 ms 21 dBm burst / 200 ms, TX overshoot 3 ms | 462.9 mA | +21.4 % |
| N2 N1 + U90 enable inrush at I_OS max | 498.6 mA | +12.7 % |
| N3 N2 + radar step 88 mA unthrottled 19 ms at each block | **525.7 mA** | **+6.9 %** |
| N4/N5 DU3 patterns + radar 19 ms + inrush | 496.0 / 484.9 mA | +13.3 / +15.9 % |
| S1 sensitivity: N3 with every throttle settle 19 ms | 552.3 mA | +1.8 % |
| S2/S3 stress: radar at peak continuously (illegal overlap) | 518.5 / 525.2 mA | +8.4 / +7.0 % |

### 3.2 Closed-loop single-fault envelope from 1 s (out §5)

The model runs:
- the filter at τ max 31.7 ms, the trip at its max 623 mA and the release at
  its max 598 mA;
- the latch with T_off min, a clear only with TRIP low, branch off 3 ms after
  the set and on at once after the clear;
- the radar island on through trips (U117 not credited).

Coverage is 24 corners (17.5–33 VAC, C ±20 %, R_S ±5 %) × 4 phases, 4800 runs
in total, over these fault families:
- **near:** constant just under the trip max, sustained;
- **slow:** 1.002–1.2 × trip max;
- **hard:** I_OS max;
- **pulsed:** duty set to sit just under the trip;
- **extremal:** dark rest, then full until the filter reaches the trip, then
  hold.

| Family | Worst VA from 1 s |
|---|---|
| near (no trip, sustained) | 4.825 |
| slow (incl. T_off = 0) | 4.882 |
| hard (incl. T_off = 0) | **4.992** |
| pulsed | 4.742 |
| extremal | 4.139 |

All ≤ 5.1 VA. The sustained rework §4 G load (I_OS max held) is no longer
reachable: every load above the trip becomes a latched retry.

### 3.3 First second (out §6)

The fault is applied from the event. Cases: cold start and 0.3/0.5/1.0 s
dropouts, 17.5–33 VAC, C +20 %, R_S −5 %, 8 phases, with the power-up force
ignored (conservative).
- Fault, first second: hard **16.66**, near 16.31, extremal 16.65 VA (all
  ≤ 17).
- Fault, from 1 s: ≤ 4.412 VA.
- Normal with the new I_OS: **15.84 ≤ 16** and **3.172 ≤ 3.25** VA.
- State D: **3.225 ≤ 3.25** VA (thin: P-OC7).

### 3.4 R_S replica (out §7)

τ 10 s, 40 s runs, 17.5/24/33 VAC, C ±20 %, steady, cold and 0.3 s dropout:
- pre-O2 sustained **0.967 W**;
- with O2, worst **0.474 W** (near shape at 17.5 VAC), margin **+0.526 W**.

### 3.5 State G and the heating path (out §8)

Model:
- LL latch at the band ends 16.33 / 16.62 V;
- DU8 re-arm with the worst delays (first CH1 burst 80 ms, 16.90 V held
  100 ms, pulse at 150 ms, read-back at the next poll, one retry, then the
  persistent path at 1 s);
- Q_CELL closes only while SHED = 0 (HU13 case e);
- HU5 needs ≥ 100 ms closed by origin + 10 s;
- "below PF" accumulates time under 13.905 V, an upper bound on MODE = 1
  (HU7 accumulates 1.30–1.60 s).

Each fault row is scored against the no-fault baseline of the same corner. It
counts as worse if any of these holds:
- the HU5 window is lost;
- below-PF time is ≥ 1.0 s and longer than the baseline;
- the LOWPK run is ≥ 3 and longer than the baseline;
- the terminal peak falls below PFB 8.37 V where the baseline does not.

| Firmware | Corners worse than baseline | Notes |
|---|---|---|
| today (no lock) | **4** (17.5 VAC, C +20 %, F1 typ, both V_LL, I_OS max and ½ I_OS max) | SHED duty 94–100 %, HU5 blocked → HU13 opens the outputs: **a display fault would stop heating** |
| FW-UI-LOCK rev 2 | **0** | lock ≤ 1.47 s after onset (rule a, b or c); extra time below PF ≤ 0.01 s; LOWPK run 0; terminal peak ≥ 15.90 V |

At 17.5 VAC with C −20 % or F1 at bound, the baseline itself has no HU5 window
(the existing low-line state, XC_BLOCKED_INH). The display fault does not
cause it. In those corners the fault can pull the bus briefly below PF max
(≤ 0.01 s, bus ≥ 12.16 V) before the shed lands. That is one short MODE
episode (HU13 case a) in a corner that is already blocked. In corners where
the baseline has an HU5 window, the bus stays ≥ 13.97 V with the lock.

### 3.6 DU6 per-session store bound (out §9)

| Interval | Store draw |
|---|---|
| Branch over-current until the trip, **at any trip time** | **0 J**: U90 conducts and holds V_BR above the boost set point; the store boost delivers only when V_BR < 3.106 V |
| Trip → branch off (≤ 3 ms) | 0 J: OC_OK falls at the set, D96 pulls BL_PERMIT low and the LED stops before U90 opens |
| Each hardware re-enable | ≤ 0.36 mJ (P_LED 121 mW × U90 t_on 3 ms) |
| Re-enables per session, firmware alive | **0** (FW-UI-LOCK rule c within 15 ms ≪ T_off min) |
| Re-enables, firmware hung | ≤ 4 before WDO (1.84 s / 0.462 s + 1), inside the 0.2223 J hang allowance (it assumes the LED on the store for the whole interval) |
| Non-branch over-current (throttle starves the branch; the slowest trip is unbounded) | ≤ 8.0 mJ once per session (FW-UI-STARVE 50 ms + 15 ms + 1 ms) |
| Radar re-edges after a trip | 0 J (the island is on VBUCK) |

Per-session O2 debit **≤ 8.7 mJ**. The existing worst DU6 allocation is
0.7153 J of 0.779 J, so the **margin after O2 is +55.0 mJ**.

### 3.7 Power-up, brownout and the residual charge

See §2.4. The minimum off-time from any start is **0.454 s** with firmware
and hardware healthy. A residual (Q97 open, a short SUP_OK release) is bounded
below by T_off = 0, which §3.2 covers.

## 4. Pins, parts, stock and cost

**Pins:** no new S31 pin. One companion FT open-drain pin (BL_PERMIT). One
PCA9536 output (UI_ALLOW). Status on the existing 165 chain (+1 byte).

| Ref | Part | LCSC / stock (JLC 2026-12-13T20:41Z) | Price 10 / 100 | Alternate |
|---|---|---|---|---|
| R96 | Vishay WSLP1206R0200FEA | C441558 / 5517 | 0.3426 / 0.2686 | any 1206 20 mΩ 1 % ≤ 75 ppm/K [verify] |
| U118 | TI INA186A3IDCKR | C2058245 / **429 (thin)** | 0.62 / 0.55 | INA186A3IDDFR C2873306 (SOT-23-8 second footprint) |
| U119, U120 | TI TLV4041R5DBVR | C2873273 / 1860 | 1.33 / 1.04 | TLV3011AIDBVR C2870632 (second footprint, divider re-pick) [verify] |
| Q97, Q98 | onsemi BSS138 | C52895 | 0.071 / 0.059 | MDD BSS138 C427380 |
| C96 | GRM31C5C1H104JA01L | C97946 | 0.207 / 0.155 | — |
| C97 | CL21B106KOQNNNE | C95841 | 0.040 / 0.031 | — |
| R97, R98 | RT0603BRD07 715 k / 523 k 0.1 % | JLC | ~0.04 | — |
| D96 | BAT54WS | C3040452 | 0.0127 | BAS416 |
| U121 | SN74LVC1G08DBVR (+1, BOM line 29) | C7666 | — | 74LVC1G08GV |
| U124 | SN74LVC1G74DCUR (+1, BOM line 28) | (line 28) | — | — |
| U125 | SN74LVC1G00DBVR | [verify LCSC] | ~0.06 (est) | 74LVC1G00GV |
| U126 | SN74LVC1G11DBVR (+1, BOM line 30) | C22046 | — | — |
| U123 | SN74HC165PWR (+1, BOM line 33) | C43420 / **15 (thin)** | — | SN74LV165APWR C201716 / 6057 |
| U127 | TI PCA9536DGKR (I²C 0x41) | [verify LCSC/stock] | ~0.45 / 0.35 (est) | NXP PCA9536DP [verify] |
| MISC32 | R_T 453 k, R_D 10 Ω, 10 k + 1 M + 470 Ω permit, 100 k CLR̅, 100 k ENABLE pull-down, 100 k UI_ALLOW pull-up, 6 × 100 nF | basic | ~0.07 | — |
| RILIM | 76.8 k → 64.9 k 1 % | value change | — | — |

Cost uses the frozen estimator bom_totals.py, variant e, against a baseline of
1048.47 / 617.00 / 400.24 / 301.74. The delta is **+43.19 / +21.59 / +9.04 /
+5.14** per unit at qty 1 / 2 / 10 / 100. Unique extended parts go from 90 to
100, which dominates qty 1.

## 5. Bench rows (to add to the bench delta at apply)

| Row | Setup | Pass | Stop |
|---|---|---|---|
| P-OC1 trip threshold | electronic load after R96, ramp 1 mA/s from 450 mA, 25 °C and chamber corners | trip 562–623 mA; release 540–598 mA | VBUCK < 3.30 V |
| P-OC2 trip time / latch | steps to 1.002 / 1.05 / 1.2 × trip max and I_OS max from the B10 rest | trips once per step; Q set within the modelled time (+10 %) | no trip within 1 s at ≥ 1.05 × |
| P-OC3 no nuisance | N1–N5 legal cases and S1 (C96 −5 % part for τ min); 1000 cycles each, radar running, 21 dBm bursts | 0 trips | any trip |
| P-OC4 T_off, residual, power-up, brownout | trip then OC_OK low time; re-trip at I_abs; V_SYS ramp; SUP_OK pulses of 0.1–5 ms; Q97 open (fault) | T_off 0.454–1.188 s; OC_OK 0 for T_off after SUP_OK; with Q97 open, the VA row is P-OC5 T_off = 0 | — |
| P-OC5 single-fault VA (closed loop) | near (just under the trip max, 60 s), slow 1.002/1.02/1.2 ×, hard, pulsed 4.4 ms/20 ms; T_off = 0 (U120 output forced high); radar running, Wi-Fi RX, 21 dBm bursts; 17.5–33 VAC | ≤ 5.1 VA sliding 200 ms from 1 s; ≤ 17 VA first second | > 5.6 VA |
| P-OC6 replica and heating path | 17.5 VAC through 4.0 Ω, C −20 % and +20 %; near shape for 40 s; I_OS max and ½ I_OS max branch faults with the DU8 re-arm running; firmware lock on and off; **observe SHED, Q_CELL gate, HU5 acquisitions, HU13 origin/deadline, PF_OK, PFB_OK, AC_OK, MODE** | replica (from the I_RS trace) ≤ 0.55 W; with the lock: HU5 window by origin + 10 s whenever the no-fault run has one; MODE time below HU7; AC_OK stays 1 | outputs open (HU13) in a corner where the baseline passes |
| P-OC7 U90 RILIM and D | I_OS at 64.9 k; state D from 1 s | I_OS 360–459 mA; D ≤ 3.25 VA | — |
| P-OC8 front end | inject each §2.8 fault (lifted pin / jumper) | fail state and byte-2 detection as in §2.8 | branch on with TRIP stuck high |
| P-OC9 R96 drop | VBUCK at the R96 load side at 0.70 A and 1.18 A | drop ≤ 24 mV; V_SYS ≥ 3.176 V | V_SYS < 3.15 V |
| IL1 companion unpowered / in reset | RADAR_EN low; then NRST held low | BL_PERMIT ≥ 2.17 V; A121 ENABLE ≤ 0.1 V | A121 ENABLE high |
| IL2 companion ordering | enable sequence, scope BL_PERMIT and A121 ENABLE | BL_PERMIT low before ENABLE high; released only in LP | A121 on with permit 1 outside LP |
| IL3 S31 ordering error | test build raises BL_EN with the radar AWAKE | LED off (boost EN low); **measure the remaining panel loads (logic, RGB, touch)**: VA ≤ 5.1 from 1 s (single-fault class, Q-R18) | > 5.6 VA |
| IL4 hung companion | debugger halt with the pin low; then with the pin released and the A121 active | low: panel dark, RADAR_EN low ≥ 10 ms restores the permit; released: S31 drops RADAR_EN (FW-RADAR-VA) before the panel rises | panel up with the A121 active and unconfirmed |
| IL5 store draw on trips | P-OC5 slow (1.002 ×) and hard shapes with BL_EN high; repeated trips over one session; firmware alive and hung (WDO) | store debit ≤ 8.7 mJ per session alive; ≤ 4 re-enables before WDO hung; LED off before U90 opens | debit > 20 mJ |
| IL6 permit defaults and levels | pull-up open; D96 open and short; U127 stuck; power-up ramp; S31 reset | as the §2.5 truth table; byte-2 detection | BL_EN_out high with permit 0 |

P-CAP3-R is kept as written.

## 6. Apply touch list (after approval)

- **Contract:**
  - §11 radar/VA rows;
  - §12 BRANCH_ON′, BL_EN_out and FORCE̅;
  - §11a status byte 2;
  - DU6 (O2 debit), DU8 (FW-UI-LOCK, FW-UI-STARVE);
  - H-VA-FAULT closure criteria (P-OC/IL rows).
- **Contract DU8, firmware rulings Q-FW-61/62 (#5 7680535536):**
  - a watchdog-expiry dark is not a persistent shed;
  - one dark attempt, then the persistent path;
  - SHED = 1 read while dark does not start T_BL_MAX;
  - the poll watchdog is armed after any valid poll;
  - the backlight stays low before the first valid poll.
- **Q-R16:**
  - F-R first (range floor 0.5 m);
  - F-C (dwell ≤ 0.30 s) only if the T1–T6 rerun with F-R still shows a rear
    wake.

  Record this in the contract §12a and parts hold registers and in the P-RAD2
  Path F text.
- **Parts:**
  - §14.2 gate list (U121, U124, U125, U126; the stale "BL_EN_out = BL_EN ∧
    WDO ∧ SHED̅" row at line 1898 → BL_PERMIT);
  - §14.7 I²C map (U127 0x41);
  - §17.2 single-fault table (O2 column);
  - §17.8 truth table;
  - §18.11;
  - §31 cost.
- **BOM:**
  - quantities on lines 28, 29, 30 and 33;
  - RILIM value;
  - rows OC1–OC11.
- **Bench delta v9.0:** P-OC1…9 and IL1…6.
- **cr3-radar.md:**
  - FW-RADAR-VA cites the interlock (no credit);
  - FW-RADAR-EN: fresh edge after OC_OK, not counted;
  - §1.3 spare GPIO stays 0 (consistent).
- **RAD-VA3:** already corrected in this commit (alignment).

## 7. Open items and flags

- **Q-R18 (lead):** classify an S31 ordering error (BL_EN with the radar
  unconfirmed) as a single fault bounded by O2 (≤ 5.1 VA). The interlock gates
  only the LED.
- **Q-R19 (lead):** UI_ALLOW on a new PCA9536 (I²C 0x41), because GPIO43 is
  DCX and there is no spare GPIO.
- **UX:** in a weak line, FW-UI-LOCK can hold the display dark for ≥ 30 s
  after recurring sheds.
- **Gate 2b:** E BL_PWM gating (§2.5); SUP_OK release delay; U90 t_on min;
  R96 downstream minimums.
- **[verify]:**
  - STM32 FT pin with V_DD = 0 (injection leakage) and V_OL at 8 mA;
  - BSS138 R_DS(on) at V_GS 3.2 V and its leakage [E];
  - WSLP TCR;
  - TLV3011 alternate;
  - PCA9536 and 1G00 LCSC stock;
  - R96 open in the §17.2 list;
  - A121 datasheet revision (docs cite "DS v1.8"; this plan read v1.1;
    reconcile).
- **Thin stock:** U118 (429) and U123 SN74HC165PWR (15); alternates above.
- **Thin margins:** state D 0.025 VA; S1 sensitivity +1.8 %.
- **H-VA-FAULT stays open** until P-OC5, P-OC6, IL3 and IL5 pass on the bench.
