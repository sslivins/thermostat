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

## 2. Thresholds, both edges (F1, F4)

Comparators: TLV7042, VIO ±8 mV, VHYS 3–25 mV, hysteresis symmetric about VTH + VOS (edges at ± VHYS/2) [S SLVSE13J 5.9, 6.4.2]; REF35250 ±0.114% (initial + 12 ppm/°C over ±50 K + 1000 h drift) [S SNAS809C]; divider ratio ±0.10% (0.05 % pair) [E]. Supervisors TPS3840: VIT− ±1.5 %, VHYS 75–125 mV (1.6–3.0 V), 175–225 mV (3.1–4.9 V) [S SNVSB03E 6.5].

| Threshold | Function | Nominal V | Falling edge V (min–max) | Rising edge V (min–max) | Requirement | Result |
|---|---|---|---|---|---|---|
| Float | BQ25173 VREG | 3.350 | — | 3.310–3.390 | < OV1 rise min, < OV2 trip min | OK |
| V_OK | charge permitted above (TLV7042 ch A) | 2.527 | 2.501–2.539 | 2.515–2.553 | both edges in [2.500, UV trip min 2.561) | OK (+1 / +8 mV) |
| PL25 backstop (rejected) | cell-powered TPS3840PL25 in the Q_CI gate stack | 2.500 | 2.462–2.537 | 2.538–2.662 | release max < UV trip min (recharge after a cut-off) | FAIL: blocks recharge after a cut-off; use PL24 |
| PL24 backstop (alternative) | same | 2.400 | 2.364–2.436 | 2.439–2.561 | release max < UV trip min | OK (+0 mV); trips ≤ 2.436 V, i.e. below the 2.5 V rating by ≤ 136 mV, only after V_OK and firmware have both failed |
| UV1 / UV2 | discharge cut-off, two independent TPS3840PL26 | 2.600 | 2.561–2.639 | 2.636–2.764 | trip min ≥ 2.500 (rating) | OK (+61 mV) |
| OV1 | charge stop (TLV7042 ch B) | 3.500 | 3.464–3.517 | 3.483–3.536 | rise min > float max; fall min > float max (no latch-up below float) | OK (+93 mV rise; fall min > float max) |
| OV2 | independent: cell-powered TPS3840PL34, disables TPS61023 | 3.400 | release 3.349–3.451 | fires 3.524–3.676 | fire min > float max; fire max < 3.8 V rated | OK (+134 / 124 mV) |

- V_RES (firmware ADC ±0.65%, budget in the ADC_TOL comment): end of the counted session; the reserve to the UV trip max **plus the filtered TX-burst dip** must carry ≥ 60 s at 40 cd/m² and ≥ 0.779 J at EOL at cells 27, 17, 7 °C. **HSH1840: 2.68 V**.
- UV sense filter (F4): 1 kΩ + 47 µF on each UV sense, τ ≥ 109.3 ms (C −50 % for tolerance and DC bias) [E]. A 10 ms TX burst reaches the comparator at 8.7% of its dip. Burst dip at the cell, EOL, 5 °C (largest ESR), at the trip: 152.8 mV raw → **13.4 mV** at the comparator; this is added to the reserve stop. Droop during the 47 µF settling is the cell's 0.07 mV/s at 40 cd/m² [C], negligible. A real cut-off therefore happens at a filtered terminal voltage 2.561–2.639 V; the filter delays it by ≤ 5 τ_max = 285 ms [C, C +20 %].
- **NTC charge window (F4):** B57861S0103F040 (10 k ±1 %, B ±1 %) [S], 10 k ±1 % pull-up from 3V3, ratiometric threshold string ±0.1 %, TLV7042 VIO and VHYS referred at 3V3 min 3.2 V. Required at the NTC: both edges ≥ can 5 °C + attachment offset 1 K + lag 2 K = **8 °C** (cold); ≤ 55 − 3 = **52 °C** (hot). Chosen nominal cold **9.3 °C** → edges 8.09–10.49 °C (T rising 8.50–10.49, T falling 8.09–10.09); hot **50.2 °C** → edges 48.53–51.94 °C [C]. Charging is enabled only between them (AND with V_OK, ¬OV1, ¬OV2, PL24, SUP_OK, ¬DISCH, BRANCH_ON′, ¬WIN). Open NTC → ratio 1 → reads below −50 °C → blocks; shorted NTC → ratio 0 → reads above 150 °C → blocks; pull-up open → ratio 0 → blocks; NTC detached in air → reads room air (lag only); retention by the CL1 saddle (mechanical M-3) and the bench ΔT gate. **Consequence:** no charging while the NTC reads below 10.5 °C (worst unit).
- Worst-case 3V3 draw of the NTC divider at 70 °C: 0.93 mW [C].

## 3. Runtime envelope at EOL (F1)

EOL = C min × 0.7, ESR max × 2 [S]; cold factors from §2 of the study (proxy). Room 0–25 °C (Stefan); cell = room + self-heating rise, credited at RISE_MIN 2 K (nominal 4 K, max 12 K [E, mechanical-concept §7]); the last column gives no credit (cell = room). Minutes from float min to V_RES max, loaded, ACT at 1.232 W, η 0.85, 300 cd/m² unless stated.

