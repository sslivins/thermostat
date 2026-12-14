# Store upsize, round 2 (issue #9): calculation output

`store_upsize.py`, stdlib + `buffer.py`/`envelope.py` imports. **Calculated, not measured.** Tags: [S] sourced, [C] calculated, [E] estimate/design choice, [U] unverified proxy.

## 1. Active-touch load envelope (finding 1)

LED at the 300 cd/m² floor (78 mA) 0.639 W, at 140 mA 1.147 W, at L_min 21 mA (45 cd/m²) 0.172 W, driver input at V_BR [C buffer.py]. Radio: RX 0.394 W, TX burst 1.369 W, FW-TX1 D = 5% → 0.4427 W average (contract basis). REST_AWAKE 0.6794 W already includes CPU 0.198 W [E], panel + CTP 0.247 W [S max], RGB stream 0.080 W [E] and 2 % TX 0.0274 W, which is replaced by the radio term. V_BR regulated by the TPS63802 at 2.964–3.066 V. Branch line W = (I_CAP min − REST / VBUCK min) × V_BR min.

| Envelope | REST W (VBUCK) | Set point | I_CAP min A | Branch line W | Store W at V_BR (floor) | Store W at cell, η 0.85 | at η 0.90 typ | J for 15 min at cell (η 0.85) |
|---|---|---|---|---|---|---|---|---|
| LEG: round 1 legacy: REST awake (2 % TX, no RX), no radar | 0.6794 | L1 1.30 W | 0.3519 | 0.4491 | 0.1899 | 0.2234 | 0.2110 | 201 |
| LEG: round 1 legacy: REST awake (2 % TX, no RX), no radar | 0.6794 | contingency 1.232 W | 0.3332 | 0.3939 | 0.2452 | 0.2884 | 0.2724 | 260 |
| ACT: active touch, contract radio (continuous RX + 5 % TX), radar AWAKE | 1.0977 | L1 1.30 W | 0.3519 | 0.0835 | 0.5555 | 0.6536 | 0.6173 | 588 |
| ACT: active touch, contract radio (continuous RX + 5 % TX), radar AWAKE | 1.0977 | contingency 1.232 W | 0.3332 | 0.0282 | 0.6108 | 0.7186 | 0.6787 | 647 |
| ACT+H: ACT + hold-up cell recharge (0.176 W) concurrent | 1.2737 | L1 1.30 W | 0.3519 | 0.0000 | 0.6390 | 0.7518 | 0.7100 | 677 |
| ACT+H: ACT + hold-up cell recharge (0.176 W) concurrent | 1.2737 | contingency 1.232 W | 0.3332 | 0.0000 | 0.6390 | 0.7518 | 0.7100 | 677 |
| PS: sensitivity: ACT with Wi-Fi power save (RX duty 10 %) [needs FW rule] | 0.7608 | L1 1.30 W | 0.3519 | 0.3780 | 0.2611 | 0.3072 | 0.2901 | 276 |
| PS: sensitivity: ACT with Wi-Fi power save (RX duty 10 %) [needs FW rule] | 0.7608 | contingency 1.232 W | 0.3332 | 0.3227 | 0.3164 | 0.3722 | 0.3515 | 335 |

Scoring envelope: **ACT at 1.232 W** (worst set point) unless stated. Round 1 used LEG at 1.232 W: 0.245 W at V_BR (the 0.251 W figure). ACT+H: the hold-up recharge (outside the branch) takes the remaining line share, so the store carries the whole LED. Only time at ≥ the 300 cd/m² floor counts toward 15 min; at 140 mA the store load is 1.316 W (sensitivity, §3c).

## 2. Thresholds: float, loaded cut-off and the degraded-session reserve

- Float: BQ25173 FB 0.8 V ±1 %, 0.1 % divider → V_float × 0.9880 … × 1.0120 [S SLUSDY6 6.5]. The 15 min count starts at the minimum float (CV holds indefinitely while dark; no termination).
- Independent loaded cut-off: TPS3840PH (push-pull, active high) on the cell terminal, fixed VIT− **2.40 V** (cells with a 2.2 V minimum) or **2.55 V** (HSH, VinaTech: 2.5 V minimum rated working), ±1.5% (−40…125 °C), hysteresis 75–125 mV, IDD ≤ 0.7 µA [S SNVSB03E 6.5]. It opens the discharge P-FET; because it senses the loaded terminal, the cell OCV is always ≥ the trip (orderable 2.4 V / 2.55 V variants [U]).
- V_RES (firmware, ADS7953 CH13, ±1% [E]): the end of the counted 15 min and the start of the degraded session (45 cd/m²). Chosen per store as the lowest 10 mV step for which the reserve from V_RES min to the UV trip max carries ≥ 60 s of degraded UI [E, UX] and ≥ 0.779 J (contract L5) at EOL, 35 °C and 5 °C, ACT at 1.232 W. The reserve is not counted in the 15 min.
- Cold/aged ESR: initial DC ESR max × 2 at EOL [S] × cold factor (×1 at ≥ 25 °C → ×10 at −25 °C, log-linear; C −50 % at −25 °C, linear) [S HSH ELX1491 low-temperature row; U as a proxy for HS/HSL/VinaTech].

