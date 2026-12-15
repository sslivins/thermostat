# Energy-store upsizing study (issue #9), round 8

Status: **planning study. Calculated, not measured.** No contract edits. Round 8 answers review #9 7720789338 (F1–F9) under the lead's round-8 rulings. It also:
- adds the simplification pass the lead asked for, with part counts before and after;
- reports the Must at η 0.80 and 0.85;
- corrects the round-7 §6 text on BT1 and the line budget;
- records the #8 BT1-from-reset recheck.

The settled choices stay: one Eaton **HSH1840-3R8857-R** at a **3.37 V** float, BT1 charging first (L-E), the split FW-4 (L-G) and BST2.

**What changed in round 8 (one line each):**
- **F1 (discharge path):** a third enable, **Q_EN3** (gate = the discharge grant G_D), sits in parallel with Q_EN2, so FET2 is on during a permitted discharge. The Must was rerun on the FET-on path (§1.2, §3).
- **F2 (fail-off):** the lead relaxed fail-off to **≤ 500 ms at the consumer**. The stale-command bound is now 0.2 s + 273 ms = **473 ms**. WDO is dominant at the consumer through a new **PE2** node (RESET ∧ WDO, with a 1 MΩ WDO pull-down), and the TPS3831 MR is tied off. U100 and the U_P divider are gone (§4).
- **F3 (LOT):** one fixed 0.1 % string with two taps feeds two TLV7034 channels, so nothing switches inside the divider. Full-tolerance and transient bounds are given (§5.3b).
- **F4 (masking):** the kill chain is now level-driven. Every source drives node T → Q_K directly, and U_T only holds node T. No stuck output can mask BST2 or UVK (§5.3).
- **F5 (UVK floor, PACK+):** a U_P VIN floor table at ILIM max, VDIOV1 max and normal max; a transient floor; and PACK+ on a spare ADC channel (§5.2).
- **F6 (Must at η):** at 300 cd/m² the Must misses at η 0.80 (−21 s). The smallest fix is a **275 cd/m² store backlight cap**: +78 s at η 0.80, +159 s at η 0.85 (§1.2).
- **F7 (STAT):** settled-full now uses the real BQ25173 STAT polarity, **steady LOW = VOUT > 98 % VREG** (§1.3).
- **F8 (install-by):** stated as **21 days**, conditional (calculated 22.4) (§7.6).
- **F9 (LPV821):** the second source is recorded as pre-freeze hold **H-LOT-SRC** (§10).
- **Simplify:** UVK and both LOT channels move onto one TLV7034 quad, and the permit block uses one SN74LVC08A quad and one SN74LVC1G38 NAND. The protection and permit blocks go from **86 to 84 parts** (§0.2).
- **#8 recheck (BT1 charges from reset):** the low-line start-up bus is 17.71 V (was 18.36 V); boot state E2 is 3.022 VA ≤ 3.25 VA; the first second is unchanged (§4.6).

Author: hw-electronics (claude-opus-5.5). Round 7 2026-12-14 17:45 Pacific; round 7b 18:10; round 8 2026-12-14 19:05 Pacific.

**Safety scope.** The HSH1840 is a lithium-ion capacitor (LIC), so it is a lithium-class cell. This study is design input for the hw-reviewer's lithium review; it does not claim the circuit is safe. There is no schematic, no SPICE and no ERC/DRC. Everything below is calculated from datasheets.

**Branch.** `study/store-upsize`, branched in round 1 from `origin/hw/cr3-radar` @ 22e04ba. Reference documents were merged in as documents only.

**Model and runs.**
- `hardware/power/store_upsize.py` (round 8; stdlib; imports `buffer.py` and `envelope.py`) writes `store_upsize.out.md`. Every number below comes from that file unless it is tagged otherwise. Reproduce with `cd hardware/power && python store_upsize.py > store_upsize.out.md` (about 1 min).
- The model ran on **builder.mi** in Docker `python:3.12-slim` as container `elec-store-model8b` (2026-12-14 18:59 Pacific).
  - It exited 0 and was removed (`--rm`); no `elec-store-*` container remains.
  - A local Docker run of the same file gave a byte-identical out.md. The committed out.md is the builder output.
  - sha256: `store_upsize.py` 2bcedef8…bbf7; `store_upsize.out.md` ad8f5545…5b74.
- `hardware/power/bt1_reset_recheck.py` / `.out.md` (commit a025135) holds the #8 recheck.
- Prices and stock come from `store_prices.json`, fetched 2026-12-14 15:05 Pacific. They are listings, not quotes. No new automated price run was made this round.

**Tags.** **[S]** sourced (a primary datasheet; a distributor listing for stock and price). **[C]** calculated. **[E]** engineering estimate or design choice. **[U]** unverified.

**Withdrawn in round 8:**
- U100 (the separate /CE NAND on CHG_P) and the 47 k / 33.2 k U_P ON divider;
- TPS3831 **MR = WDO** (its 10–30 kΩ internal pull-up would defeat the WDO pull-down);
- TPS61023 EN = CHG_P (now VBR_OK; never credited);
- the LOT idle leg (Q_G switching R_KI across R_KB), U_L TLV3012B and the UVK TLV3012B;
- the edge-only kill chain (node T clocked U_T, so a stuck-high source blinded later edges);
- the adaptive 15 s cadence (no longer needed; the margins hold at the 60 s cadence);
- the 300 cd/m² store cap;
- STAT "done = high-Z";
- the round-7 §4.6 "3.0 VA cap / +0.274 W" text, and the first-second "BT1 delta" (there is none);
- install-by "22 days".

Still withdrawn from round 6b:
- BST2's R_BS/D_B supply and its C_S/R_S hiccup;
- the 23.5 µs claim;
- the −4…+1 V ADC range;
- FW_CHG_OK and the wired-AND;
- "reverse blocked twice";
- the BT1 OR gate and B-I1;
- "BT1 top-off waits for store V5";
- BT1 READY 15.1 min;
- the 43-day install-by;
- every dependency on a written Eaton answer.

## 0. Verdict and finding map

Basis:
- HSH1840 at a 3.37 V float, end of life (EOL);
- active-touch load (ACT) at the 1.232 W set point;
- the **275 cd/m² store backlight cap**;
- scored from the **earliest real settled-float declaration**;
- a **full BT1 refill debit**;
- **no self-heating credit** unless stated.

| Requirement | Result | |
|---|---|---|
| **Must:** ≥ 15 min + 60 s at a 15–25 °C room, η 0.85 | 15 °C room **17.7 min (+159 s)**; 25 °C room 21.5 min (+393 s) | ✓ by design |
| **Must at η 0.80** | 15 °C room **16.3 min (+78 s)**; 25 °C room 20.0 min (+302 s) | ✓; **B-E1** stays release-blocking (§1.4) |
| Same at 300 cd/m² (round 7b cap, for reference) | η 0.85 15.9 min (+54 s ✗); η 0.80 14.7 min (−21 s ✗) | replaced by the 275 cap |
| **Should:** ≥ 10 min at a 5 °C room, cell charged, CO on | 13.6 min (+215 s) | ✓ |
| Steady 5 °C cell, no rise (CO held off, body diode) | 7.8 min | **L-C exception**, pending TH2 (§7.5) |
| UX: 400 cd/m² (stated, not a store state) | 11.3 min (15 °C room), 14.1 min (25 °C) | stated |
| UX: degraded reserve ≥ 60 s at 40 cd/m² | 168–209 s | ✓ |
| (a) end of a 15 min session → 5 min ≤ 12 min | worst scored 8.0 min | ✓ **+238 s** |
| (b) → settled full ≤ 60 min | worst scored 51.0 min | ✓ +538 s |
| (c) cut-off → 5 min ≤ 45 min, counted from BT1 READY (19.87 min worst) | worst scored 43.0 min | ✓ **+118 s**; +66 s after one READY loss |
| Double-empty start → store 5 min | ≤ 62.9 min (HVAC ready at BT1 READY ≤ 19.87 min) | stated |
| Pack-region short | Bolted and low-resistance faults: BST2 or UVK opens FET1 in ≤ 433 µs. **1.5–5 Ω:** LOT opens FET1 in ≤ 11 ms idle or ≤ 358 ms in a session, then holds it off ≥ 2.64 s. **No residual on the 0–5 Ω grid in either mode.** Stated bands: 5.07–73 Ω only while a session is granted (≤ 2.17 W); > 73 Ω at any time (≤ 0.149 W) | §5.3, §5.3b |
| Store permits: fail-off ≤ 500 ms at the consumer; WDO dominant; fresh re-arm; break-before-make | T_OFF ≤ **273 ms**; stale ≤ **473 ms**; WDO ≤ 1 µs + 5 ms; no re-grant without a fresh edge; break-before-make margin **20.8 ms** | §4 |
| BT1 outside the permits; DISCH OR | BT1 charges by default; DISCH OR dropped (line budget: E2 3.022 VA ≤ 3.25 VA) | §4.6 |
| Unpowered install-by | **21 days, conditional** (calculated 22.4) | §7.6 |

### 0.1 Review map (#9 7720789338)