| Store, float | Room °C | Cell °C | C F | ESR Ω | min | margin vs 15 min s | reserve s (40 cd/m²) | 400 cd/m² min | ACT+H min | η 0.80 min | η 0.90 min | 1.30 W min | breakeven η for 15 min | min, no rise credit |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| HSH1840 @3.35 V (candidate) | 25 | 27 | 476 | 0.140 | **18.4** ✓ | +206 | 442 | 13.2 | 17.5 | 17.2 | 19.6 | 20.5 | 0.706 | 18.4 ✓ |
| HSH1840 @3.35 V (candidate) | 15 | 17 | 438 | 0.202 | **16.4** ✓ | +85 | 406 | 11.6 | 15.6 | 15.3 | 17.5 | 18.3 | 0.786 | 15.9 ✓ |
| HSH1840 @3.35 V (candidate) | 5 | 7 | 390 | 0.321 | **13.7** ✓ | -78 | 362 | 9.4 | 13.0 | 12.7 | 14.7 | 15.4 | 0.916 | 13.1 ✓ |
| HSH1840 @3.35 V (candidate) | 0 | 2 | 367 | 0.404 | **12.3** | -164 | 340 | 8.2 | 11.6 | 11.3 | 13.2 | 13.8 | 0.999 | 11.7 |
| HSH1840 @3.30 V (round 2) | 25 | 27 | 476 | 0.140 | **16.7** ✓ | +102 | 442 | 11.9 | 15.9 | 15.6 | 17.8 | 18.5 | 0.772 | 16.7 ✓ |
| HSH1840 @3.30 V (round 2) | 15 | 17 | 438 | 0.202 | **14.8** ✗ | -11 | 406 | 10.4 | 14.1 | 13.8 | 15.8 | 16.5 | 0.859 | 14.3 ✗ |
| HSH1840 @3.30 V (round 2) | 5 | 7 | 390 | 0.321 | **12.3** ✓ | -162 | 362 | 8.4 | 11.6 | 11.4 | 13.2 | 13.8 | 1.000 | 11.8 ✓ |
| HSH1840 @3.30 V (round 2) | 0 | 2 | 367 | 0.404 | **11.0** | -243 | 340 | 7.3 | 10.3 | 10.1 | 11.8 | 12.4 | 1.000 | 10.4 |
| HSH1840 @3.40 V | 25 | 27 | 476 | 0.140 | **20.2** ✓ | +312 | 442 | 14.5 | 19.2 | 18.9 | 21.5 | 22.4 | 0.651 | 20.2 ✓ |
| HSH1840 @3.40 V | 15 | 17 | 438 | 0.202 | **18.0** ✓ | +182 | 406 | 12.8 | 17.1 | 16.8 | 19.2 | 20.1 | 0.724 | 17.5 ✓ |
| HSH1840 @3.40 V | 5 | 7 | 390 | 0.321 | **15.1** ✓ | +8 | 362 | 10.4 | 14.3 | 14.1 | 16.2 | 16.9 | 0.844 | 14.5 ✓ |
| HSH1840 @3.40 V | 0 | 2 | 367 | 0.404 | **13.6** | -84 | 340 | 9.2 | 12.8 | 12.6 | 14.6 | 15.3 | 0.920 | 13.0 |
| HSH1840 + HS1225 @3.35 V | 25 | 27 | 543 | 0.104 | **21.8** ✓ | +406 | 291 | 15.7 | 20.7 | 20.4 | 23.1 | 24.1 | 0.606 | 21.8 ✓ |
| HSH1840 + HS1225 @3.35 V | 15 | 17 | 500 | 0.150 | **19.6** ✓ | +273 | 268 | 13.9 | 18.6 | 18.3 | 20.8 | 21.7 | 0.671 | 19.0 ✓ |
| HSH1840 + HS1225 @3.35 V | 5 | 7 | 445 | 0.238 | **16.6** ✓ | +98 | 239 | 11.6 | 15.8 | 15.5 | 17.8 | 18.6 | 0.778 | 16.0 ✓ |
| HSH1840 + HS1225 @3.35 V | 0 | 2 | 418 | 0.299 | **15.1** | +6 | 224 | 10.4 | 14.3 | 14.0 | 16.2 | 16.9 | 0.845 | 14.5 |
| HSH1840 + HS1225 @3.30 V | 25 | 27 | 543 | 0.104 | **19.8** ✓ | +286 | 291 | 14.2 | 18.8 | 18.5 | 21.0 | 21.9 | 0.661 | 19.8 ✓ |
| HSH1840 + HS1225 @3.30 V | 15 | 17 | 500 | 0.150 | **17.7** ✓ | +164 | 268 | 12.6 | 16.9 | 16.6 | 18.9 | 19.7 | 0.733 | 17.2 ✓ |
| HSH1840 + HS1225 @3.30 V | 5 | 7 | 445 | 0.238 | **15.0** ✓ | +2 | 239 | 10.5 | 14.2 | 14.0 | 16.1 | 16.8 | 0.849 | 14.5 ✓ |
| HSH1840 + HS1225 @3.30 V | 0 | 2 | 418 | 0.299 | **13.6** | -84 | 224 | 9.3 | 12.9 | 12.6 | 14.6 | 15.2 | 0.922 | 13.0 |