## 3. 15 min score per store (EOL unless stated)

C basis: nominal × (1 − tolerance) × 0.7 (EOL); ESR: max initial × 2. Envelope ACT; 'min' = time from float min to V_RES max (loaded); margin vs 900 s. Reserve = degraded seconds after V_RES.

| Store | V_RES nom | UV trip nom | C F (EOL) | ESR Ω (EOL) | 35 °C, 1.232 W: min | margin s | reserve s | 35 °C, 1.30 W: min | 25 °C new: min | 5 °C EOL: min | −15 °C EOL: min | ACT+H 35 °C: min | PS 35 °C: min | 140 mA 35 °C: min |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| HS1625 @3.6 V (ruled) | 2.51 | 2.40 | 123.2 | 0.200 | **8.3** | -399 | 88 | 9.2 | 12.3 | 6.0 | 3.3 | 8.0 | 16.6 | 4.3 |
| HS1625 @3.5 V | 2.51 | 2.40 | 123.2 | 0.200 | **7.4** | -458 | 88 | 8.2 | 10.9 | 5.3 | 2.8 | 7.0 | 14.7 | 3.8 |
| HS1625 @3.4 V | 2.51 | 2.40 | 123.2 | 0.200 | **6.4** | -515 | 88 | 7.1 | 9.5 | 4.5 | 2.2 | 6.1 | 12.9 | 3.3 |
| HS1625 @3.7 V | 2.51 | 2.40 | 123.2 | 0.200 | **9.4** | -339 | 88 | 10.3 | 13.8 | 6.8 | 3.9 | 8.9 | 18.6 | 4.9 |
| HSL1625 @3.6 V | 2.51 | 2.40 | 123.2 | 0.200 | **8.3** | -399 | 88 | 9.2 | 12.3 | 6.0 | 3.3 | 8.0 | 16.6 | 4.3 |
| HS1625 + HS1225 @3.6 V (reserved 2nd cell) | 2.49 | 2.40 | 190.4 | 0.133 | **13.4** | -96 | 80 | 14.8 | 19.6 | 10.0 | 6.3 | 12.8 | 26.4 | 7.1 |
| HS1625 + HS1225 @3.5 V | 2.49 | 2.40 | 190.4 | 0.133 | **11.9** | -187 | 80 | 13.1 | 17.4 | 8.8 | 5.4 | 11.3 | 23.5 | 6.2 |
| HSH1630 @3.5 V | 2.64 | 2.55 | 252.0 | 0.120 | **13.5** | -88 | 98 | 14.9 | 19.8 | 10.1 | 6.1 | 12.9 | 26.7 | 7.1 |
| HSH1630 @3.4 V | 2.64 | 2.55 | 252.0 | 0.120 | **11.6** | -205 | 98 | 12.8 | 17.0 | 8.5 | 5.0 | 11.0 | 22.9 | 6.0 |
| HSH1840 @3.4 V | 2.63 | 2.55 | 476.0 | 0.140 | **22.0** | +419 | 112 | 24.3 | 32.4 | 15.9 | 8.9 | 20.9 | 43.7 | 11.4 |
| HSH1840 @3.3 V | 2.63 | 2.55 | 476.0 | 0.140 | **18.4** | +204 | 112 | 20.4 | 27.2 | 13.1 | 6.9 | 17.5 | 36.8 | 9.4 |
| HSH1840 @3.2 V | 2.63 | 2.55 | 476.0 | 0.140 | **14.9** | -4 | 112 | 16.6 | 22.3 | 10.4 | 4.9 | 14.2 | 30.0 | 7.6 |
| VEL13353 @3.6 V | 2.65 | 2.55 | 157.5 | 0.200 | **9.4** | -339 | 86 | 10.3 | 13.8 | 6.7 | 3.5 | 8.9 | 18.7 | 4.8 |
| 2 x LIC1840RS @3.6 V | 2.51 | 2.40 | 119.0 | 0.060 | **8.4** | -394 | 84 | 9.3 | 12.2 | 6.6 | 4.6 | 8.1 | 16.4 | 4.5 |
| 2 x HV1840 EDLC @2.5 V, TPS61021A (existing circuit) | 1.06 | BUF_LOW 1.00 | 75.6 | 0.018 | **4.3** | -642 | — | — | — | — | — | — | — | — |

2 x HV1840 with the round-1 legacy load (LEG): 10.8 min, the 11 min the lead quoted; under ACT it is 4.3 min.

**Result (finding 1).** 1 × HS1625 at a 3.6 V float gives **8.3 min** at EOL, 35 °C, ACT, 1.232 W, η 0.85: **-399 s** against 15 min. It needs 647 J at the cell for 15 min at 0.719 W. The ruling cannot be met by HS1625 alone under the contract radio envelope; see §3b.

### 3b. What closes the gap (EOL, 35 °C, ACT, 1.232 W)