| # | Finding | Closure | Where |
|---|---|---|---|
| F1 | FET2 off during a permitted discharge (the session ran through the body diode) | **Q_EN3** (DMN2041L-7, gate = G_D) in parallel with Q_EN2, in series with Q_EN1 (NTC_OK). In window, FET2 follows CO in a session. Out of window (cold), the hardwired inhibit stays, so discharge uses the body diode: the L-C exception, unchanged. The Must is rerun on the FET-on path. Q_EN3 short and open rows are added | §3, §1.2 |
| F2 | Fail-off bound and WDO dominance at the consumer | Lead ruling: **≤ 500 ms at the consumer**. T_OFF ≤ 273 ms at the slowest consumer; stale ≤ T_stale 0.2 s + 273 ms = 473 ms. **PE2 = RESET ∧ WDO_rx** (1 MΩ WDO pull-down in stub B, so open = asserted) clears both latches **and** gates stage 2 directly: /CE = NAND(G_C, PE2) on V_BR, U_P ON = G_D ∧ PE2. MR is tied to V_SYS. Fresh re-arm: edge-clocked latches plus **FW-HB0**. Break-before-make is bounded at the consumer pins (P12) | §4 |
| F3 | LOT tolerance and transients | A fixed 0.1 % three-resistor string (1.270 M / 1.620 M / 100 k) with session and idle taps on TLV7034 channels B and C. The idle output is gated after the comparator (AUP1G08 with an RC IDLE_SEL). Full tolerance stack. False-trip margins: session ×1.164; start ×1.17 (session) and ×3.29 (idle); end ×1.4 in time; idle ×344 | §5.3b |
| F4 | A stuck LOT output could mask BST2/UVK | Level kill chain: each source → its own diode → node T (100 kΩ pull-down) → **Q_K gate directly** (1.59 µs path). U_T's Q feeds back through D_Q to hold node T for tw. Stuck high → FET1 held off (safe, visible); stuck low → isolated by its diode. No masking | §5.3 |
| F5 | UVK transient floor and PACK+ observation | U_P VIN floor: at ILIM max 1.726 V (✗, not credited; ≤ 128 ms, because the IC's VDIOV1 opens first); at VDIOV1 max 1.867 V ✓; normal 1.994 V ✓. Transient floor: V_WORK 2.500 V vs the UVK release max 2.392 V (108 mV). PACK+ goes via 1 M / 1 M to a spare ADC channel [U, #10] as a diagnostic | §5.2 |
| F6 | Must margin at η 0.80 | 300 cd/m² misses (−21 s). **275 cd/m² store cap** (the largest 5 cd/m² step that passes at η 0.80 in both rooms): +78 s at η 0.80, +159 s at η 0.85, with the full 10.6 J BT1 debit. No hardware change. B-E1 stays release-blocking; if η < 0.80 is measured, the cap is re-derived | §1.2 |
| F7 | STAT polarity | BQ25173 STAT is open drain: **LOW = VOUT > 98 % VREG**, HIGH = charging, 1 Hz blink = fault [S SLUSE15]. Settled-full needs a **steady LOW** over the 1 s before each rest. Necessary, not credited (there is no termination current) | §1.3 |
| F8 | Install-by | **21 days**, conditional (calculated 22.4 days); 35 days to 2.2 V | §7.6 |
| F9 | LPV821 single source | **H-LOT-SRC**, a pre-freeze hold: qualify a second zero-drift op-amp (VOS ≤ 10 µV, IQ ≤ 1 µA, 1.7 V supply) or re-derive the LOT string for it | §10 |

**Lead additions in round 8:**
- **#8 BT1-from-reset recheck** (commit a025135): low-line start-up (17.5 VAC) bus 17.71 V (was 18.36 V); boot state E2 3.022 VA ≤ 3.25 VA; first second unchanged. Questions 1–2 are with the #8 owner.
- **Corrected round-7 §6 text:** §4.6.

### 0.2 Simplification (lead request): part count before and after

This is a hand count from the parts lists in `out.md` §6a, §6c, §6c-L and §6e: ICs, discretes and passives per block, excluding decoupling capacitors [C].

| Block | Round 7b | Round 8 | Change |
|---|---|---|---|
| Permits (§4) | 43 | 43 | − U100, − the 47 k / 33.2 k divider, − one AUP2G08; + SN74LVC08A quad, + SN74LVC1G38 /CE NAND, + WDO_rx 1 M, + CONV_EN 100 k |
| Charge permit (§3) | 6 | 7 | + Q_EN3 (F1) |
| Kill chain (§5.3) | 20 | 20 | − UVK TLV3012B, − Q_G; + TLV7034 quad (UVK + both LOT channels), + D_Q |
| LOT (§5.3b) | 17 | 14 | − U_L TLV3012B (now TLV7034 ch B/C), − the Q_G switch leg and R_KI; one 3-resistor string |
| **Total** | **86** | **84** | −2 parts, and two fewer comparator packages |

**Simplifications considered and rejected** (each would lose a stated bound):
- **Drop BST2** and rely on the IC's short detect: the IC VDD can collapse within its tSHORT (560 µs) in a cold bolted short; BST2 acts in ≤ 26 µs.
- **Drop UVK:** U_P (TPS22950) has no UVLO and the IC's tDL is up to 128 ms; UVK is what holds the terminal off below 2.2 V.
- **Drop the LOT idle channel:** the Q-L2 ruling needs 1.5–5 Ω held off when no session runs.
- **Drop U_P:** its ILIM and OFF state are the discharge permit's hardware consumer and the reverse-feed block.
- **Drop U_T:** without it the kill chain hiccups at comparator speed.
- **Put the two permit comparators in one dual:** a single package failure would take both directions; they stay 2 × TLV3012B.
- **Move BST2 onto the TLV7034 too:** BST2 needs the TLV3012B's 4 µs tPD and its REF (which is also UVK's REF); the TLV7034's tPD is typical-only.
- **Remove the dead-time network:** break-before-make would then rest on firmware timing alone.
- **Use an open-drain diode-clamp kill chain instead of Q_K:** the gate off-margin is only ≈ 0.2 V at the lowest V_B.
- **Use an integrated permit / load-switch part:** none was found with an edge-armed latch and a WDO-dominant clear, so U_P stays.

## 1. Load, Must and "full"

### 1.1 Load envelope

From `out.md` §1. The radar is on VBUCK and never on the store.

| Term | W | Basis |
|---|---|---|
| ACT at VBUCK (REST awake without the 2 % TX term + FW-TX1 radio 0.4427 W + radar AWAKE) | 1.0977 | [C] contract rev 9 |
| LED driver input at the **275 cd/m² store cap** (72 mA) | **0.586** | [C] (300 cd/m²: 0.639; 400: 0.852; 40: 0.085) |
| **Store at the converter input, 1.232 W set point, η 0.85, 275 cap** | **0.6560** | [C]; 590 J per 15 min |
| Same at 300 cd/m² | 0.7186 | [C], for reference |
| ACT+H (a full BT1 recharge overlapping; FW-5 failed) | 0.6892 | [C], information only |

A TX burst adds 1.146 W at the store for ≤ 10 ms.

**Store backlight cap (F6).** While the store supplies the session, firmware caps the backlight at **275 cd/m²**. UX already allows a lower ceiling on store power; confirmation is asked in §10.3. On line-only power the UX levels are unchanged.

### 1.2 Must at EOL, η 0.85 and 0.80, with the full BT1 debit (F1, F6)

EOL = C min × 0.7 and ESR max × 2 [S ELX1491]. The path is R3 + FET pair (both on: F1) + U_P RON + fuse max + copper, 344 mΩ at V_RES. Extract of `out.md` §3 at 3.37 V and the 275 cap, before the BT1 debit:

| Room °C | C F | ESR Ω | **min, no rise** | margin | reserve s | +2 K | 400 cd/m² | η 0.80 | breakeven η | ACT+H |
|---|---|---|---|---|---|---|---|---|---|---|
| 25 | 476 | 0.140 | **21.8** ✓ | +409 s | 209 | 21.8 | 14.1 | 20.3 | 0.625 | 20.7 |
| **15** | 428 | 0.222 | **17.9** ✓ | **+175 s** | 188 | 18.7 | 11.3 | 16.6 | 0.742 | 16.9 |
| 5 | 381 | 0.352 | **13.6** (CO on) | +215 s vs 600 | 168 | 14.5 | 8.2 | 12.4 | 0.909 | 12.8 |
| 0 (info) | 357 | 0.443 | 11.2 | | 157 | 12.2 | 6.4 | 10.1 | 1.000 | 10.5 |

**BT1 debit (round 8: the full refill).** BT1 is outside the permits and may refill from the bottom of its READY band to its target during a session:
- 19.5 F × (2.500² − 2.338²)/2 / η_BT1 0.85 = 8.99 J at BT1's charger input;
- / η_SB = **10.6 J of cell energy** at η 0.85 (11.2 J at η 0.80), with no line credit [C].

A second READY loss in one session ends the store discharge (FW-5).

**Must after the debit (`out.md` §3, F6):**

| Store backlight | η | Room °C | min before debit | debit s | **min after** | margin | pass |
|---|---|---|---|---|---|---|---|
| 300 cd/m² (0.639 W) | 0.85 | 15 | 16.1 | 15 | **15.9** | +54 s | ✗ |
| 300 cd/m² | 0.85 | 25 | 19.7 | 15 | 19.5 | +269 s | ✓ |
| 300 cd/m² | 0.80 | 15 | 14.9 | 15 | **14.7** | −21 s | ✗ |
| 300 cd/m² | 0.80 | 25 | 18.4 | 15 | 18.1 | +186 s | ✓ |
| **275 cd/m² (0.586 W)** | **0.85** | **15** | 17.9 | 16 | **17.7** | **+159 s** | ✓ |
| 275 cd/m² | 0.85 | 25 | 21.8 | 16 | 21.5 | +393 s | ✓ |
| **275 cd/m²** | **0.80** | **15** | 16.6 | 16 | **16.3** | **+78 s** | ✓ |
| 275 cd/m² | 0.80 | 25 | 20.3 | 16 | 20.0 | +302 s | ✓ |

**Smallest fix (F6).** 300 cd/m² misses at η 0.80, so the store cap becomes 275 cd/m², the largest 5 cd/m² step that passes at η 0.80 in both rooms. No hardware changes. The other option the lead named, more charge-current headroom, does not help the Must, which is scored from a full cell. If B-E1 measures η < 0.80, the cap is re-derived from the measured η.

**FW-5 (store side only).** DISCH_CMD is not started, and is stopped, while BT1 is NOT_READY. A full BT1 recharge is therefore never drawn from the store; that session runs line-only (dimmed, "Saving power") until READY. ACT+H is the case where FW-5 fails: 16.9 min (+116 s, before the debit), information only.

### 1.3 "Full" = settled float (round 7 F6; STAT polarity, round 8 F7)

Firmware declares "15 min restored" only when all of the following hold:
- **3 consecutive qualified rest readings** at the 60 s cadence (spanning 120 s ≥ 60 s; 116 s of charge between the first and the last) rose in total **≤ 3.0 mV**;
- the slowest estimate is **≥ 3.270 V**; and
- BQ25173 **STAT reads a steady LOW** (VOUT > 98 % VREG) over the 1 s before each rest, sampled with /CE low and never blinking.

