# Energy-store upsizing study (issue #9), round 2

Status: **planning study. Calculated, not measured.** No contract edits. This revision answers the round-1 review (#9 7709889198, findings 1–5) against the lead's ruling (#9 7709808448):

- ≥ 15 min of continuous active-touch screen at the 3.0 VA floor, at end of life (EOL), with tolerances.
- 1 × Eaton HS1625 lithium-ion capacitor (LIC) in the current slot. HS1225 is reserved.
- Recharge (UX to confirm): ≥ 5 min of screen restored in ≤ 10 min dark, and full in ≤ 60 min.
- The radar is always on VBUCK, never on the store.

Author: hw-electronics (claude-opus-5.5), 2026-12-14, about 11:40 Pacific.

**Branch.** `study/store-upsize` was branched from `origin/hw/cr3-radar` @ 22e04ba. It now has `origin/hw/cr3-radar` @ 53e11f3 merged in (contract rev 9 in progress, `va_rev9.py`), for reference only. The mechanical fit is quoted from #9 7709741647 (hw-mechanical).

**Model.**
- `hardware/power/store_upsize.py` (v2, stdlib, imports `buffer.py` and `envelope.py`) writes `store_upsize.out.md`. All numbers below come from it unless tagged otherwise.
- `hardware/power/store_prices.py` (network: findchips + octopart, exact MPN) writes `store_prices.json` and `store_prices.out.md`, fetched 2026-12-14 11:23 Pacific.

**Runs: provisional.**
- Both ran in local Docker `python:3.12-slim` (Python 3.12.16) in containers `elec-store-prices` and `elec-store-model`.
- builder.mi (192.168.1.199) did not answer at 11:39 Pacific. Re-run there before this study is cited.
- Script sha256 `628045721434…`, output `5f59bb7d15f1…`.
- To reproduce: `cd hardware/power && python store_upsize.py > store_upsize.out.md`.

**Tags.**
- **[S]** sourced: primary datasheet, or a distributor listing for stock and price.
- **[C]** calculated.
- **[E]** engineering estimate or design choice.
- **[U]** unverified.

**Safety scope.** A LIC is a lithium-class cell. This study is design input only. Adopting any LIC still needs the specialist lithium review the lead sets up (hardware-design skill, "Physical safety and authority"). Nothing here claims the circuit is safe.

## 0. Verdict

1. **1 × HS1625 does not meet 15 min under the contract radio envelope.**
   - Result: **8.3 min** at EOL, 35 °C, 1.232 W set point, η 0.85, from a 3.6 V float to the loaded cut-off. That is **−399 s** [C].
   - Round 1's 0.251 W load was the legacy "REST awake" with 2 % TX and no RX. The active-touch load, with continuous RX plus 5 % TX per FW-TX1, needs 0.719 W from the cell, 2.5 × the legacy figure.
2. **Things that do meet 15 min** (at EOL, 35 °C, worst set point):

   | Option | Min | Margin | Life at 35 °C [C, central] | Cost and scope |
   |---|---|---|---|---|
   | **A.** HS1625 @3.6 V + FW rule: Wi-Fi power save (RX duty ≤ 10 %) while on the store | **16.6** | +98 s | 2.2 y (1.3 y floor) | No hardware change. Needs a FW rule, and the reviewer must accept a new radio envelope. The 3.6 V float gives short life. |
   | **B.** HSH1840 @3.3 V (Ø18 × 40 ± 2, the HV1840 envelope) | **18.4** | +204 s | 5.8 y (1.3 y floor) | Swap the cell, not the slot. Mech confirm needed. 0.97 Wh is > 0.3 Wh (UN3508 shipping [U]). Mouser 374 in stock. |
   | **B′.** HSH1840 @3.4 V | **22.0** | +419 s | 4.2 y | As B, with more minutes and less life. |

3. **Near misses.**
   - HS1625 + HS1225 @3.6 V (the reserved second cell): 13.4 min (−96 s).
   - HSH1630 @3.5 V: 13.5 min (−88 s).
   - Neither meets 15 min without option A's rule, which would make both comfortable (26.4 and 26.7 min).
4. **Recommendation.** **B, HSH1840 at a 3.3 V float.** It is the only hardware-only option that meets 15 min. It also has the best life (central 5.8 y at 35 °C) and stock for prototypes. Add option A's power-save rule anyway as extra margin, because it doubles every option's minutes.
   - If the lead keeps HS1625, option A is mandatory, the 15 min depends on firmware, and life at 3.6 V is short (§4).
   - The lead must re-rule, because the ruling named HS1625.

## 1. Load envelope (finding 1)

The model rebuilds the awake load from contract terms. See `store_upsize.out.md` §1.

| Term | W | Source |
|---|---|---|
| REST_AWAKE (CPU 0.198 [E], panel + CTP 0.247 [S max], RGB stream 0.080 [E], 2 % TX 0.0274, …) | 0.6794 | `buffer.py` / contract |
| − the 2 % TX term (replaced by the radio term below) | −0.0274 | |
| Radio, FW-TX1 basis: 0.95 × RX 0.394 + 0.05 × TX 1.369 | 0.4427 | contract FW-TX1 |
| Radar, AWAKE share (radar on VBUCK, not on the store) | 0.0030 | contract rev 9 |
| **ACT: active touch** | **1.0977** | [C] |
| LED at the 300 cd/m² UX floor (78 mA), driver input at V_BR | 0.639 | `buffer.py` [C] |

- **Line share.** The line covers REST first; the branch gets the rest. At the 1.232 W contingency set point (worst), the branch gets only **0.028 W** (0.084 W at L1 1.30 W).
- **Store load at the cell.** 0.611 W at V_BR; ÷ η 0.85 (TPS63802 worst-case bound) = **0.719 W**, so 15 min needs **647 J** [C].
- **Converter efficiency.** η 0.85 is the worst-case bound used across `energy-buffer.md`. TI's typical curve (≈0.90) gives 8.9 min, still short. A measured η floor would be needed to use more [U].
- **ACT+H** (the BT1 hold-up recharge, 0.176 W, running at the same time) leaves the branch no line share: 0.752 W from the cell, 8.0 min on HS1625. It is listed separately rather than scored. Firmware can defer the BT1 recharge while the store is discharging; that is open question FW-2.
- **Brightness.** Only time at ≥ 300 cd/m² counts. At the 140 mA user maximum, HS1625 gives 4.3 min. UX proposal: on the store, backlight = min(user, floor). This conflicts with the "no backlight cap" line, so UX must rule.
- **LEG check.** The legacy envelope reproduces round 1's 0.245 W at V_BR, which ties the new model to the old one.

## 2. Cut-off, reserve and float tolerance (finding 1)

- **Float.** BQ25173 FB 0.8 V ± 1 % with a 0.1 % divider, so V_float × 0.988 … 1.012 [S SLUSDY6 §6.5]. The count starts at the minimum float.
- **Loaded hardware cut-off (UV).** TPS3840PH on the cell terminal drives the discharge P-FET.
  - VIT− is **2.40 V** for HS/HSL/Taiyo (2.2 V minimum) and **2.55 V** for HSH/VinaTech (2.5 V minimum rated working).
  - ±1.5 % over −40…125 °C, hysteresis 75–125 mV, IDD ≤ 0.7 µA [S SNVSB03E §6.5].
  - It senses the loaded terminal, so the OCV is always ≥ the trip. Whether TI offers these thresholds as orderable variants is [U]; the fallback is TPS3840 adjustable or a TLV7031 + reference.
- **Degraded reserve (V_RES).**
  - A firmware threshold on ADS7953 CH13 (±1 % [E]) ends the counted 15 min and starts the degraded session at 45 cd/m².
  - It is chosen per store so that V_RES min → UV trip max carries ≥ 60 s of degraded UI [E, UX] and ≥ 0.779 J (contract L5). This holds at EOL for 35 °C, 5 °C and the ESR → 0 corner.
  - Result: HS1625 **2.51 V**, HS1625 + HS1225 2.49 V, HSH1630 2.64 V, HSH1840 2.63 V. Reserve 80–112 s.
  - The reserve is **not** counted in the 15 min.
- **ESR.** Max initial × 2 at EOL [S], with a cold multiplier (§4).

### 2a. 15 min score (EOL, ACT, 1.232 W, η 0.85; extract of `out.md` §3)

| Store, float | 35 °C min | Margin | 1.30 W | 25 °C new | 5 °C | −15 °C | PS rule | 140 mA |
|---|---|---|---|---|---|---|---|---|
| HS1625 @3.6 V (ruled) | **8.3** | −399 s | 9.2 | 12.3 | 6.0 | 3.3 | **16.6** | 4.3 |
| HS1625 @3.4 V | 6.4 | −515 s | 7.1 | 9.5 | 4.5 | 2.2 | 12.9 | 3.3 |
| HSL1625 @3.6 V | 8.3 | −399 s | 9.2 | 12.3 | 6.0 | 3.3 | 16.6 | 4.3 |
| HS1625 + HS1225 @3.6 V | 13.4 | −96 s | 14.8 | 19.6 | 10.0 | 6.3 | 26.4 | 7.1 |
| HSH1630 @3.5 V | 13.5 | −88 s | 14.9 | 19.8 | 10.1 | 6.1 | 26.7 | 7.1 |
| **HSH1840 @3.3 V** | **18.4** | **+204 s** | 20.4 | 27.2 | 13.1 | 6.9 | 36.8 | 9.4 |
| HSH1840 @3.4 V | 22.0 | +419 s | 24.3 | 32.4 | 15.9 | 8.9 | 43.7 | 11.4 |
| HSH1840 @3.2 V | 14.9 | −4 s | 16.6 | 22.3 | 10.4 | 4.9 | 30.0 | 7.6 |
| VinaTech VEL13353 @3.6 V | 9.4 | −339 s | 10.3 | 13.8 | 6.7 | 3.5 | 18.7 | 4.8 |
| 2 × Taiyo LIC1840RS @3.6 V | 8.4 | −394 s | 9.3 | 12.2 | 6.6 | 4.6 | 16.4 | 4.5 |
| 2 × HV1840 EDLC @2.5 V (existing circuit) | 4.3 | −642 s | | | | | | |

- 2 × HV1840 gives 10.8 min under the legacy load, which is the lead's "11 min". Under ACT it gives 4.3 min, so it is **not** a usable degraded fallback for 15 min.
- 15 min is not claimed below 25 °C. The 5 °C and −15 °C columns are derated cases.

## 3. Ageing and temperature (finding 2)

**Datasheets retrieved** (PDFs from mirrors; the eaton.com, Mouser and Digi-Key sites were blocked from the laptop and the files were fetched elsewhere):

- Eaton HS TD 11043 (11/2021).
- Eaton HSL.
- Eaton HSH ELX1491 (01/2025).
- VinaTech VEL.
- Taiyo Yuden LIC.
- TI SLUSDY6 (BQ25173), SLVSEU9D (TPS63802), SLVSF14B (TPS61023) and SNVSB03E (TPS3840).

**What Eaton supports** [S]:
- Endurance: 1000 h at 3.8 V and T_max (HS 70 °C, HSL 60 °C, HSH 70 °C), to ΔC ≤ 30 % and ESR ≤ 200 %.
- Cycle life: 500k (HS) and 250k (HSL).
- HS voltage derating: 3.8 V at 70 °C ≡ 3.5 V at 85 °C.

**No capacity-fade or life-versus-voltage curves are published for HS, HSL or HSH.** Eaton's documents give only the endpoint. Any multi-year life figure is therefore an **extrapolation** [E]:
- ×2 per 10 °C below T_max.
- ×2 per k volts below 3.8 V, applied at the float **maximum**.
- k = 0.212 V (central) comes from Eaton's own 0.3 V ≡ 15 °C derating; Taiyo's LIC derating is identical.
- Shown with a weak k = 0.33 V and a floor case with no voltage benefit.

**Years to EOL (ΔC −30 %), HS/HSH (T_max 70 °C)** [C, extrapolated]:

| Float | 25 °C central / floor | 35 °C central / floor | 45 °C central / floor |
|---|---|---|---|
| 3.6 V | 4.3 / 2.6 | 2.2 / 1.3 | 1.1 / 0.6 |
| 3.5 V | 6.0 / 2.6 | 3.0 / 1.3 | 1.5 / 0.6 |
| 3.4 V | 8.4 / 2.6 | 4.2 / 1.3 | 2.1 / 0.6 |
| 3.3 V | 11.6 / 2.6 | 5.8 / 1.3 | 2.9 / 0.6 |
| 3.2 V | 16.2 / 2.6 | 8.1 / 1.3 | 4.0 / 0.6 |

- **HSL** (T_max 60 °C) gets **half** of every figure. HSL is a second-source candidate only if a shorter life is accepted.
- **Can temperature.** 30–35 °C on the room basis (`energy-buffer.md` §6), so 35 °C is scored. 45 °C is the warm wall-box case.
- **HS1625 at 3.6 V:** 2.2 y central at 35 °C and 1.3 y with no voltage benefit. **This is a service item, not a 10-year part.**
- **HSH1840 at 3.3 V:** 5.8 y central, with the same 1.3 y floor.
- **Cycling:** about 20 sessions/day × 10 y = 73k cycles, small next to float ageing.

**Sun Peaks cold soak** (unheated chalet, −15 °C storage case):

- Operating range [S]: HS −15…+70 °C, HSL −25…+60 °C, HSH −25…+70 °C.
- **No storage range, cold-ESR curve or cold-charge limit is published for HS or HSL** [U, Eaton FAE].
- The HSH −25 °C row (ΔC ≤ 50 %, ESR ≤ 1000 %) [S ELX1491] is the proxy, interpolated log-linear from 25 °C. HS1625 at −15 °C gives 3.3 min, HSH1840 6.9 min.
- HS at −15 °C sits on its operating minimum. Sun Peaks favours **HSH** (−25 °C).
- Rules [E, qualified review]:
  - Charging is blocked below 0 °C and above 60 °C at the can NTC (§5). LICs plate lithium when charged cold, the same mechanism as Li-ion; the limit is [U] until Eaton confirms.
  - Discharge is blocked below the cell's T_min (HS −15 °C, HSH −25 °C). Below that the UI runs line-only at L_min.
  - After a cold soak, charging resumes only once the NTC reads ≥ 0 °C.

## 4. Charger and recharge (finding 3)

**The 104 mA limit.** The reviewer's figure was 3.335 V × 135 mA × 0.9 / 3.9 V. It came from round 1's current-limited pre-boost, which capped what reached the BQ25173 below its 135–165 mA setting, so the charger would hunt. Round 2 removes that structure:

- **Topology.** V_BR → **TPS61023** (fixed boost to V_PRE 4.10 V, 3.990–4.211 V [S SLVSF14B]) → **BQ25173** CC/CV → cell.
  - BQ25173 headroom: V_PRE min − float max = 0.346 V ≥ VSLEEPZ + hysteresis 0.255 V [S]. With an HSH1840 float of 3.3 V it is 0.651 V.
- **Current setting.** R_ISET **2.43 kΩ** (E96, 1 %) → I_CHG **110 / 123 / 137 mA** [C from SLUSDY6 K_ISET].
  - At the maximum, the branch draw is 0.207 A, below the 0.223 A the branch has in contract dark at 1.232 W with no hold-up recharge.
  - The charger's line power at the maximum is 0.725 W at VBUCK max, against 0.579 W for the old 165 mA charger.
  - The +0.146 W is inside the 349 mW dark headroom with the radar. My current-basis method does not reproduce `buffer.py`'s LIM_DARK 0.366 W exactly; that is open question EL-4.
- **No hunting: a V_BR regulation loop (VINDPM substitute).** The BQ25173 has no VINDPM. Instead:
  - An op-amp compares V_BR with 3.25 V and drives a FET in series with R_ISET. Per SLUSDY6 §7.3.1.1, "changes in R_ISET while the charger is operating immediately translate to changes in charge current".
  - When the throttle runs out (hold-up recharge running, or DK-RX: dark with continuous RX), the loop lowers I_CHG smoothly. V_BR stays above U95's 3.22 V trip and the charger never toggles.
  - FET open → open ISET → zero current [S].
  - **Loop stability is not yet proven** [U]: SPICE, then bench.

| Dark state @1.232 W | Branch A available | Loop | Guaranteed I_CHG |
|---|---|---|---|
| DK (contract dark), no hold-up | 0.223 | idle | 110 mA |
| DK, hold-up recharging | 0.171 | acts | 110 mA |
| DK-RX (continuous RX), no hold-up | 0.100 | acts | 65 mA |
| DK-RX, hold-up recharging | 0.048 | acts | 31 mA |

**Recharge from the end of a 15 min session** (time-stepped CC/CV, ESR + 0.1 Ω path, charging at 25 °C; "full" = STAT at 98 % of VREG min) [C]:

| Store | Life | Dark | Restore after 10 min (≥ 5) | Session end → full (≤ 60) | Cut-off → full |
|---|---|---|---|---|---|
| HS1625 @3.6 V | EOL | DK | **4.3 ✗** | 16.7 | 19.6 |
| HS1625 @3.6 V | EOL | DK-RX | 2.5 ✗ | 28.1 | 33.0 |
| HS1625 @3.6 V | new max | DK-RX | 6.0 | 47.7 | **70.7 ✗** |
| HS1625 @3.6 V + PS rule | EOL | DK | **10.3** | 15.1 | 19.6 |
| HS1625 @3.6 V + PS rule | EOL | DK-RX | 6.6 | 25.4 | 33.0 |
| **HSH1840 @3.3 V** | EOL | DK | **7.8** | 28.0 | 43.8 |
| HSH1840 @3.3 V | EOL | DK-RX | 6.0 | 47.1 | 73.7 ✗ |
| HSH1840 @3.3 V | new max | DK | 30.6 | 21.1 | 93.8 ✗ |
| HSH1840 @3.3 V | new max | DK-RX | 28.6 | 35.5 | 158 ✗ |

- **Restore ≥ 5 min in 10 min** passes for HSH1840 in every row. HS1625 passes only with the PS rule.
  - HS1625 alone fails because the last 10 min of charge goes into the lowest-voltage part of the cell, where each joule buys less screen time above V_RES.
- **Full ≤ 60 min from the end of a session** passes in every row.
- **From the hardware cut-off to full**, a new max-C HSH1840 takes 94 min (158 min under DK-RX). This is the stress case after a cell has run flat.
  - Meeting 60 min for it would need about 220 mA, which the throttle cannot fund in dark.
  - Proposal: the 60 min applies from the end of a session; from a cut-off it is "best effort". **UX/lead to rule.**

## 5. Protection design (finding 4)

One protection chain per cell, all on the cell side of U90 (inside the throttled branch).

| Hazard | Design | Numbers |
|---|---|---|
| **Overcharge** | (1) BQ25173 CV at the float, 0.1 % divider. (2) Independent OV comparator TLV7031 + REF3125 at **3.72 V ±1.2 %** forces BQ25173 /CE high, and the firmware also holds /CE. | Margin to float max at 3.6 V: +0.032 V. A 3.7 V float collides with the trip, so it is excluded. With HSH at 3.3 V the margin is +0.33 V. Cell surge rating 4.0 V (HS) / 4.35 V (HSH) [S]. |
| **Over-discharge (loaded)** | TPS3840PH (2.40 / 2.55 V) on the cell terminal opens a discharge-only P-FET in series with the TPS63802 input. Firmware V_RES comes first (§2). | Hysteresis 75–125 mV prevents chatter. Total IDD ≤ 0.7 µA. |
| **Short circuit** | Fuse at the cell + terminal: **1.5 A fast-acting**, DC interrupting rating ≥ 50 A for HS, ≥ 60 A for HSH (Isc 38 A HS, 54.3 A HSH [S]) [E, part to select]. A V_BR or board short sets the TPS63802 to its 4–5.75 A peak limit [S SLVSEU9D §6.5], and the fuse opens. | Highest normal discharge current 0.571 A (140 mA LED, η 0.85, at UV min). Continuous rating 1.1 A (HS), 4.25 A (HSH). A short ahead of the fuse is limited only by the cell, so it is a layout and spacing item. Fault energy: HS1625 2112 J at 4.0 V (1871 J at the OV max); HSH1840 9650 J (7228 J). |
| **Backfeed** | (1) The charger feeds the cell directly; BQ25173 QBLK blocks reverse current with the input absent [S]. (2) TPS63802 MODE is tied low (PFM): reverse current exists only in FPWM. In shutdown, VOUT leakage is ±600 nA [S]. (3) Q90/Q90B keep V_BR off VBUCK, the radar and BT1. (4) The P-FET blocks cell → V_BR when it is open. | The store can never feed VBUCK or the radar (lead ruling). |
| **Temperature sensing and cold-charge block** | 10 k NTC bonded to the can. Charging is blocked below 0 °C and above 60 °C. Discharge is blocked below the cell T_min. An **open** sensor reads cold and a **shorted** sensor reads hot, so both block charging. | Needs an ADC channel (CH11/CH15 are reserved for v2: lead to allocate), or a window comparator into a spare 74HC165 input as a hardware block that does not depend on firmware. |
| **Self-discharge and storage** | The ADC divider is switched (a FET, off while dark). Only the TPS3840 and FET leakage remain behind the disconnect (≤ 2 µA [E]). | See below. |
| **Restart from a low cell** | At power-up, firmware reads the cell before setting /CE low. **Below 2.2 V** (HS) / **2.5 V** (HSH): charging is refused, a service alert is raised and the UI runs line-only. Between that limit and the UV trip: normal CC charging; the TPS3840 keeps the discharge FET open until the hysteresis clears. | Whether a cell that went below its minimum may be recharged is an Eaton/qualified-review question [U]. Refusing it is the conservative default. A precharge (C/10) stage is optional pending that review. |

**Self-discharge if a unit ships, or sits unpowered for months** (cell leakage at the 72 h spec, a bound, plus 2 µA board) [C]:

| Cell | From float → 2.2 V (new / EOL) | From the UV trip → 2.2 V (new / EOL) |
|---|---|---|
| HS1625 @3.6 V | 197 / 138 days | 29 / 20 days |
| HSL1625 @3.6 V | 102 / 72 days | 15 / 11 days |
| HSH1630 @3.4 V | 67 / 47 days | 20 / 14 days |
| HSH1840 @3.3 V | 116 / 81 days | 38 / 27 days |

- The 72 h leakage spec overstates long-term leakage. Eaton's real-world figure is [U].
- Even so, **a unit left unpowered for more than about 2–4 months can reach the minimum voltage**. A unit that cuts off and is then left unpowered can get there in weeks.
- Design response:
  - Ship cells at Eaton's specified shipping state [U: ask Eaton whether HS ships "uncharged" ~2.2–2.5 V].
  - Make the restart rule above the normal path.
  - Print "install within N months" on the box.
- **Shipping.** HS1625 is 0.293 Wh, under 0.3 Wh, so UN3508 exempt [S Eaton]. HSH1630 (0.51 Wh) and **HSH1840 (0.97 Wh) are over 0.3 Wh**: UN3508 packaging and marking apply to the cell, and possibly to the finished thermostat [U, shipping review]. This is the main non-electrical cost of option B.

**VA deltas against contract rev 9** (`va_rev9.py` @ 53e11f3) [C]:

- **First second: no change.** SHED is asserted at reset, so U90 is off and the whole store chain behind U90 is unpowered from the line.
- **H-VA-FAULT / P-CAP3: no change.**
  - The fault branch is billed at I_OS max (≤ 392 mA), and the store is not credited.
  - The new chain draws ≤ 0.207 A at its maximum setting.
  - Any single fault in TPS61023, BQ25173 or the loop FET is the existing branch-at-I_OS case.
  - This holds only while nothing of the store circuit sits upstream of U90 and no path back-feeds VBUCK (table above).
- **Inrush.** About +54 µF on V_BR (TPS61023 input and BQ25173 caps [E]) adds 0.189 mC: +0.63 / 0.55 / 0.48 ms to the U90 enable at I_OS min / nom / max.
  - The rev 9 "I_OS max inrush 3 ms" basis (`va_rev9.py` ≈ lines 222–234) must take this delta. **Rev 9 owner to reconcile.**
- **`va_rev9` §S items that change:**
  - V_RES 1.06 V → 2.51 V (HS1625) / 2.63 V (HSH1840).
  - The STORE_OK threshold → the TPS3840 trip.
  - U94 TPS61021A → **TPS63802** (VIN 1.3–5.5 V, FB ±1 %, peak limit 4–5.75 A).
  - The store debit per enable is recomputed from the new C and V.

## 6. Sourcing (finding 5)

Snapshot 2026-12-14 11:23 Pacific, findchips + octopart, exact MPN. These are listings, not quotes. Eaton direct, Digi-Key and Mouser could not be browsed from the laptop (blocked); their figures come from the aggregators. From `store_upsize.out.md` §8 and `store_prices.out.md`.

| MPN | Authorised stock now | Where | Factory MOQ / lead | @1 | @10 | @100 |
|---|---|---|---|---|---|---|
| HS1625-3R8227-R | 41 | Mouser 33, TME 6, Newark 2 | MOQ 1296, 27 wk 5 d (Avnet); TTI 0 (MOQ 1296, $10.81); RS 28 wk | $12.46 Newark (octopart shows $33.26: conflict) / $15.45 Mouser | $11.32 Mouser | **no** |
| HS1225-3R8127-R | 24 | Newark 19, Master 5 | MOQ 1200 (TTI) | $21.81 | $15.81 | no |
| HSL1625-3R8227-R | 480 | Future 150, Verical 150, Master 150, Newark 30 | MOQ 1296, 27 wk 5 d | $12.62 | $10.00 | $6.99 Future |
| HSH1630-3R8457-R | 40 | TTI 40 (MOQ 40) | MOQ 960 | no (MOQ 40, $8.46) | no | no |
| **HSH1840-3R8857-R** | **414** | **Mouser 374**, TTI 40 | MOQ 480, 27 wk 5 d (Avnet) | $26.32 | $17.68 | $17.67 |
| VEL13353R8257G | 5 | Newark 5 | — | $5.03 | no | no |
| LIC1840RS3R8107 (Taiyo) | 20 | Verical 20 (non-preferred part) | — | no | $31.29 | no |
| HV1840-2R7606-R | ≈ 38k | Master, Verical, Arrow, Newark | — | $9.15 | $6.27 | $5.02 |
| TPS63802DLAR | ≈ 22k | Digi-Key 12330, Mouser 9654 | — | $3.40 | $2.55 | $2.10 |
| TPS61023DRLR | ≈ 22k | Mouser 19104, Digi-Key 3175 | — | $1.07 | $0.67 | $0.80 |
| BQ25173DSGR | **no listing found** | — | — | [U] | | |

- **HS1625 is not sourceable beyond prototype quantity.** 41 pieces exist across three distributors. Digi-Key and Arrow have no listing. Production means a 1296-piece factory order at about 27 weeks.
- **HSH1840**: Mouser stock covers the prototype and a first batch of 100. Production MOQ is 480.
- **Qualified fallbacks:**
  - **HSL1625** (same footprint and minutes): 480 in stock, but half the life (T_max 60 °C).
  - **HSH1630** (13.5 min; needs the PS rule).
  - **VinaTech VEL13353** (9.4 min; too little stock).
  - **Taiyo LIC1840RS** is not a usable fallback: 2 cells for 8.4 min, non-preferred, $31.
  - **2 × HV1840** is not a fallback under ACT (4.3 min).
- **BQ25173DSGR** returned no listing on either aggregator (the round-1 BOM part). Confirm the orderable suffix at ti.com; BQ25172 and BQ25171-Q1 are the fallbacks [U].
- **Lifecycle** for every Eaton and VinaTech part is unconfirmed. Ask Eaton.

## 7. Fit (from #9 7709741647, hw-mechanical)

- **HS1625** fits: Ø17 max in a 19.5 mm slot. **HS1225** fits in the back band.
- **HSH1840** (Ø18 × 40 ± 2, so 42 max) and **HSH1630** (Ø16 × 30, 32 max) are inside the original S5 slot (y −30…+16, cans to 45.5 mm, Ø18 + plate pocket). This is "likely" until mechanical confirms with the exact part.
- **Asks to mechanical:**
  1. The exact HSH1840 can: Ø18.5 max including sleeve, and length 42 mm. Confirm against the slot and the plate pocket.
  2. **Vent end clearance.** Eaton recommends space above the safety vent [U value: ask Eaton]. Need the clearance at the vent end for HS1625 and for HSH1840.
  3. The HS and HSH radial land pattern against the +y ≤ +18 pad rule.
  4. NTC placement on the can, and the wire route.

## 8. Ranked table (EOL, 35 °C, ACT, 1.232 W)

| Rank | Option | Min @EOL | Restore / full | Life 35 °C central (floor) | Extra depth | Cost @1/10/100 | Stock | Temperature | Notes |
|---|---|---|---|---|---|---|---|---|---|
| 1 | HSH1840 @3.3 V | 18.4 | 7.8 / 28 min | 5.8 y (1.3) | 0 (HV1840 envelope) [mech confirm] | $26.32 / 17.68 / 17.67 | Mouser 374 | −25…70 °C | 0.97 Wh shipping; fuse ≥ 60 A IR |
| 2 | HSH1840 @3.4 V | 22.0 | not modelled; ≥ the 3.3 V row on restore [E] | 4.2 y | 0 | same | same | same | more minutes, less life |
| 3 | HS1625 @3.6 V + PS rule | 16.6 | 10.3 / 15.1 | 2.2 y (1.3) | 0 | $12.46–15.45 / 11.32 / no | 41 total | −15…70 °C | FW-dependent; cold-marginal |
| 4 | HSH1630 @3.5 V (+ PS rule for 15) | 13.5 (26.7) | — | 3.0 y | 0 [mech confirm] | TTI MOQ 40 only | 40 | −25…70 °C | 0.51 Wh shipping |
| 5 | HS1625 + HS1225 @3.6 V | 13.4 | 4.1 / 26.9 | 2.2 y | 0 (back band) | ≈ $34 / 27 / no | 41 + 24 | −15…70 °C | two cells, two fuses |
| 6 | HS1625 @3.6 V (ruled, as is) | **8.3 ✗** | 4.3 ✗ / 16.7 | 2.2 y | 0 | as rank 3 | 41 | −15…70 °C | fails 15 min |

Round-1 10 / 20 / 30 min picks, updated to ACT:

- **10 min:** HS1625 @3.6 V + PS rule, or HS1625 + HS1225.
- **20 min:** HSH1840 @3.4 V (22.0).
- **30 min:** no single cell in the slot. 2 × HSH1840 or HSH1840 + PS rule (43.7 at 3.4 V). Needs a mech study.

## 9. Open questions

- **Lead**
  - L-1: Re-rule the cell. HS1625 fails 15 min; the options are B/B′ (HSH1840) or A (HS1625 + FW rule).
  - L-2: Set up the qualified lithium review: protection chain, fuse, cold charge, restart from below minimum, shipping class.
  - L-3: Allocate an ADC channel (CH11/CH15) for the NTC, or accept a comparator into the 74HC165.
- **UX**
  - UX-1: Backlight = min(user, floor) on the store.
  - UX-2: Confirm the recharge requirement, and that "full ≤ 60 min" applies from the end of a session, not from a cut-off.
  - UX-3: A degraded reserve of ≥ 60 s at 45 cd/m².
- **FW**
  - FW-1: The Wi-Fi power-save rule while on the store (RX duty ≤ 10 %). The reviewer must accept the radio envelope.
  - FW-2: Defer the BT1 hold-up recharge while the store discharges.
  - FW-3: The restart rule and the /CE hold at boot.
- **Mechanical:** §7 asks 1–4.
- **Rev 9 owner:** the inrush basis (+0.48–0.63 ms) and the four §S items (§5).
- **Eaton FAE**
  - Life curves and voltage acceleration.
  - Storage range and shipping state of charge.
  - Cold ESR and the cold-charge limit for HS and HSL.
  - Recharging after a cell has gone below minimum.
  - Vent clearance.
  - Lifecycle, and whether HS1625 has a production future.
- **EL (mine)**
  - EL-1: SPICE for the V_BR loop stability.
  - EL-2: Confirm the TPS3840 2.40 and 2.55 V variants are orderable.
  - EL-3: BQ25173DSGR availability.
  - EL-4: Reconcile the charger's dark headroom with `buffer.py` LIM_DARK.
  - EL-5: Select the fuse part (≥ 60 A interrupting rating at DC).

## 10. Evidence and limits

- Everything here is calculation. There are no bench measurements, no SPICE, and no ERC/DRC; there is no schematic yet.
- The runs are local Docker and provisional, because builder.mi is unreachable. **Re-run on builder.mi** (both scripts are stdlib only) before citing.
- Life figures beyond Eaton's 1000 h endpoint are extrapolations.
- Cold behaviour for HS and HSL uses the HSH data as a proxy.
- Price and stock are a dated snapshot, not quotes.