| Lever | Result | Cost / scope |
|---|---|---|
| HS1625 + HS1225 @3.6 V (reserved 2nd cell) | 13.4 min (-96 s) | see §8 sourcing; fit in the study |
| HSH1630 @3.4 V | 11.6 min (-205 s) | see §8 sourcing; fit in the study |
| HSH1630 @3.5 V | 13.5 min (-88 s) | see §8 sourcing; fit in the study |
| HSH1840 @3.4 V | 22.0 min (+419 s) | see §8 sourcing; fit in the study |
| HSH1840 @3.3 V | 18.4 min (+204 s) | see §8 sourcing; fit in the study |
| HSH1840 @3.2 V | 14.9 min (-4 s) | see §8 sourcing; fit in the study |
| VEL13353 @3.6 V | 9.4 min (-339 s) | see §8 sourcing; fit in the study |
| HS1625 @3.6 V + FW Wi-Fi power save during store sessions | 16.6 min (+98 s) | firmware rule + reviewer acceptance of a new radio envelope |
| HS1625 @3.6 V, η 0.90 typical (not a bound) | 8.9 min (-368 s) | needs a measured η floor |

### 3c. Brightness

Only time at ≥ 300 cd/m² (78 mA) counts. A user setting above the floor drains faster: at 140 mA the ruled HS1625 gives 4.3 min. Proposal for UX: on the store, backlight = min(user setting, floor). This conflicts with the UX 'no backlight cap' line, so it needs a UX ruling.

## 4. Life and temperature (finding 2)

**Supported by Eaton:** 1000 h at 3.8 V and T_max (HS 70 °C, HSL 60 °C, HSH 70 °C) to ΔC ≤ 30 %, ESR ≤ 200 % [S]. Everything below is an extrapolation (sensitivity, not an assurance): ×2 per 10 °C below T_max, and ×2 per k volts below 3.8 V applied at the float **maximum** (FB +1.2 %). The central k = 0.212 V comes from Eaton's own HS derating (3.8 V at 70 °C ≡ 3.5 V at 85 °C, i.e. 0.3 V ≡ 15 °C) and Taiyo's identical LIC derating.

**HS1625** (T_max 70 °C), years to the EOL criterion:

| Float | k | 25 °C | 35 °C | 45 °C |
|---|---|---|---|---|
| 3.2 V | central 0.212 V/doubling (Eaton HS 3.8 V@70 C = 3.5 V@85 C; Taiyo same) | 16.2 | 8.1 | 4.0 |
| 3.2 V | weak 0.33 V/doubling [E] | 8.4 | 4.2 | 2.1 |
| 3.2 V | no voltage benefit (floor) | 2.6 | 1.3 | 0.6 |
| 3.3 V | central 0.212 V/doubling (Eaton HS 3.8 V@70 C = 3.5 V@85 C; Taiyo same) | 11.6 | 5.8 | 2.9 |
| 3.3 V | weak 0.33 V/doubling [E] | 6.8 | 3.4 | 1.7 |
| 3.3 V | no voltage benefit (floor) | 2.6 | 1.3 | 0.6 |
| 3.4 V | central 0.212 V/doubling (Eaton HS 3.8 V@70 C = 3.5 V@85 C; Taiyo same) | 8.4 | 4.2 | 2.1 |
| 3.4 V | weak 0.33 V/doubling [E] | 5.5 | 2.7 | 1.4 |
| 3.4 V | no voltage benefit (floor) | 2.6 | 1.3 | 0.6 |
| 3.5 V | central 0.212 V/doubling (Eaton HS 3.8 V@70 C = 3.5 V@85 C; Taiyo same) | 6.0 | 3.0 | 1.5 |
| 3.5 V | weak 0.33 V/doubling [E] | 4.4 | 2.2 | 1.1 |
| 3.5 V | no voltage benefit (floor) | 2.6 | 1.3 | 0.6 |
| 3.6 V | central 0.212 V/doubling (Eaton HS 3.8 V@70 C = 3.5 V@85 C; Taiyo same) | 4.3 | 2.2 | 1.1 |
| 3.6 V | weak 0.33 V/doubling [E] | 3.6 | 1.8 | 0.9 |
| 3.6 V | no voltage benefit (floor) | 2.6 | 1.3 | 0.6 |
| 3.7 V | central 0.212 V/doubling (Eaton HS 3.8 V@70 C = 3.5 V@85 C; Taiyo same) | 3.1 | 1.5 | 0.8 |
| 3.7 V | weak 0.33 V/doubling [E] | 2.9 | 1.5 | 0.7 |
| 3.7 V | no voltage benefit (floor) | 2.6 | 1.3 | 0.6 |

**HSL1625** (T_max 60 °C), years to the EOL criterion:

