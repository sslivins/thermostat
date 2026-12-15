# Energy-store upsizing study (issue #9), round 9

Status: **planning study. Calculated, not measured.** No contract edits. Round 9 is the final challenge round. It answers review #9 7722001151 (findings 1–8) by design, under lead ruling #9 7722009409. It also takes up UX's conditions on the store backlight cap (#9 7721980025).

The settled choices stay: one Eaton **HSH1840-3R8857-R** at a **3.37 V** float, BT1 charging first (L-E), the split FW-4 (L-G), BST2 and the protection IC.

**What changed in round 9 (one line each):**
- **1 Fail-off by topology:** every consumer is pulled to OFF by a passive part: /CE 4.7 k to V_PRE, BLOCK 100 k to V_BR, G_D 10 k to GND. Each direction has its own TPS3831G33 and its own PE2_X = RESET_X ∧ WDO_rx, which gates the grant (a 3-input AND) and sits in series on /CE (Q_CE2). A reset clears the request store in hardware. Fail-off is **≤ 469 ms** at the consumer (§4).
- **2 Common cause + interlock:** the round-8 consolidation is undone, and no package is shared between directions or between BST2, UVK, LOT-S and LOT-I. UVK has its own TLV3012B, and LOT uses 2 × TLV7031. A hardware charge/discharge interlock on /CE: Q_IL1 (G_D) and Q_IL2 (P_D) (§4, §5.3).
- **3 Fail to TRIP:** a series chain of "OK = high" comparator FETs, on two reservoirs with two trip nodes and Q_K1/Q_K2. Losing either reservoir trips through the other side. D_Q and U_T (LVC1G123) are gone. The hold-off is an AUP1G74 + RC timer, **tw 2.20–10.09 s** over full tolerance. Chain ≤ **142 µs** at the lowest reservoir (§5.3).
- **4 Q-10A (per ruling):** the firmware PACK+ stop is not credited. The charger feed into a PACK+ short is a stated residual for rev 10 (V19). The readback moves to U150 P0.3–P0.6, with an ADS1115 at 0x49 (§5.2, §9).
- **5 Must trajectory:** the BT1 refill is modelled as a power trajectory at the true BT1 limits (2.292 → 2.55 V, 60 mA), scanned over every start time, plus two admission ramps. 275 cd/m² misses at η 0.80, so the store cap is re-derived to **265 cd/m²**. That is inside UX's pre-accepted range (≥ 250), and the panel spec stays ≥ 300 (§1.2).
- **6 Charge timing:** each rest now includes a re-grant (t_on + consumer restart = 210 ms) and a 100 ms observation window. The /CE pull-up current is in the charger-branch draw, and BT1 READY uses its 2.292 V low edge (§6, §7).
- **7 Wording:** 16 VA first second (normal) and 17 VA under a fault. The rev-9 figures are historical baselines. "Zero BT1 modelling delta". The low-line statement covers the boot state only, and E2's valley goes to #8 (§4.6, §9).
- **8 Install-by and holds:** VDL max is the **earliest** IC power-down. Install-by is **21 days**, conditional (calculated 22.5 days). H-LOT-SRC, the fallback protection IC and EL-4 are kept as distinct holds (§7.6, §10).

Author: hw-electronics (claude-opus-5.5). Round 8 was 2026-12-14 19:05 Pacific; round 9 is 2026-12-14 20:15 Pacific.

**Safety scope.** The HSH1840 is a lithium-ion capacitor (LIC), so it is a lithium-class cell. This study is design input for the hw-reviewer's lithium review. It does not claim the circuit is safe. There is no schematic, no SPICE and no ERC/DRC. Everything below is calculated from datasheets.

**Branch.** `study/store-upsize`, branched in round 1 from `origin/hw/cr3-radar` @ 22e04ba. Reference documents were merged in as documents only.

**Model and runs.**
- `hardware/power/store_upsize.py` (round 9; stdlib; imports `buffer.py` and `envelope.py`) writes `store_upsize.out.md`. Every number below comes from that file unless tagged otherwise.
  - Reproduce: `cd hardware/power && python store_upsize.py > store_upsize.out.md` (a few minutes).
  - **`out.md` holds the full tables** (§3 Must, §5 recharge, §6c kill chain and FMEA, §6c-L LOT, §6d install-by, §6e permits, §6g round-9 summary, §7 V-inputs). This document summarises them.
- builder.mi was reachable this round. The model ran there in Docker `python:3.12-slim` (Docker 29.9.2) as container **`elec-store-model9`**, `--rm`, rc 0, at 2026-12-14 20:15 Pacific. No `elec-store-*` container remains.
  - sha256: `store_upsize.py` 7c310410…26ca; `store_upsize.out.md` 1491adb0…f599. The committed out.md is the builder output.
  - An earlier local Docker run of the same round-9 model gave identical results.
- `hardware/power/bt1_reset_recheck.py` / `.out.md` (a025135) holds the #8 recheck (round 8, unchanged).
- Prices and stock come from `store_prices.json`, fetched 2026-12-14 15:05 Pacific. They are listings, not quotes.

**Tags.** **[S]** sourced (a primary datasheet; a distributor listing for stock and price). **[C]** calculated. **[E]** engineering estimate or design choice. **[U]** unverified.