Must: ≥ 15 min at a 15–25 °C room (✓/✗ on the ACT column). Should: ≥ 10 min at a 5 °C room. 0 °C room is information (nothing below freezing). The reserve column must be ≥ 60 s. Above 25 °C the cell model is flat (no warm credit), so the 25 °C row also covers the warm cell.

**Candidate at the Must corner (15 °C room, cell 17 °C, EOL):** ACT 16.4 min (+85 s), ACT+H bound 15.6 min (+35 s), 400 cd/m² 11.6 min; with no rise credit 15.9 min (+53 s).

**Self-heating checks (replace the old 35/45 °C cases):** cell max = room 25 + 12 K = **37 °C**. NTC hot edge min 48.53 °C → +11.5 K (charging is never hot-inhibited in service); Eaton T max 70 °C → +33 K; bench TH2 limit cell ≤ 60 °C → +23 K. Cell I²R during a session at the 15 °C EOL corner: 17 mW max (negligible next to the board).

## 4. Life (F2: sensitivity only; hold H-STORE-LIFE)

Eaton supports 1000 h at 3.8 V and 70 °C to ΔC ≤ 30 %, ESR ≤ 200 % [S]. Below is an extrapolation, not an assurance: ×2 per 10 °C, ×2 per k volts below 3.8 V at the float maximum.

Cell temperatures: 19 °C (15 °C room + nominal rise), **29 °C (25 °C room + nominal 4 K: the life case)**, 37 °C (25 °C room + max 12 K held all year: bound).

| Float | k | 19 °C | 29 °C | 37 °C |
|---|---|---|---|---|
| 3.30 V | central 0.212 V/doubling | 17.6 | 8.8 | 5.1 |
| 3.30 V | weak 0.33 V/doubling [E] | 10.3 | 5.1 | 3.0 |
| 3.30 V | no voltage benefit (floor) | 3.9 | 2.0 | 1.1 |
| 3.35 V | central 0.212 V/doubling | 14.9 | 7.5 | 4.3 |
| 3.35 V | weak 0.33 V/doubling [E] | 9.3 | 4.6 | 2.7 |
| 3.35 V | no voltage benefit (floor) | 3.9 | 2.0 | 1.1 |
| 3.40 V | central 0.212 V/doubling | 12.7 | 6.3 | 3.6 |
| 3.40 V | weak 0.33 V/doubling [E] | 8.3 | 4.2 | 2.4 |
| 3.40 V | no voltage benefit (floor) | 3.9 | 2.0 | 1.1 |

## 5. Charger and recharge (F3)

V_BR → TPS61023 (V_PRE 3.76 V: 3.659–3.901 V) → BQ25173 → Q_CI → fuse → cell. Headroom at the float: V_PRE min − float max = 0.268 V ≥ VSLEEPZ max + hysteresis 0.255 V (OK). Double-fault ceiling at the cell (BQ25173 pass short + Q_CI short, TPS61023 regulating): V_PRE max 3.901 V < 4.35 V surge [S ELX1491], and OV2 still disables the TPS61023.
R_ISET **1.91 kΩ** (E96, 1 %) → I_CHG 140 / 157 / 175 mA [C, K_ISET 270/300/330 S SLUSDY6]. Branch draw at the maximum, V_BR 3.30 V: 0.2434 A against 0.2228 A available (DK, 1.232 W); line power 0.854 W at VBUCK max. Chosen as the lowest current whose minimum meets the cut-off target (§5b (c)): need 140 mA. The high-K corner asks for more than DK provides, so the V_BR loop is active in DK at that corner (by design). The V_BR loop (op-amp at 3.25 V driving a FET in series with R_ISET) lowers I_CHG when the throttle limits; its stability is a later gate (SPICE, bench).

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

### 5b. Recharge sequences (F3: firmware declarations, RX cap until V15, BT1 priority)

Rules scored (all hardware-gated by CHG_ALLOW = V_OK ∧ ¬OV1 ∧ NTC window ∧ SUP_OK ∧ ¬DISCH ∧ BRANCH_ON′ ∧ ¬WIN, plus the cell-powered PL24 and OV2): no charging while the screen is on (DISCH = TPS63802 EN); dark RX duty ≤ D until firmware **declares V15** (round 4; round 3 lifted it at V5); BT1 has priority while NOT_READY (contract: OCV < 2.420 V; the full recharge from empty at ICHG min is 15.1 min) and only its top-off is deferred until firmware declares V5. Firmware OCV estimate while charging = V_meas/(1 + ADC tol) − I × ESR_EOL,max(T); scored with the ADC reading low by its tolerance and the true ESR at 0.5 × initial max, so the estimate is never above the true OCV and is slowest to declare. V5_fw / V15_fw = max over EOL and new-max of the true OCV giving 5 / 15 min of ACT to V_RES max at that can temperature (firmware reads the NTC). Times are to the firmware declaration (what UX shows).

| T °C | first charge (no C estimate): V5_fw / V15_fw | EOL cell, C est −10 %: V5_fw / V15_fw | new-max cell, C est −10 %: V5_fw / V15_fw |
|---|---|---|---|
| 25 | 2.904 / 3.211 | 2.922 / 3.259 | 2.824 / 2.993 |
| 17.0 | 2.935 / 3.266 | 2.954 / 3.318 | 2.849 / 3.031 |
| 8 | 2.983 / 3.344 | 3.004 / 3.401 | 2.888 / 3.088 |

