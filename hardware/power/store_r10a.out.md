`store_r10a.py` round 10a, imports `store_r10.py` (round 10) and replaces the gate drive, OC, thermal, restart, permits, readback, path and cap. **Calculated, not measured.** Tags: [S] sourced, [C] calculated, [E] estimate/design choice, [U] unverified.

## 1. Cut-off off-levels (reviewer F1)

Limit: V_GS(off) ≤ 50 % of AO8810 V_th min 0.4 V = **0.20 V**. Comparator outputs now drive only logic inputs; each DSG gate is driven by a push-pull SN74AUP1G97 on the layer's own VDD node (VOL ≤ 0.10 V at |IOL| ≤ 20 µA, VCC 0.8–3.6 V [S]); each CHG gate is clamped to its source by Q_M (DMG1012T on, R_DS(on) ≤ 1.0 Ω at VGS ≥ 2.2 V [S class]). All 4 FETs get a 10 MΩ gate-source resistor.

| Gate | driver VOL V | sink drop V | source movement V | V_GS(off) worst V | limit | pass | basis |
|---|---|---|---|---|---|---|---|
| DSG_A (source N) | 0.100 | 0.0000 | 0.0039 | **0.104** | ≤ 0.20 | ✓ | AUP VOL at IGSS ≤ 10 µA (< 20 µA test point); N below CELL− only while charging (−I_CHG·R_SH) |
| DSG_B (source M) | 0.100 | 0.0000 | 0.0139 | **0.114** | ≤ 0.20 | ✓ | M ≥ CELL− whenever pair A is on and blocking; below CELL− only while charging (DSG_B then conducts via SS14 anyway) |
| CHG_A (source M) | 0.000 | 0.0002 | 0.0000 | **0.000** | ≤ 0.20 | ✓ | Q_M_A sinks the 22 k pull-up: ≤ 0.17 mA × 1 Ω |
| CHG_B (source GND) | 0.000 | 0.0002 | 0.0000 | **0.000** | ≤ 0.20 | ✓ | as CHG_A |

