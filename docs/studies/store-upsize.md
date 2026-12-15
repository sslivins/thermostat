# Energy-store upsizing study (issue #9), round 6b

Status: **planning study. Calculated, not measured.** No contract edits. Round 6b applies the lead's rulings on the round-6 questions (#9 7717583714: L-D, L-E, L-F, L-G, L-H) and Stefan's decisions (C wire or adapter assumed; LIC kept, no pouch; fixed R_ISET reviewed before production).

Round-6b changes:
- **L-F / L-D: prompt clearing by design.** A redesigned backup short trip, **BST2**, is fitted: a TI **TLV3012B** comparator with an integrated reference, powered from the cell, senses R3 and turns FET1 off through **Q_K DMN2041L-7** (DO now reaches FET1's gate through **R_DO 2.2 kΩ**). Every pack-region short that passes R3 is interrupted in **≤ 23.5 µs** at every corner (new or EOL, 0–25 °C), including the cold EOL rows where the IC's VDD collapses. It hiccups (30–182 ms off) and does not latch. I chose this over a charger-output switch (§6.2).
- **L-E: BT1 first.** After a double-empty start, BT1 charges to READY (≤ 15.1 min) before the store; (c) is counted from BT1 READY.
- **L-G: margin by design.** (a) ≤ 12 min. On the minute grid, uniform dark RX gives (c) zero margin at 5–7.5 % and fails at 10 %. **FW-4 is split**: no extra dark RX below V5, then **10 %** from V5 to full. Every target then passes with ≥ 60 s margin (§7.3).
- **L-H:** float 3.37 V accepted (≈ 7.0 y central).
- **H-STORE-ISET (new hold):** R_ISET 1.74 kΩ is fixed; it is reviewed before production (§7.1).
- **Dropped:** the Li-ion pouch carry-over section (round 6 §12). C wire or adapter is assumed.

Round-6 changes (in force unless marked):
- A standard **load switch with current limit and reverse-current blocking (TI TPS22950CDDCR, "U_P")** now sits between the fused cell and the store converter. It limits downstream faults; the round-5 BST it replaced stays retired, and 6b adds BST2 for the pack region.
- Sensing is now a **two-channel differential reading** (CELL+_S ahead of the fuse, CELL−_S at the cell − tab), so firmware sees the cell whichever FET is open.
- "15 min restored" is declared **only at settled float**. The float rises to **3.37 V** so that the Must margin, scored from settled float, is ≥ 60 s.
- *(Superseded by L-E: BT1 now charges first.)* A hardware OR gate stops BT1 charging while the store discharges; this stays.

Author: hw-electronics (claude-opus-5.5), 2026-12-14, 16:06 Pacific.

**Safety scope.** The HSH1840 is a lithium-ion capacitor (LIC), a lithium-class cell. This study is design input for the hw-reviewer's lithium review; it does not claim the circuit is safe. There is no schematic, no SPICE and no ERC/DRC. Everything below is calculation from datasheets.

**Branch.** `study/store-upsize`, branched in round 1 from `origin/hw/cr3-radar` @ 22e04ba; references merged in as documents only. Contract rev 9 is in progress on `hw/cr3-radar`; §10 gives the rev 10 inputs (owner: the H-VA-FAULT agent).

**Model and runs.**
- `hardware/power/store_upsize.py` (v6b, stdlib, imports `buffer.py` and `envelope.py`) writes `store_upsize.out.md`. Every number below comes from it unless tagged otherwise. To reproduce: `cd hardware/power && python store_upsize.py > store_upsize.out.md`.
- `hardware/power/store_prices.py` (network: findchips + octopart, exact MPN) writes `store_prices.json` / `.out.md`. Fetched 2026-12-14 15:05 Pacific (round 6 snapshot, unchanged). A 6b rerun (`elec-store-prices8`) was degraded (findchips parse errors on HSH1840 and TPS22950, octopart 403, TLV3012B empty) and discarded; the TLV3012BIDBVR figure in §4.4/§9 is a manual findchips check at 15:56 Pacific.
- Both ran on **builder.mi** in Docker `python:3.12-slim`, as containers `elec-store-prices7` (round 6) and `elec-store-model6b2` (this round). Both exited 0 and were removed (`--rm`); `docker ps -a --filter name=elec-store` is empty.
- sha256: `store_upsize.py` 4268bbb44aaa…, `store_upsize.out.md` 959f3a0fc04a…, `store_prices.json` 94e65e3a96ee…, `store_prices.py` 4fb042c6a124…. The committed files are the builder outputs, copied back unchanged.

**Tags.** **[S]** sourced (primary datasheet; distributor listing for stock and price); **[C]** calculated; **[E]** engineering estimate or design choice; **[U]** unverified.

## 0. Verdict and finding map

Basis: one HSH1840-3R8857-R at a **3.37 V** float, end of life (EOL), active-touch load (ACT), 1.232 W set point, η 0.85, 300 cd/m² cap, measured from **settled float**, **no self-heating credit** unless stated.

| Requirement | Result | |
|---|---|---|
| **Must:** ≥ 15 min + 60 s at a 15–25 °C room, from settled float | 15 °C room **16.2 min (+75 s)**; 25 °C room **19.8 min (+291 s)** | ✓ by design (no rise credit, no BT1 overlap) |
| Must if firmware declares at V_DECL_FULL without the settled rule | 14.7 min (−20 s) | not allowed: the settled rule is required |
| Must, FW-5 failed (BT1 recharge overlaps) | 15.4 min (+25 s) | information only (hardware interlock, §4.6) |
| Must at η 0.80 | 15.0 min (+0 s) | bench gate B-E1 is release-blocking |
| **Should:** ≥ 10 min at a 5 °C room, charge FET on | 12.2 min (+134 s) | ✓ if the cell is charged and CO is on |
| Steady 5 °C cell, no rise (charge FET held off, body diode) | **6.9 min** | **L-C exception, pending TH2** (§7.4); not a Should pass |
| UX: degraded reserve ≥ 60 s at 40 cd/m² | 160–200 s (5–25 °C room) | ✓ |
| UX: 400 cd/m² (stated, not a store state) | 11.4 min (15 °C room), 14.2 min (25 °C room) | stated |
| UX (a): session end → 5 min ≤ **12 min** (L-G) | worst **10.0 min** (15 °C room, EOL), split FW-4 | ✓, **+120 s** |
| UX (b): session end → settled full ≤ 60 min | worst 47 min (D = 10 % after V5) | ✓, +780 s |
| Ruling: cut-off → 5 min ≤ 45 min, counted **from BT1 READY** if BT1 is also empty (L-E) | worst **44.0 min** (15 °C room, new cell, split FW-4) | ✓, **+60 s** |
| BT1 READY after a double-empty start (HVAC control ready) | ≤ 15.1 min (BT1 first) | ✓ |
| **Pack-region short: prompt interruption (L-F)** | BST2 interrupts every row (new/EOL, 0–25 °C, float to VDL) in **≤ 23.5 µs**; hiccup 30–182 ms, ≤ 23 mA average drain | ✓ by design [C/E: TI-5] |
| Bypass (PACK+/cell+ to the cell− island, not through R3) | fuse only, ≥ 2.3 In, ≤ 120 s | residual, construction (C-6, C-7); **L-I** |
| Option B charging at 5 °C | not guaranteed by tolerance (worst rising edge 5.57 °C) | stated |

**Round-6b map (rulings #9 7717583714):**

| Item | Closure | Where |
|---|---|---|
| **L-F** prompt clearing by design | **BST2 fitted**: TLV3012B (integrated reference) on R3, cell-powered, drives Q_K on FET1's gate through the new R_DO 2.2 kΩ. Every pack-region row is interrupted in ≤ 23.5 µs, including the cold EOL rows where the IC's VDD collapses. No nuisance trip: ≥ 12.1 mV between port ILIM max × R3 max and the lowest trip. Chosen over a charger-output switch, which cannot reach die shorts on PACK+ (U_P VIN, sense dividers). | §4.1, §6.2 |
| **L-D** (follows L-F) | The BST is refitted as BST2 (not the round-5 TLV7031 circuit): standard parts, the coverage proof is the §6.2 table, no self-latch (hiccup). | §4.4, §6.2 |
| **L-E** BT1 first | Store charge held until BT1 READY (≤ 15.1 min); (c) counted from READY; BT1 top-off above READY waits for the store's V5. Store priority is withdrawn. | §7.3 |
| **L-G** (a) ≤ 12 min, margin ≥ 60 s | **FW-4 split:** no extra dark RX below V5, 10 % from V5 to full. Worst margins (a) +120 s, (b) +780 s, (c) +60 s. Uniform 10 % fails (c) at 46 min. | §7.3 |
| **L-H** 3.37 V | Kept. | §2 |
| **H-STORE-ISET** (Stefan) | Fixed R_ISET 1.74 kΩ recorded as a hold, reviewed before production. | §7.1, §11 |
| C wire / no pouch (Stefan) | Pouch carry-over section deleted. | — |

**Round-6 map** (F3, F4 and F6 text is superseded where marked):

| Finding | Closure by design | Where |
|---|---|---|
| **1** charge and reverse envelope | Drawing shows the Kelvin **VINI**/VSS connection at R3. Charge bounded by state, from the real source limit (U90 I_OS max → ≤ 0.73 A into the cell), not from the charge-OC threshold. In the depleted state, where the IC does not monitor charge OC, a new **FW_CHG_OK** gate holds CO off. Reverse feed is **blocked in hardware** twice (TPS63802 MODE = GND, and U_P's reverse-current block). Peak terminal ≤ V_PRE max 3.921 V; OCV ≤ 3.785 V. The Eaton continuous/surge envelope is question E-9. | §4.1, §5.1 |
| **2** cut-off and recovery | Sensing traced with either FET open (differential CELL+_S − CELL−_S). Timing: ≤ 210 ms to act, ≤ 0.40 mV of OCV in that time, rebound ignored (latched). 0 °C rows added. UV release and OC release are separated by IC state; guarded restart; a second fault latches "store service" (FW-OC2). | §4.3, §5.2 |
| **3** BST coverage | *[Superseded in 6b: BST2 fitted, see above.]* **The BST is retired (DNP); the footprint stays.** U_P limits any fault downstream of it to 1.09–1.81 A within 5 µs. That keeps the IC's VDD ≥ 1.537 V (≥ 1.5 V) at 0 °C EOL, so the IC's own trip, or U_P's thermal shutdown, ends the fault. No custom comparator is in the path. L-D re-ruling requested. | §4.1, §6.1 |
| **4** fuse coordination | *[6b: the pack region is now interrupted by BST2; the fuse is the third element there.]* Prospective current and clearing are now given separately for each path: downstream (port-limited; the fuse is not the clearing element), pack region (IC clears down to a 23 °C EOL cell; below that the fuse clears at ≥ 2.75 In in ≤ 120 s, with a stated containment bound), bypass (fuse ≥ 2.3 In, ≤ 120 s), and failed switch. FET pulse ≤ 32 A for ≤ 1.03 ms. | §6 |
| **5** Must margin and B-E1 | "Full" = settled float (rest OCV rise ≤ 1.0 mV/min at the 60 s cadence, with the estimate ≥ 3.264 V). The float is raised to 3.37 V, giving +75 s. BT1 overlap is blocked in hardware by an OR gate on CHG_INH. B-E1 is scoped at the converter pin: VIN 2.35–3.19 V, POUT 0.611 W plus 1.585 W bursts. | §2, §4.6 |
| **6** recharge cadence, BT1 empty | *[Superseded in 6b: BT1 first, split FW-4.]* The model now uses the firmware's real cadence: one 2 s rest every 60 s, with declarations only at those instants. The 180 s top-off is removed. With **store priority**, BT1 empty and BT1 full give the same store sequence. FW-4 is tightened to **D ≤ 5 %**. | §7 |
| **7** Option B | L-C recorded as an exception: 12.2 min (CO on, charged) vs **6.9 min** (CO off, no rise), pending TH2. | §7.4 |
| **8** fallback IC | H-STORE-SRC now holds a **separate pre-freeze requirement**: a qualified fallback protection IC, distinct from the second LIC source. No tentative part is listed as qualified. | §9 |

**Round-6 changes that move numbers:**
1. **U_P (TPS22950) in the discharge path:** +RON (≈ 76 mΩ at 2.5 V, 45 °C). The path is now 344 mΩ at V_RES.
2. **ADC tolerance 0.77 %** (two channels, differential) instead of 0.65 %.
3. **The Must is scored from settled float:** float min − relaxation − settle gap (5.3 mV at the 15 °C EOL corner).
4. **Float 3.35 → 3.37 V and V_PRE 3.76 → 3.78 V** (keeps BQ25173 headroom 0.268 V ≥ 0.255 V). At 3.35 V the Must corner would be +38 s ✗.
5. **D ≤ 5 %** dark RX until full (round 5: 10 %), because the 60 s cadence adds up to a minute per declaration. *(6b: replaced by the split FW-4, 0 % below V5 and 10 % after.)*
6. **V_RES 2.57 V, V_END 2.519 V set** (round 5: 2.56 / 2.516), from the new ADC tolerance.

## 1. Load envelope

From `out.md` §1. The radar is on VBUCK and never on the store.

| Term | W | Source |
|---|---|---|
| ACT at VBUCK (REST awake without the 2 % TX term + FW-TX1 radio 0.4427 + radar AWAKE share) | 1.0977 | [C] contract rev 9 |
| LED at the 300 cd/m² store cap (78 mA), driver input | 0.639 | [C] (400 cd/m²: 0.852; 40 cd/m²: 0.085) |
| **Store at the converter input, 1.232 W set point, η 0.85** | **0.7186** | [C]; 647 J per 15 min |
| ACT+H (BT1 recharge 0.176 W overlapping; interlock failed) | 0.7518 | [C], information only |

A TX burst adds 1.146 W at the store for ≤ 10 ms.

## 2. Runtime at EOL (F5)

EOL = C min × 0.7, ESR max × 2 [S ELX1491]. Cold factors are log-linear between Eaton's 25 °C and −25 °C rows [S; U in between]. Minutes run from **float min − relaxation − settle gap** to the earliest V_RES stop, measured on the burst-minimum terminal. The path is R3 + FET pair + U_P RON + fuse (max, hot) + copper. Extract of `out.md` §3:

| Float | Room °C | C F | ESR Ω | **min, no rise** | margin | reserve s (40 cd/m²) | +2 K | 400 cd/m² | η 0.80 | breakeven η | ACT+H |
|---|---|---|---|---|---|---|---|---|---|---|---|
| **3.37 V** | 25 | 476 | 0.140 | **19.8** ✓ | +291 s | 200 | 19.8 | 14.2 | 18.5 | 0.675 | 18.9 |
| **3.37 V** | **15** | 428 | 0.222 | **16.2** ✓ | **+75 s** | 180 | 17.0 | 11.4 | 15.0 | 0.800 | 15.4 |
| **3.37 V** | 5 | 381 | 0.352 | **12.2** (CO on) | +134 s vs 600 | 160 | 13.1 | 8.2 | 11.1 | 0.976 | 11.6 |
| 3.37 V | 0 (info) | 357 | 0.443 | 10.0 | | 150 | 10.9 | 6.5 | 9.0 | 1.000 | 9.4 |
| 3.35 V (round 5) | 15 | 428 | 0.222 | 15.6 ✗ | +38 s | 180 | 16.4 | 10.9 | 14.4 | 0.824 | 14.8 |
| 3.40 V | 15 | 428 | 0.222 | 17.2 ✓ | +132 s | 180 | 18.0 | 12.1 | 15.9 | 0.766 | 16.3 |

### 2.1 Settled float = "full" (ruling F5)

Firmware pauses charge for 2 s every 60 s (/CE high) and reads the rest OCV. It declares "15 min restored" only at a rest instant where **both** hold:
- est = reading/(1 + 0.77 %) − RELAX ≥ **V_DECL_FULL 3.264 V**; and
- the rest OCV rose **≤ 1.0 mV** since the previous rest (read resolution ±0.5 mV [E]).

**Why that implies CV.** A rise ≤ 1.0 mV in 58 s of charge needs a current below I_settle = (1.0 + 0.5) mV × C / 58 s (+ the path term). At the 15 °C EOL corner I_settle = 11.1 mA. The guaranteed dark charge current is ≥ 88 mA even with BT1 charging and RX at 30 %. So a settled reading can only happen in the BQ25173's CV taper, where OCV ≥ float min − settle gap [C].

| Room °C | Life | settle gap mV | I_settle mA | guaranteed I mA | CV implied | settled OCV V | Must min | margin | from V_DECL_FULL only (info) |
|---|---|---|---|---|---|---|---|---|---|
| 15 | EOL | 5.3 | 11.1 | 88 | yes | 3.314 | 16.2 | **+75 s** | 14.7 (−20 s) |
| 15 | new-max | 8.7 | 23.7 | 88 | yes | 3.311 | 39.2 | +1454 s | 14.7 |
| 25 | EOL | 4.9 | 12.3 | 88 | yes | 3.315 | 19.8 | +291 s | 18.1 (+183 s) |
| 25 | new-max | 8.6 | 26.4 | 88 | yes | 3.311 | 45.5 | +1833 s | 18.1 |

The last column shows why the settled rule is needed: a declaration on the voltage threshold alone gives −20 s at the Must corner. There is no top-off timer (round 5's 180 s top-off is removed, which answers review finding 6's point about elapsed time against delivered charge). "15 min restored" (UX) and "full" (Must-ready) are now one and the same state.

### 2.2 B-E1 scope (F5)

At the Must corner (15 °C, EOL) the TPS63802 sees:
- **VIN at the pin:** 3.193 V at the start, falling to **2.594 V** at the V_RES stop; **burst minimum 2.347 V**.
- **Input:** 0.719 W constant, current 0.225–0.277 A, plus 0.442 A bursts.
- **Output:** 0.611 W at η 0.85, VOUT 3.00 V. This is the V_BR side, i.e. the LED at 300 cd/m² (0.639 W) less the throttled line branch.

**B-E1 (release-blocking):** measure η ≥ 0.85 at VIN 2.35–3.19 V, VOUT 3.00 V, POUT 0.611 W steady, and with 10 ms bursts to 1.585 W POUT (TX). Repeat at the reserve load (40 cd/m²). The datasheet efficiency curve (Fig 10-9) is typical only.

### 2.3 Self-heating checks

Cell maximum = 25 °C room + 12 K = 37 °C. That leaves +11.5 K to the NTC hot-edge minimum (48.53 °C) and +33 K to Eaton's 70 °C. The IC's accuracy table covers −20…+60 °C.

## 3. Life (hold H-STORE-LIFE)

`out.md` §4. Eaton publishes only the 1000 h endpoint (3.8 V, 70 °C, ΔC ≤ 30 %, ESR ≤ 200 %) [S ELX1491]. The extrapolation (×2 per 10 °C; ×2 per k volts below 3.8 V) is a sensitivity, not an assurance.

At a 29 °C cell (25 °C room + 4 K):

| Case | 3.35 V (round 5) | **3.37 V (this round)** | 3.40 V |
|---|---|---|---|
| Central | 7.5 y | **7.0 y** | 6.3 y |
| Weak voltage benefit | 4.6 y | 4.4 y | 4.2 y |
| Floor (no voltage benefit) | 2.0 y | 2.0 y | 2.0 y |

The +20 mV costs ≈ 0.5 y central. Closing the hold needs Eaton data (E-1, now asked at 3.37 V) or an accelerated test, and TH2 for the rise.

## 4. Protection design (F1–F4)

### 4.1 Block diagram

```
 V_BR ──[TPS61023 pre-boost, EN = firmware ∧ ¬DISCH]── V_PRE 3.678–3.921 V
                                                        │
                       [BQ25173 linear CC/CV, ISET 1.74 kΩ (154/172/192 mA), VREG 3.330–3.411 V;
                        /CE: 100 kΩ pull-up to V_BR (off by default) + firmware GPIO]
                                                        │ OUT
                                                        ▼
  cell+ ──F1 Schurter UMT 250 T 1.6 A──────────────── PACK+ ──── U_P TPS22950CDDCR ──── TPS63802 VIN ── V_BR
    │ (≤ 5 mm, on the + pad)                            │          ON = DISCH (GPIO, 100 kΩ pull-down)   (MODE = GND: PFM,
    │                                                   │          RILIM 825 Ω 1 % → ILIM 1.09–1.81 A     no reverse inductor current)
    ├─ CELL+_S Kelvin (pre-fuse, ≥ 100 kΩ at the pad)   │          FLT → 74HC165 spare bit
    │                                                   │          reverse-current block (VOUT > VIN + 44 mV, 3 µs)
 HSH1840-3R8857-R            NTC B57861S0103F040 on the can (V-0 gap pad)
    │
  cell− ─┬─ CELL−_S Kelvin (new ADC CH11)
         │
   S-82A1ABT-I6T1U: VDD ← R1 1 kΩ / C1 1 µF from cell+ ; VSS Kelvin at R3 (cell side) ;
                    VINI Kelvin at R3 (FET side) ; VM ← R2 470 Ω from EB−
         │
   R3 33 mΩ 1 % (WSL2512R0330FEA)          ← cell−/R3 island (C-3)
         │
   FET1 (DO) ── CSD83325L common-drain pair ── FET2 (CO)
     ▲ gate: IC DO via R_DO 2.2 kΩ                ▲ gate: IC CO via R_G 100 kΩ
     │ Q_K DMN2041L-7 (drain on FET1 gate,        │ Q_OV pulls the gate to EB− when NOT (NTC_OK ∧ FW_CHG_OK)
     │   source VSS) ← BST2                       │
     │                                          NTC window B: TLV7042 → NTC_OK (open-drain)
   BST2: TLV3012B (comparator + 1.242 V ref) on V_B / VSS;  FW_CHG_OK: open-drain GPIO, pull-down = blocked
         V_B = cell+ Kelvin (pre-fuse) → R_BS 10 kΩ → D_B RB751S40 → C_B 10 µF
         IN+ = VINI via 1 kΩ / 1 nF ; IN− = REF via 1.37 MΩ / 100 kΩ
         OUT → D_S RB751S40 → C_S 4.7 nF ‖ R_S 22 MΩ → Q_K gate (hiccup 30–182 ms)
       EB− = board GND
```

The gate pull-downs (10 MΩ gate–source on each FET [E]) mean a dead IC leaves both FETs off: the store is disconnected, which is the safe direction. Q_K can only pull FET1's gate low (off), so a BST2 failure either does nothing or disconnects the store.

**What changed from round 6 (6b, L-F).** BST2 is fitted: a cell-powered comparator with an integrated reference, sensing R3 (through which every pack-region current returns), turns FET1 off through Q_K. R_DO 2.2 kΩ lets Q_K override DO. The round-5 BST (TLV7031, external reference) is not reused. Round 6's U_P, CELL−_S, FW_CHG_OK and the BT1 OR gate are unchanged.

### 4.2 Parts and thresholds

S-82A1ABT-I6T1U [S ABLIC S-82A1A Rev.2.4_00 Tables 2, 4, 6 (−20…+60 °C, design-guaranteed), 13]. Currents = threshold / R3 (33 mΩ ±1.3 % with TCR). From `out.md` §2:

| Item | Nominal | Range | Requirement | Result |
|---|---|---|---|---|
| Float (BQ25173 VREG) | **3.370 V** | 3.330–3.411 V | < VCL min | OK (+124 mV to VCL min, +304 mV to VCU min) |
| VCU overcharge detect (CO off after tCU 0.55–2.0 s) | 3.750 V | 3.715–3.777 V | < 3.8 V rated | OK (23 mV) |
| VCL overcharge release | 3.600 V | 3.535–3.657 V | > float max | OK |
| VDL overdischarge detect (DO off after tDL 35–128 ms, then power-down) | 2.400 V | 2.340–2.455 V | ≥ 2.2 V; < firmware V_END true minimum 2.500 V | OK (+140 / +45 mV) |
| VDU release without a charger | 2.600 V | 2.490–2.705 V | with a charger (VM ≤ 0) it releases at VDL | info |
| Discharge OC VDIOV1 (35–128 ms) | 40 mV | 1.107–1.320 A | > normal maximum 0.901 A | OK (+23 %) |
| Load short VSHORT (154–560 µs) | 60 mV | 1.197–2.456 A | — | §6 |
| Charge OC VCIOV (4.4–16 ms) | −40 mV | 1.107–1.320 A | > charger max 192 mA | OK (×5.8); not active in overdischarge [S] |
| 0 V charge inhibit | — | 0.7–1.7 V | hardware refuses charge below it | info |
| CSD83325L VGS(th) | 1.0 V | 0.7–1.4 V | ≤ VDL | OK |

**U_P, TPS22950CDDCR** [S TI TPS22950 datasheet]: VIN 1.6–5.7 V; current limit set by RILIM. ILIM = 1.18 × RILIM(kΩ)^−1.072 A (eq. 1) = **1.45 A nominal at 825 Ω**; band **1.09–1.81 A** using ±25 % (taken from the 1.15 kΩ table row and applied at 825 Ω) [C/E; TI-4]. Limit response tLIM ≈ 5 µs; thermal shutdown 170 °C with 20 K hysteresis, auto-retry; FLT open-drain; reverse-current block at VOUT > VIN + 44 mV within 3 µs; RON ≈ 76 mΩ at 2.5 V and 45 °C (interpolated); IQ 60 µA on, ISD 0.4 µA off (25 °C).

**Why 825 Ω.** The limit must sit above the normal maximum (0.901 A, +21 % at ILIM min). It must also be low enough that, at 0 °C EOL with the cell at VDL min, ILIM max × ESR does not pull the IC's VDD below 1.5 V. At 825 Ω that gives 1.537 V ✓; at 610 Ω (2.46 A max) it would be 1.25 V ✗.

### 4.3 Firmware levels and sensing (F2)

- **Sensing.** There are two ADS7953 channels, each through an offset divider referenced to REF3125, so −4…+1 V relative to GND is in range:
  - **CELL+_S** is a Kelvin tap at the cell + tab, ahead of the fuse;
  - **CELL−_S** is a Kelvin tap at the cell − tab, on the new **CH11**.
  
  Cell voltage = the difference, which is correct with DO or CO open (cell− floats relative to GND when DO is open). ADC tolerance ±0.77 %. CELL−_S on its own shows the IC state (table below).
- **Timing.** Sampling ≥ 1 kHz with a min-hold per 200 ms window. Firmware acts (U_P OFF, DISCH low) ≤ 210 ms after a crossing. The OCV falls ≤ 0.40 mV in that time (I max, C EOL). The rebound after the load stops is ≤ I × ESR (≤ 0.40 V at 0 °C EOL) and is ignored: the cut-off state latches, and restart needs V5 declared.
- **V_END** (end of the degraded reserve): set **2.519 V** on the burst-minimum reading → true terminal **≥ 2.500 V including TX bursts**, ≤ 2.539 V. The IC (VDL max 2.455 V) never pre-empts firmware: margin 45 mV.
- **V_RES** (end of the counted session): set **2.57 V**. This is the lowest 10 mV step whose reserve to the latest V_END stop is ≥ 60 s and ≥ 0.779 J at 40 cd/m², EOL, with cells at 25/15/5 °C and no rise.
- **FW-LOW:** below 2.2 V OCV, firmware refuses charge (/CE high, FW_CHG_OK low) and shows the store-service message, pending Eaton E-7b.
- **FW-NTC:** firmware reads the NTC and holds /CE high outside window B. This is a second cold/hot block behind the hardware one.

| IC state | DO / CO | CELL−_S wrt GND | Firmware reads it as | Release |
|---|---|---|---|---|
| Normal | on / on | 0 to −84 mV | normal | — |
| Overcharge (VCU) | on / off | +V_F (FET2 body) when discharging, else ≈ 0 | overcharge: /CE high, FW_CHG_OK low | VCL, or discharge |
| Discharge OC (VDIOV1 / VSHORT) | off / on | between −V_cell and 0 (load vs RVMS) | OC: U_P OFF at once | load removed: VM ≤ VRIOV (0.77–0.83 × VDD) |
| Overdischarge (VDL, power-down) | off / on | ≈ −V_cell (VM pulled to VDD) | UV: U_P OFF, latched | charger connected (VM < 0) at ≥ VDL |
| Overdischarge + charging | off / on | ≈ −0.8 V (FET1 body diode) | UV-charging | VDL |

**Guarded restart (separated by state, as the review asked).**
- **After OC:** firmware turns U_P OFF. The remaining pack load is ≤ 3.8 µA × (RVMS max + R2) = 78 mV < 0.77 × VDD, so the IC releases [C]. U_P stays OFF until a rest reading confirms the cell and V5 is declared.
- **After UV:** the IC releases only with the charger running (VM < 0) and the cell at ≥ VDL. Firmware enables the charger only with FW_CHG_OK high and the cell ≥ 2.2 V. U_P stays OFF until V5.
- **FW-OC2:** a second OC, FLT or unexplained-discharge event (OCV falling > 20 mV/h with U_P OFF) within one charge cycle latches "store service" in NVS: U_P OFF, FW_CHG_OK low, /CE high. A persistent fault therefore gets no recharge and no retry. This holds whether the fault first ended in OC or in UV with a charger attached, because the recharge permit is FW_CHG_OK, which hardware holds low unless firmware raises it.

### 4.4 BST2 parts, retired parts

**BST2 (fitted, 6b):**

| Ref | Part | Role | Stock (authorised) | Source |
|---|---|---|---|---|
| U_B | **TLV3012BIDBVR** (SOT-23-6; TLV3012BIDCKR SC-70 alternate) | comparator, push-pull, integrated 1.242 V reference, VS 1.8–5.5 V (1.65 V min operation) | Mouser **3,019**, $1.63–$3.35 | [S findchips, manual check 2026-12-14 15:56 PT; DCKR **[U]** not checked] |
| Q_K | DMN2041L-7 | N-FET, pulls FET1's gate to VSS | 3,523 | [S round-6 snapshot] |
| D_B, D_S | RB751S40T1G | supply and output Schottky | 56,086 | [S round-6 snapshot] |
| R_DO | 2.2 kΩ 1 % 0402 | DO to FET1 gate | jellybean | [E] |
| R_BS, R_S, C_B, C_S, input RC, REF divider | 10 kΩ, 22 MΩ, 10 µF, 4.7 nF, 1 kΩ / 1 nF, 1.37 MΩ / 100 kΩ 1 % | — | jellybean | [E] |

Datasheet basis: TI SBOS300C (TLV3011B/3012B), §6.8–6.10: reference 1.223/1.242/1.260 V over temperature, VOS ≤ 9 mV, hysteresis 2–8 mV, IQ 3.1 µA (25 °C), tPD ≤ 4 µs at 100 mV overdrive [S]. tPD at the low overdrive here is not tabled, so 20 µs is assumed (**TI-5**). The automated price rerun this round (`elec-store-prices8`) was degraded (findchips parse errors, octopart 403) and discarded; the TLV3012B figure is a manual listing check.

- **Retired earlier (history only):** the round-5 BST (TLV7031 with an external reference), INA186A3, REF35250, LM66100, DMP1022UFDF pairs, TPS3840 supervisors, SN74LVC1G74, TPS22918, the UV RC filter.

### 4.5 Construction rules (layout) [E]

- **C-1:** fuse on the cell + pad, with ≤ 5 mm of copper between the cell lead and the fuse.
- **C-2:** no other net within 1 mm of the unfused cell+ copper, on either face, and no vias in it. The only tap is CELL+_S, ≥ 100 kΩ at the pad.
- **C-3:** cell−, R3 and FET1 source form one island ≤ 10 × 10 mm, with a 1 mm keepout from PACK+ on every layer. VSS and VINI are Kelvin at R3.
- **C-4:** cell leads clinched and soldered; no test points on unfused copper. TP_CELL+ (fused) and TP_CELL− (behind R3) go through 1 kΩ.
- **C-5:** conformal coat on the island [E].
- **C-6:** only elements with ≥ 1 kΩ in series may bridge PACK+ or cell+ to the cell−/R3 island (6b: this includes BST2's supply, R_BS 10 kΩ, and its 1 kΩ input). ≥ 0.5 mm spacing and a solder-mask dam between them. Every capacitor on PACK+ is a **series pair** (so a cracked ceramic fails open, not short); the PACK+ net is kept minimal.
- **C-7 (new):** the post-fuse tab-to-tab strip under the cell is ≥ 2 mm wide, with Kapton between the cell can and the board.

### 4.6 Permit tracing and the BT1 interlock (F1, F5)

**Charge permit.** Charge flows only if **all** of these hold:
- V_BR is up;
- TPS61023 EN is high (firmware ∧ ¬DISCH);
- BQ25173 /CE is low (firmware; the pull-up makes "off" the default);
- IC CO is high (VCU/VCL, charge OC, 0 V inhibit);
- Q_OV is off, i.e. **NTC_OK ∧ FW_CHG_OK** (both open-drain, wired-AND; reset or high-Z = blocked).

Two of these are hardware-only (IC CO and NTC_OK). One is cell-powered (IC CO).

**Discharge permit.** The cell supplies the TPS63802 only if IC DO is high **and** U_P is ON (DISCH, pull-down = off). U_P's current limit and reverse block work whatever firmware does.

**BT1 interlock (new; F5).** BT1 is charged by U2 TPS61094, whose charge is inhibited by **CHG_INH** (pull-up = inhibit, energy-buffer §7.3) [S]. Round 6 drives CHG_INH from **SN74LVC1G32 (OR): CHG_INH = FW_CHG_INH ∨ DISCH**.
- While U_P is enabled, BT1 cannot charge, regardless of firmware.
- At reset, FW_CHG_INH is pulled up (inhibit) and DISCH is pulled down (U_P off).
- With 3V3 lost there is no DISCH, so there is no store discharge to overlap.
- The firmware rule FW-5 stays as a second layer.
- [U]: SN74LVC1G32 stock was not scraped this round; it is a jellybean logic part. The added 3V3 load is µW-level.

| Condition | Charge | Discharge | Basis |
|---|---|---|---|
| Power-up, firmware not running | off (/CE pull-up; TPS61023 EN low; FW_CHG_OK low) | U_P OFF (pull-down) | design |
| 3V3 lost, V_BR up | off (Q_OV on: NTC_OK and FW_CHG_OK both low) | U_P OFF | design |
| V_BR lost | no source | firmware, if alive on BT1 | design |
| Firmware hung, /CE low | IC CO and NTC still block; charge stops at CV float or VCU | U_P limit; IC VDL stops it | §5 |
| IC dead / VDD open | both FETs off (pull-downs): store lost, safe | off | design |
| BST2 dead (no trip) | unaffected | IC VSHORT where its VDD holds; else fuse (§6.2) | §6.2 |
| Q_K shorted (FET1 held off) | charge via FET1 body diode only | store lost (safe); firmware sees DO-off with the IC normal → "store service" | §6.2 |
| FET2 shorted | IC charge OV/OC lost; BQ25173 CV, /CE and TPS61023 EN remain; V_PRE max 3.921 V < 4.35 V surge | unaffected | §6.4 |
| FET1 shorted | unaffected | U_P limit + TSD/FLT; firmware V_END; fuse | §6.4 |
| U_P shorted (no limit) | unaffected | IC VDIOV1 / VSHORT, as round 5 | §6.4 |
| U_P open / stuck off | unaffected | store lost (safe); FLT/firmware reports | design |
| NTC open or shorted | out of window → blocked | unaffected | window comparator |
| Cell < 0.7–1.7 V | IC refuses (0 V inhibit); FW-LOW refuses below 2.2 V | — | [S] |

**Low-cell restart.** In the overdischarge state DO is off and the IC is in power-down. With the charger on, VM goes ≤ 0 and the cell charges through FET1's body diode until VDL; then DO turns on. Headroom: V_PRE min − (VDL max + 0.8 V) = **0.423 V** ≥ the BQ25173 dropout of 0.278 V. Body-diode dissipation is ≤ 153 mW normally and ≤ 0.59 W in a charger fault.

## 5. Charge-side envelope and discharge excursion

### 5.1 Charge side by state (F1)

**Source bound.** Every charge source runs from V_BR, which is fed only by U90 TPS2553 from VBUCK (I_OS ≤ 0.459 A). BT1 is on V_SYS and cannot feed V_BR [S energy-buffer §2.1]. So any current into the cell is ≤ VBUCK max × I_OS max / 2.2 V = **0.73 A** (an η = 1 bound). That is below the charge-OC minimum of 1.107 A, so **a charger fault is stopped by VCU, not by the charge-OC trip**, in every state. The review's objection to using 1.320 A as the bound no longer applies.

**Interrupted pulses.** Once the OCV is above VCU, the terminal is above it between pulses too, so tCU keeps running. OCV bound = VCU max + R1·I_OPE + I × tCU max / C(EOL) = **3.785 V**. Peak terminal ≤ V_PRE max **3.921 V** (no source exceeds it), < 4.35 V surge [S ELX1491].

| State | Path | Current bound | Duration / charge | OCV bound | Peak terminal | Independent stops |
|---|---|---|---|---|---|---|
| Normal (CO, DO on) | BQ25173 CC/CV | 0.192 A | to float | 3.411 V | 3.411 V | BQ25173 CV; IC VCU; firmware /CE |
| Charger fault (pass short / ISET open), CO on | V_PRE → cell | 0.73 A | ≤ tCU max 2 s above VCU | 3.785 V | 3.921 V | IC VCU (CO off); Q_OV (NTC_OK ∧ FW_CHG_OK) |
| Depleted (IC in OD, DO off; **charge OC not monitored** [S]) | FET1 body diode | 0.192 A normal / 0.73 A fault | until VDL release; body diode ≤ 153 mW / ≤ 0.59 W [E; TI-2] | VDL max 2.455 V, then as above | 3.921 V | **FW_CHG_OK low** (cell < 2.2 V, or OD with no charge rise) holds CO off; NTC |
| Reverse feed (TPS63802 back from V_BR) | VOUT → U_P | 0 in PFM (MODE = GND [S SLVSEU9D]) | U_P reverse block: off in 3 µs at VOUT > VIN + 44 mV; ≤ 2.7 µC per event | unchanged | V_BR max 3.066 V | MODE strap (hard); U_P RCB (hard); IC VCU |
| Power loss (V_BR decays) | V_BR caps | 65 µF × ≤ 1 V | ≤ 65 µC → 0.14 µV | unchanged | — | none needed |
| Cold/hot (any state) | CO held off | 0 | — | — | — | NTC window B (hardwired); FW_CHG_OK |

**Rev 10 residual (V12):** backfeed is **blocked in hardware** (two independent elements); the IC's VCU bound sits behind both. This replaces round 5's "bounded, not removed" all-mode claim.

**Eaton envelope:** HSH1840 rated 3.8 V, surge 4.35 V [S]. The design's worst cases are an OCV of 3.785 V and a terminal of 3.921 V for ≤ 2 s per event. Question **E-9**: the allowed duration and repetition at 3.8–3.95 V terminal.

### 5.2 Discharge-side excursion (F2)

Normal maximum store current: ACT, 300 cd/m², η 0.80, at a 2.50 V terminal less 0.3 V path: 0.347 A + burst 0.554 A = **0.901 A**. U_P ILIM min 1.088 A (+21 %); discharge-OC min 1.107 A (+23 %).

The worst firmware-failed case is an OCV just above VDL min 2.340 V when the load steps on. The IC opens DO ≤ tDL max 128 ms after detection. FET1 turn-off through DO and R_DO 2.2 kΩ is ≤ 0.5 ms (gate charge 10.9 nC via ≤ 32.2 kΩ: ≤ 501 µs [C]) and is included in the duration (`out.md` §6b):

| Load | Cell | Terminal min V | vs 2.2 V | VDD ≥ 1.5 V | Duration |
|---|---|---|---|---|---|
| normal max 0.901 A | EOL 25 °C | 2.214 | +0.014 | yes | ≤ 129 ms |
| normal max | EOL 15 °C | 2.140 | −0.060 | yes | ≤ 129 ms |
| normal max | EOL 5 °C | 2.023 | −0.177 | yes | ≤ 129 ms |
| normal max | EOL 0 °C | 1.941 | −0.259 | yes | ≤ 129 ms |
| sub-trip fault ≤ 1.320 A | EOL 0 °C | 1.756 | −0.444 | yes | ≤ 129 ms |
| U_P-limited ≤ 1.81 A | EOL 0 °C | **1.537** | −0.663 | yes (≥ 1.5) | ≤ 129 ms |

The OCV stays ≥ ≈ 2.340 V. **In normal service the terminal never goes below 2.500 V**; these rows are the firmware-failed path only. Eaton question **E-8** stays open: is the 2.2 V minimum an OCV or a loaded-terminal limit, and are ≤ 129 ms loaded excursions to 1.5 V acceptable? If Eaton says no, the envelope change is an IC variant with a higher VDL (ABLIC offers custom thresholds [S]), at the cost of reserve. That is not chosen yet.

## 6. Fault paths, clearing and containment (F3, F4)

### 6.1 Fuse

Schurter UMT 250 T **1.6 A** (3403.0168.24 tape and reel; .11 bulk) [S Schurter UMT 250 datasheet]:
- melting I²t 5.89 A²s;
- breaking capacity **200 A @ 63 VDC (UL)**;
- pre-arcing 1.25 In ≥ 60 min, 2 In ≤ 120 s, 10 In ≤ 100 ms;
- drop at In: typ 124 mV, max 300 mV.

Normal maximum current 0.901 A = 56 % of In. The review could not independently verify the Schurter fetch; S-1 stays open.

### 6.2 Per path (`out.md` §6c)

**(1) Downstream of U_P** (TPS63802, V_BR side, any converter failure).
- U_P limits the current to 1.09–1.81 A within 5 µs, and the IC's VDD stays ≥ 1.537 V at 0 °C EOL.
- Above OC max (1.32 A) the IC opens DO in ≤ 128 ms.
- In the overlap band (1.09–1.32 A), U_P heats to TSD, asserts FLT (10 µs) and firmware turns it OFF; FW-OC2 counts the event.
- **With firmware dead,** U_P cycles on TSD. Average U_P dissipation is ≤ (170 − 45) °C / RθJA = 1.19 W [C]; peak fault power ≤ V × ILIM max = 6.2 W. This lasts until the IC's UV trip, with total energy ≤ the float→VDL energy of 3.1 kJ.
- Fuse: 1.81² A² × 128 ms = 0.42 A²s ≪ 5.89 A²s. The fuse is **not** the clearing element here; that is by design.

**(2) Pack region** (the PACK+ net to GND ahead of U_P: U_P VIN, BQ25173 OUT, sense dividers, capacitors). All of this current returns through R3. Three elements act, in order of speed (`out.md` §6c, §6c-2):
1. **BST2** (new, L-F): trips at 72.7–100.3 mV on R3 (2.17–3.08 A) and turns FET1 off through Q_K in **≤ 23.5 µs** at every row [C/E: tPD at low overdrive assumed 20 µs, TI-5]. It is powered from the cell through R_BS/D_B/C_B, so the collapse of PACK+ and of the IC's VDD does not take its supply (V_B ≥ 1.93 V at VDL min; droop during a pulse ≤ 0.65 mV).
2. **The IC's VSHORT:** ≤ 560 µs + 501 µs gate (through R_DO), if its VDD holds (R1·C1 τ ≥ 0.69 ms).
3. **The fuse:** the third element, for a BST2 failure combined with a cold cell.

| Cell | V0 | I A | VDD at tSHORT max | IC clears? | BST2 interrupts (worst trip) | fuse, if both fail |
|---|---|---|---|---|---|---|
| new, ESR min [E] | 3.411 | 28.8 | 2.85 | yes | **yes, 22.4 µs** | ≥ 10 In, ≤ 100 ms |
| new, ESR max | 2.340 | 15.2 | 1.75 | yes | **yes, 22.5 µs** | ≤ 120 s |
| EOL 25 °C | 2.340 | 10.5 | 1.53 | yes | **yes, 22.6 µs** | ≤ 120 s |
| EOL 15 °C | 2.500 | 8.2 | 1.49 | no | **yes, 22.7 µs** | 5.1 In, ≤ 120 s |
| EOL 5 °C | 2.500 | 5.7 | 1.38 | no | **yes, 23.0 µs** | 3.6 In, ≤ 120 s |
| EOL 0 °C | 2.340 | 4.4 | 1.25 | no | **yes, 23.5 µs** | 2.75 In, ≤ 120 s |

All 18 rows of `out.md` §6c pass BST2; the extract above is the boundary set. The IC alone still clears down to a 23 °C EOL cell (8 °C new, ESR max).

**Why BST2 and not a charger-output switch (my L-F choice).** A switch on BQ25173 OUT removes only the charger from PACK+. A die short at U_P VIN, a sense divider or a PACK+ capacitor would still be fuse-only in a cold cell. BST2 sees every pack-region fault, because all of it returns through R3.

**BST2 numbers** (`out.md` §6c-2):

| Item | Value |
|---|---|
| Trip on R3 (REF band, 1 % divider, VOS ≤ 9 mV, hysteresis/2) | 72.7 / 84.5 / 100.3 mV → 2.17–3.08 A |
| Nuisance check: largest legitimate R3 voltage (U_P ILIM max × R3 max) | 60.6 mV, **12.1 mV below the lowest trip**; charge current makes VINI negative and never trips it |
| Response, worst row (input RC + tPD [E] + C_S/Q_K charge + FET1 gate) | ≤ 23.5 µs |
| Hiccup off-time (C_S 4.7 nF × R_S 22 MΩ, down to Q_K VGS(th)) | 30–182 ms |
| Duty in a persistent short | ≤ 7.9 × 10⁻⁴ |
| Average cell drain / power in a persistent short | ≤ 23 mA / ≤ 77 mW (all of it: FETs, fuse, copper and fault site) |
| Fuse I²t per pulse | 0.019 A²s; 0.65 A²s per second ≪ 5.89 A²s melt; average 0.02 A ≪ In, so no cumulative opening |
| FET pair pulse | ≤ 29 A × 23 µs vs ISM 52 A [S] |
| DO current while Q_K holds the gate | ≤ 0.73 mA for ≤ 182 ms per event |
| Standing draw (cell side) | 3.94 µA |

**End state in a persistent pack-region short.** BST2 hiccups. The OCV falls at ≤ 23 mA average; at VDL the IC opens DO for good (power-down). Release needs a charger driving VM < 0, which is impossible with PACK+ shorted. The time to that point is of order 11 h from a full cell [E]. Firmware sees the store fall with no load and the hiccup on CELL−_S, and latches FW-OC2 "store service" (U_P OFF, /CE high, FW_CHG_OK low).

**Downstream hard short.** An edge faster than U_P's tLIM (≤ 5 µs) can trip BST2 once. After the off-time U_P is in limit (≤ ILIM max, below the trip) or TSD-cycling with soft start, so the fault settles to the designed behaviour of (1).

**Why no latch.** A latch in the cell domain has no release short of removing the cell, which would turn one downstream edge into a service event.

**Breaking capacity:** ≤ 116 A (VCU max / R3 min, every other R = 0) < 200 A [S].

**(3) Bypass** (current that does not pass R3). Populated elements that bridge cell+ to the cell− island are only BST2's supply (R_BS 10 kΩ in series: ≤ 0.4 mA if C_B or the comparator shorts) and the 1 kΩ-series sense inputs (C-6). The rest are:
- the cell's own tabs (Eaton construction; Isc 54.3 A [S]);
- a **foreign object or insulation failure from PACK+/cell+ to the cell−/R3 island**, which neither the IC nor BST2 sees.

The fuse clears the second: I ≥ 3.7 A at 0 °C EOL = 2.3 In → ≤ 120 s, ≤ 2.6 W outside the cell. Prevention is construction: C-3 island keepout, C-6, C-7 (strip ≥ 2 mm, Kapton under the cell), C-5 coat. **This residual is flagged to the lead as L-I.**

**(4) Failed switch (double faults):**

| First failure | Second | Stopped by | Bound |
|---|---|---|---|
| FET1 short (DO cannot open) | downstream fault | U_P ILIM + TSD/FLT → firmware | ≤ 1.81 A; ≤ 1.19 W average in U_P |
| FET1 short | pack-region short | fuse (BST2 and the IC both act on FET1 only) | class above |
| IC VDD collapse (cold pack-region short) | — | BST2 (cell-powered) | ≤ 23.5 µs per pulse |
| BST2 dead (no trip) | pack-region short | IC where its VDD holds (≥ 23 °C EOL), else fuse | class above |
| Q_K short (FET1 held off) | — | store lost (safe); firmware sees DO-off with the IC normal → "store service" | — |
| U_P short (no limit) | downstream fault | IC VDIOV1 / VSHORT (behind the converter's own limit) | as round 5 |
| U_P open / stuck off | — | store lost (safe) | FLT/firmware reports it |
| FET2 short | charger fault | BQ25173 CV + /CE + TPS61023 EN; V_PRE max 3.921 V < 4.35 V surge | ≤ 3.921 V |
| IC dead | any | both FETs off (pull-downs); BST2 can only turn FET1 off | store lost (safe) |

### 6.3 Pulse and thermal stress

- **FET pair in a pack-region short:** with BST2, ≤ 29 A for ≤ 23.5 µs per pulse; if BST2 fails and the IC clears, ≤ 32 A for ≤ 1.06 ms; both vs ISM 52 A [S]. The pulse-width basis is TI-2.
- **U_P in limit:** this is its designed behaviour (TSD) [S].
- **Fuse I²t:** ≤ 0.019 A²s per BST2 pulse; ≤ 1.08 A²s in an IC-cleared short; both < 5.89 A²s, so no nuisance opening [C].
- **Fuse as clearing element:** bypass (L-I) and the double faults above only; 2.3–5.1 In, ≤ 120 s.

## 7. Recharge (F6)

### 7.1 Charger

V_BR → TPS61023 (**V_PRE 3.678–3.921 V**) → BQ25173 → PACK+ (fused) → cell+, returning through FET2/FET1/R3. The charge path is 256 mΩ. Headroom at float: V_PRE min − float max = 0.268 V ≥ 0.255 V.

**R_ISET 1.74 kΩ → 154/172/192 mA** [C, K_ISET 270/300/330, S SLUSDY6]. At the maximum the branch asks 0.2685 A at V_BR 3.30 V against 0.2228 A available (DK, 1.232 W); the V_BR loop limits it (EL-1). Charge duty is 58/60: a 2 s rest **every** minute. Guaranteed current at 1.232 W (`out.md` §5): DK 154 mA (with BT1 charging 120 mA); dark RX D = 0 %: 148 / 111 mA.

**H-STORE-ISET (new hold, Stefan's decision).** R_ISET is a fixed 1.74 kΩ. Before production it is reviewed against the bench (EL-1 SPICE of the V_BR loop, bench gate 3) and the measured recharge times; any change re-runs §7.3 and the rev-10 V3–V5 inputs.

### 7.2 Declarations at the 60 s cadence

Every declaration is made only at a rest instant (every 60 s), from est = reading/(1 + 0.77 %) − RELAX ≤ true OCV. **V5** = the lower of the fixed table (max over EOL and new-max) and the in-situ value (C estimate −10 %); at a 15 °C cell, 2.936 V (EOL table) / 2.848 V (new-max in-situ). **Full** is only the settled rule of §2.1. No current threshold and no timer is used.

### 7.3 BT1 first, margin rule and the split FW-4 (rulings L-E, L-G)

**BT1 first (L-E).** After a double-empty start (long outage or first install), the store charger is held (/CE high) until BT1 is READY: ≤ **15.1 min** (15 F × 2.42 V / 40 mA). Heating and cooling control is therefore ready first. The store then runs the same sequence as with BT1 full; BT1's top-off above READY waits for the store's V5. Target (c) is counted from BT1 READY. Until BT1 READY + (c), a wake runs line-only (dimmed, "Saving power"). The double-empty start to store V5 is ≤ 59.1 min with the split FW-4 (15.1 + 44.0; information). The hardware OR gate (CHG_INH = FW_CHG_INH ∨ DISCH) is unchanged.

Targets:
- (a) end of a 15 min session → V5 **≤ 12 min** (L-G);
- (b) → full (settled) ≤ 60 min;
- (c) cut-off → V5 ≤ 45 min, counted from BT1 READY if BT1 is also empty.

**Margin rule (L-G: zero margin is not accepted).** Declarations happen only at the 60 s rest cadence, so a target has margin only if it passes with at least one rest interval to spare: (a) ≤ 11 min, (b) ≤ 59 min, (c) ≤ 44 min. Each case is scored at cell = room and room + 2 K, EOL and new-max, at 15 and 25 °C rooms, stepping the real 60 s cadence (`out.md` §5c).

**Uniform dark RX D until full** (worst rows):

| D | (a) worst | (b) worst | (c) worst (15 °C, new-max) | Pass | Margin ≥ 60 s |
|---|---|---|---|---|---|
| 0 % | 10.0 | 45.0 | 44.0 | ✓ | ✓ |
| 5 % | 10.0 | 46.0 | 45.0 | ✓ | ✗ (c) zero |
| 7.5 % | 11.0 | 47.0 | 45.0 | ✓ | ✗ (c) zero |
| 10 % | 11.0 | 47.0 | **46.0 ✗** | ✗ | ✗ |
| 20 % | 11.0 | 50.0 | 49.0 ✗ | ✗ | ✗ |

So a uniform 10 % fails, and only 0 % keeps margin.

**Fix by design: FW-4 split.**
- **Below V5:** no extra dark RX (D_pre = 0; the contract dark radio only). This is the phase where every charge minute counts for (a) and (c).
- **From V5 to full:** dark RX **10 %** (the FW-4 value the lead asked to keep). Only (b) sees it.

| D after V5 | (a) worst | (b) worst | (c) worst | Worst margins (a) / (b) / (c) | Pass with ≥ 60 s |
|---|---|---|---|---|---|
| **10 %** | **10.0** (15 °C EOL) | **47.0** | **44.0** (15 °C new-max) | **+120 / +780 / +60 s** | ✓ every row |
| 20 % | 10.0 | 50.0 | 44.0 | +120 / +600 / +60 s | ✓ every row |

**FW-4 (round 6b): D_pre = 0 % below V5, D = 10 % from V5 to full.** It passes every target with ≥ 60 s at 15/25 °C rooms, with and without rise, EOL and new-max, BT1 full or empty (BT1 first). The (c) margin is exactly one rest interval; it comes from the new-max cell, whose larger capacitance needs more charge to V5. The cost to UX is slower sync until V5 (UX-C).

### 7.4 Option B at 5 °C: the L-C exception (F7)

| Room °C | Rise K | Cell °C | Window B charging | cut-off → V5 min |
|---|---|---|---|---|
| 5 | 0 | 5 | **blocked** | ∞ |
| 5 | 2 | 7 | enabled | 27.0 |
| 5 | 4 | 9 | enabled | 27.0 |
| 0 | 2–4 | 2–4 | blocked | ∞ |

Window B charges only above its worst rising edge, 5.57 °C.

**Recorded as the L-C exception (ruling 7716590124), pending TH2:**
- With the cell charged and CO on, a 5 °C room gives **12.2 min**.
- In a **steady 5 °C cell with no rise**, NTC_OK holds CO off and discharge runs through FET2's body diode: **6.9 min** (round 5: 7.0; U_P RON costs 0.1 min). At 0 °C it is 5.1 min.
- This is a **Should-tier miss accepted by the lead**, not a Should pass.
- The 0.57 K of rise needed is steady-state arithmetic at the threshold, not a dynamic guarantee.
- TH2 and B-N1 check warming and charge-enable from an inhibited start, including the can-to-NTC lag.
- E-3 stays freeze-blocking for window B.

### 7.5 Storage, unpowered

Cell leakage bound 70 µA [S, 72 h value used as a bound]. Board load above VDL is **14.1 µA**: IC 5 + BQ25173 0.8 + U_P ISD 0.4 + TPS63802 0.6 + sense dividers 3.4 [E] + BST2 3.94 (6b). After the IC trip it is 6.6 µA (BST2 stays on the cell).

| Start | → VDL min, days (new / EOL) | then → 2.2 V (new / EOL) |
|---|---|---|
| float min 3.330 V | 93 / 65 | +14 / +10 |
| shipped at 3.0 V | 62 / 43 | +14 / +10 |
| firmware cut-off 2.500 V | 15 / 10 | +14 / +10 |

Policy for the lithium review: ship isolated at ≈ 3.0 V with an install-by date of **43 days** (was 45; BST2's 3.94 µA), until Eaton answers E-2. Below 2.2 V firmware refuses to charge and asks for service (E-7b); below 0.7–1.7 V the IC refuses too.

## 8. Vent, gas path and layout rules (H-STORE-VENT)

Unchanged from round 5 except the placement check (§8.2).

### 8.1 Basis (mechanical #9 7713123966 and the lead's ruling)
- **Vent end:** −y (bottom, opposite the leads), from a representative photo only. **H-STORE-VENT** (freeze-blocking): Eaton must confirm in writing the vent end, the clearance, the opening pressure, the flow and the electrolyte volume (E-6). If the lead end vents, the HSH1840 goes back to the lead.
- **Room-side venting only:** never into the wall cavity; away from the terminals, the board and the panel.
- **Vent hood VH:** AISI 304, 0.3 mm, on plate pins, heat-staked, no adhesive.
  - End wall at y −31.6…−31.9, x 28–48, z 1.2–23.3; lid z 23.0–23.3; −x flange x 27.7–28.0.
  - Outlet on +x with a 1.5 mm lip; ≥ 3 mm from the vent. Liquid pools in VH (≈ 0.66 mL).
- **Gas path:** VH → channel x 47.25–52.3 → right-wall slots. There are four 1.6 mm slots at y −30.6/−28.2/−25.8/−23.4, z 4–23 (≈ 122 mm²); UX accepts V1 ≈ 45 mm² or V3 ≈ 115 mm². Dam ribs at y −21.5…−20. VH has a dark non-combustible finish and no user-facing "vent" text.
- **V-0 zone:** plate x 22–52.3, y −42…−16, plus the right wall.

### 8.2 E-M1, board slot end at −32.4
The slot end moves to −32.4, leaving a 1.25 mm FR-4 web to the M2.5 hole at (+44.3, −35). Electronics needs only an NPTH hole with a Ø6 copper-free ring. The boss stays only if mechanical's calculation shows the web carries the clamp load; otherwise it moves to (+44.3, −35.6).

**Placement check (round 6).** The protection block sits at the +y lead end (pads ≈ y +14…+17): IC, R3, CSD83325L, fuse, U_P (SOT-23-6-class DDC, ≈ 3 × 3 mm with RILIM), BST2 (6b: SOT-23-6 comparator, SOT-23 Q_K, two SOD-523 diodes and ≈ 9 passives, ≈ 6 × 8 mm next to R3 on the C-3 island side) and the charger. The C-3 island and the C-6 PACK+ net are both there. U_P adds one small footprint next to the TPS63802 input and moves no part toward the slot end. The NTC pads at (+26.5, −7) are outside zone (b) [C from mechanical's coordinates; verify at layout].

### 8.3 E-M2, copper-free zones (layout rules)
On both faces:
- zone (a): x 47.75–51.8, y −32.4…−20;
- zone (b): x 24.0–28.25, y −32.4…−22.

No outer-layer copper and no footprints in either zone. Inner-layer GND only, ≥ 0.5 mm from any edge [E]; solder mask is not counted as insulation. L-A is still open.

### 8.4 V-0 parts
| Item | Candidate | Stock 2026-12-14 | Status |
|---|---|---|---|
| NTC gap pad, 1.0 mm | Bergquist GAP PAD VO Ultra Soft, GPVOUS-0.040-01-0816 (sheet, cut) | 540 authorised; $25.57 @1 per sheet | V-0 per the family TDS [U: confirm at the actual thickness] |
| Alternate | Laird Tflex 300 series | TFLEX-340 not listed | [U] |
| Absorber in VH | aramid or glass non-woven (mechanical's part) | — | [U], volume ≥ electrolyte (E-6) |

### 8.5 NTC bench gate B-N1
NTC versus a thermocouple on the can at 5, 25 and 45 °C, and during charge at 0.17 A. Pass: steady-state |ΔT| ≤ **1.0 K**; lag in a 5 K / 10 min ramp ≤ **2.0 K**. Also run from a charge-inhibited 5 °C start (F7). These are the allowances window B uses.

### 8.6 Acceptance conditions for detailed design (mechanical and UX own them)
- **Probe access (mechanical):** a probe (1.6 mm wire) entering through any slot must not reach any live conductor, including the stainless VH. Either VH is isolated from every circuit net and out of probe reach, or it is covered. A dam or rib bounds how far a probe can go past the slots.
- **Slot geometry (UX):** record the variant (V1 or V3) and its area on the drawing. No bright sightline into the device and no backlight leak through the slots. TH2 runs with the openings present.
- **E-6 (Eaton):** vent flow against slot area; electrolyte containment and overflow.
- **V-0:** at the actual exposed material and process thickness.

## 9. Sourcing (H-STORE-SRC, F8)

From `out.md` §8 (fetched 2026-12-14 15:05 Pacific; findchips + octopart; listings, not quotes). Design parts:

| MPN | Role | Stock now (authorised) | Distributors | Executable @1 / @10 / @100 |
|---|---|---|---|---|
| HSH1840-3R8857-R | store | 414 | Mouser 374, TTI 40; factory MOQ 480 | $26.32 / $17.68 / $17.67 (Mouser) |
| **S-82A1ABT-I6T1U** | protection IC | **87** | **Verical 87 only, MOQ 1250** | **no executable price** |
| **TPS22950CDDCR** (new) | U_P discharge port | **19,049** | Mouser 10,575, DigiKey 8,474 | $0.98 / $0.70 / $0.56 (DigiKey) |
| CSD83325L | FET pair | 365,325 | Rochester, Mouser 3,575 | $1.01 / $0.46 / $0.24 |
| WSL2512R0330FEA | R3 | 83,514 | five | $0.34 |
| 3403.0168.24 / .11 | fuse 1.6 A | 7,192 / 4,766 | Sager, Master, TME / Newark, TME, Maritex, Mouser | $0.74 / $0.74 / $0.49 |
| TLV7042DDFR | NTC window | 18,142 | Mouser, DigiKey | $1.86 / $1.36 / $1.11 |
| B57861S0103F040 | NTC | 253,741 | five | $1.40 / $0.92 / $0.76 |
| TPS63802DLAR | store converter | 21,984 | Mouser, DigiKey | $3.40 / $2.55 / $2.10 |
| TPS61023DRLR | pre-boost | 25,017 | five | $0.38 / $0.28 / $0.19 |
| BQ25173DSGR | charger | **0 rows** | scraper gap | **[U]** (TI-3) |
| SN74LVC1G32 (BT1 interlock) | OR gate | not scraped | — | [U] |
| **TLV3012BIDBVR** (6b) | BST2 comparator | Mouser 3,019 (manual findchips check 2026-12-14 15:56 PT; not in the snapshot) | Mouser | $1.63–$3.35 by break [S]; @1/@10/@100 split [U] |

TPS22950LYBHR (the WCSP variant) has no listings; the DDC (SOT-23-6) variant is chosen.

**H-STORE-SRC, recorded with two separate pre-freeze requirements:**
1. **Store cell.** The HSH1840 is single-source (Eaton), with 414 in authorised stock: enough for prototypes and a small batch with buffer stock, as ruled. Before a larger build we need Eaton's lifecycle and lead-time statement (E-7), a buffer-stock decision (lead), and a qualified **second LIC source** or an enclosure change. HS1225 is reserved volume only and gets no runtime credit.
2. **Protection IC (new, F8).** S-82A1ABT-I6T1U has one marketplace listing (87), a factory MOQ of 1250 and no executable price: enough for samples via ABLIC, not for a build. **A qualified fallback protection IC is required before freeze.** Qualified means its datasheet thresholds fit the 3.37 V window (VCU ≤ 3.78 V max, VCL > 3.411 V, VDL 2.2–2.455 V max, discharge OC > 0.90 A with R3), authorised stock is executable at 100, and this model has been re-run with it. **No part is qualified today.** Candidates to evaluate (not qualified): an ABLIC S-8240A/S-82A1A custom-threshold order (A-3), and a TI BQ2970x-class OTP variant. S-8240ADC (VCU 3.800 V) is **not** a candidate as listed, because its VCU equals the cell's rated maximum.

The EDLC fallback (2 × HV1840) is not a qualified fallback (≈ 4.3 min on the active basis; round 5 F6).

## 10. Rev 10 VA inputs (owner: the H-VA-FAULT agent)

Against the rev 9 baseline @ 0253714 (RILIM 64.9 k → I_OS 360/406/459 mA; first second 16.94 VA, limit 17; persistent fault 5.085 VA, limit 5.1; state D 3.20803 VA [S va_rev9.out.md]). These are inputs, not a pass/fail call. From `out.md` §7:

| # | Input | Value | Change vs round 6 (6b) |
|---|---|---|---|
| V1 | Raw V_BR capacitance added | +54 µF nominal, +65 µF max [E] | — |
| V2 | U90 enable: extra charge time at I_OS min / nom / max | +0.63 / +0.56 / +0.50 ms | — |
| V3 | Charger branch draw, loop active, V_BR 3.30 V, I_CHG max | **0.2685 A** | +1.4 mA (V_PRE 3.78 V) |
| V4 | Charger branch draw, V_BR loop failed, V_BR 3.0 V | **0.2953 A** (≤ I_OS max 0.459) | +1.6 mA |
| V5 | Delta vs the S5 baseline charger | **+130 mA** max | +1 mA |
| V6 | Charger sequencing | TPS61023 EN and BQ25173 /CE never overlap WIN or the U90 inrush; V_PRE charge ≈ 83 µC per enable | — |
| V7 | Always-on 3V3 load | **1.10 mW** (0.333 mA) | — |
| V7b | V_BR pull-ups (behind U90) | 0.120 mW max | — |
| V8 | Cell-side draw (not line) | **14.1 µA**; 6.6 µA after the IC trip | was 10.2 / 2.7 (BST2 +3.94 µA) |
| V9 | Store thresholds | **V_RES 2.57 V, V_END 2.519 V** (firmware, burst-min); IC VDL 2.340–2.455 V backstop | — |
| V10 | U94 TPS61021A → TPS63802 (VIN 1.3–5.5 V), **behind U_P** | input range [S SLVSEU9D] | — |
| V11 | Store debit per TPS63802 enable | 0.25 mJ + IQ × t_on | — |
| V12 | Backfeed into the cell | **blocked in hardware**: MODE = GND + U_P reverse block (44 mV, 3 µs); IC VCU bound behind both | — |
| V13 | U_P TPS22950CDDCR between PACK+ and TPS63802 VIN, RILIM 825 Ω | ILIM 1.09–1.81 A; IQ 60 µA on (store side); RON ≤ 76 mΩ | — |
| V14 | ADC CH11 = CELL−_S; CELL+_S Kelvin moves ahead of the fuse | was v2-reserved | — |
| V15 | 74HC165 spare bit = U_P FLT (100 k pull-up: 0.109 mW only while asserted) | delta request | — |
| V16 | FW_CHG_OK GPIO (open-drain, wired-AND with NTC_OK) | one GPIO | — |
| V17 | **BST2 fitted** (TLV3012B, R_BS 10 k, D_B, C_B 10 µF, D_S, C_S 4.7 nF, R_S 22 M, Q_K DMN2041L-7, R_DO 2.2 k, 1 k / 1 nF, 1.37 M / 100 k) | cell-side only: +3.94 µA standing (in V8); no line, 3V3 or V_BR effect | **changed** (was BST DNP) |
| V18 | BT1 interlock SN74LVC1G32: CHG_INH = FW_CHG_INH ∨ DISCH; **BT1 charges first** (L-E), store /CE held until BT1 READY | one gate on 3V3, µW; sequencing only | **changed** (order) |
| V19 | Line budget, first second, H-VA-FAULT | **no change from round 6**: BST2 is cell-powered, and BT1 first only reorders charging inside the existing dark-charge allowance (BT1 on the TPS61094 at ICHG 50 mA nominal while the store charger is held); V1–V7 unchanged | — |

Also for rev 10: venting is room-side only (§8.1); the V-0 zone and the E-M2 zones are layout constraints.

## 11. Holds, questions and bench gates

**Holds:**
- H-STORE-LIFE (§3)
- H-STORE-VENT (§8, freeze-blocking)
- H-STORE-SRC (§9, now with two pre-freeze requirements)
- **H-STORE-ISET** (new, §7.1): fixed R_ISET 1.74 kΩ reviewed before production
- E-3 (freeze-blocking for window B)
- H-SHIP-UN3508 (0.97 Wh > 0.3 Wh; shipping class [U])

**Rulings applied (7716590124, round 6):** F1–F4 by design with standard parts (U_P, FW_CHG_OK, CELL−_S, the BT1 OR gate); full = settled float with +75 s; L-C recorded as an exception; fallback IC as a pre-freeze requirement.

**Rulings applied (7717583714, round 6b):** L-F prompt clearing by BST2 (my choice over a charger-output switch); L-D refit as BST2; L-E BT1 first, (c) from BT1 READY; L-G (a) ≤ 12 min with ≥ 60 s margin via the split FW-4 (10 % kept after V5); L-H 3.37 V. Stefan: C wire or adapter assumed; LIC kept, pouch section dropped; H-STORE-ISET.

**Lead**
- **L-I (new):** the bypass residual. A foreign object or insulation failure from PACK+/cell+ onto the cell−/R3 island does not pass R3, so neither the IC nor BST2 sees it; the fuse clears it at ≥ 2.3 In in ≤ 120 s (≤ 2.6 W outside the cell). Prevention is construction (C-3, C-5, C-6, C-7). Accept this as a construction-controlled residual with B-F2, or ask for more (for example a second sense element on the cell+ side)?
- L-A: E-M2 inner-layer GND allowed, or full-stack keepouts (§8.3)?

**UX**
- UX-B: below the cell's 5.57 °C charge edge the store does not charge; Settings › Power should say so.
- **UX-C (changed):** FW-4 split: no extra dark RX until the store has 5 min again, then ≤ 10 % until full. Sync after a session is slower until V5 (up to 10 min after a session, up to 44 min after a cut-off).
- UX-D: "15 min restored" is declared at settled float, typically 1–2 min later than a voltage threshold.
- **UX-E (new, L-E):** after a double-empty start the store is unavailable until BT1 READY + (c), ≤ 59 min; a wake in that window runs line-only (dimmed, "Saving power").

**Mechanical:** MECH-1 (web strength for E-M1); MECH-2 (absorber, V-0, volume after E-6); MECH-3 (slot area against E-6 flow); MECH-4 (the probe-access rule in §8.6). BST2 adds ≈ 6 × 8 mm at the +y lead end and nothing toward the slot end (§8.2).

**Radar owner:** RAD-1, radar routing avoids E-M2 zone (a).

**Firmware:**
- **Declarations:** 60 s rest cadence; settled-float "full"; **FW-4 split** (0 % extra dark RX below V5, 10 % from V5 to full).
- **Charge control:** **BT1 first** (store /CE held until BT1 READY; BT1 top-off above READY waits for the store's V5); FW-5 (plus the hardware OR gate); FW_CHG_OK; FW-LOW; FW-NTC.
- **Faults and restart:** FW-OC2 (OC, FLT, unexplained discharge or a BST2 hiccup seen on CELL−_S; latch); guarded restart by IC state (§4.3).
- **Levels:** V_END / V_RES.

**Eaton FAE (sendable as is)**
> For HSH1840-3R8857-R:
> - E-1: capacitance fade and ESR growth versus float voltage (3.2–3.5 V, in particular 3.37 V) and temperature (15–40 °C);
> - E-2: long-term self-discharge, and the recommended storage voltage and temperature;
> - E-3 (freeze-blocking): the minimum charge temperature, and the allowed charge current at 0–10 °C cell temperature up to 0.2 A;
> - E-5: minimum ESR, or the short-circuit current at 25 °C and 3.8 V;
> - E-6 (H-STORE-VENT): written confirmation of the vent end, the clearance above the vent, the opening pressure, the gas flow and the electrolyte volume;
> - E-7 (H-STORE-SRC): lifecycle status and factory lead time for 500 / 5000 pieces;
> - E-7b: may a cell that self-discharged below 2.2 V be recharged, and at what current?
> - E-8: is the 2.2 V minimum an OCV or a loaded-terminal limit? Are loaded excursions to 1.5 V for ≤ 130 ms acceptable (firmware-failed path only)? Is a 3.7–8.2 A drain for ≤ 120 s (fuse clearing, bypass and double faults only) acceptable? Are repeated ≤ 29 A, ≤ 25 µs pulses at ≤ 8 × 10⁻⁴ duty (BST2 hiccup) acceptable?
> - E-9: the allowed duration and repetition of terminal voltage at 3.8–3.95 V (≤ 2 s per event; OCV ≤ 3.785 V) under the 4.35 V surge rating.

**ABLIC:**
- **A-1 (changed):** DO driving FET1's gate through R_DO 2.2 kΩ while Q_K holds the gate low (≤ 0.73 mA for ≤ 182 ms per event): acceptable for the DO output? Behaviour of DO below VDD 1.5 V; acceptance of Q_OV on CO behind R_G.
- A-3: lead time, samples and MOQ for S-82A1ABT-I6T1U, and a custom-threshold route for the fallback (§9).

**TI:**
- TI-2: CSD83325L single-pulse capability for ≤ 1.06 ms and for repeated ≤ 25 µs pulses; body-diode dissipation limits.
- TI-3: BQ25173DSGR authorised stock or TI direct.
- TI-4: TPS22950 ILIM tolerance at RILIM 825 Ω (the ±25 % band is borrowed from the 1.15 kΩ row), and its TSD versus the IC's tDIOV1 in the 1.09–1.32 A overlap band.
- **TI-5 (new):** TLV3012B propagation delay at 10–20 mV overdrive with a 1 kΩ / 1 nF input and 1.9–3.4 V supply (20 µs assumed); VOS and reference drift over 0–60 °C; output current into 5.3 nF at V+ = 1.9 V.

**Schurter:** S-1: UMT 250 1.6 A cold minimum resistance, pre-arc curve verification, and arcing at ≤ 4 V DC.

**Electronics (mine):**
- EL-1: SPICE of the V_BR loop and the charger chain (also feeds H-STORE-ISET);
- **EL-2 (changed):** SPICE of the pack-region short with BST2 (input RC, comparator macromodel, C_S/Q_K, FET1 gate with R_DO) and the IC's VDD RC;
- EL-3: qualify the fallback IC (§9).

**Bench gates for the prototype test plan** (each needs Stefan's approval and the lithium review; none is done):
1. **B-E1:** TPS63802 η ≥ 0.85 at VIN 2.35–3.19 V, POUT 0.611 W plus 1.585 W bursts (§2.2). Release-blocking.
2. Runtime at a 15 °C room, EOL-equivalent, from settled float, with the cell temperature logged.
3. V_BR loop stability with I_CHG at 192 mA (H-STORE-ISET).
4. IC thresholds in circuit: VCU/VCL, VDL/VDU, discharge OC, charge OC; guarded restart per state; FW-OC2 latch.
5. **B-S1 (retargeted):** pack-region short at EOL-equivalent ESR (series resistor) and a low cell, 0 and 25 °C: BST2 response (R3 voltage to FET1 VGS), hiccup off-time and duty, VDD, DO; then with BST2 disabled, the IC and fuse times.
6. **B-S2 (new):** BST2 trip threshold on three units (ramp on R3), and no trip with U_P in current limit at ILIM max and with TX bursts at V_END.
7. **B-T1:** the settled-float declaration against a reference meter: the OCV at declaration ≥ float min − 5.3 mV.
8. **B-P1:** U_P ILIM at RILIM 825 Ω (three units, 0 and 25 °C), TSD cycling with firmware held in reset, and the reverse-block event from V_BR.
9. B-F1: fuse clearing on a FET1-shorted fixture (lithium review).
10. B-F2: hard short at the cell−/R3 island (the L-I bypass).
11. B-N1: NTC versus a thermocouple, including the inhibited 5 °C start (§8.5).
12. TH2: self-heating with the slots open; the 5 °C-room charge edge (L-C).
13. Window B charge acceptance in a 5 °C room, only after E-3.
14. **B-I1:** BT1 interlock: with DISCH high, no TPS61094 charge current whatever FW_CHG_INH is; BT1-first order after a double-empty start.

## 12. Evidence and limits

- Calculation only, on builder.mi in Docker. No bench data, no SPICE, no schematic, no ERC/DRC.
- IC thresholds are design-guaranteed over −20…+60 °C [S]; behaviour below VDD 1.5 V is unpublished (A-1). BST2 now covers the cold pack-region case.
- BST2's response uses an assumed 20 µs tPD at low overdrive (TI-5); the coverage does not depend on it (the FET pulse and fuse I²t have large margins), but the numbers do.
- The U_P ILIM band at 825 Ω is extrapolated from a neighbouring table row (TI-4).
- Life beyond Eaton's 1000 h endpoint is extrapolated; cold C and ESR between 25 and −25 °C are interpolated.
- The self-heating rise is [E] until TH2; the Must margin does not use it.
- η 0.85 is a bound; B-E1 is release-blocking.
- Price and stock are a dated snapshot of listings, not quotes (round 6, 2026-12-14 15:05 PT). The 6b automated rerun was degraded and discarded; TLV3012BIDBVR is a manual check. BQ25173 is a scraper gap; SN74LVC1G32 was not scraped.

## Appendix: prior art (context only, not design input)

Another agent supplied this; no number above uses it.
- **Nest:** Google lists rechargeable lithium cells in Nest Learning Thermostat Gen 3 and Gen 4 and Nest E, and 2 × AAA in the 2020 Nest [S support.google.com/googlenest/answer/9230098]. Google says a weak no-C-wire supply can disable features or cause HVAC chatter [S answer/9251212].
- **iFixit:** its 380 mAh replacement for Gen 2/3 is explicitly smaller than the original; the OEM capacity is unverified.
- **ecobee:** the Premium and Enhanced are touchscreen models with radar [S ecobee.com].
- **Mysa:** central-HVAC units need a C wire or an adapter (≈ 3 VA each) [S help.getmysa.com].

The common approach is a lithium cell with a protection circuit, which this design follows at a lithium-ion-capacitor scale.