V15_fw above the float minimum (3.310 V) cannot be declared from voltage; firmware then declares UX-full at the CV taper (store charge current < 10 mA on the INA186 while the charger is in CV). The Must runtime (§3) is from float min, so 'full' = 'charged to float'.


| T °C | Life | D (dark RX until V15) | Session-end OCV | (a) session end → V5 declared, min (≤ 10) | (b) session end → V15 declared, min (≤ 60) | (c) FW cut-off (session end + 60 s at 40 cd/m²) → V5 declared, min (≤ 30) | hardware UV trip min → V5, min (info) | S3 cut-off → 10 min dark → 3 min wake → V5, min from cut-off (screen-on s in the wake) | S4 outage: BT1 empty + cut-off → V5, min | old FW-4 (cap ends at V5): (b) min | pass a/b/c |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 25 | eol | 0% | 2.853 | 7.0 | 32.3 | 7.1 (from 2.850) | 23.5 | 26.6 (2) | 26.5 | 84.5 | ✓ |
| 25 | new-max | 0% | 3.107 | 0.0 | 0.0 | 0.0 (from 3.105) | 38.3 | 41.3 (0) | 41.3 | 0.0 | ✓ |
| 17.0 | eol | 0% | 2.806 | 10.9 | 33.8 | 11.1 (from 2.803) | 23.7 | 26.7 (0) | 26.7 | 75.2 | (info) ✗ |
| 17.0 | new-max | 0% | 3.088 | 0.0 | 0.0 | 0.0 (from 3.086) | 38.8 | 41.8 (0) | 41.8 | 0.0 | (info) ✓ |
| 25 | eol | 10% | 2.853 | 7.0 | 34.0 | 7.1 (from 2.850) | 23.5 | 26.6 (2) | 27.4 | 84.5 | ✓ |
| 25 | new-max | 10% | 3.107 | 0.0 | 0.0 | 0.0 (from 3.105) | 38.3 | 41.3 (0) | 42.2 | 0.0 | ✓ |
| 17.0 | eol | 10% | 2.806 | 10.9 | 35.0 | 11.1 (from 2.803) | 23.7 | 26.7 (0) | 27.6 | 75.2 | (info) ✗ |
| 17.0 | new-max | 10% | 3.088 | 0.0 | 0.0 | 0.0 (from 3.086) | 38.8 | 41.8 (0) | 42.7 | 0.0 | (info) ✓ |
| 25 | eol | 20% | 2.853 | 7.3 | 36.2 | 7.4 (from 2.850) | 24.6 | 27.6 (0) | 28.8 | 85.0 | ✓ |
| 25 | new-max | 20% | 3.107 | 0.0 | 0.0 | 0.0 (from 3.105) | 40.2 | 43.2 (0) | 44.4 | 0.0 | ✓ |
| 17.0 | eol | 20% | 2.806 | 11.4 | 37.1 | 11.6 (from 2.803) | 24.8 | 27.8 (0) | 29.0 | 75.9 | (info) ✗ |
| 17.0 | new-max | 20% | 3.088 | 0.0 | 0.0 | 0.0 (from 3.086) | 40.7 | 43.7 (0) | 44.9 | 0.0 | (info) ✓ |
| 25 | eol | 30% | 2.853 | 7.7 | 38.9 | 7.8 (from 2.850) | 26.1 | 29.1 (0) | 30.6 | 85.6 | ✓ |
| 25 | new-max | 30% | 3.107 | 0.0 | 0.0 | 0.0 (from 3.105) | 42.6 | 45.6 (0) | 47.0 | 0.0 | ✓ |
| 17.0 | eol | 30% | 2.806 | 12.1 | 39.6 | 12.2 (from 2.803) | 26.3 | 29.3 (0) | 30.8 | 76.8 | (info) ✗ |
| 17.0 | new-max | 30% | 3.088 | 0.0 | 0.0 | 0.0 (from 3.086) | 43.0 | 46.0 (0) | 47.5 | 0.0 | (info) ✓ |
| 25 | eol | 50% | 2.853 | 8.6 | 46.1 | 8.8 (from 2.850) | 29.7 | 32.7 (0) | 34.8 | 87.0 | ✓ |
| 25 | new-max | 50% | 3.107 | 0.0 | 0.0 | 0.0 (from 3.105) | 48.4 | 51.4 (0) | 53.5 | 0.0 | ✓ |
| 17.0 | eol | 50% | 2.806 | 13.6 | 46.1 | 13.8 (from 2.803) | 29.9 | 32.9 (0) | 35.0 | 78.9 | (info) ✗ |
| 17.0 | new-max | 50% | 3.088 | 0.0 | 0.0 | 0.0 (from 3.086) | 48.9 | 51.9 (0) | 53.9 | 0.0 | (info) ✓ |

**Bounded-RX rule:** (a), (b) and (c) pass at the UX-2 scoring condition (25 °C), EOL and new-max, for dark RX duty up to **D = 50%** held until firmware declares V15.