**Withdrawn in round 9:**
- the shared packages: SN74LVC08A quad, AUP2G08, the LVC1G38 /CE NAND, one TPS3831K33 for both directions, and the TLV7034 quad (UVK + LOT-S + LOT-I);
- the diode-OR kill chain: node T, D_OR1–4, D_Q, U_T (SN74LVC1G123) and its 2.64–6.85 s tw;
- the round-8 1.6 µs kill-chain claim (it used a TLV7034 VOH that is not specified at low V_B);
- the LOT idle gate U_G (AUP1G08) and R_G2 220 k (now 470 k, re-arm ≥ 0.74 s);
- the 1 MΩ BLOCK pull-up (now 100 k);
- the 74HC165 readback (now U150 P0.3–P0.6 + ADS1115);
- the PACK+ 210 ms firmware stop as a credited bound;
- the **275 cd/m² store cap** (now 265), and the "time debit" BT1 method;
- the BT1 READY floor of 2.338 V (now 2.292 V);
- "BT1 and the store never charge at once" (now overlap ≤ T_OFF 269 ms, to #8);
- T_OFF 273 ms / stale 473 ms (now 269 / 469 ms);
- install-by "calculated 22.4 days" (now 22.5).

Everything withdrawn in rounds 6b–8 stays withdrawn (including the 43-day install-by, B-I1, the DISCH OR and every dependency on a written Eaton answer).

## 0. Verdict and finding map

Basis:
- HSH1840 at a 3.37 V float, end of life (EOL);
- active-touch load (ACT) at the 1.232 W set point;
- the **265 cd/m² store backlight cap**;
- scored from the **earliest real settled-float declaration**;
- the **BT1 refill as a power trajectory** (worst start) plus two ramps;
- **no self-heating credit** unless stated.

| Requirement | Result | |
|---|---|---|
| **Must at η 0.80** (B-E1 floor): ≥ 15 min + 60 s at a 15–25 °C room | 15 °C room **16.3 min, +75.2 s over 15 min** (+15.2 s over the +60 s line); 25 °C room 20.3 min (+317 s) | ✓ by design; **B-E1** release-blocking |
| **Must at η 0.85** | 15 °C room **17.7 min, +161.7 s**; 25 °C room 22.0 min (+418 s) | ✓ |
| Same at 275 cd/m² (round 8 cap) | η 0.80 15 °C **+35.5 s ✗** (< +60 s); η 0.85 +119 s | replaced by 265 |
| Same at 300 cd/m² | η 0.80 15 °C −58 s ✗; η 0.85 +13 s ✗ | reference only |
| **Should:** ≥ 10 min at a 5 °C room, cell charged, CO on | 14.2 min (+254 s), before the BT1 debit | ✓ |
| Steady 5 °C cell, no rise (CO held off, body diode) | 8.3 min | **L-C exception**, pending TH2 (§7.5) |
| UX: 400 cd/m² (stated, not a store state) | 11.3 min (15 °C room), 14.1 min (25 °C) | stated |
| UX: degraded reserve ≥ 60 s at 40 cd/m² | 168–209 s | ✓ |
| (a) end of a 15 min session → 5 min ≤ 12 min | worst scored 7.0 min | ✓ **+298 s** |
| (b) → settled full ≤ 60 min | worst scored 50.0 min | ✓ +598 s |
| (c) cut-off → 5 min ≤ 45 min, from BT1 READY (19.87 min worst) | worst scored 43.0 min | ✓ **+118 s**; +43 s after one READY loss (a wake-class restart, §7.2) |
| Double-empty start → store 5 min | ≤ 62.9 min (HVAC ready at BT1 READY ≤ 19.87 min) | stated |
| Pack-region short | Bolted and low-resistance: BST2 or UVK, chain ≤ 142 µs, longest B/U response **607 µs**. 1.5–5 Ω: LOT ≤ 11 ms idle, ≤ **304 ms** in a session. Hold-off tw ≥ 2.20 s (duty ≤ 12.1 %). **No residual on the 0–5 Ω grid in either mode.** Stated bands: 5.26–73 Ω only while a session is granted (≤ 2.10 W); > 73 Ω at any time (≤ 0.149 W) | §5.3, §5.3b |
| Supply loss in the kill chain | either reservoir lost → **trip** (ruling 3) | §5.3 |
| Store permits: fail-off ≤ 500 ms at the consumer; WDO dominant; fresh re-arm; break-before-make | T_OFF ≤ **269 ms**; stale ≤ **469 ms**; WDO ≤ 1 µs + 1 ms; ≥ 3 fresh edges after any reset (hardware); break-before-make **20.2 ms**; hardware /CE interlock | §4 |
| BT1 outside the permits; DISCH OR | BT1 charges by default; DISCH OR dropped (E2 3.022 VA ≤ 3.25 VA) | §4.6 |
| Unpowered install-by | **21 days, conditional** (calculated 22.5) | §7.6 |
| Part count, protection + permit blocks | **84 → 122** (+ 10 readback parts, counted separately) | §0.2 |

### 0.1 Review map (#9 7722001151; ruling #9 7722009409)

| # | Finding | Closure | Where |
|---|---|---|---|
| 1 | Fail-off depended on logic levels, not topology | Every consumer is pulled to OFF passively: **/CE 4.7 k to V_PRE**, **BLOCK 100 k to V_BR**, **G_D 10 k to GND**. Each direction has its own TPS3831G33 (push-pull, valid from V_SYS 0.6 V) and AUP1G08 forming **PE2_X = RESET_X ∧ WDO_rx**. PE2_X is an input of the 3-input grant AND (AUP1G11) **and** gates Q_CE2, in series with Q_CE1 on /CE. Q_PEI/Q_SR empty C_s whenever PE2_X is low, so **every reset, brownout or WDO wipes the request**; a grant needs ≥ 3 new edges. With V_SYS < 0.6 V, /CE ≥ 2.49 V and G_D ≤ 6 mV (P13). Fail-off **≤ 269 ms**; stale **≤ 469 ms** | §4 |
| 2 | Consolidation created common-cause faults; no hardware charge/discharge interlock | Undone. No package is shared between directions (2 × TPS3831, 4 × AUP1G08, 2 × AUP1G11, 2 × TLV3011B, …) or between BST2 / UVK / LOT-S / LOT-I (3 × TLV3012B + 2 × TLV7031 on two reservoirs). **Interlock:** Q_IL1 (gate G_D) clamps Q_CE1's gate, and Q_IL2 (gate P_D) clamps Q_CE2's gate. A discharge grant **or a discharge request** blocks charge, whatever the charge logic does. DMN63D8LDW packages A = {Q_CE1, Q_IL1} and B = {Q_CE2, Q_IL2}, so one package fault never removes both halves of a pair | §4, §5.3 |
| 3 | Chain didn't fail to TRIP on supply loss; D_Q short unbounded; retry hold-off had no tolerance worst case | Series chain S → Q_H → Q_BST2 → Q_UVK → Q_LOTS → Q_LOTI(∥ Q_BY) → VSS; every comparator is "OK = high" and is **low when unpowered** [S]. Trip nodes T1 (1 M to V_B1) and T2 (1 M to V_B2) join S through a BAT54C and drive **Q_K1/Q_K2**. Losing V_B1 drops BST2 → T2 rises → Q_K2 kills, and vice versa. **D_Q is gone** (no diode-OR node). Hold tw **2.20–10.09 s** over R ±1 %, C_H tolerance, temperature, DC bias and threshold. Chain **142 µs** at V_B 2.315 V, from the passive R_T·C_T rise to the VGS where RDS(on) is specified. Latent residual: an S-to-VSS short (layout rule **L-T**, test B-S1) | §5.3 |
| 4 | Q-10A | Per the ruling: firmware PACK+ stop **not credited**; the charger feed into a PACK+ short while the charge HB runs is a residual (≤ V3 branch, ≤ 0.75 W at the site) for rev 10 (V19). A hung MCU drops the grant ≤ 269 ms. Readback: U150 P0.3–P0.6; ADS1115 at 0x49 AIN0–3 | §5.4, §9 |
| 5 | Must used a time debit, not the BT1 trajectory | BT1 refill 2.292 → 2.55 V at ICHG max 60 mA, applied as cell power from every 30 s start; minimum scored; two 1 s ramps at 400 cd/m². 275 misses at η 0.80 (+35.5 s); **265 cd/m²** passes: **+75.2 s (η 0.80), +161.7 s (η 0.85)** | §1.2 |
| 6 | Charge-timing gaps | Rest = observe consumer off (G_C low on P0.5, ≤ 100 ms budget) + 2 s rest + re-grant 210 ms (t_on 160 ms + 50 ms consumer restart [E/U]); duty 57.69/60, integrated exactly. /CE pull-up 0.84 mA is in the branch draw. BT1 READY from its 2.292 V low edge (worst 19.87 min) | §6, §7 |
| 7 | Wording | 16 VA first second (normal), 17 VA fault; rev-9 16.94/5.085 VA historical; "zero BT1 modelling delta"; low-line covers the boot state only. E2 valley **16.22 V at 17.5 VAC / 4 Ω < V_LL min 16.33 V → #8** | §4.6, §9 |
| 8 | Install-by and holds | VDL max is the **earliest** IC power-down; **21 days** conditional (calculated 22.5); 35 days to 2.2 V. H-LOT-SRC, fallback IC and EL-4 are separate holds | §7.6, §10 |

**UX conditions (#9 7721980025):** the store cap is 265 cd/m², silent (no UI indication), inside the pre-accepted re-derivation down to 250; the panel spec stays ≥ 300 cd/m². If B-E1 measures η < 0.80, `store_cap()` is re-run with the measured η; a result below 250 goes back to UX.

### 0.2 Part count before and after (protection + permit blocks)

A hand count from the parts lists in `out.md` §6a, §6c, §6c-L and §6e: ICs, discretes and passives per block, decoupling excluded [C].

| Block | Round 8 | Round 9 | Change |
|---|---|---|---|
| Permits (§4) | 43 | 60 | per-direction packages: 2 × TPS3831G33, 4 × AUP1G08, 2 × AUP1G11, 2 × TLV3011B, 2 × DMN63D8LDW (C_s clear); − SN74LVC08A, − AUP2G08, − LVC1G38 NAND |
| Charge permit / interlock (§3) | 7 | 7 | /CE series Q_CE1/Q_CE2 + interlock Q_IL1/Q_IL2 in 2 duals replace the NAND path |
| Kill chain (§5.3) | 20 | 33 | − TLV7034, − LVC1G123, − D_OR/D_Q; + UVK TLV3012B, + hold TLV3012B + AUP1G74, + 4 chain FETs + Q_H, + 2 reservoirs, + BAT54C, + Q_K2 |
| LOT (§5.3b) | 14 | 22 | + 2 × TLV7031, + Q_INV2/Q_BY bypass with 10 M/C_BYP; − AUP1G08 |
| **Total** | **84** | **122** | **+38**: the price of no shared package and of fail-to-trip on supply loss (rulings 2 and 3) |
| Readback (counted separately) | — | 10 | 4 × 10 k into U150 P0.3–P0.6, ADS1115 at 0x49, PACK+ 1 M/1 M, I_PACK 10 k/100 nF, STAT 330 k, /PG 100 k |

**Simplifications considered and rejected:**
- **Merging comparators or logic** (the round-8 direction): this is what created the common-cause faults ruling 2 forbids.
- **Drop BST2:** the IC VDD can collapse within its tSHORT (560 µs) in a cold bolted short.
- **Drop UVK:** U_P has no UVLO and the IC's tDL is up to 128 ms.
- **Drop LOT (either channel):** Q-L2 needs 1.5–5 Ω held off when no session runs.
- **Drop U_P:** it is the discharge consumer and the reverse-feed block.
- **An integrated load switch with an edge-armed, reset-cleared permit:** none was found.
- **One reservoir:** a single R_B open would then be unpowered on every channel. With two, its loss trips through the other side.

## 1. Load, Must and "full"

### 1.1 Load envelope

From `out.md` §1. The radar is on VBUCK and never on the store.

| Term | W | Basis |
|---|---|---|
| ACT at VBUCK (REST awake without the 2 % TX term + FW-TX1 radio 0.4427 W + radar AWAKE) | 1.0977 | [C] contract rev 9 |
| LED driver input at the **265 cd/m² store cap** | **0.564** | [C] (275: 0.586; 300: 0.639; 400: 0.852; 40: 0.085) |
| Converter input at the Must corner (η 0.80, 265 cap) | **0.670** | [C], B-E1 window (§1.4) |

A TX burst adds about 1.15 W at the store for ≤ 10 ms.

**Store backlight cap (finding 5).** While the store supplies the session, firmware caps the backlight at **265 cd/m²**, silently. On line-only power the UX levels are unchanged.

### 1.2 Must at EOL with the BT1 trajectory (finding 5)

EOL = C min × 0.7 and ESR max × 2 [S ELX1491]. The path is R3 + FET pair (both on) + U_P RON + fuse max + copper, 344 mΩ at V_RES.

**BT1 refill (round 9).** BT1 is outside the permits and may refill from its true READY floor (**2.292 V**) to the charger target's upper limit (2.55 V) during a session:
- 19.5 F × (2.55² − 2.292²)/2 / η_BT1 0.85 = 14.33 J at BT1's charger input;
- / η = **17.91 J of cell energy at η 0.80** (16.86 J at η 0.85), with no line credit [C].

It is applied as a **power trajectory**, not a time debit: added cell power 2.55 V × 60 mA / η_BT1 / η (0.225 W at η 0.80) for 80 s, starting at every 30 s step. The **minimum** runtime is scored. The worst start is late in the session, where current and ESR loss are highest. Two admission/transition ramps at 400 cd/m² for 1 s each are added (0.72 J). **One refill per session:** a second READY loss ends the store discharge (FW-5).

**Must with the trajectory (`out.md` §3), EOL, no rise credit; pass = 15 min + 60 s:**

| Store backlight | η | Room °C | min, no refill | **min, trajectory + ramps** | worst start s | margin over 15 min | over +60 s | pass |
|---|---|---|---|---|---|---|---|---|
| 300 cd/m² | 0.80 | 15 | 14.9 | 14.0 | 780 | −58 s | −117.9 s | ✗ |
| 300 cd/m² | 0.85 | 15 | 16.1 | 15.2 | 840 | +13 s | −46.9 s | ✗ |
| 275 cd/m² | 0.80 | 15 | 16.6 | 15.6 | 870 | +36 s | −24.5 s | ✗ |
| 275 cd/m² | 0.85 | 15 | 17.9 | 17.0 | 960 | +119 s | +59.3 s | ✓ |
| **265 cd/m² (cap)** | **0.80** | **15** | 17.3 | **16.3** | 900 | **+75.2 s** | **+15.2 s** | ✓ |
| 265 cd/m² | 0.80 | 25 | 21.2 | 20.3 | 1140 | +317 s | +257.2 s | ✓ |
| **265 cd/m² (cap)** | **0.85** | **15** | 18.7 | **17.7** | 990 | **+161.7 s** | +101.7 s | ✓ |
| 265 cd/m² | 0.85 | 25 | 22.8 | 22.0 | 1260 | +418 s | +358.4 s | ✓ |
| 250 cd/m² | 0.80 | 15 | 18.6 | 17.5 | 990 | +152 s | +91.7 s | ✓ |
| 250 cd/m² | 0.85 | 15 | 20.1 | 19.0 | 1080 | +242 s | +182.0 s | ✓ |

**Smallest fix (finding 5).** 275 cd/m² misses the +60 s line at η 0.80 (+35.5 s). `store_cap()` takes the largest 5 cd/m² step that passes at η 0.80 in both rooms: **265 cd/m²**. No hardware change. More charge-current headroom does not help, because the Must is scored from a full cell.

**FW-5 (store side only).** DISCH_CMD is not started, and is stopped, while BT1 is NOT_READY. A full BT1 recharge is therefore never drawn from the store. That session runs line-only (dimmed, "Saving power") until READY.
### 1.3 "Full" = settled float (STAT polarity; round-9 qualification sources)

Firmware declares "15 min restored" only when all of the following hold:
- **3 consecutive qualified rest readings** at the 60 s cadence (spanning 120 s ≥ 60 s; 115 s of charge between the first and the last) rose in total **≤ 3.0 mV**;
- the slowest estimate is **≥ 3.270 V**; and
- BQ25173 **STAT reads a steady LOW** (VOUT > 98 % VREG) over the 1 s before each rest, never blinking.

STAT is open drain: LOW = VOUT > 98 % VREG; HIGH (330 k pull-up) = charging; 1 Hz blink = fault [S SLUSE15]. STAT is necessary but **not credited**: the BQ25173 has no termination current.

The read error on the rise is 2.32 mV one-sided (±1 LSB per channel).

**Qualified (round 9: every bit from a named, fresh source)** means that over the whole interval since the previous reading:
- G_C high on U150 P0.5 and PE2_C high on P0.3 (charge granted), except during the rest itself;
- /PG LOW and STAT read on the ADS1115 (0x49) AIN3/AIN2 at ≥ 4 Hz, no sample older than 1 s;
- NTC_OK high (readback bit);
- no MODE = 1 event, and BT1 READY held;
- G_D low on P0.6 (U_P off).

**Missed-sample rule.** An ADS1115 or U150 read that fails or is stale is **unknown**: it never grants or credits anything, the reading is unqualified, the run resets (N readings needed again) and a diagnostic is raised. A missed rest is rescheduled ≤ 5 s after the blocking event. Every declaration is scored with one missed rest added (+3 × 60 s for full). An inhibited charger therefore cannot produce a "settled" run.

**Why settled implies CV.** A rise of ≤ DV + RES = 5.32 mV over 115 s of charge needs a current ≤ I_settle (19.8 mA at the 15 °C EOL corner). The guaranteed charge current with a BT1 top-off and RX at 10 % is ≥ 103 mA ≥ 2 × I_settle. So a settled reading can only happen in the CV taper, at OCV ≥ float min − settle gap (9.4 mV; settled OCV 3.310 V). The Must is scored from there.

### 1.4 B-E1 (bench gate, release-blocking; one floor η ≥ 0.80)

The TPS63802 VIN pin at the Must corner (15 °C, EOL, 265 cap) sees:
- **VIN:** 3.197 V at the start → 2.606 V at the V_RES stop; burst minimum 2.344 V.
- **Input:** 0.670 W constant, 0.210–0.257 A, plus 0.467 A bursts.
- **Output:** 0.536 W at VOUT 3.00 V (η 0.80).

B-E1 must show **η ≥ 0.80** at VIN 2.34–3.20 V and POUT 0.536–1.511 W (bursts), and again at the 40 cd/m² reserve load. Every η-dependent runtime and recharge row is scored at 0.80; 0.85 is information. If the bench shows η < 0.80, `store_cap()` is re-run with the measured η before release. Datasheet Fig 10-9 is typical only.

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
| VDIOV1 (35–128 ms) | 1.107–1.320 A | > normal max 0.858 A (round 9, η 0.80) | +29 % |
| VSHORT (154–560 µs) | 1.197–2.456 A | — | §5 |
| VCIOV | 1.107–1.320 A | > charger max 192 mA | × 5.8 |
| 0 V charge inhibit | 0.7–1.7 V | — | info |

Firmware levels. The sense error is 0.45 % relative plus 7.5 mV absolute (§5.2).

- **V_END** is set at **2.520 V** and evaluated on the **predicted burst minimum**: the steady reading − I_BURST_MAX × (ESR(EOL, NTC T) + path max). The next TX burst is therefore covered before it happens.
  - The true burst-minimum terminal is ≥ 2.5002 V and ≤ 2.539 V.
  - The 210 ms response bounds only the OCV drift (≤ 1 mV), not the dip.
  - The IC never pre-empts firmware (45 mV).
- **V_RES 2.57 V** (stop band 2.551–2.589 V): ≥ 60 s and ≥ 0.779 J of reserve at 40 cd/m², at 25/15/5 °C, EOL.
- **UVK** falls at 2.256–2.368 V (its own TLV3012B on V_B2, round 9) and releases ≤ 2.378 V. That is 122 mV below the lowest legitimate terminal, so it never acts in normal service.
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

**Charge permit: series enables, not a wired-AND (round 8 adds Q_EN3, F1).** Q_OV (DMN2041L-7) pulls FET2's gate to EB− whenever BLOCK is high, and BLOCK has a 100 kΩ pull-up to V_BR (round 9; was 1 MΩ). BLOCK goes low only through **Q_EN1 (gate NTC_OK) in series with (Q_EN2 (gate G_C) ∥ Q_EN3 (gate G_D))**. A permit therefore needs NTC_OK and one grant actively high; high-Z, reset, a missing pull-up or lost 3V3 all read as blocked.

In round 7b FET2 stayed off during a permitted discharge, so the session ran through FET2's body diode. With Q_EN3, FET2 follows CO in a session, and the Must uses the FET-on path. Reverse feed during a session is still stopped by the IC VCU (row above), and the store charger is off in a session (break-before-make, §4).

| Condition | FET2 (charge) |
|---|---|
| In window, charge granted (G_C) | follows IC CO |
| **In window, discharge granted (G_D), round 8** | **on (follows IC CO)**: the Must path, with no body-diode drop |
| Out of window (cold/hot), discharge granted | off: discharge through the FET2 body diode (L-C exception, §7.5); the hardwired cold-charge inhibit is kept |
| Out of window, any grant | off (hardwired) |
| Firmware off / reset / high-Z | off (grant 10 k pull-downs) |
| 3V3 lost, V_BR up | off |
| V_BR lost | follows CO; no charge source exists |
| Q_EN1 or Q_EN2 shorted | the other enable is left; /CE and VCU remain; readback catches Q_EN1 against NTC |
| Q_EN3 shorted | FET2 allowed whenever NTC_OK; /CE (charge off unless granted) and IC VCU remain; latent, so a production test |
| Q_EN3 open | sessions run on the body diode (round-7b behaviour) and end early at the firmware cut-off; safe, seen as a short runtime |
| Q_OV open | follows CO; VCU, VCIOV and /CE remain (TPS61023 EN not credited); firmware sees charge with CHG_P low |
| Q_OV shorted | always off (safe); firmware sees no rise → service |

## 4. Store permits: charge and discharge (round 9: fail-off by topology; findings 1, 2)

The store owns **CHG_P** and **DISCH_P**. Lead ruling: fail-off **≤ 500 ms at the consumer**, WDO dominant, fresh re-arm and break-before-make at the consumer. Round 8 shared packages between the directions and relied on a NAND on V_BR for /CE, so a single package fault could hold a grant or defeat the interlock. Round 9 builds **each direction from its own packages**, pulls **every consumer to OFF** with a passive part, and gates every consumer with its own direction's PE2_X **in series** with the grant. Full tables: `out.md` §6e.

### 4.1 Circuit (per direction X; C = charge on GPIO55 CHG_CMD, D = discharge on GPIO54 DISCH_CMD; all on V_SYS)

```
 RESET_X: TPS3831G33 (push-pull, valid from V_SYS 0.6 V, VIT− 3.003–3.126 V, td 120–350 ms, MR = V_SYS)
 PE2_X  = RESET_X ∧ WDO_rx                      (own SN74AUP1G08; WDO_rx = TPS3430 WDO, 1 MΩ pull-down: open = asserted)
 HB_X ─10k/10nF C0G─ AUP2G17 ─1k─ 47nF C0G ─ BAT54S pump ─ C_s 470nF C0G ∥ 470k
        TLV3011B (open drain, Hi-Z = idle during POR / low supply), R_h 2.0M, 100k pull-up ─► NP_X (high = idle) ─ AUP1G14 ─► P_X
 Q_PEI (gate PE2_X) holds N_X low; PE2_X low → N_X rises via 1M → Q_SR empties C_s via 1k   (DMN63D8LDW)
 NP_X ─ 100k / 470nF X7R (BAT54 reset) ─ AUP2G17 ─► DD_X (high = X idle ≥ t_dead)
 AUP1G74: CLK = P_X↑, D = DD_Y, PRE = V_SYS, CLR = PE2_X ∧ NP_Y (own AUP1G08)
 G_X = Q_X ∧ P_X ∧ PE2_X (SN74AUP1G11), 10k pull-down

 Consumers (each pulled to OFF):
 /CE  ── 4.7k ── V_PRE           low only via Q_CE1 (G_C) in series with Q_CE2 (PE2_C); gates 100k to GND
                                 interlock: Q_IL1 (G_D) clamps Q_CE1 gate; Q_IL2 (P_D) clamps Q_CE2 gate
                                 packages: A = {Q_CE1, Q_IL1}, B = {Q_CE2, Q_IL2} (DMN63D8LDW)
 BLOCK ── 100k ── V_BR           low only via Q_EN1 (NTC_OK) in series with (Q_EN2 (G_C) ∥ Q_EN3 (G_D)) → Q_OV → FET2
 G_D  ── 10k ── GND              = U_P TPS22950 ON and TPS63802 EN (G_D already contains PE2_D)
```

### 4.2 Bounds (worst case over tolerances; `out.md` §6e)

| Bound | Value |
|---|---|
| Comparator threshold on V_s, rising / falling | 0.753–0.809 V / 0.719–0.769 V |
| Edges to grant (slow corner) | 8; **t_on max 160 ms** |
| Edges rejected with no bleed (fast corner) | 2 |
| **t_off max** (last edge, stuck, pad released → P_X low) | **268 ms**; T_OFF at the slowest consumer ≤ **269 ms** |
| Longest HB gap with no nuisance drop | 69 ms |
| HB stuck high (C0G insulation) | V_s ≤ 0.17 mV |
| Fast-toggle rejection | > 7.2 kHz never pumps |
| **t_dead** | **21.2–75.3 ms** |
| Slowest consumer turn-off | 1.0 ms [S/E/U; B-PM] |
| **Break-before-make margin** | **20.2 ms** |
| C_s clear after PE2_X falls | 2.34 ms ≪ PE2 low ≥ 120 ms |
| Fresh edges needed after any reset | **≥ 3** |
| /CE with V_SYS collapsed | ≥ 2.49 V (VIH 1.3 V); 3.66 V with the BQ25173 internal pull-down |

### 4.3 Required properties (at the consumer)

| # | Event | Bound |
|---|---|---|
| P1 | HB stuck high/low, pad released, missing | ≤ 269 ms |
| **P2** | **Stale command** (FW-HB2 stops HB and withholds WDI) | **≤ 200 ms + 269 ms = 469 ms ≤ 500 ms**; WDO backstop ≤ 1.84 s |
| P3 | MCU hang | ≤ 269 ms |
| P4 | Toggling > 7.2 kHz | never grants |
| P5 | Slow autonomous toggling (firmware defect) | **residual**, stated; the cell's hardware limits apply |
| P6 | Power-up | PE2_X low until VIT+ + td ≥ 120 ms; C_s held empty; no grant before ≥ 3 fresh edges |
| P7 | Power-down, brownout | ≤ 50 µs [E] + 1 ms |
| **P8** | **WDO assert (dominant)** | PE2_X low → AND input, Q_CE2 series, CLR, C_s cleared: **≤ 1 µs + 1 ms** |
| P8r/P9 | WDO release; brief brownout | **no re-grant without ≥ 3 new edges (hardware)** |
| P10 | Both requested | both latches cleared **and** Q_IL2 (P_D) blocks /CE in hardware |
| P11 | 11 → 10 | no grant until the survivor restarts with the other idle ≥ t_dead |
| **P12** | **Break-before-make** | ≥ **20.2 ms** + the /CE interlock |
| P13/P14 | V_SYS < 0.6 V, or off with V_BR / V_PRE up | /CE ≥ 2.49 V; G_D ≤ 6 mV; FET2 off: **charge and discharge off** |
| P15 | Single stuck output | no single fault defeats both P1 and P8 for the same consumer. Residuals: G_C stuck high → charge until reset/WDO (≤ 1.84 s) or VCU; G_D stuck high → U_P on until the IC limits (B-PM) |

**Honest residuals (not fail-off):**
- **/CE pull-up (4.7 k) open:** /CE floats to the BQ25173 internal pull-down, so the charger is enabled whenever V_PRE is up. Firmware sees STAT while CHG_CMD is idle and asks for service; IC VCU, BST2 and the charger limits remain (B-PM).
- **P5 slow toggling** by a firmware defect.
- **Charger into a PACK+ short** while the charge HB runs (§5.4, V19).

### 4.4 Firmware rules (to firmware via #10)

- **FW-HB0.** Start HB only after reading PE2_C/PE2_D high (U150 P0.3/P0.4).
- **FW-HB1.** HB_X toggled only by direct GPIO writes in the control loop, period 16–20 ms; a late edge is tolerated to 69 ms. No LEDC/RMT/PCNT/MCPWM/timer ISR/ETM/DMA may own GPIO54/55.
- **FW-HB2.** The same loop iteration toggles HB and kicks WDI, only when every store input is fresh (≤ T_stale 200 ms).
- **FW-HB3.** Hand-over: stop HB_X, wait ≥ t_off max + t_dead max + 10 ms = 353 ms, then start HB_Y.
- **FW-HB4.** After any reset, brownout or WDO, stop HB ≥ t_off max before restarting (the hardware already needs fresh edges).
- **FW-HB5.** Self-test at each start and every 60 s while active: G_X high (P0.5/P0.6) within 160 ms, and low within t_off on each stop.
- **FW-HB6.** Production: burn DIS_PAD_JTAG; freeze test (#10 BR-P8) with the MCU halted: both grants low.
- **Rests** go through the permit (§6): observe G_C low (≤ 100 ms budget after the scheduled stop), rest 2 s, re-grant 210 ms.

### 4.5 Stub B boundary ports (round 9)

| Port | Dir (stub B) | Domain | Default / fail state |
|---|---|---|---|
| CHG_CMD (GPIO55), DISCH_CMD (GPIO54) | in | 3V3 | 100 k pad pull-down; static = no request |
| WDO_N | in | 3V3 open drain | 1 MΩ pull-down in stub B: open/unpowered = asserted. **TPS3430 VDD and its WDO pull-up (≤ 100 kΩ) on V_SYS (#10)** |
| V_SYS, GND | power | 3V3 | monitored by the two TPS3831G33; < 3.126 V max = clear |
| V_PRE | power | V_PRE | /CE 4.7 k pull-up; TPS61023 EN = VBR_OK (#8 timing) |
| V_BR | power | V_BR | BLOCK 100 k pull-up |
| NTC_OK | in | 3V3 | low = no charge (Q_EN1) |
| CE_N | out | V_PRE, open drain | high unless G_C ∧ PE2_C ∧ ¬G_D ∧ ¬P_D |
| BLOCK chain gates | out | cell | FET2 blocked unless a grant and NTC_OK |
| G_D (CONV_EN / DISCH_P) | out | 3V3 | low (10 k) |
| PE2_C, PE2_D, G_C, G_D readback | out | 3V3 | 10 k series into U150 P0.3–P0.6 |
| STAT, /PG, PACK+, I_PACK | out | 3V3 | ADS1115 (0x49) AIN2, AIN3, AIN0 (1 M/1 M), AIN1 (10 k/100 nF); diagnostic, not credited |

**Acceptance (B-PM, scope at each consumer pin):** WDO asserted during a charge and during a discharge with HB running; WDO_N open; WDO release with HB running (no re-grant before ≥ 3 new edges); V_SYS forced to 0, 0.5, 0.8 and 2.9 V with V_PRE/V_BR up (/CE high, G_D < 0.35 V); each permit FET lifted in turn (P15). Pass: every P1–P15 bound at the pins.

### 4.6 #10 rev 7 alignment; BT1 outside the permits (finding 7 wording)

| #10 item | Store answer |
|---|---|
| T_OFF (BR-P1/P7/P9) | ≤ 269 ms; with staleness ≤ 469 ms ≤ 500 ms |
| BR-P7: I²C stall > 5 s → withdraw | the cell stays inside bus-free hardware limits (IC, BST2, UVK, LOT, NTC window, U_P ILIM, fuse); FW-HB2 withdraws in ≤ 0.47 s |
| BR-P9: unknown ID → withdraw | ≤ 50 ms + 269 ms = 319 ms |
| BR-P8: freeze test | FW-HB6 |
| BR-P6: per-rail safe state | V_SYS < 0.6 V: P13; 0.6 V–VIT−: PE2_X low; MCU in reset/ROM/download: P1; V_SYS off, V_PRE/V_BR up: P14; V_BR off: no charge source |
| TPS61023 EN | = VBR_OK; **not credited** as a charge block |

**BT1.** BT1 is outside the store permits; CHG_INH defaults to charge-allowed; B-I1 and the reset inhibit stay withdrawn. Kept on the store side: **BT1-first**, no store charging until BT1 READY + 2 s.
- **Epoch:** a store charge epoch starts at the first G_C grant after BT1 READY and ends when CHG_CMD stops.
- **READY loss:** firmware stops CHG_CMD at once; the grant falls ≤ 269 ms. So **BT1 and the store can both charge for ≤ T_OFF 269 ms** after a READY loss. The round-8 "never at once" is withdrawn. This line-side transient goes to #8 (V18); the store's own margins include it.

**DISCH OR: not needed for the line budget (dropped).** The binding limit is 3.25 VA sliding 200 ms from 1 s; the #8 recheck with BT1 charging from reset gives E2 = 3.022 VA ≤ 3.25 VA [C]. A store discharge adds no line draw.

**First second and fault limits (finding 7).** The limits are **16 VA in the first second (normal)** and **17 VA under a fault**. Rev 9's 16.94 VA and 5.085 VA are historical baselines, not the current limits. Store side: **zero BT1 modelling delta** in the first second (REST_MAX already includes HOLDCHG; the store charger and U_P are off until a fresh re-arm).

**Low-line (boot state only).** With BT1 charging from reset, the E2 valley is **16.22 V at 17.5 VAC / 4 Ω**, below V_LL min 16.33 V. This goes to **#8**, with the V_PRE timing (TPS61023 EN = VBR_OK).

## 5. Protection architecture and fault behaviour (findings 2–4)

### 5.1 Block diagram (round 9)

```
 V_BR ─[TPS61023, EN = VBR_OK (not credited)]─ V_PRE 3.678–3.921 V ─[BQ25173, ISET 1.74 k → 154/172/192 mA;
        /CE: 4.7k to V_PRE, low only via Q_CE1(G_C) + Q_CE2(PE2_C); interlock Q_IL1(G_D), Q_IL2(P_D)]─┐ OUT
  cell+ ─F1 Schurter UMT 250 T 1.6 A─── PACK+ ─── U_P TPS22950CDDCR (ON = G_D; RILIM 825 Ω, ILIM 1.09–1.81 A)
    │ (≤ 5 mm, on the + pad)             │        ─── TPS63802 VIN (EN = G_D) ─── V_BR
    │                                    └─ 1 M / 1 M → ADS1115 AIN0 (PACK+, diagnostic, not credited)
    ├─ CELL+_S Kelvin (ADC −0.25…+4.50 V)
    ├─ R_B1 1 k ─ C_B1 22 µF = V_B1   (BST2, LOT-S, U_A, hold, T1 pull-up)
    ├─ R_B2 1 k ─ C_B2 22 µF = V_B2   (UVK, LOT-I, IDLE_SEL/BYP, T2 pull-up)
 HSH1840-3R8857-R      NTC B57861S0103F040 on the can → TLV7042 window B → NTC_OK
    │
  cell− ─┬─ CELL−_S Kelvin (ADC CH11, fail-safe input)
   S-82A1ABT-I6T1U (VDD R1/C1 from cell+; VSS/VINI Kelvin at R3; VM via R2 from EB−)
   R3 33 mΩ (WSL2512R0330FEA)            ← cell−/R3 island (C-3)
   FET1 (DO via R_DO 2.2 k; Q_K1/Q_K2 override) ── CSD83325L ── FET2 (CO via R_G 100 k; Q_OV override) ── EB− = GND

   Kill chain (cell domain): every comparator "OK = high", each drives one series FET (DMG1012T, 10 M pull-down)
     S ─ Q_H (hold) ─ Q_BST2 ─ Q_UVK ─ Q_LOTS ─ Q_LOTI (∥ Q_BY) ─ VSS
     BST2  = TLV3012B on R3 (V_B1)                 UVK   = TLV3012B on the terminal (V_B2, own REF)
     LOT-S = TLV7031 (V_B1): LPV821 ×101 on R3 vs session tap     LOT-I = TLV7031 (V_B2) vs idle tap
     T1 (1 M to V_B1) ─┐ BAT54C ─ S         T1 → Q_K1 ─┐
     T2 (1 M to V_B2) ─┘                    T2 → Q_K2 ─┴─► FET1 gate to VSS (each alone)
     Hold: AUP1G74 + TLV3012B + R_H 1 M / C_H 10 µF (V_B1); G1 falling edge clears Q → Q_H off for tw, then retry
   Charge permit: Q_OV holds FET2 off unless Q_EN1 (NTC_OK) and (Q_EN2 (G_C) ∥ Q_EN3 (G_D)); BLOCK 100 k to V_BR
```

The gate pull-downs mean a dead IC leaves both FETs off. Q_K1/Q_K2 can only turn FET1 off.

### 5.2 Sensing, observability, U_P VIN floor, PACK+ (finding 4)

- **ADC.** CELL+_S −0.25…+4.50 V, CELL−_S −4.50…+0.25 V, offset dividers referenced to the ADS7953 REF (1.16 mV/LSB). Error: relative 0.45 %, absolute 7.5 mV. Cell voltage = CELL+_S − CELL−_S, correct with either FET open.
- **CELL−_S is a fail-safe input, not a classifier.** Any reading outside the normal band → U_P OFF, CHG_CMD and DISCH_CMD stopped at once; diagnosis uses rest readings only.
- **Observability.** Scan ≥ 100 Hz in every state. Every kill-chain trip holds FET1 off ≥ tw min 2.20 s, which is ≥ 220 samples, so every trip is seen.
- **Latch policy.** A trip with U_P OFF (pack-region signature) → NVS latch at once. A trip with U_P ON → one retry after a confirming rest and V5, then latch. Read at boot before any enable; a failed NVS write → RAM latch for that boot. **Limit:** the latch stops only firmware re-enables; the hardware retries every tw (§5.4).

**U_P minimum VIN.** U_P (TPS22950) has no UVLO; VIN min 1.8 V [S]. Floor = UVK fall min **2.256 V** − I × 284 mΩ (fuse max + R3 max + FET pair + copper) [C]:

| Current | VIN floor | vs 1.8 V | Duration |
|---|---|---|---|
| ILIM max 1.81 A | 1.741 V | ✗ (not credited) | ≤ tDIOV1 max 128 ms (the IC opens first) |
| VDIOV1 max current 1.32 A | 1.881 V | ✓ | sustained |
| Normal max 0.86 A | 2.012 V | ✓ | sustained |

**Transient floor.** The lowest legitimate burst minimum is V_WORK 2.500 V, against the UVK release max of **2.378 V**: 122 mV. **E-8** (bench): dip the terminal to 1.741 V for the UVK response and confirm U_P stays on, or turns off and **recovers** on the next G_D grant with no latch-up. A fail is a hold on U_P, not a protection gap.

**Excursion with firmware failed** (`out.md` §6b): at 5 °C and 0 °C EOL, at normal max, OC max or ILIM max, UVK trips in 178–531 µs and FET1 opens for ≥ 2.20 s; the cell returns to its OCV.

**PACK+ observation (finding 4, ruling).** PACK+ → 1 MΩ / 1 MΩ → **ADS1115 (0x49) AIN0**; I_PACK on AIN1, STAT on AIN2, /PG on AIN3. Firmware compares PACK+ with CELL+_S − I·R_path. Diagnostic only, **not credited** in any bound.

### 5.3 Kill chain: fail to TRIP, timing, hold-off (findings 2, 3)

**Series chain (ruling 3).** Two reservoirs from cell+ Kelvin (V_B1, V_B2; 1 kΩ / 22 µF each). Each comparator is "OK = high" (push-pull) and drives one series N-FET. Trip nodes T1 (1.00 MΩ to V_B1) and T2 (1.00 MΩ to V_B2) join S through a BAT54C; T1 drives Q_K1, T2 drives Q_K2, and either alone pulls FET1's gate to VSS against DO through R_DO 2.2 kΩ. Chain closed: T ≤ 0.25 V < Q_K VGS(th) min 0.5 V. **Any** chain FET off lets T1 and T2 rise.

**Supply loss trips.** The TLV3012B output is LOW during tON and below its 1.65–1.8 V supply range [S SBOS300C §9.4.5]; the TLV7031 output is ≤ its own supply.
- V_B1 lost (R_B1 open, C_B1 short, a package short) → BST2 low → Q_BST2 off → T2 (on V_B2) rises → **Q_K2 kills**.
- V_B2 lost → UVK low → Q_UVK off → T1 rises → **Q_K1 kills**.

There is no diode-OR node that one short can hold low. D_Q, U_T and the TLV7034 are removed.

**Timing (no VOH assumption).** Comparator falls → chain FET off (≤ 1 µs [E]) → T rises through 1.00 MΩ into C_T ≤ 100 pF [E] from 0.25 V to **1.8 V, the VGS where DMG1012T RDS(on) ≤ 0.7 Ω is specified** → FET1 gate discharged (≤ 1 µs [E]). **chain_t = 142 µs** at the lowest reservoir (2.315 V), 70 µs at 3.4 V [C]. This slower chain is carried into every response and the fuse I²t.

**DO contention.** DO sources ≤ 0.81 mA into R_DO; Q_K VDS ≤ 0.56 mV ≪ FET1 VGS(th) min 0.7 V. FET1 is held off by a FET that is specified on.

**Hold-off (retry timer, tolerance worst case).** AUP1G74 on V_B1. Any falling edge on FET1's gate (Q_K, or the IC's own DO) clears Q through 1 nF / 100 k → Q_H off → chain open → FET1 held off. Q̄ charges C_H 10 µF through R_H 1.00 MΩ; the hold TLV3012B clocks the flip-flop at REF → retry.
- **tw = 2.20–10.09 s** over R ±1 %, C_H −10 %/−15 %/−25 % (tolerance, temperature, DC bias) to +15.5 %, Q̄ level, REF ± VOS ± hysteresis, and C_H insulation [C/S/E].
- Edge capture: the CLR edge reaches ≥ 2.31 V against 1.61 V needed [C/E; EL-2, B-S3].
- Q stuck 0 → permanent hold (safe, visible). Q stuck 1 → no hold-off: hiccup at chain speed (latent; B-S3; IC and fuse remain).

**Reservoirs.** τ 22 ms; draw ≤ 25 µA each → V_B ≥ 2.315 V during any hold; a ≤ 200 µs fault pulse costs ≤ 21 mV. A collapse long enough to drain a reservoir is itself a trip.

**Remaining latent single point (stated).** A PCB short from **node S to VSS** holds T1 and T2 low and masks every comparator. (A T1 or T2 short masks one side only.) Mitigation: layout rule **L-T** for #10 (S, T1, T2 on an inner keep-out with no VSS copper within 0.5 mm, guarded to V_B, conformal-coat exclusion noted) and production test **B-S1** (each comparator forced through its input, FET1-off observed). The IC (VSHORT/VDIOV1/VDL) and the fuse remain independent.

**Sweep.** A pack-region fault R_f (0–5 Ω) from PACK+ to GND, at each cell state and V0 (float max, V_END, VDL max), with least-favourable values. Outcomes B (BST2), U (UVK), S (IC VSHORT), O (IC VDIOV1), L/Li (LOT), R (residual); table in `out.md` §6c. Every bolted and low-resistance point is B or U; the longest B or U response is **607 µs**. **No residual on the 0–5 Ω grid in either mode.**

**Nuisance immunity:**

| Check | Margin |
|---|---|
| BST2 vs U_P limit (ILIM max × R3 max, 60.6 mV) | 12.1 mV |
| BST2 vs U_P turn-on inrush (39.6 mV) | 33.0 mV |
| BST2 vs a limit overshoot faster than tLIM | **[U]** → B-S2/EL-2 |
| UVK vs the lowest legitimate terminal (2.500 V) | 122 mV (release ≤ 2.378 V) |

**FMEA** (29 rows, `out.md` §6c-L): every reservoir loss, chain-FET open, BAT54C open, Q_K short, R_DO open/short and hold-stuck-low row is **safe** (FET1 held off, visible). Latent rows (chain-FET short, one Q_K open, T1 or T2 short, hold stuck high, LOT no-trip, Q_BY short) each leave the other channels, the IC and the fuse; production tests B-S1, B-S3 and B-L1 cover them. The S-to-VSS short is the only single latent fault that masks every comparator (L-T).

**Proof obligations:** EL-2 (SPICE of comparator → chain → T → Q_K → FET1, and the hold, at 1.8 and 3.4 V, low overdrive); TI-5 (tPD at 20–100 mV overdrive); TI-2 (CSD83325L ISM pulse width); B-S1; B-S2; B-S3; X-ESR.

### 5.3b LOT: low-trip channel on R3 (round 9: two TLV7031, Q_BY bypass)

The lead did not accept round 7's 1.5–5 Ω residual. LOT compares the filtered current against k × the cell voltage, which is a **resistance threshold** at any charge level (the load is constant power; a fault is a resistor). Charge current has the opposite sign, so LOT is discharge-only. The 0.1 % string, the full tolerance stack and the 5 % detection overdrive are unchanged from round 8. Numbers: `out.md` §6c-L.

**Round 9 changes (ruling 2).**
- **LOT-S and LOT-I are two TLV7031** on different reservoirs (V_B1, V_B2), and each drives its own series chain FET. No package or node is shared with UVK or BST2.
- The idle channel is no longer gated by logic. During a permitted session, **Q_BY** is switched on across Q_LOTI, so a LOT-I trip cannot open the chain. Drive: G_D → Q_INV pulls IDLE_SEL low → Q_INV2 off → BYP rises through 10 MΩ → Q_BY on (≤ 1.64 ms after the grant).
- **R_G2 470 k** (was 220 k): IDLE_SEL re-arms **0.74–18.22 s** after G_D falls, so the end-of-session decay (≤ 0.35 s) is done ×2.1 before the idle threshold returns.
- Fail-safe: G_D low, missing or V_SYS off → IDLE_SEL high → Q_BY off → **LOT-I armed** (the most sensitive).

**Thresholds** (fault current that trips; earliest = false-trip side, latest = detection side) [C]:

| Terminal | Session earliest–latest | Session R_th | Idle earliest–latest | Idle R_th | Worst normal filtered I |
|---|---|---|---|---|---|
| 2.256 V | 0.367–0.408 A | 5.52 Ω | 19.5–31.1 mA | 72 Ω | below the normal domain |
| 2.500 V | 0.407–0.452 A | 5.53 Ω | 21.9–33.7 mA | 74 Ω | below the normal domain |
| 2.800 V | 0.456–0.505 A | 5.54 Ω | 24.9–37.0 mA | 76 Ω | 0.322 A |
| 3.100 V | 0.505–0.559 A | 5.55 Ω | 27.8–40.2 mA | 77 Ω | 0.289 A |
| 3.411 V | 0.556–0.614 A | 5.55 Ω | 30.9–43.5 mA | 78 Ω | 0.262 A |

**False-trip analysis [C]:**

| Case | Margin |
|---|---|
| Session, steady + TX bursts through τ_D min and the IN− dip through τ_V min; 0/5/15/25 °C, new and EOL, η 0.80, 265 cap. Worst 0.356 A at 2.543 V against 0.413 A | **×1.159** (≥ ×1.15) |
| Session start, idle channel (armed ≤ 1.64 ms after the grant; filtered current ≤ 10.2 mA) | ×2.19 |
| Session start, session channel | ×1.17 |
| Session end: decay ≤ 0.35 s; re-arm ≥ 0.74 s | **×2.1 in time** |
| Charge → discharge switch | EL-6 [U] |
| Idle: 56 µA against 19.5 mA | ×352 |
| Firmware defects (continuous TX, backlight above the cap) | may trip → store off (safe direction) |

**Coverage and hold-off.** Edges: session ≥ 5.26 Ω, idle ≥ 73 Ω. Onset → FET1 off ≤ **304 ms** over every former-residual grid point (idle alone ≤ 11 ms), then held off tw ≥ 2.20 s. Duty ≤ 12.1 %; fault-site average ≤ 0.245 W in a session and ≤ 0.0106 W idle (peak 3.43 W at 1.5 Ω for ≤ 11–304 ms per retry), against round 7's 3.43 W continuous.

**Remaining bands (stated):**

| Band | When | Bound | Ends |
|---|---|---|---|
| R_f > 73 Ω | any | ≤ 0.149 W | cell discharge to VDL; firmware latch |
| 5.26 Ω < R_f ≤ 73 Ω | **only while DISCH_P is granted** | ≤ 2.10 W at the session edge, falling as 1/R_f; energy ≤ 2.7 kJ (one session) | DISCH_P falls (V_END, session end, or fail-off ≤ 500 ms) → idle threshold after ≤ 18 s → trip ≤ 304 ms |
| Fault masked by the store charger feeding PACK+ | any | charger ≤ 192 mA | charge permit; V19 |

**FW-LOT (not credited):** in a session, cell current > 1.3 × expected P/V for > 1 s → end the session, NVS-latch, report.

**Standing drain.** LOT front end ≤ **5.04 µA** idle (typ 2.23); the whole round-9 protection block ≤ **31.2 µA** max (typ 24.5). V8 (cell-side board draw) ≤ **46.5 µA**. U_T's 20 µA is gone.

**Proof obligations:** EL-6 (SPICE with TI LPV821 + TLV7031 models: start/end transients, TX bursts at 2.5 and 3.41 V, Q_BY timing); B-L1 (1.5–100 Ω faults, both modes, EOL-equivalent, cold); B-L2 (a 265 cd/m² session, forced TX and a BT1 top-off at 2.5 V, no trip over 30 min).

**Stock:** TLV7031DBVR 6,417 authorised (Digi-Key 6,343) [S, store_prices.json]. LPV821DBVR thin (Mouser 4, TME 1,182): **H-LOT-SRC**.

### 5.4 Retry stress and the PACK+ short (findings 3, 4)

Persistent pack-region short, hardware retrying every tw min (`out.md` §6c):

| Item | Value | Limit |
|---|---|---|
| Peak current (ESR min 0.5 × DC max [E]) | 31.9 A | FET ISM 52 A [S] (TI-2) |
| Interrupt bound without an ESR assumption | 116 A | fuse breaking 200 A [S] |
| Longest covered response (B or U) | 607 µs | tw min 2205 ms |
| Duty | ≤ 2.8e-4 | — |
| Fuse I²t per pulse | 0.121 A²s | 1.30 A²s (22 % of 5.89, repetitive derating [E]) |
| Fuse RMS | 0.235 A | In 1.6 A |
| FET pair average | ≤ 1.64 mW | — |
| Cell drain in hiccup | **2.75 mA** (pulses 1.91 + DO contention 0.81 + R_H 0.004 + standing 0.031) | — |
| End state | ≈ 73 h to VDL → IC power-down; no further edges without a load path | — |

**The charger into a PACK+ short (Q-10A ruling).**
- A hung MCU stops HB, so the charge grant falls ≤ 269 ms (P3). **Closed by the permit.**
- A firmware defect that keeps the charge HB running (P5): ≤ 192 mA continuous, ≤ 0.75 W at the fault site, line draw = V3. The firmware PACK+ stop is **not credited**. **Residual → rev 10 (V19).**
- BQ25173 pass shorted: ≤ I_OS max 0.459 A until U90 OS / firmware (rev-9 bound).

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
- **C-6:** only ≥ 1 kΩ series elements (R_B1/R_B2 1 k, the BST2 input 1 k, the UVK divider, the LOT string) may bridge PACK+ or cell+ to the island; capacitors on PACK+ are series pairs.
- **C-7:** a post-fuse strip ≥ 2 mm wide, with Kapton under the can.

## 6. Charger (finding 6)

V_BR → TPS61023 (V_PRE 3.678–3.921 V; EN = VBR_OK) → BQ25173 → fuse → cell+, returning through FET2/FET1/R3. /CE is the round-9 permit consumer (§4). Path 256 mΩ; headroom at float 0.268 V ≥ 0.255 V.

- **Overdischarge restart** through the FET1 body diode: headroom 0.423 V ≥ dropout 0.278 V; ≤ 153 mW in the diode until VDL.
- **R_ISET 1.74 kΩ → 154/172/192 mA.** The branch asks **0.2697 A** at V_BR 3.30 V, including the /CE pull-up (0.84 mA from V_PRE while charging); the V_BR loop limits it (EL-1).
- **Rest protocol (finding 6).** (1) Sample STAT on AIN2 (steady LOW over the last 1 s for a "full" candidate). (2) Stop CHG_CMD. (3) **Observe the consumer off:** G_C low on U150 P0.5 (≤ t_off 268 ms after the last edge; charge continues meanwhile and is modelled as charging) plus one I²C read, budget T_OBS 100 ms. If G_C is not seen low within 368 ms, the rest is unqualified and a diagnostic is raised. (4) Rest 2 s. (5) Read CELL±. (6) Restart CHG_CMD: ≥ 8 fresh edges (≤ t_on 160 ms) + consumer restart 50 ms [E/U] = **T_REGRANT 210 ms**.
- **Charge duty 57.69/60** (2.1 s off per 60 s interval plus 210 ms after it), integrated exactly. The restart also satisfies FW-HB4.

**H-STORE-ISET:** the fixed R_ISET is reviewed before production against EL-1 and the bench.

## 7. Recharge (findings 6, 7)

### 7.1 Firmware rules

- Every declaration happens only at a rest reading, where est = (reading − abs)/(1 + rel) − RELAX ≤ true OCV.
- **V5** is declared when the slowest estimate is ≥ V5_fw (the lower of the fixed table, max over EOL and new-max, and the in-situ C estimate − 10 %).
- **FW-4 split:** D_pre = 2 % urgent-RX allowance below V5; 10 % from V5 to full; free after full.
- **Missed rest:** rescheduled ≤ 5 s after the blocking event; it resets the settled run; every declaration is scored with one missed rest added and the 2 s handoff.
- **Wakes** start a new session.

### 7.2 BT1 first and READY

**BT1 READY, worst case:** 19.5 F (15 F + 30 %) × 2.420 V / 40 mA = 1179.7 s + HU14 admission 2.3 s + one HU cadence 10 s = **1192 s (19.87 min)** [C/S].

**Handshake:** HU READY (HU3) → wait 2 s → start CHG_CMD.

**READY lost** (MODE = 1 or HU13 expiry) → CHG_CMD stopped at once; store /CE goes high ≤ T_OFF 269 ms, so BT1 and the store may overlap for ≤ 269 ms (→ #8). BT1 has priority and the (c) clock pauses. Re-entry from the 2.292 V READY floor (to 2.420 V, plus dwell and cadence) takes **≤ 75 s** per event [C].

**One READY loss during (c)** leaves (c) at **+43 s**, below the 60 s line. So a READY loss is treated as a **wake-class event that restarts (c)**, as in round 7. This is recorded as a rev-10 assumption, not a pass.

**Reset:** the store charger is off until a fresh CHG_CMD re-arm (§4, P6), and BT1 charges by default.

### 7.3 Targets and margins

`out.md` §5c covers 15 and 25 °C rooms, cell = room and room + 2 K, EOL and new-max, window B, the FW-4 split, and BT1 full or empty ((c) counted from READY). Scoring adds one missed rest and the 2 s handoff.

| Cadence | (a) ≤ 12 min, worst margin | (b) ≤ 60 min | (c) ≤ 45 min from READY | Pass ≥ 60 s |
|---|---|---|---|---|
| **60 s** (round 9) | **+298 s** (scored 7.0 min) | **+598 s** (50.0 min) | **+118 s** (43.0 min, 15 °C new-max) | ✓ |
| 60 s, one READY loss during (c) | — | — | +43 s | ✗ → wake-class restart (§7.2) |

The worst session-end OCV is 2.864 V (15 °C, EOL). The 210 ms re-grant and the 100 ms observation are in the duty.

**Double-empty start:** BT1 READY ≤ 19.87 min, then (c) ≤ 43.0 min, so store V5 ≤ **62.9 min** from the start (info). HVAC control is ready at BT1 READY. Until store V5, a wake runs line-only (dimmed, "Saving power").

### 7.4 Guaranteed charge current (dark, 1.232 W; `out.md` §5)

| State | I_CHG min |
|---|---|
| DK, contract | 154 mA |
| DK with BT1 top-off | 119 mA |
| RX 20 % with BT1 top-off | 95 mA |

### 7.5 Option B at 5 °C (L-C exception) and the no-charge floor

- **Window B** (E-3 taken conservatively as can ≥ 0 °C, + 1 K offset + 2 K lag): the nominal cold edge is 4.3 °C.
  - Charge is **guaranteed blocked below 3.01 °C** (lowest falling edge over all tolerances).
  - Charge is **guaranteed allowed above 5.57 °C** (highest rising edge).
  - Between those two, it depends on the unit and the direction.
- In a steady 5 °C room, charging needs ≥ 0.57 K of powered rise (an estimate until TH2).
- With no rise, the Should is met on carried-over charge: **14.2 min** with CO on (in window, FET pair on; 265 cap, before the BT1 debit).
- With CO held off (a steady 5 °C cell below its edge), discharge runs through FET2's body diode: **8.3 min**. This is the **L-C exception**, a Should-tier miss accepted pending TH2; it is not a pass. Q_EN3 does not change it: the NTC override holds FET2 off out of window by design.
- At 0 °C the figures are 11.8 / 6.3 min (info).
- **Q-L1 (ruled, round 7):** the floor stays at 3.01 °C guaranteed-off and 5.57 °C guaranteed-on.

### 7.6 Unpowered storage: install-by is conditional (finding 8)

**Conditions (all must hold):**
- stored at 0–25 °C;
- shipped at 2.95 ± 0.05 V (worst 2.90 V);
- a new cell (C ≥ 680 F × 0.75 at 0 °C = 510 F);
- cell leakage ≤ 70 µA (the 72 h value used as a bound [S]);
- board ≤ **46.5 µA** max (V8; includes the round-9 protection block, 31.2 µA: 3 × TLV3012B, 2 × TLV7031, dividers, R_T1/R_T2, gate pull-downs, AUP1G74, Q_K IDSS and the LOT front end). Typical board 29.7 µA [E].

Endpoints: **VDL max 2.455 V, the earliest the IC can power down** (the first charge then needs the automatic body-diode restart), and 2.2 V (FW-LOW: refuse charge → service).

| Start | Case | I µA | days → VDL max | days → 2.2 V |
|---|---|---|---|---|
| 2.90 V | max | 116.5 | **22.5** | 35.5 |
| 2.90 V | board typical | 99.7 | 26.4 | 41.5 |
| 2.95 V | max | 116.5 | 25.1 | 38.0 |
| 2.95 V | board typical | 99.7 | 29.3 | 44.4 |

**Install-by: 21 days (stated, conditional on all of the above)**; the calculated worst case is 22.5 days to the earliest IC power-down. To 2.2 V it is 35 days; below 2.2 V firmware refuses charge and asks for service. The round-6b 43 days is withdrawn. Shipping class is H-SHIP-UN3508 (unchanged).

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

Baseline rev 9 @ 0253714 (historical; finding 7): I_OS 360/406/459 mA; first second 16.94 VA; persistent fault 5.085 VA; state D 3.20803 VA. **Current limits: 16 VA first second (normal), 17 VA under a fault.** **Inputs only, no pass/fail claim.** The full table is `out.md` §7; round-9 changes are in bold.

| # | Input | Value |
|---|---|---|
| V1 | V_BR capacitance added | +54 µF nom, +65 µF max |
| V2 | U90 enable extra time (I_OS min/nom/max) | +0.63/+0.56/+0.50 ms |
| V3 | Charger branch, loop active (incl. /CE pull-up) | **0.2697 A** |
| V4 | Charger branch, loop failed | **0.2966 A** |
| V5 | Delta vs the S5 charger | **+132 mA** |
| **V6** | Charger sequencing | /CE off by default (**4.7 k pull-up to V_PRE; low only via Q_CE1 ∧ Q_CE2**); TPS61023 EN = VBR_OK (V_PRE timing → #8); no overlap with WIN or the U90 inrush; V_PRE capacitor ≈ 83 µC per enable [E] |
| **V7** | Always-on 3V3 load | **3.12 mW** (0.946 mA): NTC worst 0.93, grant pull-down 1.09, round-9 permit logic 0.155, NP/dead-time/N_X pull-ups 0.24, Q_CE gate networks 0.20 (charging), Q_INV gate 0.10 (session), pumps 0.07, STAT/PG pull-ups 0.14, ADS1115 0.017 |
| **V7b** | V_BR/V_PRE pull-ups | **4.00 mW max** (BLOCK 100 k 0.11; /CE 4.7 k while charging 3.89) |
| **V8** | Cell-side standing draw | **46.5 µA max**; 33.9 µA after a UV trip |
| **V9** | Store thresholds | V_RES 2.57, V_END 2.520 (burst-min), **UVK 2.256–2.368 (release ≤ 2.378)**, VDL 2.340–2.455 V |
| V10 | TPS63802 behind U_P | unchanged; EN = G_D |
| V11 | Debit per TPS63802 enable | 0.25 mJ + IQ × t_on |
| V12 | Backfeed | U_P OFF blocks; U_P ON counted as a V_BR source ≤ 0.434 A, stopped by VCU; RCB/PFM not credited |
| V13 | U_P RILIM 825 Ω | ILIM 1.09–1.81 A |
| V14 | ADC | CH11 = CELL−_S; ranges as §5.2; ≥ 100 Hz |
| **V15** | Readback | **U150 P0.3 PE2_C, P0.4 PE2_D, P0.5 G_C, P0.6 G_D (10 k series); ADS1115 at 0x49: AIN0 PACK+ (1 M/1 M), AIN1 I_PACK (10 k/100 nF), AIN2 STAT (330 k), AIN3 /PG (100 k)**; 74HC165 withdrawn |
| **V16** | Permit inputs | GPIO55/54 dynamic; WDO_N 1 MΩ pull-down in stub B; **TPS3430 VDD and WDO pull-up (≤ 100 kΩ) on V_SYS (#10)**; 0 extra GPIO |
| **V17** | Kill-chain + LOT draw (cell only) | **≤ 31.2 µA** (typ 24.5; in V8); after a trip, for tw: R_H ≤ 3.8 µA + DO 0.81 mA |
| V17b | V8 replenishment (line, dark) | ≤ 0.561 mW, inside the dark-charge allowance |
| **V18** | BT1 order / interlock | BT1 outside the permits (CHG_INH default allowed); store: no charge until READY + 2 s; READY loss → CHG_CMD stopped, **BT1 + store overlap ≤ 269 ms (→ #8)**; B-I1 and the DISCH OR withdrawn (E2 3.022 VA ≤ 3.25 VA) |
| **V19** | Line, first second, faults | **16 VA first second (normal), 17 VA fault**; rev-9 figures historical; **zero BT1 modelling delta**; low-line (boot state only): **E2 valley 16.22 V at 17.5 VAC / 4 Ω < V_LL min 16.33 V → #8**; V_PRE timing → #8; charger into a PACK+ short ≤ V3 (≤ 0.75 W at the site) while the charge HB runs, **firmware PACK+ stop not credited**; hung MCU drops the grant ≤ 269 ms; pass short ≤ I_OS max |
| **V20** | Cell-domain parts (round 9) | TLV3012BIDBVR ×3 (BST2, UVK, hold), TLV7031DBVR ×2, LPV821DBVR, SN74AUP1G74 (hold), DMG1012T ×9, DMN2041L-7 ×5 (Q_OV, Q_EN1–3, Q_INV), BAT54C, BAT54S + BAT54, R_B1/R_B2 1 k + C_B1/C_B2 22 µF, R_T1/R_T2 1.00 M, R_H 1.00 M + C_H 10 µF, UVK 866 k / 1.00 M 0.1 % + 220 pF, LOT string 1.330 M / 1.560 M / 100 k 0.1 %, gain 1.00 M / 10.0 k, τ_D 100 k + 1.0 µF, IDLE_SEL 470 k + 22 µF + 22 Ω, BYP 10 M. **Removed:** TLV7034, LVC1G123, RB751S40 ×5, AUP1G08 (U_G) |
| **V21** | Permit block | per direction: TPS3831G33, AUP1G08 ×2, AUP2G17, AUP1G14, TLV3011B, AUP1G74, AUP1G11, DMN63D8LDW, BAT54S, BAT54, C0G/X7R; shared: DMN63D8LDW ×2 (/CE packages A, B), WDO_rx 1 M, /CE 4.7 k, BLOCK 100 k. **Removed:** SN74LVC08A, AUP2G08, LVC1G38, TPS3831K33 |

Venting is room-side only (§8). The V-0 and E-M2 zones, L-I-1…4 and **L-T** are layout requirements for #10.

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
| DMN2041L-7 | Q_OV, Q_EN1/2/3, Q_INV | 3,523 | $0.04 |
| TLV7031DBVR | LOT-S, LOT-I (round 9) | 6,417 (Digi-Key 6,343, Arrow 37) | $0.66 / $0.41 / $0.66 |
| LPV821DBVR | LOT amplifier | findchips 2026-12-14: Mouser 4, TME 1,182, Chipstock 14,620; authorised status [U] | $1.22–3.20 [S]; **H-LOT-SRC** |
| TLV3012BIDBVR | BST2, UVK, hold (3 total, round 9) | Mouser 3,019 (manual check 2026-12-14 15:56 PT) | $1.63–$3.35 [S]; split [U] |
| **TLV3011BIDBVR ×2, TPS3831G33DQNR ×2, SN74AUP1G11 ×2**, SN74AUP1G08 ×4, SN74AUP1G74 ×3, SN74AUP2G17 ×4, SN74AUP1G14 ×2, DMN63D8LDW ×4, DMG1012T ×9, BAT54C/BAT54S/BAT54, C0G 470 nF | permit block, kill chain, hold, LOT | **not scraped [U]** (EL-4, pre-freeze hold) | [U] |

**H-STORE-SRC, two pre-freeze requirements (unchanged):**
1. **Cell.** Single source, 414 in stock. A buffer-stock decision (lead) and a qualified second LIC source are needed before a larger build. HS1225 is reserved volume only.
2. **Protection IC.** A qualified fallback is needed before freeze; none is qualified today. Candidates are an ABLIC custom-threshold order (A-3) and a BQ2970x-class OTP part. S-8240ADC is excluded (VCU = 3.8 V).

**H-LOT-SRC (new, pre-freeze, F9).** LPV821DBVR has thin authorised stock. Before freeze, qualify a second zero-drift op-amp (VOS ≤ 10 µV, IQ ≤ 1 µA, 1.7 V supply, rail-to-rail input near VSS) or re-derive the LOT string and margins for the alternative's VOS.

**EL-4 (pre-freeze hold, distinct from H-LOT-SRC and the fallback IC).** The round-9 logic and comparator parts above are not yet scraped. TLV3011B, TPS3831G33 and AUP1G11 stock are [U]. The SN74LVC08A and its SCAS283 check are withdrawn with the part.

The C0G 470 nF value is the most likely availability problem; the fallback is 2 × 220 nF C0G in parallel, with the bounds unchanged within ±5 %.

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
| E-8 loaded excursions | terminal < 2.2 V only during the UVK response (≤ 531 µs in the excursion table; ≤ 607 µs anywhere in the sweep); pulses ≤ 31.9 A at ≤ 2.8e-4 duty | B-S1 |
| E-9 terminal 3.8–3.98 V | ≤ 2 s per event (VCU), OCV ≤ 3.784 V | bench IC thresholds |

The questions in the round-6b FAE list are optional confirmations now; nothing waits on them.

### 10.3 Questions and handoffs

- **#8 (lead to forward):**
  - **Q-8A:** E2 valley 16.22 V at 17.5 VAC / 4 Ω is below V_LL min 16.33 V (boot state only, BT1 charging from reset).
  - **Q-8B:** V_PRE timing with TPS61023 EN = VBR_OK.
  - **Q-8C:** BT1 + store charge overlap ≤ 269 ms after a READY loss (a line-side transient).
  - Questions 1–2 from `bt1_reset_recheck.out.md` (already forwarded).
- **#10:**
  - **Q-10A (ruled):** U150 P0.3–P0.6 readback; ADS1115 at 0x49 (AIN0 PACK+, AIN1 I_PACK, AIN2 STAT, AIN3 /PG).
  - **Q-10B:** TPS3430 VDD and its WDO pull-up (≤ 100 kΩ) on V_SYS.
  - **L-T (new layout rule):** S, T1, T2 on an inner keep-out with no VSS copper within 0.5 mm, guarded to V_B; conformal-coat exclusion noted.
  - L-I-1…4 (§5.5), E-M2 zones (§8.3).
- **UX:** acknowledge the **265 cd/m²** store cap (inside the pre-accepted ≥ 250; silent; panel spec ≥ 300). UX-B…E unchanged.
- **Firmware (#10):** FW-HB0…6, the rest protocol (§6), the 265 cap, settled-full with the round-9 qualification sources and the missed-sample rule (§1.3), FW-5, FW-LOT, and the READY-loss restart of (c).
- **Mechanical:** no new questions. MECH-1…5 stand.
- **Lead:** Q-L3, the stated LOT bands (5.26–73 Ω only while a session is granted, ≤ 2.10 W; > 73 Ω at any time, ≤ 0.149 W); and the stated single-point residuals (S-to-VSS short under L-T; /CE pull-up open; G_C/G_D stuck high; P5; the charger into a PACK+ short).
- **Vendors (optional):** A-1 (DO into R_DO, ≤ 0.81 mA for ≤ 10.09 s), A-3, TI-2…5, S-1.
- **Mine:** EL-1 (V_BR loop SPICE), EL-2 (kill chain + hold), EL-3 (fallback IC), **EL-4** (scrape the round-9 permit and kill-chain parts), EL-5 (permit SPICE at the tolerance corners), EL-6 (LOT SPICE).

**[E]/[U] items to close:** hold edge capture (EL-2/B-S3); consumer stop times (B-PM); C_T ≤ 100 pF; TLV7031 tPD (typical only, 20 µs bound); DMN63D8LDW RDS; TPS3831 transient response (typical); stock for TLV3011B, TPS3831G33 and AUP1G11.

**Ruled and closed:** Q-L1 (3.01 °C off / 5.57 °C on); Q-L2 (LOT); Q-H1 (no first-second delta); Q-10A (per ruling 7722009409).

**Holds (distinct):**
- H-STORE-LIFE;
- H-STORE-VENT (bench-verify);
- H-STORE-SRC (cell; second LIC source);
- **H-LOT-SRC** (LPV821 second source, pre-freeze);
- **fallback protection IC** (pre-freeze);
- **EL-4** (round-9 logic and comparator stock);
- H-STORE-ISET;
- E-3 (bench-verify);
- H-SHIP-UN3508.

### 10.4 Bench gates (each needs Stefan's approval and the lithium review; none is done)

1. **B-E1:** η ≥ 0.80 over the §1.4 window. **Release-blocking.**
2. Runtime at a 15 °C room, EOL-equivalent, from settled full, 265 cd/m², with a BT1 refill late in the session and the cell temperature logged.
3. V_BR loop with I_CHG 192 mA (H-STORE-ISET).
4. IC thresholds in circuit, and guarded restart by state.
5. **B-S1:** pack-region shorts over R_f 0–5 Ω at EOL-equivalent ESR, 0 and 25 °C; each comparator forced through its input; each Q_K checked alone; reservoir-loss trips (R_B1, R_B2 lifted).
6. **B-S2:** BST2 trip on three units; no trip at ILIM max, U_P turn-on into max C, or TX bursts at V_END.
7. **B-S3:** hold tw at 2.3 V and 3.4 V with the 10 µF C_H; CLR edge capture.
8. **B-T1:** settled-full against a reference meter, with injected missed/unqualified rests and stale ADS1115/U150 reads; STAT polarity.
9. **B-P1:** U_P ILIM at 825 Ω; TSD with firmware in reset; OFF-state reverse block.
10. B-F1: fuse on a FET1-shorted fixture.
11. **B-F2 / L-I-4:** fused bypass at 0 °C EOL-equivalent.
12. B-N1 (§8.4).
13. TH2: self-heating with slots open; the 5 °C-room charge edge.
14. **B-PM:** the §4.5 acceptance matrix at the consumer pins, including WDO dominance, WDO_N open, fresh re-arm, V_SYS 0/0.5/0.8/2.9 V with V_PRE/V_BR up, the /CE interlock, and each permit FET lifted.
15. **B-R1:** a BT1 READY loss during store charge → CHG_CMD stops in ≤ 269 ms; double-empty timing.
16. **B-V1:** first-sample vent inspection before the enclosure print.
17. **B-L1:** LOT trips on 1.5–100 Ω, both modes, EOL-equivalent, cold; Q_BY latent case.
18. **B-L2:** no LOT trip in a 265 cd/m² session with forced TX and a BT1 top-off to 2.5 V, for 30 min.
19. **E-8:** U_P stays on or recovers for terminal dips to 1.741 V for the UVK response.
20. **B-Q3:** Q_EN3 production test (FET2 on in a session, off with no grant).

## 11. Evidence and limits

- Calculation only. Run on **builder.mi** in Docker (`elec-store-model9`, round 9, 2026-12-14 20:15 Pacific, rc 0, `--rm`), matching an earlier local Docker run. No bench data, no SPICE, no schematic, no ERC/DRC.
- **Typical-only datasheet values are not credited** in any guaranteed bound; estimates are tagged [E] or [U] in `out.md`.
- The IC thresholds are design-guaranteed over −20…+60 °C. The comparator tPD at low overdrive (20 µs) is assumed (TI-5); the TLV7031 tPD and hysteresis are bounded by estimate. The kill-chain timing uses only the passive R_T·C_T rise with C_T ≤ 100 pF [E]. The U_P ILIM band at 825 Ω is extrapolated (TI-4). The LPV821 IQ above 25 °C (×1.5) is [E].
- The permit bounds use AUP/TLV3011B/TPS3831 datasheet limits, ±5 % C0G and X7R 0.75–1.10. The consumer stop times (BQ25173 after /CE, TPS63802 shutdown) and the TPS3831 transient response are [E]/[U] (B-PM).
- Life is extrapolated; cold C and ESR are interpolated; the self-heating rise is [E] until TH2.
- Price and stock are a dated snapshot. TLV3011B, TPS3831G33, AUP1G11 and the other round-9 logic parts are not scraped (EL-4). BQ25173 is a scraper gap.
- The part counts are hand counts from the `out.md` parts lists [C].

## Appendix: prior art (context only, not design input)

Another agent supplied this; no number above uses it.
- **Nest:** Google lists rechargeable lithium cells in Nest Learning Thermostat Gen 3 and Gen 4 and Nest E, and 2 × AAA in the 2020 Nest [S support.google.com/googlenest/answer/9230098]. Google says a weak no-C-wire supply can disable features or cause HVAC chatter [S answer/9251212].
- **iFixit:** its 380 mAh replacement for Gen 2/3 is explicitly smaller than the original; the OEM capacity is unverified.
- **ecobee:** the Premium and Enhanced are touchscreen models with radar [S ecobee.com].
- **Mysa:** central-HVAC units need a C wire or an adapter (≈ 3 VA each) [S help.getmysa.com].

The common approach is a lithium cell with a protection circuit, which this design follows at a lithium-ion-capacitor scale.
