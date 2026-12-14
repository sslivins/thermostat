`store_upsize.py`, stdlib + `buffer.py`/`envelope.py` imports. **Calculated, not measured.** Tags: [S] sourced, [C] calculated, [E] estimate/design choice, [U] unverified proxy.

## 1. Active-touch load envelope (F1)

LED driver input at V_BR: 300 cd/m² store cap (78 mA) 0.639 W; 400 cd/m² (104 mA) 0.852 W; 40 cd/m² degraded ceiling (10.4 mA) 0.085 W [C, linear 3.85 cd/m² per mA, E]. Radio: RX 0.394 W, TX burst 1.369 W, FW-TX1 5% → 0.4427 W. REST_AWAKE 0.6794 W minus its 2 % TX 0.0274 W, plus the radio term and the radar AWAKE share 2.96 mW (radar on VBUCK, never on the store).

| Envelope | REST W (VBUCK) | Set point | Branch line W | Store W at cell, 300 cd/m², η 0.85 | at 400 cd/m² | J for 15 min (300) |
|---|---|---|---|---|---|---|
| LEG: round 1 legacy: REST awake (2 % TX, no RX), no radar | 0.6794 | L1 1.30 W | 0.4491 | 0.2234 | 0.4740 | 201 |
| LEG: round 1 legacy: REST awake (2 % TX, no RX), no radar | 0.6794 | contingency 1.232 W | 0.3939 | 0.2884 | 0.5390 | 260 |
| ACT: active touch: contract radio (continuous RX + 5 % TX), radar AWAKE | 1.0977 | L1 1.30 W | 0.0835 | 0.6536 | 0.9042 | 588 |
| ACT: active touch: contract radio (continuous RX + 5 % TX), radar AWAKE | 1.0977 | contingency 1.232 W | 0.0282 | 0.7186 | 0.9692 | 647 |
| ACT+H: ACT + hold-up (BT1) recharge 0.176 W for the whole session (overlap bound) | 1.2737 | L1 1.30 W | 0.0000 | 0.7518 | 1.0024 | 677 |
| ACT+H: ACT + hold-up (BT1) recharge 0.176 W for the whole session (overlap bound) | 1.2737 | contingency 1.232 W | 0.0000 | 0.7518 | 1.0024 | 677 |

ACT+H bound: the BT1 recharge (0.176 W) is assumed to run for the whole session. Physically it lasts ≤ 15 F × 2.5 V / 40 mA = **15.6 min** from empty at the minimum ICHG [C], and only after an outage or at boot.

## 2. Thresholds (F1, F4)

- Float 3.35 V (design): 3.310–3.390 V (BQ25173 FB ±1 %, 0.1 % divider) [S SLUSDY6 6.5].
- UV cut-off (discharge): TPS3840PL26 on the cell, VIT− 2.60 V ±1.5 % → **2.561–2.639 V**; release at VIT+ (+75…125 mV) → 2.636–2.764 V [S SNVSB03E 6.5]. Minimum rated working voltage 2.5 V [S ELX1491]: margin +0.061 V at the trip minimum (loaded terminal).
- V_OK (charge permitted), TLV7042 + REF35250, rising threshold, cell referred: REF ±0.114%, VIO ±8 mV, VHYS 3–25 mV, divider ±0.2% [S/S/E]. Nominal **2.515 V** → **2.501–2.544 V**. Guard: V_OK max 2.544 < UV trip min 2.561 V (OK, 17 mV), so a normal cut-off never blocks the recharge; V_OK min ≥ 2.500 V, so a cell that self-discharged below its rated minimum is never charged by hardware.
- OV1 (comparator, opens Q_CI and sets /CE): 3.50 V nominal → **3.480–3.540 V**; margin over float max +0.090 V; under the 3.8 V rated voltage by 0.260 V.
- OV2 (independent: TPS3840PL34 powered by the cell, output high above VIT+, disables the TPS61023): fires at **3.524–3.676 V** [S SNVSB03E: VIT− ±1.5 %, VHYS 175–225 mV]; margin over float max +0.134 V; under 3.8 V by 0.124 V.
- V_RES (firmware ADC ±1% [E]): end of the counted session; the reserve to the UV trip max must carry ≥ 60 s at 40 cd/m² and ≥ 0.779 J at EOL at 35, 15, 5 °C. **HSH1840: 2.67 V**; HSH1840 + HS1225: 2.67 V.

