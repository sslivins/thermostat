# Energy-store upsizing study (issue #9), round 7b

Status: **planning study. Calculated, not measured.** No contract edits. Round 7 answers review #9 7718373889 (F1–F8). It also covers two additions from the lead: the store now owns the charge and discharge permits (#10 scope ruling), and BT1 sits outside those permits (#10 rev 7, b3252de §12 5c). The settled choices stay as they were: one Eaton **HSH1840-3R8857-R** at a **3.37 V** float, BT1 charging first (L-E), the split FW-4 (L-G) and a fitted backup short trip (now BST2 rev 7).

**Round 7b** applies the lead's round-7 rulings:
- **Q-L1:** the charge floor stays 3.01 °C guaranteed-off and 5.57 °C guaranteed-on (§7.5).
- **Q-L2:** the 1.5–5 Ω residual is not accepted. A low-trip channel on R3, **LOT**, now holds that band off through the same kill chain. Its threshold margin, false-trip analysis, remaining bands, standing drain and install-by effect are in §5.3b.
- **Q-H1:** forwarded to the H-VA-FAULT owner.
- Side effect: U_T's hold-off grows from 63–124 ms to **2.64–6.85 s** for every kill-chain trip (§5.3, §5.4).

Nothing else changed from round 7.

Author: hw-electronics (claude-opus-5.5), round 7 2026-12-14 17:45 Pacific; round 7b 2026-12-14 18:10 Pacific.

**Safety scope.** The HSH1840 is a lithium-ion capacitor (LIC), so it is a lithium-class cell. This study is design input for the hw-reviewer's lithium review; it does not claim the circuit is safe. There is no schematic, no SPICE and no ERC/DRC. Everything below is calculated from datasheets.

**Branch.** `study/store-upsize`, branched in round 1 from `origin/hw/cr3-radar` @ 22e04ba. Reference documents were merged in as documents only.

**Model and runs.**
- `hardware/power/store_upsize.py` (round 7b; stdlib; imports `buffer.py` and `envelope.py`) writes `store_upsize.out.md`. Every number below comes from that file unless it is tagged otherwise. Reproduce with `cd hardware/power && python store_upsize.py > store_upsize.out.md`. A run takes about 3–4 min.
- The model ran on **builder.mi** in Docker `python:3.12-slim` as container `elec-store-model7b2` (Python 3.12.16, 2026-12-14 18:06 Pacific). The preceding run, `elec-store-model7b`, matched a local Docker run line for line. It exited 0 and was removed (`--rm`), and `docker ps -a --filter name=elec-store` is empty. The committed out.md is the builder output, copied back unchanged. The sha256 values are in the #9 comment and the return block.
- Prices and stock come from `store_prices.json`, fetched 2026-12-14 15:05 Pacific. They are listings, not quotes. No new automated price run was made this round.

**Tags.** **[S]** sourced (a primary datasheet; a distributor listing for stock and price). **[C]** calculated. **[E]** engineering estimate or design choice. **[U]** unverified.

**Withdrawn from round 6b** (each is either replaced below or dropped):
- BST2's R_BS 10 k / D_B supply and its C_S/R_S hiccup (30–182 ms);
- the 23.5 µs "every row" claim;
- the ADC range −4…+1 V;
- FW_CHG_OK and the wired-AND of open drains;
- "reverse blocked twice" (MODE = GND, U_P RCB);
- the SN74LVC1G32 BT1 OR gate and **B-I1**;
- "BT1 top-off waits for store V5";
- BT1 READY 15.1 min;
- the 43-day install-by;
- every dependency on a written Eaton answer.

## 0. Verdict and finding map

Basis: HSH1840 at a 3.37 V float, end of life (EOL), active-touch load (ACT) at the 1.232 W set point, η 0.85, a 300 cd/m² cap, scored from the **earliest real settled-float declaration**, with **no self-heating credit** unless stated.