STAT is open drain: LOW = VOUT > 98 % VREG; HIGH (pulled up, 330 k) = charging; 1 Hz blink = fault [S SLUSE15]. STAT is necessary but **not credited** in the bound: the BQ25173 has no termination current, so LOW only says the output is near VREG.

The read error on the rise is 2.32 mV one-sided (±1 LSB per channel).

**Qualified** means that over the whole interval since the previous reading:
- /CE was low except during the rest itself;
- PG was low (input good);
- NTC_OK was high (readback bit);
- CHG_P was high;
- there was no MODE = 1 event;
- BT1 READY held; and
- U_P was OFF.

An inhibited charger therefore cannot produce a "settled" run.

**Missed-sample rule:** a missed or unqualified rest is rescheduled ≤ 5 s after the blocking event and **resets the run** (N readings are needed again). Every declaration is scored with one missed rest added (+3 × 60 s for full).

**Why settled implies CV.** A rise of ≤ DV + RES = 5.32 mV over 116 s of charge needs a current ≤ I_settle (19.7 mA at the 15 °C EOL corner). The guaranteed charge current, with a BT1 top-off and RX at 10 %, is ≥ 104 mA ≥ 2 × I_settle. So a settled reading can only happen in the CV taper, where OCV ≥ float min − settle gap (9.4 mV at the corner; settled OCV 3.310 V). The Must is scored from that OCV.

### 1.4 B-E1 (bench gate, release-blocking)

The TPS63802 VIN pin at the Must corner (15 °C, EOL, 275 cap) sees:
- **VIN:** 3.200 V at the start → 2.602 V at the V_RES stop; burst minimum 2.355 V.
- **Input:** 0.656 W constant, 0.205–0.252 A, plus 0.441 A bursts.
- **Output:** 0.558 W at VOUT 3.00 V.

B-E1 must show η ≥ 0.85 at VIN 2.35–3.20 V and POUT 0.558–1.532 W (bursts), and again at the 40 cd/m² reserve load. The Must still holds down to η 0.80. Fig 10-9 is typical only.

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
- **UVK** falls at 2.242–2.365 V (TLV7034 ch A) and releases ≤ 2.392 V. That is 108 mV below the lowest legitimate terminal, so it never acts in normal service.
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

**Charge permit: series enables, not a wired-AND (round 8 adds Q_EN3, F1).** Q_OV (DMN2041L-7) pulls FET2's gate to EB− whenever BLOCK is high, and BLOCK has a 1 MΩ pull-up to V_BR. BLOCK goes low only through **Q_EN1 (gate NTC_OK) in series with (Q_EN2 (gate G_C) ∥ Q_EN3 (gate G_D))**. A permit therefore needs NTC_OK and one grant actively high; high-Z, reset, a missing pull-up or lost 3V3 all read as blocked.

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

## 4. Store permits: charge and discharge (lead addition; #10 scope ruling)

