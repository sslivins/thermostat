# Energy-store upsizing study (issue #9), round 4

Status: **planning study. Calculated, not measured.** No contract edits. This revision closes the round-3 review (#9 7712802201: blockers R-1, F4, F5; others F3, F5 handoff, F7) under the lead's rulings (#9 7712748808, L-1…L-5) and folds in mechanical's vent answers M-1…M-4 (#9 7713123966), the lead's ruling on them and the UX conditions that followed.

**Environment update (Stefan, #9, round 4b).** The room is 0–25 °C, powered or unpowered: never below freezing, never above 25 °C. The 15 min Must applies at a 15–25 °C room and the 10 min Should at a 5 °C room. Cell temperature = room + self-heating rise. The −15 °C soak and sub-zero runtime are dropped; the old 35/45 °C cases are now self-heating checks; life is assessed at a 25 °C room plus the rise. The hardwired cold-charge inhibit stays. This revision re-scores everything on that basis (§2, §3, §4.2, §4.6, §6) and raises one new conflict: with the chosen NTC window a store in a **steady** 5 °C room never charges (L-B, §6).

Author: hw-electronics (claude-opus-5.5), 2026-12-14, 13:00 Pacific; environment update the same day.

**Safety scope.** The HSH1840 is a lithium-ion capacitor (LIC), a lithium-class cell. This study is design input for the hw-reviewer's lithium review (L-5); it does not claim the circuit is safe. There is still no schematic, no SPICE and no ERC/DRC. Everything below is calculation from datasheets.

**Branch.** `study/store-upsize`, branched in round 1 from `origin/hw/cr3-radar` @ 22e04ba; references merged in as documents only. Contract rev 9 is in progress on `hw/cr3-radar`; §9 gives the rev 10 inputs (owner: the H-VA-FAULT agent, L-4).

**Model and runs.**
- `hardware/power/store_upsize.py` (v4, stdlib, imports `buffer.py` and `envelope.py`) writes `store_upsize.out.md`. Every number below comes from it unless tagged otherwise. Reproduce: `cd hardware/power && python store_upsize.py > store_upsize.out.md`.
- `hardware/power/store_prices.py` (network: findchips + octopart, exact MPN) writes `store_prices.json` / `.out.md`. Fetched 2026-12-14 12:41 Pacific.
- Both ran on **builder.mi** in Docker `python:3.12-slim` (Python 3.12.16): containers `elec-store-prices4` and `elec-store-model`, both exit 0, both removed. sha256 (environment update, re-run in `elec-store-model`): `store_upsize.py` 566092143b8b…, `store_upsize.out.md` a57918f93575…, `store_prices.json` 41f7d32ff8f0… (byte-identical to the committed files).

**Tags.** **[S]** sourced (primary datasheet; distributor listing for stock and price); **[C]** calculated; **[E]** engineering estimate or design choice; **[U]** unverified.

## 0. Verdict and finding map

| Requirement | Result, HSH1840-3R8857-R @ 3.35 V float, EOL, ACT, 1.232 W, η 0.85, 300 cd/m² | |
|---|---|---|
| **Must:** ≥ 15 min at a 15–25 °C room (cell = room + 2 K credited) | 25 °C room **18.4 min** (+206 s); 15 °C room **16.4 min** (+85 s); with no rise credit 15.9 min (+53 s) | ✓ |
| Must, hold-up overlap bound (ACT+H) | 15 °C room **15.6 min** (+35 s) | ✓ |
| **Should:** ≥ 10 min at a 5 °C room | 13.7 min (no rise credit 13.1) **if the cell holds charge**; with window A a steady 5 °C room never charges it (§6, L-B) | ✓ runtime / conflict on charge |
| UX: degraded reserve ≥ 60 s at 40 cd/m² | 340–442 s (0–25 °C room) | ✓ |
| UX: 400 cd/m² (stated) | 15 °C room 11.6 min; 25 °C room 13.2 min (300 cd/m² cap stays, ruled) | stated |
| Self-heating checks (were the 35/45 °C cases) | cell max 37 °C: +11.5 K to the NTC hot edge, +33 K to Eaton 70 °C, +23 K to TH2 60 °C | ✓ |
| UX-2 (a) session end → 5 min restored ≤ 10 min | 25 °C EOL 7.0–8.6 min (D 0–50 %) | ✓ |
| UX-2 (b) session end → full ≤ 60 min | 25 °C EOL 32.3–46.1 min | ✓ |
| UX-2 (c) cut-off → 5 min restored ≤ 30 min | firmware cut-off: 7.1–8.8 min; after a **hardware** UV trip 23.5–48.4 min (information, §6) | ✓ (FW cut-off) |
| Reverse blocking independent of strapping (R-1) | back-to-back Q_DA/Q_DB + LM66100 + reverse trip at ≤ 86 mA + OV2 → Q_D off (§4.3) | closed |
| Hysteresis, cold limit, UV restart bounded (F4) | both edges with tolerance for every threshold (§4.2); NTC window 8.09–10.49 °C cold; re-arm +60 mV above the UV release max | closed |
| Fuse interrupt + sustained low-current faults (F5) | Schurter UMT 250 3.15 A, 200 A UL breaking vs 183.8 A no-ESR bound; INA186 + TLV7042 fast 2 A / slow 0.5 A trips; UV bounds the rest (§5) | closed, bench B-F1 |
| Model (F3) | firmware declarations, RX cap until V15, BT1 priority, NTC block, ADC budget (§6) | closed |
| Rev 10 VA inputs (F5 handoff) | V1–V12 (§9); room-side venting recorded (§7) | handed off |
| Sourcing (F7) | §8 copied verbatim from `out.md`; H-STORE-SRC recorded | closed, hold |
| Vent (M-1…M-4) | VH hood, room-side slots, E-M1, E-M2 as layout rules, V-0 parts; **H-STORE-VENT** (Eaton written confirmation) | hold |

**Round-4 changes that move numbers:**
1. **Discharge path** is now fuse 95 + R_SENSE 10 + Q_DA+Q_DB 44 + LM66100 139–174 + traces 10 = **298–333 mΩ** max (round 3: 255 mΩ with no reverse blocking). The cost is paid back by:
2. **ADC budget** ±0.65 % instead of the ±1 % estimate (§4.2), which lowers V_RES to **2.68 V** with the burst dip included.
3. **R_SENSE 10 mΩ** with an INA186A3 (gain 100). The round-4 draft used 33 mΩ, which saturates the INA near 1 A and makes a 2 A trip impossible.
4. **PL24 replaces PL25** as the cell-powered charge backstop: the PL25 release (max 2.662 V) sits above the UV trip minimum and would block recharge after a cut-off.
5. **(c) is scored from the firmware cut-off.** A hardware UV trip is a fault path and is reported, not scored (question UX-A).

## 1. Load envelope

From `out.md` §1. The radar is on VBUCK and never on the store.

| Term | W | Source |
|---|---|---|
| REST_AWAKE minus its 2 % TX term | 0.6520 | `buffer.py` / contract |
| Radio, FW-TX1: 0.95 × RX 0.394 + 0.05 × TX 1.369 | 0.4427 | contract FW-TX1 |
| Radar AWAKE share | 0.0030 | rev 9 |
| **ACT** | **1.0977** | [C] |
| LED at the 300 cd/m² store cap (78 mA), driver input | 0.639 | [C] (400 cd/m²: 0.852; 40 cd/m²: 0.085) |
| **Store at the cell, 1.232 W set point, η 0.85** | **0.7186** | [C]; 647 J per 15 min |
| ACT+H: plus the BT1 recharge 0.176 W for the whole session | 0.7518 | [C], overlap bound (physically ≤ 15.6 min, after an outage only) |

η 0.85 is the TPS63802 worst-case bound; per L-2, a measured η ≥ 0.85 at 2.6–3.4 V in and ≈ 0.72 W out is a **release-blocking bench row** (B-E1). The breakeven η for 15 min at 15 °C is 0.809.

## 2. Runtime at EOL

EOL = C min × 0.7, ESR max × 2 [S ELX1491]. Cold factors are log-linear between Eaton's 25 °C and −25 °C rows [S; U in between]. Minutes from the float minimum (3.310 V) to V_RES max, loaded.

**Self-heating rise [E].** Mechanical's concept estimate (`docs/mechanical-concept.md` §7, mech/cr3-radar) is a mean internal rise of ≈ 4 K at 0.8 W and ≈ 9 K at 1.7 W (≈ 5.3 K/W, order of magnitude; only bench TH2 gives real numbers). I use:
- **RISE_MIN 2 K**, credited to runtime (half the dark-idle rise; the cell lags the board and a session follows a dark period);
- **RISE_NOM 4 K**, dark idle (≈ 0.8 W), used for life and for the cold-charge case;
- **RISE_MAX 12 K**, a bound at ≈ 2.3 W (1.7 W awake + BQ25173 0.40 W + Q90 0.21 W, power-architecture B7), used for the self-heating checks.

The "no rise credit" column shows the Must passes even with cell = room. Extract of `out.md` §3:

| Store, float | Room °C | Cell °C | C F | ESR Ω | **ACT min** | margin | reserve s (40 cd/m²) | 400 cd/m² | ACT+H | η 0.80 | breakeven η | no rise credit |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **HSH1840 @3.35 V** | 25 | 27 | 476 | 0.140 | **18.4** | +206 s | 442 | 13.2 | 17.5 | 17.2 | 0.706 | 18.4 |
| | **15** | 17 | 438 | 0.202 | **16.4** | **+85 s** | 406 | 11.6 | **15.6** | 15.3 | 0.786 | 15.9 (+53 s) |
| | 5 | 7 | 390 | 0.321 | **13.7** (Should ✓) | | 362 | 9.4 | 13.0 | 12.7 | 0.916 | 13.1 |
| | 0 (info) | 2 | 367 | 0.404 | 12.3 | | 340 | 8.2 | 11.6 | 11.3 | 0.999 | 11.7 |
| HSH1840 @3.30 V | 15 | 17 | 438 | 0.202 | 14.8 ✗ | −11 s | 406 | 10.4 | 14.1 | 13.8 | 0.859 | 14.3 |
| HSH1840 + HS1225 @3.35 V (reserved) | 15 | 17 | 500 | 0.150 | 19.6 | +273 s | 268 | 13.9 | 18.6 | 18.3 | 0.671 | 19.0 |

- **V_RES 2.68 V** is the end of the counted session. The reserve from V_RES to the UV trip maximum, **plus the filtered TX-burst dip** at the comparator (13.4 mV), must carry ≥ 60 s at 40 cd/m² and ≥ 0.779 J. It carries 340–442 s over the 0–25 °C room range, because the LIC's capacitance is large at the bottom of its window.
- **The Must corner (15 °C room)** passes by 85 s (ACT), 35 s (ACT+H) and 53 s with no rise credit. η 0.80 still passes with the rise credit (15.3 min) but not without it (14.8 min at a 15 °C cell, round-4 figure), so B-E1 still gates it. The HS1225 (reserved, it fits per M-4) remains the margin lever.
- **Self-heating checks** (replace the old 35/45 °C rows; the cell model is flat above 25 °C, so warm cells score as 25 °C): cell max = 25 + 12 = **37 °C**; NTC hot edge minimum 48.53 °C → +11.5 K, so charging is never hot-inhibited in service; Eaton 70 °C → +33 K; bench TH2 cell ≤ 60 °C → +23 K. The cell's own I²R in a session is ≤ 17 mW.
- **Cold.** The room never drops below 0 °C; the 0 °C room still gives 12.3 min. Heating and cooling never depend on the store. Charging in a cool room is the open issue (§6).

## 3. Ageing (hold H-STORE-LIFE)

Still a hold. Eaton publishes only the 1000 h endpoint (3.8 V, 70 °C, ΔC ≤ 30 %, ESR ≤ 200 %) [S ELX1491]. Extrapolation (×2 per 10 °C, ×2 per k volts below 3.8 V), not an assurance; `out.md` §4. Cell temperatures are now room + rise: **29 °C = 25 °C room + 4 K nominal rise (the life case)**; 19 °C = 15 °C room + 4 K; 37 °C = 25 °C room + the 12 K maximum held all year (bound).

| Float | k | 19 °C cell | **29 °C cell (life case)** | 37 °C cell (bound) |
|---|---|---|---|---|
| **3.35 V** | central 0.212 V | 14.9 y | **7.5 y** | 4.3 y |
| 3.35 V | weak 0.33 V [E] | 9.3 | 4.6 | 2.7 |
| any | no voltage benefit (floor) | 3.9 | 2.0 | 1.1 |

Round 4 quoted 9.9 y at 25 °C; the 4 K rise costs about a quarter of that. A 25 °C room is the ceiling, so a real chalet averaging cooler does better. Closing the hold needs Eaton data (E-1) or an accelerated test, and the rise needs TH2. The "backup cell needs service" alert and store health in Settings › Power carry the risk (ruled).

## 4. Protection design

### 4.1 Block diagram

```
                                3V3 (MCU domain, BT1-held) ── pull-ups for the CHG_ALLOW wired-AND and the latch
                                  │
 V_BR ─┬─[TPS61023 boost, EN = CHG_ALLOW ∧ ¬OV2 (cell-powered gate), true disconnect]── V_PRE 3.659–3.901 V
       │                                                       │
       │                     [BQ25173 linear CC/CV, /CE = ¬CHG_ALLOW; ISET = 1.91 k in series with the V_BR-loop FET]
       │                                                       │ VOUT (float 3.310–3.390 V via FB)
       │                                         [Q_CI: 2 × DMP1022UFDF back-to-back; N-FET driver from CHG_ALLOW]
       │                                                       │
       │                                                 node N (charge and discharge meet here)
       │                                                       │
       │                                     R_SENSE 10 mΩ 1 % ── INA186A3 (REF = 0.30 V from REF35 tap)
       │                                                       │        ├─ TLV7042 A: OC fast 2.0 A (unfiltered)
       │                                                       │        ├─ TLV7042 B: OC slow 0.5 A (RC 50 ms)
       │                                                       │        └─ TLV7041:   reverse −0.1 A (unfiltered)
       │                                     F1 Schurter UMT 250 T 3.15 A (3403.0171.24) ← on the cell + pad
       │                                                       │
       │                                     CELL+ ── HSH1840 (NTC bead on the can, −x flank, CL1 saddle + V-0 gap pad)
       │                                       │  U_UV1 TPS3840PL26 ─ 4.7 k/47 µF ─ RESET_UV → latch CLR, firmware
       │                                       │  U_UV2 TPS3840PL26 ─ 4.7 k/47 µF ─ cell-powered gate: TPS63802 EN low, latch CLR
       │                                       │  U_OV2 TPS3840PL34 ─ cell-powered gate: TPS61023 EN low, TPS63802 EN low, Q_D gates off
       │                                       │  U_PL  TPS3840PL24 ─ in the Q_CI gate stack (charge backstop)
       │                                       └─ TPS22918 (EN = 3V3) → 0.05 % divider → TLV7042 V_OK / OV1, ADS7953 CH13
       │
       │   node N ── [Q_DA + Q_DB: 2 × DMP1022UFDF, common source, back-to-back; gates pulled to source;
       │              ON only while latch Q (STORE_ON) ∧ RESET_UV ∧ ¬OV2; slow on ≥ 0.5 ms, fast off]
       │                  │
       │             [LM66100 ideal diode, CE = VOUT]  ── C_IN 10 µF
       │                  │
       └──[TPS63802 buck-boost, MODE = AGND (PFM), EN = U94 term ∧ STORE_ON ∧ ¬OV2 ∧ ¬UV2]── output → V_BR (behind Q90/Q90B)

 Latch SN74LVC1G74 (3V3): D = 1, CLK = firmware STORE_ARM (only at a declared V5 with RESET_UV high).
   CLR = ¬RESET_UV ∨ OC fast ∨ OC slow ∨ reverse ∨ OV1 ∨ OV2 ∨ ¬SUP_OK (3V3 supervisor). No automatic retry.
 CHG_ALLOW (open-drain wired-AND, 3V3 pull-up) = V_OK ∧ ¬OV1 ∧ NTC window ∧ SUP_OK ∧ ¬DISCH ∧ BRANCH_ON′ ∧ ¬WIN ∧ FW CHG_EN,
   plus, outside 3V3, PL24 and OV2 (cell-powered) in the Q_CI and TPS61023 gate stacks.
```

**Changes from round 3:** Q_D became a back-to-back pair, the LM66100 was added, R_SENSE moved to a shared node N (the INA sees both charge and discharge current, which supports the firmware OCV estimate and the CV-taper declaration), the reverse trip was added, the latch replaced firmware-held STORE_ON, a second UV supervisor gates the TPS63802 EN directly, and OV2 now also turns Q_D and the TPS63802 off. Q_CI moves from DMG2305UX to DMP1022UFDF (same footprint class) [E].

### 4.2 Thresholds, both edges (F4; `out.md` §2)

Basis: TLV7042 VIO ±8 mV, VHYS 3–25 mV symmetric about the threshold [S SLVSE13J]; REF35250 ±0.114 % all-in [S SNAS809C]; divider ±0.10 % [E]; TPS3840 VIT− ±1.5 %, VHYS 75–125 mV (< 3.1 V) and 175–225 mV (≥ 3.1 V) [S SNVSB03E].

| Threshold | Part | Nominal | Falling edge V | Rising edge V | Requirement | Result |
|---|---|---|---|---|---|---|
| Float | BQ25173 VREG | 3.350 | — | 3.310–3.390 | < OV1 rise min, < OV2 fire min | OK |
| V_OK (charge allowed above) | TLV7042 A | 2.527 | 2.501–2.539 | 2.515–2.553 | both edges in [2.500, UV trip min 2.561) | OK (+1 / +8 mV) |
| PL24 backstop | TPS3840PL24, cell-powered | 2.400 | 2.364–2.436 | 2.439–2.561 | release max ≤ UV trip min | OK (0 mV; see note) |
| PL25 (rejected) | TPS3840PL25 | 2.500 | 2.462–2.537 | 2.538–2.662 | same | FAIL |
| UV1 / UV2 (loaded cut-off) | 2 × TPS3840PL26 | 2.600 | 2.561–2.639 | 2.636–2.764 | trip min ≥ 2.500 V rating | OK (+61 mV) |
| OV1 (charge stop) | TLV7042 B | 3.500 | 3.464–3.517 | 3.483–3.536 | rise min > float max | OK (+93 mV) |
| OV2 (independent) | TPS3840PL34, cell-powered | 3.400 | release 3.349–3.451 | fires 3.524–3.676 | fire min > float max; fire max < 3.8 V | OK (+134 / +124 mV) |
| NTC cold | TLV7042, ratiometric | 9.3 °C | T falling 8.09–10.09 °C | T rising 8.50–10.49 °C | both edges ≥ 5 °C can + 1 K attach + 2 K lag = 8 °C | OK |
| NTC hot | TLV7042, ratiometric | 50.2 °C | edges 48.53–51.94 °C | | ≤ 55 − 3 = 52 °C | OK |
| V_RES | firmware, ADC ±0.65 % | 2.68 V | | | reserve ≥ 60 s and ≥ 0.779 J | OK (354–442 s) |

- **ADC budget (±0.65 %)**: ADS7953 offset 3.5 + gain 2 + INL 1 LSB of 4096 at 68 % FS = 0.23 % [S SLAS605C 7.5]; REF3125 0.2 % initial + 20 ppm/°C × 50 K = 0.3 % [U: assumed class values; the TI PDF returned 404 this round and the datasheet is not read]; divider pair 0.1 % [E]. Sum 0.63 %, rounded to 0.65 %.
- **PL24 at 0 mV.** The PL24 release maximum equals the UV trip minimum, but a UV trip happens under load and the OCV rebounds by I × ESR (≥ 40 mV at EOL), so the cell always sits above the PL24 release after a cut-off. Under no load (storage), the cell drifts below V_OK first (2.501–2.539 V) and charging is refused there anyway. PL24 only ever acts after V_OK and firmware have both failed; it then stops charging at ≤ 2.436 V, below the 2.5 V rating by ≤ 136 mV.
- **UV filter.** 4.7 kΩ + 47 µF on each UV sense, τ ≥ 109 ms (C −50 % for tolerance and DC bias). A 10 ms TX burst reaches the comparator at 8.7 % of its dip: 152.8 mV raw at 5 °C EOL → 13.4 mV, which is added to the reserve stop. A real cut-off is delayed by ≤ 285 ms.
- **Consequence of the NTC window.** No charging while the NTC reads below **10.5 °C** (worst unit, T rising), i.e. a room below about 10.5 − rise ≈ **6.5–8.5 °C**. The Eaton cold-charge limit is still [U] (E-3: ELX1491 gives −25…+70 °C operating and no separate charge limit; the application guidelines and whitepaper say nothing on cold charging). The 5 °C can limit is my [E] choice, not Eaton's. In the new 0–25 °C room this matters for the Should (§6, L-B); window B (can ≥ 0 °C, NTC nominal 4.3 °C, edges 3.01–5.57 °C) is modelled as the option. UX needs this (UX-B).
- **NTC faults.** Open → ratio 1 → reads below −50 °C → blocks. Short → ratio 0 → reads above 150 °C → blocks. Pull-up open → blocks. Detached in air → reads room air (lag only); covered by CL1 retention and bench gate B-N1 (§7.5).

### 4.3 Reverse-current isolation (R-1)

The requirement is that no converter mode can push charge into the cell around the CHG_ALLOW path. Three independent elements now sit in the discharge path, and none relies on pin strapping:

1. **Q_DA + Q_DB back-to-back** (common source, gates pulled to source). Off, they block both directions with opposed body diodes. They are off whenever the latch is cleared, RESET_UV is low, OV2 fires or 3V3 is lost.
2. **LM66100** (CE = VOUT). It turns off when VOUT > VIN + VOFF (0–80 mV) and blocks fast above the reverse activation current IRCB 0.5–1 A [S SLVSEZ8A §6.5, §8.3.2]. Between 0 and IRCB, with VOUT not above VIN + VOFF, a small reverse current can flow while it is on; that band is covered by element 3.
3. **Reverse trip** (INA186A3 bidirectional, REF 0.30 V; TLV7041 at −0.1 A nominal, window −0.129…−0.086 A, unfiltered). It clears the latch, which turns Q_DA/Q_DB and the TPS63802 EN off.

Final bound: **OV2** (cell-powered, no 3V3 needed) fires at 3.524–3.676 V and forces Q_DA/Q_DB off and both converters off, so the cell cannot pass 3.676 V < 3.8 V rating whatever the converter does.

| State | Reverse path into the cell | Blocked by | Residual |
|---|---|---|---|
| Unpowered (no 3V3, no V_BR) | none (no source) | — | leakage only |
| 3V3 lost, V_BR present | TPS63802 → LM66100 → Q_D | Q_DA/Q_DB off (gates pulled to source; latch cleared by SUP_OK) | ≤ off-state leakage |
| Store disabled (latch cleared) | same | Q_DA/Q_DB off; TPS63802 EN low (load disconnect ≤ 600 nA [S SLVSEU9D 7.5]) | none |
| Pre-bias at enable (C_IN charged above the cell) | C_IN → cell | LM66100 VOFF; Q_D slow turn-on | ≤ 10 µF × ΔV, µJ |
| Discharging, converter reverse < 0.086 A (MODE fault, PWM) | TPS63802 → cell | LM66100 when VOUT > VIN + VOFF; otherwise sub-trip | ≤ 86 mA until OV1 (rising 3.483–3.536 V) clears the latch; OV2 is the hardware backstop |
| Discharging, reverse 0.086–1 A | same | reverse trip ≤ 25 µs [E] → latch → Q_D off | none |
| Discharging, reverse > 1 A | same | LM66100 IRCB (independent of 3V3 logic), then the reverse trip | none |
| LM66100 shorted | same | reverse trip, Q_D pair, OV2 | dual fault needed |
| Q_DA or Q_DB shorted | same | the other FET of the pair, LM66100, reverse trip | dual fault needed |
| Cell → charger backward | BQ25173 + Q_CI back-to-back | Q_CI off unless CHG_ALLOW | none |
| V_PRE → V_BR backward | TPS61023 true disconnect when EN low [S SLVSF14B] | — | none |
| Store → VBUCK / 24 VAC side | Q90/Q90B (contract) | — | — |

The residual (< 86 mA reverse in a MODE fault while discharging) is charge that the hardware cell-side limits still bound. Whether that low-current charging is allowed at the can temperature at that moment (it bypasses the NTC block) is [U]: Eaton question E-3. Because the screen is on, the TPS63802 is drawing about 0.7 W, so a sustained net reverse current would need a second fault.

### 4.4 Failure modes against mitigations

| # | Failure | Effect without mitigation | Mitigation (independent layers) | Residual |
|---|---|---|---|---|
| 1 | BQ25173 pass FET short | cell → V_PRE ≤ 3.901 V | OV1 opens Q_CI and /CE; OV2 disables the TPS61023 | three faults to overcharge |
| 2 | Q_CI short | none alone | /CE, OV1, OV2, PL24 | |
| 3 | TPS61023 FB open (OVP 5.5–6 V) | V_PRE up to 6 V into the BQ25173 | BQ25173 CV; OV1; OV2 | BQ25173 IN abs max [U, EL-7] |
| 4 | OV1 comparator or REF35 failure | one OV layer lost | CV + OV2 (separate, cell-powered) | |
| 5 | Firmware hung with CHG_EN high | | CV, OV1, OV2, NTC, V_OK, ¬DISCH all hardwired | |
| 6 | NTC open / short / pull-up open | cold or hot charging | all three read as out-of-window → block | |
| 7 | NTC detached | reads board air | CL1 retention (M-3), bench B-N1, firmware cross-check against the board sensor | |
| 8 | Charging below the cold limit | lithium plating | NTC window (cold edge ≥ 8.09 °C at the NTC) | Eaton limit [U, E-3] |
| 9 | Over-discharge under load | below 2.5 V | UV1 → latch CLR → Q_D off; UV2 → TPS63802 EN low and latch CLR | |
| 10 | UV rebound | re-enable on rebound | latch has no auto-retry; STORE_ARM only at declared V5 ≥ 2.824 V, +60 mV over the UV release max 2.764 V | |
| 11 | Long unpowered storage | below 2.5 V | V_OK refuses charge below 2.501–2.539 V; PL24 backstop; service alert | §4.6 |
| 12 | Hard short after the fuse, downstream of Q_D | | OC fast trip ≤ 25 µs; fuse backstop | §5 |
| 13 | Hard short at node N (ahead of Q_D) | | fuse only | cold aged case not guaranteed to clear (§5) |
| 14 | Sustained fault below the slow trip (≤ 0.539 A) | drain, heating ≤ 1.83 W | bounded without firmware to one store discharge by UV1/UV2; FW-OC1 allows one re-arm | |
| 15 | Short ahead of the fuse | 91.9 A, uninterrupted | construction rules C-1…C-5 (§5) | |
| 16 | Q_DB short | discharge not switchable by Q_D | Q_DA (body diode blocks reverse), UV2 → TPS63802 EN low, OC trip → EN low | dual fault to over-discharge |
| 17 | TPS63802 MODE high / floating (forced PWM) | reverse current | §4.3: Q_D pair, LM66100, reverse trip, OV2 | |
| 18 | Latch stuck set | no automatic clear | UV2 gates EN directly; OV2 gates Q_D and EN directly | |
| 19 | 3V3 loss | | SUP_OK clears the latch; every gate pull-up is lost → all switches off | |
| 20 | INA186 output stuck | OC and reverse trips lost | UV1/UV2, OV2, fuse; firmware compares INA vs ΔV/Δt | |
| 21 | Cell venting | gas, electrolyte | VH hood, room-side slots, V-0 zone, E-M2 (§7) | H-STORE-VENT |
| 22 | Hot wall box | ageing, venting | NTC hot edge ≤ 51.94 °C; Eaton T max 70 °C [S] | H-STORE-LIFE |

### 4.5 Restart from a low cell (F4)

1. A UV trip (filtered terminal voltage 2.561–2.639 V) clears the latch: Q_D off, TPS63802 off. The UI goes line-only.
2. The OCV rebounds. It cannot re-arm the store: the latch needs a firmware STORE_ARM edge, and firmware sends it only at a **declared V5** (≥ 2.824 V OCV, any T and life), with RESET_UV high. V5 is +60 mV above the UV release maximum (2.764 V).
3. Charging resumes automatically: the UV trip minimum 2.561 V is above the V_OK rising maximum 2.553 V (+8 mV).
4. **Boot with a low cell:** the latch powers up cleared (CLR held by SUP_OK during the 3V3 ramp), so the same rule applies.
5. **After an OC trip** firmware may re-arm once (FW-OC1); a second trip disables the store until service.

### 4.6 Storage, shipping and long outages (`out.md` §6)

The unpowered room is 0–25 °C (Stefan), so the cold soak is gone and the storage case is ≤ 25 °C, inside Eaton's "< +35 °C" storage condition [S, HS family sheet]. Cell leakage bound 70 µA (Eaton 72 h figure [S]; long-term [U, E-2]) + board 4.6 µA (4 × TPS3840, LM66100 IQ, cell-powered gate, FET leakage [S/E]). Without 3V3 the dividers are switched off.

| Start | Days to V_OK max (2.553 V), new | EOL | Days to 2.5 V, new |
|---|---|---|---|
| float min 3.310 V | 79.8 | 55.9 | 85.4 |
| shipped at 3.0 V | 47.1 | 33.0 | 52.8 |
| shipped at 2.9 V | 36.6 | 25.6 | 42.2 |
| right after a hardware UV trip (2.561 V) | 0.8 | 0.6 | 6.4 |

After a **firmware** cut-off the cell sits near 2.85 V (§6), about 30 days from V_OK at EOL [C, scaled]. Policy (for the lithium review): ship isolated at about 3.0 V; label an install-by date of 30 days until E-2 is answered; below V_OK the hardware refuses to charge and firmware raises "Backup power cell needs service · Heating and cooling still work" (UX text); replace unless Eaton approves a recovery charge (E-4). The unpowered-chalet limitation is accepted (ruled); with the room ≥ 0 °C it is a self-discharge limitation only, not a cold one.

## 5. Fuse and current limiting (F5)

**Fuse:** Schurter UMT 250 T 3.15 A (3403.0171.24 tape and reel; .11 bulk): melting I²t 11.6 A²s at 10 In; breaking capacity UL **200 A @ 63 VAC/DC**, IEC 100 A @ 125 VDC; pre-arcing 1.25 In ≥ 60 min, 2 In ≤ 120 s, 10 In 10–100 ms; drop at In typ 95 / max 300 mV [S Schurter UMT 250 datasheet]. Fault loops use a cold minimum of 15 mΩ [E; S-1 to Schurter]. The Bourns SF-1206F150-2 of round 3 (50 A interrupt) is dropped: 50 A is below the prospective current.

| Case | V | Loop mΩ | Prospective A | vs 200 A | Pre-arc bound | Clears |
|---|---|---|---|---|---|---|
| No-ESR bound, short after the fuse, OV2 max | 3.676 | 20 | 183.8 | OK (+9 %) | ≤ 100 ms | fuse |
| Same, ESR min (0.5 × DC max) [E] | 3.676 | 55 | 66.8 | OK | ≤ 100 ms | fuse |
| Eaton short-circuit current (safety information) | — | — | 54.3 | OK | — | — |
| Float min, EOL ESR, fuse hot | 3.310 | 240 | 13.8 | OK | ≤ 120 s | fuse |
| 5 °C EOL, cell 2.7 V | 2.700 | 452 | 6.0 | OK | **none guaranteed** (< 2 In) | fuse, eventually; see below |
| Short at the TPS63802 input, Q_D good | 3.676 | 150 | 24.6 | OK | — | **OC fast trip ≤ 25 µs** |
| Same with Q_DB shorted (via Q_DA body diode) | 2.976 | 128 | 23.3 | OK | ≤ 120 s | fuse |
| Short ahead of the fuse (pad to pad) | 3.676 | 40 | 91.9 | — | — | **construction rules** |

- **Clearing.** The circuit is ≤ 3.68 V, below the minimum arc voltage of a metal element (≈ 10–15 V class) [E], so no sustained arc forms and clearing ≈ pre-arcing [U, S-1]. Bench row **B-F1** measures it.
- **Electronic limit (`out.md` §6):** INA186A3 (gain 100, EG ±1 %, VOS ±50 µV max [S SBOS318B 6.5]) on 10 mΩ 1 %; output 0.30 V + 1.0 V/A, so 2 A is 2.30 V, within the output swing at 3V3 min.

| Channel | Nominal A | Window A | Worst normal A | Margin | Action |
|---|---|---|---|---|---|
| Fast (unfiltered) | 2.0 | 1.944–2.072 | 1.025 (ACT+H at the UV trip min, η 0.85, burst, +20 % ripple, +0.1 A soft-start) | +90 % | latch CLR: Q_D and TPS63802 off ≤ 25 µs [E] |
| Slow (RC 50 ms ±20 %) | 0.5 | 0.476–0.539 | 0.409 (η 0.80: 0.435) | +17 % | latch CLR |
| Reverse (unfiltered) | −0.1 | −0.129…−0.086 | 0 | — | latch CLR |

- **Hard short downstream, Q_D good:** ≤ 25 A for ≤ 25 µs → I²t 0.015 A²s ≪ 11.6 A²s, no nuisance blow. DMP1022 IDM 90 A (10 µs) [S]. The LM66100 has no published pulse rating [U, TI-1]: failing open loses the store (safe); failing short loses one reverse element (§4.3 covers it).
- **Sustained lower-current faults** (the brief's PTC-or-electronic option): the electronic slow trip covers 0.476 A and up; below it, UV1/UV2 bound the fault to one store discharge (≤ 2517 J above the UV trip) without firmware. A PTC in series was rejected: any PTC with a useful hold current adds ≥ 50 mΩ [E] to a path whose 15 °C margin is 53 s.
- **The cold aged short at node N** (6.0 A at 2.7 V, 5 °C EOL) is the case no element is guaranteed to clear quickly: it is ahead of Q_D, so the OC trip cannot isolate it, and 6.0 A is below 2 In. The cell empties into it in about 2.5 min (≈ 2517 J at ≈ 16 W) [C]. Mitigation is construction: node N, R_SENSE and the fuse are a compact island in the protected zone (C-1…C-5), and it is a bench/lithium-review item (B-F2, E-5). With the new environment the coldest cell is 2 °C (0 °C room + 2 K): ESR EOL 0.404 Ω gives ≈ 5.4 A [C, same path resistance], the same conclusion.
- **Normal maximum fuse current** 0.770 A (24 % of In) [C].

**Construction rules C-1…C-5** (for layout) [E]:
- C-1: fuse on the cell + pad, ≤ 5 mm of copper between the cell lead and the fuse.
- C-2: no other net within 1 mm of the unfused cell + copper, on either face; no vias in it.
- C-3: unfused copper on one layer only, with solder mask; GND return directly beneath is not allowed (use a 1 mm keepout).
- C-4: cell leads clinched and soldered, no sockets.
- C-5: node N, R_SENSE and Q_DA/Q_DB within one 10 × 10 mm island; conformal coat on the island [E].

## 6. Recharge (F3; `out.md` §5)

Chain: V_BR → TPS61023 (V_PRE 3.659–3.901 V) → BQ25173 (R_ISET 1.91 kΩ: **140/157/175 mA** [C, K_ISET 270/300/330 S SLUSDY6]) → Q_CI → node N → R_SENSE → fuse → cell. The headroom V_PRE min − float max is 0.268 V ≥ 0.255 V (VSLEEPZ + hysteresis). The V_BR loop (op-amp at 3.25 V, FET in series with R_ISET) is active at the high-K corner in DK: 0.243 A asked against 0.223 A available; its stability is SPICE item EL-1.

**F3 model changes.** Firmware rules are scored explicitly:
- no charging while the screen is on (hardware ¬DISCH);
- dark RX duty ≤ D until firmware **declares V15** (round 3 lifted it at V5);
- BT1 has priority while NOT_READY (OCV < 2.420 V; ≤ 15.1 min from empty); only its top-off is deferred until V5 is declared (FW-2);
- the firmware OCV estimate is V_meas/(1 + 0.65 %) − I × ESR_EOL,max(T), scored with the ADC reading low and the true ESR at 0.5 × max, so it is the slowest to declare;
- V5_fw / V15_fw are per-temperature (firmware reads the NTC) and use the measured C − 10 % once known;
- above the float minimum, V15 is declared at the CV taper (< 10 mA on the INA).

| T °C | First charge: V5_fw / V15_fw | EOL, C est −10 % | new-max, C est −10 % |
|---|---|---|---|
| 25 | 2.904 / 3.211 | 2.922 / 3.259 | 2.824 / 2.993 |
| 17 (15 °C room) | 2.935 / 3.266 | 2.954 / 3.318 | 2.849 / 3.031 |
| 8 (5 °C room, if charging is allowed) | 2.983 / 3.344 | 3.004 / 3.401 | 2.888 / 3.088 |

**Sequences at 25 °C (UX-2 scoring condition)**, min:

| D (dark RX until V15) | Life | (a) end → V5 (≤ 10) | (b) end → V15 (≤ 60) | (c) FW cut-off → V5 (≤ 30) | HW UV trip → V5 (info) | S3: cut-off, 10 min dark, 3 min wake → V5 | S4: BT1 empty + cut-off | Pass |
|---|---|---|---|---|---|---|---|---|
| 0 % | EOL | 7.0 | 32.3 | 7.1 | 23.5 | 26.6 | 26.5 | ✓ |
| 0 % | new-max | 0.0 | 0.0 | 0.0 | 38.3 | 41.3 | 41.3 | ✓ |
| 20 % | EOL | 7.3 | 36.2 | 7.4 | 24.6 | 27.6 | 28.8 | ✓ |
| 20 % | new-max | 0.0 | 0.0 | 0.0 | 40.2 | 43.2 | 44.4 | ✓ |
| 50 % | EOL | 8.6 | 46.1 | 8.8 | 29.7 | 32.7 | 34.8 | ✓ |
| 50 % | new-max | 0.0 | 0.0 | 0.0 | 48.4 | 51.4 | 53.5 | ✓ |

- **Bounded RX:** all three pass at 25 °C to D = 50 %. I propose **FW-4: D ≤ 20 %** until V15 is declared, which keeps (b) at 36 min with 24 min of margin. The old rule (cap ends at V5) takes 84.5 min for (b), which is why it moved.
- **(c) from the firmware cut-off.** The counted session ends at V_RES; the 40 cd/m² reserve runs 60 s; firmware then darkens the screen with the cell near 2.85 V (EOL). A **hardware** UV trip is a fault path (firmware failed to end the session); its recharge (23.5–48.4 min) is limited physically by refilling ≈ 0.16 V × 1020 F at ≈ 0.14 A. Question UX-A: confirm that the 30 min condition means the firmware cut-off.
- **15 °C room, cell 17 °C (information).** EOL (a) is 10.9–13.6 min: the line limits it. (b) 33.8–46.1 min and (c) 11.1–13.8 min. Question UX-A also asks whether (a) applies below a 25 °C room.
- **Cool rooms (S5, `out.md` §5b, D = 50 %, EOL).** Window A is the chosen hardwired window (can ≥ 5 °C); window B is the option (can ≥ 0 °C):

| Room °C | Rise K | Cell °C | A: charging | A: cut-off → V5 / end → V15, min | B: charging | B: cut-off → V5 / end → V15, min |
|---|---|---|---|---|---|---|
| 0 | 2–4 | 2–4 | blocked | — | blocked | — |
| 5 | 2 | 7 | **blocked** | — | enabled | 30.6 / 41.1 |
| 5 | 4 | 9 | **blocked** | — | enabled | 30.4 / 42.8 |
| 10 | 2 | 12 | enabled | 30.2 / 45.2 | enabled | 30.2 / 45.2 |
| 15 | 2 | 17 | enabled | 29.9 / 46.1 | enabled | 29.9 / 46.1 |

- **Conflict (L-B).** In a **steady** 5 °C room the worst unit with window A never charges, so the 10 min Should is met only by charge stored while the room was warmer (it is kept: ≈ 56 days to V_OK at EOL, §4.6). A store that reached 5 °C empty stays empty until the room warms above ≈ 7–8.5 °C. Options: (1) keep window A and record the Should as "met on carried charge"; (2) move to window B (same hardware, different resistor values) if Eaton confirms charging at 0–5 °C at ≤ 0.175 A (E-3), which makes the Should hold in a steady 5 °C room; (3) add a cold-current step (charge at ≈ 50 mA between the B and A edges), more parts and only worth it if Eaton limits current rather than temperature. I recommend (2) pending E-3, with (1) as the fallback statement. The inhibit stays hardwired in every option.

## 7. Vent, gas path and layout rules (M-1…M-4; H-STORE-VENT)

### 7.1 Basis (mechanical #9 7713123966, lead ruling)
- **Vent end:** −y (bottom, opposite the leads), from a representative photo only. **H-STORE-VENT** (freeze-blocking): Eaton must confirm in writing the vent end, the required clearance and the electrolyte volume (E-6). If the lead end vents, the HSH1840 returns to the lead.
- **Room-side venting only** (L-3): never into the wall cavity; away from the terminals, the board and the panel.
- **Vent hood VH:** AISI 304, 0.3 mm, on plate pins, heat-staked, no adhesive. End wall at y −31.6…−31.9, x 28–48, z 1.2–23.3; lid z 23.0–23.3; −x flange x 27.7–28.0; outlet on the +x side with a 1.5 mm lip. Clearance to the vent ≥ 3 mm. Liquid pools in VH (≈ 0.66 mL).
- **Gas path:** VH → channel x 47.25–52.3 → four right-wall slots (1.6 mm wide at y −30.6/−28.2/−25.8/−23.4, z 4–23, ≈ 122 mm²; whether that area suffices is [U] until E-6). Dam ribs at y −21.5…−20. UX accepts V1 (z 4–11, ≈ 45 mm²) or V3 (two rows split at z 12, ≈ 115 mm²); VH gets a dark non-combustible finish; no user-facing "vent" text.
- **V-0 zone:** plate x 22–52.3, y −42…−16, plus the right wall.

### 7.2 E-M1, board slot end at −32.4
The slot end moves −31.0 → −32.4, leaving a 1.25 mm FR-4 web to the M2.5 hole at (+44.3, −35). Electronics needs: the hole is NPTH with a Ø6 copper-free ring, and nothing else. The boss stays only if mechanical's hand calculation shows the web carries the clamp load; otherwise it moves to (+44.3, −35.6) as a contract/F10 change. Either way the ring rule is unchanged.

**Placement check.** The cell leads, pads (≈ y +14…+17), fuse, node N island, Q_D pair, LM66100, INA186 and supervisors all sit at the +y lead end, far from the slot end. The NTC pads at (+26.5, −7) are outside zone (b) (which ends at y −22). The slot-end change and both zones therefore do not move any store part [C from mechanical's coordinates; to verify at layout]. The radar routing near the −y right corner is the radar owner's to confirm (question RAD-1).

### 7.3 E-M2, copper-free zones (layout rules)
A paperclip fits a 1.6 mm slot (UX), so these hold on both faces:
- **Zone (a):** x 47.75–51.8, y −32.4…−20.
- **Zone (b):** x 24.0–28.25, y −32.4…−22.

Rule (proposed for KiCad rule areas): no outer-layer copper (tracks, pads, pours, vias), no footprints, on F.Cu and B.Cu. Inner-layer copper is allowed only for GND, ≥ 0.5 mm from any board edge [E]. Solder mask is not counted as insulation. Question L-A: confirm that inner-layer GND is acceptable, or make the zones full-stack keepouts.

### 7.4 V-0 parts
| Item | Candidate | Stock (2026-12-14) | Status |
|---|---|---|---|
| NTC gap pad, 1.0 mm (M-3) | Bergquist (Henkel) GAP PAD VO Ultra Soft, 0.040" sheet, **GPVOUS-0.040-01-0816** (8 × 16 in, cut to size) | 540 authorised (Mouser 372, DigiKey 152, Sager 16); $25.57 @1 | UL94 V-0 per the family TDS [U: TDS not fetched this round; confirm before freeze] |
| Alternate gap pad | Laird Tflex 300 series | TFLEX-340: no listing | MPN [U] |
| ABS-P absorber in VH (mechanical's part) | aramid or glass non-woven, e.g. DuPont Nomex 410 class | not checked | [U]: mechanical names it; volume ≥ the electrolyte volume once E-6 answers |

The gap pad's thickness and conductivity enter the NTC attachment offset (1 K allowance in §4.2).

### 7.5 NTC bench gate (M-3; electronics sets the limit)
- **B-N1:** NTC versus a thermocouple on the can, at can 5, 25 and 45 °C and during charge at 0.157 A: steady-state |ΔT| ≤ **1.0 K**; during a 5 K per 10 min ramp, lag ≤ **2.0 K**. These are the allowances the NTC window uses; exceeding either fails the window.
- Pull and vibration: mechanical sets the method; the pass criterion is no change in ΔT beyond the limits above afterwards.

## 8. Sourcing (F7; H-STORE-SRC)

Copied verbatim from `out.md` §8 (fetched 2026-12-14 12:41 Pacific; findchips + octopart; listings, not quotes). 'Stock now' = sum of exact-MPN stock at authorised distributors, one figure per distributor; 'Executable @ q' = lowest unit price at a distributor whose stock ≥ q and MOQ ≤ q.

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

**Reconciliation with round 3 (F7).** Round 3's §8 was a hand-typed summary of an earlier snapshot (12:11 Pacific), so it could not be checked against `out.md`. This table is pasted from `out.md`, so any later change is a regeneration, not an edit. Between the round-3 text and this snapshot HSH1630 fell from 520 to 40, REF3325AIDBZR from 9,022 to 320, and TPS22917DBVR from 2,134 to 0.

**H-STORE-SRC (recorded, L-1).** The HSH1840 is single source (Eaton). Authorised stock today is 414 (Mouser 374, TTI 40); the factory MOQ is 480 (TTI) or 120 (Sager), and no factory lead time is listed in this snapshot [U, E-7]. That is enough for prototypes and a small batch with buffer stock, which the ruling allows. Before any build above that, the hold needs: an Eaton lifecycle and lead-time statement (E-7), a buffer stock decision (lead), and either a qualified second LIC source or an enclosure change. No second LIC source in the slot reaches 15 min (round 3 §8: VinaTech VEL13353 does not fit as 2 × per M-4 and is dropped; Taiyo Yuden LIC1840 is 100 F). **2 × HV1840 is a degraded fallback only** (11 min, EDLC). HS1225 is reserved margin; no second source gets runtime credit.

**Other parts with a stock risk (EL-3):**
- **BQ25173DSGR:** no authorised listing. Check TI direct; alternates need a re-check of the CV accuracy and ISET math.
- **REF35250QDBVR:** broker stock only (findchips shows Win Source 9,960, Maritex 2). Check TI direct; REF3325 is the alternate only after V_OK and the trip windows are recomputed with its tolerance.
- **DMP1022UFDF-7:** 847 at Mouser = 211 boards at 4 per board; factory MOQ 3000 with a 40 week lead time. DMG2305UX-7 (123,247) is the Q_CI alternate (charge-path R rises; recheck headroom).
- **TPS3840PL26DBVR** (1,654) and **PL34** (1,387) at one distributor each; PL24 at two.

## 9. Rev 10 VA inputs (F5 handoff; owner: the H-VA-FAULT agent, L-4)

Against the rev 9 baseline @ 0253714 (RILIM 64.9 k → I_OS 360/406/459 mA; first second 16.94 VA, limit 17; persistent fault 5.085 VA, limit 5.1; state D 3.20803 VA [S va_rev9.out.md]). Inputs, not a pass/fail call. From `out.md` §7:

| # | Input | Value | Basis |
|---|---|---|---|
| V1 | Raw V_BR capacitance added (before netting out U94/TPS61021A) | +54 µF nominal | TPS63802 COUT ≈ 44 µF + TPS61023 CIN 10 µF [E] |
| V2 | U90 enable: extra charge time, V_BR to VBUCK max, at I_OS min / nom / max | +0.53 / +0.47 / +0.41 ms | [C] |
| V3 | Charger branch draw, loop active, V_BR 3.30 V, I_CHG max | 0.2434 A | [C] |
| V4 | Charger branch draw, V_BR loop failed, V_BR 3.0 V | 0.2677 A (≤ I_OS max 0.459) | [C] |
| V5 | Delta against the S5 baseline charger (BQ25173 on V_BR, 135–165 mA) | +103 mA max | [C] |
| V6 | Charger sequencing | TPS61023 EN = CHG_ALLOW incl. ¬WIN and BRANCH_ON′: no overlap with WIN (796/947/1006 ms) or the U90 inrush; V_PRE capacitor ≈ 83 µC per enable | design |
| V7 | New always-on 3V3 load (outside U90; first second and every dark state) | **1.37 mW** (0.415 mA) | 4 comparator packages, REF35, INA186A3 90 µA max, latch + gate, NTC divider worst at 70 °C [S/C] |
| V8 | Cell-side draw (not line) | 4.6 µA always; + 6.7 µA dividers while 3V3 is up | [S/E] |
| V9 | Store reserve threshold | V_RES 1.06 V (S5 EDLC) → **2.68 V**; STORE_OK/BUF_LOW → UV1 TPS3840PL26 2.561–2.639 V; DU1 keyed to the latch Q (STORE_ON) | [C] |
| V10 | U94 TPS61021A → TPS63802 (VIN 1.3–5.5 V) behind Q_DA/Q_DB and the LM66100 | input range change | [S SLVSEU9D] |
| V11 | Store debit per enable (rev 9 §7: ≤ 20 mW × WIN max ≈ 20 mJ) | rule unchanged; the DU6 hang term 0.2223 J to be re-derived with the TPS63802 IQ | owner |
| V12 | Fault classes | all new V_BR loads are behind U90 and billed at I_OS max; a TPS61023/TPS63802 input short is a V_BR short; the TPS63802-reverse-into-the-cell path is now blocked (removed, not added) | [C] |

Also for rev 10: venting is **room-side only** through the right-wall slots (L-3), and the V-0 zone and E-M2 zones are layout constraints (§7).

## 10. Holds and open questions

**Holds:** H-STORE-LIFE (§3); **H-STORE-VENT** (§7.1, freeze-blocking); **H-STORE-SRC** (§8); H-SHIP-UN3508 (0.97 Wh > 0.3 Wh; shipping class [U]).

**Rulings applied:** L-1 single source with H-STORE-SRC; L-2 float 3.35 V and the η ≥ 0.85 release-blocking bench row; L-3 room-side venting; L-4 rev 10 owner; L-5 lithium review is the hw-reviewer's, external review is Stefan's call; unpowered chalet accepted as a limitation; 300 cd/m² cap; VH, slots and CL1 accepted as the basis; M-4 VEL13353 dropped.

**Lead**
- L-B (new, environment update): the cold-charge window against the 5 °C Should (§6): keep window A (Should met on carried charge only) or adopt window B pending Eaton E-3? Also: are RISE 2/4/12 K acceptable as [E] until TH2?
- L-A: E-M2 inner-layer GND allowed, or full-stack keepouts (§7.3)?

**UX**
- UX-A: Does "cut-off → 5 min restored ≤ 30 min" mean the firmware cut-off (7.1–8.8 min) or a hardware UV trip (23.5–48.4 min)? Does (a) ≤ 10 min apply below 25 °C (15 °C EOL: 11.9 min, line-limited)?
- UX-B: With window A there is no store charging in a room below about 7–8.5 °C (≈ 1.5–3.5 °C with window B); the UI runs line-only until it warms, and Settings › Power should say so.

**Mechanical**
- MECH-1: the web strength calculation for E-M1 (or the boss move to (+44.3, −35.6)).
- MECH-2: name the ABS-P absorber (V-0) and confirm its volume once E-6 answers.
- MECH-3: the slot area (122 mm² for the 4-slot set; UX allows V1 45 mm² or V3 115 mm²) against Eaton's vent flow once E-6 answers.

**Radar owner**
- RAD-1: confirm the radar routing avoids E-M2 zone (a).

**Firmware**
- FW-2 (BT1 top-off deferral), FW-4 (RX duty ≤ 20 % until V15 is declared), FW-OC1 (one re-arm after an OC trip), STORE_ARM only at a declared V5 with RESET_UV high, V5/V15 per NTC temperature, V15 at the CV taper, the INA-versus-ΔV/Δt plausibility check.

**Eaton FAE (sendable as is)**
> For HSH1840-3R8857-R:
> - E-1: capacitance fade and ESR growth versus float voltage (3.2–3.5 V) and temperature (25–45 °C);
> - E-2: long-term self-discharge, and the recommended storage voltage and temperature;
> - E-3 (now critical for the 5 °C Should): minimum charge temperature, and the allowed charge current at 0–10 °C cell temperature at up to 0.175 A, including small (< 0.1 A) currents;
> - E-4: whether a cell below 2.5 V may be recovered, and how;
> - E-5: minimum ESR, or the short-circuit current at 25 °C and 3.8 V, and the cell's behaviour on a sustained 6 A external short;
> - E-6 (H-STORE-VENT): written confirmation of the vent end, the clearance needed above the vent, the vent opening pressure and the electrolyte volume;
> - E-7 (H-STORE-SRC): lifecycle status and factory lead time for 500 / 5000 pieces.

**Schurter**
- S-1: UMT 250 3.15 A cold resistance minimum, and arcing behaviour at ≤ 4 V DC.

**TI**
- TI-1: LM66100 pulse current rating, and its reverse behaviour below IRCB.
- TI-2: INA186 input leakage when unpowered with the cell on its inputs.
- TI-3: authorised stock or TI-direct for BQ25173DSGR and REF35250QDBVR; the REF3125 datasheet (the PDF link returned 404).

**Electronics (mine)**
- EL-1: SPICE of the V_BR loop and the TPS61023/BQ25173 chain, and of the reverse trip timing.
- EL-3: stock alternates (§8).
- EL-7: BQ25173 IN abs max against the TPS61023 OVP.

## 11. Evidence and limits

- Calculation only, on builder.mi in Docker. No bench data, no SPICE, no schematic, no ERC/DRC.
- Life beyond Eaton's 1000 h endpoint is extrapolated; cold C and ESR between 25 and −25 °C are interpolated.
- The self-heating rise (2/4/12 K) is an [E] from mechanical's order-of-magnitude estimate; TH2 replaces it.
- η 0.85 is a bound. The 15 °C-room Must has 85 s of margin (35 s with ACT+H, 53 s with no rise credit).
- The REF3125 part of the ADC budget is [U] until the datasheet is read.
- Fuse clearing at ≤ 4 V and the minimum ESR are not published.
- Price and stock are a dated snapshot of listings, not quotes.
- **Bench gates for the prototype test plan** (each needs Stefan's approval and the lithium review):
  1. B-E1: TPS63802 η ≥ 0.85 at 2.6–3.4 V in, ≈ 0.72 W out (release-blocking, L-2);
  2. runtime at a 15 °C room, EOL-equivalent, with the cell temperature logged (the rise credit);
  3. V_BR loop stability;
  4. the UV, OV1, OV2, V_OK, PL24 and NTC trip points, both edges;
  5. OC fast, slow and reverse trip windows; latch behaviour; no auto-retry;
  6. B-F1: fuse clearing time on a cell short (fixture under the lithium review);
  7. B-F2: the cold aged short at node N (behaviour and cell temperature);
  8. B-N1: NTC versus a thermocouple (§7.5);
  9. self-heating validation with the slots open (UX condition): cell rise dark-idle and awake, against RISE 2/4/12 K;
  10. charge acceptance in a 5 °C room (window A blocks, window B charges), only after E-3.