(c) is scored from the **firmware** cut-off: the counted session ends at V_RES, the degraded 40 cd/m² reserve runs 60 s and firmware then turns the screen off, so the cell is near V_RES, not at the hardware UV. A hardware UV trip is a fault path (firmware failed to end the session or the reserve was mis-estimated); its recharge is shown for information and is limited by refilling the large C through the reserve band at ≈ 0.14 A (physical: ΔV × C / I). 15 °C rows are information: (a) is line-limited there (open question to UX whether the 10 min target applies below 25 °C).

S3 counts the time from the cut-off including the 10 min dark and the 3 min wake; S4 (after an outage) is not a UX-2 target, it shows the cost of BT1 priority. BT1 reaches READY in ≤ 15.1 min regardless of the store, and its top-off is deferred only while BT1 is READY; if BT1 falls to NOT_READY (2.338 V) priority returns, so the essential hold-up is never traded for store charge.

**S5, cold policy (D = 50%):**

Window A (chosen): cold nominal 9.3 °C, edges ≤ 10.49 °C (can ≥ 5 °C). Window B (option, can ≥ 0 °C): cold nominal 4.3 °C, edges 3.01–5.57 °C. Both are hardwired; B needs Eaton E-3.

| Room °C | Rise K | Can °C | A: charging | A: cut-off → V5, min | A: session end → V15, min | B: charging | B: cut-off → V5, min | B: session end → V15, min |
|---|---|---|---|---|---|---|---|---|
| 0 | 2 | 2 | blocked | ∞ | ∞ | blocked | ∞ | ∞ |
| 0 | 4 | 4 | blocked | ∞ | ∞ | blocked | ∞ | ∞ |
| 5 | 2 | 7 | blocked | ∞ | ∞ | enabled | 30.6 | 41.1 |
| 5 | 4 | 9 | blocked | ∞ | ∞ | enabled | 30.4 | 42.8 |
| 10 | 2 | 12 | enabled | 30.2 | 45.2 | enabled | 30.2 | 45.2 |
| 15 | 2 | 17 | enabled | 29.9 | 46.1 | enabled | 29.9 | 46.1 |

**Steady 5 °C room:** with window A the worst unit never charges (can 7–9 °C < 10.5 °C), so the 10 min Should holds only for charge stored while the cell was warmer (self-discharge is slow, §6). With window B it charges. Lead ruling needed (L-B).

**Re-arm needs real charge (F4):** firmware sets STORE_ARM only at a declared V5 (≥ 2.824 V OCV at any T) with RESET_UV high. The highest rebound after a cut-off is bounded by the UV release max 2.764 V (UV stays tripped below it) and, physically, by the pre-trip OCV ≤ trip max + I × ESR; V5_fw exceeds the release max by +60 mV, so a rebound alone never re-arms the store.

## 6. Protection numbers (F4, F5)

- Stored energy at the float max 3.390 V, C max 1020 F: 5862 J (rated 0.967 Wh = 3481 J) [C/S]. At OV2 max 3.676 V: 6892 J. Usable above the UV trip min: 2517 J.
- Discharge path R (round 4): fuse 95 + R_SENSE 10 + Q_DA+Q_DB 44 + LM66100 RON(V) 139–174 + traces 10 = **298–333 mΩ** (round 3: 255 mΩ without reverse blocking). Charge path: fuse + 2 × Q_CI + traces = 149 mΩ.

**Fuse** (Schurter UMT 250 T 3.15 A, 3403.0171.11; melting I²t 11.6 A²s at 10 In; breaking capacity UL 200 A @ 63 VAC/DC, IEC 100 A @ 125 VDC; pre-arcing 1.25 In ≥ 60 min, 2 In ≤ 120 s, 10 In 10–100 ms; voltage drop at In typ 95 / max 300 mV [S Schurter typ_UMT_250 (UL 200 A @ 63 VAC/DC; IEC 100 A @ 125 VDC; I2t at 10 In)]). Fault loops use the fuse cold minimum 15 mΩ [E, S-1 to Schurter].

| Case | V source | R loop mΩ | Prospective A | vs breaking 200 A | Pre-arc bound (table) | Adiabatic melt I²t/I² | Who clears |
|---|---|---|---|---|---|---|---|
| No-ESR bound: short after the fuse, OV2 max, ESR 0 | 3.676 | 20 | 183.8 | OK (+9 %) | ≤ 100 ms | 0 ms | fuse (backstop) |
| Short after the fuse, OV2 max, ESR min (0.5 × DC max) [E] | 3.676 | 55 | 66.8 | OK (+199 %) | ≤ 100 ms | 3 ms | fuse |
| Eaton short-circuit current (safety information) [S] | — | — | 54.3 | OK | — | — | — |
| Short after the fuse, float min, EOL ESR, fuse hot | 3.310 | 240 | 13.8 | OK (+1350 %) | ≤ 120 s | 61 ms | fuse |
| Short after the fuse, 5 °C EOL, cell 2.7 V | 2.700 | 452 | 6.0 | OK (+3246 %) | **none guaranteed** | 325 ms | fuse |
| Short at the TPS63802 input, Q_D good | 3.676 | 150 | 24.6 | OK (+713 %) | ≤ 120 s | 19 ms | OC fast trip ≤ 25 µs [E] |
| Same with Q_DB shorted (double fault; current through the Q_DA body diode, 0.7 V [E]) | 2.976 | 128 | 23.3 | OK (+757 %) | ≤ 120 s | 21 ms | fuse (the OC trip cannot open a shorted Q_DB; EN off does not stop a VIN short) |
| Short ahead of the fuse (cell pad to pad, protected zone) | 3.676 | 40 | 91.9 | OK (+118 %) | — | — | **none: construction rules C-1…C-5** |