## 3. Runtime envelope at EOL (F1)

EOL = C min × 0.7, ESR max × 2 [S]; cold factors from §2 of the study (proxy). Ambient = can temperature (no self-heating credit). Minutes from float min to V_RES max, loaded, ACT at 1.232 W, η 0.85, 300 cd/m² unless stated.

| Store, float | Ambient °C | C F | ESR Ω | min | margin vs 15 min s | reserve s (40 cd/m²) | 400 cd/m² min | ACT+H min | η 0.80 min | η 0.90 min | 1.30 W min | breakeven η for 15 min |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| HSH1840 @3.35 V (candidate) | 35 | 476 | 0.140 | **18.6** ✓ | +214 | 80 | 13.3 | 17.7 | 17.4 | 19.8 | 20.6 | 0.701 |
| HSH1840 @3.35 V (candidate) | 25 | 476 | 0.140 | **18.6** ✓ | +214 | 80 | 13.3 | 17.7 | 17.4 | 19.8 | 20.6 | 0.701 |
| HSH1840 @3.35 V (candidate) | 15 | 428 | 0.222 | **16.0** ✓ | +60 | 72 | 11.3 | 15.2 | 14.9 | 17.1 | 17.8 | 0.803 |
| HSH1840 @3.35 V (candidate) | 5 | 381 | 0.352 | **13.2** ✓ | -105 | 64 | 9.0 | 12.5 | 12.3 | 14.2 | 14.9 | 0.942 |
| HSH1840 @3.35 V (candidate) | -15 | 286 | 0.883 | **7.0** | -481 | 48 | 3.9 | 6.4 | 6.3 | 7.7 | 8.2 | 1.000 |
| HSH1840 @3.30 V (round 2) | 35 | 476 | 0.140 | **16.8** ✓ | +109 | 80 | 12.0 | 16.0 | 15.7 | 17.9 | 18.7 | 0.766 |
| HSH1840 @3.30 V (round 2) | 25 | 476 | 0.140 | **16.8** ✓ | +109 | 80 | 12.0 | 16.0 | 15.7 | 17.9 | 18.7 | 0.766 |
| HSH1840 @3.30 V (round 2) | 15 | 428 | 0.222 | **14.4** ✗ | -33 | 72 | 10.1 | 13.7 | 13.5 | 15.4 | 16.1 | 0.878 |
| HSH1840 @3.30 V (round 2) | 5 | 381 | 0.352 | **11.9** ✓ | -188 | 64 | 8.0 | 11.2 | 11.0 | 12.7 | 13.3 | 1.000 |
| HSH1840 @3.30 V (round 2) | -15 | 286 | 0.883 | **6.0** | -540 | 48 | 3.2 | 5.5 | 5.3 | 6.6 | 7.1 | 1.000 |
| HSH1840 @3.40 V | 35 | 476 | 0.140 | **20.3** ✓ | +320 | 80 | 14.6 | 19.4 | 19.0 | 21.6 | 22.5 | 0.645 |
| HSH1840 @3.40 V | 25 | 476 | 0.140 | **20.3** ✓ | +320 | 80 | 14.6 | 19.4 | 19.0 | 21.6 | 22.5 | 0.645 |
| HSH1840 @3.40 V | 15 | 428 | 0.222 | **17.6** ✓ | +156 | 72 | 12.4 | 16.7 | 16.4 | 18.8 | 19.6 | 0.739 |
| HSH1840 @3.40 V | 5 | 381 | 0.352 | **14.6** ✓ | -22 | 64 | 10.1 | 13.9 | 13.6 | 15.7 | 16.4 | 0.867 |
| HSH1840 @3.40 V | -15 | 286 | 0.883 | **8.0** | -421 | 48 | 4.6 | 7.4 | 7.2 | 8.8 | 9.3 | 1.000 |
| HSH1840 + HS1225 @3.35 V | 35 | 543 | 0.104 | **21.6** ✓ | +395 | 91 | 15.6 | 20.6 | 20.2 | 22.9 | 23.9 | 0.609 |
| HSH1840 + HS1225 @3.35 V | 25 | 543 | 0.104 | **21.6** ✓ | +395 | 91 | 15.6 | 20.6 | 20.2 | 22.9 | 23.9 | 0.609 |
| HSH1840 + HS1225 @3.35 V | 15 | 489 | 0.164 | **18.8** ✓ | +230 | 82 | 13.4 | 17.9 | 17.6 | 20.1 | 20.9 | 0.694 |
| HSH1840 + HS1225 @3.35 V | 5 | 435 | 0.260 | **15.9** ✓ | +54 | 73 | 11.1 | 15.1 | 14.8 | 17.0 | 17.8 | 0.809 |
| HSH1840 + HS1225 @3.35 V | -15 | 326 | 0.654 | **9.4** | -336 | 55 | 5.8 | 8.8 | 8.6 | 10.2 | 10.8 | 1.000 |
| HSH1840 + HS1225 @3.30 V | 35 | 543 | 0.104 | **19.6** ✓ | +275 | 91 | 14.1 | 18.7 | 18.3 | 20.8 | 21.7 | 0.666 |
| HSH1840 + HS1225 @3.30 V | 25 | 543 | 0.104 | **19.6** ✓ | +275 | 91 | 14.1 | 18.7 | 18.3 | 20.8 | 21.7 | 0.666 |
| HSH1840 + HS1225 @3.30 V | 15 | 489 | 0.164 | **17.0** ✓ | +122 | 82 | 12.1 | 16.2 | 15.9 | 18.2 | 18.9 | 0.759 |
| HSH1840 + HS1225 @3.30 V | 5 | 435 | 0.260 | **14.3** ✓ | -40 | 73 | 9.9 | 13.6 | 13.3 | 15.3 | 16.0 | 0.884 |
| HSH1840 + HS1225 @3.30 V | -15 | 326 | 0.654 | **8.3** | -405 | 55 | 5.0 | 7.7 | 7.5 | 9.0 | 9.5 | 1.000 |