Logic-input margins (comparator → AUP input; leakages: TPS3700/TLV6700 0.3 µA [S], TMP390 ≤ 0.1 µA [E], TLV3011B ≤ 0.1 µA [E], AUP II ≤ 0.5 µA [S], +1 µA allowance): node high ≥ VDD − 0.44 V ≥ 2.2 − 0.44 = 1.76 V vs VT+ max 1.77 V (VCC 2.3–2.7) ✓; at VCC 3.6: ≥ 2.56 V vs 2.29 V ✓. Node low ≤ VOL(comparator, ≤ 20 µA) ≤ 0.25 V (reviewer's figure, worst) < VT− min 0.69 V ✓ — the comparator's VOL and leakage no longer reach a gate.

**Dead VDD.** AUP outputs go Hi-Z (Ioff ≤ 0.6 µA [S]); each gate decays through its 10 M gate-source resistor (τ ≈ 10 M × ~1.5 nF C_iss [E] = ~15 ms) to 0 V → OFF. VDD between 0.8 V and 1.7 V (comparator UVLO): TPS3700/TLV6700 drive OUTA low → AUP output low → DSG off [S]; below 0.8 V the AUP is undefined and the 10 M resistor sets OFF (Ioff leakage 0.6 µA × 10 M would be 6 V only if the leakage sourced current; Ioff is a magnitude bound, X-IOFF bench). **AUP and LPV821 above 3.6 V:** only when the cell is above 3.6 V (OV region, above every OV_A trip); abs max 4.6 V (AUP) / 4.0 V (LPV821) not reached below the 3.80 V cell rating [S]; flagged.

**Detector supply per layer (reviewer F2).** CELL+ (own Kelvin trace) → D_VDD BAT54 → R_VDD 1 k → C_VDD 4.7 µF → CELL−. The diode stops a collapsing terminal from draining the node, so each layer keeps driving its gates off through a bolted-short sag. Hold-up = (C_VDD min 3.21 µF × (V0 − 1.8 V) − one TMP390 conversion) / worst-state load (A 32.0 µA, B 39.1 µA) [C]:

| Cell before the short V | VDD0 V | Hold A ms | Hold B ms |
|---|---|---|---|
| 2.300 | 2.02 | 20.1 | 15.9 |
| 2.500 | 2.22 | 40.2 | 32.3 |
| 3.000 | 2.72 | 90.4 | 73.4 |
| 3.411 | 3.13 | 131.6 | 107.2 |

Compare with the OC trip time in §5a. If a node does reach its UVLO, the outputs go low or Hi-Z and the gate goes off (fail-off); the hold-up only keeps that turn-off active and fast so a FET does not sit in its linear region.

## 2. Thresholds (unchanged from round 10) and restart (reviewer F4)

| Layer | UV trip V | UV release V | OV trip V | OV release V |
|---|---|---|---|---|
| A TPS3700 | 2.302–2.418 | 2.643–2.737 | 3.564–3.686 | 3.483–3.650 |
| B TLV6700 | 2.253–2.367 | 2.463–2.552 | 3.620–3.744 | 3.538–3.707 |

**Layer B (no override).** SS14 across DSG_B (anode M, cathode the pair-B drain node). A dead cell charges through it until UV_B releases (max 2.552 V). Headroom at the release point, worst corner: V_PRE min 3.678 − [UV_B rel max 2.552 + VF_SS14 0.55 [E from S] + I_SET max 192 mA × (ESR EOL 0 °C 443 mΩ + charge path 442 mΩ incl. shunt and Q_FB)] = **0.407 V** ≥ max(VSLEEP 0.255, I_SET max × RON max 0.278) = 0.278 V → **full CC (≥ 154 mA) to the release point ✓**; the BQ25173 stays out of sleep (VSLEEPZ is IN−OUT [S SLUSDY6 6.5]). Round 10's 56 mA figure was wrong (reviewer: 50.4 mA with its own assumptions); this replaces both: the charger is in CC, not headroom-limited.

**Layer A (override at the pins).** OVR node = V_PRE through R_OVR 100 k, pulled to GND by Q_OVR (DMG1012T, gate = the BQ25173 /CE pin). OVR is high only when **V_PRE is present AND /CE is actually low** (the charger is enabled at its own pin, after the NTC window, which acts on /CE). OVR → R_OI 100 k → U_GA input 2 (AUP inputs tolerate 4.6 V; R_OD 1 M to CELL−); U_GA = OR(NODE_A, OVR) drives DSG_A. So the override cannot outlive the charger enable: /CE high (permit gone, NTC inhibit, WDO, V_PRE loss) → OVR low in µs.

**Why one A override is not a single-fault path to over-discharge.** While OVR is high, EN_C is high, so EN_D is held low by the hardware cross inhibit (§7) for the whole grant plus the dead time (21–74 ms): the port and the store converter are off. The only discharge is quiescent. Layer B's UV is intact and blocks discharge (DSG_B, the SS14 conducts only in the charge direction). One more fault (cross inhibit, Q_OVR short, R_OVR short) still leaves UV_B.

**Restart histories (cell below UV_A; V_PRE present unless stated)** [C/E]:

| # | Start | Event | Layer A | Layer B | Result |
|---|---|---|---|---|---|
| H1 | cell 2.25 V, A and B latched off | fresh CHG grant (≥ 2 ticks) | OVR high → DSG_A on | DSG_B off; SS14 conducts | CC ≥ 154 mA; B releases ≤ 2.552 V; A releases ≤ 2.737 V; normal |
| H2 | as H1 | NTC inhibit (cold/hot) | /CE high → OVR low → A off | off | no charge, no discharge; resumes when in window |
| H3 | as H1, charging | WDO asserted / firmware hang | permit off ≤ 386 ms → /CE high → OVR low → A off | off (latched) | store isolated; fresh grant after recovery resumes H1 |
| H4 | as H1, charging | V_PRE lost (line drop) | OVR = 0 within R_OVR·C (µs) → A off | off | no override without charger power |
| H5 | as H1, charging | firmware switches to DISCH | EN_C low → /CE high → OVR low (µs) before EN_D rises (≥ 21 ms) | UV_B as cell | no overlap; if cell < UV_A release, A stays latched: no discharge |
| H6 | B latched, A released (cell between UV_B and UV_A, A healthy) | any | on | off, SS14 charges | charging normal; discharge blocked by B until release |
| H7 | cell < 1.7 V (comparator UVLO) | CHG grant | OUTA low; OVR forces DSG_A on (AUP to 0.8 V) | TLV6700 OUTA low; SS14 | CC; FW-LOW service rule unchanged below 2.20 V |
| H8 | cell < 0.8 V | CHG grant | AUP undefined → 10 M: DSG_A off; charge via DSG_A body diode (VSD ≤ 1.0 V) | SS14 | headroom ≥ 1.16 V ≥ 0.278 ✓ (service case) |
| H9 | charging after H1 | BQ25173 in sleep / no current (fault) | OVR high, A on | B UV intact | no discharge path except quiescent; FW-LOW diag after the timeout |
| H10 | B latched by an OC trip (monostable) | charge or rest | on | held off for 2.5–7.5 s, then IN+ recovers and DSG_B recloses (charge current reads negative: no re-trip) | normal after T_OFF; a persisting fault re-trips (§5) |

**OVR level at U_GA (worst):** (V_PRE min 3.678 − 1.6 V, the most CELL− can sit above GND while charging through the DSG_A body diode (VSD ≤ 1.0 V) and the SS14 before the override acts) × R_OD 1 M/(R_OD + R_OI 100 k) = 1.89 V vs VT+ max 1.77 V (VCC 2.3–2.7) → margin **0.12 V** (thin; reported; bench X-OVR). AUP inputs accept up to 3.6 V regardless of VCC [S].


Quiescent after a trip: A tripped +11.4 µA (220 k node pull-up + R_fb from VDD_A), B tripped +10.6 µA [C].

## 3. Path, store backlight cap and the Must

Discharge path = round 10 + shunt 20 mΩ (+1.5 %). Charge path 442 mΩ (+ shunt + Q_FB 100 mΩ). Cap rule (ruling 7724499750): the largest cap ≥ 250 cd/m² with **η 0.80 ≥ +90 s** at 15 and 25 °C rooms, 1 s refill scan.

| cap cd/m² | η 0.80 margin, 30 s scan | 1 s scan |
|---|---|---|
| 300 | -77.9 s | — |
| 295 | -57.5 s | — |
| 290 | -43.8 s | — |
| 285 | -22.3 s | — |
| 280 | -0.1 s | — |
| 275 | +15.0 s | — |
| 270 | +38.2 s | — |
| 265 | +62.4 s | — |
| 260 | +87.1 s | — |
| 255 | +104.3 s | +102.8 s |

**Chosen cap: 255 cd/m².**

| η | Room °C | min | margin s | over +60 s | over +90 s |
|---|---|---|---|---|---|
| 0.80 | 15 | 16.7 | +102.8 | +42.8 | +12.8 |
| 0.80 | 25 | 20.9 | +351.3 | +291.3 | +261.3 |
| 0.85 | 15 | 18.2 | +191.1 | +131.1 | +101.1 |
| 0.85 | 25 | 22.5 | +449.8 | +389.8 | +359.8 |

**Must at 255 cd/m², worst room, 1 s scan: η 0.80 +102.8 s; η 0.85 +191.1 s.**

**EL-7 (steady 5 °C cell, both pairs on, carried-over charge; NTC blocks charging below 3.01 °C, allows above 5.57 °C):**

| Cell °C | η | Should-method (no BT1 debit) min | Must-method (BT1 refill + ramps) min | Should 10 min margin |
|---|---|---|---|---|
| 5 | 0.80 | 13.4 | 12.1 | +124 s |
| 5 | 0.85 | 14.7 | 13.4 | +202 s |
| 0 | 0.80 | 11.0 | 9.5 | -32 s |
| 0 | 0.85 | 12.2 | 10.7 | +42 s |

Round 10's 8.3 min was the body-diode case (CO held off); with the round-10 architecture the NTC acts on /CE only, so this is the cold-session figure. **L-C exception can be closed: the Should (10 min) is met at a steady 5 °C cell** (10 s refill scan; info at 0 °C).

## 4. Recharge (a)/(b)/(c) with the round-10a path and permit timing

Permit timing: T_OBS = t_off 386 ms + 10 ms = 396 ms; T_REGRANT = 2 ticks (25 ms) + cross-inhibit dead time max 74 ms + 50 ms = 149 ms; duty 57.46/60.

| Room °C | Cell °C | Life | session-end OCV | (a) scored min | (b) scored | (c) scored | margins s |
|---|---|---|---|---|---|---|---|
| 25 | 25 | eol | 2.926 | 2.0 | 49.0 | 24.0 | 598 / 658 / 1258 |
| 25 | 25 | new-max | 3.124 | 2.0 | 57.0 | 40.0 | 598 / 178 / 298 |
| 25 | 27.0 | eol | 2.926 | 2.0 | 49.0 | 24.0 | 598 / 658 / 1258 |
| 25 | 27.0 | new-max | 3.124 | 2.0 | 57.0 | 40.0 | 598 / 178 / 298 |
| 15 | 15 | eol | 2.877 | 6.0 | 49.0 | 25.0 | 358 / 658 / 1198 |
| 15 | 15 | new-max | 3.105 | 2.0 | 56.0 | 43.0 | 598 / 238 / 118 |
| 15 | 17.0 | eol | 2.888 | 4.0 | 50.0 | 25.0 | 478 / 598 / 1198 |
| 15 | 17.0 | new-max | 3.109 | 2.0 | 56.0 | 42.0 | 598 / 238 / 178 |

Cadence 60 s. **Worst margins: (a) 358 s, (b) 178 s, (c) 118 s** (c from BT1 READY, worst 19.87 min).

## 5. Layer-B OC channel (ruling Q10-2) and PACK+ resistive faults

Shunt WSL1206 20 mΩ (CELL− tab → N) → R_D/C_D (τ 74–126 ms, the round-8 LOT RC) → LPV821 non-inverting, G = 1 + 1.27 M/10.0 k = 127.7–128.3 (RB520 input clamp) → TLV3011B. IN+ = REF through R_REF 1 M; IN− = pedestal divider (REF via R_PA 1 M, amp via R_PB 1 M; α 0.495–0.505). Output open-drain onto UVOC_B (wired-AND with OUTA_B) → U_GB → DSG_B. **Monostable:** C_FB 4.7 µF + R_FBS 10 k from UVOC_B to IN+. A trip pulls UVOC_B down, the step drives IN+ to the clamp, and IN+ recovers toward REF with τ = R_REF·C_FB; the comparator stays tripped until IN+ passes IN− again, whatever the current does meanwhile (DSG_B is off, so the amp output falls to its rail). Then DSG_B recloses: a persisting fault gives one short pulse per T_OFF. Supply VDD_B (CELL− referenced). Charge current makes the shunt voltage negative: the channel is discharge-only.

| Quantity | Value | Limit | Pass |
|---|---|---|---|
| Comparator threshold at the amp output (REF ± VOS/(1−α) ± C_FB leakage × R_REF 32.28 mV) | 1.173–1.310 V | — | [C] |
| Trip (filtered current), all tolerances | **450–521 mA** | — | [C] |
| Worst normal filtered session current at the cap, η 0.80 (load + BT1 top-off + Wi-Fi burst through τ min) | 348 mA | ≤ trip min / 1.25 = 360 mA | ✓ |
| Same, η 0.85 | 328 mA | — | info |
| False-trip margin (trip min / normal max) | **1.292** | ≥ 1.25 | ✓ |
| Monostable off-time T_OFF (τ 3.38–5.22 s; IN+ clamp credited at 0 V, worst α, REF, VOS) | **2.46–7.54 s** | ≫ trip time | [C; X-CFB bench] |
| Hold margin while off (IN− at rest − IN+ start) | ≥ 0.60 V | > 0 | ✓ |

Fault grid: session state (charger interlocked off), start at float max 3.411 V, 1800 s or until UV_B; no load credited; each pulse = trip_time (τ max, amp pole, tpd) at the pulse's current; off = T_OFF min [C].

| R_f Ω | Corner | I_on A | trip ms | pulse J | pulses | mean W over the session | worst 10 s window J | session kJ | ≤ 2.2 W | ≤ 2.7 kJ |
|---|---|---|---|---|---|---|---|---|---|---|
| 0.5 | new max C, ESR 0.5×max | 3.70 | 21.7 | 0.149 | 727 | 0.060 | 0.74 | 0.107 | ✓ | ✓ |
| 0.5 | EOL 15 °C | 3.08 | 26.0 | 0.123 | 725 | 0.050 | 0.62 | 0.087 | ✓ | ✓ |
| 0.75 | new max C, ESR 0.5×max | 2.91 | 27.5 | 0.175 | 725 | 0.070 | 0.87 | 0.126 | ✓ | ✓ |
| 0.75 | EOL 15 °C | 2.51 | 32.0 | 0.151 | 724 | 0.061 | 0.76 | 0.107 | ✓ | ✓ |
| 1 | new max C, ESR 0.5×max | 2.40 | 33.5 | 0.193 | 723 | 0.077 | 0.96 | 0.138 | ✓ | ✓ |
| 1 | EOL 15 °C | 2.12 | 38.2 | 0.172 | 722 | 0.069 | 0.86 | 0.122 | ✓ | ✓ |
| 1.5 | new max C, ESR 0.5×max | 1.78 | 46.5 | 0.220 | 719 | 0.088 | 1.10 | 0.157 | ✓ | ✓ |
| 1.5 | EOL 15 °C | 1.62 | 51.7 | 0.203 | 718 | 0.081 | 1.01 | 0.143 | ✓ | ✓ |
| 2 | new max C, ESR 0.5×max | 1.41 | 60.9 | 0.242 | 715 | 0.096 | 1.21 | 0.172 | ✓ | ✓ |
| 2 | EOL 15 °C | 1.31 | 66.8 | 0.228 | 713 | 0.091 | 1.14 | 0.160 | ✓ | ✓ |
| 3 | new max C, ESR 0.5×max | 1.00 | 96.0 | 0.286 | 705 | 0.112 | 1.43 | 0.201 | ✓ | ✓ |
| 3 | EOL 15 °C | 0.95 | 103.8 | 0.278 | 702 | 0.109 | 1.39 | 0.193 | ✓ | ✓ |
| 4 | new max C, ESR 0.5×max | 0.77 | 144.7 | 0.345 | 692 | 0.132 | 1.72 | 0.238 | ✓ | ✓ |
| 4 | EOL 15 °C | 0.74 | 156.4 | 0.343 | 687 | 0.131 | 1.71 | 0.235 | ✓ | ✓ |
| 5 | new max C, ESR 0.5×max | 0.63 | 225.2 | 0.457 | 669 | 0.170 | 2.28 | 0.302 | ✓ | ✓ |
| 5 | EOL 15 °C | 0.61 | 248.2 | 0.528 | 657 | 0.195 | 2.64 | 0.319 | ✓ | ✓ |
| 6 (info) | new max C, ESR 0.5×max | 0.53 | 505.3 | 2.580 | 199 | 1.629 | 12.90 | 1.823 | ✓ | ✓ |
| 6 (info) | EOL 15 °C | 0.52 | none | 0.000 | 0 | 1.598 | 0.00 | 1.202 | ✓ | ✓ |
| 8 (info) | new max C, ESR 0.5×max | 0.40 | none | 0.000 | 0 | 1.312 | 0.00 | 1.924 | ✓ | ✓ |
| 8 (info) | EOL 15 °C | 0.40 | none | 0.000 | 0 | 1.256 | 0.00 | 1.248 | ✓ | ✓ |
| 10 (info) | new max C, ESR 0.5×max | 0.33 | none | 0.000 | 0 | 1.071 | 0.00 | 1.633 | ✓ | ✓ |
| 10 (info) | EOL 15 °C | 0.32 | none | 0.000 | 0 | 1.034 | 0.00 | 1.277 | ✓ | ✓ |

**0.5–5 Ω (ruling band): worst mean site power 0.195 W (≤ 2.2 W ✓), worst session energy 0.319 kJ (≤ 2.7 kJ ✓)** [C]. Mean = max(session average, steady pulse duty, continuous sub-trip power).

**Residual above the band (info, not in the ruling):** a fault that draws less than trip max never trips. It starts at R_f ≈ 6.5 Ω minus the path; its power is ≤ trip max × float max = **1.78 W** (≤ 2.2 W at any R_f) and it runs until UV_B, so its energy is bounded only by the cell: ≤ 3.34 kJ (new max C, float max → UV_B min). Raised as open question Q10a-2.

Shunt pulse loading: ≤ I_on² × 20 mΩ for ≤ the trip time, once per T_OFF [U pulse curve: X-RSH].

### 5a. Bolted PACK+ short (reviewer F2): F1 alone must clear it, and neither detector supply may collapse first

Loop: cell ESR + 4 FETs at R_DS(on) min + F1 cold min + shunt min + 5 mΩ copper = 112 mΩ + ESR. F1 Schurter UMT 250 1.6 A T: I²t melt 5.89 A²s [S typ; bound ×2 to clear], breaking 200 A [S]. AO8810 Fig. 9 (SOA) and Fig. 11 (Z_thJA) are graphical only; the 10 ms single-pulse line is not tabulated [U: X-SOA].

| Life | Cell °C | V0 V | ESR mΩ | I_pk A | terminal V | UV_A/UV_B on the sag | VDD hold A/B ms | OC trip ms | F1 clear ms | first to act | FET I²t to clear A²s | ΔT_j K F1 alone / first responder | cell ESR heat J |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| new | 0 | 2.300 | 35 | 15.7 | 1.75 | A/B | 20.1/15.9 | 6.9 | 47.9 | UV sag (µs) | 11.8 | 66 / 7 | 0.4 |
| new | 0 | 2.500 | 35 | 17.0 | 1.90 | A/B | 40.2/32.3 | 6.5 | 40.6 | UV sag (µs) | 11.8 | 78 / 9 | 0.4 |
| new | 0 | 3.000 | 35 | 20.4 | 2.28 | A/B | 90.4/73.4 | 5.8 | 28.2 | UV sag (µs) | 11.8 | 112 / 15 | 0.4 |
| new | 0 | 3.411 | 35 | 23.2 | 2.60 | no | 131.6/107.2 | 5.4 | 21.8 | OC | 11.8 | 144 / 72 | 0.1 |
| new | 25 | 2.300 | 35 | 15.7 | 1.75 | A/B | 20.1/15.9 | 6.9 | 47.9 | UV sag (µs) | 11.8 | 66 / 7 | 0.4 |
| new | 25 | 2.500 | 35 | 17.0 | 1.90 | A/B | 40.2/32.3 | 6.5 | 40.6 | UV sag (µs) | 11.8 | 78 / 9 | 0.4 |
| new | 25 | 3.000 | 35 | 20.4 | 2.28 | A/B | 90.4/73.4 | 5.8 | 28.2 | UV sag (µs) | 11.8 | 112 / 15 | 0.4 |
| new | 25 | 3.411 | 35 | 23.2 | 2.60 | no | 131.6/107.2 | 5.4 | 21.8 | OC | 11.8 | 144 / 72 | 0.1 |
| eol | 0 | 2.300 | 443 | 4.1 | 0.46 | A/B | 20.1/15.9 | 19.5 | 684.5 | UV sag (µs) | 11.8 | 5 / 0 | 5.2 |
| eol | 0 | 2.500 | 443 | 4.5 | 0.50 | A/B | 40.2/32.3 | 18.1 | 579.4 | UV sag (µs) | 11.8 | 5 / 0 | 5.2 |
| eol | 0 | 3.000 | 443 | 5.4 | 0.60 | A/B | 90.4/73.4 | 15.4 | 402.3 | UV sag (µs) | 11.8 | 8 / 0 | 5.2 |
| eol | 0 | 3.411 | 443 | 6.2 | 0.69 | A/B | 131.6/107.2 | 13.8 | 311.3 | UV sag (µs) | 11.8 | 10 / 0 | 5.2 |
| eol | 25 | 2.300 | 140 | 9.1 | 1.02 | A/B | 20.1/15.9 | 10.0 | 141.1 | UV sag (µs) | 11.8 | 22 / 1 | 1.6 |
| eol | 25 | 2.500 | 140 | 9.9 | 1.11 | A/B | 40.2/32.3 | 9.4 | 119.4 | UV sag (µs) | 11.8 | 26 / 2 | 1.6 |
| eol | 25 | 3.000 | 140 | 11.9 | 1.33 | A/B | 90.4/73.4 | 8.2 | 82.9 | UV sag (µs) | 11.8 | 38 / 3 | 1.6 |
| eol | 25 | 3.411 | 140 | 13.5 | 1.51 | A/B | 131.6/107.2 | 7.5 | 64.2 | UV sag (µs) | 11.8 | 49 / 4 | 1.6 |

Worst I_pk **23.2 A** (≤ AO8810 IDM 25 A [S listing; X-IDM], ≤ F1 breaking 200 A). Worst ΔT_j: F1 alone ≤ **144 K** (T_j ≤ 189 °C; single pulse, Z/R_thJA ≤ 0.1 at the clearing time [E/U Fig. 11]); with the first responder acting (UV ≤ 0.5 ms, or OC) ≤ **72 K** (T_j ≤ 117 °C; Z scaled as √t [E]). F1-alone corners above T_j max 150 °C can damage a FET: containment still holds (a shorted FET leaves F1 to clear, an open one stops the current) and the board is then scrap (FW diag). Worst OC trip 19.5 ms; worst F1 clearing bound 684.5 ms. All corners: **contained, detector supplies held** [C].

**Containment argument.** F1 is in series with everything (CELL+ → F1 → TCO1 → PACK+) and clears the bolted current in every corner with no semiconductor action. If the FETs survive, the first responder (UV on the terminal sag in µs, or OC in ms) opens the loop before F1, and the OC monostable then holds DSG_B off for T_OFF (one more pulse per T_OFF until F1 opens or UV latches). If a FET fails short from the pulse, F1 still clears; if it fails open, the current stops. Each layer's detector supply is diode-isolated and held for longer than its response; if one collapsed anyway, its gates go off (UVLO → low, or Ioff + 10 M), and the other layer and F1 remain. A UV sag trip from a cell above its release re-closes when the terminal recovers; that hiccup is ended by the OC monostable or F1 (its duty and the FET stress in it are a SPICE obligation, X-SAG).

## 6. Thermal (reviewer F3)

| Layer | Sensor | Trip °C (setting ± accuracy) | Acts on | Cell bound °C | Pass (≤ 70) |
|---|---|---|---|---|---|
| A | TMP390 on the can (thermal pad, under the plate pocket) | 60 ± 2 | U_GA (DSG_A) | 65 (trip max + gradient 3 K [E]) | ✓ |
| B | TMP390 at the PACK+ zone edge, ≤ 5 mm from the can | 62 ± 2 | U_GB (DSG_B) and Q_FB (charger feed) | 69 (trip max + gradient 5 K [E]) | ✓ |

Hysteresis 10 °C. TCO1 (B0, 71–75 °C) is kept but **not credited** (above 70 °C). A welded TCO1 is covered by TMP_A (layer A) and TMP_B (layer B), both in the discharge path. Charge-direction heat: NTC hot inhibit on /CE (A), TMP_B → Q_FB feed cut (B), TCO2 (B, passive).

**Charger-fed fault (PACK+ short while the charger is enabled).** BQ25173 CC ≤ 192 mA into the site, ≤ 0.75 W (V_PRE max × I_SET max). Bounds [C/E]:

| Bound | Value | Basis |
|---|---|---|
| Temperature at the site, any duration | ≤ T_trip,B max 64 °C + 0.75 W × θ_site→sensor 25 K/W = **83 °C** | [E θ; L10-2 keeps the zone ≤ 10 mm across with TMP_B in it] |
| Same with the cell also feeding (charge state, 2.43 W) | **125 °C** | [E] |
| Session (charger interlocked off), 1.78 W | **108 °C** | [E] |
| Duration | ends when TMP_B trips (Q_FB and DSG_B off); if the sensor never reaches the trip, the site stays below the line above indefinitely | [C] |
| BQ25173 die (fault inside the charger) | TREG 125 °C / TSHUT 150 °C [S] | [S] |
| TPS22950 die at 0.75 W | 147 °C (R_θJA 135.8 °C/W, 45 °C box) | [S/C] |
| MLCC across PACK+ / CELL+ (single short) | excluded: series pairs, or a single cap only behind ≥ 1 kΩ (short ≤ 3.8 mA) (DRC/ERC rule MLCC) | rule |

No firmware credit. The BQ25173 has no safety timer [S SLUSDY6], so the charger-fed duration is bounded by temperature only: a finite time bound would need a hardware charge timer (open question Q10a-1).

## 7. Permits (reviewer F5): pulse-only grant, fresh re-arm, hardware break-before-make

Per direction X (C = GPIO55 charge, D = GPIO54 discharge): GPIO bursts → C_c 4.7 nF C0G → BAT54S → hold C_h 100 nF C0G ∥ R_b 2.2 M → 74AUP2G17 Schmitt on V25 (2.5 V ± 1.5 %, TPS7A0225P) → X_dig. Dead-time store: X_dig → D_st BAT54 (fast charge) → C_st 220 nF ∥ R_st 220 k (slow discharge) → 74AUP2G14 → nX_str. Lockout: X_dig → 74AUP2G14 → nX_dig. **EN_C = AND3(C_dig, nD_dig, nD_str); EN_D = AND3(D_dig, nC_dig, nC_str)** (2 × SN74AUP1G11). Each EN → R_ENf 10 k → C_ENf 1 nF C0G at the consumer, 1 M pull-down there. WDO_N clamps both holds (BAT54C). Firmware: 32 edges per 10 ms tick, ≥ 250 µs apart, bit-banged from the supervised control task; GPIO54/55 never routed to a peripheral.

| Quantity | Value | Requirement | Pass |
|---|---|---|---|
| Transfer ratio a | 0.0408–0.0494 | — | [C] |
| Slow-corner steady hold (V_SYS 3.0, VOH −0.1, 2 VF; a min; τ min 207 ms; tick 12.5 ms) | peak 2.12 V, trough **1.99 V** | > VT+ max 1.77 V | ✓ |
| Grant from 0 V (fresh re-arm) | 2 ticks, ≤ 25 ms | ≥ 2 ticks of bursts | ✓ |
| Glitch immunity: rapid full-swing edges needed from 0 V (fast corner) | **≥ 10 edges** (step ≤ 0.178 V) | boot/reset glitch ≤ 2 edges | ✓ |
| **Fail-off by topology:** a DC level (stuck high, stuck low, stale) passes no charge through C_c; the hold decays from ≤ 3.6 V at τ max 233 ms to VT− min 0.69 V, + consumer 1 ms | **386 ms** | ≤ 500 ms | ✓ |
| WDO asserted: node between edges ≤ WDO VOL 0.02 + BAT54 VF(0.1 mA) 0.24 | 0.26 V | < VT− min 0.69 V | ✓ |
| WDO asserted, pulses continuing: peak after one edge | 0.44 V | < VT+ min 1.37 V | ✓ |
| Lockout (simultaneous requests) | combinational: nY_dig in each AND3; delay 0 + gate tpd | no overlap | ✓ |
| Dead time after X releases (X_dig falls → nX_str rises): C_st from VOH min − VF_st 1.96 V to VT− | **21–74 ms** | ≫ consumer off delay (≤ 1 ms) | ✓ |
| C_st fill (≥ 1 mA through D_st) vs the shortest X_dig high time (hold VT+ min → VT− max at τ min) | 0.50 ms vs 57 ms | fill < high time: full dead time after any grant | ✓ |
| Hand-over hazard (X_dig falls while nX_dig/nX_str settle, ≤ 8 ns): consumer pin reaches ≤ V25 max × t/τ_ENf | 2.2 mV | < lowest consumer VIH 0.40 V | ✓ |
| Real EN reaching the lowest consumer VIH | ≥ 1.6 µs | info | [C] |
| Power-up / brownout / power-down | V25 < 0.8 V: AUP Ioff, EN 1 M pull-downs → OFF; holds and C_st start at 0 | OFF | ✓ |
| Fresh re-arm after reset / WDO release | hold restarts from ≤ VT− and needs the tick count above; no state is retained | fresh request | ✓ |

**Break-before-make at the consumers.** EN_C → Q_CE (DMG1012T; /CE pulled to V_PRE by R_CE 100 k, RPD_CE 3.3 M → /CE ≥ 0.97 V_PRE = charger OFF by default) and, through /CE, Q_OVR (the layer-A override). EN_D → TPS22950 ON (VIH 1.0 V) and TPS63802 EN (1.13 V max). A direction change goes: X EN low (≤ 10 µs RC) → X consumer off → dead time ≥ 21 ms → Y EN rises. Simultaneous requests: both EN stay low. AUP VOH ≥ V25 min − 0.1 = 2.36 V ✓.

## 8. Readback (reviewer F6): reader domain, input-only

| Signal | Source | Reader-domain buffer | Fault isolation |
|---|---|---|---|
| CELL+_S, CELL−_S, M_S, PACK+_S | dividers with **10 M** tops, separate from every protection string | TLV9004IPWR quad follower on 3V3, 10 k series per input → ADS7953 | follower input short to 3V3/GND moves only its own tap; ≤ 0.36 µA through a 10 M top; unpowered reader clamps the tap through its ESD, no control effect |
| /CE (CE_RB) | /CE pin | R_CEr 330 k + R_CEb 1 M to GND → SN74AUP1G17 on 3V3 (input ≤ 2.95 V, < 4.6 V abs max) → expander bit | reader input shorted to GND (or R_CEb short): /CE ≥ V_PRE min × 330 k/430 k = 2.82 V > VIH 1.3 V → charger stays off; shorted to 3V3: /CE pulled up, cannot enable |
| STAT | BQ25173 open-drain | unchanged (expander input, pull-up on 3V3) | input-only |

**Attach rule (#10, DRC):** every readback tap attaches to power copper (pad or pour) of its node, never to a layer A or B Kelvin/sense trace or a comparator input net, so a readback fault cannot shift a protection threshold.

## 9. Quiescent draw and install-by

| Item | µA | Basis |
|---|---|---|
| HSH1840 leakage bound (72 h value) | 70.00 | S ELX1491 |
| U_A TPS3700 IDD max | 13.00 | S SBVS190 7.5 |
| U_B TLV6700 IDD max | 13.00 | S SBVS238 7.5 |
| String A at 3.0 V (+ R_fb/R_pu branch) | 6.88 | C |
| String B at 3.0 V (+ R_fb/R_pu branch) | 6.29 | C |
| Level shifts: DMG1013T + DMG1012T IDSS x 2 | 0.40 | S/E |
| BQ25173 IQ_OUT max (charger off) | 0.80 | S SLUSDY6 |
| TPS22950 ISD max 25 C | 0.40 | S SLVSFJ2B |
| TPS63802 ISD | 0.60 | S SLVSEU9D |
| Split-rail clamp leakage (unpowered 3V3) | 3.40 | C/E round 9 |
| 4 AO8810 gates: IGSS bound (AUP outputs / 22 k pull-ups) | 4.00 | E (spec 10 uA at 8 V: X-IGSS) |
| 4 x 10 M gate-source (all FETs on at 3.0 V) | 1.20 | C |
| TMP390 x 2 (A on the can, B at the PACK+ zone) | 2.00 | S/E SNIS222 |
| SN74AUP1G97 x 2 (DSG_A OR, DSG_B AND) ICC | 1.80 | S |
| LPV821 IQ (OC amplifier) | 0.79 | S/E SNOSD39 |
| TLV3011B IQ (OC comparator + REF) | 5.00 | S SBOS300C |
| OC pedestal R_PA + R_PB (REF -> amp out, 2 M) | 0.64 | C |
| C_FB leakage (X7R IR >= 500 MOhm.uF) | 0.03 | S class / E |
| Readback dividers x 4 (CELL+_S, CELL-_S, M_S, PACK+), 10 M tops; reader unpowered: tap clamped by TLV9004 ESD | 1.44 | C (V/R_top 10 M) |
| **Total (cell + board)** | **131.7** | round 10: 125.6 |

Ship 2.95 ± 0.05 V (worst 2.90), C new min × cold(0 °C) = 510 F. To UV_A max 2.418 V: **21.6 days**; to 2.20 V ≥ 30.0 days. **Install-by: 21 days** (stated 21, calculated ≥ 21), conditional as before.

## 10. Part count (derived from the §11 part rows; same scope as round 10's 59)

| Block | Parts | Count |
|---|---|---|
| Layer A | U_A, R1_A, R2_A, R3_A, R_fb_A, C_INA_A, D_VDD_A, R_VDD_A, C_VDD_A, R_pu_A, U_TA, R_SETA_A, R_SETB_A, U_GA, Q_OVR, R_OVR, R_OI, R_OD, R_pu_OB_A, Q_P_A, Q_M_A, R_gM_A, R_CHG_A, Q_A, R_GS_A1, R_GS_A2 | 26 |
| Permits | Q_CE, R_CE, C_cC, C_cD, D_PC, D_PD, C_hC, C_hD, R_bC, R_bD, D_W, U_LDO, C_LDOi, C_LDOo, U_DIG, U_STR, U_INV, U_ANDC, U_ANDD, C_decL1, C_decL2, D_stC, D_stD, R_stC, R_stD, C_stC, C_stD, R_ENfC, R_ENfD, C_ENfC, C_ENfD, R_ENC, R_END | 33 |
| Layer B | U_B, R1_B, R2_B, R3_B, R_fb_B, C_INA_B, D_VDD_B, R_VDD_B, C_VDD_B, R_pu_B, U_TB, R_SETA_B, R_SETB_B, R_HB, U_GB, D_SB, R_pu_OB_B, Q_P_B, Q_M_B, R_gM_B, R_CHG_B, Q_B, R_GS_B1, R_GS_B2, F1, TCO1, TCO2, Q_FB, Q_FN, R_FBG | 30 |
| OC (B) | R_SH, R_D, C_D, U_AMP, R_F, R_G, D_CL, U_CMP, R_REF, R_PA, R_PB, R_FBS, C_FB | 13 |
| Readback | U_RB, C_decRB, R_ser1, R_ser2, R_ser3, R_ser4, R_Mt, R_Mb, R_CEr, R_CEb, U_CER | 11 |
| **Total** | | **113** (round 10: 59; round 8 basis: 84) |

Kept and not counted (same rule as rounds 9 and 10), each still with its FMEA row: U_CHG BQ25173DSGR, R_FBT BQ25173 FB divider, R_FBB BQ25173 FB divider, U_NTC TLV7042 NTC window (+ NTC, R_NTC, Q_NTC), U_PRE TPS61023 (V_PRE boost), U_PORT TPS22950 port switch, U_STO TPS63802 store converter. Decoupling: the TMP390, AUP1G97, LPV821 and TLV3011B of each layer sit on that layer's C_VDD; the permit logic has two caps on V25. The growth over 59 is the cost of the reviewer F1–F6 fixes and Q10-2, by block above; over 84 see Q10a-4.

## 11. FMEA: one row per part, one row per net (reviewer F2)

Hazards: H1 overcharge, H2 over-discharge, H3 overcurrent/short, H4 over-temperature, H5 charge outside the window. "OC blind -> residual Q10a-3": the OC function is in layer B only (ruling Q10-2); a single OC-chain fault removes the 2.2 W / 2.7 kJ bound and H3 falls back to F1 (bolted), the UV sag in both layers, TMP_A/TMP_B and the TPS22950 limit behind the port.

### 11a. Parts

| Ref | Part | Block | Fault(s) | Layer A after | Layer B after | Outcome |
|---|---|---|---|---|---|---|
| U_A | TPS3700DDCR window | Layer A | OUTA stuck Hi-Z / OUTB stuck Hi-Z / outputs stuck low / VDD pin open | UV_A or OV_A lost / A off / A off (UVLO: OUTA low) | intact | H1 by OV_B + BQ25173 CV; H2 by UV_B; else safe |
| R1_A | sense string resistor | Layer A | open / short / drift | UV_A, OV_A shifted, lost or tripped | intact | H1/H2 by layer B |
| R2_A | sense string resistor | Layer A | open / short / drift | UV_A, OV_A shifted, lost or tripped | intact | H1/H2 by layer B |
| R3_A | sense string resistor | Layer A | open / short / drift | UV_A, OV_A shifted, lost or tripped | intact | H1/H2 by layer B |
| R_fb_A | hysteresis resistor | Layer A | open / short | UV_A hysteresis lost / UV_A shifted | intact | H2 by UV_B |
| C_INA_A | INA+ filter cap | Layer A | short / open | INA+ = CELL- -> UV_A trips (off) / noise | intact | safe / none |
| D_VDD_A | BAT54 VDD feed | Layer A | open / short | VDD_A decays -> UVLO, AUP Ioff + 10 M -> A off / no hold-up: in a bolted short VDD_A follows the sag (fail-off via 10 M, slow) | intact (own feed) | safe / H3 by OC_B + F1 (layer B hold-up intact) |
| R_VDD_A | 1 k VDD feed | Layer A | open / short | A off / C_VDD_A charged through the diode only (inrush, none) | intact | safe / none |
| C_VDD_A | 4.7 uF VDD hold-up | Layer A | short / open | VDD_A = 0 -> A off; drain <= 3.6 mA through 1 k (FW sees the store not holding) / no hold-up (as D_VDD_A short) | intact | safe / H3 by layer B |
| R_pu_A | 220 k NODE_A pull-up | Layer A | open / short | node low -> DSG_A off / node forced high: UV_A, TMP_A lost | intact | safe / H2, H4 by layer B |
| U_TA | TMP390A2DRLR on the can | Layer A | OUTA stuck Hi-Z / stuck low / SETA open | hot trip A lost / A off / OUTA low at power-up (A off) | intact | H4 by TMP_B; safe |
| R_SETA_A | TMP390 set resistor | Layer A | open / short / wrong value | trip shifted or OUTA low | intact | H4 by TMP_B; safe |
| R_SETB_A | TMP390 set resistor | Layer A | open / short / wrong value | trip shifted or OUTA low | intact | H4 by TMP_B; safe |
| U_GA | SN74AUP1G97 (OR: NODE_A, OVR) | Layer A | output stuck high / stuck low / VCC open | UV_A, TMP_A lost / A off / Ioff + 10 M -> off | intact | H2, H4 by layer B; safe |
| Q_OVR | DMG1012T (/CE -> OVR) | Layer A | D-S short / open | override never (A restart blocked, FW diag) / OVR follows V_PRE (UV_A overridden whenever V_PRE is present) | intact | safe / H2 by UV_B |
| R_OVR | 100 k V_PRE -> OVR | Layer A | open / short | override never / OVR = V_PRE, Q_OVR overloaded -> as Q_OVR open | intact | safe / H2 by UV_B |
| R_OI | 100 k OVR -> U_GA | Layer A | open / short | override never (R_OD holds the input low) / no series limit (AUP input tolerates 4.6 V) | intact | safe / none |
| R_OD | 1 M U_GA input pull-down | Layer A | open / short | input floats when V_PRE is dead -> override may assert / override never | intact | H2 by UV_B / safe |
| R_pu_OB_A | OUTB_A pull-up | Layer A | open / short | OV_A cut lost (Q_P_A never on) / OUTB_A held high: OV_A lost | intact | H1 by OV_B + CV |
| Q_P_A | DMG1013T OV level shift | Layer A | D-S short / open | CHG_A held off (charge lost) / OV_A cut lost | intact | safe / H1 by OV_B |
| Q_M_A | DMG1012T CHG_A clamp | Layer A | D-S short / open | CHG_A off / OV_A cut lost | intact | safe / H1 by OV_B |
| R_gM_A | Q_M_A gate resistor | Layer A | open / short | OV_A cut lost / none | intact | H1 by OV_B / none |
| R_CHG_A | 22 k CHG_A pull-up | Layer A | open / short | CHG_A off / Q_M_A sinks 0.17 mA, OV_A still cuts | intact | safe |
| Q_A | AO8810 dual (DSG_A, CHG_A) | Layer A | D-S short / G-S short / open | that cut lost / FET off / open | intact | H1/H2 by layer B; H3 by F1 + OC_B; open = store lost |
| R_GS_A1 | 10 M gate-source | Layer A | open / short | dead-VDD default rests on AUP Ioff only / gate held off | intact | H2 by layer B; safe |
| R_GS_A2 | 10 M gate-source | Layer A | open / short | dead-VDD default rests on AUP Ioff only / gate held off | intact | H2 by layer B; safe |
| Q_CE | DMG1012T EN_C -> /CE | Permits | D-S short / open | charger on and override asserted without a permit / charger never on | intact | H1 by OV_A + OV_B; H2 by UV_B (and EN_D still needs its own permit); safe |
| R_CE | 100 k /CE pull-up from V_PRE | Permits | open / short | /CE falls to RPD_CE 3.3 M: charger on without permit / Q_CE overloaded -> charger never on | intact | as Q_CE short / safe |
| U_B | TLV6700DDCR window | Layer B | OUTA / OUTB stuck Hi-Z / stuck low / VDD pin open | intact | UV_B or OV_B lost / B off / B off | H1/H2 by layer A |
| R1_B | sense string resistor | Layer B | open / short / drift | intact | UV_B, OV_B shifted, lost or tripped | H1/H2 by layer A |
| R2_B | sense string resistor | Layer B | open / short / drift | intact | UV_B, OV_B shifted, lost or tripped | H1/H2 by layer A |
| R3_B | sense string resistor | Layer B | open / short / drift | intact | UV_B, OV_B shifted, lost or tripped | H1/H2 by layer A |
| R_fb_B | hysteresis resistor | Layer B | open / short | intact | UV_B hysteresis lost / shifted | H2 by UV_A |
| C_INA_B | INA+ filter cap | Layer B | short / open | intact | UV_B trips (off) / noise | safe / none |
| D_VDD_B | BAT54 VDD feed | Layer B | open / short | intact (own feed) | B off / no hold-up: in a bolted short VDD_B may brown out before OC_B acts (fail-off via 10 M, slow) | safe / H3 by UV_A sag + F1 (layer A hold-up intact) |
| R_VDD_B | 1 k VDD feed | Layer B | open / short | intact | B off / none | safe / none |
| C_VDD_B | 4.7 uF VDD hold-up | Layer B | short / open | intact | B off, <= 3.6 mA drain / no hold-up (as D_VDD_B short) | safe / H3 by layer A + F1 |
| R_pu_B | 220 k UVOC_B pull-up | Layer B | open / short | intact | node low -> DSG_B off / UV_B and OC lost | safe / H2 by UV_A; OC blind -> residual Q10a-3 |
| U_TB | TMP390A2DRLR at the PACK+ zone | Layer B | OUTA stuck Hi-Z / stuck low / SETA open | intact | hot trip B lost / B off + feed off / OUTA low (B off) | H4 by TMP_A (discharge), NTC hot + TCO2 (charge); safe |
| R_SETA_B | TMP390 set resistor | Layer B | open / short / wrong value | intact | trip shifted or OUTA low | H4 by TMP_A; safe |
| R_SETB_B | TMP390 set resistor | Layer B | open / short / wrong value | intact | trip shifted or OUTA low | H4 by TMP_A; safe |
| R_HB | 1 M HB pull-up | Layer B | open / short | intact | HB low: B off + feed off / HB stuck high: TMP_B lost | safe / H4 by TMP_A |
| U_GB | SN74AUP1G97 (AND: UVOC_B, HB) | Layer B | output stuck high / stuck low / VCC open | intact | UV_B, OC, TMP_B lost on DSG_B / B off / Ioff + 10 M -> off | H2, H4 by layer A; OC blind -> residual Q10a-3; safe |
| D_SB | SS14 across DSG_B | Layer B | short / open | intact | DSG_B bypassed in discharge: UV_B, OC, TMP_B lost / restart from below UV_B needs the A override and the DSG_B body diode | H2/H4 by layer A; OC blind -> residual Q10a-3; restart degraded (FW diag) |
| R_pu_OB_B | OUTB_B pull-up | Layer B | open / short | intact | OV_B cut lost | H1 by OV_A + CV |
| Q_P_B | DMG1013T OV level shift | Layer B | D-S short / open | intact | CHG_B off / OV_B lost | safe / H1 by OV_A |
| Q_M_B | DMG1012T CHG_B clamp | Layer B | D-S short / open | intact | CHG_B off / OV_B lost | safe / H1 by OV_A |
| R_gM_B | Q_M_B gate resistor | Layer B | open / short | intact | OV_B cut lost / none | H1 by OV_A / none |
| R_CHG_B | 22 k CHG_B pull-up | Layer B | open / short | intact | CHG_B off / none | safe |
| Q_B | AO8810 dual (DSG_B, CHG_B) | Layer B | D-S short / G-S short / open | intact | that cut lost / off / open | H1/H2 by layer A; H3 by F1 + UV_A sag; open = store lost |
| R_GS_B1 | 10 M gate-source | Layer B | open / short | intact | dead-VDD default on Ioff only / gate held off | H2 by layer A; safe |
| R_GS_B2 | 10 M gate-source | Layer B | open / short | intact | dead-VDD default on Ioff only / gate held off | H2 by layer A; safe |
| F1 | Schurter 3403.0168 UMT 250 1.6 A T | Layer B | short (welded) / open | intact | fuse lost / store lost | H3 by OC_B + UV sag + TMP_A/B; safe |
| TCO1 | SETfuse B0 (cell+, on the can) | Layer B | welded / open | intact | TCO1 lost (never credited) / store lost | H4 by TMP_A (A) and TMP_B (B); safe |
| TCO2 | SETfuse B0 (charger feed) | Layer B | welded / open | intact | TCO2 lost / charging lost | H4 charger-fed by NTC hot (A) and TMP_B -> Q_FB (B); safe |
| Q_FB | DMG2305UX feed P-FET | Layer B | D-S short / open | intact | TMP_B feed cut lost / charging lost | H4 charger-fed by NTC hot (A) + TCO2; safe |
| Q_FN | DMG1012T Q_FB driver | Layer B | D-S short / open | intact | feed always on (TMP_B feed cut lost) / feed off | as Q_FB short / safe |
| R_FBG | 1 M Q_FB gate pull-up | Layer B | open / short | intact | Q_FB gate floats (on or off) / feed off | as Q_FB short / safe |
| R_SH | WSL1206R0200FEA 20 mOhm shunt | OC (B) | open / short / drift | open: store lost | short: OC blind / shifted | safe / OC blind -> residual Q10a-3 / band in §5 |
| R_D | OC filter resistor (LOT RC) | OC (B) | open / short | intact | amp input held by C_D only (drift: blind or trip) / unfiltered (nuisance trips on bursts) | OC blind -> residual Q10a-3 / safe |
| C_D | OC filter cap | OC (B) | short / open | intact | amp input = CELL- (blind) / unfiltered (nuisance) | OC blind -> residual Q10a-3 / safe |
| U_AMP | LPV821DBVR | OC (B) | output stuck low / stuck high / VS open | intact | blind / trips (B off) / blind | OC blind -> residual Q10a-3 / safe |
| R_F | 1.27 M gain resistor | OC (B) | open / short | intact | gain -> open loop: trips on any current / G = 1: blind | safe / OC blind -> residual Q10a-3 |
| R_G | 10.0 k gain resistor | OC (B) | open / short | intact | G = 1: blind / gain -> open loop: trips | OC blind -> residual Q10a-3 / safe |
| D_CL | RB520 amp input clamp | OC (B) | short / open | intact | amp input clamped (blind) / clamp lost (bolted-short input overstress; amp may fail low = blind) | OC blind -> residual Q10a-3 |
| U_CMP | TLV3011BIDBVR | OC (B) | output stuck Hi-Z / stuck low / REF high | intact | blind / B off / trip raised | OC blind -> residual Q10a-3 / safe |
| R_REF | 1 M REF -> IN+ | OC (B) | open / short | intact | IN+ held by C_FB only (drifts: blind or trip) / monostable off-time collapses to R_FBS x C_FB (~50 ms): trip intact, duty bound weakened | OC blind -> residual Q10a-3 (bound weakened) |
| R_PA | 1 M pedestal REF -> IN- | OC (B) | open / short | intact | pedestal lost: trip unchanged, off-time shortened to the node recovery / IN- = REF: comparator at threshold (blind or trip) | bound weakened / OC blind -> residual Q10a-3 |
| R_PB | 1 M amp -> IN- | OC (B) | open / short | intact | IN- = REF (as R_PA short) / pedestal lost (as R_PA open) | OC blind -> residual Q10a-3 / bound weakened |
| R_FBS | 10 k C_FB -> IN+ | OC (B) | open / short | intact | monostable lost: filter-limited hiccup (round-10 draft behaviour) / IN+ clamp current up to the 10 mA output limit | bound weakened (Q10a-3) / none |
| C_FB | 4.7 uF X7R monostable cap | OC (B) | short / open | intact | IN+ tied to the node through 10 k: never trips / monostable lost | OC blind -> residual Q10a-3 / bound weakened |
| C_cC | 4.7 nF C0G pump coupling | Permits | short / open | intact | intact | short: the hold follows the GPIO DC level (a stuck-high GPIO holds the grant; WDO clamp and layers still act) / open: no grant |
| C_cD | 4.7 nF C0G pump coupling | Permits | short / open | intact | intact | short: the hold follows the GPIO DC level (a stuck-high GPIO holds the grant; WDO clamp and layers still act) / open: no grant |
| D_PC | BAT54S pump diodes | Permits | short / open | intact | intact | no grant (safe) |
| D_PD | BAT54S pump diodes | Permits | short / open | intact | intact | no grant (safe) |
| C_hC | 100 nF C0G hold | Permits | short / open | intact | intact | no grant / grant follows single edges (glitch immunity lost; functional: permits are not a protection layer) |
| C_hD | 100 nF C0G hold | Permits | short / open | intact | intact | no grant / grant follows single edges (glitch immunity lost; functional: permits are not a protection layer) |
| R_bC | 2.2 M hold bleed | Permits | open / short | intact | intact | fail-off not bounded by the hold (WDO clamp, layers) / no grant |
| R_bD | 2.2 M hold bleed | Permits | open / short | intact | intact | fail-off not bounded by the hold (WDO clamp, layers) / no grant |
| D_W | BAT54C WDO clamp | Permits | open / short | intact | intact | WDO clamp lost (topology fail-off intact) / holds tied together through WDO_N (both off) |
| U_LDO | TPS7A0225PDBVR 2.5 V | Permits | output high / low / short | intact | intact | V25 <= V_SYS: thresholds up, slower grant / EN off (safe) |
| C_LDOi | LDO cap | Permits | short / open | intact | intact | V_SYS or V25 short: permits off / LDO unstable (functional: permits are not a protection layer) |
| C_LDOo | LDO cap | Permits | short / open | intact | intact | V_SYS or V25 short: permits off / LDO unstable (functional: permits are not a protection layer) |
| U_DIG | 74AUP2G17 Schmitt digitizer | Permits | output stuck high / stuck low | intact | intact | grant without permit (functional: permits are not a protection layer; lockout still blocks the other direction) / no grant |
| U_STR | 74AUP2G14 dead-time inverter | Permits | output stuck high / stuck low | intact | intact | dead time lost (lockout still combinational) / that direction's partner never enabled |
| U_INV | 74AUP2G14 lockout inverter | Permits | output stuck high / stuck low | intact | intact | simultaneous-request lockout reduced to the dead-time store (overlap <= C_st fill time) / partner never enabled |
| U_ANDC | SN74AUP1G11 3-input AND | Permits | output stuck high / stuck low | intact | intact | consumer on without permit; overlap possible: A override + port on -> UV_A bypassed, H2 by UV_B / consumer off |
| U_ANDD | SN74AUP1G11 3-input AND | Permits | output stuck high / stuck low | intact | intact | consumer on without permit; overlap possible: A override + port on -> UV_A bypassed, H2 by UV_B / consumer off |
| C_decL1 | 100 nF V25 decoupling | Permits | short / open | intact | intact | V25 short: permits off / none |
| C_decL2 | 100 nF V25 decoupling | Permits | short / open | intact | intact | V25 short: permits off / none |
| D_stC | BAT54 dead-time charge | Permits | open / short | intact | intact | no dead time (lockout still combinational; consumer RC 10 us) / dead time lost |
| D_stD | BAT54 dead-time charge | Permits | open / short | intact | intact | no dead time (lockout still combinational; consumer RC 10 us) / dead time lost |
| R_stC | 220 k dead-time bleed | Permits | open / short | intact | intact | dead-time store never decays: partner blocked (safe) / no dead time |
| R_stD | 220 k dead-time bleed | Permits | open / short | intact | intact | dead-time store never decays: partner blocked (safe) / no dead time |
| C_stC | 220 nF dead-time cap | Permits | short / open | intact | intact | no dead time / no dead time |
| C_stD | 220 nF dead-time cap | Permits | short / open | intact | intact | no dead time / no dead time |
| R_ENfC | 10 k EN filter | Permits | open / short | intact | intact | consumer EN held by its 1 M pull-down: off (safe) / hazard filter lost (ns hazard reaches the consumer) |
| R_ENfD | 10 k EN filter | Permits | open / short | intact | intact | consumer EN held by its 1 M pull-down: off (safe) / hazard filter lost (ns hazard reaches the consumer) |
| C_ENfC | 1 nF C0G EN filter | Permits | short / open | intact | intact | consumer off / hazard filter lost |
| C_ENfD | 1 nF C0G EN filter | Permits | short / open | intact | intact | consumer off / hazard filter lost |
| R_ENC | 1 M consumer pull-down | Permits | open / short | intact | intact | unpowered EN defined by AUP Ioff only / consumer off |
| R_END | 1 M consumer pull-down | Permits | open / short | intact | intact | unpowered EN defined by AUP Ioff only / consumer off |
| U_RB | TLV9004IPWR followers (3V3) | Readback | input short to 3V3 / to GND / output stuck / unpowered | intact | intact | a divider tap pulled to 3V3/GND through its 10 M top: <= 0.36 uA, readback wrong (FW diag); no control path |
| C_decRB | 100 nF 3V3 decoupling | Readback | short / open | intact | intact | 3V3 short (#10 supply fault) / none |
| R_ser1 | 10 k follower input | Readback | open / short | intact | intact | readback lost / ESD current limit lost (<= 0.36 uA from a 10 M top) |
| R_ser2 | 10 k follower input | Readback | open / short | intact | intact | readback lost / ESD current limit lost (<= 0.36 uA from a 10 M top) |
| R_ser3 | 10 k follower input | Readback | open / short | intact | intact | readback lost / ESD current limit lost (<= 0.36 uA from a 10 M top) |
| R_ser4 | 10 k follower input | Readback | open / short | intact | intact | readback lost / ESD current limit lost (<= 0.36 uA from a 10 M top) |
| R_Mt | 10 M M_S divider top | Readback | short / open | intact | intact | M tied to the follower input through 10 k (<= 0.33 mA into ESD; M is power copper, not a sense trace) / readback lost |
| R_Mb | M_S divider bottom | Readback | short / open | intact | intact | readback wrong |
| R_CEr | 330 k /CE -> reader | Readback | short / open | /CE loaded by 1 M: >= 3.3 V (charger state unchanged) | intact | readback only / lost |
| R_CEb | 1 M reader-side divider bottom | Readback | short / open | /CE >= V_PRE x 330 k/430 k = 2.8 V > VIH 1.3 V (charger off stays off) | intact | reads low / reader input up to 3.78 V (<= 4.6 V abs max; readback fine) |
| U_CER | SN74AUP1G17 (3V3) /CE buffer | Readback | input short to 3V3 / to GND / unpowered | /CE pulled toward 3.3 V or 0 through 330 k: stays >= 2.8 V when Q_CE is off; Q_CE on still wins | intact | readback only: cannot enable the charger or override |
| U_CHG | BQ25173DSGR | Kept (not counted) | pass short / CV high / /CE ignored / ISET short | OV_A cuts CHG_A; OCP 0.9-1.1 A latched (ISET) | OV_B cuts CHG_B; F1 >= 2 In; TMP_B -> Q_FB | H1 by OV_A + OV_B; H3 by OCP + F1 |
| R_FBT | BQ25173 FB divider | Kept (not counted) | open / short | CV high -> OV_A | OV_B | H1 |
| R_FBB | BQ25173 FB divider | Kept (not counted) | open / short | CV high -> OV_A | OV_B | H1 |
| U_NTC | TLV7042 NTC window (+ NTC, R_NTC, Q_NTC) | Kept (not counted) | stuck 'in window' | cold/hot charge inhibit lost | TMP_B hot -> Q_FB (no cold block in B) | H5 cold: room >= 0 C and the 0.43 C rate (Q10-5); hot: TMP_B, TCO2 |
| U_PRE | TPS61023 (V_PRE boost) | Kept (not counted) | FB open: output high | BQ25173 VIN OVP / CV; OV_A | OV_B | H1 |
| U_PORT | TPS22950 port switch | Kept (not counted) | short / ILIM lost / ON stuck | UV_A sag | OC_B, F1 | H3 by OC_B + F1; H2 by UV_A/UV_B |
| U_STO | TPS63802 store converter | Kept (not counted) | input short | as a PACK+ short behind the port | OC_B, F1 | H3 |

### 11b. Nets

| Net | Fault(s) | Layer A after | Layer B after | Outcome |
|---|---|---|---|---|
| CELL+ (tab) | open / short to CELL- | VDD_A, string A lost -> A off / cell short (cell-internal: outside scope) | B off | safe; tab short is a cell fault |
| CELL+_KA (Kelvin A) | open / short to CELL- | A off (UVLO) / UV_A trips, D_VDD_A + 1 k limit | intact | safe |
| CELL+_KB (Kelvin B) | open / short to CELL- | intact | B off / UV_B trips | safe |
| CELL- (tab) | open (Kelvin return) | A loses its reference: 10 M holds DSG_A off | B loses its reference: off | safe |
| CELL-_KA | open | U_A, U_GA, U_TA float -> 10 M: DSG_A off | intact | safe |
| CELL-_KB | open | intact | U_B, U_GB, OC float -> DSG_B off | safe |
| N (shunt / DSG_A source) | short to CELL- / to M / to GND | intact / pair A bypassed / pair A + shunt bypassed | OC blind / intact / pair B also bypassed | OC blind -> residual Q10a-3 / H by layer B / **N-GND excluded by DRC L10-1** |
| M (between pairs) | short to GND / to CELL- | intact / pair A + shunt bypassed | pair B bypassed / OC blind | other layer covers / OC blind -> residual Q10a-3 + layer B UV/OV |
| CELL- to GND (both pairs bypassed) | bridge | pair A bypassed | pair B bypassed | **excluded by DRC rule L10-1 (CELL-, N, M, GND never adjacent; M island between; >= 0.5 mm; no shared via field)** |
| D_A (pair A common drain) | short to CELL- / to GND | pair A shorted / pair A half bypassed | intact | layer B covers |
| D_B (pair B common drain) | short to GND / to M | intact | CHG_B or DSG_B bypassed | layer A covers |
| GND | local open at a layer | n/a (A references CELL-) | n/a (B references CELL-) | none |
| PACK+ (zone) | bolted short to GND | UV_A on the sag (when the terminal falls below UV_A) | OC_B in ms; F1 clears | §5a: contained in every corner, F1 alone suffices |
| PACK+ (zone) | resistive short 0.5-5 ohm | UV_A when the cell reaches it | OC_B monostable: duty-bounded | §5 |
| PACK+ to CELL+ copper bridge (F1/TCO1 bypassed) | bridge | intact | F1 + TCO1 lost | **excluded by DRC rule L10-2 (PACK+ zone)**; H3 by OC_B + UV sag |
| F1_T (F1 to TCO1) | short to GND | as PACK+ short | as PACK+ short (F1 upstream clears) | §5a |
| VDDF_A (D_VDD_A to R_VDD_A) | short to CELL- | A off; D_VDD_A limits nothing: <= cell short through the BAT54 (200 mA class) -> diode opens (A off) | intact | safe; keep VDDF_A <= 2 mm (layout note) |
| VDD_A | short to CELL- / open | A off / A off | intact | safe |
| VDDF_B | short to CELL- | intact | B off (as VDDF_A) | safe |
| VDD_B | short to CELL- / open | intact | B off / B off | safe |
| INA+_A | short to CELL- / to VDD_A | UV_A trips (off) / UV_A lost | intact | safe / H2 by UV_B |
| INB-_A | short to CELL- / to VDD_A | OV_A lost / OV_A trips | intact | H1 by OV_B / safe |
| INA+_B | short to CELL- / to VDD_B | intact | UV_B trips / UV_B lost | safe / H2 by UV_A |
| INB-_B | short to CELL- / to VDD_B | intact | OV_B lost / OV_B trips | H1 by OV_A / safe |
| NODE_A (OUTA_A, TMP_A OUTA, R_pu_A, U_GA in A) | short to VDD_A / to CELL- | UV_A + TMP_A lost / A off | intact | H2, H4 by layer B / safe |
| UVOC_B (OUTA_B, U_CMP out, R_pu_B, C_FB, U_GB in A) | short to VDD_B / to CELL- | intact | UV_B + OC lost / B off | H2 by UV_A; OC blind -> residual Q10a-3 / safe |
| HB (TMP_B OUTA, U_GB in B, Q_FN gate) | short to VDD_B / to CELL- | intact | TMP_B lost / B off + feed off | H4 by TMP_A / safe |
| OVR | short to V_PRE / to GND | UV_A overridden while V_PRE present / override never | intact | H2 by UV_B / safe |
| OVR_I (R_OI to U_GA in B) | short to CELL- / to VDD_A | override never / UV_A overridden always | intact | safe / H2 by UV_B |
| DSG_A_G | short to N / to VDD_A | DSG_A off / DSG_A on (UV_A, TMP_A cut lost) | intact | safe / layer B |
| CHG_A_G | short to M / to VDD_A | CHG_A off / OV_A cut lost | intact | safe / H1 by OV_B |
| DSG_B_G | short to M / to VDD_B | intact | DSG_B off / DSG_B on (UV_B, OC, TMP_B lost) | safe / layer A; OC blind -> residual Q10a-3 |
| CHG_B_G | short to GND / to VDD_B | intact | CHG_B off / OV_B lost | safe / H1 by OV_A |
| QP_A_G (OUTB_A, Q_P_A gate) | short / open | OV_A cut lost or CHG_A held off | intact | H1 by OV_B / safe |
| QM_A_G | short / open | OV_A cut lost or CHG_A off | intact | H1 by OV_B / safe |
| QP_B_G | short / open | intact | OV_B cut lost or CHG_B off | H1 by OV_A / safe |
| QM_B_G | short / open | intact | OV_B cut lost or CHG_B off | H1 by OV_A / safe |
| SH_F (filter node) | short to CELL- / to VDD_B | intact | blind / trips | OC blind -> residual Q10a-3 / safe |
| AMP_OUT | short to CELL- / to VDD_B | intact | blind / trips | OC blind -> residual Q10a-3 / safe |
| IN+_B (OC comparator) | short to CELL- / to VDD_B | intact | stuck tripped (B off) / blind | safe / OC blind -> residual Q10a-3 |
| IN-_B (pedestal node) | short to CELL- / to VDD_B | intact | blind / stuck tripped | OC blind -> residual Q10a-3 / safe |
| REF_B | short to CELL- / to VDD_B | intact | trip at 0 (B off) / trip raised to VDD (blind) | safe / OC blind -> residual Q10a-3 |
| CFB_M (C_FB to R_FBS) | short to CELL- / to VDD_B | intact | IN+ pulled low via 10 k: B off / blind | safe / OC blind -> residual Q10a-3 |
| /CE | short to GND / to V_PRE | charger on + override / charger off | intact | H1 by OV_A + OV_B; H2 by UV_B / safe |
| V_PRE | short to GND / overvoltage | charger off / CV + OV_A | OV_B | safe / H1 |
| FEED (BQ25173 OUT -> TCO2 -> Q_FB -> PACK+) | short to GND | charger CC <= 192 mA (OCP not reached) | TMP_B -> Q_FB, TCO2 | §6 charger-fed bound |
| EN_C (AND3 output) | short to V25 / to GND | intact | intact | charger permit stuck (functional: permits are not a protection layer) / charger off |
| EN_D (AND3 output) | short to V25 / to GND | intact | intact | port permit stuck (functional: permits are not a protection layer) / port off |
| EN_CF (consumer side, Q_CE gate) | short to V25 / to GND | intact | intact | as Q_CE short / charger off |
| EN_DF (consumer side, TPS22950 ON, TPS63802 EN) | short to V25 / to GND | intact | intact | port on (functional: permits are not a protection layer) / off |
| HOLD_C | short to V_SYS / to GND | intact | intact | grant stuck (V_SYS beats the WDO clamp; functional: permits are not a protection layer) / no grant |
| HOLD_D | short to V_SYS / to GND | intact | intact | as HOLD_C |
| C_dig / D_dig | short to V25 / to GND | intact | intact | grant stuck (lockout still blocks the partner) / no grant |
| nC_dig / nD_dig | short to V25 / to GND | intact | intact | lockout lost for that partner / partner never enabled |
| C_st / D_st nodes | short to V25 / to GND | intact | intact | partner blocked / dead time lost |
| WDO_N | stuck low / stuck high | intact | intact | permits off / WDO clamp lost (topology fail-off intact) |
| V25 | short to V_SYS / to GND | intact | intact | thresholds 3.3 V class (slower grant) / permits off |
| Readback taps (CELL+_S, CELL-_S, M_S, PACK+_S) | short to 3V3 / GND | intact | intact | readback wrong; <= 0.36 uA through a 10 M top; taps attach to power copper, never to a Kelvin/sense trace (§8 rule) |
| Follower outputs (ADS7953 inputs) | short to 3V3 / GND | intact | intact | readback wrong; no control path |
| CE_RB (U_CER input) | short to 3V3 / to GND | /CE >= 2.8 V when Q_CE is off | intact | readback only |

120 part rows (113 counted + 7 kept), 60 net rows. Single faults that defeat both layers: **3**, each excluded by a DRC-enforced layout rule (§12). Rows carrying the OC single-layer residual: 25 (Q10a-3).

## 12. DRC-enforced #10 requirements (ruling Q10-4), each with a trigger fixture

| Rule | Requirement | Enforcement (KiCad custom rules `.kicad_dru` or a netlist check, run in CI) | Trigger fixture (must FAIL) |
|---|---|---|---|
| L10-1 | CELL−, N, M and GND copper never face each other across one gap: the M island sits between pair A and pair B; ≥ 0.5 mm between any two of them on every layer; no via of one within 0.5 mm of another's | `(rule "L10-1" (condition "A.NetClass == 'STORE_NEG' && B.NetClass == 'STORE_NEG' && A.NetName != B.NetName") (constraint clearance (min 0.5mm)))` + `hole_to_hole` for vias; net class STORE_NEG = {/CELL-, /N, /M, GND} | `hardware/drc-fixtures/l10-1.kicad_pcb`: a GND track 0.3 mm from a CELL− pad |
| L10-2 | PACK+ zone: PACK+, FEED and F1/TCO1 output copper only inside rule area `PACKP_ZONE` (≤ 10 × 10 mm, TMP_B inside); ≥ 1 mm PACK+ ↔ CELL+ | `(rule "L10-2" (condition "A.NetName == '/PACK+' && !A.intersectsArea('PACKP_ZONE')") (constraint disallow track via zone))` + clearance PACK+ ↔ CELL+ 1 mm | `l10-2.kicad_pcb`: a PACK+ track outside the area, and a PACK+ pad 0.5 mm from CELL+ |
| MLCC | every MLCC from a low-impedance store net (CELL+, CELL+_KA/KB, PACK+, FEED, VDDF_A/B) to CELL−/GND is a series pair (mid-node `*_MID`); a single cap is allowed only on a node fed through ≥ 1 kΩ (VDD_A/VDD_B) | `kicad-cli sch export netlist` + `tools/check_mlcc_pairs.py` in CI | `l10-mlcc.kicad_sch`: a single 1 µF from PACK+ to GND |
| RB-attach | readback divider tops attach to power copper of their node, never to a Kelvin/sense or comparator-input net | net-tie / netlist check: no `R_*t` readback part shares a net with a layer A/B string or comparator input | `l10-rb.kicad_sch`: R_Mt top tied to INA+_B |

## 13. What changes at the #10 boundary and in the #8 handoff

| Item | Round 10 | Round 10a |
|---|---|---|
| #10 DRC / CI | rules as notes | L10-1, L10-2, MLCC, RB-attach as CI-enforced rules, each with a must-FAIL fixture (§12) |
| #10 GPIO55 CHG_CMD / GPIO54 DISCH_CMD | 100 Hz toggle | 32-edge bursts per 10 ms tick, ≥ 250 µs apart, bit-banged from the supervised control task; never a peripheral; no pad pull-down needed (C_c blocks DC) |
| #10 V_SYS loads | — | TPS7A0225P (~1 µA) + 5 AUP packages (≤ 5 µA) + TLV9004 (≤ 4 × 60 µA [listing]) ≈ 0.25 mA ≈ 0.8 mW |
| #10 ADS7953 channels | CELL+_S, CELL−_S, M_S, PACK+ direct | same channels, via TLV9004 followers, 10 M divider tops (scale factors change) |
| #10 expander bits | CE_RB, STAT | CE_RB via 330 k / 1 M → SN74AUP1G17 on 3V3; STAT unchanged; no new bits |
| #10 WDO_N | clamps both pumps | unchanged (BAT54C into both holds) |
| #10 placement | — | TMP_A on the can (thermal pad); TMP_B inside PACKP_ZONE; OC shunt Kelvin at the CELL− tab; C_VDD_A/B at their layer |
| #8 handoff | — | store backlight cap 255 cd/m²; +0.8 mW on V_SYS to the dark budget; install-by 21 d; line draw unchanged (I_SET, V_PRE, BT1-first); OC trip ≥ 450 mA filtered: #8's store-session load profile must stay below 360 mA filtered |

## 14. Sourcing alternates and sourcing_risk (ruling)

| Part | Selected | Alternate(s) | Status |
|---|---|---|---|
| TLV7042 (NTC window) | TLV7042DDFR C2867856 (0 stock) | TLV7042DGKR C2760466 (same die, VSSOP-8); MCP6542-I/SN C69031 (Microchip, push-pull) [U fit: thresholds/IQ] | sourcing_risk |
| F1 | Schurter 3403.0168 C3166327 (0 stock) | SCT1032T1.6A250V C19712561; S6125-H-1.6A C2692009 — I²t and breaking capacity [U] | sourcing_risk |
| BQ25173 | C2942216 (thin) | none pin-compatible | sourcing_risk |
| AO8810 | C21426 | FS8205A (Fortune) [U] — AOS lists AO8810 as Last Time Buy | sourcing_risk (pre-freeze hold) |
| Layer-B window, different manufacturer (optional) | TLV6700 (TI) | 2 × MCP65R41/46 (Microchip comparator + 1.21 V ref) [U] | sourcing_risk, non-blocking |
| LPV821 | C2864006 | TLV8541 / MCP6V81 class [U] | sourcing_risk (single source) |
| TLV3011B | C20345920 | TLV3012B push-pull with diode-OR [U] | sourcing_risk (single source) |
| SN74AUP1G97 | TI | SN74LVC1G97 (1.65–5.5 V, ICC ≤ 10 µA; fallback if AUP above 3.6 V VCC is not accepted) | sourcing_risk |
| SN74AUP1G11 ×2 (new) | TI | SN74LVC1G11 [U stock] | sourcing_risk (stock unverified) |
| TMP390A2DRLR ×2 | TI | none pin-compatible [U stock] | sourcing_risk (stock unverified) |

## 15. Summary line

cap 255 cd/m²; Must η 0.80 +102.8 s, η 0.85 +191.1 s; recharge worst (a) 358 s, (b) 178 s, (c) 118 s; OC trip 450–521 mA (margin 1.29), T_OFF 2.46–7.54 s, 0.5–5 Ω ≤ 0.195 W / 0.319 kJ; bolted I_pk ≤ 23.2 A, OC ≤ 19.5 ms, F1 ≤ 684 ms; fail-off 386 ms; dead time 21–74 ms; quiescent 131.7 µA; install-by 21 d (calc 21.6); parts 113; EL-7 5 °C η 0.80 12.1 min.
