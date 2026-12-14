# Energy-store upsizing study (issue #9), round 5

Status: **planning study. Calculated, not measured.** No contract edits. This revision closes the round-4 review (#9 7714070377, findings F1–F6) under the lead's rulings (#9 7714082773). The main change: the discrete protection chain of rounds 3–4 is replaced by a **standard single-cell protection IC (ABLIC S-82A1ABT-I6T1U) driving a back-to-back N-FET pair (TI CSD83325L)**. The fuse stays, resized to 1.6 A against the IC's short response, and the hardwired NTC cold/hot inhibit stays on the charge FET.

Author: hw-electronics (claude-opus-5.5), 2026-12-14, 14:45 Pacific.

**Safety scope.** The HSH1840 is a lithium-ion capacitor (LIC), a lithium-class cell. This study is design input for the hw-reviewer's lithium review; it does not claim the circuit is safe. There is no schematic, no SPICE and no ERC/DRC. Everything below is calculation from datasheets.

**Branch.** `study/store-upsize`, branched in round 1 from `origin/hw/cr3-radar` @ 22e04ba; references merged in as documents only. Contract rev 9 is in progress on `hw/cr3-radar`; §10 gives the rev 10 inputs (owner: the H-VA-FAULT agent).

**Model and runs.**
- `hardware/power/store_upsize.py` (v5, stdlib, imports `buffer.py` and `envelope.py`) writes `store_upsize.out.md`. Every number below comes from it unless tagged otherwise. To reproduce: `cd hardware/power && python store_upsize.py > store_upsize.out.md`.
- `hardware/power/store_prices.py` (network: findchips + octopart, exact MPN) writes `store_prices.json` / `.out.md`. Fetched 2026-12-14 14:30 Pacific.
- Both ran on **builder.mi** in Docker `python:3.12-slim`: containers `elec-store-prices6` and `elec-store-model`, both exit 0, both removed (no `elec-store-*` container left). sha256: `store_upsize.py` 668ae994233b…, `store_upsize.out.md` 94d00f14ce04…, `store_prices.json` b6ed04950c86…. The committed files are the builder outputs, copied back unchanged.

**Tags.** **[S]** sourced (primary datasheet; distributor listing for stock and price); **[C]** calculated; **[E]** engineering estimate or design choice; **[U]** unverified.

## 0. Verdict and finding map

Basis: one HSH1840-3R8857-R at a 3.35 V float, end of life (EOL), active-touch load (ACT), 1.232 W set point, η 0.85, 300 cd/m² cap, **no self-heating credit** unless stated.

| Requirement | Result | |
|---|---|---|
| **Must:** ≥ 15 min + 60 s at a 15–25 °C room | 15 °C room **16.2 min (+75 s)**; 25 °C room **19.8 min (+290 s)** | ✓ by design (no rise, no BT1 overlap) |
| Must, FW-5 failed (BT1 recharge overlaps) | 15.4 min (+26 s) | information only (not a Must state) |
| Must at η 0.80 | 15.0 min (+1 s) | bench gate B-E1 stays release-blocking |
| **Should:** ≥ 10 min at a 5 °C room | 12.2 min (+135 s) | ✓ on carried-over charge (§7.4) |
| UX: degraded reserve ≥ 60 s at 40 cd/m² | 138–185 s (0–25 °C room) | ✓ |
| UX: 400 cd/m² (stated, not a store state) | 11.4 min (15 °C room), 14.2 min (25 °C room) | stated |
| UX (a): session end → 5 min ≤ 10 min, 15 and 25 °C rooms | worst 9.6 min (15 °C room, EOL, D = 10 %) | ✓ with FW-4 D ≤ 10 % |
| UX (b): session end → 15 min ≤ 60 min | worst 40.5 min | ✓ |
| Ruling: cut-off → 5 min ≤ 45 min | worst 41.6 min (15 °C room, new cell, D = 10 %) | ✓ |
| Option B charging at 5 °C | **not guaranteed by tolerance** (worst rising edge 5.57 °C); Should met on carried-over charge | stated, as ruled |

| Finding | Closure | Where |
|---|---|---|
| **F1** reverse trip / backfeed | No reverse detector any more. Every current into the cell passes the IC's charge FET and sense resistor: OCV ≤ 3.783 V for any source and any converter mode, including pre-bias and supply loss; charge-OC trip ≤ 16 ms above 1.32 A. Normal charge (≤ 192 mA) is 5.8× below the charge-OC minimum, so it cannot be mistaken for a fault. V12 says "bounded", not "removed". | §4, §5.1, §10 |
| **F2** UV filter and excursion, PL24, permit tracing | The UV filter, PL24 and V_OK are retired. Firmware V_END keeps the true terminal ≥ 2.500 V; the IC's VDL (2.340–2.455 V) is the hardware backstop, never pre-empting firmware (+45 mV). The fault-path excursion is bounded (≤ 128 ms) and sent to Eaton (E-8). The permits are traced through every failure in §4.5. | §4.3, §4.5, §5.2 |
| **F3** short containment, minimum loop R, timings | Available-current bound with zero cell ESR: 116 A < 200 A breaking. Found that at EOL the IC's own VDD can collapse below its 1.5 V minimum during a short: added a backup short trip (BST), so every case 0–25 °C is protected. The sub-trip energy is bounded and there is no retry. Faults ahead of the sense point are handled by construction rules. | §6 |
| **F4** recharge, (a) at 15 °C, Option B, V15 without taper | R_ISET 1.91 k → 1.74 k; D ≤ 10 % until V15; V15 is declared from rest OCV or after a 180 s top-off, never from current taper. Every target passes at 15 and 25 °C rooms. Option B statement made. | §7 |
| **F5** mechanical/UX acceptance, V11, V12 | Acceptance conditions carried into §8.6 for mechanical and UX; V11 is now max-based (0.25 mJ per enable); V12 says "bounded, not removed". | §8, §10 |
| **F6** fallback figure | The "11 min" for 2 × HV1840 was on the legacy 0.251 W basis. On the active-touch basis it is ≈ 4.3 min (round 2), and it is not a qualified fallback. The fallback is a second LIC source under H-STORE-SRC. | §9 |

**Round-5 changes that move numbers:**
1. **Discharge path** = R3 33 mΩ + CSD83325L pair + fuse (max, hot) + copper = **264 mΩ** at V_RES (round 4: 298–333 mΩ with the LM66100).
2. **FW-5:** the BT1 recharge never overlaps a store discharge. ACT+H is no longer a Must state; this alone recovers the ≥ 60 s the ruling asked for.
3. **V_RES 2.56 V, V_END 2.516 V set** (round 4: 2.68 V). The lower floor is allowed because the IC (VDL max 2.455 V) is the backstop, not a UV supervisor at 2.6 V.
4. **R_ISET 1.74 kΩ** (154/172/192 mA); the V_BR loop limits it where the line cannot supply it.
5. **Fuse 1.6 A** (was 3.15 A), so the band that a shorted FET1 leaves uncleared stays inside the cell's 4.25 A continuous rating.

## 1. Load envelope

From `out.md` §1. The radar is on VBUCK and never on the store.

| Term | W | Source |
|---|---|---|
| ACT at VBUCK (REST awake without the 2 % TX term + FW-TX1 radio 0.4427 + radar AWAKE share) | 1.0977 | [C] contract rev 9 |
| LED at the 300 cd/m² store cap (78 mA), driver input | 0.639 | [C] (400 cd/m²: 0.852; 40 cd/m²: 0.085) |
| **Store at the converter input, 1.232 W set point, η 0.85** | **0.7186** | [C]; 647 J per 15 min |
| ACT+H (BT1 recharge 0.176 W overlapping; FW-5 failed) | 0.7518 | [C], information only |

**FW-5 (round 5).** The BT1 recharge never runs while the store discharges: it is gated by ¬DISCH in hardware and in firmware. If BT1 is NOT_READY when the screen wakes, the session runs line-only (dimmed, "Saving power") until BT1 is READY. A TX burst adds 1.146 W at the store for ≤ 10 ms.

## 2. Runtime at EOL

EOL = C min × 0.7, ESR max × 2 [S ELX1491]. Cold factors are log-linear between Eaton's 25 °C and −25 °C rows [S; U in between]. Minutes run from the float minimum (less the relaxation allowance) to the earliest V_RES stop, measured on the burst-minimum terminal. Extract of `out.md` §3:

| Float | Room °C | C F | ESR Ω | **min, no rise** | margin | reserve s (40 cd/m²) | +2 K | 400 cd/m² | η 0.80 | breakeven η | ACT+H |
|---|---|---|---|---|---|---|---|---|---|---|---|
| **3.35 V** | 25 | 476 | 0.140 | **19.8** ✓ | +290 s | 185 | 19.8 | 14.2 | 18.4 | 0.675 | 18.9 |
| **3.35 V** | **15** | 428 | 0.222 | **16.2** ✓ | **+75 s** | 166 | 17.0 | 11.4 | 15.0 | 0.799 | 15.4 |
| **3.35 V** | 5 | 381 | 0.352 | **12.2** (Should ✓) | +135 s vs 600 | 148 | 13.1 | 8.3 | 11.2 | 0.976 | 11.6 |
| 3.35 V | 0 (info) | 357 | 0.443 | 10.1 | | 138 | 11.0 | 6.6 | 9.1 | 1.000 | 9.5 |
| 3.30 V | 15 | 428 | 0.222 | 14.7 ✗ | −18 s | 166 | 15.4 | 10.3 | 13.6 | 0.863 | 13.9 |
| 3.40 V | 15 | 428 | 0.222 | 17.8 ✓ | +170 s | 166 | 18.6 | 12.6 | 16.5 | 0.744 | 16.9 |

- **Margin by design.** The +75 s at the Must corner uses no rise credit, no BT1 overlap and the worst-case η 0.85 bound. The ruling's alternative (a 3.40 V float, +170 s) is kept in reserve pending Eaton E-1; it is not needed.
- **Declared full.** A fast-reading unit can declare V15 at a true OCV of 3.252 V. From there the Must corner would give 14.7 min (−15 s), so firmware keeps charging for 180 s after the estimate first reaches 3.252 V. With the minimum guaranteed current (96–112 mA) that brings the OCV to ≥ 3.285 V and the runtime to **15.8 min (+46 s)** at the 15 °C room, 19.3 min at 25 °C (`out.md` §3).
- **Cold-inhibited discharge.** While the NTC holds the charge FET off (cell ≤ 5.57 °C), discharge runs through its body diode (0.8 V [E]): 7.0 min at a 5 °C cell and 5.2 min at 0 °C. This happens only in a 0 °C room, or in a 5 °C room with no self-heating. The 10 min Should assumes the charge FET is on; at a steady 5 °C cell with no rise it is not met in that state. This is question **L-C** (§11).
- **Self-heating checks.** Cell maximum = 25 °C room + 12 K = 37 °C: +11.5 K to the NTC hot edge minimum (48.53 °C), +33 K to Eaton's 70 °C. The IC's accuracy table covers −20…+60 °C.

## 3. Life (hold H-STORE-LIFE)

Unchanged from round 4 (`out.md` §4). Eaton publishes only the 1000 h endpoint (3.8 V, 70 °C, ΔC ≤ 30 %, ESR ≤ 200 %) [S ELX1491]. The extrapolation (×2 per 10 °C; ×2 per k volts below 3.8 V) is a sensitivity, not an assurance. At 3.35 V and a 29 °C cell (25 °C room + 4 K): **7.5 y** central, 4.6 y weak-voltage, 2.0 y floor (no voltage benefit). Closing the hold needs Eaton data (E-1) or an accelerated test, and TH2 for the rise.

## 4. Protection design (F1, F2; lead ruling: IC + FET pair)

### 4.1 Block diagram

```
 V_BR ──[TPS61023 boost, EN = firmware ∧ ¬DISCH]── V_PRE 3.659–3.901 V
                                                      │
                                  [BQ25173 linear CC/CV, ISET 1.74 kΩ (154/172/192 mA), float 3.310–3.390 V;
                                   /CE: 100 kΩ pull-up to V_BR (off by default) + firmware GPIO; V_BR loop limits I_CHG]
                                                      │
 V_BR ◄──[TPS63802 buck-boost, VIN 1.3–5.5 V, EN = firmware DISCH]──┐
                                                      │             │
                                                   CELL+ (fused) ───┴── firmware ADC (Kelvin, ≥ 100 kΩ at the pad)
                                                      │
                                       F1 Schurter UMT 250 T 1.6 A (3403.0168.xx), on the cell + pad
                                                      │
                                          ┌───── HSH1840-3R8857-R ─────┐   NTC (B57861S0103F040) on the can, V-0 gap pad
                                          │ cell+ (unfused, ≤ 5 mm)     │
                                          │ cell−                       │
                                          └──────────┬──────────────────┘
                                                     │  VSS (Kelvin)
      S-82A1ABT-I6T1U: VDD ← R1 1 kΩ / C1 1 µF from cell+ ; VSS = cell− ; VM ← R2 470 Ω from EB−
                                                     │
                                        R3 33 mΩ 1 % (WSL2512R0330FEA)   (cell−/R3/VSS island, §4.6)
                                                     │
                       FET1 (DO) ── CSD83325L common-drain pair ── FET2 (CO)
                        ▲ gate: IC DO via R_DO 2.2 kΩ                 ▲ gate: IC CO via R_G 100 kΩ
                        │ Q_K (DMN2041L-7) pulls to VSS on BST        │ Q_OV pulls to EB− when NTC out of window
                        │                                             │   or 3V3 missing while V_BR is up
                 BST: TLV7031 (VCC from cell+ via D_B RB751S40,       NTC window B: TLV7042 (cold 4.3 °C nom,
                 10 µF C_B; IN+ = VM via 10 kΩ/1 nF;                  edges 3.01–5.57 °C; hot 50.2 °C nom)
                 IN− = k·V_B, 10 MΩ/750 kΩ)                            → Q_INV → BLOCK → Q_OV
                                                     │
                                                 EB− = board GND
```

Gate pull-downs: 10 MΩ gate–source on each FET [E], so a dead IC leaves both FETs off (store disconnected, safe direction). They add ≤ 0.7 µA from the cell while the FETs are on; that is not in the model's 11.0 µA and is < 1 % of the 70 µA cell-leakage bound used for storage.

### 4.2 Parts and thresholds

S-82A1ABT-I6T1U [S ABLIC S-82A1A Rev.2.4_00 Tables 2, 4, 6 (−20…+60 °C, design-guaranteed), 13; product row confirmed: VCU 3.750, VCL 3.600, VDL 2.400, VDU 2.600, VDIOV1 0.040, VSHORT 0.060, VCIOV −0.040 V]. Currents = threshold / R3 (R3 33 mΩ ±1.3 % with TCR). From `out.md` §2:

| Item | Nominal | Range | Requirement | Result |
|---|---|---|---|---|
| Float (BQ25173 VREG) | 3.350 V | 3.310–3.390 V | < VCL min | OK (+145 mV to VCL min, +325 mV to VCU min) |
| VCU overcharge detect (CO off after 0.55–2.0 s) | 3.750 V | 3.715–3.777 V | < 3.8 V rated | OK (23 mV) |
| VCL overcharge release | 3.600 V | 3.535–3.657 V | > float max | OK |
| VDL overdischarge detect (DO off after 35–128 ms, then power-down) | 2.400 V | 2.340–2.455 V | ≥ 2.2 V; < firmware V_END true minimum 2.500 V | OK (+140 / +45 mV) |
| VDU release without a charger | 2.600 V | 2.490–2.705 V | with a charger (VM ≤ 0) it releases at VDL | info |
| Discharge OC VDIOV1 (35–128 ms) | 40 mV | 1.107–1.320 A | > normal maximum 0.901 A | OK (+23 %) |
| Load short VSHORT (154–560 µs) | 60 mV | 1.197–2.456 A | — | §6 |
| Charge OC VCIOV (4.4–16 ms) | −40 mV | 1.107–1.320 A | > charger max 192 mA | OK (×5.8) |
| 0 V charge inhibit | — | 0.7–1.7 V | hardware refuses charge below it | info |
| CSD83325L VGS(th) | 1.0 V | 0.7–1.4 V | ≤ VDL | OK |

The datasheet's delay times can be changed by ABLIC within Table 5's range; the standard ones are used.

**Deviations from ABLIC's connection example** (ABLIC notes that other circuits are unconfirmed): R_DO 2.2 kΩ in series with DO, so that Q_K can override the gate; and the NTC's Q_OV on the CO gate behind R_G 100 kΩ. Both are question **A-1** to ABLIC. R1 and C1 are at the datasheet maxima (R1 270 Ω–1 kΩ, C1 0.068–1 µF) to give the longest VDD hold-up in a short (§6).

### 4.3 Firmware levels (F2)

- **V_END** (end of the degraded reserve): set 2.516 V on the burst-minimum ADC reading → true terminal **≥ 2.500 V including TX bursts**, ≤ 2.533 V. Below V_END firmware disables the TPS63802 (EN) and the UI runs line-only. In normal service the cell never goes below the 2.5 V rated working voltage, and the IC never pre-empts firmware.
- **V_RES** (end of the counted session): set **2.56 V**, the lowest 10 mV step whose reserve to the latest V_END stop is ≥ 60 s and ≥ 0.779 J at 40 cd/m², EOL, cells 25/15/5 °C with no rise.
- **ADC budget** ±0.65 % (round 4, unchanged).
- **FW-LOW:** below 2.2 V OCV firmware refuses charge (/CE high) and shows the store-service message ("Backup power cell needs service · Heating and cooling still work"), pending Eaton E-7b.
- **FW-OC2:** after an unexplained discharge (OCV falling by > 20 mV/h with DISCH off) firmware refuses charge and flags store service.
- **FW-NTC:** firmware reads the NTC by ADC and holds /CE high outside window B. This is a second, independent cold/hot block behind the hardware one.
- Hysteresis needs no hardware: the IC's VDL→VDU and VCU→VCL gaps are its own; firmware declarations are one-way (V5, V15), with re-entry only on a new session.

### 4.4 Retired parts (lead ruling)

Retired from round 4: INA186A3 and its three comparator channels (OC fast, OC slow, reverse); REF35250; LM66100; DMP1022UFDF pairs Q_CI and Q_DA/Q_DB; TPS3840 UV1, UV2, OV1, OV2, PL24 and V_OK; SN74LVC1G74 latch; TPS22918; the UV RC filter. Their rows stay in the sourcing table (§9) as history; they are not in the design. The TLV7042 stays (now used only for the NTC window). TPS61023 and BQ25173 stay as the charger chain.

### 4.5 Permit tracing (F2)

**Charge permit.** Charge flows only if all of: V_BR up (every charge source is the TPS61023, which runs from V_BR); TPS61023 EN (firmware, ¬DISCH); BQ25173 /CE low (firmware; the pull-up to V_BR means "off" by default); IC CO high (VCL/VCU, charge OC, 0 V inhibit); Q_OV off (NTC in window B and 3V3 up). Two of these are hardware-only (IC CO, Q_OV) and one of them is cell-powered (IC CO).

**Discharge permit.** The cell supplies the TPS63802 only if IC DO is high (VDL, discharge OC, short), Q_K is off (BST) and firmware enables the converter (V_END).

| Condition | Charge | Discharge | Basis |
|---|---|---|---|
| Power-up, firmware not running | off (/CE pulled up to V_BR; TPS61023 EN low) | TPS63802 EN low until firmware | design |
| 3V3 lost, V_BR up | off (Q_OV blocks FET2; /CE pulled up) | TPS63802 EN default low | design |
| V_BR lost | no source | firmware, if alive on BT1 | design |
| Firmware hung with /CE low | IC CO and NTC still block; charge stops at CV float or VCU | IC VDL stops it; TPS63802 stays on until VDL | §5.2 |
| IC dead / VDD open | both FETs off via 10 MΩ pull-downs: store lost, safe | off | design |
| FET2 shorted | IC charge OV/OC protection lost; BQ25173 CV and firmware remain; cold block falls back to FW-NTC on /CE | unaffected | FMEA |
| FET1 shorted | unaffected | IC VDL/OC/short lost; firmware V_END, BST (also on FET1, lost), fuse | §6.4 |
| NTC open or shorted | out of window → blocked | unaffected | window comparator |
| BST stuck high | — | FET1 held off: store lost, safe | design |
| BST dead | — | IC primary remains; coverage lost only at EOL low-cell shorts | B-S1 |
| Cell < 0.7–1.7 V | IC refuses (0 V inhibit); FW-LOW refuses below 2.2 V | — | [S] |

**Low-cell restart.** Overdischarge state: DO off and the IC in power-down. With the charger on, VM goes ≤ 0 and the IC charges through FET1's body diode until VDL, then turns DO on. Headroom: V_PRE min − (VDL max + 0.8 V) = 0.404 V ≥ the BQ25173 dropout of 0.278 V; body-diode dissipation ≤ 153 mW. Between 2.2 V and VDL the restart needs no firmware action beyond /CE. Below 2.2 V firmware refuses (FW-LOW).

### 4.6 Construction rules (layout) [E]

Shorts between the fused cell+ net and the cell−/R3 island do not pass R3, so the IC cannot see them. Only the fuse and the layout protect against them. Available current with the Eaton ESR minimum [E]: 3.777 V / 35 mΩ ≈ 108 A < 200 A breaking [C on E; E-5].
- **C-1:** fuse on the cell + pad, with ≤ 5 mm of copper between the cell lead and the fuse.
- **C-2:** no other net within 1 mm of the unfused cell+ copper, on either face, and no vias in it. The ADC and BST taps on cell+ start with ≥ 100 kΩ (ADC) or the D_B diode, placed at the pad.
- **C-3:** the cell−, R3 and FET1 source form one island ≤ 10 × 10 mm. The fused cell+ net does not run beside it; there is a 1 mm keepout between the two on every layer. The IC VSS and VM sense lines are Kelvin at R3.
- **C-4:** cell leads are clinched and soldered (no sockets); no test points on unfused copper. Test points TP_CELL+ (fused) and TP_CELL− (behind R3) go through 1 kΩ.
- **C-5:** conformal coat on the island [E]; bench B-F2 checks the hard-short case.

### 4.7 FMEA (failure → mitigation)

| # | Element / failure | Effect | Mitigation | Residual / detection |
|---|---|---|---|---|
| 1 | Charger CV high, BQ25173 pass short, or converter reverse-feeds | cell over-voltage | IC VCU → CO off ≤ 2.0 s; OCV ≤ 3.783 V; charge OC ≤ 16 ms | double fault (+ FET2 short): V_PRE max 3.901 V < 4.35 V surge [S] |
| 2 | Charging cold or hot | plating / damage | NTC window B → Q_OV on FET2; FW-NTC on /CE | E-3 sets the window (freeze-blocking) |
| 3 | Firmware fails to stop discharge | deep discharge | IC VDL backstop (35–128 ms) | excursion below 2.2 V ≤ 128 ms, E-8 |
| 4 | Load fault 1.1–1.3 A | heat | IC discharge OC ≤ 128 ms, no retry | — |
| 5 | Sub-trip load fault < 1.107 A | ≤ 4.48 W, ≤ 3069 J | IC VDL ends it in ≥ 14 min; no retry; FW-OC2 | one discharge, §6.5 |
| 6 | Board short, IC alive | high current | IC short trip ≤ 560 µs | — |
| 7 | Board short, IC VDD collapsed (EOL, low cell) | IC cannot act | BST ≤ 30 µs [E] | B-S1; A-1 |
| 8 | FET1 shorted + load fault | uncontrolled discharge | fuse ≥ 3.2 A ≤ 120 s | 1.6–3.2 A uncleared but inside the 4.25 A cell rating; cell drains (E-8) |
| 9 | Short ahead of R3 (cell+ to the cell− island) | IC blind | construction C-1…C-5; fuse 200 A breaking | ≈ 108 A with ESR min [E] |
| 10 | Short on unfused cell+ | cell-limited | construction C-1, C-2, C-4 | cell's own rating (E-5) |
| 11 | FET pulse above ISM 52 A | FET fails short (→ #8) or open (store lost) | the fuse covers the short case | TI-2 |
| 12 | NTC detached | reads the board, not the can | V-0 gap pad, B-N1 | lag ≤ 2 K allowance |
| 13 | Long storage unpowered | deep discharge | IC disconnects at VDL; board 3.9 µA after the trip | §7.5; ship at 3.0 V, E-2 |

## 5. Charge side and discharge excursion

### 5.1 Backfeed bound (F1)

From `out.md` §6a. Every current into the cell passes FET2 and R3. The IC stops it at VCU max 3.777 V after ≤ tCU 2.0 s. At any current up to the charge-OC maximum of 1.320 A the overshoot is ≤ 1.320 A × 2.0 s / 476 F = 5.5 mV, so **OCV ≤ 3.783 V < 3.8 V** [C]. Above 1.320 A the charge-OC trip opens FET2 in ≤ 16 ms (< 0.1 mV more). Sub-trip and supra-trip reverse charge are both bounded **without knowing which converter drives it**, including pre-bias and supply loss. A persistent fault re-trips at VCL (3.535–3.657 V) and is bounded the same way each cycle. Outside the NTC window there is no charge at all. Normal charge (≤ 192 mA) never reaches the charge-OC minimum (1.107 A), so no detector has to tell normal charge from a fault: the round-4 R-1 conflict has gone.

### 5.2 Discharge-side excursion (F2)

Normal maximum store current: ACT, 300 cd/m², η 0.80, at the 2.50 V terminal: 0.347 A + burst 0.554 A = **0.901 A** (OC min 1.107 A, +23 %). If firmware fails, the IC opens DO ≤ 128 ms after the cell reaches VDL. The worst case is an OCV just above VDL min 2.340 V with the full load stepping on (`out.md` §6b):

| Load | Cell | Terminal min V | vs 2.2 V | Duration |
|---|---|---|---|---|
| normal max 0.901 A | EOL 25 °C | 2.214 | +0.014 | ≤ 128 ms |
| normal max | EOL 15 °C | 2.140 | −0.060 | ≤ 128 ms |
| normal max | EOL 5 °C | 2.023 | −0.177 | ≤ 128 ms |
| sub-trip fault ≤ 1.320 A | EOL 25 °C | 2.155 | −0.045 | ≤ 128 ms |
| sub-trip fault | EOL 15 °C | 2.047 | −0.153 | ≤ 128 ms |
| sub-trip fault | EOL 5 °C | 1.876 | −0.324 | ≤ 128 ms |

The OCV stays ≥ ≈ 2.340 V. This is a firmware-failure path only. Whether Eaton's 2.2 V minimum applies to OCV or to the loaded terminal, and whether loaded excursions below it of ≤ 128 ms are acceptable, is question **E-8**. If Eaton says no, the option is an IC variant with a higher VDL (ABLIC offers variants beyond the listed ones on request [S datasheet remark]), at the cost of reserve.

## 6. Short circuit and fuse (F3)

### 6.1 Fuse

Schurter UMT 250 T **1.6 A** (3403.0168.24 tape and reel; .11 bulk): melting I²t 5.89 A²s; breaking **200 A @ 63 VDC (UL)**, 100 A @ 125 VDC (IEC); pre-arcing 1.25 In ≥ 60 min, 2 In ≤ 120 s, 10 In ≤ 100 ms; drop at In typ 124 mV, max 300 mV [S Schurter UMT 250 datasheet]. Cold minimum resistance 39 mΩ [E, 0.5 × typ; S-1]. Normal maximum current 0.901 A = 56 % of In; temperature derating per the Schurter curve [U, confirm at layout].

### 6.2 Available current and minimum loop

Every board-side short (cell+ to GND/EB−) returns through R3, so the IC sees it. Minimum loop outside the cell: R3 min 32.6 + FET pair 7 [E] + fuse cold 39 [E] + copper 5 = **84 mΩ**. Available-current bound, taking the cell ESR, fuse and FET as zero at VCU max: 3.777 / 32.6 mΩ = **116 A < 200 A breaking** [C]. Let-through at that bound for 1.03 ms is 13.8 A²s (the fuse may melt: safe direction).

### 6.3 The IC's own supply in a short (new finding) and the BST

During a short the cell terminal collapses to I × R_ext, and the IC's VDD follows through R1·C1 (τ ≥ 0.69 ms). The IC must stay at or above its 1.5 V minimum operating voltage until DO is low (≤ tSHORT max 560 µs). FET1's turn-off then reinforces itself (falling current raises the terminal). Extract of `out.md` §6c:

| Cell | Cell V | I short A | VDD at 560 µs V | IC alive? | BST trips above A | protected? |
|---|---|---|---|---|---|---|
| new, ESR min [E] | 3.390 | 28.6 | 2.84 | yes | 6.11 | ✓ |
| EOL 25 °C | 2.340 | 10.5 | 1.53 | yes | 4.23 | ✓ |
| EOL 15 °C | 2.500 | 8.2 | 1.49 | **no** | 4.51 | ✓ (BST) |
| EOL 15 °C | 2.340 | 7.7 | 1.40 | **no** | 4.23 | ✓ (BST) |
| EOL 5 °C | 2.500 | 5.7 | 1.38 | **no** | 4.51 | ✓ (BST) |
| EOL 0 °C | 2.340 | 4.4 | 1.25 | **no** | 4.23 | ✓ (BST) |

**The IC supply alone does not hold at EOL ≤ 15 °C with a low cell.** ABLIC does not say what DO does when VDD drops below 1.5 V (A-1). The **backup short trip (BST)** covers it:
- TLV7031 push-pull comparator [S SLVSE13J: VIO ±8 mV, ICC ≤ 0.9 µA, supply 1.6–6.5 V, inputs tolerate 7 V at any VCC]. It runs from the cell through Schottky D_B onto a 10 µF hold capacitor C_B, referenced to cell− (VSS), so C_B keeps it alive when the terminal collapses.
- IN+ = VM (EB−) through 10 kΩ / 1 nF; IN− = k × V_B (10 MΩ / 750 kΩ, k 0.0685–0.0711).
- The output drives Q_K (DMN2041L-7), which pulls FET1's gate to VSS; the IC's DO reaches the gate through R_DO 2.2 kΩ.
- It latches by itself while a short or load holds EB− up, and releases when the charger drives VM negative, the same release rule as the IC.
- Response: filter 10 µs + tPHL 3 µs typ (no max published [U]) + Q_K ≤ 1 µs ≈ **≤ 30 µs [E]**.
- **Nuisance margin:** lowest threshold (cell at VDL min, low V_B) **128 mV** against VM at the discharge-OC maximum 1.320 A of 110 mV (+19 mV) and at the normal maximum of 75 mV.
- Cost ≈ $0.75 at qty 1, 1.2 µA from the cell. If ABLIC confirms (A-1) that DO is held low below 1.5 V, BST can become DNP after bench B-S1.

FET pulse: ISM 52 A [S] covers the ESR-minimum case (28.6 A); above ISM is [U] (TI-2). A FET that fails short leaves the fuse (§6.4); one that fails open loses the store (safe).

### 6.4 Second fault: FET1 shorted

| Fault current | × In | Pre-arc (UMT 250 T) [S] | Cell rating [S] |
|---|---|---|---|
| 1.3–2.0 A | 0.81–1.25 | none guaranteed | ≤ 4.25 A continuous |
| 3.2 A | 2.0 | ≤ 120 s | ≤ 4.25 A continuous |
| 6.4 A | 4.0 | ≤ 120 s | 28 A for 3 s |
| 16 A | 10 | ≤ 100 ms | 28 A for 3 s |

With FET1 shorted, 1.6–3.2 A is uncleared but inside the cell's continuous rating; the cell then drains to empty (E-8). This is a second fault only.

### 6.5 Sub-trip faults

Below the discharge-OC minimum (1.107 A), power into the fault is ≤ 4.48 W and energy ≤ one discharge to VDL (≤ 3069 J over ≥ 14 min). The IC then opens DO and powers down. It releases only when a charger is connected **and** the load has gone (VM ≤ 0.8 × VDD), so a persistent fault does not retry. Firmware also refuses to recharge after an unexplained discharge (FW-OC2). The charge feed during a fault: the charger runs only with /CE low and firmware alive; a sub-trip fault on the charge side is bounded by §5.1.

## 7. Recharge (F4)

### 7.1 Charger

The chain is V_BR → TPS61023 (V_PRE 3.659–3.901 V) → BQ25173 → fuse → cell+, returning through FET2/FET1/R3. Charge-path resistance is 256 mΩ. Headroom at float is 0.268 V ≥ 0.255 V. **R_ISET 1.74 kΩ → 154/172/192 mA** [C, K_ISET 270/300/330, S SLUSDY6]. At the maximum the branch asks 0.2671 A at V_BR 3.30 V against 0.2228 A available (DK, 1.232 W); the V_BR loop limits it (SPICE item EL-1). Charge duty is 58/60: a 2 s rest per minute for a rest-OCV reading, only while the estimate is within 50 mV of a pending threshold.

Guaranteed current at the 1.232 W set point (`out.md` §5): DK 154 mA, with BT1 hold-up 121 mA; dark RX at D = 0 %: 149 / 112 mA; at D = 20 %: 133 / 96 mA.

### 7.2 Declarations (V15 without current taper)

Firmware declares only from a **rest OCV**: est = reading/(1 + 0.65 %) − RELAX ≤ true OCV. The thresholds are the lower of the fixed table (the maximum over EOL and new-max, which covers every cell in between) and the in-situ value (C estimate −10 %). **No current threshold is used**, so a line-limited low current can never declare V15. Where V15_fw is above what the slowest unit can read at float (3.252 V), V15 is declared after **180 s of further charging** once the estimate reaches 3.252 V; §2 shows that restores ≥ 15 min (+46 s).

| Cell °C | table V5 / V15 | V15 rule |
|---|---|---|
| 25 | 2.849 / 3.160 | 3.160 |
| 15 | 2.922 / 3.260 | 3.252 + 180 s |
| 5 | 3.028 / 3.397 | 3.252 + 180 s |

### 7.3 Sequences

Targets: (a) end of a 15 min session → V5 ≤ 10 min; (b) → V15 ≤ 60 min; (c) firmware cut-off → V5 ≤ 45 min (ruling; dimmed line-only UI with "Saving power" meanwhile). Scored at cell = room and room + 2 K, EOL and new-max, at 15 and 25 °C rooms. Worst rows (`out.md` §5c):

| D (dark RX until V15) | (a) worst | (b) worst | (c) worst | IC-trip → V5 (fault path, info) | Pass |
|---|---|---|---|---|---|
| 0 % | 9.1 (15 °C EOL) | 38.6 | 39.4 (15 °C new-max) | 30.2–55.9 | ✓ |
| **10 %** | **9.6** | **40.5** | **41.6** | 31.4–59.0 | **✓** |
| 20 % | 10.1 ✗ | 42.7 | 44.0 | 33.3–62.4 | ✗ |
| 30 % | 10.8 ✗ | 45.2 | 46.8 ✗ | 35.4–66.3 | ✗ |

**FW-4: dark RX duty ≤ 10 % until V15 is declared.** This is the bound for firmware (round 4 used 20 %). A new cell finishes the session above V5 (OCV 3.07–3.10 V), so (a) and (b) are 0 for it; (c) is longest for a new cell because there is more capacity to refill.

### 7.4 Option B at 5 °C (ruling question)

| Room °C | Rise K | Cell °C | Window B charging | cut-off → V5 min |
|---|---|---|---|---|
| 5 | 0 | 5 | **blocked** | ∞ |
| 5 | 2 | 7 | enabled | 25.6 |
| 5 | 4 | 9 | enabled | 25.1 |
| 0 | 2–4 | 2–4 | blocked | ∞ |

Window B charges only above its worst rising edge, 5.57 °C. In a steady 5 °C room that needs ≥ 0.57 K of powered self-heating, which is inside the ruled 2 K minimum but is an estimate until TH2. **Statement: Option B does not guarantee charging at 5 °C by tolerance alone. With no rise credit, the 10 min Should is met on carried-over charge** (charge stored while the room was warmer; self-discharge in §7.5). As ruled, this is accepted. A store that reaches a steady 5 °C room empty stays empty until the cell warms above 5.57 °C; meanwhile the UI runs line-only and Settings › Power says so (UX-B).

### 7.5 Storage, unpowered

Cell leakage bound 70 µA [S, 72 h value used as a bound]. Board load 11.0 µA above VDL (IC 5 + BQ25173 0.8 + TPS63802 0.6 + dividers 3.4 [E] + BST 1.2); 3.9 µA after the IC trip.

| Start | → VDL min, days (new / EOL) | then → 2.2 V (new / EOL) |
|---|---|---|
| float min 3.310 V | 94 / 66 | +15 / +10 |
| shipped at 3.0 V | 64 / 45 | +15 / +10 |
| firmware cut-off 2.500 V | 16 / 11 | +15 / +10 |

Policy for the lithium review: ship isolated at ≈ 3.0 V with an install-by date of 45 days, until Eaton answers E-2. Below 2.2 V firmware refuses to charge and asks for service (E-7b). Below 0.7–1.7 V the IC refuses as well.

## 8. Vent, gas path and layout rules (H-STORE-VENT)

### 8.1 Basis (mechanical #9 7713123966 and the lead's ruling, unchanged)
- **Vent end:** −y (bottom, opposite the leads), from a representative photo only. **H-STORE-VENT** (freeze-blocking): Eaton must confirm in writing the vent end, the clearance, the opening pressure, the flow and the electrolyte volume (E-6). If the lead end vents, the HSH1840 goes back to the lead.
- **Room-side venting only:** never into the wall cavity; away from the terminals, the board and the panel.
- **Vent hood VH:** AISI 304, 0.3 mm, on plate pins, heat-staked, no adhesive. End wall at y −31.6…−31.9, x 28–48, z 1.2–23.3; lid z 23.0–23.3; −x flange x 27.7–28.0; outlet on +x with a 1.5 mm lip. ≥ 3 mm from the vent. Liquid pools in VH (≈ 0.66 mL).
- **Gas path:** VH → channel x 47.25–52.3 → right-wall slots (four 1.6 mm slots at y −30.6/−28.2/−25.8/−23.4, z 4–23, ≈ 122 mm²; UX accepts V1 ≈ 45 mm² or V3 ≈ 115 mm²). Dam ribs at y −21.5…−20. VH has a dark non-combustible finish; no user-facing "vent" text.
- **V-0 zone:** plate x 22–52.3, y −42…−16, plus the right wall.

### 8.2 E-M1, board slot end at −32.4
The slot end moves to −32.4, leaving a 1.25 mm FR-4 web to the M2.5 hole at (+44.3, −35). Electronics needs the hole to be NPTH with a Ø6 copper-free ring, and nothing else. The boss stays only if mechanical's calculation shows the web carries the clamp load; otherwise it moves to (+44.3, −35.6).

**Placement check (round 5).** The new protection block (IC, R3, CSD83325L, BST, D_B, C_B, Q_K, fuse) and the charger sit at the +y lead end (pads ≈ y +14…+17), inside the C-3 island and far from the slot end. The NTC pads at (+26.5, −7) are outside zone (b). The slot-end change and both zones move no store part [C from mechanical's coordinates; to verify at layout]. Fewer parts than round 4 (no INA186, REF35, latch, 6 supervisors or LM66100), so the island is smaller.

### 8.3 E-M2, copper-free zones (layout rules)
On both faces: zone (a) x 47.75–51.8, y −32.4…−20; zone (b) x 24.0–28.25, y −32.4…−22. No outer-layer copper, no footprints. Inner-layer GND only, ≥ 0.5 mm from any edge [E]; solder mask is not counted as insulation. L-A is still open (inner GND or full-stack keepout).

### 8.4 V-0 parts
| Item | Candidate | Stock 2026-12-14 | Status |
|---|---|---|---|
| NTC gap pad, 1.0 mm | Bergquist GAP PAD VO Ultra Soft, GPVOUS-0.040-01-0816 (sheet, cut) | 540 authorised; $25.57 @1 per sheet | V-0 per the family TDS [U: confirm at the actual thickness] |
| Alternate | Laird Tflex 300 series | TFLEX-340 not listed | [U] |
| Absorber in VH | aramid or glass non-woven (mechanical's part) | — | [U], volume ≥ electrolyte (E-6) |

### 8.5 NTC bench gate B-N1
NTC versus a thermocouple on the can at 5, 25 and 45 °C and during charge at 0.17 A: steady-state |ΔT| ≤ **1.0 K**; lag in a 5 K / 10 min ramp ≤ **2.0 K**. These are the allowances window B uses.

### 8.6 Acceptance conditions carried into detailed design (F5; mechanical and UX own them)

Electronics records these so that CAD and the physical checks pick them up. They are not claims of a pass.
- **Probe access (mechanical):** a positive rule, not just copper-free rectangles. A test probe (paperclip, 1.6 mm wire) entering through any slot must not reach any live conductor, **including the conductive stainless VH hood**: either VH is isolated from every circuit net (no bond to GND or EB−) and is out of probe reach, or it is covered; and probe penetration beyond the slots is bounded by a dam or rib. Inspection: a probe test on the first enclosure.
- **Slot geometry (UX):** variant (V1 or V3) and area recorded on the drawing; end radii and placement as UX approved; no bright sightline into the device and no light leak from the backlight through the slots; self-heating measured with the openings present (TH2, bench gate 9).
- **E-6 (Eaton):** vent flow against the slot area, and electrolyte containment and overflow (VH sump volume, absorber), not only which end vents.
- **V-0:** at the actual exposed material and process thickness, including the dam, clip, gap pad and absorber.

## 9. Sourcing (F6, H-STORE-SRC)

From `out.md` §8 (fetched 2026-12-14 14:30 Pacific; findchips + octopart; listings, not quotes). The table there is the record; the design parts are extracted here.

| MPN | Role | Stock now (authorised) | Distributors | Executable @1 / @10 / @100 |
|---|---|---|---|---|
| HSH1840-3R8857-R | store | 414 | Mouser 374, TTI 40; factory MOQ 480, 27 weeks listed | $26.32 / $17.68 / $17.67 (Mouser) |
| **S-82A1ABT-I6T1U** | protection IC | **87** | **Verical 87 only, MOQ 1250** | **no executable price** |
| CSD83325L | FET pair | 365,325 | Rochester, Mouser 3575 | $1.01 / $0.46 / $0.24 |
| WSL2512R0330FEA | R3 | 83,514 | five | $0.34 |
| 3403.0168.24 / .11 | fuse 1.6 A | 7192 / 2762 | Sager, Master, TME / TME, Newark, Mouser | $0.74 / $0.74 / $0.49 |
| TLV7031DBVR | BST | 6417 | DigiKey 6343, Arrow 37 | $0.66 / $0.41 / $0.66 |
| RB751S40T1G | D_B | 75,063 | five | $0.04 |
| DMN2041L-7 | Q_K | 3523 | Avnet 3000, Mouser 416, Arrow 107 | $0.04 |
| TLV7042DDFR | NTC window | 18,142 | Mouser, DigiKey | $1.86 / $1.36 / $1.11 |
| B57861S0103F040 | NTC | 253,741 | five | $1.40 / $0.92 / $0.76 |
| TPS63802DLAR | store converter | 21,984 | Mouser, DigiKey | $3.40 / $2.55 / $2.10 |
| TPS61023DRLR | pre-boost | 22,347 | four | $1.07 / $0.67 / $0.80 |
| BQ25173DSGR | charger | **0 rows** | scraper gap | **[U]** |

**Stock risks (new this round):**
- **S-82A1ABT-I6T1U is thin:** one marketplace listing of 87, a factory MOQ of 1250 and no executable price. It is enough for samples via ABLIC, not for a build. Question **A-3** to ABLIC: lead time, sample route and MOQ. The fallback is another standard IC whose OTP thresholds can be set to this window (e.g. a TI BQ2970x-class or ABLIC S-8240A custom variant; S-8240ADC-I6T1U is a listed 3.800/3.600/2.200/2.400 V variant, but VCU 3.800 V is at the cell's rated maximum and needs Eaton's tolerance check). This is open, not chosen.
- **BQ25173DSGR:** the scraper returned no rows (a gap, not proof of zero stock). Check TI direct and DigiKey by hand.
- The retired parts' rows (§4.4) are history only.

**H-STORE-SRC (recorded).** The HSH1840 is single source (Eaton). Authorised stock is 414 today; that is enough for prototypes and a small batch with buffer stock, which the ruling allows. Before any larger build the hold needs: Eaton's lifecycle and lead-time statement (E-7), a buffer-stock decision (lead), and a qualified **second LIC source** or an enclosure change. **HS1225 is reserved volume only** and gets no runtime credit.

**F6, the EDLC fallback.** Earlier rounds quoted "2 × HV1840: 11 min". That figure was on the **legacy 0.251 W basis**. On the active-touch basis the round-2 figure is **≈ 4.3 min**, before this round's path changes. It is not a qualified fallback, and the study does not offer it as one. The fallback for H-STORE-SRC is a second lithium-ion-capacitor source (lead ruling).

## 10. Rev 10 VA inputs (F5 handoff; owner: the H-VA-FAULT agent)

Against the rev 9 baseline @ 0253714 (RILIM 64.9 k → I_OS 360/406/459 mA; first second 16.94 VA, limit 17; persistent fault 5.085 VA, limit 5.1; state D 3.20803 VA [S va_rev9.out.md]). These are inputs, not a pass/fail call. From `out.md` §7:

| # | Input | Value | Basis |
|---|---|---|---|
| V1 | Raw V_BR capacitance added (owner nets out U94) | +54 µF nominal, +65 µF max | [E] |
| V2 | U90 enable: extra charge time at I_OS min / nom / max | +0.63 / +0.56 / +0.50 ms | [C] |
| V3 | Charger branch draw, loop active, V_BR 3.30 V, I_CHG max | 0.2671 A | [C] |
| V4 | Charger branch draw, V_BR loop failed, V_BR 3.0 V | 0.2937 A (≤ I_OS max 0.459) | [C] |
| V5 | Delta against the S5 baseline charger (135–165 mA on V_BR) | +129 mA max | [C] |
| V6 | Charger sequencing | TPS61023 EN and BQ25173 /CE never overlap WIN or the U90 inrush (/CE pulled up to V_BR: off until firmware runs); V_PRE charge ≈ 83 µC per enable | design |
| V7 | Always-on 3V3 load | **1.10 mW** (0.333 mA): TLV7042, NTC divider worst at 70 °C 0.93 mW, threshold string, NTC_OK pull-up. Lower than round 4 (≈ 0.40 mW less) | [S/C] |
| V7b | V_BR pull-ups (behind U90) | 0.120 mW max (BLOCK 1 MΩ, /CE 100 kΩ) | [E] |
| V8 | Cell-side draw (not line) | 11.0 µA; 3.9 µA after the IC trip | [S/E] |
| V9 | Store thresholds | V_RES 2.56 V, V_END 2.516 V set (firmware, burst-min); IC VDL 2.340–2.455 V backstop; STORE_OK is a firmware state (no hardware V_OK) | [C] |
| V10 | U94 TPS61021A → TPS63802 (VIN 1.3–5.5 V), directly on fused cell+ | input range | [S SLVSEU9D] |
| V11 | Store debit per TPS63802 enable (max-based) | ½ × COUT max (44 µF × 1.2) × V_BR max² = **0.25 mJ** + IQ × t_on (11 µA typ; no max published [U]). Replaces round 4's "≤ 20 mJ", which came from a minimum | [C/S] |
| V12 | Backfeed into the cell | **bounded, not removed:** any source and mode, OCV ≤ 3.783 V, current ≤ 1.320 A or trip ≤ 16 ms; zero outside the NTC window. Line side: a TPS63802 reverse current is a V_BR load billed at I_OS max, like every other V_BR load | [C] |

Also for rev 10: venting is **room-side only** (§8.1); the V-0 zone and the E-M2 zones are layout constraints.

## 11. Holds, questions and bench gates

**Holds:** H-STORE-LIFE (§3); H-STORE-VENT (§8, freeze-blocking); H-STORE-SRC (§9); **E-3 (freeze-blocking for window B)**; H-SHIP-UN3508 (0.97 Wh > 0.3 Wh; shipping class [U]).

**Rulings applied (7714082773):** IC + N-FET pair, fuse kept and resized, NTC inhibit on the charge FET, discrete parts retired; ≥ 60 s margin by design with no BT1 overlap (FW-5); cut-off → V5 ≤ 45 min with the dimmed line-only UI; Should accepted on carried-over charge (§7.4); F5 split (mechanical carries probe and vent, electronics hands over rev 10 inputs); F6 text fixed.

**Lead**
- L-A: E-M2 inner-layer GND allowed, or full-stack keepouts (§8.3)?
- **L-C (new):** in a steady 5 °C room with no rise, the charge FET is held off and discharge runs through its body diode: 7.0 min, not 12.2. Accept this as part of "met on carried-over charge with the rise unproven", or add a discharge-only bypass (a third FET or an IC with separate charge/discharge paths)? I recommend accepting it until TH2 measures the rise; with ≥ 0.57 K of rise the charge FET is on.
- L-D (new): accept the BST as a design element until ABLIC answers A-1?

**UX**
- UX-B: below the cell's 5.57 °C charge edge the store does not charge; the UI runs line-only and Settings › Power should say so.
- UX-C (new): FW-4 tightens dark RX to ≤ 10 % until V15. This is a firmware item; any UX-visible effect (slower sync after a session) is for UX to note.

**Mechanical:** MECH-1 (web strength for E-M1); MECH-2 (absorber, V-0, volume after E-6); MECH-3 (slot area against E-6 flow); **MECH-4 (new): the probe-access rule in §8.6, including VH isolation from every circuit net.**

**Radar owner:** RAD-1, the radar routing avoids E-M2 zone (a).

**Firmware:** FW-4 (D ≤ 10 % until V15), FW-5 (no BT1 recharge during discharge; line-only if BT1 NOT_READY), FW-LOW, FW-OC2, FW-NTC, V_END/V_RES, rest-OCV declarations with the 180 s top-off, thresholds = min(table, in-situ).

**Eaton FAE (sendable as is)**
> For HSH1840-3R8857-R:
> - E-1: capacitance fade and ESR growth versus float voltage (3.2–3.5 V) and temperature (15–40 °C);
> - E-2: long-term self-discharge, and the recommended storage voltage and temperature;
> - E-3 (freeze-blocking): the minimum charge temperature, and the allowed charge current at 0–10 °C cell temperature up to 0.2 A;
> - E-5: minimum ESR, or the short-circuit current at 25 °C and 3.8 V;
> - E-6 (H-STORE-VENT): written confirmation of the vent end, the clearance above the vent, the opening pressure, the gas flow and the electrolyte volume;
> - E-7 (H-STORE-SRC): lifecycle status and factory lead time for 500 / 5000 pieces;
> - E-7b: may a cell that self-discharged below 2.2 V be recharged, and at what current?
> - E-8: is the 2.2 V minimum an OCV or a loaded-terminal limit? Are loaded excursions to 1.9 V for ≤ 128 ms acceptable? With the discharge FET shorted, is a 1.6–3.2 A drain to empty acceptable?

**ABLIC:** A-1: what DO does with VDD below 1.5 V (held low or undefined?); whether the delay counters reset in that state; acceptance of R_DO 2.2 kΩ + Q_K on DO and Q_OV on CO behind R_G. A-3: lead time, samples and MOQ for S-82A1ABT-I6T1U, and a second variant or OTP route for the fallback.

**TI:** TI-2: CSD83325L single-pulse capability above ISM 52 A for ≤ 600 µs. TI-3: BQ25173DSGR authorised stock or TI direct.

**Schurter:** S-1: UMT 250 1.6 A cold minimum resistance, and arcing at ≤ 4 V DC.

**Electronics (mine):** EL-1 SPICE of the V_BR loop and the charger chain; EL-2 SPICE of the short with the IC's VDD RC and the BST; EL-3 the IC fallback (§9).

**Bench gates for the prototype test plan** (each needs Stefan's approval and the lithium review; none is done):
1. **B-E1:** TPS63802 η ≥ 0.85 at 2.5–3.4 V in, ≈ 0.72 W out (release-blocking; η 0.80 leaves +1 s).
2. Runtime at a 15 °C room, EOL-equivalent, with the cell temperature logged.
3. V_BR loop stability with I_CHG at 192 mA.
4. IC thresholds in circuit: VCU/VCL, VDL/VDU, discharge OC, charge OC; no retry with a persistent load.
5. **B-S1:** the short at EOL-equivalent ESR (series resistor) and a low cell: IC alone (BST removed) and with the BST; record VDD, DO and the current.
6. **B-T1:** the 180 s top-off; firmware declarations against a reference meter.
7. B-F1: fuse clearing on a FET1-shorted fixture (lithium review).
8. B-F2: a hard short at the cell−/R3 island (behaviour and cell temperature).
9. B-N1: NTC versus a thermocouple (§8.5).
10. TH2: self-heating with the slots open, against RISE 2/4/12 K; the 5 °C-room charge edge.
11. Window B charge acceptance in a 5 °C room, only after E-3.

## 12. Evidence and limits

- Calculation only, on builder.mi in Docker. No bench data, no SPICE, no schematic, no ERC/DRC.
- IC thresholds are design-guaranteed values over −20…+60 °C [S]; the VDD-collapse behaviour below 1.5 V is unpublished (A-1).
- TLV7031 has no published maximum propagation delay; the ≤ 30 µs BST response is [E].
- Life beyond Eaton's 1000 h endpoint is extrapolated; cold C and ESR between 25 and −25 °C are interpolated.
- The self-heating rise is [E] until TH2; the Must margin does not use it.
- η 0.85 is a bound; B-E1 is release-blocking.
- Price and stock are a dated snapshot of listings, not quotes; BQ25173 is a scraper gap.

## Appendix: prior art (context only, not design input)

Another agent supplied this; it is not used in any number above. Google lists rechargeable lithium cells in Nest Learning Thermostat Gen 3/Gen 4 and Nest E, and 2 × AAA in the 2020 Nest [S support.google.com/googlenest/answer/9230098]; Google says a weak no-C-wire supply can disable features or cause HVAC chatter [S answer/9251212]. iFixit's 380 mAh replacement for Gen 2/3 is explicitly smaller than the original; the OEM capacity is unverified. The ecobee Premium and Enhanced are touchscreen with radar [S ecobee.com]. Mysa central-HVAC units need a C wire or adapter (≈ 3 VA each) [S help.getmysa.com]. The common approach is a lithium cell with a protection circuit, which this design follows at a lithium-ion-capacitor scale.
