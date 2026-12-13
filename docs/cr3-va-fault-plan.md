# CR-3 H-VA-FAULT plan rev 3: O2 averaged over-current trip, panel/radar interlock, UI lock

**Status: plan — not applied; awaiting parts review.** Nothing in the
interface contract, parts-selection, the BOM or the bench deltas changes until
the lead approves this plan. The one exception is the RAD-VA3 alignment
correction (rev 1 finding 6), which corrects already-applied text. Every number
comes from `hardware/power/va_fault_plan.py`, with output in
`hardware/power/va_fault_plan.out.md`. These are calculations, not
measurements.

- Rulings: #8 7679578140 (O2; O1 and O3 rejected), Q-R17 (BRANCH_ON′ variant
  ii), Q-R16, Q-R18 and Q-R19 (#8 7681802664), and the FW-UI-LOCK rulings
  (POR-only immediate trial; touch is the unlock trigger).
- Review returns answered: #8 7680493133 (rev 1, six findings) and
  **#8 7681962696** (rev 2, five findings).
- Rev 1: 4f04e02. Rev 2: 3e8e12a.
- Baseline: branch `hw/cr3-radar` (CR-3 apply r3, contract v0.9-draft).
- Hold addressed: **H-VA-FAULT** (single fault + Wi-Fi RX + backstop =
  5.737 VA, over the 5.1 VA limit).

**H-VA-FAULT stays open** until the bench rows in §5 pass. **P-CAP3-R** and
the Gate 2b short-dropout hold are unchanged.

## 0. Answers to return 7681962696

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
| First second, normal (live loads, new I_OS) | **15.84 VA**; from 1 s **3.175 VA** | ≤ 16 / ≤ 3.25 VA |
| IL3 ordering error (radar forbidden state, BL_EN high) | **16.01 VA** first second; **3.659 VA** from 1 s | ≤ 17 / ≤ 5.1 VA |
| State D from 1 s (live loads, new I_OS) | **3.227 VA**; radar-step sensitivity **3.292 VA (flagged)** | ≤ 3.25 VA |
| U90 backstop minimum | RILIM 76.8 k → **64.9 k**: I_OS **360 / 406 / 459 mA** (1.127 × the 320 mA need) | ≥ 1.10 × 320 mA |
| R_S replica, corrected pre-O2 / with O2 | **0.972 W** / **0.474 W** (margin +0.526 W) | < 1.0 W trip min |
| Rework §4 state G / heating path | sustained G load **unreachable**; through lock, hold-off and unlock with FW-UI-LOCK rev 3 **no worse than baseline (0 rows)**; without the lock 8 rows worse | unreachable or fixed |
| Off-time T_off | **0.462–1.188 s** from the set or the first force assertion; after a stress re-trip ≥ 0.451 s | — |
| DU6 debit | **≤ 7.98 mJ** per session (margin **+55.7 mJ**) | 0.779 J reserve unchanged |
| R96 drop / V_SYS min | **≤ 23.9 mV** / **3.176 V** | ≥ P8 3.15 V |
| New S31 pins | **none** (UI_ALLOW and STARVE_CLR̅ on a new PCA9536 I²C expander; there is no spare GPIO) | none |
| Interlock | **0 new gates** for the permit (spare input of the existing BL_EN_out AND3); +1 1G08 (U130) closes the E CTRL gap | ≤ one gate, no new S31 pin |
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
FORCE   = ¬(SUP_OK ∧ WDO ∧ UI_ALLOW)        U126 SN74LVC1G10 (NAND3), active high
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
| Forced (SUP_OK, WDO or UI_ALLOW low) | any | 1 | 0 | 1 | 1 | 0 | off | on (held 0 V) |
| Run, no trip | 0 | 0 | 1 | 1 | 0 | 1 | BRANCH_ON | on (held 0 V) |
| TRIP high | 1 | 0 | 0 | 1 | 1 | 0 | off | off (charging from Q) |
| T_off running, TRIP low | 0 | 0 | 1 | 1 | 1 | 0 | off | off (charging) |
| C_T > V_IT+, TRIP low | 0 | 0 | 1 | 0 | → 0 | → 1 | BRANCH_ON | on: C_T below V_IT− in ≤ 0.52 ms, CLR̅ releases |
| C_T > V_IT+, TRIP or FORCE high | 1 / any | 0 / 1 | 0 | 1 | 1 | 0 | off | off / on |
| Power-up (V_SYS rising) | any | 1 (SUP_OK low, UI_ALLOW pull-down) | 0 | 1 | 1 | 0 | off | on |

- **Minimum off-time (out §3).** T_off is **0.462 s** at R_T −1 %, C_T −30 %,
  V_SYS max, +0.10 µA charging leakage and V_IT+ min. The maximum is 1.188 s.
  A legal re-trip after a clear takes ≥ 4.8 ms (19 τ_d), so the next T_off
  starts from ≈ 0 V. The stress re-trip (radar at peak continuously) takes
  ≥ 0.92 ms, leaving ≤ 13.01 mV and T_off ≥ **0.451 s**.
- **Off interval from the set or the first force (P-OC4).** C_T charges only
  while Q = 1 and FORCE = 0, and a force discharges it. A force pulse can only
  lengthen the off interval measured from the set or from the first force
  assertion, so that interval is **≥ T_off min 0.462 s for every force pulse
  width**. Measured from the release alone it is shorter only when the pulse
  hits a T_off already in progress (C_T < V_IT+ max 0.510 V): out §3 tabulates
  0.1 / 0.5 / 1 / 2 / 5 ms pulses.
- **Power-up and brownout.** UI_ALLOW is low from POR (4.7 k pull-down) until
  firmware writes it after the first valid poll, so FORCE holds through the
  whole S31 boot (≫ the 2.06 ms discharge) and the first T_off starts from
  ≤ 1 mV. A SUP_OK pulse shorter than 2.06 ms leaves a residual that shortens
  T_off (T_off(0.1/0.2/0.3 V) = 0.373/0.282/0.187 s); §3.2 covers every
  residual down to T_off = 0 as a fault variant. The SUP_OK release delay is
  [verify] (TPS3430/supervisor datasheet at apply).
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
| S31 in reset (WDO / RESETX) | any | 1 (WDO forces) | 0 | 0 | 0 | BL_EN pull-down; WDO dominates |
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

### 2.6 UI_ALLOW, STARVE_CLR̅ and FW-UI-LOCK rev 3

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
    fail-dark; stuck high is the §2.8 row. Gate 2b: check the 3.3 V ramp
    against Figure 10-1 [verify].
- **I²C bound.** A one-byte output-register write is ≈ 73 µs at 400 kHz. On a
  NACK: 3 attempts, then bus recovery (9 SCL + STOP), then 3 more. The effect
  is **≤ T_LOCK_W 12 ms** after the deciding poll; the PCA9536 output is valid
  ≤ 200 ns after the ACK. Every write is confirmed by the input register and by
  byte 2 bit 3 at the next valid poll. **Fallback** on a failed write or a stale
  read-back: BL_EN low (the AND3 removes the LED and store boost at once),
  UI_LOCK_FAIL to HA, the write repeated every poll. The branch then follows
  the hardware T_off retry, which is the no-lock double-fault bound (§3.2,
  §3.5 "today" rows).
- **Warm reset.** U127 keeps its last output across an S31 reset. That is
  harmless: FORCE is also driven by WDO during the reset, SHED is the reset
  default, and firmware rewrites UI_ALLOW from the RTC lock state after the
  first valid poll.

**FW-UI-LOCK rev 3 state machine** (polls every 10 ms; "valid poll" per DU8):

| State | Entry | UI_ALLOW | Exit |
|---|---|---|---|
| READY | a valid poll in ARMING with OC_OK = 1 | 1 | **counted lock** (c): a valid poll with OC_OK = 0 and the UI_ALLOW read-back = 1 (the drop was latched while the branch was enabled and past its ready window); (a) a DU8 failed retry read-back; (b) the second recurrence of a shed ≤ 1 s after the previous clean read-back; (s) FW-UI-STARVE cap |
| LOCKED | any counted lock, STUCK_OFF, power-up | 0 | hold-off expired (continuous SHED = 0 with valid polls for the hold-off, 30 s initially) **and then a touch** → ARMING |
| ARMING | the release write (read back 1) | 1 | a valid poll with OC_OK = 1 → READY; **T_ARM 1.25 s** without one → STUCK_OFF |
| STUCK_OFF | ARMING timeout | 0 | cause branch_not_ready; **not counted**, no hold-off doubling; next trial at the next 30 s hold-off + touch |

- **T_ARM 1.25 s** = T_off max 1.188 s + U90 t_on 3 ms + 5 polls. ARMING is
  never counted: OC_OK = 0 during T_off is expected. A fault that trips again
  faster than a poll after the clear also lands in STUCK_OFF (fail-dark, not
  counted).
- A counted lock within 2 s of the trial doubles the hold-off (cap 1 h).
- **While locked:** the latch is forced, U90 is off independent of SHED;
  BRANCH_ON′ = 0, so U117 clears (radar off, presence "unknown"); the panel is
  dark; UI_BRANCH_FAULT / UI_OC_FAULT go to HA; **thermostat control is
  unaffected**; DU8 re-arms continue with the branch off.
- **Re-enable cap:** ≤ 4 releases per DU1 session (count in RTC; a warm reset
  counts; only POR gets the immediate trial). After the cap, LOCKED until POR.
- **UX conditions and lead rulings:** §6 (unchanged from rev 2's local edits).
  **UX must re-review the STUCK_OFF and STARVE causes** (new HA causes
  branch_not_ready and starve) before apply. Flag F-R3-2.
- **UX impact (flag to UX).** In a genuinely weak line with no fault (baseline
  17.5 VAC corners), rules (a) and (b) can lock the display with a 30 s
  hold-off; heating is already XC_BLOCKED_INH there in the baseline.

**FW-UI-STARVE (rev 3, enforceable).** U131 VBR_LOW_SEEN (SN74LVC1G74: PRE̅ =
VBR_OK, CLR̅ = STARVE_CLR̅, D = CLK = GND, Q → byte 2 bit 4) latches any store
draw (VBR_OK low) since the last clear, however short. Each valid poll with
bit 4 = 1, BL_EN high and SHED = 0 adds the elapsed poll interval (≤ 15 ms) to
the session total and pulses STARVE_CLR̅. At **50 ms cumulative** per DU1
session: BL_EN low and LOCKED (cause starve, counted). Counter in RTC, cleared
at POR or a new DU1 session. Each poll interval is charged to exactly one
budget: DU8 (SHED = 1) or STARVE (SHED = 0).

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
| U126 stuck low | lock, SUP_OK and WDO forcing lost; trip still works | P-OC8; IL7 |
| U121 stuck high | U90 EN on regardless: TPS2553 I_OS backstop only (the pre-O2 state; latent) | P-OC8 |
| R96 open | VBUCK loads lose supply: board reset (same class as a buck output-open fault [verify in the §17.2 list]) | — |
| R96 short | no sense: pre-O2 (latent) | P-OC1 |
| Q99 / pull-up faults | §2.5 | byte 2 |
| U127 stuck low | locked: fail-dark | byte 2 bit 3 |
| U127 stuck high | the lock is ineffective: re-enables follow T_off (≤ 4.992 VA, hardware); heating = the "today" rows of §3.5 | byte 2 bit 3 mismatch; UI_LOCK_FAIL |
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
- **State D (live).** Base max(P_CAP, rest with continuous RX) = 1300 mW,
  21 dBm burst 10 ms / 200 ms, new inrush at 1.5 s, 24 corners × 4 phases:
  **3.227 ≤ 3.25** VA (thin: P-OC7).
- **State D radar-step sensitivity: 3.292 VA, over 3.25 (flagged F-R3-3).**
  The radar island at peak (+298 mW over its average) for 19 ms coinciding with
  each Wi-Fi burst. In state D the rest already exceeds the set point, so the
  throttle has nothing to absorb the step. Options for the lead (not applied):
  (i) a firmware rule that a radar frame never starts within 19 ms of a
  21 dBm burst (S31 schedules the companion frame trigger against its TX
  queue); (ii) treat the D window as a measurement row only (P-OC7) and
  accept the sensitivity; (iii) lower P_CAP by ≥ 0.05 W. My recommendation is
  (i), since S31 already sequences both.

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
- FW-UI-LOCK rev 3 (§2.6) including ARMING, T_ARM and the 12 ms write bound.

A fault row is **worse** if it loses any origin its baseline keeps, adds an
HU7 event, has a longer MODE episode ≥ 1.0 s, a LOWPK run ≥ 3 and longer, or a
terminal peak newly below PFB 8.37 V.

| Firmware | Rows worse than baseline | Notes |
|---|---|---|
| today (no lock) | **8** of 64 | a display fault would stop heating (HU5 lost, HU13 opens the outputs) |
| FW-UI-LOCK rev 3 | **0** of 64 | origins lost: P1 onset→lock 0; P2 locked 0; P3 unlock trial 0; P4 after re-lock 0. First lock ≤ 1.47 s after onset; earliest unlock ≥ 30.03 s after it; LOWPK run 0; terminal peak ≥ 15.89 V |

**Moot rows (flagged F-R3-4; OCP-G-MOOT: 2 rows, the same corner with and without
the lock).** At 17.5 VAC, C −20 %, F1 at bound, V_LL 16.33, I_OS max, 90° phase, the fault adds one MODE episode at onset (bus ≥ 12.15 V for
< 17 ms) before the LL shed lands, with or without the lock. That corner's
baseline has no HU5 window at any origin (CHG_INH), so HU13 opens the outputs
there in the baseline too; the HU7 term can bring that forward by ≤ 10 s. The
lock cannot change it because the LL shed, not the OC trip, ends the dip. It is
reported as moot, not scored worse, and flagged for the lead.

### 3.6 DU6 per-session store bound (out §9)

| Interval | Store draw |
|---|---|
| Branch over-current until the trip | counted by STARVE only if V_BR sags below the boost set point |
| Trip → branch off (≤ 3 ms) | the latch set drops BL_PERMIT (Q99) → BL_EN_out → CTRL and U94 EN low before U90 opens; any residue is counted |
| Each re-enable (U90 t_on, OC retries, unlock trials, warm resets) | counted by STARVE; the number of enables does not enter the bound |
| Re-enables per session | ≤ 4 (RTC cap; a warm reset counts; POR gets one immediate trial) |
| Firmware hung | ≤ 4 hardware retries before WDO, inside the existing 0.2223 J hang allowance |
| **All store draw with SHED = 0, firmware alive** | ≤ (50 + 15 + 1) ms × P_LED 121 mW = **7.98 mJ** per session (FW-UI-STARVE cap) |
| Radar re-edges | 0 J (the island is on VBUCK) |

Per-session O2 debit **≤ 7.98 mJ**, independent of the trip deadline, the
retry count and the episode pattern. The existing worst DU6 allocation is
0.7153 J of 0.779 J (63.7 mJ left), so the **margin after O2 is +55.7 mJ**.

### 3.7 Power-up, brownout and the residual charge

See §2.4. The minimum off-time from the set or the first force is **0.462 s**;
after a stress re-trip ≥ 0.451 s. A residual (Q97 open, a short SUP_OK pulse)
is bounded below by T_off = 0, which §3.2 covers.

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
| P-OC4 T_off, force, power-up, brownout | (i) trip, measure OC_OK low from the set; (ii) force pulses 0.1 / 0.5 / 1 / 2 / 5 ms on UI_ALLOW during T_off, measure OC_OK low **from the set** and from the release; (iii) V_SYS ramp and SUP_OK pulses 0.1–5 ms; (iv) re-trip at I_abs; (v) Q97 open (fault) | (i) 0.451–1.188 s; (ii) from the set or first force ≥ 0.451 s for every pulse; from the release ≥ the out §3 table value −10 %; (iii) OC_OK 0 through the S31 boot; (v) the VA row is P-OC5 T_off = 0 | OC_OK high < 0.45 s after a set |
| P-OC5 single-fault VA (closed loop) | near (just under the trip max, 60 s), slow 1.002/1.02/1.2 ×, hard, pulsed 4.4 ms/20 ms; T_off = 0 (U120 output forced high); radar running, Wi-Fi RX, 21 dBm bursts; 17.5–33 VAC | ≤ 5.1 VA sliding 200 ms from 1 s; ≤ 17 VA first second | > 5.6 VA |
| P-OC6 replica and heating path through unlock | 17.5 VAC through 4.0 Ω, C −20 % and +20 %; I_OS max and ½ I_OS max branch faults, DU8 re-arm running, lock on and off; run ≥ 46 s through the hold-off and one touch-started trial; **observe SHED, CHG_INH, Q_CELL gate, MODE, HU5 acquisitions, HU13 origin/deadline, PF_OK, PFB_OK, AC_OK, lock state** | replica ≤ 0.55 W; with the lock: an HU5 acquisition by origin + 10 s at every origin where the no-fault run has one, in all four phases; no extra HU7; AC_OK stays 1 | outputs open (HU13) in a corner where the baseline passes |
| P-OC7 U90 RILIM and D | I_OS at 64.9 k; state D from 1 s with the radar running (frames free-running against TX) | I_OS 360–459 mA; D ≤ 3.25 VA | — |
| P-OC8 front end and latch | inject each §2.8 fault (lifted pin / jumper), including U121/U126/U128/U129/U130 stuck states | fail state and byte-2 detection as in §2.8 | branch on with TRIP or FORCE high |
| P-OC9 R96 drop | VBUCK at the R96 load side at 0.70 A and 1.18 A | drop ≤ 24 mV; V_SYS ≥ 3.176 V | V_SYS < 3.15 V |
| IL1 companion unpowered / in reset | RADAR_EN low; then NRST held low | BL_PERMIT ≥ 2.40 V; A121 ENABLE ≤ 0.1 V | A121 ENABLE high |
| IL2 companion ordering | enable sequence, scope BL_PERMIT and A121 ENABLE | BL_PERMIT low before ENABLE high; released only in LP | A121 on with permit 1 outside LP |
| IL3 S31 ordering error (forbidden radar state) | test build raises BL_EN with the radar island in a forbidden state (AWAKE unconfirmed, measuring continuously at peak), no second fault; panel, RGB and touch running | **≤ 17 VA first second and ≤ 5.1 VA sliding 200 ms from 1 s** (single fault, Q-R18); CTRL follows BL_PWM ∧ BL_EN_out | > 17.5 VA first second or > 5.6 VA |
| IL4 hung companion | debugger halt with the pin low; then with the pin released and the A121 active | low: panel dark, RADAR_EN low ≥ 10 ms restores the permit; released: S31 drops RADAR_EN (FW-RADAR-VA) before the panel rises | panel up with the A121 active and unconfirmed |
| IL5 store draw (STARVE) and re-enable cap | (i) P-OC5 slow and hard shapes with BL_EN high over one session; (ii) intermittent store draw: V_BR pulled below the set point for 0.5 / 2 / 8 ms every 20–200 ms; (iii) 5 warm S31 resets under a branch fault; (iv) U131 stuck low injected | (i)(ii) store debit ≤ 8.0 mJ per session (store coulomb count), lock at ≤ 66 ms cumulative; (iii) ≤ 4 re-enables, then LOCKED until POR; (iv) detected at P-OC8 | debit > 20 mJ |
| IL6 permit defaults and levels | pull-up open; Q99 open and short; U127 stuck; power-up ramp; S31 reset | as the §2.5 truth table; byte-2 detection | BL_EN_out high with permit 0 |
| **IL7 I²C lock path** | (i) NACK injection on U127 (address jumper); (ii) SDA held low (bus stuck); (iii) U127 output forced against the register (stale read-back); measure from the deciding poll to UI_ALLOW and to BL_EN | write effect ≤ 12 ms incl. recovery; on failure BL_EN low ≤ 1 poll, UI_LOCK_FAIL raised, write retried each poll; ARMING timeouts land in STUCK_OFF and are not counted | BL_EN high with a failed or stale UI_ALLOW write |
| IL8 LED shutoff path | BL_PWM high, BL_EN_out driven low by each source (BL_EN, WDO, Q99, companion pin); measure LED current and TPS61169 SW | LED current < 1 mA within 1 ms; SW stops ≤ 3 ms; no DC LED current with the boost off at V_BR max | LED current > 1 mA after 5 ms |

P-CAP3-R is kept as written.

## 6. Apply touch list (after approval)

- **Contract:**
  - §11 radar/VA rows;
  - §12 BRANCH_ON′ (AND3 with PRE̅), BL_EN_out, TPS61169 CTRL = BL_PWM ∧ BL_EN_out, FORCE and the level-set latch;
  - §11a status byte 2 (bit 4 VBR_LOW_SEEN; far-end stage, existing bits unmoved);
  - DU6 (O2 debit ≤ 7.98 mJ), DU8 (FW-UI-LOCK rev 3 states LOCKED/ARMING/READY/STUCK_OFF, T_ARM 1.25 s, I²C bound and fallback, FW-UI-STARVE with U131);
  - H-VA-FAULT closure criteria (P-OC/IL rows).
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
    **warm S31 reset** in the same session gets no immediate trial: it counts
    against the hung-firmware cap of **≤ 4 re-enables per session**, with the
    lock state, hold-off and count kept in **RTC memory** (cleared only by
    POR).
  - **Condition 1 / unlock trigger:** a touch is the unlock trigger. Touches
    before the hold-off expires are discarded; the first touch after expiry
    starts the trial and causes no other action (matches UX's text).
  - FW-UI-LOCK rev 3 adds two HA causes, **branch_not_ready** (STUCK_OFF)
    and **starve**; **UX re-review required before apply**.
  - Bench, at apply: P-OC rows gain (i) a warm-reset loop under a branch fault
    (≤ 4 re-enables per session, then locked until POR) and (ii) touches
    during and after the hold-off (no extension; first touch after expiry =
    trial, no UI action).
- **Q-R16:**
  - F-R first (range floor 0.5 m);
  - F-C (dwell ≤ 0.30 s) only if the T1–T6 rerun with F-R still shows a rear
    wake.

  Record this in the contract §12a and parts hold registers and in the P-RAD2
  Path F text.
- **Parts:**
  - §14.2 gate list (U121 1G11, U124 and U131 1G74, U125 1G00, U126 1G10, U128 1G02, U129 1G32, U130 1G08; the stale "BL_EN_out = BL_EN ∧
    WDO ∧ SHED̅" row at line 1898 → BL_PERMIT);
  - §14.7 I²C map (U127 0x41, address map per Q-R19; P0 UI_ALLOW, P1 STARVE_CLR̅); U127 power-up default
    locked (4.7 k UI_ALLOW pull-down; ≈ 2.3 mW inside the 5 mW plan-parts allowance);
  - §17.2 single-fault table (O2 column);
  - §17.8 truth table;
  - §18.11;
  - §31 cost.
- **BOM:**
  - quantities on lines 28, 29, 30 and 33;
  - RILIM value;
  - rows OC1–OC12 (D96 and Q98 not added).
- **Bench delta v9.0:** P-OC1…9 and IL1…8.
- **cr3-radar.md:**
  - FW-RADAR-VA cites the interlock (no credit);
  - FW-RADAR-EN: fresh edge after OC_OK, not counted;
  - §1.3 spare GPIO stays 0 (consistent).
- **RAD-VA3:** already corrected in this commit (alignment).

## 7. Open items and flags

- **Q-R18 (lead): ruled** (#8 7681802664). An S31 ordering error is a single
  fault, judged against the single-fault limits. IL3 is scored that way with a
  forbidden radar state (§3.3).
- **Q-R19 (lead): ruled** (#8 7681802664). U127 PCA9536 accepted, subject to
  the address map (§2.6: no collision) and a fail-safe power-up default
  (§2.6: 4.7 k pull-down, locked until the first valid poll; value checked
  against SCPS125H I_IL).
- **UX:** FW-UI-LOCK approved with 6 conditions (#8 7681831744); they're in the
  §6 touch list with the lead rulings on the warm-reset trial and the touch
  unlock trigger.
- **Flags for the lead (rev 3):**
  - **F-R3-1** TPS61169 DC path: with the boost off, V_BR → L → D → LED
    string must not conduct; needs the backlight string's low-current V_F
    > 3.5 V [verify Newhaven]. IL8 tests it.
  - **F-R3-2** UX re-review of the two new HA causes (branch_not_ready,
    starve) before apply.
  - **F-R3-3** State D radar-step sensitivity 3.292 VA > 3.25 (§3.3). Options
    (i) frame/TX separation rule (recommended), (ii) bench-only, (iii) lower
    P_CAP. Not applied; lead to rule.
  - **F-R3-4** Moot G row: an onset MODE episode in a corner whose baseline
    already has no HU5 window (§3.5).
  - The E CTRL gap is closed by +1 gate (U130). The permit itself still uses 0
    new gates.
- **Gate 2b:** SUP_OK release delay; U90 t_on min; R96 downstream minimums;
  PCA9536 POR ramp (SCPS125H Fig. 10-1) against the 3.3 V rail; TLV4041R5
  output type (push-pull or open-drain → T_UP pull-up); SPI3 clock for the
  third 165.
- **[verify]:**
  - STM32 FT pin with V_DD = 0 (injection leakage) and V_OL;
  - BSS138 R_DS(on) at V_GS 3.2 V and its leakage [E];
  - LVC t_pd skew (≤ 5 ns) and I_I; HC165 I_I;
  - WSLP TCR;
  - TLV3011 alternate;
  - PCA9536, 1G00, 1G02 and 1G10 LCSC stock;
  - R96 open in the §17.2 list;
  - A121 datasheet revision (docs cite "DS v1.8"; this plan read v1.1;
    reconcile).
- **Thin stock:** U118 (429) and U123 SN74HC165PWR (15); alternates above.
- **Thin margins:** state D 0.023 VA (and the F-R3-3 sensitivity); S1
  sensitivity +1.8 %; single fault from 1 s 0.108 VA.
- **H-VA-FAULT stays open** until P-OC5, P-OC6, IL3, IL5 and IL7 pass on the
  bench.