| Requirement | Result | |
|---|---|---|
| **Must:** ≥ 15 min + 60 s at a 15–25 °C room | 15 °C room **16.1 min (+68 s)**. **+61 s** after a BT1 top-off during the session (§1.2). 25 °C room: 19.7 min (+284 s) | ✓ by design |
| Must at η 0.80 | 14.9 min (−6 s) | **B-E1** is release-blocking (§1.4) |
| **Should:** ≥ 10 min at a 5 °C room, cell charged, CO on | 12.1 min (+127 s) | ✓ |
| Steady 5 °C cell, no rise (CO held off, body diode) | 6.8 min | **L-C exception**, pending TH2 (§7.5) |
| UX: 400 cd/m² (stated, not a store state) | 11.3 min (15 °C room), 14.1 min (25 °C) | stated |
| UX: degraded reserve ≥ 60 s at 40 cd/m² | 168–209 s | ✓ |
| (a) end of a 15 min session → 5 min ≤ 12 min | worst 10.3 min scored | ✓ **+103 s** |
| (b) → settled full ≤ 60 min | worst 54.0 min scored | ✓ +358 s |
| (c) cut-off → 5 min ≤ 45 min, counted from BT1 READY | worst 43.8 min scored | ✓ **+73 s** (adaptive cadence) |
| BT1 READY after a double-empty start | ≤ **19.87 min** (19.5 F, 40 mA, + admission + one cadence) | stated (F5) |
| Double-empty start → store 5 min | ≤ 63.7 min | stated (UX-E) |
| Pack-region short | Bolted and low-resistance faults: BST2 or UVK opens FET1 in ≤ 466 µs at every grid corner. **1.5–5 Ω soft faults (round 7b): LOT opens FET1** in ≤ 10 ms with no session granted, or ≤ 786 ms during a session, then holds it off ≥ 2.64 s per retry. **No residual remains on the 0–5 Ω grid in either mode.** Faults of 5.01–84 Ω during a session, and > 84 Ω at any time, are stated bands (§5.3b) | §5.3, §5.3b; EL-2, EL-6, TI-5, B-S1, B-S2, B-L1, B-L2, B-S3 |
| Store permits (#10): fail-off, inhibited across power events, break-before-make | T_OFF ≤ **273 ms**; t_on ≤ 200 ms; break-before-make margin **20.8 ms**; P1–P15 bounded; P5 is a stated firmware residual | §4 |
| BT1 outside the permits; DISCH OR | BT1 charges by default; **DISCH OR dropped** (not needed for the line budget) | §4.6 |
| Unpowered install-by | **22 days, conditional** (§7.6; 24 in round 7, −1.7 days for LOT's standing drain) | F7 |

**Review map (#9 7718373889):**

| # | Finding | Closure | Where |
|---|---|---|---|
| F1 | Reverse feed and depleted charge overstated | Signed current and voltage bounds by state, built on the **source bound** (every charge source is V_BR-derived → ≤ 0.434 A at VCU, ≤ 0.732 A at 2.2 V). Typical-only behaviour (U_P RCB, MODE = GND, the V_PRE PFM offset) is **not credited**; surges are tagged [E]. Reverse feed with U_P ON is counted as a source, and IC VCU stops it. The depleted path is gated by an explicit **series enable pair** (Q_EN1 NTC_OK, Q_EN2 CHG_P), so high-Z, reset and lost rails all read as blocked. | §3 |
| F2 | Sensing range, observability, dynamic cut-off, U_P VIN | ADC ranges are specified per channel (CELL+_S −0.25…+4.50 V, CELL−_S −4.50…+0.25 V) with errors (0.45 % + 7.5 mV). CELL−_S is a **fail-safe input**: any out-of-band reading acts at once. The scan is ≥ 100 Hz, and every hardware trip holds ≥ 63 ms (≥ 6 samples; round 7b ≥ 2.64 s, ≥ 263 samples). V_END is evaluated on the **predicted burst minimum** (true terminal ≥ 2.5002 V). The new **UVK** keeps U_P VIN ≥ 1.898 V (≥ 1.8 V) and the IC VDD ≥ 2.26 V. The NVS latch's limit is stated. | §2, §5.2 |
| F3 | BST2 prompt interruption not bounded | The chain is rebuilt with a guaranteed timer (**U_T** SN74LVC1G123, tw 63–124 ms in round 7; **2.64–6.85 s** in round 7b) driving Q_K rail to rail, and a terminal **UVK** comparator. A **coverage sweep** over R_f 0–5 Ω, three cell states and least-favourable tolerances gives a response per point. The residual is stated. Proof obligations EL-2, TI-5, TI-2, B-S1, B-S2 and X-ESR are listed; the fallback is a TLV4041-class comparator. BST2 is not counted as a second disconnect: a FET1 short or a shared sense fault defeats both. | §5.3 |
| F4 | Retry drain, fuse coordination, L-I | A retry-stress table (peak 31.9 A, duty 7.3e-3 in round 7, **1.8e-4** in round 7b, fuse I²t per pulse against a derated melting I²t, RMS 0.305 A, FET average 2.78 mW), DO contention bounded (0.81 mA), drain 25.84 mA, and the end state (≈ 8 h to VDL, then IC power-down). Both sources are covered: the charger feed into a PACK+ short is ≤ 192 mA, and **a hung firmware with /CE low is a residual → rev 10**. L-I is accepted **fused**; its layout and insulation controls go to **#10 as requirements L-I-1…4**. Pre-fuse cell+ shorts get **no fuse credit**. No generic ≤ 120 s clearing claim is made. | §5.4–5.6 |
| F5 | BT1 READY timing and handoff | 19.5 F max at 40 mA, plus the HU14 dwell and one cadence: **19.87 min**. (c) is counted from READY. READY loss → store /CE high at once, and **a READY loss restarts (c)** (+21 s if paused instead, below 60 s). Rev-10 assumption: the store and BT1 below READY never charge at once. | §7.2 |
| F6 | Control contract for the margins and "full" | **Full** needs N = 3 consecutive **qualified** rests at the 60 s cadence (spanning 120 s ≥ 60 s), a total rise ≤ 3.0 mV, an estimate ≥ 3.270 V **and** BQ25173 STAT reporting done. A missed or unqualified rest **resets the run**. Scoring adds one missed rest. The **adaptive cadence** (15 s rests within 30 mV of V5) is the smallest fix that keeps (c) ≥ 60 s. Rests go through the permit (+250 ms re-grant per rest, in the model). | §1.3, §7.3 |
| F7 | Install-by and V18/V19 | Install-by is **24 days, conditional** (round 7b: **22 days** with LOT) (0–25 °C, ship 2.95 ± 0.05 V, new cell, leakage bounds) to VDL max, or 37 days to 2.2 V. 43 days is withdrawn. V8 board max is 41.3 µA (typ 14.4). V18 = BT1, V19 = line and first second in both tables. | §7.6, §9 |
| F8 | No-Eaton ruling, either-end vent, no-charge floor | E-1…E-9 become conservative assumptions plus bench or inspection checks (§10.2). The vent design tolerates **either** end, with a first-sample inspection. No-charge floor: charge is **guaranteed blocked below 3.01 °C** and **guaranteed allowed above 5.57 °C** (window B). The open question is whether "no charging below ≈ 5.6 °C" in 7717874323 is meant as a hard floor (§10.3, Q-L1). | §7.5, §8, §10 |

**Lead additions:**
- **Store permits (#10 scope ruling):** §4. This replaces the rev-4 candidate (one-shots plus an AND interlock), whose flaws are #10 review 7719038164 F1–F3. Boundary ports for stub B are in §4.5.
- **BT1 outside the permits (#10 rev 7):** §4.6. B-I1, the CHG_INH reset pull-up and the FW_CHG_INH leg are withdrawn. BT1-first is kept on the store side. The DISCH OR is dropped because the line budget does not need it.

## 1. Load, Must and "full"

### 1.1 Load envelope

From `out.md` §1. The radar is on VBUCK and never on the store.

| Term | W | Basis |
|---|---|---|
| ACT at VBUCK (REST awake without the 2 % TX term + FW-TX1 radio 0.4427 W + radar AWAKE) | 1.0977 | [C] contract rev 9 |
| LED driver input at the 300 cd/m² store cap (78 mA) | 0.639 | [C] (400 cd/m²: 0.852; 40 cd/m²: 0.085) |
| **Store at the converter input, 1.232 W set point, η 0.85** | **0.7186** | [C]; 647 J per 15 min |
| ACT+H (a full BT1 recharge overlapping; FW-5 failed) | 0.7518 | [C], information only |

A TX burst adds 1.146 W at the store for ≤ 10 ms.

### 1.2 Must at EOL, and the BT1 top-off debit

EOL = C min × 0.7 and ESR max × 2 [S ELX1491]. The path is R3 + FET pair + U_P RON + fuse max + copper (344 mΩ at V_RES). Extract of `out.md` §3 at 3.37 V:

| Room °C | C F | ESR Ω | **min, no rise** | margin | reserve s | +2 K | 400 cd/m² | η 0.80 | breakeven η | ACT+H |
|---|---|---|---|---|---|---|---|---|---|---|
| 25 | 476 | 0.140 | **19.7** ✓ | +284 s | 209 | 19.7 | 14.1 | 18.4 | 0.679 | 18.8 |
| **15** | 428 | 0.222 | **16.1** ✓ | **+68 s** | 188 | 16.9 | 11.3 | 14.9 | 0.804 | 15.3 |
| 5 | 381 | 0.352 | **12.1** (CO on) | +127 s vs 600 | 168 | 13.0 | 8.2 | 11.0 | 0.982 | 11.4 |
| 0 (info) | 357 | 0.443 | 9.9 | | 157 | 10.8 | 6.4 | 8.9 | 1.000 | 9.3 |

**BT1 top-off debit (new; BT1 is outside the permits).** BT1 may now refill within its READY band during a session. That refill shifts branch power from the line to the store. At most one refill happens per session (FW-5: a second READY loss ends the store discharge):
- 19.5 F × (2.420² − 2.338²)/2 / η_BT1 0.85 / η_SB 0.85 = **5.3 J**, which costs 7 s.
- **Must margin +61 s** (≥ 60 s) [C].

**FW-5 (store side only).** DISCH_CMD is not started, and is stopped, while BT1 is NOT_READY. A full BT1 recharge is therefore never drawn from the store; that session runs line-only (dimmed, "Saving power") until READY. ACT+H is the case where FW-5 fails: 15.3 min (+19 s), information only.

### 1.3 "Full" = settled float (F6)

Firmware declares "15 min restored" only when all of the following hold:
- **3 consecutive qualified rest readings** at the 60 s cadence (spanning 120 s ≥ 60 s; 116 s of charge between the first and the last) rose in total **≤ 3.0 mV**;
- the slowest estimate is **≥ 3.270 V**; and
- BQ25173 **STAT reports done** (a steady high-Z level, not blinking) at the last reading.

The read error on the rise is 2.32 mV one-sided (±1 LSB per channel).

**Qualified** means that over the whole interval since the previous reading:
- CHG_P was high except during the rest itself;
- PG was low (input good);
- NTC_OK was high (readback bit);
- there was no MODE = 1 event;
- BT1 READY held; and
- U_P was OFF.

An inhibited charger therefore cannot produce a "settled" run.

**Missed-sample rule:** a missed or unqualified rest **resets the run** (N readings needed again), and every declaration is scored with one missed rest added (+3 × 60 s for full).

**Why settled implies CV.** A rise of ≤ DV + RES = 5.32 mV over 116 s of charge needs a current ≤ I_settle (19.6 mA at the 15 °C EOL corner). The guaranteed charge current, with BT1 top-off and RX at 10 %, is ≥ 104 mA ≥ 2 × I_settle. So a settled reading can only happen in the CV taper, where OCV ≥ float min − settle gap (9.4 mV at the corner). The Must is scored from that OCV. STAT "done" is a second, independent condition; the bound does not rely on it.

### 1.4 B-E1 (bench gate, release-blocking)

The TPS63802 VIN pin at the Must corner sees:
- **VIN:** 3.189 V at the start → 2.593 V at the V_RES stop; burst minimum 2.346 V.
- **Input:** 0.719 W, 0.225–0.277 A, plus 0.442 A bursts.
- **Output:** 0.611 W at VOUT 3.00 V.

B-E1 must show η ≥ 0.85 at VIN 2.35–3.19 V and POUT 0.611 W, with 10 ms bursts to 1.585 W, and again at the 40 cd/m² reserve load. Fig 10-9 is typical only.

### 1.5 Self-heating checks

The cell maximum is the 25 °C room + 12 K = 37 °C. That leaves:
- +11.5 K to the NTC hot-edge minimum (48.53 °C);
- +33 K to Eaton's 70 °C.

The IC's accuracy table covers −20…+60 °C.

## 2. Life and levels

### 2.1 Life (hold H-STORE-LIFE)

`out.md` §4 is a sensitivity, not an assurance. Eaton publishes only the 1000 h endpoint (3.8 V, 70 °C, ΔC ≤ 30 %, ESR ≤ 200 %).

At a 29 °C cell and 3.37 V:

| Case | Life |
|---|---|
| Central | 7.0 y |
| Weak voltage benefit | 4.4 y |
| Floor (no voltage benefit) | 2.0 y |

The hold is tracked by bench and field data (ruling 7717874323).

### 2.2 IC thresholds and firmware levels (F2)

S-82A1ABT-I6T1U [S ABLIC Rev.2.4_00, Tables 2, 4, 6, 13; −20…+60 °C design-guaranteed]. R3 is 33 mΩ ±1.3 %.

| Item | Range | Requirement | Result |
|---|---|---|---|
| Float (BQ25173 VREG) | 3.330–3.411 V | < VCL min | +124 mV |
| VCU (CO off after 0.55–2.0 s) | 3.715–3.777 V | < 3.8 V rated | 23 mV |
| VCL | 3.535–3.657 V | > float max | OK |
| VDL (DO off after 35–128 ms) | 2.340–2.455 V | ≥ 2.2 V; < V_END true min 2.500 V | +140 / +45 mV |
| VDIOV1 (35–128 ms) | 1.107–1.320 A | > normal max 0.901 A | +23 % |
| VSHORT (154–560 µs) | 1.197–2.456 A | — | §5 |
| VCIOV | 1.107–1.320 A | > charger max 192 mA | × 5.8 |
| 0 V charge inhibit | 0.7–1.7 V | — | info |

Firmware levels. The sense error is 0.45 % relative plus 7.5 mV absolute (§5.2).

- **V_END** is set at **2.520 V** and evaluated on the **predicted burst minimum**: the steady reading − I_BURST_MAX × (ESR(EOL, NTC T) + path max). The next TX burst is therefore covered before it happens.
  - The true burst-minimum terminal is ≥ 2.5002 V and ≤ 2.539 V.
  - The 210 ms response bounds only the OCV drift (≤ 1 mV), not the dip.
  - The IC never pre-empts firmware (45 mV).
- **V_RES 2.57 V** (stop band 2.551–2.589 V): ≥ 60 s and ≥ 0.779 J of reserve at 40 cd/m², at 25/15/5 °C, EOL.
- **UVK** falls at 2.256–2.368 V and releases ≤ 2.378 V. That is 122 mV below the lowest legitimate terminal, so it never acts in normal service.
- **FW-LOW:** below 2.2 V OCV, firmware refuses charge (CHG_CMD stopped) and shows the store-service message.
- **FW-NTC:** firmware also stops CHG_CMD outside window B. This is a second block behind the hardware one.

## 3. Charge side: signed bounds by state (F1)

Sign: + is into the cell. **Source bound.** Every charge source is derived from V_BR:
- U90 TPS2553 from VBUCK, I_OS ≤ 0.459 A;
- BT1 is on V_SYS and cannot feed V_BR [S energy-buffer §2.1].

So even at η = 1, the current into a cell at ≥ VCU min is ≤ VBUCK max × I_OS max / VCU min = **0.434 A**, and into a cell at ≥ 2.2 V it is ≤ **0.732 A** [C]. Both are below the charge-OC minimum (1.107 A). The guaranteed overcharge stop is therefore **VCU** (FET2 off in ≤ 2 s), not the OC trip. Peaks are bounded by the OCV bound + I × ESR (0 °C EOL, 0.443 Ω), without crediting V_PRE.

| State | Path | I into cell, guaranteed | OCV bound | Peak terminal | Independent stops |
|---|---|---|---|---|---|
| Normal | BQ25173 CC/CV | 0…+0.192 A | 3.411 V | 3.411 V | CV; IC VCU; CHG_P → /CE |
| Charger fault (pass short, ISET open) | V_PRE → cell | 0…+0.434 A, ≤ 2 s above VCU | 3.784 V | 3.976 V | IC VCU; Q_OV permit; /CE |
| Depleted (IC in OD; charge OC not monitored [S]) | FET1 body diode | 0…+0.192 A normal / +0.732 A fault | VDL max 2.455 V | 2.779 V | Q_OV permit (CHG_P low below 2.2 V); NTC |
| Reverse, U_P OFF | V_BR → TPS63802 → U_P | 0 | — | — | U_P OFF blocks both directions [S SLVSFJ2B §9.3.4] |
| Reverse, U_P ON (session) | as above, **counted as a source** | 0…+0.434 A | 3.784 V | 3.976 V | IC VCU; firmware ends the session. **RCB and PFM not credited** |
| Power loss | V_BR caps | ≤ +65 µC | — | — | none needed |
| Cold/hot | FET2 held off by Q_OV | 0 (charge) | — | — | NTC window B, hardwired |
| Surge [E]: charger input step | BQ25173 OUT | ≤ +1.1 A for ≤ 100 µs, then latched (OCP) | — | 3.897 V | BQ25173 OCP [S SLUSDY6] |
| Surge [E]: V_PRE capacitor dump at EN | TPS61023 → BQ25173 | ≈ 13 µC | — | ≤ V_PRE | BQ25173 CV |
| [U]: TPS61023 FB open | BQ25173 still regulates | CC | float | VREG | double fault → the source-bound row |

All guaranteed peaks are ≤ 3.976 V < 4.35 V surge, and OCV ≤ 3.784 V < 3.8 V [S ELX1491]. Rev 10 receives these as residuals (V12), not as "blocked".

**Charge permit: series enables, not a wired-AND.** Q_OV (DMN2041L-7) pulls FET2's gate to EB− whenever BLOCK is high, and BLOCK has a 1 MΩ pull-up to V_BR. BLOCK goes low only through **Q_EN1 (gate NTC_OK) and Q_EN2 (gate CHG_P) in series**. A permit therefore needs both signals actively high; high-Z, reset, a missing pull-up or lost 3V3 all read as blocked.

| Condition | FET2 (charge) |
|---|---|
| In window, CHG_P granted | follows IC CO |
| Out of window | off (hardwired) |
| Firmware off / reset / high-Z | off (CHG_P 10 k pull-down) |
| 3V3 lost, V_BR up | off |
| V_BR lost | follows CO; no charge source exists |
| Q_EN1 or Q_EN2 shorted | the other enable is left; /CE and VCU remain; readback catches Q_EN1 against NTC |
| Q_OV open | follows CO; VCU, VCIOV and /CE remain (**TPS61023 EN not credited**); firmware sees charge with CHG_P low |
| Q_OV shorted | always off (safe); firmware sees no rise → service |

## 4. Store permits: charge and discharge (lead addition; #10 scope ruling)

The store owns **CHG_P** and **DISCH_P**. The rev-4 candidate is replaced because:
- the LVC1G123 K constant is not guaranteed at its R/C;
- it triggers on CLR rising with B high;
- it has no Q-bar; and
- 11 → 10 auto-granted the survivor (#10 review 7719038164 F1–F3).

Here every time bound comes from passive tolerances and specified Schmitt or comparator thresholds. Every arm is an **edge-clocked D flip-flop**, which a CLR release cannot set. Full tables are in `out.md` §6e.

### 4.1 Circuit (per direction X; C = charge on GPIO55 CHG_CMD, D = discharge on GPIO54 DISCH_CMD)

```
 HB_X ─10k/10nF C0G─ AUP2G17 ─1k─ 47nF C0G ─ BAT54S pump ─ V_s (470nF C0G ∥ 470k 1%)
        TLV3012B: IN− = V_s, IN+ = REF × 0.606 (39.2k/60.4k 0.1%), R_h 2.0M ─► NP_X (high = idle) ─ AUP2G14 ─► P_X
 NP_X ─ 100k 1% / 470nF X7R (BAT54 reset) ─ AUP2G17 ─► DD_X  (high = X idle ≥ t_dead)
 AUP1G74: CLK = P_X↑, D = DD_Y, PRE = V_SYS, CLR = PERM_EN ∧ NP_Y (AUP2G08)
 G_X  = Q_X ∧ P_X              (AUP2G08, package 1)
 G2_X = G_X ∧ PERM_EN          (AUP2G08, package 2, round 7: no single stuck output holds a grant)
 PERM_EN = TPS3831K33 RESET (push-pull, valid from V_SYS 0.6 V; VIT− 2.857–2.974 V; td 120–350 ms), MR = WDO_N
 CHG_P   = G2_C ─ 10k pull-down ─► U100 NAND(VBR_OK, ·) → BQ25173 /CE ; Q_EN2 gate ; TPS61023 EN (not credited)
 DISCH_P = G2_D ─ 10k pull-down ─► 47k / 33.2k 1% ─► U_P TPS22950 ON
```

### 4.2 Bounds (worst case over tolerances)

| Bound | Value |
|---|---|
| **t_on max** (HB start → P_X) | **200 ms** (10 edges at the slow corner) |
| Edges rejected with no bleed (fast corner) | 2: a glitch, a boot toggle or a 2-edge reconfiguration cannot request |
| **t_off max** (HB stops, sticks or is released → P_X low) | **268 ms** |
| Longest tolerated HB gap without a nuisance drop | 55 ms |
| HB stuck high: V_s | ≤ 0.095 V (< falling threshold 0.719 V) |
| Fast-toggle rejection | above 7.2 kHz never pumps |
| **t_dead** | **25.8–75.3 ms** |
| Slowest consumer turn-off | 5.0 ms (Q_EN2/BLOCK via 1 MΩ × Q_OV Ciss ≤ 2 nF [E]) |
| **Break-before-make margin** | **20.8 ms** |
| **T_OFF** end to end (grant low + slowest consumer) | **≤ 273 ms** |

**U_P ON divider (closes P13).** DISCH_P → 47 k → ON → 33.2 k → GND, giving k = 0.4091–0.4188.
- Granted: ON ≥ 1.043 V ≥ VIH 1.0 V (43 mV margin).
- V_SYS < 0.8 V: ON ≤ 0.335 V < VIL 0.35 V (15 mV margin).

Charge **and** discharge are therefore off in every V_SYS state. The thin margins are a bench item (B-PM, §10.4), and the ON internal pull-down is [U].

### 4.3 Required properties

These are `out.md` §6e P1–P15.

| # | Event | Bound |
|---|---|---|
| P1 | HB stuck high/low, released (reset, ROM, download) or missing | off ≤ 273 ms |
| P2 | Stale inputs | ≤ T_stale 0.5 s + 273 ms; WDO backstop ≤ 1.84 s after the last kick |
| P3 | MCU hang | ≤ 273 ms, then WDO clears the latches |
| P4 | Fast toggling (pad JTAG TDO, a stray peripheral) > 7.2 kHz | never grants |
| P5 | Slow autonomous toggling by a firmware defect | **residual**: firmware rules FW-HB1/FW-HB5; cell hardware protection still applies |
| P6 | Power-up | no grant before PERM_EN (≥ 120 ms after VIT+) **and** a fresh request (≥ t_on) |
| P7 | Power-down / brownout (V_SYS < 2.974 V) | ≤ 20 µs + 5 ms |
| P8 | WDO assert / release | off ≤ 1 µs + 5 ms; re-grant only on a fresh P_X↑ after PERM_EN |
| P9 | Brief brownout that the MCU survives | latch cleared; **no re-grant** without stop ≥ t_off and restart (FW-HB4) |
| P10 | Both requested (any order, skew or simultaneous) | both off |
| P11 | 11 → 10 | no grant until the survivor stops and restarts |
| P12 | Hand-over X → Y | gap ≥ 25.8 ms; consumers off ≤ 5 ms; margin 20.8 ms |
| P13 | V_SYS < 0.8 V | both off (/CE via U100 high; ON ≤ 0.335 V) |
| P14 | V_SYS off, V_BR up | off (pull-downs, Ioff × 10 k ≤ 6 mV; /CE and BLOCK pulled up to V_BR) |
| P15 | One stuck comparator, flip-flop or AND output | cleared by the second stage and WDO; two independent stuck outputs are a double fault |

### 4.4 Firmware rules (to firmware via #10)

- **FW-HB1:** HB is toggled only by direct GPIO writes in the control loop, half-period 8–10 ms (gap tolerance 55 ms). No peripheral may own GPIO54/55 (build-time pin-map check).
- **FW-HB2:** the same loop iteration toggles HB and kicks WDI, and only when every store input is fresh (≤ 0.5 s).
- **FW-HB3:** hand-over is stop, wait ≥ 353 ms, start the other.
- **FW-HB4:** re-arm after any reset, brownout, WDO, or P_X without G_X is stop ≥ 268 ms, then restart.
- **FW-HB5:** self-test at each start and every 60 s: G_X high ≤ 200 ms, low ≤ 268 ms on stop. A failure latches a store fault and withholds kicks.
- **FW-HB6:** burn DIS_PAD_JTAG in production. Run the #10 BR-P8 freeze test: pad JTAG active at 1 kHz–20 MHz TCK, MCU halted and in each boot/download state; both grants must stay low and every consumer off. **No "benign discharge" argument is used.**
- **Rests go through the permit.** /CE is U100 NAND(VBR_OK, CHG_P), so a rest is:
  1. stop CHG_CMD;
  2. wait for RB_CHG_P low (≤ 268 ms);
  3. 2 s off;
  4. read;
  5. restart.

  Charge resumes ≤ 250 ms later. The model counts that 250 ms as off time on every rest and at the handoff (`out.md` §5b). Stopping for ≥ 268 ms also satisfies FW-HB4, so each restart is a fresh re-arm.

### 4.5 Stub B boundary ports

| Port | Dir | Domain | Meaning | Default / fail |
|---|---|---|---|---|
| CHG_CMD | in | 3V3 | GPIO55, dynamic charge request | pad pull-down; static = no request |
| DISCH_CMD | in | 3V3 | GPIO54 (MTDO), dynamic discharge request | pad pull-down |
| WDO_N | in | 3V3 OD | TPS3430 watchdog (existing pull-up); undefined below its V_POR, which the TPS3831 covers | low = clear |
| V_SYS, GND | power | 3V3 | permit logic supply, monitored in the block | < 2.974 V = clear |
| NTC_OK | in | 3V3 | hardware window, series with CHG_P in the BLOCK pair | low = no charge |
| VBR_OK | in | V_BR | existing; U100 /CE = NAND(VBR_OK, CHG_P) | unchanged |
| CHG_P | out | 3V3 | G2_C: U100, Q_EN2, TPS61023 EN | 10 k pull-down |
| DISCH_P | out | 3V3 | G2_D: U_P ON via 47 k / 33.2 k; no BT1 term | 10 k pull-down |
| RB_CHG_P, RB_DISCH_P | out | 3V3 | grant readback to 74HC165 | — |
| RB_P_C, RB_P_D (optional) | out | 3V3 | request readback (FW-HB4/5 diagnosis) | — |
| PERM_EN | TP | 3V3 | supervisor + WDO clear state | — |

Removed against rev 4: U153/U154 (LVC1G123), U151 (2G08 interlock) and the FW_CHG_OK GPIO. No VREF_2V5 is used, and no spare native GPIO is consumed.

**Acceptance matrix** (bench; #10 test plan). Scope HB, P_X, PERM_EN, both grants and every consumer pin. Cases:
- HB stuck high, stuck low and released;
- HB periods 14/16/20/24/32 ms;
- 1 and 2 edges;
- bursts at 1 kHz, 7 kHz, 100 kHz and 10 MHz;
- C and D started together and 10 µs, 1 ms, 30 ms and 300 ms apart, in both orders;
- 11 → 10 in both orders;
- hand-over at FW-HB3 − 50 ms and + 0;
- WDO during a grant, and WDO release with HB running;
- V_SYS ramps at 1 V/s and 1 V/ms;
- dips to 2.80 V for 100 µs and 10 ms;
- V_SYS at 0 and 0.7 V with V_BR up;
- pad JTAG (FW-HB6).

Pass: every P1–P15 bound and the break-before-make margin, measured at the consumer pins.

### 4.6 #10 rev 7 alignment; BT1 outside the permits

| #10 item | Store answer |
|---|---|
| T_OFF (BR-P7, BR-P9) | ≤ 273 ms |
| BR-P7: I²C stall > 5 s → withdraw | Acceptable. During the stall the cell stays inside hardware limits that need no bus (IC, BST2, UVK, NTC window, U_P ILIM, fuse). Bound: 5.42 s; the store's own rule (FW-HB2) gives 0.77 s |
| BR-P9: unknown ID → withdraw | ≤ 50 ms + 273 ms = 323 ms |
| BR-P8: freeze test | FW-HB6 |
| BR-P6: per-rail safe state | V_SYS < 0.8 V → P13. 0.8 V…VIT− → PERM_EN low. MCU in reset/ROM/download → P1. V_SYS off, V_BR up → P14. V_BR off → no charge source |
| TPS61023 EN | **not credited** as a charge block; the counted blocks are /CE (U100) and FET2 (Q_EN2) |

**BT1.** Its charger (U2 TPS61094, fed from VBUCK ahead of U90) may charge with an invalid ID or with the bus lost, and **CHG_INH defaults to charge-allowed**. **Withdrawn:** B-I1, the CHG_INH reset pull-up, the FW_CHG_INH leg, and "BT1 top-off waits for store V5". **Kept (store side):** BT1-first. The store's CHG_CMD is not started until BT1 READY + 2 s, and a READY loss stops it at once.

**DISCH OR: not needed for the line budget, so it is dropped.**
- The line cap is set by the V_LL throttle and foldback on the branch, which sees total line draw.
- With BT1 charging (REST_MAX 0.855 W, awake + hold-up recharge), the 3.0 VA cap still holds with the branch fully throttled, with **+0.274 W** of margin (`buffer.out.md` §4) [C].
- A store discharge adds no line draw, because the store is behind U90 and feeds only V_BR.
- BT1 charging during a session therefore cannot raise line VA. It only shifts branch power to the store, which is the 5.3 J debit in §1.2.
- The low-line CHG_INH (buffer §9c) is a #10 firmware function and is unaffected.

**First second (delta for the H-VA-FAULT owner).** With CHG_INH default-allowed, U2 may charge BT1 inside the first second after reset (HOLDCHG 0.176 W). If rev 9's 16.94 VA (limit 17) assumed U2 inhibited at reset, that is a rev-10 delta owned by #10/H-VA-FAULT (Q-H1). The store side adds nothing: its charger and U_P stay off until a fresh re-arm.

## 5. Protection architecture and fault behaviour (F2–F4)

### 5.1 Block diagram

```
 V_BR ─[TPS61023, EN = CHG_P (not credited)]─ V_PRE 3.678–3.921 V ─[BQ25173, ISET 1.74 k → 154/172/192 mA;
        /CE = U100 NAND(VBR_OK, CHG_P)]─┐ OUT
  cell+ ─F1 Schurter UMT 250 T 1.6 A─── PACK+ ─── U_P TPS22950CDDCR (ON = DISCH_P via 47k/33.2k; RILIM 825 Ω,
    │ (≤ 5 mm, on the + pad)                       ILIM 1.09–1.81 A; FLT → 74HC165) ─── TPS63802 VIN ─── V_BR
    ├─ CELL+_S Kelvin (pre-fuse; ADC −0.25…+4.50 V)
    ├─ R_BS 1 k ─ C_B 22 µF = V_B (kill-chain supply, τ 22 ms)
 HSH1840-3R8857-R      NTC B57861S0103F040 on the can → TLV7042 window B → NTC_OK
    │
  cell− ─┬─ CELL−_S Kelvin (ADC CH11, −4.50…+0.25 V; fail-safe input)
   S-82A1ABT-I6T1U (VDD R1/C1 from cell+; VSS/VINI Kelvin at R3; VM via R2 from EB−)
   R3 33 mΩ (WSL2512R0330FEA)            ← cell−/R3 island (C-3)
   FET1 (DO via R_DO 2.2 k; Q_K override) ── CSD83325L ── FET2 (CO via R_G 100 k; Q_OV override) ── EB− = GND
   Kill chain (cell domain, on V_B):
     BST2 = TLV3012B on R3 (trip ≥ 72.7 mV)  ─┐
     UVK  = TLV3012B on the terminal (falls 2.256–2.368 V) ─┤
     LOT  = LPV821 ×101 on R3 (τ_D) → TLV3012B vs k × cell+ ─┴─ RB751S40 OR ─ U_T SN74LVC1G123 (tw 2.64–6.85 s) ─ Q_K ─ FET1 off
            k = session (Q_G off while DISCH_P) or idle (Q_G on; R_KI ∥ R_KB; re-engages 0.93–15 s after DISCH_P falls)
   Charge permit: Q_OV holds FET2 off unless Q_EN1 (NTC_OK) and Q_EN2 (CHG_P), in series, both conduct
```

The gate pull-downs mean a dead IC leaves both FETs off. Q_K can only turn FET1 off.

### 5.2 Sensing, observability, latch (F2)

- **ADC.** CELL+_S covers −0.25…+4.50 V and CELL−_S covers −4.50…+0.25 V, through offset dividers referenced to the ADS7953 REF (1.16 mV/LSB).
  - Error: relative 0.45 % (REF3125 0.2 % [U] + drift 0.1 % [U] + divider 0.1 % [E] + gain 0.05 % [S]).
  - Error: absolute 7.5 mV (offset, INL 5 LSB [S], and CELL− auto-zeroed at each dark rest).
  - Cell voltage = CELL+_S − CELL−_S, which is correct with either FET open.
- **CELL−_S is a fail-safe input, not a classifier.** Any reading outside the normal band → U_P OFF, CHG_CMD stopped and DISCH_CMD stopped at once. The diagnosis afterwards uses rest readings only. The ambiguous OC-versus-UV indications are never acted on differently.
- **Observability.** Scan ≥ 100 Hz in every state. Every BST2/UVK/LOT trip holds FET1 off ≥ 2.64 s, which is ≥ 263 samples, so every trip is seen.
- **Latch policy.**
  - A trip with U_P OFF (pack-region signature) → NVS latch at once.
  - A trip with U_P ON → one retry after a confirming rest and V5, then latch.
  - The latch is read at boot before any enable; if the NVS write fails, a RAM latch blocks every enable for that boot.
  - **Limit:** the latch stops only firmware re-enables. The hardware keeps retrying every tw whatever firmware does; §5.4 bounds that.
- **U_P at its real VIN.** UVK holds the terminal ≥ 2.256 V except during its own response. U_P VIN at ILIM max is ≥ 2.256 − 1.81 × (fuse + copper) = **1.898 V** (≥ 1.8 V), and the IC VDD is ≥ 2.26 V. Round 6b's 1.537 V case can no longer persist.
- **Excursion with firmware failed** (`out.md` §6b): at 5 °C and 0 °C EOL, and at ILIM max, UVK trips in 37–390 µs and FET1 opens for ≥ 2.64 s. The cell returns to its OCV. Residual E-8 (conservative): the terminal may sit below 2.2 V during the UVK response only.

### 5.3 Coverage and prompt interruption (F3)

**Kill-chain timing:**
- diode-OR ≤ 50 ns + U_T B→Q ≤ 57 ns at 1.8 V [S] + Q_K gate 270 ns + FET1 gate ≤ 1 µs [E] = **1.38 µs**;
- plus the comparator tPD: 4 µs [S] at ≥ 100 mV overdrive, 20 µs [E; TI-5] below.

U_T tw = **2.64–6.85 s** [C/E; B-S3] (round 7b: R 499 kΩ 1 %, C 10 µF X7R 0805 16 V; was 100 kΩ / 1.0 µF, 63–124 ms). The LVC1G123 K at 10 µF is not tabulated [U], so B-S3 measures it. Q_K is driven rail to rail. While Q_K holds FET1's gate low, DO sources ≤ 0.81 mA; Q_K V_DS ≤ 81 µV ≪ FET1 VGS(th) min 0.7 V, so FET1 is fully off. V_B stays ≥ 2.06 V during tw (≥ 1.8 V TLV3012B, ≥ 1.65 V LVC1G123).

**Sweep.** A pack-region fault R_f (0–5 Ω) from PACK+ to GND, at each cell state (new ESR min/max; EOL 25/15/5/0 °C) and V0 (float max, V_END, VDL max), with least-favourable R3, FETs, fuse and trip values. The outcomes are:
- **B:** BST2 trips;
- **U:** UVK trips;
- **S:** IC VSHORT, with VDD held, ≤ 560 µs;
- **O:** IC VDIOV1, ≤ 128 ms;
- **R:** residual.

The table is `out.md` §6c. Every bolted and low-resistance point (≤ 0.3 Ω) is B or U in **≤ 38 µs**. The longest B or U response anywhere is 466 µs. Round 7b adds two keys: **L** (LOT trips in both modes) and **Li** (LOT trips in the idle mode only).

**Residual (round 7b): none on the 0–5 Ω grid, in either mode.** The 44 points that were round 7's residual (1.5–5 Ω, ≤ 1.31 A, ≤ 3.43 W at the fault site) are now L points. The bands that remain above 5 Ω are stated in §5.3b.

**Nuisance immunity:**

| Check | Margin |
|---|---|
| BST2 vs U_P limit (ILIM max × R3 max, 60.6 mV) | 12.1 mV |
| BST2 vs U_P turn-on inrush (41.1 mV) | 31.6 mV |
| BST2 vs a limit overshoot faster than tLIM | **[U]** → B-S2/EL-2 |
| UVK vs the lowest legitimate terminal | 122 mV |

**BST2 is not a second independent disconnect.** U_T or Q_K open loses BST2, UVK and LOT together, and a FET1 short or an R3/VINI sense open defeats them too. The remaining protection in each case is the IC's DO path (where VDD holds), U_P downstream, and the fuse. The FMEA is in `out.md` §6c.

**Proof obligations:**
- **EL-2:** SPICE of BST2/UVK → U_T → Q_K → FET1 at 1.8 and 3.4 V, low overdrive.
- **TI-5:** tPD at 20–100 mV overdrive.
- **TI-2:** CSD83325L ISM pulse width.
- **B-S1:** bolted and soft pack-region shorts at EOL-equivalent ESR, cold.
- **B-S2:** U_P turn-on into max C and TX bursts, with no trip.
- **X-ESR:** incoming ESR ≥ 0.5 × DC max.

**Fallback** if TI-5 or EL-2 fails: a TLV4041-class comparator (integrated reference, faster) in the same position.

### 5.3b LOT: low-trip channel on R3 (round 7b; lead ruling Q-L2)

The lead did not accept round 7's 1.5–5 Ω residual (3.43 W at a fault site in a wall device is a fire risk). LOT is a third input to the same kill chain (diode-OR → U_T → Q_K → FET1). The numbers are in `out.md` §6c-L.

**Why the threshold uses resistance, not current.**
- The worst normal filtered session current is **0.397 A** [C]. It covers:
  - η 0.80 (the B-E1 floor, not 0.85);
  - 300 cd/m² with the ACT load;
  - the BT1 top-off drawn from the store during the session (the "plus charge" part of the ruling);
  - TX bursts at the FW-TX1 cap, through τ_D.
- With a 15 % margin, a current-only threshold would sit at ≥ 0.456 A. But a 5 Ω fault at VDL max (EOL, 0 °C) draws only 0.430 A, so no current threshold can reach the top of the band.
- The session load is constant power, which looks like ≥ 5.4 Ω, while a fault is a plain resistor. So LOT compares the filtered current against k × the cell voltage, which is a **resistance threshold** valid at any charge level.
- Charging current through R3 has the opposite sign and cannot trip LOT. Store charging therefore needs no margin of its own; LOT is a discharge-only detector by construction.

**Circuit (cell domain, VSS = cell−, supply V_B):**

| Ref | Part | Function | Key values |
|---|---|---|---|
| R_D, C_D | 100 kΩ 1 % / 1.0 µF X7R | delay on VINI | τ_D 74–126 ms [C/E] |
| U_A | TI **LPV821DBVR** (SNOSD36A, Dec 2017) | zero-drift amplifier, G = 1 + 1.00 MΩ / 10.0 kΩ (0.1 %) = 101 | VOS ≤ 10 µV, IQ ≤ 0.79 µA at 25 °C, 1.7–3.6 V, abs max 4.0 V, differential input ±0.3 V abs [S] |
| R_KT, R_KB, C_K | 1.00 MΩ / 1.60 MΩ, 0.1 % 25 ppm/K (E192) / 100 nF C0G | U_L IN− = k × cell+ (Kelvin), session k | k 0.6149–0.6159; τ_V 57–66 ms |
| R_KI, Q_G | 35.2 kΩ 0.1 % / DMN2041L-7 | idle leg ∥ R_KB (Q_G on = idle) | k 0.0332–0.0334 |
| Q_INV, R_G2, C_G | DMN2041L-7 (gate = DISCH_P via 100 k / 1 M) / 2.2 MΩ / 4.7 µF X7R | Q_G's gate: pulled low at once on a grant, re-enhanced slowly after it | idle re-engages 0.93–15.0 s after DISCH_P falls [C/E] |
| U_L | TI TLV3012BIDBVR | comparator into node T | VOS ≤ 9 mV, hys 2–8 mV, IQ ≤ 3.6 µA [S] |
| D_OR3 | RB751S40 | diode-OR with BST2 and UVK | — |
| U_T (changed) | SN74LVC1G123, 499 kΩ 1 % + 10 µF X7R 0805 16 V | hold-off for every trip | tw 2.64–6.85 s [C/E; B-S3] |

The round-7b change from 1 % E96 to **0.1 % E192** divider resistors moved the session edge from 4.95 Ω (just inside the band) to **5.01 Ω**. It costs ≤ 3.3 µA more divider current.

**Fail-safe direction:**
- DISCH_P low, missing, or V_SYS off → Q_INV off → Q_G on → the idle threshold, which is the most sensitive.
- Q_G open → the session threshold applies always, which still covers 0–5 Ω.
- U_A or U_L dead → LOT is lost; BST2, UVK and the IC are unaffected. This is latent and is caught by the B-L1 production test.

**Operating limits:**
- U_A runs inside 1.7–3.6 V from UVK (2.26 V) to the float max (3.411 V).
- It sees > 3.6 V only in the overcharge-fault rows (≤ 3.784 V, below the 4.0 V abs max), and LOT is not credited there.
- Its differential input stays below 0.1 V.

**Thresholds** (fault current that trips U_L; earliest is the false-trip side, latest the detection side) [C]:

| Terminal | Session earliest–latest | Session R_th (latest) | Idle earliest–latest | Idle R_th | Worst normal current |
|---|---|---|---|---|---|
| 2.256 V | 0.407–0.427 A | 5.28 Ω | 19.2–27.2 mA | 83 Ω | below the normal domain |
| 2.500 V | 0.451–0.473 A | 5.28 Ω | 21.6–29.7 mA | 84 Ω | below the normal domain |
| 2.800 V | 0.506–0.530 A | 5.29 Ω | 24.5–32.7 mA | 86 Ω | 0.358 A |
| 3.411 V | 0.617–0.644 A | 5.30 Ω | 30.5–38.9 mA | 88 Ω | 0.290 A |

**False-trip analysis [C]:**

| Case | Margin |
|---|---|
| Session, steady load plus TX bursts. Covers 0/5/15/25 °C, new and EOL cells, η 0.80, the IN− dip through τ_V min, and every point with burst-min ≥ 2.50 V (firmware ends the session there). Worst case: 2.543 V, 25 °C, 0.397 A against 0.458 A | **×1.155** (≥ ×1.15) |
| Session start: IN− rises from idle to session (τ_V max) while the current rises (τ_D min), with U_P's inrush charge added | **×1.161** |
| Session end: the filtered current decays in ≤ 0.37 s; Q_G needs ≥ 0.93 s to re-engage the idle threshold | ×2.5 in time |
| Idle: board standing draw plus U_P ISD at 85 °C, 59 µA, against 19.2 mA | ×327 |
| Charging, any mode | never trips (VINI ≤ 0) |
| Below V_END (firmware failed to stop) | a trip here is a wanted second UV stop |
| Firmware defects (continuous TX, backlight above the 300 cd/m² cap) | may trip → store off, line only (safe direction) |

**Coverage and hold-off:**
- **Edges** (the largest R_f LOT still trips on, least-favourable values): **session ≥ 5.01 Ω** and **idle ≥ 84 Ω** at every cell state and V0.
- **Response:** in the idle mode, ≤ **10 ms** over the whole former band. In a session, ≤ **786 ms**; this is slowest just inside the 5 Ω edge, where the overdrive is smallest.
- **Hold-off:** FET1 is then held off for tw ≥ 2.64 s and retried.
  - A persistent fault conducts ≤ 786 ms per ≥ 2.64 s, a duty of ≤ 23 %.
  - The worst grid point's fault-site average (its own response × its own power) is ≤ **0.392 W** in a session and ≤ **0.008 W** idle.
  - Round 7 was 3.43 W continuous. The peak, 3.43 W at 1.5 Ω, now lasts ≤ 10–786 ms per retry.
- **Observability:** firmware sees every trip (≥ 263 samples at 100 Hz) and NVS-latches on the pack-region signature. The hardware hiccup continues regardless until the IC powers down at VDL.

**Remaining bands (stated):**

| Band | When | Bound | Ends |
|---|---|---|---|
| R_f > 84 Ω | any | fault site ≤ 0.133 W | cell discharge to VDL; firmware latch (CELL−_S) |
| 5.01 Ω < R_f ≤ 84 Ω | **only while DISCH_P is granted** | ≤ 2.20 W at the session edge, falling as 1/R_f; energy ≤ one session's store energy (2.7 kJ, float → V_END) | DISCH_P falls (firmware V_END or session end; permit fail-off ≤ 273 ms if the heartbeat stops) → idle threshold within ≤ 15 s → trip ≤ 10 ms |
| A fault masked by the store charger feeding PACK+ | any | the cell supplies less than the trip current; the charger supplies ≤ 192 mA | the charge permit; the existing charger-feed row (V19) |

**FW-LOT (firmware, not credited):** in a session, if the measured cell current exceeds 1.3 × the expected P/V for > 1 s, end the session so the idle threshold applies, then NVS-latch and report. This shortens the 5–84 Ω session band to about 1 s plus the idle delay.

**Standing drain and install-by:**
- LOT adds ≤ **8.46 µA** on the cell in idle (typ 7.42): U_A 1.18 [E: the 25 °C max × 1.5, as no over-temperature max is published], U_L 3.6 [S], divider 3.67.
- In a session, R_G2 adds ≤ 1.6 µA and the gain network ≤ 3.4 µA.
- U_T's ICC (20 µA max) is unchanged by the longer tw.
- V8 rises 41.3 → **49.7 µA**, and the install-by falls **24 → 22 days** (§7.6).

**FMEA additions** (`out.md` §6c):

| Failure | Effect | Detection |
|---|---|---|
| U_A or U_L no trip | the 1.5–84 Ω band returns to round 7 | latent; B-L1 at production |
| U_L stuck high | one tw, then FET1 back on; node T held high masks later BST2/UVK edges | one unexplained trip on CELL−_S → firmware latch + service; B-L1 |
| Q_G open | session threshold always | latent; B-L1 idle case |
| Q_G short, or Q_INV open | idle threshold during sessions → trips on the first session | the store never discharges (safe) |
| C_D open | TX bursts trip LOT in sessions | session trips (safe) |

**Proof obligations:**
- **EL-6:** SPICE (TI LPV821 and TLV3012 models) of the start and end transients and the TX bursts at 2.5 and 3.41 V.
- **B-L1:** resistive faults of 1.5–100 Ω on PACK+ in both modes, at EOL-equivalent ESR and cold; record the trip time.
- **B-L2:** a 300 cd/m² session with TX forced at the FW-TX1 cap and a BT1 top-off at 2.5 V, with no trip over 30 min.
- **B-S3:** U_T tw with the 10 µF timing capacitor.

**Stock (findchips, 2026-12-14; sourced; authorised status unverified):** LPV821DBVR: Mouser 4 pcs ($1.57–3.20), TME 1,182 ($1.22–1.93), Chipstock 14,620. Digi-Key and TI direct were not checked [U]. **Mouser stock is thin**, so EL-4 now includes the LOT parts. The 0.1 % 1.00 M / 1.60 M / 35.2 k resistors and the 100 nF C0G were not scraped [U].

### 5.4 Retry stress (F4)

Persistent pack-region short, with hardware retrying every tw min:

| Item | Value | Limit |
|---|---|---|
| Peak current (ESR min 0.5 × DC max [E]) | 31.9 A | FET ISM 52 A [S] (pulse width TI-2) |
| Interrupt bound without an ESR assumption | 116 A | fuse breaking 200 A [S] |
| Duty | ≤ 1.8e-4 (was 7.3e-3 with the round-7 tw) | — |
| Fuse I²t per pulse | 0.0059 A²s | 22 % of 5.89 A²s melting = 1.30 A²s (repetitive derating [E]) |
| Fuse RMS | 0.047 A | In 1.6 A |
| FET pair average | ≤ 0.07 mW | — |
| Cell drain in hiccup | 1.72 mA (pulses 0.60 + DO contention 0.81 + U_T 0.28 + standing 0.040) | — |
| End state | ≈ 118 h to VDL → IC power-down; no further edges without a load path | — |

**Second source, the charger into a PACK+ short:**
- With firmware alive: ≤ 192 mA until CHG_CMD stops on the CELL+_S/PACK+ signature (≤ 210 ms + 273 ms).
- With firmware hung and the request running: impossible, because a hung MCU stops HB, so the grant falls in ≤ 273 ms (P3). Round 6b's "/CE low with firmware hung" residual is **closed by the permit**.
- The remaining case is a firmware defect that keeps HB running (P5): ≤ 192 mA continuous, ≤ 0.75 W at the fault site, line draw = V3. **Residual → rev 10 (V19).**
- BQ25173 pass shorted: ≤ I_OS max 0.459 A until U90 OS / firmware (rev-9 bound).

**Single-point failures:**
- Q_K shorted, U_T stuck high or R_DO open → FET1 off (safe; firmware sees DO-off with the IC normal).
- U_T or Q_K open → latent; the IC and the fuse remain; B-S1 at production.

### 5.5 L-I: fused bypass (accepted) → #10 requirements

- **L-I-1:** phase-2 DRC net classes for unfused cell+ and the cell−/R3 island, with custom clearance rules for C-2/C-3/C-6, checked in CI.
- **L-I-2:** a pack-region short trigger fixture (B-S1).
- **L-I-3:** heat-shrink sleeving on the + tab and Kapton under the can, inspected at assembly.
- **L-I-4:** B-F2, fuse total clearing and containment on the fused bypass at 0 °C EOL-equivalent.

**Pre-fuse cell+ shorts get no fuse credit.** They are controlled only by C-1, C-2 and L-I-3. No generic ≤ 120 s clearing figure is claimed.

### 5.6 Construction rules [E] (unchanged except C-6)

- **C-1:** fuse on the + pad, ≤ 5 mm of copper.
- **C-2:** 1 mm around unfused cell+ on every face, with no vias.
- **C-3:** a cell−/R3/FET1-source island ≤ 10 × 10 mm, with a 1 mm keepout from PACK+; VSS/VINI Kelvin.
- **C-4:** leads clinched; no test points on unfused copper.
- **C-5:** conformal coat on the island.
- **C-6:** only ≥ 1 kΩ series elements (R_BS 1 k, the BST2 input 1 k, the UVK divider) may bridge PACK+ or cell+ to the island; capacitors on PACK+ are series pairs.
- **C-7:** a post-fuse strip ≥ 2 mm wide, with Kapton under the can.

## 6. Charger

V_BR → TPS61023 (V_PRE 3.678–3.921 V) → BQ25173 → PACK+ → cell+, returning through FET2/FET1/R3. The path is 256 mΩ and the headroom at float is 0.268 V ≥ 0.255 V.

- **Overdischarge restart** through the FET1 body diode: headroom 0.423 V ≥ dropout 0.278 V; ≤ 153 mW in the diode until VDL.
- **R_ISET 1.74 kΩ → 154/172/192 mA.** The branch asks 0.2685 A at V_BR 3.30 V, and the V_BR loop limits it (EL-1).
- **Charge duty 57.75/60:** 2 s rest + 250 ms permit re-grant per minute.

**H-STORE-ISET:** the fixed R_ISET is reviewed before production against EL-1 and the bench.

## 7. Recharge (F5, F6, F7)

### 7.1 Firmware rules

- Every declaration happens only at a rest reading, where est = (reading − abs)/(1 + rel) − RELAX ≤ true OCV.
- **V5** is declared when the slowest estimate is ≥ V5_fw. V5_fw is the lower of the fixed table (max over EOL and new-max) and the in-situ C estimate − 10 %.
- **FW-4 split:**
  - D_pre = 2 % urgent-RX allowance below V5 (bounded, ruling F3);
  - 10 % from V5 to full;
  - free after full.
- **Missed rest:** rescheduled ≤ 5 s after the blocking event. It resets the settled run, and every declaration is scored with one missed rest added.
- **Wakes** start a new session.

### 7.2 BT1 first and READY (F5)

**BT1 READY, worst case:**
- 19.5 F (15 F + 30 %) × 2.420 V / 40 mA = 1179.7 s;
- + HU14 admission 2.3 s;
- + one HU cadence 10 s;
- = **1192 s (19.87 min)** [C/S].

**Handshake:** HU READY (HU3) → wait 2 s → start CHG_CMD.

**READY lost** (MODE = 1 or HU13 expiry) → CHG_CMD stopped at once and BT1 has priority. Re-entry takes ≤ 52 s. With (c) only paused, its worst margin would be +21 s (< 60 s). So **a READY loss restarts (c)**, as a wake-class event; this is a rev-10 assumption.

**Rev-10 overlap assumption:** the store and BT1 below READY never charge at once. A READY-band top-off can overlap a session; that is the §1.2 debit.

**Reset:** the store charger is off until a fresh CHG_CMD re-arm, and BT1 charges by default.

### 7.3 Targets and margins (F6)

`out.md` §5c covers 15 and 25 °C rooms, cell = room and room + 2 K, EOL and new-max, window B, the FW-4 split, and BT1 full or empty ((c) counted from READY).

| Cadence | (a) worst margin | (b) | (c) | Pass ≥ 60 s |
|---|---|---|---|---|
| 60 s only | 58 s | 358 s | −2 s | ✗ |
| **Adaptive** (15 s rests while the estimate is within 30 mV below V5) | **103 s** | **358 s** | **73 s** | ✓ |

The adaptive cadence is the smallest fix: a missed rest near V5 then costs ≤ 15 s. Settled-run readings stay on the 60 s grid.

The 250 ms per-rest permit re-grant is modelled (§4.4). It moves no worst-case declaration off its cadence slot, so the margins are unchanged against the round-7 pre-permit run.

**Double-empty start:** BT1 READY ≤ 19.87 min, then (c) ≤ 43.8 min, so store V5 is reached ≤ **63.7 min** from the start (info). HVAC control is ready at BT1 READY. Until store V5, a wake runs line-only (dimmed, "Saving power").

### 7.4 Guaranteed charge current (dark, 1.232 W; `out.md` §5)

| State | I_CHG min |
|---|---|
| DK, contract | 154 mA |
| DK with BT1 top-off | 120 mA |
| RX 20 % with BT1 top-off | 96 mA |

### 7.5 Option B at 5 °C (L-C exception) and the no-charge floor (F8)

- **Window B** (E-3 taken conservatively as can ≥ 0 °C, + 1 K offset + 2 K lag): the nominal cold edge is 4.3 °C.
  - Charge is **guaranteed blocked below 3.01 °C** (lowest falling edge over all tolerances).
  - Charge is **guaranteed allowed above 5.57 °C** (highest rising edge).
  - Between those two, it depends on the unit and the direction.
- In a steady 5 °C room, charging needs ≥ 0.57 K of powered rise (an estimate until TH2).
- With no rise, the Should is met on carried-over charge: 12.1 min with CO on.
- With CO held off (a steady 5 °C cell below its edge), discharge runs through FET2's body diode: **6.8 min**. This is the **L-C exception**, a Should-tier miss accepted pending TH2; it is not a pass.
- At 0 °C the figures are 9.9 / 5.1 min (info).
- **Q-L1 (ruled, round 7):** the floor stays at 3.01 °C guaranteed-off and 5.57 °C guaranteed-on. The lead's "≈ 5.6 °C" was the Option B edge, not a hard floor.

### 7.6 Unpowered storage: install-by is conditional (F7)

**Conditions (all must hold):**
- stored at 0–25 °C;
- shipped at 2.95 ± 0.05 V;
- a new cell (C ≥ 680 F × 0.75 at 0 °C = 510 F);
- cell leakage ≤ 70 µA (the 72 h value used as a bound [S]);
- board ≤ 49.7 µA max (V8; round 7 41.3 + LOT 8.46). The max includes U_T ICC 20 µA; the typical board draw is 21.8 µA.

| Start | Case | I µA | days → VDL max | days → 2.2 V |
|---|---|---|---|---|
| 2.90 V | max | 119.7 | **21.9** | 34.5 |
| 2.90 V | board typical | 91.8 | 28.6 | 45.0 |
| 2.95 V | max | 119.7 | 24.4 | 37.0 |

**Install-by: 22 days (conditional)** to the latest VDL (round 7: 24 days; LOT adds ≤ 8.46 µA). After that the first charge uses the automatic body-diode restart. To 2.2 V it is 35 days; below 2.2 V firmware refuses charge and asks for service. The round-6b 43 days is withdrawn. Shipping class is H-SHIP-UN3508 (unchanged).

## 8. Vent, gas path and layout rules (H-STORE-VENT, bench-verify)

**Ruling 7717874323 (F8): no supplier-answer dependency.** The vent design must tolerate a vent at **either** end, and the vent location is inspected on the first samples before the enclosure is printed.

### 8.1 Design (mechanical #9 7713123966; room-side venting only)

- **−y vent (primary):** vent hood **VH** in AISI 304, 0.3 mm, on plate pins, heat-staked, with no adhesive.
  - End wall at y −31.6…−31.9, x 28–48, z 1.2–23.3; lid at z 23.0–23.3; −x flange at x 27.7–28.0.
  - Outlet on +x with a 1.5 mm lip, ≥ 3 mm from the vent.
- **Gas path:** VH → a channel at x 47.25–52.3 → right-wall slots (four 1.6 mm slots, ≈ 122 mm²; UX accepts V1 ≈ 45 mm² or V3 ≈ 115 mm²). Dam ribs at y −21.5…−20.
- **+y (lead-end) tolerance (new, F8):**
  - no sealed pocket at either end;
  - the lead end gets a free path along the cell to the same channel, with no potting and no foam seal over the lead-end shoulder;
  - the protection block (≈ 6 × 8 mm BST2/UVK plus the permit logic) keeps ≥ 3 mm from the can's lead-end face, and its parts sit beside the cell, not over its axis;
  - the absorber is sized for the **whole can's electrolyte** as a worst case (mechanical MECH-2).
- **Never** into the wall cavity; never at the terminals, the board or the panel.
- **V-0 zone:** plate x 22–52.3, y −42…−16, plus the right wall.

### 8.2 E-M1, slot end at −32.4

A 1.25 mm web remains to the M2.5 hole at (+44.3, −35) (pending MECH-1). Electronics needs an NPTH with a Ø6 copper-free ring. The protection and permit parts sit at the +y lead end and beside the cell, so nothing moves toward the slot end [C; verify at layout]. The NTC pads at (+26.5, −7) are outside zone (b).

### 8.3 E-M2, copper-free zones (layout rules, both faces)

- Zone (a): x 47.75–51.8, y −32.4…−20.
- Zone (b): x 24.0–28.25, y −32.4…−22.

No outer copper or footprints in either zone. Inner GND is allowed only ≥ 0.5 mm from any edge [E]; solder mask is not insulation. L-A is still open.

### 8.4 V-0 parts and NTC gate

- **NTC gap pad:** Bergquist GPVOUS-0.040-01-0816 (540 authorised; $25.57 @1 per sheet). V-0 at 1.0 mm [U].
- **Absorber:** aramid or glass non-woven [U].
- **B-N1:** NTC against a can thermocouple at 5/25/45 °C and during charge. Pass: |ΔT| ≤ 1.0 K and ramp lag ≤ 2.0 K, including an inhibited 5 °C start.

### 8.5 Acceptance conditions (mechanical and UX)

- **Probe access:** a 1.6 mm probe must not reach any live conductor, including VH.
- **Slot variant and area** are on the drawing, with no light leak.
- **V-0** at the actual thickness.
- **First-sample vent inspection** (E-6 replacement).

## 9. Rev 10 VA inputs (owner: the H-VA-FAULT agent)

Baseline rev 9 @ 0253714:
- I_OS 360/406/459 mA;
- first second 16.94 VA (limit 17);
- persistent fault 5.085 VA (limit 5.1);
- state D 3.20803 VA.

**Inputs only.** The full table is `out.md` §7 (aligned with this list):

| # | Input | Value |
|---|---|---|
| V1 | V_BR capacitance added | +54 µF nom, +65 µF max |
| V2 | U90 enable extra time (I_OS min/nom/max) | +0.63/+0.56/+0.50 ms |
| V3 | Charger branch, loop active | 0.2685 A |
| V4 | Charger branch, loop failed | 0.2953 A |
| V5 | Delta vs the S5 charger | +130 mA |
| V6 | Charger sequencing | EN/ /CE off by default; no overlap with WIN or U90 inrush |
| **V7** | Always-on 3V3 load | **2.42 mW** (was 1.10: + NTC worst 0.93, grant pull-downs 1.09, permit logic 0.13, pumps 0.07, STAT pull-up 0.03) |
| V7b | V_BR pull-ups | 0.120 mW |
| **V8** | Cell-side standing draw | **49.7 µA max** (typ 21.8; round 7b + LOT 8.46); 42.2 µA after a UV trip |
| V9 | Store thresholds | V_RES 2.57, V_END 2.520 (burst-min), UVK 2.256–2.368, VDL 2.340–2.455 V |
| V10 | TPS63802 behind U_P | unchanged |
| V11 | Debit per TPS63802 enable | 0.25 mJ + IQ × t_on |
| **V12** | Backfeed | U_P OFF blocks; U_P ON counted as a V_BR source ≤ 0.434 A, stopped by VCU; RCB/PFM not credited |
| V13 | U_P RILIM 825 Ω | ILIM 1.09–1.81 A |
| **V14** | ADC | CH11 = CELL−_S; ranges as in §5.2; ≥ 100 Hz |
| **V15** | 74HC165 bits | U_P FLT, STAT, NTC_OK, RB_CHG_P, RB_DISCH_P (+ RB_P_C, RB_P_D optional) |
| **V16** | Permit inputs | GPIO55/54 dynamic; FW_CHG_OK removed; 0 extra GPIO |
| **V17** | Kill-chain + LOT draw (cell only) | ≤ 39.5 µA (typ 16.6; in V8); for tw (2.64–6.85 s) after a trip U_T ≤ 280 µA + DO 0.81 mA |
| V17b | V8 replenishment (line, dark) | ≤ 0.576 mW, inside the dark-charge allowance |
| **V18** | BT1 order / interlock | BT1 outside the permits (CHG_INH default allowed, #10); store CHG_CMD only after READY + 2 s; READY loss stops it; B-I1 and the DISCH OR withdrawn |
| **V19** | Line, first second, faults | store first second unchanged (charger and U_P off until re-arm); **BT1 may charge at reset (delta, Q-H1)**; firmware-defect charger feed into a PACK+ short ≤ V3 continuously (P5 residual); pass short ≤ I_OS max |
| **V20** | New protection parts | TLV3012BIDBVR ×2, SN74LVC1G123DCUR, DMN2041L-7 ×4, RB751S40 ×2, R_BS 1 k, C_B 22 µF, UVK 866 k / 1.00 M 0.1 % + 220 pF, **U_T 499 k 1 % + 10 µF X7R 0805 16 V**. **LOT (7b):** LPV821DBVR, TLV3012BIDBVR, RB751S40, DMN2041L-7 ×2 (Q_G, Q_INV), R_D 100 k 1 % + C_D 1.0 µF X7R, gain 1.00 M / 10.0 k 0.1 %, R_KT 1.00 M / R_KB 1.60 M / R_KI 35.2 k 0.1 % 25 ppm/K + C_K 100 nF C0G, R_G2 2.2 M + C_G 4.7 µF X7R, Q_INV gate 100 k / 1 M |
| **V21** | Permit block | SN74AUP2G17 ×2, AUP2G14, AUP1G74 ×2, AUP2G08 ×3, TLV3012B ×2, TPS3831K33, BAT54S ×2, BAT54 ×2, 47 k / 33.2 k; replaces U151/U153/U154 |

Venting is room-side only (§8). The V-0 and E-M2 zones and L-I-1…4 are layout requirements for #10.

## 10. Sourcing, holds, questions and bench gates

### 10.1 Sourcing (H-STORE-SRC)

From `out.md` §8, fetched 2026-12-14 15:05 Pacific; listings, not quotes.

| MPN | Role | Authorised stock | Executable @1 / @10 / @100 |
|---|---|---|---|
| HSH1840-3R8857-R | store | 414 (Mouser 374, TTI 40); MOQ 480 | $26.32 / $17.68 / $17.67 |
| **S-82A1ABT-I6T1U** | protection IC | **87 (Verical only), MOQ 1250** | **none** |
| TPS22950CDDCR | U_P | 19,049 | $0.98 / $0.70 / $0.56 |
| CSD83325L | FET pair | 365,325 | $1.01 / $0.46 / $0.24 |
| WSL2512R0330FEA | R3 | 83,514 | $0.34 |
| 3403.0168.24 / .11 | fuse | 7,192 / 4,766 | $0.74 / $0.74 / $0.49 |
| TLV7042DDFR | NTC window | 18,142 | $1.86 / $1.36 / $1.11 |
| B57861S0103F040 | NTC | 253,741 | $1.40 / $0.92 / $0.76 |
| TPS63802DLAR | store converter | 21,984 | $3.40 / $2.55 / $2.10 |
| TPS61023DRLR | pre-boost | 25,017 | $0.38 / $0.28 / $0.19 |
| BQ25173DSGR | charger | **scraper gap [U]** (TI-3) | — |
| DMN2041L-7 | Q_K, Q_OV, Q_EN1/2 | 3,523 | $0.04 |
| RB751S40T1G | OR diodes | 56,086 | $0.04 |
| LPV821DBVR | LOT amplifier (7b) | findchips 2026-12-14: Mouser 4, TME 1,182, Chipstock 14,620; authorised status [U] | $1.22–3.20 [S] |
| TLV3012BIDBVR | BST2, UVK, LOT, permit comparators ×4 | Mouser 3,019 (manual check 2026-12-14 15:56 PT) | $1.63–$3.35 [S]; split [U] |
| SN74LVC1G123DCUR, SN74AUP2G17/2G14/1G74/2G08, TPS3831K33DQNR, BAT54S/BAT54, C0G 470 nF 1206/1210 | U_T + permit block | **not scraped [U]** | [U] |

**H-STORE-SRC, two pre-freeze requirements (unchanged):**
1. **Cell.** Single source, 414 in stock. A buffer-stock decision (lead) and a qualified second LIC source are needed before a larger build. HS1225 is reserved volume only.
2. **Protection IC.** A qualified fallback is needed before freeze; none is qualified today. Candidates are an ABLIC custom-threshold order (A-3) and a BQ2970x-class OTP part. S-8240ADC is excluded (VCU = 3.8 V).

**New:** run the price scraper on the V20/V21 parts (EL-4). The C0G 470 nF value is the most likely availability problem; the fallback is 2 × 220 nF C0G in parallel, with the bounds unchanged within ±5 %.

### 10.2 Eaton items (ruling 7717874323: conservative assumption + check; none freeze-blocking)

| Item | Assumption used | Check |
|---|---|---|
| E-1 life | 0.212 V/doubling central, floor 2.0 y | H-STORE-LIFE, bench and field |
| E-2 self-discharge | 70 µA (72 h value) as a bound | storage bench on samples |
| E-3 cold charge | can ≥ 0 °C; window B ≥ 3.01 °C, guaranteed on ≥ 5.57 °C | B-N1, TH2, window-B acceptance (bench-verify) |
| E-5 min ESR | 0.5 × DC max | X-ESR incoming |
| E-6 vent | either end tolerated (§8.1) | first-sample inspection |
| E-7 lifecycle | single source | H-STORE-SRC |
| E-7b below 2.2 V | refuse charge → service | — |
| E-8 loaded excursions | terminal < 2.2 V only during the UVK response (≤ 466 µs); pulses ≤ 31.9 A at ≤ 1.8e-4 duty | B-S1 |
| E-9 terminal 3.8–3.98 V | ≤ 2 s per event (VCU), OCV ≤ 3.784 V | bench IC thresholds |

The questions in the round-6b FAE list are optional confirmations now; nothing waits on them.

### 10.3 Questions

- **Q-L1 (ruled):** 3.01 °C off / 5.57 °C guaranteed-on kept (§7.5).
- **Q-L2 (ruled, closed by design):** the residual was not accepted; LOT (§5.3b) closes 1.5–5 Ω in both modes. **New question Q-L3 (lead):** accept the stated LOT bands, namely 5.01–84 Ω only while a session is granted (≤ 2.20 W, ending when DISCH_P falls) and > 84 Ω at any time (≤ 0.13 W)? Or should FW-LOT be credited, which needs firmware review?
- **Q-H1 (forwarded by the lead to the H-VA-FAULT owner):** did rev 9's first-second 16.94 VA assume U2 inhibited at reset? If so, BT1 HOLDCHG 0.176 W at reset is a rev-10 delta.
- **Q-F1 (firmware, #10):** FW-HB1…6, rests through the permit (§4.4), the adaptive cadence, the settled-full rule and the READY-loss restart of (c).
- **L-A:** E-M2 inner-layer GND, or a full-stack keepout?
- **Mechanical:** MECH-1 (web), MECH-2 (absorber sized for the whole can, V-0), MECH-3 (slot area), MECH-4 (probe access), **MECH-5 (new):** the lead-end free path in §8.1.
- **UX:** UX-B (no charge below the cold edge), UX-C (FW-4 split), UX-D (settled-full timing), **UX-E (changed):** double-empty → store 5 min ≤ 63.7 min, with HVAC ready ≤ 19.9 min.
- **Vendors (optional now):**
  - A-1: DO into R_DO with Q_K holding, ≤ 0.81 mA for ≤ 6.85 s (was ≤ 124 ms).
  - A-3: ABLIC samples and fallback.
  - TI-2, TI-3, TI-4 (ILIM at 825 Ω), TI-5.
  - S-1: Schurter cold resistance and arcing.
- **Mine:**
  - EL-1: V_BR loop SPICE;
  - EL-2: kill chain;
  - EL-3: fallback IC;
  - EL-4: scrape the permit parts and the LOT parts (LPV821DBVR Mouser stock is 4 pcs; 0.1 % E192 resistors; 100 nF C0G);
  - EL-5: permit-block SPICE (pump, comparator, dead time) at the tolerance corners;
  - **EL-6 (new, 7b):** LOT SPICE (§5.3b).

**Holds:**
- H-STORE-LIFE;
- H-STORE-VENT (bench-verify);
- H-STORE-SRC;
- H-STORE-ISET;
- E-3 (bench-verify);
- H-SHIP-UN3508.

### 10.4 Bench gates (each needs Stefan's approval and the lithium review; none is done)

1. **B-E1:** η ≥ 0.85 (§1.4). Release-blocking.
2. Runtime at a 15 °C room, EOL-equivalent, from settled full, with the cell temperature logged.
3. V_BR loop with I_CHG 192 mA (H-STORE-ISET).
4. IC thresholds in circuit, and guarded restart by state.
5. **B-S1:** pack-region shorts over R_f 0–5 Ω at EOL-equivalent ESR, 0 and 25 °C: BST2/UVK response, tw, V_B, DO contention, residual band.
6. **B-S2:** BST2 trip on three units; no trip at ILIM max, U_P turn-on into max C, or TX bursts at V_END.
7. **B-T1:** settled-full declaration against a reference meter, with injected missed and unqualified rests.
8. **B-P1:** U_P ILIM at 825 Ω; TSD with firmware in reset; OFF-state reverse block.
9. B-F1: fuse on a FET1-shorted fixture.
10. **B-F2 / L-I-4:** the fused bypass at 0 °C EOL-equivalent.
11. B-N1 (§8.4).
12. TH2: self-heating with slots open; the 5 °C-room charge edge.
13. **B-PM (new):** the §4.5 permit acceptance matrix, plus the U_P ON divider levels at V_SYS 0.7–0.9 V.
14. **B-R1 (new):** a BT1 READY loss during store charge → CHG_CMD stops, (c) restarts; double-empty sequence timing.
15. **B-V1 (new):** first-sample vent location inspection before the enclosure print.
16. **B-L1 (new, 7b):** LOT trip on 1.5–100 Ω pack-region faults, both modes, EOL-equivalent ESR, cold; also the production test for a latent LOT failure.
17. **B-L2 (new, 7b):** no LOT trip in a 300 cd/m² session with forced TX at the FW-TX1 cap and a BT1 top-off down to 2.5 V, for 30 min.
18. **B-S3 (new, 7b):** U_T tw with 10 µF (K at large C_ext is not tabulated).

## 11. Evidence and limits

- Calculation only, on builder.mi in Docker (`elec-store-model7b2`, round 7b). No bench data, no SPICE, no schematic, no ERC/DRC.
- **Typical-only datasheet values are not credited** in any guaranteed bound. Where a bound uses an estimate, it is tagged [E] or [U] in `out.md`.
- The IC thresholds are design-guaranteed over −20…+60 °C. The comparator tPD at low overdrive (20 µs) is assumed (TI-5). The U_P ILIM band at 825 Ω is extrapolated (TI-4). The U_T ICC max dominates V8. The U_T K factor at 10 µF (B-S3) and the LPV821 IQ above 25 °C (×1.5 [E]) are not published.
- The permit bounds use AUP/TLV3012B/TPS3831 datasheet limits, ±5 % C0G and X7R 0.75–1.10. The Q_OV Ciss (≤ 2 nF) and the TPS22950 ON pull-down are [E]/[U].
- Life is extrapolated; cold C and ESR are interpolated; the self-heating rise is [E] until TH2.
- Price and stock are a dated snapshot. The permit parts are not scraped. BQ25173 is a scraper gap.

## Appendix: prior art (context only, not design input)

Another agent supplied this; no number above uses it.
- **Nest:** Google lists rechargeable lithium cells in Nest Learning Thermostat Gen 3 and Gen 4 and Nest E, and 2 × AAA in the 2020 Nest [S support.google.com/googlenest/answer/9230098]. Google says a weak no-C-wire supply can disable features or cause HVAC chatter [S answer/9251212].
- **iFixit:** its 380 mAh replacement for Gen 2/3 is explicitly smaller than the original; the OEM capacity is unverified.
- **ecobee:** the Premium and Enhanced are touchscreen models with radar [S ecobee.com].
- **Mysa:** central-HVAC units need a C wire or an adapter (≈ 3 VA each) [S help.getmysa.com].

The common approach is a lithium cell with a protection circuit, which this design follows at a lithium-ion-capacitor scale.