| Float | k | 25 °C | 35 °C | 45 °C |
|---|---|---|---|---|
| 3.2 V | central 0.212 V/doubling (Eaton HS 3.8 V@70 C = 3.5 V@85 C; Taiyo same) | 8.1 | 4.0 | 2.0 |
| 3.2 V | weak 0.33 V/doubling [E] | 4.2 | 2.1 | 1.0 |
| 3.2 V | no voltage benefit (floor) | 1.3 | 0.6 | 0.3 |
| 3.3 V | central 0.212 V/doubling (Eaton HS 3.8 V@70 C = 3.5 V@85 C; Taiyo same) | 5.8 | 2.9 | 1.5 |
| 3.3 V | weak 0.33 V/doubling [E] | 3.4 | 1.7 | 0.8 |
| 3.3 V | no voltage benefit (floor) | 1.3 | 0.6 | 0.3 |
| 3.4 V | central 0.212 V/doubling (Eaton HS 3.8 V@70 C = 3.5 V@85 C; Taiyo same) | 4.2 | 2.1 | 1.0 |
| 3.4 V | weak 0.33 V/doubling [E] | 2.7 | 1.4 | 0.7 |
| 3.4 V | no voltage benefit (floor) | 1.3 | 0.6 | 0.3 |
| 3.5 V | central 0.212 V/doubling (Eaton HS 3.8 V@70 C = 3.5 V@85 C; Taiyo same) | 3.0 | 1.5 | 0.7 |
| 3.5 V | weak 0.33 V/doubling [E] | 2.2 | 1.1 | 0.6 |
| 3.5 V | no voltage benefit (floor) | 1.3 | 0.6 | 0.3 |
| 3.6 V | central 0.212 V/doubling (Eaton HS 3.8 V@70 C = 3.5 V@85 C; Taiyo same) | 2.2 | 1.1 | 0.5 |
| 3.6 V | weak 0.33 V/doubling [E] | 1.8 | 0.9 | 0.4 |
| 3.6 V | no voltage benefit (floor) | 1.3 | 0.6 | 0.3 |
| 3.7 V | central 0.212 V/doubling (Eaton HS 3.8 V@70 C = 3.5 V@85 C; Taiyo same) | 1.5 | 0.8 | 0.4 |
| 3.7 V | weak 0.33 V/doubling [E] | 1.5 | 0.7 | 0.4 |
| 3.7 V | no voltage benefit (floor) | 1.3 | 0.6 | 0.3 |

**HSH1630** (T_max 70 °C), years to the EOL criterion:

| Float | k | 25 °C | 35 °C | 45 °C |
|---|---|---|---|---|
| 3.2 V | central 0.212 V/doubling (Eaton HS 3.8 V@70 C = 3.5 V@85 C; Taiyo same) | 16.2 | 8.1 | 4.0 |
| 3.2 V | weak 0.33 V/doubling [E] | 8.4 | 4.2 | 2.1 |
| 3.2 V | no voltage benefit (floor) | 2.6 | 1.3 | 0.6 |
| 3.3 V | central 0.212 V/doubling (Eaton HS 3.8 V@70 C = 3.5 V@85 C; Taiyo same) | 11.6 | 5.8 | 2.9 |
| 3.3 V | weak 0.33 V/doubling [E] | 6.8 | 3.4 | 1.7 |
| 3.3 V | no voltage benefit (floor) | 2.6 | 1.3 | 0.6 |
| 3.4 V | central 0.212 V/doubling (Eaton HS 3.8 V@70 C = 3.5 V@85 C; Taiyo same) | 8.4 | 4.2 | 2.1 |
| 3.4 V | weak 0.33 V/doubling [E] | 5.5 | 2.7 | 1.4 |
| 3.4 V | no voltage benefit (floor) | 2.6 | 1.3 | 0.6 |
| 3.5 V | central 0.212 V/doubling (Eaton HS 3.8 V@70 C = 3.5 V@85 C; Taiyo same) | 6.0 | 3.0 | 1.5 |
| 3.5 V | weak 0.33 V/doubling [E] | 4.4 | 2.2 | 1.1 |
| 3.5 V | no voltage benefit (floor) | 2.6 | 1.3 | 0.6 |
| 3.6 V | central 0.212 V/doubling (Eaton HS 3.8 V@70 C = 3.5 V@85 C; Taiyo same) | 4.3 | 2.2 | 1.1 |
| 3.6 V | weak 0.33 V/doubling [E] | 3.6 | 1.8 | 0.9 |
| 3.6 V | no voltage benefit (floor) | 2.6 | 1.3 | 0.6 |
| 3.7 V | central 0.212 V/doubling (Eaton HS 3.8 V@70 C = 3.5 V@85 C; Taiyo same) | 3.1 | 1.5 | 0.8 |
| 3.7 V | weak 0.33 V/doubling [E] | 2.9 | 1.5 | 0.7 |
| 3.7 V | no voltage benefit (floor) | 2.6 | 1.3 | 0.6 |

**HSH1840** (T_max 70 °C), years to the EOL criterion:

| Float | k | 25 °C | 35 °C | 45 °C |
|---|---|---|---|---|
| 3.2 V | central 0.212 V/doubling (Eaton HS 3.8 V@70 C = 3.5 V@85 C; Taiyo same) | 16.2 | 8.1 | 4.0 |
| 3.2 V | weak 0.33 V/doubling [E] | 8.4 | 4.2 | 2.1 |
| 3.2 V | no voltage benefit (floor) | 2.6 | 1.3 | 0.6 |
| 3.3 V | central 0.212 V/doubling (Eaton HS 3.8 V@70 C = 3.5 V@85 C; Taiyo same) | 11.6 | 5.8 | 2.9 |
| 3.3 V | weak 0.33 V/doubling [E] | 6.8 | 3.4 | 1.7 |
| 3.3 V | no voltage benefit (floor) | 2.6 | 1.3 | 0.6 |
| 3.4 V | central 0.212 V/doubling (Eaton HS 3.8 V@70 C = 3.5 V@85 C; Taiyo same) | 8.4 | 4.2 | 2.1 |
| 3.4 V | weak 0.33 V/doubling [E] | 5.5 | 2.7 | 1.4 |
| 3.4 V | no voltage benefit (floor) | 2.6 | 1.3 | 0.6 |
| 3.5 V | central 0.212 V/doubling (Eaton HS 3.8 V@70 C = 3.5 V@85 C; Taiyo same) | 6.0 | 3.0 | 1.5 |
| 3.5 V | weak 0.33 V/doubling [E] | 4.4 | 2.2 | 1.1 |
| 3.5 V | no voltage benefit (floor) | 2.6 | 1.3 | 0.6 |
| 3.6 V | central 0.212 V/doubling (Eaton HS 3.8 V@70 C = 3.5 V@85 C; Taiyo same) | 4.3 | 2.2 | 1.1 |
| 3.6 V | weak 0.33 V/doubling [E] | 3.6 | 1.8 | 0.9 |
| 3.6 V | no voltage benefit (floor) | 2.6 | 1.3 | 0.6 |
| 3.7 V | central 0.212 V/doubling (Eaton HS 3.8 V@70 C = 3.5 V@85 C; Taiyo same) | 3.1 | 1.5 | 0.8 |
| 3.7 V | weak 0.33 V/doubling [E] | 2.9 | 1.5 | 0.7 |
| 3.7 V | no voltage benefit (floor) | 2.6 | 1.3 | 0.6 |

**VEL13353** (T_max 70 °C), years to the EOL criterion:

| Float | k | 25 °C | 35 °C | 45 °C |
|---|---|---|---|---|
| 3.2 V | central 0.212 V/doubling (Eaton HS 3.8 V@70 C = 3.5 V@85 C; Taiyo same) | 16.2 | 8.1 | 4.0 |
| 3.2 V | weak 0.33 V/doubling [E] | 8.4 | 4.2 | 2.1 |
| 3.2 V | no voltage benefit (floor) | 2.6 | 1.3 | 0.6 |
| 3.3 V | central 0.212 V/doubling (Eaton HS 3.8 V@70 C = 3.5 V@85 C; Taiyo same) | 11.6 | 5.8 | 2.9 |
| 3.3 V | weak 0.33 V/doubling [E] | 6.8 | 3.4 | 1.7 |
| 3.3 V | no voltage benefit (floor) | 2.6 | 1.3 | 0.6 |
| 3.4 V | central 0.212 V/doubling (Eaton HS 3.8 V@70 C = 3.5 V@85 C; Taiyo same) | 8.4 | 4.2 | 2.1 |
| 3.4 V | weak 0.33 V/doubling [E] | 5.5 | 2.7 | 1.4 |
| 3.4 V | no voltage benefit (floor) | 2.6 | 1.3 | 0.6 |
| 3.5 V | central 0.212 V/doubling (Eaton HS 3.8 V@70 C = 3.5 V@85 C; Taiyo same) | 6.0 | 3.0 | 1.5 |
| 3.5 V | weak 0.33 V/doubling [E] | 4.4 | 2.2 | 1.1 |
| 3.5 V | no voltage benefit (floor) | 2.6 | 1.3 | 0.6 |
| 3.6 V | central 0.212 V/doubling (Eaton HS 3.8 V@70 C = 3.5 V@85 C; Taiyo same) | 4.3 | 2.2 | 1.1 |
| 3.6 V | weak 0.33 V/doubling [E] | 3.6 | 1.8 | 0.9 |
| 3.6 V | no voltage benefit (floor) | 2.6 | 1.3 | 0.6 |
| 3.7 V | central 0.212 V/doubling (Eaton HS 3.8 V@70 C = 3.5 V@85 C; Taiyo same) | 3.1 | 1.5 | 0.8 |
| 3.7 V | weak 0.33 V/doubling [E] | 2.9 | 1.5 | 0.7 |
| 3.7 V | no voltage benefit (floor) | 2.6 | 1.3 | 0.6 |

Can temperature: 30–35 °C on the room basis (energy-buffer.md §6) → 35 °C scored; 45 °C is the warm-wall-box case. At 3.6 V the central estimate at 35 °C is 2.2 y; with no voltage benefit it is 1.3 y. Cycling: ~20 sessions/day × 10 y = 73k cycles vs 500k (HS) / 250k (HSL) rated [S], small next to float ageing.