The store owns **CHG_P** and **DISCH_P**. The rev-4 candidate is replaced because:
- the LVC1G123 K constant is not guaranteed at its R/C;
- it triggers on CLR rising with B high;
- it has no Q-bar; and
- 11 → 10 auto-granted the survivor (#10 review 7719038164 F1–F3).

Here every time bound comes from passive tolerances and specified Schmitt or comparator thresholds. Every arm is an **edge-clocked D flip-flop**, which a CLR release cannot set. Full tables are in `out.md` §6e.

### 4.1 Circuit (per direction X; C = charge on GPIO55 CHG_CMD, D = discharge on GPIO54 DISCH_CMD; round 8)

```
 HB_X ─10k/10nF C0G─ AUP2G17 ─1k─ 47nF C0G ─ BAT54S pump ─ V_s (470nF C0G ∥ 470k 1%)
        TLV3012B: IN− = V_s, IN+ = REF × 0.606 (39.2k/60.4k 0.1%), R_h 2.0M ─► NP_X (high = idle) ─ AUP2G14 ─► P_X
 NP_X ─ 100k 1% / 470nF X7R (BAT54 reset) ─ AUP2G17 ─► DD_X  (high = X idle ≥ t_dead)
 AUP1G74: CLK = P_X↑, D = DD_Y, PRE = V_SYS, CLR = PE2 ∧ NP_Y          (SN74LVC08A quad)
 G_X = Q_X ∧ P_X  (stage 1, same LVC08A quad, 10k pull-down)
 PE2 = TPS3831K33 RESET ∧ WDO_rx   (AUP2G08 gate 1; MR tied to V_SYS; WDO_rx 1M pull-down = open reads asserted)
 Stage 2 (consumers gated by PE2 directly, independent of the latches):
   BQ25173 /CE = SN74LVC1G38 NAND(G_C, PE2), open drain, on V_BR, 100k pull-up to V_BR
   U_P TPS22950 ON = G2_D = G_D ∧ PE2   (AUP2G08 gate 2, 10k pull-down)
 Stage 1 consumers: TPS63802 EN = G_D (CONV_EN, 100k pull-down); Q_EN2 gate = G_C; Q_EN3 gate = G_D
 TPS61023 EN = VBR_OK (functional only; never credited as a charge block)
```

**What changed (F2).** In round 7b, WDO drove the TPS3831 MR pin. MR has a 10–30 kΩ internal pull-up [S], which would defeat a pull-down on WDO, so an open WDO line would not clear. MR is now tied to V_SYS, and WDO enters through **PE2**, with a 1 MΩ pull-down in stub B. PE2 does two things:
- it clears both latches (CLR); and
- it gates the stage-2 consumers directly (/CE NAND and U_P ON).

So a WDO assert turns the consumers off without relying on the latches, the pump or stage 1. U100 is replaced by the open-drain LVC1G38 NAND on V_BR. The 47 k / 33.2 k U_P ON divider is replaced by a 10 k pull-down on the stage-2 AUP output (P13 below).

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
| Slowest consumer turn-off | 5.0 ms (Q_EN2/Q_EN3 → BLOCK via 1 MΩ × Q_OV Ciss ≤ 2 nF [E]) |
| **Break-before-make margin** | **20.8 ms** |
| **T_OFF** end to end (grant low + slowest consumer) | **≤ 273 ms** (≤ 500 ms ✓) |

**Consumer levels (at the pin).** Stage-1 (LVC08A) and stage-2 (AUP2G08) outputs are ≥ 2.55 V high whenever PE2 can be high, and ≤ 0.10 V low. With V_SYS off they are ≤ Ioff 0.6 µA × the pull-down.

| Consumer | Turn-off after its driving signal falls | VIL max / VIH min | Granted ≥ VIH | Off, and unpowered ≤ VIL |
|---|---|---|---|---|
| BQ25173 /CE (LVC1G38 NAND on V_BR) | ≤ 1.0 ms (NAND ≤ 4.5 ns [S]; rise 3.5 µs [C]; charger stop 1 ms [E/U]) | 0.80 / 2.00 V | /CE driven low | /CE pulled to V_BR whenever either input < 0.8 V ✓ |
| Q_EN2 / Q_EN3 → BLOCK | ≤ 5.0 ms [E] | 0.50 / 2.50 V | ✓ | ✓ |
| U_P ON (G2_D) | ≤ 1.0 ms [S typ / E] | 0.35 / 1.00 V | ✓ | ✓ |
| TPS63802 EN (G_D) | ≤ 1.0 ms [E/U] | 0.97 / 1.13 V | ✓ | ✓ |

### 4.3 Required properties

These are `out.md` §6e P1–P15. Lead round-8 ruling: fail-off **≤ 500 ms at the consumer**; WDO-dominant inhibit, fresh re-arm and break-before-make at the consumer must be proven.

| # | Event | Bound at the consumer |
|---|---|---|
| P1 | HB stuck high/low, released (reset, ROM, download) or missing | ≤ 273 ms ✓ |
| P2 | Stale command (control task alive, inputs older than T_stale) | ≤ T_stale **0.2 s** + 273 ms = **473 ms** ✓; WDO backstop ≤ 1.84 s after the last kick |
| P3 | MCU hang | ≤ 273 ms ✓ |
| P4 | Fast toggling (pad JTAG TDO, a stray peripheral) > 7.2 kHz | never grants |
| P5 | Slow autonomous toggling by a firmware defect | **residual**: FW-HB1/FW-HB5 and WDI tied to fresh inputs; the cell's hardware protection still applies |
| P6 | Power-up | PE2 low until RESET (≥ 120 ms after VIT+) **and** WDO_rx are high; no grant before PE2 **and** a fresh request (≥ t_on) |
| P7 | Power-down / brownout (V_SYS < 2.974 V) | ≤ 20 µs + 5 ms |
| P8 | **WDO assert (dominant)** | PE2 low (≤ 5 ns) → /CE high and U_P off directly; CLR clears both latches → G_C, G_D low → Q_EN2/Q_EN3 and TPS63802 off. **≤ 1 µs + 5 ms** ✓, independent of the latches, the pump and stage 1 |
| P8r | WDO release | a CLR release never clocks the flip-flop, and P_X is already high, so there is no edge: **no re-grant** until firmware stops HB ≥ 268 ms and restarts (FW-HB4) |
| P9 | Brief brownout that the MCU survives | latch cleared; **no re-grant** without FW-HB4 |
| P10 | Both requested (any order, skew or simultaneous) | both off |
| P11 | 11 → 10 | no grant until the survivor stops and restarts with the other idle ≥ t_dead |
| P12 | **Break-before-make** X → Y | gap ≥ 25.8 ms − logic − slowest consumer 5.0 ms = **20.8 ms** ✓ |
| P13 | V_SYS < 0.8 V | /CE: the V_BR NAND sees both inputs < VIL 0.8 V → high ✓. TPS63802 EN ≤ V_SYS < 0.97 V → true shutdown ✓. U_P ON may exceed 0.35 V, but its input is then fed only by an off converter, and the BLOCK pair needs a grant. Charge **and** discharge off ✓ |
| P14 | V_SYS off, V_BR up | off: Ioff × 10 k ≤ 6 mV (grants), × 100 k ≤ 60 mV (CONV_EN); /CE and BLOCK pulled up to V_BR |
| P15 | One stuck output | G_D stuck high → U_P gated by PE2 (WDO) and FW-HB5; G2_D stuck high → converter EN = G_D low, no input; G_C stuck high → /CE via PE2; NAND stuck low → BLOCK still needs a grant, so FET2 stays off unless a discharge is granted (then IC VCU); PE2 stuck high → latches still follow P_X (P1). Two stuck outputs are a double fault |

### 4.4 Firmware rules (to firmware via #10)

- **FW-HB0 (new):** start HB only after reading PE2 high (74HC165 bit) or after ≥ 268 ms with no HB edges since boot, so a WDO release always sees a fresh request.
- **FW-HB1:** HB is toggled only by direct GPIO writes in the control loop, half-period 8–10 ms (gap tolerance 55 ms). No peripheral may own GPIO54/55 (build-time pin-map check).
- **FW-HB2:** the same loop iteration toggles HB and kicks WDI, and only when every store input is fresh (≤ **0.2 s**, round 8). Otherwise HB stops low and kicks are withheld.
- **FW-HB3:** hand-over is stop, wait ≥ 353 ms, start the other.
- **FW-HB4:** re-arm after any reset, brownout, WDO, or P_X without G_X is stop ≥ 268 ms, then restart.
- **FW-HB5:** self-test at each start and every 60 s: G_X high ≤ 200 ms, low ≤ 268 ms on stop. A failure latches a store fault and withholds kicks.
- **FW-HB6:** burn DIS_PAD_JTAG in production. Run the #10 BR-P8 freeze test: pad JTAG active at 1 kHz–20 MHz TCK, MCU halted and in each boot/download state; both grants must stay low and every consumer off. **No "benign discharge" argument is used.**
- **Rests go through the permit.** /CE = NAND(G_C, PE2), so a rest is:
  1. stop CHG_CMD;
  2. wait for RB_CHG_P low (≤ 268 ms);
  3. 2 s off;
  4. read;
  5. restart.

  Charge resumes ≤ 250 ms later. The model counts that 250 ms as off time on every rest and at the handoff (`out.md` §5b). Stopping for ≥ 268 ms also satisfies FW-HB4, so each restart is a fresh re-arm.

### 4.5 Stub B boundary ports (round 8)

| Port | Dir (stub B) | Domain | Meaning | Default / fail |
|---|---|---|---|---|
| CHG_CMD | in | 3V3 | GPIO55, dynamic charge request | 100 k pad pull-down; static = no request |
| DISCH_CMD | in | 3V3 | GPIO54 (MTDO), dynamic discharge request | 100 k pad pull-down |
| WDO_N | in | 3V3 OD | TPS3430 WDO. Pull-up on the #10 side **≤ 100 kΩ** (asked; must be ≤ ≈ 428 kΩ for VIH 2.0 V at V_SYS 2.857 V against the 1 MΩ pull-down) | **1 MΩ pull-down in stub B**: open or unpowered = asserted = clear |
| V_SYS, GND | power | 3V3 | permit logic supply, monitored by the TPS3831K33 | < 2.974 V = clear |
| V_BR | power | V_BR | supply of the /CE NAND and its pull-up | — |
| NTC_OK | in | 3V3 | hardware window (Q_EN1) | low = no charge |
| CE_N | out | V_BR OD | BQ25173 /CE = NAND(G_C, PE2), 100 k to V_BR | high (charge off) unless granted |
| BLOCK gates | out | cell | Q_EN2 = G_C ∥ Q_EN3 = G_D, in series with Q_EN1 = NTC_OK | FET2 blocked unless a grant |
| CONV_EN | out | 3V3 | TPS63802 EN = G_D, 100 k pull-down | low = true shutdown |
| DISCH_P (G2_D) | out | 3V3 | U_P ON, 10 k pull-down | low |
| PE2, RB_CHG_P, RB_DISCH_P | out | 3V3 | readbacks to 74HC165 (FW-HB0, FW-HB5) | — |
| RB_P_C, RB_P_D (optional) | out | 3V3 | request readback | — |

Removed against round 7b: U100, the 47 k / 33.2 k divider, MR = WDO, and TPS61023 EN on CHG_P. Removed against rev 4: U153/U154 (LVC1G123), U151 (2G08 interlock) and the FW_CHG_OK GPIO. No spare native GPIO is consumed.

**Acceptance matrix** (bench; #10 test plan). Scope HB, P_X, PE2, both grants and every consumer pin. Cases:
- HB stuck high, stuck low and released;
- HB periods 14/16/20/24/32 ms;
- 1 and 2 edges;
- bursts at 1 kHz, 7 kHz, 100 kHz and 10 MHz;
- C and D started together and 10 µs, 1 ms, 30 ms and 300 ms apart, in both orders;
- 11 → 10 in both orders;
- hand-over at FW-HB3 − 50 ms and + 0;
- **WDO asserted during a charge and during a discharge with HB still running** (consumer off ≤ 1 µs + its bound);
- **WDO_N open**;
- WDO release with HB running (no re-grant);
- V_SYS ramps at 1 V/s and 1 V/ms;
- dips to 2.80 V for 100 µs and 10 ms;
- **V_SYS forced to 0, 0.5 and 0.8 V with V_BR up** (/CE high, CONV_EN < 0.97 V);
- pad JTAG (FW-HB6).

Pass: every P1–P15 bound and the break-before-make margin, measured at the consumer pins.

### 4.6 #10 rev 7 alignment; BT1 outside the permits (round-7 text corrected)

| #10 item | Store answer |
|---|---|
| T_OFF (BR-P7, BR-P9) | ≤ 273 ms (≤ 500 ms at the consumer; lead will align BR-P1) |
| BR-P7: I²C stall > 5 s → withdraw | Acceptable. During the stall the cell stays inside hardware limits that need no bus (IC, BST2, UVK, LOT, NTC window, U_P ILIM, fuse). Bound: 5.42 s; the store's own rule (FW-HB2) gives 0.47 s |
| BR-P9: unknown ID → withdraw | ≤ 50 ms + 273 ms = 323 ms |
| BR-P8: freeze test | FW-HB6 |
| BR-P6: per-rail safe state | V_SYS < 0.8 V → P13. 0.8 V…VIT− → PE2 low. MCU in reset/ROM/download → P1. V_SYS off, V_BR up → P14. V_BR off → no charge source |
| TPS61023 EN | = VBR_OK; **not credited** as a charge block. The counted blocks are /CE (LVC1G38 NAND) and FET2 (Q_EN1/Q_EN2) |

**BT1.** Its charger (U2 TPS61094, fed from VBUCK ahead of U90) may charge with an invalid ID or with the bus lost, and **CHG_INH defaults to charge-allowed**.
- **Withdrawn:** B-I1, the CHG_INH reset pull-up, the FW_CHG_INH leg, and "BT1 top-off waits for store V5".
- **Kept (store side):** BT1-first. The store's CHG_CMD is not started until BT1 READY + 2 s, and a READY loss stops it at once.

**DISCH OR: not needed for the line budget, so it is dropped (corrected text).** The round-7 text cited a "3.0 VA cap" and "+0.274 W"; both were wrong references.
- The binding limit is **≤ 3.25 VA sliding 200 ms from 1 s** (≤ 16 VA in the first second).
- The #8 recheck with BT1 charging from reset (`bt1_reset_recheck.out.md`, a025135) gives boot state **E2 = 3.022 VA ≤ 3.25 VA** (margin 0.228 VA) [C].
- A store discharge adds no line draw, because the store is behind U90 and only feeds V_BR. BT1 charging during a session therefore cannot raise line VA; it shifts branch power to the store, which is the full BT1 debit in §1.2.
- The low-line CHG_INH (buffer §9c) is a #10 firmware function and is unaffected.

**First second (corrected): no delta.** `buffer.py`'s first-second load already uses REST_MAX, which includes HOLDCHG 0.176 W. BT1 charging from reset was therefore already counted, and rev 9's 16.94 VA stands for the store side; the store charger and U_P stay off until a fresh re-arm. Round 7's Q-H1 delta is withdrawn.

**Low-line start-up (17.5 VAC, `lowline_dyn`):** with BT1 charging, the bus settles at **17.71 V** (was 18.36 V), per `bt1_reset_recheck.out.md`. The #8 owner has questions 1–2 from that recheck.

## 5. Protection architecture and fault behaviour (F2–F5)

### 5.1 Block diagram (round 8)

```
 V_BR ─[TPS61023, EN = VBR_OK (not credited)]─ V_PRE 3.678–3.921 V ─[BQ25173, ISET 1.74 k → 154/172/192 mA;
        /CE = LVC1G38 NAND(G_C, PE2) on V_BR]─┐ OUT
  cell+ ─F1 Schurter UMT 250 T 1.6 A─── PACK+ ─── U_P TPS22950CDDCR (ON = G2_D = G_D ∧ PE2; RILIM 825 Ω,
    │ (≤ 5 mm, on the + pad)             │         ILIM 1.09–1.81 A; FLT → 74HC165) ─── TPS63802 VIN (EN = G_D) ─── V_BR
    │                                    └─ 1 M / 1 M → PACK+_S (spare ADC channel [U, #10]; diagnostic)
    ├─ CELL+_S Kelvin (pre-fuse; ADC −0.25…+4.50 V)
    ├─ R_BS 1 k ─ C_B 22 µF = V_B (kill-chain supply, τ 22 ms)
 HSH1840-3R8857-R      NTC B57861S0103F040 on the can → TLV7042 window B → NTC_OK
    │
  cell− ─┬─ CELL−_S Kelvin (ADC CH11, −4.50…+0.25 V; fail-safe input)
   S-82A1ABT-I6T1U (VDD R1/C1 from cell+; VSS/VINI Kelvin at R3; VM via R2 from EB−)
   R3 33 mΩ (WSL2512R0330FEA)            ← cell−/R3 island (C-3)
   FET1 (DO via R_DO 2.2 k; Q_K override) ── CSD83325L ── FET2 (CO via R_G 100 k; Q_OV override) ── EB− = GND
   Kill chain (cell domain, on V_B), level path:
     BST2  = TLV3012B on R3 (trip ≥ 72.7 mV)              ─ D ─┐
     UVK   = TLV7034 ch A on the terminal (falls 2.242–2.365 V) ─ D ─┤
     LOT-S = TLV7034 ch B: LPV821 ×101 on R3 (τ_D) vs session tap ─ D ─┼─ node T (100 k to VSS) ─► Q_K ─► FET1 off
     LOT-I = TLV7034 ch C vs idle tap → AUP1G08 (∧ IDLE_SEL) ─ D ─┤
     U_T SN74LVC1G123 (B = node T; tw 2.64–6.85 s) ─ Q ─ D_Q ─┘   (holds node T for tw, then retry)
   Charge permit: Q_OV holds FET2 off unless Q_EN1 (NTC_OK) and (Q_EN2 (G_C) ∥ Q_EN3 (G_D)) conduct
```

The gate pull-downs mean a dead IC leaves both FETs off. Q_K can only turn FET1 off.

### 5.2 Sensing, observability, U_P VIN floor, PACK+ (F2, F5)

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

**U_P minimum VIN (F5).** U_P (TPS22950) has no UVLO, and its VIN min is 1.8 V [S]. The floor is the UVK fall min 2.242 V − I × (fuse max + R3 max + FET pair + 0.020 Ω copper out and back = 284 mΩ) [C]:

| Current | VIN floor | vs 1.8 V | Duration |
|---|---|---|---|
| ILIM max 1.81 A | 1.726 V | ✗ (not credited) | ≤ tDIOV1 max 128 ms: ILIM max is above the VDIOV1 max current, so the IC opens |
| VDIOV1 max current 1.32 A | 1.867 V | ✓ | sustained (the highest current the IC lets persist) |
| Normal max 0.87 A | 1.994 V | ✓ | sustained |

Below 1.8 V, U_P's behaviour is not credited; BST2, the IC OC and UVK act on current or terminal independently of U_P.

**Transient floor.** The lowest legitimate burst minimum is V_WORK 2.500 V (firmware ends the session there), against the UVK release max of 2.392 V: 108 mV. E-8 (bench) confirms that U_P stays on and recovers for terminal dips to the UVK fall min, for ≤ the UVK response.

**Excursion with firmware failed** (`out.md` §6b): at 5 °C and 0 °C EOL, and at OC max or ILIM max, UVK trips in 56–230 µs and FET1 opens for ≥ 2.64 s; the cell returns to its OCV. Residual E-8 (conservative): the terminal may sit below 2.2 V during the UVK response only.

**PACK+ observation (F5).** PACK+ → 1 MΩ / 1 MΩ → a spare ADS7953 channel [U: channel, #10]. Firmware compares PACK+ with CELL+_S − I·R_path to see a fuse or FET drop. This is a diagnostic and is not credited. A second spare channel for I_PACK is also asked [U, #10].

### 5.3 Coverage and prompt interruption (F3 of round 7; masking, round 8 F4)

**Level kill chain (round 8).** Every comparator output (BST2, UVK, LOT-S, LOT-I via U_G) → its own RB751S40 → **node T** (100 kΩ to VSS) → **Q_K gate directly**. Node T also drives U_T's B input; U_T's Q → D_Q (RB751S40) → node T. After the comparator releases, node T therefore stays high for tw (hold-off), and then FET1 retries.
- Timing: diode ≤ 50 ns + Q_K gate (Ciss 0.6 nF × 1.8 V at the 2 mA IOH bound [E], 540 ns) + FET1 gate ≤ 1 µs [E] = **1.59 µs**, with no U_T delay in the path.
- Comparator tPD: TLV3012B 4 µs [S] at ≥ 100 mV overdrive, else 20 µs [E; TI-5]; TLV7034 typical-only, so a 20 µs bound [E].
- Q_K gate high ≥ V_B − 0.1 V (VOH) − 0.37 V (RB751 at 2 mA) ≥ 1.79 V at V_B 2.26 V, against VGS(th) max 1.2 V ✓.
- U_T tw = **2.64–6.85 s** (499 kΩ 1 %, 10 µF X7R 0805 16 V) [C/E; B-S3: K at 10 µF is not tabulated].
- While Q_K holds FET1's gate low, DO sources ≤ 0.81 mA; Q_K V_DS ≤ 81 µV ≪ FET1 VGS(th) min 0.7 V, so FET1 is fully off. V_B stays ≥ 2.06 V during tw.

**Masking (F4).**
- A comparator output stuck **high** holds node T and Q_K on: FET1 stays off (safe, visible as DO-off with the IC normal).
- A stuck-**low** output is blocked by its diode and cannot hold node T low against another source.
- U_T dead (Q stuck low) → the level path still kills, with no hold-off: a hiccup at comparator speed, with the IC and fuse remaining.
- Common causes: the BST2 TLV3012B also provides UVK's REF, so a BST2 failure loses UVK (LOT and the IC remain). The TLV7034 carries UVK and both LOT channels, so a package failure loses them (BST2 and the IC remain).

In round 7b node T only clocked U_T on edges, so a stuck-high LOT output blinded later BST2/UVK edges. That path is gone.

**Sweep.** A pack-region fault R_f (0–5 Ω) from PACK+ to GND, at each cell state (new ESR min/max; EOL 25/15/5/0 °C) and V0 (float max, V_END, VDL max), with least-favourable R3, FETs, fuse and trip values. The outcomes are:
- **B:** BST2 trips;
- **U:** UVK trips;
- **S:** IC VSHORT, with VDD held, ≤ 560 µs;
- **O:** IC VDIOV1, ≤ 128 ms;
- **L / Li:** LOT trips in both modes / idle mode only;
- **R:** residual.

The table is `out.md` §6c. Every bolted and low-resistance point is B or U; the longest B or U response anywhere is **433 µs**. **No residual on the 0–5 Ω grid, in either mode**; the 1.5–5 Ω points are L.

**Nuisance immunity:**

| Check | Margin |
|---|---|
| BST2 vs U_P limit (ILIM max × R3 max, 60.6 mV) | 12.1 mV |
| BST2 vs U_P turn-on inrush (40.0 mV) | 32.6 mV |
| BST2 vs a limit overshoot faster than tLIM | **[U]** → B-S2/EL-2 |
| UVK vs the lowest legitimate terminal (2.500 V) | 108 mV (release ≤ 2.392 V) |

**BST2 is not a second independent disconnect.** Q_K open loses BST2, UVK and LOT together, and a FET1 short or an R3/VINI sense open defeats them too. The remaining protection in each case is the IC's DO path (where VDD holds), U_P downstream, and the fuse. The FMEA is in `out.md` §6c.

**Proof obligations:**
- **EL-2:** SPICE of BST2/UVK/LOT → node T → Q_K → FET1, and U_T hold, at 1.8 and 3.4 V, low overdrive.
- **TI-5:** tPD at 20–100 mV overdrive.
- **TI-2:** CSD83325L ISM pulse width.
- **B-S1:** bolted and soft pack-region shorts at EOL-equivalent ESR, cold.
- **B-S2:** U_P turn-on into max C and TX bursts, with no trip.
- **X-ESR:** incoming ESR ≥ 0.5 × DC max.

**Fallback** if TI-5 or EL-2 fails: a TLV4041-class comparator (integrated reference, faster) in the BST2 position.

### 5.3b LOT: low-trip channel on R3 (round 8: rebuilt for F3, on the shared TLV7034)

The lead did not accept round 7's 1.5–5 Ω residual (3.43 W at a fault site in a wall device is a fire risk). LOT feeds the same kill chain (node T → Q_K → FET1). The numbers are in `out.md` §6c-L.

**Why the threshold uses resistance, not current.**
- The worst legitimate filtered session current is **0.368 A** [C]. It covers η 0.80, the 275 cd/m² store cap with ACT, a BT1 top-off drawn from the store, and TX bursts at the FW-TX1 cap through τ_D.
- With a 15 % margin, a current-only threshold would sit at ≥ 0.423 A. A 5 Ω fault at VDL max (EOL, 0 °C) draws only 0.430 A, so no current threshold can reach the top of the band with margin.
- The session load is constant power; a fault is a plain resistor. So LOT compares the filtered current against k × the cell voltage, which is a **resistance threshold** at any charge level.
- Charging current through R3 has the opposite sign and cannot trip LOT, so LOT is discharge-only by construction.

**Round 8 changes (F3):**
1. The 7b idle leg (Q_G switching R_KI across R_KB) is gone: Q_G's leakage × 1.6 MΩ and its RDS(on) entered k untoleranced. Now one fixed 0.1 % string with two taps feeds two comparator channels, and nothing switches inside the divider.
2. Both channels and UVK share one TLV7034 quad.
3. The idle channel is gated **after** the comparator, by an AND (AUP1G08) whose second input is IDLE_SEL. IDLE_SEL is an RC node that a grant discharges at once and that re-arms only after the session current has decayed.
4. Every threshold uses the full tolerance stack: 0.1 % + 25 ppm/K × 25 K per resistor, TLV7034 VIO 8 mV and full hysteresis, IB, LPV821 VOS × G, and gain tolerance. The detection side adds a 5 % overdrive.

**Circuit (cell domain, VSS = cell−, supply V_B):**

| Ref | Part | Function | Key values |
|---|---|---|---|
| R_D, C_D | 100 kΩ 1 % / 1.0 µF X7R 0603 | delay on VINI | τ_D 74–126 ms [C/E] |
| U_A | TI LPV821DBVR (SNOSD36A) | zero-drift gain, G = 1 + 1.00 MΩ / 10.0 kΩ (0.1 %) = 101 (±0.32 %) | VOS ≤ 10 µV, IQ ≤ 0.79 µA (25 °C), VS 1.7–3.6 V (abs 4.0 V) [S] |
| R_T / R_M / R_B, C_K | 1.270 MΩ / 1.620 MΩ / 100 kΩ, 0.1 % 25 ppm/K; 100 nF C0G at the session tap | session tap (R_M + R_B) and idle tap (R_B) of cell+ Kelvin | k_s 0.5745–0.5760; k_i 0.03334–0.03355; τ_V 68–78 ms |
| U_C ch B / ch C | TI TLV7034 (SLVSE13J), ch A = UVK, ch D spare (inputs tied) | comparators, IN+ = U_A out, IN− = taps | VIO ≤ 8 mV, hysteresis 3–25 mV (bound [E]), ICC ≤ 0.75 µA/ch, push-pull [S] |
| U_G | SN74AUP1G08 (VCC = V_B) | idle output ∧ IDLE_SEL | ICC ≤ 0.9 µA [S] |
| Q_INV, R_S, R_G2, C_G | DMN2041L-7 (gate = DISCH_P) / 22 Ω / 220 kΩ / 22 µF X7R 0805 | IDLE_SEL: low ≤ 0.89 ms after a grant; re-arms 0.51–10.9 s after DISCH_P falls | static high margin ≥ 270 mV over VIH at the lowest V_B [C/E] |
| D_OR3, D_OR4 | RB751S40 | LOT-S and U_G outputs into node T | — |

**Fail-safe direction:**
- DISCH_P low, missing, or V_SYS off → Q_INV off → IDLE_SEL high → **idle channel armed** (the most sensitive).
- Q_INV open → idle armed in sessions too → LOT trips on the first session (store lost, safe, visible).
- Q_INV short or IDLE_SEL stuck low → session channel only (latent; the B-L1 idle case at production).
- U_A or the TLV7034 dead → LOT (and UVK, same package) lost; BST2 and the IC remain (latent; B-L1, B-S1).
- U_A is inside 1.7–3.6 V from UVK to the float max (3.411 V). It sees > 3.6 V only in the overcharge-fault rows (≤ 3.784 V, below the 4.0 V abs max), where LOT is not credited.

**Thresholds** (fault current that trips the channel; earliest = false-trip side, latest = detection side) [C]:

| Terminal | Session earliest–latest | Session R_th (latest) | Idle earliest–latest | Idle R_th | Worst normal filtered I |
|---|---|---|---|---|---|
| 2.242 V | 0.378–0.420 A | 5.33 Ω | 19.4–31.0 mA | 72 Ω | below the normal domain |
| 2.500 V | 0.421–0.468 A | 5.34 Ω | 21.9–33.7 mA | 74 Ω | below the normal domain |
| 2.800 V | 0.472–0.523 A | 5.35 Ω | 24.9–37.0 mA | 76 Ω | 0.333 A |
| 3.100 V | 0.523–0.579 A | 5.36 Ω | 27.8–40.2 mA | 77 Ω | 0.299 A |
| 3.411 V | 0.576–0.636 A | 5.36 Ω | 30.9–43.5 mA | 78 Ω | 0.270 A |

**False-trip analysis [C]:**

| Case | Margin |
|---|---|
| Session, steady load + TX bursts (FW-TX1 through τ_D min) and the IN− dip through τ_V min; 0/5/15/25 °C, new and EOL, η 0.80, burst-min ≥ 2.50 V. Worst: 2.543 V, 25 °C, 0.368 A against 0.428 A | **×1.164** (≥ ×1.15) |
| Session start, idle channel (armed until IDLE_SEL < VIL, ≤ 0.89 ms after the grant; filtered current then ≤ 6.8 mA including the U_P/TPS63802 input charge) | ×3.29 |
| Session start, session channel (rising load + inrush through τ_D min, worst over 0–400 ms) | ×1.17 |
| Session end: the filtered current decays in ≤ 0.36 s; IDLE_SEL re-arms ≥ 0.51 s | ×1.4 in time |
| Charge → discharge switch (U_A leaves its low rail; no overshoot credit taken) | proof obligation EL-6 [U] |
| Idle: board standing draw + U_P ISD at 85 °C, 56 µA, against 19.4 mA | ×344 |
| Charging, any mode | never trips (VINI ≤ 0) |
| Below V_END (firmware failed to stop) | a trip is a wanted second UV stop |
| Firmware defects (continuous TX, backlight above the 275 cap) | may trip → store off, line only (safe direction) |

**Coverage and hold-off:**
- **Edges** (the largest R_f LOT still trips on, least-favourable values, every cell state and V0): **session ≥ 5.07 Ω**, **idle ≥ 73 Ω**.
- **Response:** onset → FET1 off ≤ **358 ms** over every former-residual grid point (the slower mode); idle mode alone ≤ **11 ms**.
- **Hold-off:** FET1 is then held off for tw ≥ 2.64 s and retried. A persistent fault conducts ≤ 358 ms per ≥ 2.64 s, a duty of ≤ 12 %. The worst grid point's fault-site average is ≤ **0.240 W** in a session and ≤ **0.0087 W** idle (peak 3.43 W at 1.5 Ω, for ≤ 11–358 ms per retry), against round 7's 3.43 W continuous.
- **Observability:** firmware sees every trip (≥ 263 samples at 100 Hz) and NVS-latches on the pack-region signature. The hardware hiccup continues regardless, bounded as above, until the IC powers down at VDL.

**Remaining bands (stated):**

| Band | When | Bound | Ends |
|---|---|---|---|
| R_f > 73 Ω | any | fault site ≤ 0.149 W | cell discharge to VDL; firmware latch (CELL−_S) |
| 5.07 Ω < R_f ≤ 73 Ω | **only while DISCH_P is granted** | ≤ 2.17 W at the session edge, falling as 1/R_f; energy ≤ one session's store energy (2.7 kJ, float → V_END) | DISCH_P falls (firmware V_END or session end; permit fail-off ≤ 500 ms on a stale heartbeat) → idle threshold ≤ 11 s later → trip ≤ 358 ms |
| A fault masked by the store charger feeding PACK+ | any | the cell supplies less than the trip current; the charger supplies ≤ 192 mA | the charge permit; the charger-feed row (V19) |

**FW-LOT (firmware, not credited):** in a session, if the measured cell current exceeds 1.3 × the expected P/V for > 1 s, end the session so the idle threshold applies, then NVS-latch and report.

**Standing drain and install-by:**
- LOT adds ≤ **5.06 µA** on the cell in idle (typ 1.89): U_A 1.18 [E: 25 °C max × 1.5], string 1.28, AUP1G08 0.9, IDLE_SEL leakage 1.67 [S/E]. The two TLV7034 channels are counted with the protection leakage.
- In a session, R_G2 adds ≤ 15.5 µA and the gain network ≤ 3.4 µA.
- V8 is **47.4 µA** max (typ 14.4); install-by is calculated at 22.4 days and stated as **21 days** (§7.6).

**FMEA additions** (`out.md` §6c):

| Failure | Effect | Detection |
|---|---|---|
| U_A or a LOT channel no trip | the 1.5–73 Ω band returns to round 7 | latent; B-L1 at production |
| Any LOT output stuck high | node T high → FET1 held off continuously; **no masking** | firmware: DO-off with the IC normal |
| Any LOT output stuck low | isolated by its diode; BST2/UVK unaffected | latent; B-L1 |
| TLV7034 package dead | UVK and both LOT channels lost | latent; B-S1/B-L1; BST2, IC, fuse remain |
| Q_INV open | idle armed in sessions → trips on the first session | store never discharges (safe) |
| Q_INV short / C_G short | session channel only | latent; B-L1 idle case |
| C_D open | TX bursts trip LOT in sessions | session trips (safe) |
| D_Q open | no hold-off: hiccup at comparator speed | CELL−_S trip rate |

**Proof obligations:**
- **EL-6:** SPICE (TI LPV821 and TLV7034 models) of the start and end transients, the charge → discharge switch and the TX bursts at 2.5 and 3.41 V.
- **B-L1:** resistive faults of 1.5–100 Ω on PACK+ in both modes, at EOL-equivalent ESR and cold; record the trip time.
- **B-L2:** a **275 cd/m²** (store cap) session with TX forced at the FW-TX1 cap and a BT1 top-off at 2.5 V, with no trip over 30 min.
- **B-S3:** U_T tw with the 10 µF timing capacitor.

**Stock (findchips, 2026-12-14; sourced; authorised status unverified):** LPV821DBVR: Mouser 4 pcs ($1.57–3.20), TME 1,182 ($1.22–1.93), Chipstock 14,620. Digi-Key and TI direct were not checked [U]. Mouser stock is thin: **H-LOT-SRC** (pre-freeze, F9). TLV7034, AUP1G08 and the 0.1 % resistors were not scraped [U] (EL-4).

### 5.4 Retry stress (F4 of round 7)

Persistent pack-region short, with hardware retrying every tw min (`out.md` §6c):

| Item | Value | Limit |
|---|---|---|
| Peak current (ESR min 0.5 × DC max [E]) | 31.9 A | FET ISM 52 A [S] (pulse width TI-2) |
| Interrupt bound without an ESR assumption | 116 A | fuse breaking 200 A [S] |
| Longest covered response (B or U) | 433 µs | tw min 2636 ms |
| Duty | ≤ 1.6e-4 | — |
| Fuse I²t per pulse | 0.0049 A²s | 22 % of 5.89 A²s melting = 1.30 A²s (repetitive derating [E]) |
| Fuse RMS | 0.043 A | In 1.6 A |
| FET pair average | ≤ 0.06 mW | — |
| Cell drain in hiccup | 1.52 mA (pulses 0.40 + DO contention 0.81 + U_T 0.28 + standing 0.036) | — |
| End state | ≈ 133 h to VDL → IC power-down; no further edges without a load path | — |

**Second source, the charger into a PACK+ short:**
- With firmware alive: ≤ 192 mA until CHG_CMD stops on the CELL+_S/PACK+ signature (≤ 210 ms + 273 ms).
- With firmware hung: a hung MCU stops HB, so /CE goes high in ≤ 273 ms (P3). This is **closed by the permit**.
- The remaining case is a firmware defect that keeps the charge HB running (P5): ≤ 192 mA continuous, ≤ 0.75 W at the fault site, line draw = V3. **Residual → rev 10 (V19).**
- BQ25173 pass shorted: ≤ I_OS max 0.459 A until U90 OS / firmware (rev-9 bound).

**Single-point failures:**
- Q_K shorted, U_T stuck high or R_DO open → FET1 off (safe; firmware sees DO-off with the IC normal).
- Q_K open → latent; the IC and the fuse remain; B-S1 at production.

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

**READY lost** (MODE = 1 or HU13 expiry) → CHG_CMD stopped at once and BT1 has priority; the (c) clock pauses. Re-entry takes ≤ 52 s per event. At the 60 s cadence, one READY loss leaves (c) at **+66 s** (≥ 60 s), so round 7's "a READY loss restarts (c)" rule is no longer needed; it is kept as an option for firmware, not as a requirement.

**BT1 tail.** BT1 keeps charging after READY (≤ 79 s to its target), and the store charge sees HOLDCHG during it; the model includes it.

**Rev-10 overlap assumption:** the store and BT1 below READY never charge at once. A READY-band refill can overlap a session; that is the §1.2 debit.

**Reset:** the store charger is off until a fresh CHG_CMD re-arm, and BT1 charges by default.

### 7.3 Targets and margins (F6 of round 7)

`out.md` §5c covers 15 and 25 °C rooms, cell = room and room + 2 K, EOL and new-max, window B, the FW-4 split, and BT1 full or empty ((c) counted from READY). Scoring adds one missed rest.

| Cadence | (a) worst margin | (b) | (c) | Pass ≥ 60 s |
|---|---|---|---|---|
| **60 s** (round 8) | **+238 s** (scored 8.0 min) | **+538 s** (51.0 min) | **+118 s** (43.0 min) | ✓ |
| 60 s, one READY loss during (c) | — | — | +66 s | ✓ |

The adaptive 15 s cadence of round 7 is **withdrawn**: with the round-8 model (275 cap, FET-on discharge path, full BT1 debit), the 60 s cadence passes on its own. The worst session-end OCV is 2.844 V (15 °C, EOL).

The 250 ms per-rest permit re-grant is modelled (§4.4).

**Double-empty start:** BT1 READY ≤ 19.87 min, then (c) ≤ 43.0 min, so store V5 is reached ≤ **62.9 min** from the start (info). HVAC control is ready at BT1 READY. Until store V5, a wake runs line-only (dimmed, "Saving power").

### 7.4 Guaranteed charge current (dark, 1.232 W; `out.md` §5)

| State | I_CHG min |
|---|---|
| DK, contract | 154 mA |
| DK with BT1 top-off | 120 mA |
| RX 20 % with BT1 top-off | 96 mA |

### 7.5 Option B at 5 °C (L-C exception) and the no-charge floor

- **Window B** (E-3 taken conservatively as can ≥ 0 °C, + 1 K offset + 2 K lag): the nominal cold edge is 4.3 °C.
  - Charge is **guaranteed blocked below 3.01 °C** (lowest falling edge over all tolerances).
  - Charge is **guaranteed allowed above 5.57 °C** (highest rising edge).
  - Between those two, it depends on the unit and the direction.
- In a steady 5 °C room, charging needs ≥ 0.57 K of powered rise (an estimate until TH2).
- With no rise, the Should is met on carried-over charge: **13.6 min** with CO on (in window, FET pair on).
- With CO held off (a steady 5 °C cell below its edge), discharge runs through FET2's body diode: **7.8 min**. This is the **L-C exception**, a Should-tier miss accepted pending TH2; it is not a pass. Q_EN3 does not change it: the NTC override holds FET2 off out of window by design.
- At 0 °C the figures are 11.2 / 5.9 min (info).
- **Q-L1 (ruled, round 7):** the floor stays at 3.01 °C guaranteed-off and 5.57 °C guaranteed-on.

### 7.6 Unpowered storage: install-by is conditional (F7 of round 7; F8 of round 8)

**Conditions (all must hold):**
- stored at 0–25 °C;
- shipped at 2.95 ± 0.05 V;
- a new cell (C ≥ 680 F × 0.75 at 0 °C = 510 F);
- cell leakage ≤ 70 µA (the 72 h value used as a bound [S]);
- board ≤ **47.4 µA** max (V8; includes BST2, the TLV7034, U_T, Q_K and the LOT front end, 35.5 µA). U_T's ICC (20 µA max) dominates; the typical board draw is 14.4 µA.

| Start | Case | I µA | days → VDL max | days → 2.2 V |
|---|---|---|---|---|
| 2.90 V | max | 117.4 | **22.4** | 35.2 |
| 2.90 V | board typical | 84.4 | 31.1 | 48.9 |
| 2.95 V | max | 117.4 | 24.9 | 37.7 |
| 2.95 V | board typical | 84.4 | 34.6 | 52.4 |

**Install-by: 21 days (stated, conditional on all of the above)** to the latest VDL; the calculated worst case is 22.4 days. After that, the first charge uses the automatic body-diode restart. To 2.2 V it is 35 days; below 2.2 V firmware refuses charge and asks for service. The round-6b 43 days and the round-7b 22 days are withdrawn. Shipping class is H-SHIP-UN3508 (unchanged).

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

**Inputs only.** The full table is `out.md` §7 (aligned with this list). Round-8 changes are in bold.

| # | Input | Value |
|---|---|---|
| V1 | V_BR capacitance added | +54 µF nom, +65 µF max |
| V2 | U90 enable extra time (I_OS min/nom/max) | +0.63/+0.56/+0.50 ms |
| V3 | Charger branch, loop active | 0.2685 A |
| V4 | Charger branch, loop failed | 0.2953 A |
| V5 | Delta vs the S5 charger | +130 mA |
| V6 | Charger sequencing | /CE off by default (100 k to V_BR, NAND output off); **TPS61023 EN = VBR_OK**; no overlap with WIN or the U90 inrush |
| **V7** | Always-on 3V3 load | **2.57 mW** (NTC worst 0.93, grant pull-downs 1.09, permit logic 0.16 incl. the LVC08A, WDO_rx 1 M 0.011, CONV_EN 100 k 0.11 in a session, pumps 0.07, STAT pull-up 0.03, NTC string and NTC_OK pull-up 0.16, TLV7042 0.006) |
| **V7b** | V_BR pull-ups and the /CE NAND | **0.153 mW** (BLOCK 1 M, /CE 100 k, LVC1G38 ICC) |
| **V8** | Cell-side standing draw | **47.4 µA max**; 38.2 µA after a UV trip |
| **V9** | Store thresholds | V_RES 2.57, V_END 2.520 (burst-min), **UVK 2.242–2.365 (release ≤ 2.392)**, VDL 2.340–2.455 V |
| V10 | TPS63802 behind U_P | unchanged; **EN = G_D** |
| V11 | Debit per TPS63802 enable | 0.25 mJ + IQ × t_on |
| V12 | Backfeed | U_P OFF blocks; U_P ON counted as a V_BR source ≤ 0.434 A, stopped by VCU; RCB/PFM not credited |
| V13 | U_P RILIM 825 Ω | ILIM 1.09–1.81 A |
| V14 | ADC | CH11 = CELL−_S; ranges as in §5.2; ≥ 100 Hz |
| **V15** | 74HC165 bits and ADC | U_P FLT, STAT, NTC_OK, RB_CHG_P, RB_DISCH_P, **PE2** (6 bits); **+ 2 ADC channels PACK+_S and I_PACK [U, #10]**; RB_P_C, RB_P_D optional |
| **V16** | Permit inputs | GPIO55/54 dynamic; FW_CHG_OK removed; **WDO_N 1 MΩ pull-down in stub B (#10 WDO pull-up ≤ 100 kΩ)**; 0 extra GPIO |
| **V17** | Kill-chain + LOT draw (cell only) | **≤ 35.5 µA** (typ 9.2; in V8); for tw (2.64–6.85 s) after a trip U_T ≤ 280 µA + DO 0.81 mA |
| **V17b** | V8 replenishment (line, dark) | **≤ 0.565 mW**, inside the dark-charge allowance |
| **V18** | BT1 order / interlock | BT1 outside the permits (CHG_INH default allowed, #10); store /CE high until READY + 2 s; READY loss → /CE high and DISCH_CMD stopped; BT1 tail ≤ 79 s after READY; refill in a session debited in full (§1.2); B-I1 and the DISCH OR withdrawn (E2 3.022 VA ≤ 3.25 VA) |
| **V19** | Line, first second, faults | **first second: no delta** (REST_MAX already includes HOLDCHG; store charger and U_P off until re-arm); low-line start-up 17.71 V with BT1 charging (#8); charger feed into a PACK+ short only if a firmware defect keeps the charge HB running (P5): ≤ V3 continuously; pass short ≤ I_OS max |
| **V20** | Protection parts (round 8) | TLV3012BIDBVR ×1 (BST2), **TLV7034 ×1 (UVK + LOT-S + LOT-I + spare)**, SN74LVC1G123DCUR, **SN74AUP1G08 (U_G)**, DMN2041L-7 ×4 (Q_K, Q_OV, Q_EN1, Q_EN2) + **Q_EN3** + Q_INV, RB751S40 ×5 (incl. D_Q), R_BS 1 k, C_B 22 µF, UVK divider 0.1 % + 220 pF, U_T 499 k 1 % + 10 µF X7R. **LOT:** LPV821DBVR, R_D 100 k 1 % + C_D 1.0 µF, gain 1.00 M / 10.0 k 0.1 %, **string 1.270 M / 1.620 M / 100 k 0.1 % 25 ppm/K** + C_K 100 nF C0G, R_S 22 Ω, R_G2 220 k + C_G 22 µF X7R |
| **V21** | Permit block (round 8) | SN74AUP2G17 ×2, AUP2G14, AUP1G74 ×2, **SN74LVC08A ×1, AUP2G08 ×1, SN74LVC1G38 ×1**, TLV3012B ×2, TPS3831K33 (MR tied), BAT54S ×2, BAT54 ×2, WDO_rx 1 M, CONV_EN 100 k; **U100 and the 47 k / 33.2 k divider removed**; replaces U151/U153/U154 |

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
| DMN2041L-7 | Q_K, Q_OV, Q_EN1/2/3, Q_INV | 3,523 | $0.04 |
| RB751S40T1G | OR diodes, D_Q | 56,086 | $0.04 |
| LPV821DBVR | LOT amplifier | findchips 2026-12-14: Mouser 4, TME 1,182, Chipstock 14,620; authorised status [U] | $1.22–3.20 [S]; **H-LOT-SRC** |
| TLV3012BIDBVR | BST2, permit comparators ×2 (3 total) | Mouser 3,019 (manual check 2026-12-14 15:56 PT) | $1.63–$3.35 [S]; split [U] |
| **TLV7034** (package to choose), **SN74LVC08APWR**, **SN74LVC1G38DCKR**, **SN74AUP1G08**, SN74LVC1G123DCUR, SN74AUP2G17/2G14/1G74/2G08, TPS3831K33DQNR, BAT54S/BAT54, C0G 470 nF | kill chain, LOT, permit block | **not scraped [U]** (EL-4) | [U] |

**H-STORE-SRC, two pre-freeze requirements (unchanged):**
1. **Cell.** Single source, 414 in stock. A buffer-stock decision (lead) and a qualified second LIC source are needed before a larger build. HS1225 is reserved volume only.
2. **Protection IC.** A qualified fallback is needed before freeze; none is qualified today. Candidates are an ABLIC custom-threshold order (A-3) and a BQ2970x-class OTP part. S-8240ADC is excluded (VCU = 3.8 V).

**H-LOT-SRC (new, pre-freeze, F9).** LPV821DBVR has thin authorised stock. Before freeze, qualify a second zero-drift op-amp (VOS ≤ 10 µV, IQ ≤ 1 µA, 1.7 V supply, rail-to-rail input near VSS) or re-derive the LOT string and margins for the alternative's VOS.

**SN74LVC08A (U, F2 path).** The LVC08A limits used (VOH ≥ 2.55 V at −4 mA from 3 V, ICC 10 µA) are class values; datasheet SCAS283 is to be verified. Fallback: 2 × SN74AUP2G08, with the bounds unchanged.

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
| E-8 loaded excursions | terminal < 2.2 V only during the UVK response (≤ 230 µs in the excursion table; ≤ 433 µs anywhere in the sweep); pulses ≤ 31.9 A at ≤ 1.6e-4 duty | B-S1 |
| E-9 terminal 3.8–3.98 V | ≤ 2 s per event (VCU), OCV ≤ 3.784 V | bench IC thresholds |

The questions in the round-6b FAE list are optional confirmations now; nothing waits on them.

### 10.3 Questions

- **Q-L3 (lead):** accept the stated LOT bands: 5.07–73 Ω only while a session is granted (≤ 2.17 W, ending when DISCH_P falls), and > 73 Ω at any time (≤ 0.149 W)? Or should FW-LOT be credited, which needs firmware review?
- **Q-UX-CAP (UX, new):** confirm the **275 cd/m² backlight cap on store power** (F6). The UX guideline already allows a lower ceiling on store power; this asks UX to set it at 275.
- **Q-10A (#10, new):** two spare ADS7953 channels for PACK+_S and I_PACK, and one spare 74HC165 bit for PE2 readback.
- **Q-10B (#10, new):** WDO_N pull-up ≤ 100 kΩ on the #10 side (stub B has a 1 MΩ pull-down; the bound is ≤ ≈ 428 kΩ).
- **Q-#8 (forwarded by the lead):** questions 1–2 from `bt1_reset_recheck.out.md` (17.71 V start-up bus; boot state E2).
- **Q-F1 (firmware, #10):** FW-HB0…6, rests through the permit (§4.4), the 275 cap on store power, the settled-full rule with STAT steady LOW, and FW-5.
- **L-A:** E-M2 inner-layer GND, or a full-stack keepout?
- **Mechanical:** MECH-1 (web), MECH-2 (absorber sized for the whole can, V-0), MECH-3 (slot area), MECH-4 (probe access), MECH-5 (the lead-end free path in §8.1).
- **UX:** UX-B (no charge below the cold edge), UX-C (FW-4 split), UX-D (settled-full timing), UX-E (double-empty → store 5 min ≤ 62.9 min, HVAC ready ≤ 19.9 min).
- **Vendors (optional now):**
  - A-1: DO into R_DO with Q_K holding, ≤ 0.81 mA for ≤ 6.85 s.
  - A-3: ABLIC samples and fallback.
  - TI-2, TI-3, TI-4 (ILIM at 825 Ω), TI-5.
  - S-1: Schurter cold resistance and arcing.
- **Mine:**
  - EL-1: V_BR loop SPICE;
  - EL-2: kill chain (level path + U_T hold);
  - EL-3: fallback IC;
  - EL-4: scrape the permit, kill-chain and LOT parts (TLV7034, LVC08A, LVC1G38, AUP1G08, LPV821, 0.1 % resistors, C0G);
  - EL-5: permit-block SPICE (pump, comparator, dead time, PE2) at the tolerance corners;
  - EL-6: LOT SPICE (§5.3b).

**Ruled and closed:** Q-L1 (3.01 °C off / 5.57 °C on kept); Q-L2 (closed by LOT); Q-H1 (withdrawn: no first-second delta, §4.6).

**Holds:**
- H-STORE-LIFE;
- H-STORE-VENT (bench-verify);
- H-STORE-SRC;
- **H-LOT-SRC (new, pre-freeze)**;
- fallback protection IC (pre-freeze);
- H-STORE-ISET;
- E-3 (bench-verify);
- H-SHIP-UN3508.

### 10.4 Bench gates (each needs Stefan's approval and the lithium review; none is done)

1. **B-E1:** η ≥ 0.85 (§1.4); the Must holds to η 0.80 with the 275 cap. **Release-blocking.**
2. Runtime at a 15 °C room, EOL-equivalent, from settled full, 275 cd/m², with the cell temperature logged.
3. V_BR loop with I_CHG 192 mA (H-STORE-ISET).
4. IC thresholds in circuit, and guarded restart by state.
5. **B-S1:** pack-region shorts over R_f 0–5 Ω at EOL-equivalent ESR, 0 and 25 °C: BST2/UVK response, tw, V_B, DO contention.
6. **B-S2:** BST2 trip on three units; no trip at ILIM max, U_P turn-on into max C, or TX bursts at V_END.
7. **B-T1:** settled-full declaration against a reference meter, with injected missed and unqualified rests, and STAT polarity checked (steady LOW at float).
8. **B-P1:** U_P ILIM at 825 Ω; TSD with firmware in reset; OFF-state reverse block.
9. B-F1: fuse on a FET1-shorted fixture.
10. **B-F2 / L-I-4:** the fused bypass at 0 °C EOL-equivalent.
11. B-N1 (§8.4).
12. TH2: self-heating with slots open; the 5 °C-room charge edge.
13. **B-PM:** the §4.5 permit acceptance matrix at the consumer pins, including WDO dominance, WDO_N open and V_SYS 0/0.5/0.8 V with V_BR up.
14. **B-R1:** a BT1 READY loss during store charge → CHG_CMD stops, (c) pauses; double-empty sequence timing.
15. **B-V1:** first-sample vent location inspection before the enclosure print.
16. **B-L1:** LOT trip on 1.5–100 Ω pack-region faults, both modes, EOL-equivalent ESR, cold; also the production test for a latent LOT failure.
17. **B-L2:** no LOT trip in a **275 cd/m²** session with forced TX at the FW-TX1 cap and a BT1 top-off down to 2.5 V, for 30 min.
18. **B-S3:** U_T tw with 10 µF (K at large C_ext is not tabulated).
19. **E-8 (new):** U_P stays on and recovers for terminal dips to the UVK fall min for ≤ the UVK response.
20. **B-Q3 (new):** Q_EN3 production test (FET2 on in a session, off with no grant).

## 11. Evidence and limits

- Calculation only, on builder.mi in Docker (`elec-store-model8b`, round 8, 2026-12-14 18:59 Pacific; byte-identical to a local Docker run). No bench data, no SPICE, no schematic, no ERC/DRC.
- **Typical-only datasheet values are not credited** in any guaranteed bound. Where a bound uses an estimate, it is tagged [E] or [U] in `out.md`.
- The IC thresholds are design-guaranteed over −20…+60 °C. The comparator tPD at low overdrive (20 µs) is assumed (TI-5); the TLV7034 tPD and hysteresis are bounded by estimate. The U_P ILIM band at 825 Ω is extrapolated (TI-4). U_T's ICC max dominates V8. The U_T K factor at 10 µF (B-S3) and the LPV821 IQ above 25 °C (×1.5 [E]) are not published.
- The permit bounds use AUP/LVC/TLV3012B/TPS3831 datasheet limits, ±5 % C0G and X7R 0.75–1.10. The SN74LVC08A limits are class values to verify (SCAS283). The Q_OV Ciss (≤ 2 nF), the BQ25173 stop time after /CE, and the TPS63802 shutdown delay are [E]/[U].
- Life is extrapolated; cold C and ESR are interpolated; the self-heating rise is [E] until TH2.
- Price and stock are a dated snapshot. The permit, kill-chain and LOT logic parts are not scraped. BQ25173 is a scraper gap.

## Appendix: prior art (context only, not design input)

Another agent supplied this; no number above uses it.
- **Nest:** Google lists rechargeable lithium cells in Nest Learning Thermostat Gen 3 and Gen 4 and Nest E, and 2 × AAA in the 2020 Nest [S support.google.com/googlenest/answer/9230098]. Google says a weak no-C-wire supply can disable features or cause HVAC chatter [S answer/9251212].
- **iFixit:** its 380 mAh replacement for Gen 2/3 is explicitly smaller than the original; the OEM capacity is unverified.
- **ecobee:** the Premium and Enhanced are touchscreen models with radar [S ecobee.com].
- **Mysa:** central-HVAC units need a C wire or an adapter (≈ 3 VA each) [S help.getmysa.com].

The common approach is a lithium cell with a protection circuit, which this design follows at a lithium-ion-capacitor scale.