Must: ≥ 15 min at 15, 25 and 35 °C (✓/✗ on the ACT column). Should: ≥ 10 min at 5 °C. −15 °C is best effort (DU7 below 5 °C). The reserve column must be ≥ 60 s.

**Candidate at the Must corner (15 °C, EOL):** ACT 16.0 min (+60 s), ACT+H bound 15.2 min (+12 s), 400 cd/m² 11.3 min.

## 4. Life (F2: sensitivity only; hold H-STORE-LIFE)

Eaton supports 1000 h at 3.8 V and 70 °C to ΔC ≤ 30 %, ESR ≤ 200 % [S]. Below is an extrapolation, not an assurance: ×2 per 10 °C, ×2 per k volts below 3.8 V at the float maximum.

| Float | k | 25 °C | 35 °C | 45 °C |
|---|---|---|---|---|
| 3.30 V | central 0.212 V/doubling | 11.6 | 5.8 | 2.9 |
| 3.30 V | weak 0.33 V/doubling [E] | 6.8 | 3.4 | 1.7 |
| 3.30 V | no voltage benefit (floor) | 2.6 | 1.3 | 0.6 |
| 3.35 V | central 0.212 V/doubling | 9.9 | 4.9 | 2.5 |
| 3.35 V | weak 0.33 V/doubling [E] | 6.1 | 3.1 | 1.5 |
| 3.35 V | no voltage benefit (floor) | 2.6 | 1.3 | 0.6 |
| 3.40 V | central 0.212 V/doubling | 8.4 | 4.2 | 2.1 |
| 3.40 V | weak 0.33 V/doubling [E] | 5.5 | 2.7 | 1.4 |
| 3.40 V | no voltage benefit (floor) | 2.6 | 1.3 | 0.6 |

## 5. Charger and recharge (F3)