**Sun Peaks cold soak (unheated chalet).** HS operating −15…+70 °C, HSL −25…+60 °C, HSH/VinaTech −25…+70 °C [S]. No storage-temperature range, cold ESR curve or cold-charge limit is published for HS/HSL [U]. The model uses the HSH −25 °C row as the proxy. Design rule proposed: charge inhibited below 0 °C and above 60 °C at the can NTC [E, qualified review]; discharge (screen on the store) inhibited below the cell T_min (−15 °C HS, −25 °C HSL); below that the UI runs line-only (L_min). The 15 min is not claimed below 25 °C; §3 lists 5 °C and −15 °C as derated cases.

## 5. Charger and recharge (finding 3)

Topology: V_BR → **TPS61023** boost to V_PRE 4.10 V (3.990–4.211 V, VREF ±2.5 % [S SLVSF14B]) → **BQ25173** CC/CV to the float. No current-limited boost: the charge current is set by R_ISET, and a V_BR regulation loop (op-amp on V_BR at 3.25 V driving a FET in series with R_ISET; BQ25173 'changes in R_ISET while charging immediately translate to changes in charge current' [S SLUSDY6 7.3.1.1]) lowers the current when the throttle limits, so V_BR stays above U95's 3.22 V and the charger never hunts. FET open → R_ISET open → zero current (BQ25173 open-ISET behaviour [S]).
BQ25173 headroom: V_PRE min − float max (3.6 V) = 0.346 V ≥ VSLEEPZ max + hysteresis 0.255 V [S].

R_ISET chosen: **2.43 kΩ** (E96, 1 %) → I_CHG 110 / 123 / 137 mA. Branch draw at I_CHG max, V_BR 3.30 V: 0.2066 A (= V_PRE max × I / (η 0.85 × V_BR) + Iq).

| Dark state | Set point | Hold-up recharge | Branch available A | Max-setting draw A | Loop acts? | Guaranteed I_CHG A |
|---|---|---|---|---|---|---|
| DK: dark, contract REST_DARK (2 % TX) + radar DARK | L1 1.30 W | no | 0.2414 | 0.2066 | no | 0.1100 |
| DK: dark, contract REST_DARK (2 % TX) + radar DARK | L1 1.30 W | yes | 0.1895 | 0.2066 | yes | 0.1100 |
| DK: dark, contract REST_DARK (2 % TX) + radar DARK | contingency 1.232 W | no | 0.2228 | 0.2066 | no | 0.1100 |
| DK: dark, contract REST_DARK (2 % TX) + radar DARK | contingency 1.232 W | yes | 0.1709 | 0.2066 | yes | 0.1100 |
| DK-RX: dark, contract radio worst (continuous RX + 5 % TX) + radar DARK | L1 1.30 W | no | 0.1189 | 0.2066 | yes | 0.0776 |
| DK-RX: dark, contract radio worst (continuous RX + 5 % TX) + radar DARK | L1 1.30 W | yes | 0.0670 | 0.2066 | yes | 0.0435 |
| DK-RX: dark, contract radio worst (continuous RX + 5 % TX) + radar DARK | contingency 1.232 W | no | 0.1003 | 0.2066 | yes | 0.0653 |
| DK-RX: dark, contract radio worst (continuous RX + 5 % TX) + radar DARK | contingency 1.232 W | yes | 0.0484 | 0.2066 | yes | 0.0313 |

In line-power terms the max-setting charger takes 0.725 W at VBUCK max; the old BQ25173 at 165 mA took 0.579 W. The charger is inside the throttle, so it cannot raise the line VA in any case.

### 5b. Recharge trajectories (time-stepped CC/CV, ESR + 0.1 Ω path)

'Full' = BQ25173 STAT, OUT ≥ 98 % of VREG [S SLUSDY6]; reported for VREG min. Start = the state at the end of a 15 min session from full (or at V_RES if the store runs out first), ACT, 1.232 W, 35 °C. Restore = screen minutes (ACT, to V_RES) available after 10 min dark. Requirement (lead, UX to confirm): restore ≥ 5 min in ≤ 10 min; full ≤ 60 min. Cut-to-full (from the UV trip) is the stress case. Charge at 25 °C (charging is blocked below 0 °C).