Total clearing = pre-arcing + arcing. The circuit is ≤ 3.68 V, below the minimum arc voltage of a silver/copper element (≈ 10–15 V class) [E], so no sustained arc forms and clearing ≈ pre-arcing; Schurter states no arcing time at this voltage [U, S-1]. Bench row B-F1 measures it. The adiabatic column is indicative only (I²t is given at 10 In).

**Electronic over-current trip** (INA186A3, gain 100, on 10 mΩ 1 %; TLV7042 vs REF35 taps; gain error ±1% and VOS ±50 µV max [S SBOS318B 6.5]):

| Channel | Nominal A | Trip window A | Worst normal A | Margin | Action |
|---|---|---|---|---|---|
| Fast (unfiltered) | 2.0 | 1.944–2.072 | 1.025 (ACT+H at the UV trip min, η 0.85, burst, +20 % ripple, +0.1 A Q_D soft-start inrush [E]) | +90% | clears the latch: Q_D off and TPS63802 EN off ≤ 25 µs [E] |
| Slow (RC 50 ms ±20 %) | 0.5 | 0.476–0.539 | 0.409 (base 0.305 + burst 0.465 A filtered at τ min); η 0.80: 0.435 | +17% | clears the latch |
| Reverse (unfiltered, TLV7041) | -0.1 | -0.129–-0.086 | 0 (normal flow is forward only; LM66100 IRCB 0.5–1 A is the independent bound above this) | trips at ≤ 86 mA reverse | clears the latch: Q_DA/Q_DB off (blocks both directions) |

INA186A3 output = 0.30 V + 1.0 V/A: fast trip at ≈ 2.30 V, below VS − 40 mV at 3V3 min [S SBOS318B swing]; reverse at ≈ 0.20 V. (Round-4 draft had 33 mΩ × 100, which saturates at ≈ 1 A; corrected.)

- Hard short downstream, Q_D good: ≤ 25 A for ≤ 25 µs → 2.3 mJ, I²t 0.015 A²s ≪ the fuse's 11.6 A²s (no nuisance blow). DMP1022 IDM 90 A (10 µs) [S]; LM66100 has no published pulse rating [U, TI-1]: if it fails open the store is lost (safe); if it fails short, reverse blocking is lost but Q_D, the latch and the TPS63802 EN gate remain (FMEA).
- Sustained sub-trip fault (below the slow window, ≤ 0.539 A, ≤ 1.83 W): bounded **without firmware** to one store discharge (≤ 2517 J) by UV1/UV2 → latch cleared; no automatic retry (the latch is set only by firmware at a declared V5). Firmware may re-arm once after an OC trip; a second trip disables the store until service (FW-OC1).
- UV2 independence (FMEA 15, Q_D shorted): UV2 drives TPS63802 EN low directly (cell-powered gate) and clears the latch. If the latch has also failed, UV2 hiccups with a CT release delay ≈ 0.35 s [E]; it stops for good once the OCV is below its release, so the cell ends at 2.561–2.764 V OCV, ≥ 2.5 V.
- Normal maximum fuse current 0.770 A (24% of In; 1.25 In holds ≥ 60 min) [C].

**Storage** (cell leakage bound 70 µA at 72 h [S]; board 4.6 µA: 4 × TPS3840 + LM66100 IQ + cell-powered gate + FET off [S/E]; the V_OK/OV1 dividers are switched off without 3V3):

| Start | to V_OK max V (charge blocked) | new C min days | EOL days | to 2.5 V rating, new C min days |
|---|---|---|---|---|
| float min 3.310 V | 2.553 | 79.8 | 55.9 | 85.4 |
| ship at 3.0 V 3.000 V | 2.553 | 47.1 | 33.0 | 52.8 |
| ship at 2.9 V 2.900 V | 2.553 | 36.6 | 25.6 | 42.2 |
| after a UV cut-off (trip min OCV) 2.561 V | 2.553 | 0.8 | 0.6 | 6.4 |

## 7. Rev 10 VA inputs against the rev 9 baseline @ 0253714 (F5 handoff; owner: H-VA-FAULT agent)

Baseline: RILIM 64.9 k → I_OS 360/406/459 mA; first second 16.94 VA (limit 17); persistent fault 5.085 VA (limit 5.1); state D 3.20803 VA [S va_rev9.out.md]. These are inputs, not a pass/fail call.