V_BR → TPS61023 (V_PRE 3.76 V: 3.659–3.901 V) → BQ25173 → Q_CI → fuse → cell. Headroom at the float: V_PRE min − float max = 0.268 V ≥ VSLEEPZ max + hysteresis 0.255 V (OK). Double-fault ceiling at the cell (BQ25173 pass short + Q_CI short, TPS61023 regulating): V_PRE max 3.901 V < 4.35 V surge [S ELX1491], and OV2 still disables the TPS61023.
R_ISET **1.91 kΩ** (E96, 1 %) → I_CHG 140 / 157 / 175 mA [C, K_ISET 270/300/330 S SLUSDY6]. Branch draw at the maximum, V_BR 3.30 V: 0.2434 A against 0.2228 A available (DK, 1.232 W); line power 0.854 W at VBUCK max. Chosen as the lowest current whose minimum meets the cut-off target (§5b (c)): need 139 mA. The high-K corner asks for more than DK provides, so the V_BR loop is active in DK at that corner (by design). The V_BR loop (op-amp at 3.25 V driving a FET in series with R_ISET) lowers I_CHG when the throttle limits; its stability is a later gate (SPICE, bench).

| Dark state | REST W | Hold-up | Guaranteed I_CHG mA (1.232 W) | (1.30 W) |
|---|---|---|---|---|
| DK (contract, 2 % TX) | 0.3746 | no (FW-2) | 140 | 140 |
| DK (contract, 2 % TX) | 0.3746 | yes | 121 | 134 |
| DK-RX D=0% (RX duty, 5 % TX) | 0.4156 | no (FW-2) | 140 | 140 |
| DK-RX D=0% (RX duty, 5 % TX) | 0.4156 | yes | 112 | 125 |
| DK-RX D=10% (RX duty, 5 % TX) | 0.4530 | no (FW-2) | 140 | 140 |
| DK-RX D=10% (RX duty, 5 % TX) | 0.4530 | yes | 104 | 117 |
| DK-RX D=20% (RX duty, 5 % TX) | 0.4905 | no (FW-2) | 133 | 140 |
| DK-RX D=20% (RX duty, 5 % TX) | 0.4905 | yes | 96 | 110 |
| DK-RX D=30% (RX duty, 5 % TX) | 0.5279 | no (FW-2) | 125 | 138 |
| DK-RX D=30% (RX duty, 5 % TX) | 0.5279 | yes | 88 | 102 |
| DK-RX D=50% (RX duty, 5 % TX) | 0.6028 | no (FW-2) | 110 | 123 |
| DK-RX D=50% (RX duty, 5 % TX) | 0.6028 | yes | 73 | 86 |
| DK-RX D=100% (RX duty, 5 % TX) | 0.7899 | no (FW-2) | 71 | 84 |
| DK-RX D=100% (RX duty, 5 % TX) | 0.7899 | yes | 34 | 47 |

### 5b. UX-2 recharge targets (FW-2 deferral; charge at 25 °C; 1.232 W)

Session = 15 min ACT from float min (or to V_RES if sooner). V5 / V15 = OCV from which 5 / 15 min of ACT reach V_RES max at 25 °C for that cell ('≥ 5 min restored' / UX-full). CV98 = OCV ≥ 98 % of VREG min (STAT typ only, no tolerance [S SLUSDY6]); reported, not used as the UX criterion. Cut-off start = UV trip min OCV. Targets: (a) ≥ 5 min after 10 min dark; (b) UX-full ≤ 60 min from the session end; (c) cut-off → V5 ≤ 30 min.