| Store | Session envelope | Life | Dark basis | I_CHG A | Start OCV V | Restore after 10 min: min | Session-end → full: min | Cut → full: min |
|---|---|---|---|---|---|---|---|---|
| HS1625 @3.6 V (ruled) | ACT | eol | DK | 0.110 | 2.591 | 4.3 | 16.7 | 19.6 |
| HS1625 @3.6 V (ruled) | ACT | eol | DK-RX | 0.065 | 2.591 | 2.5 | 28.1 | 33.0 |
| HS1625 @3.6 V (ruled) | ACT | new-max | DK | 0.110 | 2.778 | 7.9 | 28.3 | 42.0 |
| HS1625 @3.6 V (ruled) | ACT | new-max | DK-RX | 0.065 | 2.778 | 6.0 | 47.7 | 70.7 |
| HS1625 @3.6 V (ruled) | PS (FW rule) | eol | DK | 0.110 | 2.678 | 10.3 | 15.1 | 19.6 |
| HS1625 @3.6 V (ruled) | PS (FW rule) | eol | DK-RX | 0.065 | 2.678 | 6.6 | 25.4 | 33.0 |
| HS1625 @3.6 V (ruled) | PS (FW rule) | new-max | DK | 0.110 | 3.179 | 30.9 | 12.3 | 42.0 |
| HS1625 @3.6 V (ruled) | PS (FW rule) | new-max | DK-RX | 0.065 | 3.179 | 26.9 | 20.7 | 70.7 |
| HS1625 + HS1225 @3.6 V (reserved 2nd cell) | ACT | eol | DK | 0.110 | 2.553 | 4.1 | 26.9 | 30.3 |
| HS1625 + HS1225 @3.6 V (reserved 2nd cell) | ACT | eol | DK-RX | 0.065 | 2.553 | 2.4 | 45.3 | 51.0 |
| HS1625 + HS1225 @3.6 V (reserved 2nd cell) | ACT | new-max | DK | 0.110 | 3.077 | 19.1 | 25.3 | 64.9 |
| HS1625 + HS1225 @3.6 V (reserved 2nd cell) | ACT | new-max | DK-RX | 0.065 | 3.077 | 17.2 | 42.6 | 109.3 |
| HSH1630 @3.4 V | ACT | eol | DK | 0.110 | 2.699 | 4.3 | 22.7 | 26.9 |
| HSH1630 @3.4 V | ACT | eol | DK-RX | 0.065 | 2.699 | 2.5 | 38.2 | 45.2 |
| HSH1630 @3.4 V | ACT | new-max | DK | 0.110 | 2.980 | 15.1 | 25.6 | 57.6 |
| HSH1630 @3.4 V | ACT | new-max | DK-RX | 0.065 | 2.980 | 13.2 | 43.0 | 97.0 |
| HSH1840 @3.3 V | ACT | eol | DK | 0.110 | 2.808 | 7.8 | 28.0 | 43.8 |
| HSH1840 @3.3 V | ACT | eol | DK-RX | 0.065 | 2.808 | 6.0 | 47.1 | 73.7 |
| HSH1840 @3.3 V | ACT | new-max | DK | 0.110 | 3.059 | 30.6 | 21.1 | 93.8 |
| HSH1840 @3.3 V | ACT | new-max | DK-RX | 0.065 | 3.059 | 28.6 | 35.5 | 158.0 |

## 6. Protection numbers (finding 4)

- Credible fault energy, HS1625: C max 264 F (+20 %) at the 4.00 V surge rating = **2112 J**; at the OV trip max 3.76 V: 1871 J; rated stored energy 0.293 Wh (1055 J). Short-circuit current 38 A, continuous 1.1 A [S Eaton TD 11043 (11/2021)].
- Credible fault energy, HSH1840: C max 1020 F (+20 %) at the 4.35 V surge rating = **9650 J**; at the OV trip max 3.76 V: 7228 J; rated stored energy 0.967 Wh (3481 J). Short-circuit current 54.3 A, continuous 4.25 A [S Eaton ELX1491 (01/2025)].
- HS: 'repeated short circuit permanently damages leads' [S TD 11043]. Shipping: UN3508 asymmetric capacitors ≤ 0.3 Wh are exempt (HS1625 0.293 Wh, Eaton states no restrictions); HSH1630 (0.51 Wh) and HSH1840 (0.97 Wh) are above 0.3 Wh, so UN3508 packaging and marking apply to the cell and possibly to the finished product [U, shipping review].
- Highest normal discharge current: LED 140 mA with no line share, η 0.85, at the UV trip min: **0.571 A** (cell continuous rating 1.1 A [S]). Fuse at the cell + terminal: 1.5 A fast-acting, interrupting rating ≥ 50 A DC (> 38 A cell short-circuit current) [E, part to select]. A V_BR or board short drives the TPS63802 to its 4–5.75 A boost peak limit [S SLVSEU9D 6.5]; the fuse opens that case. A short on the cell side of the fuse is limited only by the cell (38 A): layout and spacing item.
- OV: TLV7031 + REF3125 at 3.72 V ±1.2% (3.675–3.765 V) forces BQ25173 /CE high. Float max at 3.6 V = 3.643 V → +0.032 V margin; at 3.7 V float it collides (-0.069 V), so 3.7 V is excluded.
- Self-discharge HS1625 @3.6 V new (176 F), cell 12 µA (72 h spec, a bound) + board 2.0 µA behind the disconnect: float → 2.2 V **197 days**; UV trip → 2.2 V **29 days**.
- Self-discharge HS1625 @3.6 V EOL (123 F), cell 12 µA (72 h spec, a bound) + board 2.0 µA behind the disconnect: float → 2.2 V **138 days**; UV trip → 2.2 V **20 days**.
- Self-discharge HSL1625 @3.6 V new (176 F), cell 25 µA (72 h spec, a bound) + board 2.0 µA behind the disconnect: float → 2.2 V **102 days**; UV trip → 2.2 V **15 days**.
- Self-discharge HSL1625 @3.6 V EOL (123 F), cell 25 µA (72 h spec, a bound) + board 2.0 µA behind the disconnect: float → 2.2 V **72 days**; UV trip → 2.2 V **11 days**.
- Self-discharge HSH1630 @3.4 V new (360 F), cell 70 µA (72 h spec, a bound) + board 2.0 µA behind the disconnect: float → 2.2 V **67 days**; UV trip → 2.2 V **20 days**.
- Self-discharge HSH1630 @3.4 V EOL (252 F), cell 70 µA (72 h spec, a bound) + board 2.0 µA behind the disconnect: float → 2.2 V **47 days**; UV trip → 2.2 V **14 days**.
- Self-discharge HSH1840 @3.3 V new (680 F), cell 70 µA (72 h spec, a bound) + board 2.0 µA behind the disconnect: float → 2.2 V **116 days**; UV trip → 2.2 V **38 days**.
- Self-discharge HSH1840 @3.3 V EOL (476 F), cell 70 µA (72 h spec, a bound) + board 2.0 µA behind the disconnect: float → 2.2 V **81 days**; UV trip → 2.2 V **27 days**.