| # | Input | Value | Basis |
|---|---|---|---|
| V1 | Raw V_BR capacitance added (before subtracting the removed U94/TPS61021A capacitance) | +54 µF nominal | TPS63802 COUT ~44 µF + TPS61023 CIN 10 µF [E]; owner nets out U94 |
| V2-min | U90 enable: extra charge time at I_OS min 360 mA, V_BR to VBUCK max | +0.53 ms | [C] |
| V2-nom | U90 enable: extra charge time at I_OS nom 406 mA, V_BR to VBUCK max | +0.47 ms | [C] |
| V2-max | U90 enable: extra charge time at I_OS max 459 mA, V_BR to VBUCK max | +0.41 ms | [C] |
| V3 | Charger branch draw, loop active, V_BR 3.30 V, I_CHG max | 0.2434 A | [C] |
| V4 | Charger branch draw, V_BR loop failed, V_BR 3.0 V | 0.2677 A (≤ I_OS max 0.459) | [C] |
| V5 | Delta vs the S5 baseline charger (BQ25173 direct on V_BR, 135–165 mA) | +103 mA max | [C] |
| V6 | Charger sequencing | TPS61023 EN = CHG_ALLOW, which includes ¬WIN and BRANCH_ON′: charging never overlaps WIN (796/947/1006 ms) or the U90 inrush; V_PRE output capacitor charge ≈ 83 µC at each enable (22 µF × 3.76 V) [E] | design |
| V7 | New always-on 3V3 load (REST side, outside U90; present in the first second and every dark state) | **1.37 mW** (0.415 mA) | 3 x TLV7042 + 1 x TLV7041 (V_OK/OV1, OC fast/slow, NTC cold/hot, reverse), 7 ch x 0.9 uA max 0.021 mW [S SLVSE13J]; REF35250 IQ max 0.004 mW [S SNAS809C]; INA186A3 IQ max -40..125 C 90 uA 0.297 mW [S SBOS318B 6.5]; SN74LVC1G74 latch + 1G11 gate, ICC bound 10 uA each 0.066 mW [S/E: LVC ICC max 10 uA]; NTC divider, worst at 70 C (10 k + NTC) 0.928 mW [C]; NTC threshold string 200 k 0.054 mW [E design] |
| V8 | Cell-side draw (not line) | 4.6 µA always; + 6.7 µA dividers while 3V3 is up | [S/E] |
| V9 | Store reserve threshold | V_RES 1.06 V (S5 EDLC) → **2.68 V** (cell); STORE_OK/BUF_LOW → UV1 TPS3840PL26 2.561–2.639 V; DU1 keyed to the latch Q (STORE_ON) | [C] |
| V10 | U94 TPS61021A → TPS63802 (buck-boost, VIN 1.3–5.5 V) behind LM66100 | input range change for §7 | [S SLVSEU9D] |
| V11 | Store debit per enable (rev 9 §7: ≤ 20 mW × WIN max ≈ 20 mJ) | unchanged rule; the DU6 hang term 0.2223 J to be re-derived by the owner with the TPS63802 IQ | owner |
| V12 | Fault classes | all new V_BR loads are behind U90 and billed at I_OS max; TPS61023/TPS63802 input short = V_BR short; the round-3 'TPS63802 reverse into the cell' path is now blocked by the LM66100 (removed, not added) | [C] |

## 8. Exact-MPN availability, executable quantities (F7)