| Life | Dark state | V5 V | V15 V | Session end OCV | (a) restored after 10 min, min | (b) session end → UX-full, min | session end → CV98, min | (c) cut-off → V5, min | pass |
|---|---|---|---|---|---|---|---|---|---|
| eol | DK | 2.902 | 3.208 | 2.855 | 8.5 | 22.8 | 25.2 | 19.3 | ✓ |
| new-max | DK | 2.795 | 2.947 | 3.108 | 31.4 | 0.0 | 19.2 | 28.4 | ✓ |
| eol | DK-RX D=0% | 2.902 | 3.208 | 2.855 | 8.3 | 24.4 | 26.9 | 19.3 | ✓ |
| new-max | DK-RX D=0% | 2.795 | 2.947 | 3.108 | 31.0 | 0.0 | 20.7 | 28.4 | ✓ |
| eol | DK-RX D=10% | 2.902 | 3.208 | 2.855 | 8.0 | 26.0 | 28.7 | 19.3 | ✓ |
| new-max | DK-RX D=10% | 2.795 | 2.947 | 3.108 | 30.7 | 0.0 | 22.2 | 28.4 | ✓ |
| eol | DK-RX D=20% | 2.902 | 3.208 | 2.855 | 7.8 | 28.0 | 31.0 | 20.3 | ✓ |
| new-max | DK-RX D=20% | 2.795 | 2.947 | 3.108 | 30.3 | 0.0 | 24.0 | 29.9 | ✓ |
| eol | DK-RX D=30% | 2.902 | 3.208 | 2.855 | 7.5 | 30.4 | 33.6 | 21.6 | ✓ |
| new-max | DK-RX D=30% | 2.795 | 2.947 | 3.108 | 30.0 | 0.0 | 26.1 | 31.8 | ✗ |
| eol | DK-RX D=40% | 2.902 | 3.208 | 2.855 | 7.2 | 33.3 | 36.8 | 23.0 | ✓ |
| new-max | DK-RX D=40% | 2.795 | 2.947 | 3.108 | 29.6 | 0.0 | 28.7 | 33.9 | ✗ |
| eol | DK-RX D=50% | 2.902 | 3.208 | 2.855 | 6.9 | 36.7 | 40.6 | 24.7 | ✓ |
| new-max | DK-RX D=50% | 2.795 | 2.947 | 3.108 | 29.3 | 0.0 | 31.8 | 36.3 | ✗ |
| eol | DK-RX D=60% | 2.902 | 3.208 | 2.855 | 6.6 | 41.0 | 45.4 | 26.6 | ✓ |
| new-max | DK-RX D=60% | 2.795 | 2.947 | 3.108 | 29.0 | 0.0 | 35.6 | 39.1 | ✗ |
| eol | DK-RX D=80% | 2.902 | 3.208 | 2.855 | 6.1 | 53.5 | 59.2 | 31.4 | ✗ |
| new-max | DK-RX D=80% | 2.795 | 2.947 | 3.108 | 28.3 | 0.0 | 46.9 | 46.2 | ✗ |
| eol | DK-RX D=100% | 2.902 | 3.208 | 2.855 | 5.6 | 77.2 | 85.6 | 38.3 | ✗ |
| new-max | DK-RX D=100% | 2.795 | 2.947 | 3.108 | 27.6 | 0.0 | 68.5 | 56.4 | ✗ |

**Bounded-RX rule:** all three targets pass at EOL and new-max for dark RX duty up to **D = 20%** (grid above), with FW-2 deferral of the BT1 recharge below V5 and the hold-up recharge assumed to run from V5 onward.

Without FW-2 (hold-up recharging throughout) at continuous dark RX, EOL: cut-off → V5 = 80.0 min (the round-2 F3 case).

At 5 °C (charging enabled at ≥ 5 °C at the can), EOL, D = 20%: cut-off → 5 min restored at 5 °C = 20.9 min.

## 6. Protection numbers (F4, F5)

- Stored energy at the float max 3.390 V, C max 1020 F: 5862 J (rated 0.967 Wh = 3481 J) [C/S]. At OV2 max 3.676 V: 6892 J.

**Fault current and fuse clearing** (fuse SF-1206F150-2: 1.5 A, cold R 76 mΩ typ ±25 %, melting I²t 0.144 A²s at 10 × In, interrupting rating 50 A at 63 VDC; 200 % clears ≤ 60 s, 100 % holds ≥ 4 h; −20…+105 °C [S Bourns SF-1206F (2025) [S]]).

| Case | V source | R loop mΩ | Prospective A | vs IR 50 A | Melt time (I²t_melt / I²) | Notes |
|---|---|---|---|---|---|---|
| Hard short after the fuse (cell side of Q_D), OV2 max, ESR min [E] | 3.676 | 97 | 37.9 | OK | 0.10 ms | worst for IR |
| Same, ESR 0.25 × initial max (stress) [E] | 3.676 | 80 | 46.2 | OK | 0.07 ms | sensitivity |
| Hard short after the fuse, float min, EOL ESR | 3.310 | 240 | 13.8 | OK | 0.76 ms | slowest clear (hot cell, aged) |
| Hard short after the fuse, 5 °C EOL ESR, UV-region cell 2.7 V | 2.700 | 452 | 6.0 | OK | 4.03 ms | cold, low cell |
| Short after Q_D (TPS63802 VIN), ESR min | 3.676 | 197 | 18.7 | OK | 0.41 ms | Q_D in the loop |
| Short ahead of the fuse (cell pad to pad) | 3.676 | 40 | 91.9 | EXCEEDS | — | **not fuse-protected: layout rule** |