## 7. VA deltas against contract rev 9 (finding 4)

- Added V_BR capacitance 54 µF [E]: extra inrush charge 0.189 mC from 0 V; at I_OS min 303 mA it adds 0.63 ms to the U90 enable.
- Added V_BR capacitance 54 µF [E]: extra inrush charge 0.189 mC from 0 V; at I_OS nom 345 mA it adds 0.55 ms to the U90 enable.
- Added V_BR capacitance 54 µF [E]: extra inrush charge 0.189 mC from 0 V; at I_OS max 392 mA it adds 0.48 ms to the U90 enable.
- First second: SHED is asserted at reset, so U90 is off and the whole store chain (behind U90) is unpowered from the line → no change.
- H-VA-FAULT / P-CAP3: the fault branch is billed at I_OS max (≤ 392 mA) and the store is not credited (va_rev9 §S). The new charger chain draws ≤ 0.207 A at its max setting, inside the existing branch fault; any single fault in TPS61023/BQ25173/the loop FET is the existing branch-at-I_OS case → **no change**, provided nothing of the store circuit sits upstream of U90 and no path back-feeds VBUCK (§6 of the study).

## 8. Exact-MPN availability, executable quantities (finding 5)

From store_prices.json (fetched 2026-12-14T19:23:28+00:00 UTC; findchips + octopart; listings, not quotes). 'Stock now' = sum of exact-MPN stock at distributors both aggregators mark authorised, counting a distributor once (largest figure; Onlinecomponents.com counted as Master Electronics). Verical is Arrow's marketplace and may overlap Arrow. 'Executable @ q' = lowest unit price at a distributor whose stock ≥ q and MOQ ≤ q.

| MPN | Stock now (authorised) | Distributors with stock | Factory MOQ / lead time | Executable @1 | @10 | @100 |
|---|---|---|---|---|---|---|
| HS1625-3R8227-R | 41 | Newark 2, TME 6, Mouser 33 | MOQ 1296, 27 Weeks, 5 Days; MOQ 1296 | $12.46 (Newark) | $11.32 (Mouser) | **no** |
| HS1225-3R8127-R | 24 | Newark 19, Master 5 | MOQ 1200; MOQ 100 | $21.81 (Newark) | $15.81 (Newark) | **no** |
| HSL1625-3R8227-R | 480 | Newark 30, Future 150, Verical 150, Master 150 | MOQ 1296, 27 Weeks, 5 Days; MOQ 1296 | $12.62 (Newark) | $10.00 (Master) | $6.99 (Future) |
| HSL1225-3R8127-R | 0 | — | MOQ 1200; MOQ 600 | **no** | **no** | **no** |
| HSH1630-3R8457-R | 40 | TTI 40 | MOQ 960; MOQ 240 | **no** | **no** | **no** |
| HSH1235-3R8307-R | 50 | TTI 50 | MOQ 1200; MOQ 300 | **no** | **no** | **no** |
| HSH1840-3R8857-R | 414 | TTI 40, Mouser 374 | MOQ 480, 27 Weeks, 5 Days; MOQ 480 | $26.32 (Mouser) | $17.68 (Mouser) | $17.67 (Mouser) |
| VEL13353R8257G | 5 | Newark 5 | — | $5.03 (Newark) | **no** | **no** |
| LIC1840RS3R8107 | 20 | Verical 20 | — | **no** | $31.29 (Verical) | **no** |
| LIC1840RH3R8107 | 0 | — | — | **no** | **no** | **no** |
| HV1840-2R7606-R | 37829 | Newark 200, Master 19354, Verical 18005, Arrow 270 | — | $9.15 (Newark) | $6.27 (Verical) | $5.02 (Verical) |
| TPS63802DLAR | 21984 | Mouser 9654, DigiKey 12330 | — | $3.40 (DigiKey) | $2.55 (DigiKey) | $2.10 (DigiKey) |
| TPS61023DRLR | 22347 | Arrow 34, Verical 34, Mouser 19104, DigiKey 3175 | — | $1.07 (Arrow) | $0.67 (Verical) | $0.80 (DigiKey) |
| BQ25173DSGR | 0 | — | — | **no** | **no** | **no** |