From store_prices.json (fetched 2026-12-14T20:41:48+00:00 UTC; findchips + octopart; listings, not quotes). 'Stock now' = sum of exact-MPN stock at authorised distributors, one figure per distributor (largest; Onlinecomponents.com counted as Master Electronics; Verical is Arrow's marketplace and may overlap Arrow). 'Executable @ q' = lowest unit price at a distributor whose stock ≥ q and MOQ ≤ q.

| MPN | Stock now (authorised) | Distributors with stock | Factory MOQ / lead time | Executable @1 | @10 | @100 |
|---|---|---|---|---|---|---|
| HS1625-3R8227-R | 39 | TME 6, Mouser 33 | MOQ 1296 | $13.01 (TME) | $11.32 (Mouser) | **no** |
| HS1225-3R8127-R | 24 | Newark 19, Master 5 | MOQ 1200, 27 Weeks, 5 Days; MOQ 1200 | $8.10 (Newark) | $7.78 (Newark) | **no** |
| HSL1625-3R8227-R | 480 | Newark 30, Future 150, Verical 150, Master 150 | MOQ 1296, 27 Weeks, 5 Days; MOQ 1296 | $12.62 (Newark) | $10.00 (Master) | $6.99 (Future) |
| HSL1225-3R8127-R | 0 | — | MOQ 1200; MOQ 600 | **no** | **no** | **no** |
| HSH1630-3R8457-R | 40 | TTI 40 | MOQ 960; MOQ 240 | **no** | **no** | **no** |
| HSH1235-3R8307-R | 644 | Newark 594, TTI 50 | MOQ 1200, 27 Weeks, 5 Days; MOQ 1200 | $7.92 (Newark) | $7.92 (Newark) | $5.99 (Newark) |
| HSH1840-3R8857-R | 414 | TTI 40, Mouser 374 | MOQ 480; MOQ 120 | $26.32 (Mouser) | $17.68 (Mouser) | $17.67 (Mouser) |
| VEL13353R8257G | 5 | Newark 5 | — | $5.03 (Newark) | **no** | **no** |
| LIC1840RS3R8107 | 20 | Verical 20 | — | **no** | $31.29 (Verical) | **no** |
| LIC1840RH3R8107 | 0 | — | — | **no** | **no** | **no** |
| HV1840-2R7606-R | 37998 | Newark 215, TME 34, Richardson 120, Master 19354, Verical 18005, Arrow 270 | — | $6.39 (Newark) | $5.03 (TME) | $4.31 (Newark) |
| TPS63802DLAR | 21984 | Mouser 9654, DigiKey 12330 | — | $3.40 (DigiKey) | $2.55 (DigiKey) | $2.10 (DigiKey) |
| TPS61023DRLR | 25017 | Maritex 2670, Arrow 34, Verical 34, Mouser 19104, DigiKey 3175 | — | $0.38 (Maritex) | $0.28 (Maritex) | $0.19 (Maritex) |
| BQ25173DSGR | 0 | — | — | **no** | **no** | **no** |
| TPS3840PL26DBVR | 1654 | Mouser 1654 | — | $0.84 (Mouser) | $0.71 (Mouser) | $0.70 (Mouser) |
| TPS3840DL26DBVR | 4782 | Mouser 4649, DigiKey 133 | — | $0.87 (DigiKey) | $0.63 (DigiKey) | $0.49 (DigiKey) |
| TPS3840PH26DBVR | 4782 | Mouser 4649, DigiKey 133 | — | $0.87 (DigiKey) | $0.63 (DigiKey) | $0.49 (DigiKey) |
| TPS3840PL34DBVR | 1387 | Mouser 1387 | — | $0.84 (Mouser) | $0.71 (Mouser) | $0.70 (Mouser) |
| TPS3840PL33DBVR | 2279 | Mouser 1008, DigiKey 1271 | — | $0.93 (DigiKey) | $0.67 (DigiKey) | $0.53 (DigiKey) |
| TLV7042DDFR | 18142 | Mouser 12081, DigiKey 6061 | MOQ 3000 | $1.86 (DigiKey) | $1.36 (DigiKey) | $1.11 (DigiKey) |
| TLV7041DBVR | 9740 | Arrow 2360, Verical 2360, Mouser 130, DigiKey 4890 | — | $0.67 (Arrow) | $0.41 (Verical) | $0.36 (Verical) |
| REF35250QDBVR | 0 | — | — | **no** | **no** | **no** |
| REF3325AIDBZR | 320 | TME 228, Mouser 92 | — | $1.66 (TME) | $1.21 (TME) | $1.01 (TME) |
| DMG2305UX-7 | 123247 | Newark 24247, Future 72000, Arrow 27000 | MOQ 3000, 40 Weeks, 0 Days; MOQ 3000 | $0.08 (Arrow) | $0.08 (Arrow) | $0.08 (Arrow) |
| TPS22918DBVR | 17994 | Verical 1727, Arrow 1727, Mouser 14540 | — | $0.50 (Arrow) | $0.35 (Arrow) | $0.24 (Verical) |
| PMV27UPEAR | 0 | — | — | **no** | **no** | **no** |
| TPS22917DBVR | 0 | — | — | **no** | **no** | **no** |
| SF-1206F150-2 | 21906 | Avnet 5000, Newark 5000, Mouser 11906 | — | $0.57 (Newark) | $0.54 (Avnet) | $0.34 (Newark) |
| NXFT15XH103FA2B050 | 0 | — | — | **no** | **no** | **no** |
| B57861S0103F040 | 253741 | Avnet 541, Arrow 119336, Verical 103831, TME 4088, Newark 25945 | — | $1.40 (TME) | $0.92 (TME) | $0.76 (TME) |
| VEL10303R8107G | 0 | — | — | **no** | **no** | **no** |
| LM66100DCKR | 30625 | Mouser 30625 | — | $0.42 (Mouser) | $0.29 (Mouser) | $0.22 (Mouser) |
| DMP1022UFDF-7 | 847 | Mouser 847 | MOQ 3000, 40 Weeks, 0 Days; MOQ 100 | $1.03 (Mouser) | $0.51 (Mouser) | $0.45 (Mouser) |
| 3403.0171.11 | 7314 | Sager 1600, Arrow 2600, TME 3114 | MOQ 100 | $0.74 (Sager) | $0.65 (TME) | $0.57 (TME) |
| 3403.0171.24 | 223880 | Sager 6000, TME 5319, Newark 210500, Mouser 2061 | — | $0.74 (Sager) | $0.74 (Sager) | $0.70 (TME) |
| INA186A3IDDFR | 7847 | Mouser 2887, DigiKey 4960 | — | $1.20 (DigiKey) | $0.87 (DigiKey) | $0.70 (DigiKey) |
| TPS3840PL25DBVR | 25689 | Mouser 21379, DigiKey 4310 | — | $0.82 (DigiKey) | $0.58 (DigiKey) | $0.46 (DigiKey) |
| TPS3840PL24DBVR | 5128 | Mouser 2241, DigiKey 2887 | — | $0.82 (DigiKey) | $0.58 (DigiKey) | $0.46 (DigiKey) |
| SN74LVC1G74DCUR | 2358 | Arrow 1179, Verical 1179 | — | $0.50 (Arrow) | $0.30 (Verical) | $0.26 (Verical) |
| GPVOUS-0.040-01-0816 | 540 | Sager 16, Mouser 372, DigiKey 152 | — | $25.57 (DigiKey) | $24.40 (Mouser) | $20.16 (Mouser) |
| TFLEX-340 | 0 | — | — | **no** | **no** | **no** |