- Normal maximum fuse current: ACT+H at the store cap, η 0.85, at the UV trip min: **0.294 A** (20% of rating); at 400 cd/m² (not permitted on the store by UX): 0.391 A. Charge ≤ 175 mA. TPS63802 start-up is soft-started (current-limit ramp 224 µs [S SLVSEU9D]); its input-capacitor charge through Q_D is bounded by I²t = C V² / 2R = 3.43e-04 A²s for 10 µF [C], ≪ the melting I²t.
- **Converter-limited faults do not clear the fuse.** TPS63802 limits the input current (peak 4–5.75 A boost, 3.8 A typ buck; 'behaves similar to a current source' [S SLVSEU9D 9.4.2.1]); a soft V_BR fault can hold the cell at ≤ 1.5 A for hours without opening the fuse. Bounded by the **store over-current trip** (OC, §5 of the study): a 50 mΩ sense + TLV7041 at 0.6 A nominal pulls TPS3840PL26 MR low → Q_D off, retry after the CT delay ≈ 0.35 s [E]; firmware latches STORE_ON low on the second trip. Duty-cycle energy per retry ≤ 1.5 A × 3.6 V × 50 µs ≈ 0.3 mJ [E].

**Storage (cell leakage at the 72 h spec, 70 µA, a bound [S]; board 2.0 µA behind the open switches [S/E])**

| Start | to V_OK max V | new C min (680 F) days | EOL (476 F) days |
|---|---|---|---|
| float min 3.310 V | 2.544 | 83.8 | 58.6 |
| ship at 3.0 V 3.000 V | 2.544 | 49.9 | 34.9 |
| ship at 2.9 V 2.900 V | 2.544 | 39.0 | 27.3 |
| after a UV cut-off (trip min OCV) 2.561 V | 2.544 | 1.9 | 1.3 |

The 72 h leakage figure overstates long-term self-discharge; Eaton's long-term figure is [U] (FAE question). Nominal case (trip 2.60, V_OK 2.515): 9.3 days after a cut-off at the bound.

## 7. VA deltas against contract rev 9 (F5)

- Added V_BR capacitance 54 µF [E]: +0.189 mC; at I_OS min 303 mA +0.63 ms on the U90 enable. V_PRE capacitance is **not** charged at the U90 enable: the TPS61023 is held in shutdown (true disconnect [S SLVSF14B]) until CHG_ALLOW.
- At I_OS nom 345 mA: +0.55 ms.
- At I_OS max 392 mA: +0.48 ms.
- New always-on 3V3 load (REST side, outside U90): 2 × TLV7042 + TLV7041 + REF35 IQ max + the NTC divider at 5 °C = **0.35 mW** [C]; it is present in the first second (0.106 mA at 3V3) and in every dark state.
- First second: SHED at reset holds U90 off; the store chain behind U90 draws nothing from the line → only the 3V3 term above.
- H-VA-FAULT: the branch is billed at I_OS max (392 mA) and the store is not credited; every new part on V_BR is behind U90. Charger at max with the V_BR loop failed: 0.268 A at V_BR 3.0 V ≤ I_OS max. A TPS61023 or TPS63802 input short is a V_BR short (I_OS). TPS63802 reverse (MODE fault) draws from V_BR inside the I_OS billing, and OV2 disables it; Q90/Q90B block VBUCK. → no change to the modelled fault VA beyond the 3V3 term.

## 8. Exact-MPN availability, executable quantities (F7)

From store_prices.json (fetched 2026-12-14T20:11:28+00:00 UTC; findchips + octopart; listings, not quotes). 'Stock now' = sum of exact-MPN stock at authorised distributors, one figure per distributor (largest; Onlinecomponents.com counted as Master Electronics; Verical is Arrow's marketplace and may overlap Arrow). 'Executable @ q' = lowest unit price at a distributor whose stock ≥ q and MOQ ≤ q.

| MPN | Stock now (authorised) | Distributors with stock | Factory MOQ / lead time | Executable @1 | @10 | @100 |
|---|---|---|---|---|---|---|
| HS1625-3R8227-R | 41 | Newark 2, TME 6, Mouser 33 | MOQ 1296, 27 Weeks, 5 Days; MOQ 1296 | $12.46 (Newark) | $11.32 (Mouser) | **no** |
| HS1225-3R8127-R | 24 | Newark 19, Master 5 | MOQ 1200; MOQ 100 | $21.81 (Newark) | $15.81 (Newark) | **no** |
| HSL1625-3R8227-R | 450 | Future 150, Verical 150, Master 150 | — | **no** | $10.00 (Master) | $6.99 (Future) |
| HSL1225-3R8127-R | 0 | — | MOQ 1200, 27 Weeks, 5 Days; MOQ 1200 | **no** | **no** | **no** |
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
| TPS3840PL26DBVR | 1654 | Mouser 1654 | — | $0.84 (Mouser) | $0.71 (Mouser) | $0.70 (Mouser) |
| TPS3840DL26DBVR | 5128 | Mouser 2241, DigiKey 2887 | — | $0.82 (DigiKey) | $0.58 (DigiKey) | $0.46 (DigiKey) |
| TPS3840PH26DBVR | 5128 | Mouser 2241, DigiKey 2887 | — | $0.82 (DigiKey) | $0.58 (DigiKey) | $0.46 (DigiKey) |
| TPS3840PL34DBVR | 1387 | Mouser 1387 | — | $0.84 (Mouser) | $0.71 (Mouser) | $0.70 (Mouser) |
| TPS3840PL33DBVR | 2279 | Mouser 1008, DigiKey 1271 | — | $0.93 (DigiKey) | $0.67 (DigiKey) | $0.53 (DigiKey) |
| TLV7042DDFR | 18142 | Mouser 12081, DigiKey 6061 | MOQ 3000 | $1.86 (DigiKey) | $1.36 (DigiKey) | $1.11 (DigiKey) |
| TLV7041DBVR | 9740 | Arrow 2360, Verical 2360, Mouser 130, DigiKey 4890 | — | $0.67 (Arrow) | $0.41 (Verical) | $0.36 (Verical) |
| REF35250QDBVR | 0 | — | — | **no** | **no** | **no** |
| REF3325AIDBZR | 9022 | TME 228, Maritex 8702, Mouser 92 | — | $0.97 (Maritex) | $0.73 (Maritex) | $0.53 (Maritex) |
| DMG2305UX-7 | 150247 | Newark 24247, Future 72000, Arrow 27000, Verical 27000 | MOQ 3000, 40 Weeks, 0 Days; MOQ 3000 | $0.08 (Arrow) | $0.08 (Arrow) | $0.08 (Arrow) |
| TPS22918DBVR | 17994 | Verical 1727, Arrow 1727, Mouser 14540 | — | $0.50 (Arrow) | $0.35 (Arrow) | $0.24 (Verical) |
| PMV27UPEAR | 0 | — | MOQ 6000, 53 Weeks, 1 Days; MOQ 100 | **no** | **no** | **no** |
| TPS22917DBVR | 2134 | TME 2134 | — | $0.43 (TME) | $0.32 (TME) | $0.27 (TME) |
| SF-1206F150-2 | 21906 | Avnet 5000, Newark 5000, Mouser 11906 | — | $0.57 (Newark) | $0.54 (Avnet) | $0.34 (Newark) |
| NXFT15XH103FA2B050 | 0 | — | — | **no** | **no** | **no** |
| B57861S0103F040 | 253741 | Avnet 541, Arrow 119336, Verical 103831, TME 4088, Newark 25945 | — | $1.40 (TME) | $0.92 (TME) | $0.76 (TME) |
| VEL10303R8107G | 0 | — | — | **no** | **no** | **no** |

