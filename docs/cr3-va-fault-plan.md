# CR-3 H-VA-FAULT plan rev 8: O2 averaged over-current trip, panel/radar interlock, UI lock, armed poll-clocked clear, supply preset, supply witness

**Status: plan — not applied; awaiting parts and UX review of rev 8.** UX approved
rev 5 (#8 7685655547; IL5 (viii) stays a gate stop) and rev 4 (#8 7684333837,
two apply-time nits, §0.5), and the D2/A1 rulings (#8 7687821298). Rev 7
changes one user-facing detail for UX: after an AC interruption the backlight
returns ≤ T_ARM 1.35 s after the AC return (F-R7-1); UX returned it (#8
7690354862) and rev 8 adopts UX's B1/B2 rules and the touch nit
(ux-wake-buffer v1.9 §6.1.5 @ b62ba4e). Nothing in the
interface contract, parts-selection, the BOM or the bench deltas changes until
the lead approves this plan. The one exception is the RAD-VA3 alignment
correction (rev 1 finding 6), which corrects already-applied text. Every number
comes from `hardware/power/va_fault_plan.py`, with output in
`hardware/power/va_fault_plan.out.md`. These are calculations, not
measurements.

- Rulings: #8 7679578140 (O2; O1 and O3 rejected), Q-R17 (BRANCH_ON′ variant
  ii), Q-R16, Q-R18 and Q-R19 (#8 7681802664), the FW-UI-LOCK rulings
  (POR-only immediate trial; touch is the unlock trigger), **#8 7682873568**
  (FW-RADAR-WIFI-SEP, RAD-VA6, double fault 5.292 VA out of scope) and the
  **counter ruling #8 7682909049**, and the **rev 6 margin rulings
  #8 7687792756** (S1 FW-WIFI-TXCAP-WIN, D2, A1, CLR_ARM, the STAT_LD move)
  with UX #8 7687821298, and the **rev 7 ruling #8 7690907755** (P-OC8
  pin-quiet qualification of STAT_LD, BL_EN and CLR_ARM is mandatory and
  release-blocking).
- Review returns answered: #8 7680493133 (rev 1, six findings),
  #8 7681962696 (rev 2, five findings), **#8 7683241457** (rev 3 parts, four
  findings), #8 7682902984 (rev 3 UX, items 1–5) and **#8 7684593122** (rev 4
  parts, four findings), **#8 7685933074** (rev 5 parts, four findings) and
  **#8 7688104373** (rev 6 parts, three findings), **#8 7690896855** (rev 7
  parts, four findings) and **#8 7690354862** (rev 7 UX, B1, B2 and a nit).
- Rev 1: 4f04e02. Rev 2: 3e8e12a. Rev 3: f0c03bf. Rev 4: 76f04da / fa7e821.
  Rev 5: 1d4b524. Rev 6: 61537a2. Rev 7: ed7cf8a.
- Baseline: branch `hw/cr3-radar` (CR-3 apply r3, contract v0.9-draft).
- Hold addressed: **H-VA-FAULT** (single fault + Wi-Fi RX + backstop =
  5.737 VA, over the 5.1 VA limit).

**H-VA-FAULT stays open** until the bench rows in §5 pass. **P-CAP3-R** and
the Gate 2b short-dropout hold are unchanged.

## 0. Answers to the returns

### 0.1 Rev 8: parts review #8 7690896855, UX #8 7690354862 and lead ruling #8 7690907755

| # | Finding or ruling | Rev 8 answer | Where |
|---|---|---|---|
| F1 | State D: radar starts later than 1.1 s (after the Wi-Fi cap lifts) are not bounded | **FW-WIFI-TXCAP-WIN rev 8 (structural sequencing).** The cap gets a verified timestamp t_cv (set, then `esp_wifi_get_max_tx_power` reads back ≤ 68, i.e. 17 dBm); any Wi-Fi start, stop or mode change invalidates t_cv. **RADAR_EN is raised only by the cap-window code path, and only when t_cv is valid and ≥ 210 ms old**; the cap is held until max(first READY poll, last RADAR_EN rise) + 1.1 s. So every island power-up, at any time after the enable, sits inside its own 17 dBm window; a companion-only reset (NRST, island still powered) has no C_ISL inrush and is followed by the ≥ 235 ms boot quiet, so it is not a new start. Out §6 rev 8 sweeps the island POR b = 1.0 … 3.0 s (11 values incl. 1.09 / 1.10 / 1.11 and 1.30 / 1.31 / 1.32 s, both sides of the cap release and of the point where the two windows separate) with the rule (**r8**) and with the rule broken (**lift**, rev 7 cap only): 6732 / 1209 / 72 / 280 runs. r8 worst 3.20882; **bound 3.2115 VA, margin 38.5 mVA** (target ≥ 32: met). With the rule broken (lift) the late starts reach 3.20813 VA (3.2094 with the adjacent-point change), **below the rev 7 bound**: a late island power-up is not the state D worst case, because the U90 inrush has left the 200 ms window and the island boot load (C_ISL, 0.30 mJ) is small. So both sides of the 1.1 s boundary are bounded and the margin does not depend on the late-start rule; the rule is kept as defence in depth (no hardware). **RAD-VA6 rev 8** adds RADAR_EN at the cap release ± 10 ms and a companion-only reset. | §3.3, §5 RAD-VA6, §6 |
| F2 | Reset inhibit relies on ROM-quiet pins; CLR_ARM not shown cleared before READY; short-pulse discharge not bounded | **Pin-quiet: lead ruling #8 7690907755** (P-OC8 is mandatory and release-blocking for GPIO43 STAT_LD, GPIO23 BL_EN and U127 P2 CLR_ARM: no edge from power-up through ROM and the bootloader to the first app poll, on every reset class; a failing pin is redesigned before freeze). **CLR_ARM before READY:** at the first valid OC_OK = 1 poll firmware writes CLR_ARM = 0 and **confirms P2 = 0** from the PCA9536 input register read after the ACK (≤ 12 ms); the backlight may rise only after the confirmation; an unconfirmed write fails dark (PANEL_RST low → FORCE, BL_EN low, UI_LOCK_FAIL). A re-clear needs T_UP ≥ T_off min after a trip (≫ 12 ms), so no hardware retry fits inside the window. The confirmation overlaps the first frame render: T_ARM margin stays 53 ms. **Short pulses: IL9 A2** (out §3; 837 analytic cases, dip width 1 µs–200 ms at every point of the ARMING charge): the shortest delay after a return is 4.4 ms (a 1 µs dip at the end of T_off), but the shortest time from the ARMING release to T_UP is **462.4 ms = T_off min** (C_T never exceeds the uninterrupted charge from the release); in READY C_T is held at 0 V (full T_off from every return); in SUPPLY_WAIT / LOCKED / STUCK_OFF FORCE holds C_T at 0 V. | §2.4, §2.6.2, §2.6.3, §3.7, §5 P-OC8 / IL9 |
| F3 | DU6: debit not durable before the renewing edge (check at 10 ms, stall to 44 ms, strobe ≈ 90 ms against one 61 ms debit) | **FW-POLL-LEDGER rev 8: `poll_strobe()` is the only code that touches STAT_LD.** In IRAM, inside one critical section: read the systimer; if the gap since the previous edge is > **14.9 ms**, write the 61 ms debit to RTC (sequence number + CRC, memory barrier); then drive the edge (W1TC low ≥ 1 µs, high); then store the edge time. The decision and the debit are made at the edge, not at an earlier check (check-to-edge T_CE ≤ 5 µs expected, ≤ 100 µs credited [verify]). U132 can be renewed only by that edge (A̅ = STAT_LD, B = V_SYS; a CLR̅ rise retriggers only while A̅ is low, i.e. inside a strobe; GPIO43 has no peripheral routed and is pin-quiet per the ruling). **IL5 F4d** (8713170 cases: check age h 0–20 ms, check-to-edge stall 0–60 ms, second stall 0–60 ms, t_w, T_CE 0 / 5 / 100 µs, resume valid / invalid or warm reset): rev 7 under-books **219108**, **rev 8 0**; worst true draw **91 ms** ≤ 2 × 61 ms booked, inside the 233 ms DU6 family term, so the DU6 reserve is unchanged (**11.4 %**). | §2.6.4, §3.6, §5 IL5 |
| F4 | SUPPLY_WAIT reads SUP_OK, which has no firmware read path | **SUPPLY_SEEN witness (U136 SN74LVC1G74):** PRE̅ = SUP_AC_OK (U134A output, = SUP_OK ∧ RUN_ON_AC), D = CLK = GND, CLR̅ = U127 P3 (shared with U135), **Q → U123 SER**, so the chain shifts out a **status byte 3** that is all SUPPLY_SEEN (0x00 or 0xFF; a mixed byte invalidates the poll). Any SUP_OK or RUN_ON_AC low, however short, sets it. **Exit test:** pulse P3, then a valid poll that started after the ACK must read SUPPLY_SEEN = 0 (the '74 cannot clear while PRE̅ is low, so 0 proves SUP_AC_OK high now), with MODE = 0 and SHED = 0. **Entry:** a READY drop with TRIP_SEEN = 0, no poll gap and SUPPLY_SEEN = 1 → SUPPLY_WAIT; with SUPPLY_SEEN = 0 → STUCK_OFF (branch_not_ready) directly (no supply event explains it), **unless a P3 clear pulse overlapped the interval since the last valid poll** (a dip that ends inside a shared P3 pulse can be cleared unseen), in which case → SUPPLY_WAIT (unwitnessed entry). Supply never seen back for T_SW_MAX 5 s with MODE = 0 and SHED = 0 → STUCK_OFF (branch_not_ready). IL10 tests an AC return and a supervisor-only dip separately. +1 1G74 and a 100 nF; no new S31 pin. | §2.6.2, §2.7, §2.8, §4, §5 IL10 |
| Ruling | P-OC8 pin-quiet release-blocking | adopted in P-OC8 (stop and release-blocking), §2.6.3 and §7 (F-R6-3 / F-R7-3 closed into the ruling). | §2.6.3, §5, §7 |
| UX B1 | STUCK_OFF after 10 supply returns in 10 min must not say "not ready" | STUCK_OFF carries a cause: **low_line** when every one of the 10 SUPPLY_WAIT entries was witnessed (SUPPLY_SEEN = 1), shown as "Screen was off · 24 V kept dropping out", 30 s hold-off + touch, not counted; **branch_not_ready** only when none was. Mixed runs (some entries unwitnessed because of the shared-P3 rule) report low_line, since at least one real supply loss was seen. | §2.6.2, §6 |
| UX B2 | An AC return alone must never light the screen | At SUPPLY_WAIT entry firmware records whether the screen was awake and its sleep deadline. After the supply returns the branch always re-ARMs (it powers the radar), but at READY the backlight rises **only if the screen was awake and the sleep timeout, counted including the dark time, has not expired** (same screen, edits kept). Otherwise it stays dark, the session ends and the next wake goes to Home. IL10 adds a dip while asleep and a dip that outlasts the timeout. | §2.6.2, §5 IL10, §6 |
| UX nit | Touches during SUPPLY_WAIT / auto-ARMING | discarded; the screen returns on the same screen with edits kept if the session is live, otherwise on Home; recorded for contract DU8. | §2.6.2, §6 |

**Targets (recomputed with the fixes):** state D **38.5 mVA** (≥ 32),
DU6 **11.4 %** (≥ 10 %; FW-POLL-LEDGER rev 8 books no less than rev 7),
T_ARM **53 ms** (≥ 50; the CLR_ARM confirmation and the cap gate add no
time to the ARMING path, §2.6.2). Cost Δ per unit (qty 1 / 2 / 10 / 100):
**+62.69 / +31.34 / +12.60 / +6.95** (rev 7 +61.80 / +30.90 / +12.20 / +6.62): +U136 1G74 and a
100 nF.
### 0.2 Rev 7: parts review #8 7688104373, lead rulings #8 7687792756 and UX #8 7687821298 (kept for the record)

| # | Finding or ruling | Rev 7 answer | Where |
|---|---|---|---|
| F1 | State D: radar starts were bounded only to 100 ms after the enable, and the RF regression used the wrong time origin | **FW-WIFI-TXCAP-WIN (ruling S1)** caps Wi-Fi TX at **17 dBm** whenever the branch is not READY, in effect ≥ 210 ms before any U90 enable and until 1.1 s after the first READY poll. The island power-up b is now swept to **1.1 s** (13 values; the run ends 1.2 s after the island POR, so the time origin follows the enable and the power-up, not a fixed 1.5 s). Stage A 14807 runs, stage B 1872, stage C 72 (24 corners × 3), frame phase ψ/ψ2 280. Worst **3.21005 VA** (e 0.75 ms, τ 193.5 ms, b 2 ms; 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95); adjacent change 1.44 mVA; **bound 3.2115 VA, margin 38.5 mVA** (target ≥ 32: met). The reviewer's later-start case without the cap gives 3.24472 VA (b to 1.1 s adds nothing over b ≤ 100 ms), so the cap is the lever. P_ADD rises 7.5 → 10.2 mW (CLR_ARM pull-down) and is included. **RAD-VA6** logs TX power with every RF start. | §3.3, §5 RAD-VA6, §6 |
| F2 | (Blocker) AC return raises U90 EN with U124 already clear and no poll edge | **Supply preset:** FORCE = ¬(**SUP_AC_OK** ∧ PANEL_RST_out ∧ POLL_ALLOW), SUP_AC_OK = SUP_OK ∧ RUN_ON_AC (**U134A SN74LVC2G08**): any AC or supply loss presets U124 for its whole length, so the return starts a full T_off. **Armed clear (ruling CLR_ARM):** D = NOR(OC_OK, **T_UP ∧ CLR_ARM**) (U134B), CLR_ARM = U127 **P2**, 4.7 k pull-down (inhibit by default), written 1 only in ARMING. **IL9 rev 7** (out §3, rev 6 → rev 7 runs with a fresh EN rise): A reviewer case 533 → **0** (1323), B reset at clear 0 → **0** (2205), C AC loss across a reset 393 → **0** (3528), A0 READY blip with polls running 4 → **0**; A1 intended ARMING path re-enables ≥ 449 ms after the return. D1/D2 (ROM edges on GPIO43/GPIO23) stay [verify] P-OC8 stops. **TRIP_SEEN** (U135 1G74 → byte 2 bit 5; clear = U127 **P3**) tells a supply preset from a trip: new uncounted **SUPPLY_WAIT** → auto-ARMING at AC return. | §2.4, §2.6.1–2.6.3, §2.7, §2.8, §5 IL9/IL10/P-OC8 |
| F3 | (Blocker) A late poll can renew the permit before its DU6 debit is committed; stall + second stall ≈ 90 ms | **FW-POLL-LEDGER rev 7:** before a strobe that follows a gap > **15 ms**, the ledger task commits T_RST_CHG 61 ms to the RTC ledger, then strobes; refunded only by a later valid bit 4 = 0. **IL5 F4c** (237168 cases: g1 20–60 ms, second stall g2 0–60 ms, t_w, resume or reset, valid or invalid, four draw shapes): rev 6 under-books **7686**, **rev 7 0**; worst true draw **91 ms** ≤ 233 ms. | §2.6.4, §5 IL5 |
| S1 | FW-WIFI-TXCAP-WIN at 17 dBm | adopted (F1). Verified at run time by `esp_wifi_get_max_tx_power`; RAD-VA6 logs it. | §3.3, §6 |
| D2 | 40 cd/m² in a **degraded session** | adopted; UX optional rule too: min(40, night cap) when the ALS reads dark. DU6 at 40 cd/m²: P_LED 107.4 mW, total **0.6899 J**, margin **+89.1 mJ = 11.4 %** (target ≥ 10 %: met); 2 % worse boost efficiency 9.7 % (flag F-R7-3). Bench limit **P_LED_MAX10 109.2 mW** in P-QB4. | §3.6, §5, §6 |
| A1 | T_ARM 1.35 s; DU8 text "≤ T_ARM + one frame" | adopted: need 1.297 s, **margin 53 ms** (target ≥ 50: met). | §2.6.2, §3.7, §6 |
| — | CLR_ARM on a spare U127 pin | U127 P2 (F2). P3 = TRIP_SEEN_CLR̅. U127 now uses all four pins. | §2.6.1 |
| — | STAT_LD off GPIO2 | STAT_LD → **GPIO43**, DCX → GPIO2 (write-only init line, harmless if the ROM glitches it). No new pin. ROM-quiet still [verify] (F-R6-3). | §2.6.3 |
| — | UX apply nits (#8 7684333837) | unchanged in the §6 touch list. | §6 |

**Targets (all recomputed with the fixes):** state D **38.5 mVA** (≥ 32),
DU6 **11.4 %** (≥ 10 %), T_ARM **53 ms** (≥ 50). Cost Δ per unit
(qty 1 / 2 / 10 / 100): **+61.80 / +30.90 / +12.20 / +6.62** (rev 6
+57.62 / +28.81 / +11.35 / +6.14): +U134 2G08, +U135 1G74 and passives.

### 0.3 Rev 6: parts review #8 7685933074 (kept for the record)
| # | Finding | Rev 6 answer | Where |
|---|---|---|---|
| 1 | State D: the U90 enable sat at one AC phase | The enable phase is now swept. Three independent offsets: the **enable time e inside the rectified half-cycle** (0–8.0 ms; \|v\| repeats every 8.33 ms), the **start τ of a 21 dBm burst after the enable** (0–198 ms; bursts every 200 ms) and the **island power-up b after the enable** (0–100 ms). Stage A: 10251 runs at the rev 5 worst corner (e 0.5 ms, τ 3 ms, 9 b values). Stage B: 1339 runs on a fine grid (e 0.125 ms, τ 0.5 ms, b 0.25 ms) around the 4 worst. Stage C: all 24 corners at the 3 worst. **Worst 3.24437 VA** at e 5.25 ms, τ 197 ms, b 2 ms (33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95). The largest change between adjacent fine-grid points is 1.74 mVA, so the **sampling bound is 3.2461 VA ≤ 3.25, margin 3.9 mVA** (rev 5 claimed 10.5 mVA at a fixed phase; F-R6-1). The reviewer's 3.24398 VA lies below the swept worst. Run at the reviewer's stated alignment (e 5 ms, τ 98 ms, b 1 ms) this model gives 3.23247 VA; the bound covers both. **RAD-VA6** adds the worst alignment as a directed case. | §3.3, §5 RAD-VA6 |
| 2 | (Blocker) Warm reset: a U90 enable is possible after reset assertion, before U132 times out | **Structural fix: poll-clocked clear.** U124 CLR̅ is tied high and the latch clears only through its clock. **CLK = ¬STAT_LD** (new U133 SN74LVC1G14), so the active edge is the STAT_LD falling edge that starts each app poll. **D = U125 NOR(OC_OK, T_UP)** (the 1G00 NAND becomes a 1G02 NOR, same footprint class). PRE̅ = ¬(TRIP ∨ FORCE) stays asynchronous and dominant. After reset assertion no poll exists: the pad is retained or released to its 10 k pull-up, which gives only a rising edge. So **no clear, and no fresh U90 enable, is possible from reset assertion until the app polls**, and the app polls only after its confirmed UI_ALLOW = 0 write, which holds FORCE. This is the lead's preferred structure applied to the clear. The "polls alive" condition is the clock edge itself, so it needs no race against U132 t_w. An AND of U132 Q into the U90 enable would still allow an enable inside U132's 25–45 ms tail after the last poll. **IL9 reset-at-clear model** (out §3, 33810 runs: last poll 0–14.5 ms before the reset, pad retained or released, t_w 25 / 33 / 45 ms, T_UP crossing −20 … +60 ms in 0.5 ms steps, TRIP states, app write at 300 ms): rev 5 **16836** fresh enables after reset assertion, rev 6 **0**. If the ROM or bootloader toggled GPIO2 there would be 22956, so P-OC8 adds a stop on any GPIO2 falling edge before the first app poll [verify, F-R6-3]. The radar-off deadline is reconciled to **≤ 49 ms** (U90 EN ≤ 48 ms + T_OFF_HW 1 ms; rev 5 wrote 46). The clear lands ≤ 15 ms after T_UP: T_ARM need **1.297 s ≤ 1.30 s** (margin 3 ms, F-R6-4). The 4.7 k PANEL_RST pull-down is kept. Parts: +1 1G14 (U133); U125 changes from 1G00 to 1G02. No new S31 pin: U133 is a second load on GPIO2. | §2.4, §2.6.3, §2.8, §4, §5 IL9, P-OC4 (vii), P-OC8 |
| 3 | DU6: the third reset adds 61 ms (true 90.75 ms vs a 78 ms bound) | The STARVE term now uses the **real per-reset increment**: cap 50 ms + the largest single increment, a spilled reset charge of 61 ms = **111 ms, 13.41 mJ** (rev 5 78 ms, 9.42 mJ). Mixed SHED spans are charged in full at **both** boundaries (0 → 1 and 1 → 0): per shed (0.816 + 2 × 0.027 s) × P_LED = **105.12 mJ**. The rev 5 hang allowance of 0.2223 J is replaced by the RST charge, because an unledgered hang now lasts ≤ 61 ms. Three things make that true: **FW-POLL-LEDGER** (only the ledger task strobes STAT_LD, after it has processed the previous snapshot), U132, and the clocked clear (0 re-enables with the polls stopped). A resumed task after a > 20 ms poll gap is charged like a reset. Allocation is 7 × 105.12 = 0.7359 J; with RF 12.08 and RST 14.74 the total is **0.7761 J of 0.779 J, margin +2.9 mJ**. **The lead asked: cap or budget. Answer: budget**, with no reset cap and no user-facing change. A per-session reset cap would give +6.9 mJ, but it locks the display after the 2nd abnormal warm reset (user-facing, needs UX). Keeping the hang allowance would give −9.2 mJ, or −5.2 mJ with a cap, so a cap alone cannot close it. RF_CAP stays 100 ms. **IL5 rev 6:** 6066 cases, 0 with ledgers < true draw and **0 with the true draw above the family DU6 term**. This includes the reviewer probe F4b (900 cases: two no-draw resets, then a 10 / 30 / 44.75 / 49 / 60 ms pre-draw before the third; worst true draw 90 ms against a bound of 233 ms). **RAD-VA6** adds a paced DU1 ledger subtest. | §2.6.4, §3.6, §5 IL5, RAD-VA6 |
| 4 | P-OC4 stop clause disagrees with the pass criteria | The stops are now **scoped per subtest and timing origin**. Trip origin: (i) T_UP < 0.462 s from a set with C_T at 0 V; (iv) enable-to-enable < 0.449 s. Force-release origin: (ii) branch back earlier than the out §3 force-table value −10 % for that pulse, and not held to 0.449 s. (iii) OC_OK high during the boot. (vi) > 5 enables with the polls running, or any re-enable with them stopped. (vii) an OC_OK rise without a STAT_LD falling edge. Every pass value has a matching stop. | §5 P-OC4 |

**User-facing FW-UI-LOCK behaviour is unchanged in rev 6.** The clear now
waits for the next poll (≤ 15 ms). That sits inside the T_ARM budget and is not
visible. The reset cap was not taken.

### 0.4 Rev 5: parts review #8 7684593122 (kept for the record)

| # | Finding | Rev 5 answer | Where |
|---|---|---|---|
| 1 | EN-HOLD is not tied to the enable edge it protects | **FW-RADAR-EN-HOLD is withdrawn**, so there is no ACK to wait for and no hold to go stale. The bound now comes from the wiring plus two timing rules. (a) **Causality:** U117 CLR̅ = BRANCH_ON′, which is the U90 EN net itself. EN low clears U117, and the island is off ≤ 1 ms later. The island can only power up after an EN rise, so every companion POR follows a real U90 enable, whatever SHED, RUN_ON_AC or OC_OK were doing. (b) **FW-RADAR-BOOT-QUIET:** from its POR the companion starts no frame for 8000 LSI cycles, **≥ 235.3 ms**. No state carries across an EN low. (c) **FW-DU8-GAP (S31):** the DU8 clear pulse comes ≥ 211 ms after the first SHED = 1 poll, so EN is low ≥ 208 ms on the shortest legal path. Latch paths keep EN low ≥ T_off min. This fits inside the existing DU8 150 ms pulse window, with recovery ≤ 373 ms, so no DU8 deadline moves. A missing ACK can't delay radar-off: the hardware does it ≤ 1 ms after EN falls. **State D: 3.2395 VA** across every reachable frame/TX/inrush/boot combination (margin 10.5 mVA, flag F-R5-1). Frames at any time (forbidden) give 3.2652. The reviewer's counterexample gives 3.2269 at legal positions and 3.2535 only inside the unreachable zone. **RAD-VA6** scores last frame end, next frame start, every RF start, U90 EN and terminal sliding 200 ms VA, and adds the boot-quiet and DU8-gap checks. | §3.3, §5 RAD-VA6, §6 |
| 2 | No-WDO reset lacks an edge-to-inhibit guarantee | GPIO24 release at reset assertion **cannot be proven** for the pinned S31 from public sources, so it is **not credited**. The S31 restart path resets the CPUs without a documented pad reset. New **hardware pre-reset inhibit U132 SN74LVC1G123DCUR**, a retriggerable one-shot: A̅ = STAT_LD (GPIO2, edge on every 10 ms status poll), B = V_SYS, CLR̅ = UI_ALLOW, R_ext 330 k, C98 100 nF C0G, so t_w 25–45 ms [verify K]. **POLL_ALLOW = U132 Q** replaces UI_ALLOW in U126: **FORCE = ¬(SUP_OK ∧ PANEL_RST_out ∧ POLL_ALLOW)**. Any reset or hang stops the polls, so FORCE rises **≤ 45 ms after reset assertion** whatever GPIO24 or U127 keep. Only a poll with UI_ALLOW = 1 can re-arm it, and boot writes UI_ALLOW = 0 before its first poll. PANEL_RST keeps the **4.7 k** pull-down (lead ruling) as a second path. **IL9** is scored from reset assertion: LED < 1 mA ≤ 46 ms, U90 EN low ≤ 48 ms, radar island off ≤ 46 ms. Each class is run with the pull-down fitted and removed. Abnormal warm resets count and `esp_restart` doesn't. HA receives the reset reason. | §2.4, §2.6.3, §2.8, §5 IL9, P-OC8 |
| 3 | DU6 reserve misses mixed, reset and exempt-window draw | The clear is **serialised** (no snapshot before the previous clear completes) and IL5 now processes events **in time order**. One session budget with ledgers: **DU8** takes a mixed span in full, so the per-shed bound is 0.816 + 0.002 + 0.027 s at P_LED = **102.10 mJ**. **LEGAL-RF** is capped at **100 ms** per session, after which in-window droops are STARVE, so recurring in-window droops are bounded whatever their correlation. **RST** charges 61 ms at the first poll after each of the first 2 warm resets, and later resets go to STARVE. STARVE is capped at 50 ms. The ledgers reset **only at a new DU1 session**, never at a supply recovery, unlock or warm reset (flag F-R5-4 for UX). **IL5 rev 5**: 2466 cases, **0 with ledgers < true draw at any snapshot**, max poll gap 15.0 ms, with families F1–F4 (pulses and trains, mixed SHED spans, recurring in-window droops, 1–3 warm resets). Legal no-nuisance cases are kept. Reserve: allocation **0.7328 J** + STARVE 9.42 + RF 12.08 + RST 14.74 mJ = **0.7691 J of 0.779 J, margin +9.9 mJ**. | §2.6.4, §3.6, §5 IL5 |
| 4 | DU6 hardware retry count uses the nominal minimum | The stress spacing is carried: 0.88 ms + 0.449 s = 0.4501 s. In WDO max 1.84 s that gives **1 initial enable + 4 retries = 5 opportunities**. The DU6 hang allowance is P_LED × 1.84 s = 0.2223 J. It already assumes the LED is on for the whole hang, so it covers any count. With U132 a hang that stops polling sees ≤ 1 enable. With firmware alive the count is ≤ 4 READY trips per lock episode, then retry_limit. **P-OC4 (vi)** counts U90 EN rising edges in a hang test build with the poll timer running (≤ 5) and stopped (≤ 1). | §2.6.2, §3.6, §3.7, §5 P-OC4 |

**Thin margins introduced in rev 5 (disclosed).** State D 10.5 mVA (F-R5-1). Worst single fault from 1 s is now **5.084 VA**, 16 mVA under 5.1 (F-R5-5). The rev 4 value of 4.992 understated the extremal family: the rev 4 "bang" case tripped and so never held at the trip maximum. Rev 5 holds the total current just at the trip maximum without tripping, which is the true worst non-tripping sustained load. This is a model correction, not a design change.

### 0.5 Rev 5: UX review #8 7684333837 (APPROVED rev 4)

Both apply-time nits are in the §6 touch list:

1. A warm reset with an invalid RTC CRC goes to LOCKED and reports `display_fault` = `branch_not_ready`, so HA isn't silent during the hold-off.
2. The last lock cause is kept in flash with the diagnostic counters, so the first successful trial after a `retry_limit` power cycle shows the power-fault alert once.

Rev 5 changes one user-visible detail, which UX needs to confirm:
- **F-R5-2:** a READY OC_OK drop seen more than T_GAP_CNT 20 ms after the previous valid poll is a poll-gap drop, which goes to STUCK_OFF (branch_not_ready) and isn't counted.

Two more items are for UX to confirm:
- **F-R5-4:** the STARVE ledgers reset only at a new DU1 session.
- **F-R5-3:** the legal RF draw cap (also a lead question).

### 0.6 Rev 4 answers to parts review #8 7683241457 (kept for the record)

| # | Finding | Rev 4 answer | Where |
|---|---|---|---|
| 1 | State D reaches 3.2533 VA with the TX separation | The AWAKE frame is now the **real envelope**: the island at its full peak 311 mW for **T_FR 8.02 ms** (Medium nominal frame + hibernate exit at the peak current) once a second, with its 12.9 mW average not credited. Frame phase ψ is swept 0–0.975 s (25 ms steps, then 2.5 ms around the worst) against Wi-Fi offsets δ 0 / 50 / 100 / 150 ms; FW-RADAR-WIFI-SEP is **not** credited. The reviewer's counterexample reproduces at **3.2533 VA**. New **FW-RADAR-EN-HOLD**: before any S31-initiated branch enable, the companion must confirm a hold (no frame running and the last frame ended ≥ 210 ms earlier) and then starts no frame until OC_OK = 1 is seen + 215 ms (auto-expiry 2.0 s); an unconfirmed hold drops RADAR_EN. With the hold every frame/TX/inrush combination gives **3.2334 VA** (the no-frame value; margin 0.0166 VA). Without it (forbidden) 3.2648 VA. WIFI-SEP stays as ruled but is not load-bearing. **RAD-VA6** logs RF start, the companion FRAME pad and U90 EN and scores the real sliding VA; P-OC7 is reworded to match. | §3.3, §5 RAD-VA6, P-OC7 |
| 2 | A warm reset without WDO keeps UI_ALLOW = 1 and SHED cleared | U126's WDO input moves to **PANEL_RST_out** (= PANEL_RST ∧ WDO, the existing 1G08 that drives RESETX): **FORCE = ¬(SUP_OK ∧ PANEL_RST_out ∧ UI_ALLOW)**. PANEL_RST (GPIO24, 10 k pull-down) is low from **every system reset edge**, so the latch is forced, the branch, LED and store boost are off, and BRANCH_ON′ = 0 clears the radar latch, whatever U127 kept. A bootloader hook drives PANEL_RST, BL_EN and RADAR_EN low. The app releases PANEL_RST only after a **confirmed** UI_ALLOW = 0 write (input register plus byte 2 bit 3 from a poll started after the write); a failed or stale write is not a confirmed lock and keeps PANEL_RST low (dark, UI_LOCK_FAIL). The reset-class table covers POR, brownout, WDO, every system reset (software, panic, IWDT, TWDT, MWDT, RTC-WDT), deep-sleep wake (not used) and CPU-only resets (forbidden). Scored in IL5 (warm-reset charge, RTC counter), IL7 (stale writes) and the new **IL9** reset-class row. | §2.4, §2.6.3, §2.8, §5 |
| 3 | STARVE accounting gaps | **FW-UI-STARVE rev 4**: clear only after a 1; each charged span runs from the previous clear (or snapshot) to this clear, so the **snapshot→clear gap** is charged; interval classes DU8 / BL-OFF / LEGAL-RF / STARVE, with **mixed SHED or BL_EN spans charged to STARVE in full**; the DU8 per-shed bound now includes the 2 ms post-clear recovery. **IL5 phase sweep**: 2700 cases at 0.5 ms phase steps, **0 with charged < true**, lock at ≤ 44.5 ms true draw (bound 78 ms). Reserve recomputed: e_starve **≤ 9.42 mJ**, DU8 per shed 98.84 mJ, allocation 0.7153 → 0.7165 J, margin **+53.1 mJ**. The rev 3 rule nuisance-tripped in legal DU1 radio; that is disclosed and fixed. | §2.6.4, §3.6, §5 IL5 |
| 4 | A force pulse at the clear gives 0.245 s off-time | **Two timing origins.** The trip origin (C_T held at 0 V while running) sets every retry spacing: ≥ 4.8 ms + 0.462 s (stress 0.92 ms + 0.451 s). The force-release origin is not a retry spacing: a force arriving δ after a clear leaves C_T partly charged; the out §3 table gives **0.246 s for a 0.19 ms force at the clear** (the reviewer's case) and 0.462 s from 2.06 ms. Firmware forces are ≥ 5 ms (lock writes; PANEL_RST pulses by rule), so they always give a full T_off. T_off max is now **1.199 s** (V_SYS min 3.176 V), so **T_ARM 1.30 s**. DU6 hardware retries use the trip origin (n_hw 4). P-OC4 tests pulses of 0.1 / 1 / ≥ 2.1 ms at the clear and at +5 / +50 ms. | §2.4, §3.7, §5 P-OC4 |

### 0.7 Rev 4 answers to UX review #8 7682902984 and the counter ruling #8 7682909049 (kept for the record)

| # | Item | Rev 4 answer | Where |
|---|---|---|---|
| 1 | Counters | **Per lock episode, in RTC** (with a CRC). Only READY read-back trips count; STUCK_OFF and ARMING timeouts never count. The counter resets after **10 continuous minutes in READY with no READY trip**; a screen sleep does not reset it. After **4** trips: LOCKED until a cold power-up, `display_fault = retry_limit`, an immediate repair; heating unaffected. | §2.6.2 |
| 2 | Minimum off time that guarantees a cold start | Cold = the POR reset reason (V_SYS collapsed). With live firmware the hold-up runs the last gasp (≤ 4.2 s) after AC_FAIL detection (63 ms), then releases RUN_HOLD: **≥ 4.3 s** off guarantees a cold start; with hung firmware ≈ 6.5 s [E]. The repair text says **"off for at least 10 s"**. | §2.6.5 |
| 3 | No-nuisance STARVE analysis and an IL5 row | Per-scenario table (MI buffered wake, Q-B4 cap, P-QB4 DU1–DU10, DU3/DU9 radio, DU5 late-ready, DU7, DU8, first light, paced radar): each is outside DU1, excused by class, or has BL_EN low. New **IL5 no-nuisance** sub-row: 0 starve locks across the legal scenarios. | §2.6.4, §5 IL5 |
| 4 | Causes and HA wiring | One `display_fault` sensor, cause ∈ {low_line, display_overcurrent, branch_not_ready, starve, retry_limit}, mapped from UI_SHED_PERSIST, UI_OC_FAULT, UI_BR_NOT_READY and UI_BRANCH_FAULT, with the repair and alert rules of ux-wake-buffer v1.5 §6.1.1 @ dc8a2ac. UI_LOCK_FAIL is a separate diagnostic. The two ux-direction §4 rows are in the touch list. | §2.6.2, §6 |
| 5 | ARMING touch | The first touch after the hold-off starts ARMING only; further touches are discarded and do not restart it; the backlight comes up only at READY (after a valid VBR_OK = 1) on a full Home frame. DU8 labels this path (≤ T_ARM 1.30 s + one frame) as the exception to the ≤ 300 ms dark-touch target. | §2.6.2, §6 |

### 0.8 Rev 3 answers to return 7681962696 (kept for the record)

| # | Finding | Rev 3 answer | Where |
|---|---|---|---|
| 1 | U127 default and lock qualification | The **4.7 k UI_ALLOW pull-down** keeps the locked, dark power-up default (checked against PCA9536 I_IL −100 µA max, SCPS125H). FW-UI-LOCK rev 3 is a state machine: **LOCKED → ARMING → READY**. A trip counts **only** as a valid READY poll with OC_OK = 0 and the UI_ALLOW read-back = 1, i.e. an OC_OK drop latched while the branch was enabled and past its ready window. ARMING (T_off running after a release, OC_OK = 0 expected) is never counted; if OC_OK has not come up by **T_ARM 1.25 s** the branch goes to **STUCK_OFF** (cause branch_not_ready): not counted, no hold-off doubling. A timeout is never a trip. The I²C write is bounded (≤ 12 ms incl. NACK retries and bus recovery) and confirmed by read-back; a failed write falls back to BL_EN low and the hardware T_off retry. | §2.6 |
| 2 | Physical LED shutoff, IL3, 17 VA | **TPS61169 CTRL = BL_PWM ∧ BL_EN_out** through a new **U130 SN74LVC1G08**. CTRL is the TPS61169's only enable: CTRL low removes the LED current reference at once and shuts the boost down after 2.5 ms (SNVSA40B). This closes the rev-2 E gap, where BL_PWM reached CTRL directly. The interlock still earns **zero line-VA credit** (it gates only the LED and store boost). BL_PERMIT is pulled low by **Q99 BSS138 from the latch Q** (replaces D96) or the companion pin. **IL3** now runs a forbidden radar state (island at peak, unconfirmed) with BL_EN high and no second fault: **16.01 VA first second ≤ 17**, **3.659 VA from 1 s ≤ 5.1**. Chain timing for status byte 2 is given. | §2.5, §2.7, §3.3, §5 IL3 |
| 3 | Live normal VA; heating model through unlock with HU5 | The normal first second and state D are rebuilt with the post-radar rest (REST_MAX + radar AWAKE 12.9 mW + plan parts 5 mW): **15.84 VA / 3.175 VA**, state D **3.227 VA**. A radar-step sensitivity on D gives **3.292 VA (> 3.25, flagged)**. The heating model now runs to **46 s**: onset, lock, 30 s hold-off, the earliest unlock trial and the re-lock, with HU11 CHG_INH, MODE and **HU5 acquisitions** (111 ms windows with Q_CELL closed and MODE = 0) scored per origin, instead of SHED-free time. With the lock: **0 rows worse**; 0 origins lost in any phase. | §3.3, §3.5 |
| 4 | DU6 for intermittent draw and repeated enables | A new **U131 VBR_LOW_SEEN latch** (set by any VBR_OK low, cleared by firmware through PCA9536 P1, read as byte 2 bit 4) catches store draw of any length between polls. **FW-UI-STARVE** charges each such poll interval (≤ 15 ms) to a per-session total and locks at **50 ms**. The bound **≤ 7.98 mJ per session** covers trips, re-enables, unlock trials and warm resets regardless of their number (re-enables are capped at 4 per session in RTC anyway). Margin **+55.7 mJ**. | §2.6, §3.6 |
| 5 | Latch preset/clear overlap; missed edge | The latch is now **level-set**: PRE̅ = NOR(TRIP, FORCE) (**U128 SN74LVC1G02**) and CLR̅ = NAND(T_UP, PRE̅) (**U125**), so a clear needs PRE̅ = 1 and the two can never be active together except for a gate skew of a few ns, during which Q = 1 (dark). PRE̅ also enters the **U121 AND3** directly, so TRIP or FORCE removes the branch even if U124 fails. There is no edge to miss. A late set of 10 ms is still modelled at T_off min: **≤ 4.904 VA**. P-OC4 is reconciled: the off interval from the set or the first force assertion is ≥ T_off min for every force pulse. | §2.4, §3.2, §5 P-OC4 |

## 1. Summary

| Item | Plan result | Requirement |
|---|---|---|
| Trip current (min / nom / max) | **562 / 592 / 623 mA**; release 540–598 mA | above the normal peak |
| Filter τ (min / nom / max) | **28.7 / 30.2 / 31.7 ms** | averages TX bursts and inrush |
| Worst legal normal filtered peak (τ min) | **526.4 mA**, margin **+6.8 %**; sensitivity (every throttle settle 19 ms) 552.3 mA (+1.8 %) | no nuisance trip |
| Worst single fault from 1 s (closed loop) | **5.081 VA** sampled (rev 7: hold target swept 0.995–0.9999 × trip max; conservative bound **≤ 5.09 VA**, margin ≥ 10 mVA, F-R7-8; rev 6 5.084, was 5.737); late set 10 ms ≤ 4.904 VA | ≤ 5.1 VA |
| First second, single fault | **16.67 VA** | ≤ 17 VA |
| First second, normal (live loads, new I_OS) | **15.84 VA**; from 1 s **3.175 VA**; with the real AWAKE frame train **15.91 / 3.203 VA** | ≤ 16 / ≤ 3.25 VA |
| IL3 ordering error (radar forbidden state, BL_EN high) | **16.01 VA** first second; **3.669 VA** from 1 s | ≤ 17 / ≤ 5.1 VA |
| State D from 1 s (live loads, new I_OS) | **rev 8 (FW-WIFI-TXCAP-WIN rev 8: RADAR_EN only inside a verified 17 dBm cap window, cap held to 1.1 s after the last RADAR_EN rise)**: island power-up swept b = 1.0–3.0 s, 6732 / 1209 / 72 / 280 runs: worst **3.20882 VA**, bound **3.2115 VA**, margin **38.5 mVA** (target ≥ 32); with the rule broken after 1.1 s (lift) 3.20813 VA. Rev 7 for b ≤ 1.1 s: **rev 7 with FW-WIFI-TXCAP-WIN (17 dBm while not READY, from ≥ 210 ms before any enable to 1.1 s after READY)**, enable phase, burst start and island power-up to 1.1 s swept (24 corners): worst **3.21005 VA**, sampling bound **3.2115 VA**, margin **38.5 mVA** (target ≥ 32); without the cap 3.24472 (rev 6 bound 3.2461, margin 3.9 mVA); frames at any time (forbidden) 3.2652; relies on U117 CLR̅ = U90 EN causality, FW-RADAR-BOOT-QUIET, FW-DU8-GAP and the TX cap | ≤ 3.25 VA |
| U90 backstop minimum | RILIM 76.8 k → **64.9 k**: I_OS **360 / 406 / 459 mA** (1.127 × the 320 mA need) | ≥ 1.10 × 320 mA |
| R_S replica, corrected pre-O2 / with O2 | **0.977 W** / **0.474 W** (margin +0.526 W) | < 1.0 W trip min |
| Rework §4 state G / heating path | sustained G load **unreachable**; through lock, hold-off and unlock with FW-UI-LOCK **no worse than baseline (0 rows)**; without the lock 8 of 64 rows worse | unreachable or fixed |
| Off-time T_off | rev 8 short-pulse bound (IL9 A2, 837 cases): time from the ARMING release to T_UP **≥ 462.4 ms** for any dip width; **0.462–1.199 s** from the trip origin (stress 0.447 s at P_ADD 10.2 mW); a force at the clear 0.246 s (0.19 ms pulse; not a retry spacing); T_ARM **1.35 s** (≥ 1.297 s; margin **53 ms**, ruling A1); enable opportunities before WDO: **≤ 1 in READY** (CLR_ARM = 0, rev 7), ≤ 5 inside ARMING with the polls running, **0 re-enables** with them stopped | — |
| Reset-class permit and supply return | **U132 POLL_ALLOW** one-shot: FORCE ≤ 45 ms after reset assertion for every class; LED off ≤ 46 ms, U90 EN low ≤ 48 ms, radar off ≤ 49 ms; poll-clocked clear (rev 6); **rev 7 supply preset** (FORCE takes SUP_AC_OK = SUP_OK ∧ RUN_ON_AC, U134A) and **armed clear** (D = NOR(OC_OK, T_UP ∧ CLR_ARM), U134B, CLR_ARM = U127 P2 4.7 k pull-down): IL9 rev 7 fresh enables A 533 → **0**, B 0 → **0**, C 393 → **0**, A0 4 → **0**; D1/D2 ROM-edge sensitivities are P-OC8 stops, **release-blocking by ruling #8 7690907755** (GPIO43, GPIO23, U127 P2); rev 8 **CLR_ARM = 0 confirmed by read-back before the backlight rises**; **SUPPLY_SEEN witness (U136)** gives SUPPLY_WAIT a firmware read path | every reset class and every supply return |
| Lock counter | per lock episode in RTC; READY trips only, only with **TRIP_SEEN = 1** (rev 7) and a previous valid poll < 20 ms old; a supply preset (TRIP_SEEN = 0, **SUPPLY_SEEN = 1**, rev 8) goes to uncounted **SUPPLY_WAIT** → auto-ARMING at the witnessed return (backlight only if the session is still live, UX B2); an unwitnessed drop → STUCK_OFF branch_not_ready; 10 witnessed entries in 10 min → STUCK_OFF **low_line** (UX B1); 4 → retry_limit until a cold power-up | counter ruling |
| DU6 debit | ledgers per DU1 session at the **degraded-session ceiling 40 cd/m²** (ruling D2; P_LED 107.4 mW): STARVE 111 ms = **11.92 mJ**, LEGAL-RF **10.74**, RST **13.10 mJ**; DU8 7 sheds **0.6541 J**; total **0.6899 J**, margin **+89.1 mJ (11.4 %)**; FW-POLL-LEDGER rev 7 pre-commit (IL5 F4c 0 under-booked of 237168, worst 91 ms); **rev 8 atomic `poll_strobe()`** (debit committed at the edge, IL5 F4d: rev 7 under-books 219108 of 8713170, **rev 8 0**, worst 91 ms); bench limit P_LED_MAX10 109.2 mW | 0.779 J reserve unchanged; ≥ 10 % |
| R96 drop / V_SYS min | **≤ 24.0 mV** / **3.176 V** | ≥ P8 3.15 V |
| New S31 pins | **none** (UI_ALLOW, STARVE_CLR̅, CLR_ARM and TRIP_SEEN_CLR̅ on the PCA9536 I²C expander; STAT_LD and DCX swap GPIO2 ↔ GPIO43) | none |
| Interlock | **0 new gates** for the permit (spare input of the existing BL_EN_out AND3); +1 1G08 (U130) closes the E CTRL gap; +1 1G14 (U133, rev 6) clocks the latch clear; **+1 2G08 (U134, rev 7)** for SUP_AC_OK and T_UPA; **+1 1G74 (U135, rev 7)** TRIP_SEEN; **+1 1G74 (U136, rev 8)** SUPPLY_SEEN into U123 SER (status byte 3); U126 inputs are SUP_AC_OK, the existing PANEL_RST_out net and U132 POLL_ALLOW (on STAT_LD, GPIO43 from rev 7) | ≤ one gate, no new S31 pin |
| Cost Δ per unit (qty 1 / 2 / 10 / 100) | **+62.69 / +31.34 / +12.60 / +6.95** (rev 8 adds U136 and a 100 nF; rev 7 +61.80 / +30.90 / +12.20 / +6.62; rev 6 +57.62 / +28.81 / +11.35 / +6.14; rev 7 adds U134, U135 and passives) | — |

## 2. Circuit

### 2.1 Sense and trip

```
LMR38020 out (FB node) ──R96 20 mΩ── VBUCK (all loads: U90 branch, radar island, rest)
R96 ──U118 INA186A3 (100 V/V)──Rt 715 k──┬──Rb 523 k── GND
                                          C96 100 nF C0G (τ = R_par · C)
                                          └── U119 TLV4041R5 IN → TRIP (high above the trip)
```

- R96 senses the **total** VBUCK current. The independence argument from rev 1
  is unchanged: O2 shares no part with the §17.2 single-fault list. Its own
  failures are in §2.8.
- **BRANCH_ON′ = BRANCH_ON ∧ OC_OK ∧ PRE̅** (Q-R17 variant ii; U121 is now an
  **SN74LVC1G11 AND3**, BRANCH_ON = ¬SHED ∧ RUN_ON_AC). It replaces BRANCH_ON
  at U90 EN, at the throttle zero and at the U117 radar latch clear. The PRE̅
  input removes the branch directly whenever TRIP or FORCE is high, even with
  U124 failed. SHED, HU5, Q_CELL and DU8 are untouched.

### 2.2 Tolerance stack (out §1)

| Term | Value | Source |
|---|---|---|
| R96 WSLP1206R0200FEA | ±1.5 % (1 % + 75 ppm/K × 65 K) | Vishay WSLP [verify TCR] |
| U118 INA186A3 gain | ±1.0 %; V_OS ±50 µV | TI SBOS318B §7.5 |
| Rt/Rb 0.1 % | ratio ±0.2 % | Yageo RT0603BRD07 |
| U119 V_IT+ / V_IT− | 0.490–0.510 / 0.4704–0.4896 V | TI SNVSB04C §6.5 |
| C96 | 100 nF C0G ±5 % | Murata GRM31C5C1H104JA01L |

The model pairs the trip and release from the same part: trip max 623 mA with
release max 598 mA for VA, and trip min 562 mA for nuisance trips. The
hysteresis can be ≈ 0; the latch, not the hysteresis, makes each trip a single
event.

### 2.3 Backstop minimum (U90 RILIM)

RILIM 76.8 k gives I_OS 303 / 345 / 392 mA, **below the 320 mA need**.
**RILIM → 64.9 k** gives 360 / 406 / 459 mA. Every VA case uses the new I_OS
max.

### 2.4 OC latch (level-set, poll-clocked clear) and off-time timer

```
FORCE   = ¬(SUP_AC_OK ∧ PANEL_RST_out ∧ POLL_ALLOW)  U126 SN74LVC1G10 (NAND3), active high (rev 5; rev 7 input SUP_AC_OK)
SUP_AC_OK = SUP_OK ∧ RUN_ON_AC                U134A SN74LVC2G08 (rev 7): any supply loss presets the latch
PANEL_RST_out = PANEL_RST ∧ WDO               existing 1G08 (also RESETX); PANEL_RST 4.7 k pull-down (rev 5)
POLL_ALLOW = U132 Q                           SN74LVC1G123 retriggerable one-shot (rev 5):
              A̅ = STAT_LD (GPIO43 from rev 7, was GPIO2; every '165 poll), B = V_SYS, CLR̅ = UI_ALLOW (4.7 k pull-down)
              R_ext 330 k, C_ext 100 nF C0G (C98): t_w 25–45 ms [verify K, SCES416]
PRE̅     = ¬(TRIP ∨ FORCE)                   U128 SN74LVC1G02 (NOR)   → U124 PRE̅ and U121 input
D       = ¬(OC_OK ∨ T_UPA)                  U125 SN74LVC1G02 (NOR; rev 6, was the 1G00 NAND on CLR̅) → U124 D
T_UPA   = T_UP ∧ CLR_ARM                    U134B SN74LVC2G08 (rev 7); CLR_ARM = U127 P2, 4.7 k pull-down (inhibit)
CLK     = ¬STAT_LD                          U133 SN74LVC1G14 (Schmitt inverter; rev 6) → U124 CLK
U124 SN74LVC1G74: CLR̅ = V_SYS (tied high, rev 6);  Q = OFF,  Q̅ = OC_OK
Q ──R_T 453 k── C_T 10 µF (C97) ── U120 TLV4041R5 IN → T_UP
Q97 BSS138 + R_D 10 Ω across C_T; gate = OC_OK ∨ FORCE   (U129 SN74LVC1G32)
```

- **Set is level-sensitive and dominant.** Q = 1 whenever TRIP or FORCE is
  high (PRE̅ is asynchronous and overrides the clock); there is no edge to
  miss.
- **Clear only at a poll (rev 6, parts #8 7685933074 finding 2).** U124
  clocks on the STAT_LD falling edge that starts each status poll (U133
  inverts it). At that edge OFF ← D = ¬(OC_OK ∨ T_UPA), T_UPA = T_UP ∧ CLR_ARM (rev 7): with the off timer
  done (T_UP = 1) and PRE̅ = 1 the latch clears; while the branch runs
  OC_OK (= Q̅) = 1 holds D = 0 after Q97 has discharged C_T; with OFF = 1 and
  T_UP = 0, D = 1 keeps it set. **The latch cannot clear without a
  poll**, so no clear and no fresh U90 enable can happen after reset
  assertion or in a hang with the polls stopped, whatever T_UP, U132,
  GPIO24 or U127 do (§2.6.3, IL9). This is the "polls alive" AND term the
  lead asked for, made structural: the poll edge *is* the clear.
- **Supply-return preset (rev 7, parts #8 7688104373 finding 2).** FORCE now
  takes **SUP_AC_OK = SUP_OK ∧ RUN_ON_AC** (U134A) in place of SUP_OK. Any
  loss of AC (RUN_ON_AC low) or of the supply (SUP_OK low) holds PRE̅ low and
  presets U124 **for as long as it lasts**, so on AC return the latch is
  already tripped (OFF = 1, Q97 holding C_T at 0 V) whatever its state before.
  U90 EN cannot rise at the AC return: it needs a clock edge with D = 0, and
  D = 0 needs T_UP (a full T_off from the release, ≥ 0.447 s) **and**
  CLR_ARM = 1. The reviewer's path (AC return with U124 already clear, no poll
  edge) no longer exists: the clear the reviewer assumed is erased by the
  preset during the loss. RUN_ON_AC in FORCE can only lengthen the off time
  and lower the load, so state G and every VA row are unchanged (§3.5).
- **Armed clear (rev 7, lead ruling CLR_ARM).** The clock can clear the latch
  only while **CLR_ARM = 1** (U127 P2, 4.7 k pull-down, so it is 0 from POR,
  on any U127 POR miss stuck low, and whenever the app has not written it).
  The app writes CLR_ARM = 1 together with UI_ALLOW at ARMING entry and
  writes it 0 at READY and at the ARMING timeout. So **READY sees at most one
  enable** (the ARMING clear) with no further clear possible until the next
  ARMING, and a hang in READY sees no re-enable whatever the polls do.
  CLR_ARM does not enter FORCE or U121: it cannot turn the branch off, only
  prevent a clear.
- **No preset/clear overlap.** CLR̅ is tied high, so the '74 PRE̅ ∧ CLR̅
  state cannot occur. A clock edge while PRE̅ is low is ignored (PRE̅
  dominant). PRE̅ also enters U121 directly, so **the branch is never
  permitted** while TRIP or FORCE is high, even if U124 fails.
- **Clock timing.** T_UP is asynchronous to the clock: a setup violation
  delays the clear by one poll, or gives a ns-scale metastable output far
  shorter than the TPS2553 turn-on [verify t_on min, SLVS931]. The poll
  strobe stays low ≥ 1 µs (firmware rule FW-POLL-STROBE), well above the
  74HC165 PL̅ (≈ 80 ns) and '74 clock widths. The clear lands ≤ one poll
  (≤ 15 ms) after T_UP, so the branch is back 0.462–1.214 s after a trip;
  T_ARM 1.35 s ≥ 1.297 s (53 ms margin; F-R6-4 closed by ruling A1).
- **The S31 ROM and the second-stage bootloader must never drive GPIO43
  low.** A ROM edge would clock U124 and retrigger U132 during boot with
  UI_ALLOW and PANEL_RST retained (out §3 sensitivity row). P-OC8 scopes
  GPIO43 from reset assertion; any edge is a stop. **By lead ruling #8
  7690907755 P-OC8 pin-quiet qualification is mandatory and release-blocking
  for GPIO43 (STAT_LD), GPIO23 (BL_EN) and U127 P2 (CLR_ARM)**; a failing pin
  is moved or redesigned before freeze.
- **Short supply dips (rev 8, IL9 A2, out §3).** Q97 discharges C_T with
  τ_d ≤ 0.242 ms, so a FORCE of ≥ 2.06 ms empties it. A shorter dip leaves a
  residual, and the delay from the *return* to T_UP can then be as short as
  4.4 ms (1 µs dip at the end of T_off). It cannot shorten the time from the
  **ARMING release**: the charge after a partial discharge never exceeds the
  uninterrupted charge from the release (comparison principle; 837 cases,
  dip width 1 µs–200 ms at every charge point, minimum **462.4 ms = T_off
  min**). A clear still needs CLR_ARM = 1, PRE̅ high and a STAT_LD edge. In
  READY C_T is held at 0 V (OC_OK = 1 gates Q97), so a dip there starts a
  full T_off from the return; in SUPPLY_WAIT, LOCKED and STUCK_OFF UI_ALLOW
  = 0 clears U132, so FORCE holds C_T at 0 V. Each SUP_AC_OK low also sets
  U136 SUPPLY_SEEN (§2.7), which firmware reads.
- Q98 and the 100 k CLR̅ pull-up are removed (rev 2). A 100 k T_UP pull-up is
  fitted only if the TLV4041R5 output is open-drain [verify SNVSB04C §7].

| State | TRIP | FORCE | PRE̅ | D at the poll edge | Q (OFF) | OC_OK | U121 (branch) | Q97 (C_T) |
|---|---|---|---|---|---|---|---|---|
| Forced (SUP_OK, PANEL_RST_out or POLL_ALLOW low; UI_ALLOW low; any S31 reset or hang ≤ 45 ms after the last poll, §2.6.3) | any | 1 | 0 | ignored | 1 | 0 | off | on (held 0 V) |
| Run, no trip | 0 | 0 | 1 | 0 (OC_OK = 1) | 0 | 1 | BRANCH_ON | on (held 0 V) |
| TRIP high | 1 | 0 | 0 | ignored | 1 | 0 | off | off (charging from Q) |
| T_off running, TRIP low | 0 | 0 | 1 | 1 | 1 | 0 | off | off (charging) |
| C_T > V_IT+, TRIP low, between polls | 0 | 0 | 1 | — (no edge) | 1 | 0 | off | off (C_T held near V_IT+) |
| C_T > V_IT+, TRIP low, **at a poll edge** | 0 | 0 | 1 | 0 | → 0 | → 1 | BRANCH_ON | on: C_T below V_IT− in ≤ 0.52 ms |
| C_T > V_IT+, TRIP or FORCE high | 1 / any | 0 / 1 | 0 | ignored | 1 | 0 | off | off / on |
| After reset assertion / polls stopped | any | → 1 (≤ 45 ms) | → 0 | no edge | unchanged until FORCE, then 1 | — | off ≤ 48 ms; **never newly on** | — |
| Power-up (V_SYS rising) | any | 1 (SUP_OK low, UI_ALLOW pull-down) | 0 | ignored | 1 | 0 | off | on |
| AC loss or SUP_OK low (rev 7) | any | 1 (SUP_AC_OK low) | 0 | ignored | 1 (preset for the whole loss) | 0 | off | on (held 0 V) |
| AC returns (rev 7) | any | → 0 only with PANEL_RST_out and POLL_ALLOW high | → 1 | 1 (T_UP = 0) | stays 1 | 0 | off ≥ T_off from the return, then only at a poll with CLR_ARM = 1 | off (charging) |
| C_T > V_IT+, CLR_ARM = 0 (READY, LOCKED, BOOT; rev 7) | 0 | 0 | 1 | 1 (T_UPA = 0) | stays 1 | 0 | off | off |

- **Minimum off-time (out §3).** T_off is **0.462 s** at R_T −1 %, C_T −30 %,
  V_SYS max, +0.10 µA charging leakage and V_IT+ min. The maximum is
  **1.199 s** (V_SYS min 3.176 V after the R96 drop; rev 3 used 3.200 V and
  1.188 s). A legal re-trip after a clear takes ≥ 4.7 ms (19 τ_d), so the next
  T_off starts from ≈ 0 V. The stress re-trip (radar at peak continuously)
  takes ≥ 0.85 ms, leaving ≤ 17.29 mV and T_off ≥ **0.447 s** (rev 7 at P_ADD 10.2 mW; rev 5 0.449 s; rev 4
  quoted 0.92 ms / 0.451 s at P_ADD 5 mW).
- **Two timing origins (rev 4, P-OC4).** The **trip origin** sets every retry
  spacing (C_T is held at 0 V while the branch runs). A force arriving at or
  just after a clear is a **force-release origin**: it can leave C_T partly
  charged, so the branch can come back sooner after the release (0.246 s for
  a 0.19 ms force at the clear), but it only removes an enable the clear had
  already granted and is not a retry spacing. Firmware forces are ≥ 5 ms and
  always give a full T_off. Table and budgets: §3.7.
- **Power-up, brownout and warm resets (rev 5).** U132 POLL_ALLOW is low from
  POR (C_ext discharged, CLR̅ = UI_ALLOW low) and falls ≤ T_PW max 45 ms
  after the last STAT_LD edge of any reset or hang, whatever GPIO24 or U127
  retain; it rises again only at a poll with UI_ALLOW = 1. UI_ALLOW (4.7 k)
  and PANEL_RST (4.7 k) stay as second paths. FORCE therefore holds through
  the whole S31 boot (≫ the 2.06 ms discharge) and the
  first T_off starts from ≤ 1 mV (§2.6.3). A SUP_OK pulse shorter than 2.06 ms
  leaves a residual that shortens the delay from the return, not from the ARMING release (IL9 A2) (T_off(0.1/0.2/0.3 V) =
  0.373/0.282/0.187 s); §3.2 covers every residual down to T_off = 0 as a
  fault variant. The SUP_OK release delay is [verify] (TPS3430/supervisor
  datasheet at apply).
- The TRIP release with the branch off takes ≤ 20 ms. The filtered rest is
  ≤ 444 mA (legal) and 536 mA (stress), both below the release min of 540 mA,
  so the clear is never blocked.

### 2.5 Panel/radar interlock and the physical LED shutoff

E wiring: BL_EN = GPIO23 (on/off) and BL_PWM = GPIO22 (dimming). The existing
AND3 output BL_EN_out = BL_EN ∧ WDO has a spare input (SHED̅ was dropped by
Q-W5). **BL_EN_out = BL_EN ∧ WDO ∧ BL_PERMIT.** The DU8 latch CLK stays on the
raw BL_EN↑, so the ≤ 20 µs re-arm pulse still works with BL_PERMIT = 0.

**Physical shutoff path (rev 3).** **TPS61169 CTRL = BL_PWM ∧ BL_EN_out**
through a new **U130 SN74LVC1G08**. In rev 2 BL_PWM reached CTRL directly,
which left the boost on whenever PWM was high; that gap is closed.
- CTRL is the TPS61169's only enable (TI SNVSA40B §7.3/§7.4; 300 kΩ internal
  pull-down). CTRL low removes the LED current reference at once (PWM dimming
  chops the reference), so the LED current falls within the loop response;
  the device shuts down after t_SD 2.5 ms low. The part that removes the LED
  current is **the TPS61169 itself, commanded through U130**.
- With the boost off, the DC path V_BR → inductor → diode → LED string stays.
  It carries no current as long as the string's low-current V_F exceeds V_BR
  max 3.5 V [verify the Newhaven backlight V_F at 10 µA; the string is ≥ 2
  white LEDs in series per E]. Flag F-R3-1.
- The same BL_EN_out drives the **U94 store boost EN**, so the store stops
  feeding V_BR too.
- **What it blocks:** the LED string (CTRL) and the store boost (EN). The panel
  logic, the RGB interface and the touch controller are non-branch REST loads
  on VBUCK and are **not** gated. The interlock therefore earns **zero line-VA credit**.
  The normal 3.25 VA bound from 1 s still relies on FW-RADAR-VA
  ordering. **Q-R18 ruled (#8 7681802664):** an S31 ordering error is a single
  fault, judged against the single-fault limits (≤ 5.1 VA from 1 s, ≤ 17 VA in
  the first second); IL3 scores it (§3.3).

**BL_PERMIT node:**
- 10 k pull-up to V_SYS;
- **47 k pull-down** (an open pull-up fails dark; rev 2 used 1 M);
- **Q99 BSS138, gate = U124 Q** (replaces D96 BAT54WS + 470 Ω): any latch set
  or force pulls the permit low;
- a companion STM32L431 FT open-drain pin with internal pulls off. Not SWD,
  not PA11/PA12, not PC3; chosen at schematic.

Levels (V_SYS 3.200–3.533 V; R96 drop gives 3.176 V min):
- **High:** 3.176 × 47/(47 + 10) − 6.65 µA × 8.25 k = **≥ 2.56 V**, above
  LVC V_IH 2.0 V. Upward leakage budget 6.65 µA = LVC1G11 I_I 5 µA + HC165
  1 µA + STM32 FT 0.15 µA [verify each]. With an unpowered companion FT pin at
  20 µA [verify DS11453 injection]: ≥ 2.40 V.
- **Low via Q99:** 0.35 mA × R_DS(on) ≤ 10 Ω ≈ **3.5 mV**.
- **Low via the companion pin:** ≤ 0.4 V at 0.35 mA.
- **Floating (pull-up open):** 47 k to GND with ≤ 6.65 µA leakage = **≤ 0.31 V**,
  below V_IL 0.8 V: fail-dark.
- **A121 ENABLE:** 100 k pull-down. V_IL ≤ 0.10 × VIO = 0.18 V, and I_IL
  < 1 µA gives ≤ 0.1 V (A121 datasheet v1.1, ENABLE F10).

**Permit truth table (deterministic across reset, power-up and hang):**

| Condition | Companion pin | U124 Q | BL_PERMIT | BL_EN_out | CTRL / U94 EN | Note |
|---|---|---|---|---|---|---|
| V_SYS off | — | — | 0 | 0 | 0 | |
| Power-up, SUP_OK low or T_off running | any | 1 | 0 | 0 | 0 | the latch is forced |
| S31 in reset (any class: WDO, BOD, software, panic, WDT) | any | 1 (POLL_ALLOW low ≤ 45 ms after the last poll; PANEL_RST_out second path) | 0 | 0 | 0 | BL_EN pull-down; PANEL_RST 4.7 k; §2.6.3 (rev 5) |
| PANEL_RST low (boot until the confirmed write; lock-write fallback; panel re-init) | any | 1 | 0 | 0 | 0 | rev 4 |
| S31 hung (polls stopped; WDO later) | any | 1 | 0 | 0 | 0 | POLL_ALLOW ≤ 45 ms (rev 5); WDO in BL_EN_out and in FORCE |
| RADAR_EN low (island and companion unpowered) | high-Z | 0 | 1 | BL_EN | BL_EN ∧ PWM | normal dark-radar state |
| Companion in reset (NRST low) | high-Z | 0 | 1 | BL_EN | BL_EN ∧ PWM | A121 off by the ENABLE pull-down |
| Companion running, radar not in LP | low | 0 | 0 | 0 | 0 | asserted before A121 ENABLE |
| Companion running, LP confirmed | high-Z | 0 | 1 | BL_EN | BL_EN ∧ PWM | |
| Companion hung, pin low | low | 0 | 0 | 0 | 0 | fail-dark; FW-RADAR-EN recovery |
| Companion hung, pin released, A121 active | high-Z | 0 | 1 | BL_EN | BL_EN ∧ PWM | **not gated**: FW-RADAR-VA (unconfirmed → RADAR_EN low); IL3 bounds the error |
| OC trip | any | 1 | 0 | 0 | 0 | the LED is gated before U90 opens (3 ms) |
| UI_ALLOW low (FW-UI-LOCK) | any | 1 | 0 | 0 | 0 | |
| Pull-up open | any | any | 0 (47 k) | 0 | 0 | fail-dark, detectable (byte 2 bit 1) |
| Q99 open | any | 1 | as the companion | BL_EN | BL_EN ∧ PWM | detected: byte 2 OC_OK = 0 with BL_PERMIT = 1 → firmware drops BL_EN; U90 is still off (U121) |
| Q99 short (D–S) | any | any | 0 | 0 | 0 | fail-dark |
| U130 output stuck high | any | any | any | any | 1 | LED follows the branch supply only: U90 off by U121 on a trip, store boost off by BL_EN_out; P-OC8 |

### 2.6 UI_ALLOW, STARVE_CLR̅, reset classes and FW-UI-LOCK rev 7

#### 2.6.1 U127 and the lock write

- **Pin.** E has **0 spare GPIO** (GPIO43 is DCX, GPIO37 a reserved strap,
  §14.7; rev 7 swaps DCX to GPIO2 and STAT_LD to GPIO43, §2.6.3). **U127
  PCA9536DGKR on the existing MCU I²C at 0x41**: P0 = UI_ALLOW (4.7 k
  pull-down), **P1 = STARVE_CLR̅** (10 k pull-up), **P2 = CLR_ARM** (rev 7,
  4.7 k pull-down: the clear is inhibited by default) and **P3 =
  TRIP_SEEN_CLR̅** (rev 7, 10 k pull-up). All four pins are used.
- **Q-R19 ruled (#8 7681802664): U127 accepted, subject to the address map and
  a fail-safe power-up default.**
  - **Address map** (MCU I²C): FT5426G 0x38, **U127 PCA9536 0x41** (fixed),
    SHT45 0x44, OPT3001 0x45–0x47 (all three reserved), companion 0x52. No
    collision. To record in parts §14.7.
  - **Fail-safe power-up default = locked.** The PCA9536 powers up with all
    I/O as inputs. UI_ALLOW has a **4.7 k pull-down**, so at power-up FORCE = 1:
    the latch is forced, U90 is off and BRANCH_ON′ = 0 (radar off) until
    firmware drives P0 high. Lead confirmed this locked, dark default.
  - **Pull-down value, verified** against TI SCPS125H (rev H, March 2022),
    §6.5 and §8.3, read 2026-12-13: input-mode P-port pull-up 100 kΩ typical,
    guaranteed I_IL ≤ 100 µA at V_I = GND. A 10 k pull-down gives 1.0 V worst
    case (above LVC1G10 V_IL 0.8 V) and fails; **4.7 k gives ≤ 0.47 V**.
    Driven high: V_OH ≥ 2.6 V at 8 mA; load 0.70 mA (≈ 2.3 mW, inside the
    5 mW plan-parts allowance in the model rest).
  - **POR errata (SCPS125H §10.1).** U127 can miss its POR if V_CC ramps
    outside Figure 10-1; the port state is then undefined. Stuck low is
    fail-dark; stuck high is now also fail-dark through PANEL_RST (§2.6.3,
    §2.8). Gate 2b: check the 3.3 V ramp against Figure 10-1 [verify].
- **I²C bound.** A one-byte output-register write is ≈ 73 µs at 400 kHz. On a
  NACK: 3 attempts, then bus recovery (9 SCL + STOP), then 3 more. The effect
  is **≤ T_LOCK_W 12 ms** after the deciding poll; the PCA9536 output is valid
  ≤ 200 ns after the ACK.
- **Confirmed write (rev 4).** A write is confirmed only by the input register
  **and** byte 2 bit 3 from a 165 poll that **started after** the write ACK. A
  NACK, a timeout, a mismatch or a read-back from a poll that started before
  the ACK is **not** a confirmed write.
- **Fallback on an unconfirmed lock write (rev 4):** PANEL_RST low (U126 forces
  the latch through PANEL_RST_out, independent of U127), BL_EN low, UI_LOCK_FAIL
  to HA, the write repeated every poll. PANEL_RST is released only after a
  confirmed write. The panel is held in reset meanwhile (dark; re-init after
  release). This replaces rev 3's "BL_EN low and the hardware T_off retry", so
  a failed lock write no longer falls back to the no-lock retry rows.

#### 2.6.2 FW-UI-LOCK rev 8 state machine

Polls every 10 ms; "valid poll" per DU8; a confirmed write per §2.6.1.

| State | Entry | UI_ALLOW | Exit |
|---|---|---|---|
| BOOT | any reset (§2.6.3) | 0 (pull-down or retained; POLL_ALLOW low ≤ 45 ms after reset assertion forces the latch) | app boot order (§2.6.3): write UI_ALLOW = 0 before any poll, confirm it with the first valid poll, release PANEL_RST; then **cold (POR)** → ARMING once (the immediate trial, no touch); **warm, RTC LOCKED** → LOCKED (hold-off and counter continue, no trial); **warm, RTC not locked** → ARMING at the next branch request; **RTC CRC invalid and not POR** → LOCKED with counter = 3, `display_fault = branch_not_ready` (UX nit 1) |
| READY | a valid poll in ARMING with OC_OK = 1; **rev 8: CLR_ARM = 0 written and confirmed (P2 = 0 in an input-register read started after the ACK, ≤ 12 ms) before the backlight rises; unconfirmed → fail dark (PANEL_RST low, BL_EN low, UI_LOCK_FAIL)** | 1 | **counted trip** (c): a valid poll with OC_OK = 0, the UI_ALLOW read-back = 1, **TRIP_SEEN (byte 2 bit 5) = 1** (rev 7: the comparator actually fired since ARMING) **and the previous valid poll < T_GAP_CNT 20 ms earlier** (the drop was latched while the branch was enabled, past its ready window and with the poll one-shot live) → LOCKED; a drop after a longer poll gap is a **poll-gap drop** (POLL_ALLOW may have expired, so it is not proof of an over-current): not counted, → **STUCK_OFF** (cause branch_not_ready, the existing timeout path: 30 s hold-off + touch, no doubling), so repeated firmware stalls cannot retry without a hold-off (rev 5, flag F-R5-2); uncounted locks: (a) a DU8 failed retry read-back and (b) the second recurrence of a shed ≤ 1 s after the previous clean read-back (cause low_line); (s) the FW-UI-STARVE caps (cause starve) |
| LOCKED | any lock, STUCK_OFF, power-up | 0 | hold-off expired (continuous SHED = 0 with valid polls for the hold-off, 30 s initially) **and then a touch** → ARMING; with the counter at 4, no exit until a cold power-up (cause retry_limit) |
| ARMING | the release write, confirmed (read back 1); **rev 7: the same write sets CLR_ARM = 1 and pulses TRIP_SEEN_CLR̅** (rev 8: P3 also clears U136 SUPPLY_SEEN); **rev 8: the write is issued only with the Wi-Fi TX cap verified (t_cv valid, §3.3), and T_ARM starts at the write** | 1 | a valid poll with OC_OK = 1 → READY (**writes CLR_ARM = 0**, rev 7; confirmed, rev 8); a valid poll with **SUPPLY_SEEN = 1** → SUPPLY_WAIT (rev 8); **T_ARM 1.35 s** without one → STUCK_OFF (CLR_ARM = 0) |
| STUCK_OFF | ARMING timeout; a poll-gap drop in READY (rev 5); an unwitnessed READY drop (rev 8); SUPPLY_WAIT limits (rev 8) | 0 | **rev 8 carries a cause:** branch_not_ready (ARMING timeout, poll-gap drop, unwitnessed drop, supply not seen back in T_SW_MAX, or a 10-in-10-min run with no witnessed entry) or **low_line** (a 10-in-10-min SUPPLY_WAIT run with at least one witnessed entry, UX B1); **not counted**, no hold-off doubling; next trial at the next 30 s hold-off + touch |
| **SUPPLY_WAIT** (rev 7; entry and exit rev 8) | a valid READY poll with OC_OK = 0, **TRIP_SEEN = 0**, no poll gap and **SUPPLY_SEEN (byte 3) = 1** (witnessed), or SUPPLY_SEEN = 0 with a P3 clear pulse overlapping the interval since the last valid poll (unwitnessed, the shared-P3 rule); a valid ARMING poll with SUPPLY_SEEN = 1. A READY drop with TRIP_SEEN = 0, SUPPLY_SEEN = 0 and no P3 overlap → STUCK_OFF branch_not_ready (nothing explains it) | 0 | uncounted, no hold-off, no cause shown. **Exit (rev 8):** pulse P3 (confirmed); a valid poll **started after the ACK** reads SUPPLY_SEEN = 0 (U136 cannot clear while SUP_AC_OK is low, so 0 proves the supply and AC are back) with MODE = 0 and SHED = 0 → **ARMING automatically** (no touch: this is not a fault lock); with MODE = 0 and SHED = 0 but SUPPLY_SEEN still 1 for **T_SW_MAX 5 s** → STUCK_OFF branch_not_ready; **10 entries in 10 min** → STUCK_OFF (low_line if any entry was witnessed, branch_not_ready if none; UX B1) |

- **T_ARM 1.35 s** ≥ T_off max 1.199 s + U90 t_on 3 ms + 5 polls + the poll
  watchdog 15 ms + one poll for POLL_ALLOW to rise after the release + one
  poll from T_UP to the clocked clear (rev 6) = **1.297 s** (out §3; margin
  53 ms at T_ARM 1.35 s, lead ruling A1; F-R6-4 closed). ARMING is never counted: OC_OK = 0
  during T_off is expected. A fault that trips again faster than a poll after
  the clear also lands in STUCK_OFF (fail-dark, not counted). Rev 5 removes
  FW-RADAR-EN-HOLD from ARMING (§3.3; EN-HOLD is withdrawn).
- **TRIP_SEEN (rev 7).** With RUN_ON_AC now in FORCE, an AC blip also
  drops OC_OK in READY. U135 SN74LVC1G74 (CLK = TRIP, D = V_SYS, CLR̅ =
  U127 P3 TRIP_SEEN_CLR̅, Q → byte 2 bit 5) records whether the comparator
  fired, so a supply-preset drop is told apart from an over-current and is
  never counted. A U135 fault stuck 0 makes a real trip look like a supply
  drop: it goes to SUPPLY_WAIT, whose auto-ARMING still needs a full T_off
  and the armed clear, and the 10-in-10-min rule then locks it
  (STUCK_OFF). The enable count per 10 min under that fault is ≤ 11, each
  spaced ≥ 0.447 s and each a single-fault VA case already covered (§3.5).
  P-OC8 injects it.
- **UX flag (rev 7, F-R7-1).** After an AC interruption that the hold-up
  rides through, the backlight is off for the interruption and returns
  **≤ T_ARM 1.35 s after AC returns** (auto-ARMING; no touch, no message).
  Rev 6 brought it back at the AC return.
- **SUPPLY_SEEN (rev 8, parts F4).** SUP_OK had no firmware read path, so
  rev 7's "SUP_OK = 1" exit test was not implementable. U136
  SN74LVC1G74 (PRE̅ = SUP_AC_OK, D = CLK = GND, CLR̅ = U127 P3 shared with
  U135, Q → U123 SER) is set by any SUP_OK or RUN_ON_AC low, however short,
  and clears only on a P3 pulse while SUP_AC_OK is high. It is read as status
  byte 3 (§2.7). An AC return (MODE = 1 → 0 with SUPPLY_SEEN = 1) and a
  supervisor-only dip (MODE = 0 throughout, SUPPLY_SEEN = 1) both enter
  SUPPLY_WAIT; IL10 tests them separately. A dip that ends inside a P3 pulse
  can be cleared unseen; the shared-P3 rule (an unexplained drop that
  overlaps a P3 pulse goes to SUPPLY_WAIT, not to branch_not_ready) covers
  it, and the SUPPLY_WAIT exit still needs SUPPLY_SEEN = 0 after a fresh P3.
- **Supply return and the screen (rev 8, UX B2).** At SUPPLY_WAIT entry
  firmware records whether the screen was awake and its sleep deadline
  t_sleep. The branch always re-ARMs after the return (it powers the radar).
  At READY the backlight rises **only if the screen was awake at entry and
  now < t_sleep** (the sleep timeout keeps counting through the dark time);
  the screen returns on the same screen with edits kept. Otherwise the
  backlight stays dark, the session ends, and the next wake goes to Home. An
  AC return alone never lights the screen.
- **Touches while dark (rev 8, UX nit; ux-wake-buffer v1.9 §6.1.5 @ b62ba4e).**
  Touches during SUPPLY_WAIT and the automatic ARMING are discarded; the
  screen returns on the same screen with edits kept if the session is live,
  otherwise on Home. Recorded for contract DU8.
- **CLR_ARM confirmation (rev 8, parts F2).** At the first valid OC_OK = 1
  poll in ARMING firmware writes CLR_ARM = 0 and confirms P2 = 0 from a
  PCA9536 input-register read that starts after the ACK (≤ T_LOCK_W 12 ms).
  The backlight may rise only after that. An unconfirmed write fails dark
  (PANEL_RST low → FORCE, BL_EN low, UI_LOCK_FAIL). No second clear can
  occur inside the 12 ms: it would need T_UP, which needs ≥ 0.447 s of
  T_off after a trip. The read overlaps the first-frame render, so T_ARM and
  its 53 ms margin are unchanged.
- **Lock counter (counter ruling #8 7682909049).**
  - Kept **per lock episode in RTC** with a CRC. An episode starts at the
    first counted trip.
  - **Only READY read-back trips (c) count.** STUCK_OFF and ARMING timeouts
    never count; low_line (a/b) and starve (s) locks do not count either,
    since they have their own bounds (DU8 per shed, the STARVE cap) [UX/lead
    to confirm; flag F-R4-6].
  - **Reset:** after **10 continuous minutes in READY with no READY trip**.
    A screen sleep does not reset the counter; the 10 min restarts at the next
    READY.
  - **4 trips** → LOCKED until a cold power-up, `display_fault = retry_limit`,
    an immediate HA repair. Heating is unaffected.
  - **Abnormal warm resets** (panic, any WDT, BOD, WDO) with the RTC record
    showing ARMING or READY at the reset count as one trip in the episode;
    `esp_restart` (OTA, configuration) does not. This keeps the earlier
    ruling ("a warm reset counts against the 4-re-enable cap") for resets
    that can be fault-induced, so a reset loop under a display fault stays
    capped at 4 enables per episode, the assumption behind the §3.5 "with the
    lock" rows [lead to confirm; flag F-R4-5].
  - A warm reset never gets the immediate trial (lead ruling). The
    hold-off is not kept across a POR (UX condition 5).
  - **Enable counts (rev 5, parts finding 4).** Two different counts, kept
    apart: (i) **firmware alive:** ≤ 4 READY enables that trip per lock
    episode (the 4th → retry_limit); (ii) **firmware hung with the poll timer
    still running** (single fault): the hardware retries at the trip-origin
    stress spacing 0.4480 s give **5 enable opportunities** in WDO max 1.84 s
    (1 + floor(1.84 / 0.4480)); rev 4's "4" used the nominal spacing and is
    withdrawn. **Rev 7 (CLR_ARM):** a hang in **READY** sees **≤ 1** enable
    (the one already granted; CLR_ARM = 0, so no clock edge can clear), and
    only a hang inside **ARMING** (CLR_ARM = 1, ≤ T_ARM) can see the 5
    opportunities. P-OC4 (vi) and DU6 use these two numbers. If the hang stops the polls, U132 forces the latch ≤ 45 ms
    later and, with the rev 6 clocked clear, the hang sees **no re-enable**.
    With the polls running, each enable is ledgered by the poll task
    (FW-POLL-LEDGER), so rev 6 replaces the rev 5 DU6 hang allowance
    (0.2223 J) with the 61 ms RST charge; P-OC4 (vi) measures ≤ 5 and 0
    (§3.6, §3.7, §5).
- **Hold-off.** 30 s; a counted trip within 2 s of a trial doubles it (cap
  1 h); it resets to 30 s after 10 min unlocked (UX condition 6).
- **ARMING and touch (UX item 5).** Touches while LOCKED are discarded and do
  not extend the hold-off. The first touch after the hold-off starts ARMING
  and does nothing else; touches during ARMING are discarded and do not
  restart it. The backlight comes up only at READY, after a valid VBR_OK = 1
  (DU5), on a fully rendered Home frame. **DU8 records this path (≤ T_ARM
  1.35 s + one frame) as the labelled exception to the ≤ 300 ms dark-touch
  target.**
- **While locked:** the latch is forced, U90 is off independent of SHED;
  BRANCH_ON′ = 0, so U117 clears (radar off, presence "unknown"); the panel is
  dark; **thermostat control is unaffected**; DU8 re-arms continue with the
  branch off.
- **Causes and HA (UX item 4; ux-wake-buffer v1.5 §6.1.1 @ dc8a2ac).**
  `display_state = locked`, presence `unknown`, one `display_fault` sensor:

| display_fault cause | Firmware event | Lock rule | HA |
|---|---|---|---|
| low_line | UI_SHED_PERSIST | (a), (b) | per §6.1.1; repair if locked > 10 min |
| display_overcurrent | UI_OC_FAULT | (c), counted | repair (UX condition 4) |
| branch_not_ready | UI_BR_NOT_READY | STUCK_OFF, not counted | repair on the 2nd STUCK_OFF in a row or > 10 min; after a later successful trial, the (c) power-fault alert |
| starve | UI_BRANCH_FAULT (starve) | (s) | info "Screen was off · power supply was weak"; ≥ 3 in 24 h escalates to the alert and a repair |
| retry_limit | UI_BRANCH_FAULT (retry_limit) | 4th counted trip | immediate repair; locked until a cold power-up ("off for at least 10 s", §2.6.5) |

  UI_LOCK_FAIL (an unconfirmed lock write, §2.6.1) is a separate diagnostic,
  not a `display_fault` cause, with the repair "have the thermostat checked".
  After an unlock the cause message is shown once (UX condition 2).
- **UX impact (flag to UX, unchanged).** In a genuinely weak line with no
  fault (baseline 17.5 VAC corners), rules (a) and (b) can lock the display
  with a 30 s hold-off; heating is already XC_BLOCKED_INH there in the
  baseline.

#### 2.6.3 Reset classes (rev 4 parts finding 2; rev 5 parts finding 2; rev 6 parts finding 2; rev 7 parts finding 2)

**Rev 7: supply return and the armed clear (parts #8 7688104373 finding 2).**
The rev 6 return found a path the rev 6 IL9 model did not have: with U124
already clear (READY) and AC lost, RUN_ON_AC low only gated U121, so at AC
return U90 EN rose with no poll edge and no T_off. Rev 7 closes it
structurally with two terms (§2.4): **FORCE includes RUN_ON_AC** (U134A,
SUP_AC_OK = SUP_OK ∧ RUN_ON_AC), so every supply or AC loss presets the
latch and the return starts a full T_off; and **D = NOR(OC_OK, T_UP ∧
CLR_ARM)** (U134B), so no clock edge can clear unless the app has armed the
clear in ARMING. After an AC return the branch therefore needs, in order, a
full T_off, a poll edge and CLR_ARM = 1. **Out §3 IL9 rev 7 model**
(families, rev 6 → rev 7 fresh enables after the event: see the table
below and out §3) adds the reviewer's family A (READY, latch clear, AC lost
for 1–200 ms and returned at every poll phase), B (reset at a clear, the
rev 6 family), C (AC loss across a reset), A0 (SUP_OK dips) and the
sensitivity families D1/D2 (ROM edges on STAT_LD or BL_EN). The intended
path A1 (AC back, ARMING written) re-enables no earlier than T_off after
the return.

**STAT_LD pin (lead ruling).** STAT_LD moves from GPIO2 to **GPIO43** (a
high-power GPIO with no strap, USB or flash function in the E map) and
**DCX moves to GPIO2**. DCX is a write-only panel init line: a ROM or
bootloader glitch on it is harmless because the panel is in reset
(PANEL_RST low) until the app releases it. No new pin. **Rev 8, lead ruling #8 7690907755:** P-OC8 pin-quiet
qualification (no edge from power-up through ROM and the bootloader to the
first app poll, on every reset class) is **mandatory and release-blocking**
for GPIO43 (STAT_LD), GPIO23 (BL_EN) and U127 P2 (CLR_ARM). A pin that fails
is moved or the circuit redesigned before freeze; F-R6-3 and F-R7-3 are
closed into this ruling.

**Rev 6: reset to confirmed lock with no fresh enable.** The rev 5 return
showed a race: in ARMING (UI_ALLOW = 1, POLL_ALLOW = 1, SHED clear) a
no-WDO reset can keep PANEL_RST high, and if T_UP crossed after reset
assertion but before U132 timed out, the level clear (CLR̅ = ¬(T_UP ∧ PRE̅))
cleared U124 and U90 newly enabled. Rev 6 removes the level clear (§2.4):
**U124 clears only at a STAT_LD poll edge**. The path from reset assertion
is therefore:
1. Reset assertion: the S31 stops; no poll strobe follows. GPIO43 is
   retained or released to its 10 k pull-up, a rising edge that neither
   clocks U124 (U133 output falls) nor triggers U132 (A̅ triggers on a
   falling edge).
2. ≤ T_PW max 45 ms after the last pre-reset poll edge: POLL_ALLOW falls,
   FORCE = 1, PRE̅ = 0: the latch is set (if it was clear), the LED is off
   ≤ 1 ms later, U90 EN low ≤ 3 ms later and the radar island off
   ≤ T_OFF_HW 1 ms after EN: **≤ 49 ms from reset assertion** (rev 5 said
   46 ms for the radar; corrected).
3. ROM and bootloader: no GPIO43 edge ([verify]; P-OC8 and IL9 stop).
4. App, before its first poll: UI_ALLOW = 0 (U132 CLR̅ low) and PANEL_RST
   driven low, so FORCE has two terms high at the first clock edge, and the
   clock is ignored (PRE̅ low).
5. The confirmed lock (first valid poll, §2.6.1), then the FSM.
Between 1 and 4 the latch can only be set, never cleared. **Out §3 IL9
logic model:** 33810 runs per architecture (last poll 0–14.5 ms before the
reset, pad retained or released, t_w 25 / 33 / 45 ms, T_UP crossing −20 …
+60 ms in 0.5 ms steps, TRIP none or released at −5 / 2 / 10 / 20 ms):
rev 5 level clear **16836 of 33810 runs with a fresh enable after reset assertion**
(the reviewer's race), **rev 6 clocked clear 0**. An enable granted by the
last pre-reset poll is not fresh and ends by step 2. U132 timing no longer
decides whether a fresh enable can happen; it bounds only how long a
pre-reset enable lasts (P-OC8 qualifies t_w 25–45 ms).

**Rev 5: no reliance on GPIO24.** Rev 4 relied on every S31 system reset
returning GPIO24 (PANEL_RST) to an input so its pull-down forces the latch.
The reviewer asked for proof from the S31 datasheet or TRM. **I could not
prove it** from the S31 documents in hand (no per-reset-class scope table
for the IO MUX / GPIO matrix was found, and the pad's default pull at reset
is unverified, F-R4-4). Rev 5 therefore adds the hardware pre-reset inhibit
the reviewer offered and scores IL9 from **reset assertion**.

**Hardware (rev 5).** U132 **SN74LVC1G123DCUR** retriggerable monostable,
the "poll one-shot":
- A̅ = STAT_LD (S31 GPIO43, the existing 165 SH/LD̅ line, 10 k pull-up; it
  idles high and pulses low once per 10 ms poll); B = V_SYS; CLR̅ = UI_ALLOW
  (U127 P0, 4.7 k pull-down); Q = **POLL_ALLOW**.
- R_ext 330 k, C_ext **C98 100 nF C0G**: t_w **25–45 ms** [verify K and the
  R_ext range in the SN74LVC1G123 datasheet; the model uses 25 / 33 / 45 ms].
- **FORCE = ¬(SUP_OK ∧ PANEL_RST_out ∧ POLL_ALLOW)** (U126 NAND3; UI_ALLOW
  now reaches FORCE through U132 CLR̅, which drops Q at once).
- **Any reset stops the polls.** No poll runs from reset assertion until the
  app's first poll (boot order below), so POLL_ALLOW falls **≤ T_PW max
  45 ms after the last poll**, which is no later than reset assertion. Then
  the latch is forced: Q99 drops BL_PERMIT, CTRL and U94 EN fall and the LED
  current is gone **≤ 1 ms** later (TPS61169 CTRL, SNVSA40B), U90 EN falls
  ≤ 3 ms later (U121), and BRANCH_ON′ = 0 clears U117 (radar island off
  ≤ 1 ms after EN). **IL9 bound: LED off ≤ 46 ms, U90 EN low ≤ 48 ms,
  radar island off ≤ 49 ms from reset assertion** on every reset class,
  whatever GPIO24, GPIO23 (BL_EN), RADAR_EN or U127 retain; **no fresh U90
  enable until the app's first poll** (rev 6 clocked clear).
- **The ≤ 45 ms window** continues the pre-reset legal state (the S31 radio
  stops at reset); it is not a new enable, so it adds no VA case. A hung S31
  (no reset) is the same: polls stop, POLL_ALLOW falls ≤ 45 ms later.
- **No spurious retrigger.** The '123 also triggers on a CLR̅ rising edge
  with A̅ low and B high; STAT_LD idles high, so a UI_ALLOW release between
  polls does not trigger (a release during a poll's low pulse is a normal
  trigger). POLL_ALLOW rises only at a poll with UI_ALLOW = 1, so an unlock
  takes one more poll, and the clocked clear one more (T_ARM 1.35 s from rev 7
  ≥ 1.297 s, rev 6).
- **No ROM/boot retrigger (rev 6 dependency).** [verify] the S31 ROM and the
  second-stage bootloader do not drive GPIO43 (not a strap, UART0, USB or
  flash pin in the E map). With the clocked clear a ROM edge matters twice:
  it would retrigger U132 and clock U124 while UI_ALLOW and PANEL_RST are
  retained (out §3 sensitivity: ROM edges at 5 / 20 / 40 ms give
  22956 of 33810 runs with a fresh enable). P-OC8 scopes GPIO43 from reset assertion to the
  first app poll on every reset class; any edge is a stop, and the fix is
  to move STAT_LD to a pin the ROM leaves alone. Rev 7 already moved it
  from GPIO2 to GPIO43 (lead ruling; DCX takes GPIO2).
- **PANEL_RST pull-down 4.7 k** (lead ruling; rev 4's 10 k superseded):
  ≤ 0.31 V against a ≈ 45 k pad pull-up [verify S31], +2.66 mW while driven
  high (in P_ADD 7.5 mW, §3.3). It is now a second path, not load-bearing.
  The parts §14.7 row 24 "10 k" is corrected at apply.

**Firmware rules (rev 5 boot order).**
1. A **bootloader hook** drives PANEL_RST, BL_EN and RADAR_EN low before
   anything else (defence in depth; the hardware does not depend on it).
2. **App, before any 165 poll:** write UI_ALLOW = 0 (U132 CLR̅ low, so no
   later poll can raise POLL_ALLOW) and read the reset reason and the RTC
   record (CRC).
3. **First valid poll:** confirms the write (input register and byte 2 bit 3
   from a poll that started after the ACK, §2.6.1). An unconfirmed write
   keeps PANEL_RST actively driven low (the app owns the pin by then, so no
   reset-scope question), raises UI_LOCK_FAIL, and polling continues for
   heating with the branch forced through PANEL_RST_out.
4. Release PANEL_RST, then the FSM decides (BOOT row).
- No `gpio_hold` on PANEL_RST, BL_EN, RADAR_EN or the I²C pins; **no deep
  sleep**; **CPU-only resets are not used** (every WDT stage configured for
  a system reset) [verify IDF `esp_restart` is a system reset on the S31].
- PANEL_RST pulses (panel re-init) are **≥ 5 ms**, so they always start a
  full T_off. Coupling (flag F-R4-3): a run-time panel re-init forces the
  branch off, so the display is dark for ≤ T_ARM 1.35 s and goes through
  ARMING.
- **HA gets the reset reason** at each boot. Abnormal warm resets are
  counted (§2.6.2). Deliberate restarts (`esp_restart` for OTA or
  configuration) are not issued inside a DU1 session and are not counted.

| Reset class | From reset assertion | U127 | Branch / LED / store boost / radar | Counter (§2.6.2) |
|---|---|---|---|---|
| V_SYS POR (cold) | SUP_OK low forces at once; U132 Q low from POR | POR: inputs, 4.7 k → UI_ALLOW 0 | off until the confirmed write | new episode; one immediate trial |
| S31 brownout (BOD) | polls stop: POLL_ALLOW low ≤ 45 ms (PANEL_RST low if the pad releases: not credited); no clock | may retain P0 [verify SCPS125H V_POR] | off ≤ 48 ms (radar ≤ 49 ms); no fresh enable | abnormal: counts if ARMING/READY |
| TPS3430 WDO | WDO low: PANEL_RST_out low at once; polls already stopped | retained | off ≤ 3 ms of WDO (≤ 48 ms of the last poll) | abnormal: counts if ARMING/READY |
| System resets: software (`esp_restart`), panic, IWDT, TWDT, MWDT, RTC-WDT | polls stop: POLL_ALLOW low ≤ 45 ms; no clock | retained | off ≤ 48 ms (radar ≤ 49 ms); no fresh enable | panic/WDT count; `esp_restart` does not |
| S31 hang without a reset (until WDO) | polls stop: POLL_ALLOW low ≤ 45 ms; no clock, so no re-enable (rev 6) | retained | off ≤ 48 ms (radar ≤ 49 ms) | — |
| Deep-sleep wake | not used (firmware rule); would also stop polls | — | — | — |
| CPU-only reset | not used (WDT configured for system reset); would also stop polls | — | — | — |

RTC CRC invalid without a POR reason: LOCKED with counter = 3 (one trial
left; flag F-R4-7) and `display_fault = branch_not_ready` (UX nit 1, apply
time). Bench: IL9 (each class, from reset assertion), IL5 F4 and IL7.

#### 2.6.4 FW-UI-STARVE rev 7 (rev 4 parts finding 3, UX item 3; rev 5, rev 6 and rev 7 parts finding 3)

U131 VBR_LOW_SEEN (SN74LVC1G74: PRE̅ = VBR_OK, CLR̅ = STARVE_CLR̅, D = CLK =
GND, Q → byte 2 bit 4) latches any store draw (VBR_OK low) since the last
clear, however short. The store feeds V_BR only while V_BR is below the boost
set point (3.106 V), i.e. exactly while VBR_OK is low. Ledgers in RTC with a
CRC, per DU1 session; inactive outside DU1, where the DU6 reserve does not
exist. (Rev 3 charged every bit-4 poll and would have nuisance-locked in
legal DU1 radio; rev 4 fixed that and is the base here.)

1. **Clear only after a 1, serialised (rev 5).** STARVE_CLR̅ is pulsed only
   after a snapshot that read bit 4 = 1; its completion c_k (≤ 12 ms, S31
   timestamp after the I²C ACK) is recorded, and **the next snapshot is not
   taken before c_k**: s_(k+1) = max(s_k + poll period, c_k). Rev 4 IL5 could
   apply a 12 ms clear after the next 10 ms snapshot; the order is now fixed
   and IL5 processes events in time order. The longest poll gap stays
   ≤ 15 ms < T_GAP_CNT 20 ms < U132 t_w min 25 ms.
2. **Charge span** (as rev 4): c_k − (c_(k−1) if the previous snapshot read
   1, else s_(k−1)); ≤ 15 + 12 = 27 ms. Every instant since the last
   effective clear is in some charged span.
3. **Ledgers (rev 5).** Every charged span goes to exactly one ledger; the sum
   of the ledgers is ≥ the true draw at every snapshot (the IL5 invariant).
   - **DU8 ledger of shed j** if SHED = 1 at either bounding snapshot. **Mixed
     spans** (SHED 0 → 1 or 1 → 0 between the snapshots) are charged **in
     full** to that shed **at both boundaries** (rev 6), so the per-shed bound
     grows by two spans: (0.816 s + 2 × 27 ms) × P_LED = **105.12 mJ** (§3.6;
     the 2 ms post-clear recovery lies inside the fall-side span). SHED is
     held ≥ 0.211 s (FW-DU8-GAP), so every shed is seen by a poll.
   - **BL-OFF** if BL_EN is low at both snapshots and there is no BL_EN edge
     in the span (no LED, no draw).
   - **LEGAL-RF ledger (capped):** a span that overlaps a scheduled DU3/DU9
     radio block or an S31-paced frame, each extended by T_REC_RF 20 ms [E], is
     charged in full to a per-session RF ledger while it stays ≤ **RF_CAP
     100 ms**; once full, such spans go to STARVE. Rev 4 excused them
     uncounted; recurring in-window droops are now bounded per session
     whatever their count or their correlation with the schedule.
   - **RST ledger:** at the first poll after any warm reset with bit 4 = 1,
     charge **T_RST_CHG 61 ms** = U132 t_w max 45 + LED off 1 + poll watchdog
     15 ms (the draw can last at most until U132 forces the latch and Q99 drops
     CTRL). The first **2** per DU1 session go to the RST ledger, later ones to
     STARVE. **A poll after a gap > T_GAP_CNT 20 ms with no reset (a resumed
     task) is charged the same 61 ms** (rev 6; FW-POLL-LEDGER, §3.6). An RTC
     CRC failure in DU1 sets STARVE to the cap (fail-dark;
     `display_fault = branch_not_ready`, UX nit 1).
   - **STARVE** otherwise, including spill from the RF and RST ledgers.
4. **Cap.** STARVE ≥ 50 ms → BL_EN low at that poll, LOCKED (cause starve).
5. **Supply recovery and resets.** The ledgers are not reset by a supply
   recovery, an unlock, a lock-episode reset or a warm reset; only a new DU1
   session (screen asleep, then a new crossing) starts them at zero [UX to
   confirm the consequence: a second starve lock in one session stays locked
   until the screen sleeps; flag F-R5-4].

**FW-POLL-LEDGER rev 7: commit before the strobe (parts #8 7688104373
finding 3).** Rev 6 booked a stall's charge when the ledger task processed
the snapshot. The reviewer showed a late poll strobe renewing POLL_ALLOW
(and so the permit) before its debit existed: if a second stall or a reset
followed the strobe, the debit was never booked. Rev 7 fixes the order
structurally:
1. Before it pulses STAT_LD, the ledger task checks the time since the
   previous strobe. If it is **> T_GAP_PRV 15 ms** (longer than the legal
   10/15 ms poll cadence), it first **commits T_RST_CHG 61 ms to the RTC
   ledger** (RST, or STARVE once 2 are used; CRC updated), and only then
   issues the strobe. The commit is a store to RTC RAM (µs) inside the same
   task; no ISR, timer or DMA may strobe STAT_LD (rev 6 rule kept).
2. The pre-commit is **refunded** only when a later valid snapshot reads
   bit 4 = 0 (no store draw happened in that span); otherwise it stays, and
   the stall span itself is not charged again.
3. The first poll after any warm reset with bit 4 = 1 still books T_RST_CHG
   (rev 6); a pre-commit made before the reset is not refunded by the
   reboot.

So **every strobe that can renew the permit after a stall already has its
debit in RTC**, whatever happens between the strobe and its processing. A
second stall after the strobe is covered too: either it is > t_w min
(U132 forces the latch, LED off ≤ t_w + 1 ms after the last strobe, inside
the committed 61 ms), or it is shorter and its own next strobe pre-commits
again. **IL5 F4c** (out §9) sweeps stall 1 g1 20–60 ms (0.5 ms), a second
stall g2 0–60 ms between the strobe and its processing, t_w 25/33/45 ms,
end by a resume or a warm reset, snapshot valid or invalid, and draw
continuous, in stall 1 only, in stall 2 only or none: rev 6 under-books
**7686 of 237168** cases, **rev 7 0**; worst true draw **91 ms** ≤ the
233 ms family term (the reviewer's ≈ 90 ms stall-plus-second-stall case
included).

**FW-POLL-LEDGER rev 8: atomic `poll_strobe()` (parts #8 7690896855
finding 3).** Rev 7 decided "gap > 15 ms" at a check that could run before
the strobe; a stall between that check and the strobe (the reviewer's
check at 10 ms, stall to 44 ms, strobe ≈ 90 ms) could then renew the permit
with no debit. Rev 8 makes the ordering structural:
1. **`poll_strobe()` is the only code that drives GPIO43.** GPIO43 is a
   plain GPIO (no peripheral, timer, ISR or DMA routed to it; code review
   and the P-OC4 (vi) build check it). STAT_LD drives U132 A̅ and U133;
   U132 B is tied to V_SYS and its CLR̅ (UI_ALLOW) can retrigger only while
   A̅ is low, i.e. inside a strobe. **So the U132 one-shot can be renewed
   only by the strobe edge.**
2. `poll_strobe()` runs from IRAM inside one critical section (interrupts
   off on that core) and does, in order: read the systimer; **if the gap
   since the previous edge is > 14.9 ms, write the 61 ms RST debit to RTC
   memory (sequence number + CRC, then a memory barrier)**; drive GPIO43 low
   (W1TC) for ≥ 1 µs, then high; store the edge time.
3. The gap is measured at the edge itself: check-to-edge T_CE ≤ 5 µs
   expected, **≤ 100 µs credited** [verify on the bench, IL5]. An
   uncommitted gap is therefore ≤ 15 ms, and the most it can draw is
   15 + t_w max 45 + 1 = **61 ms = T_RST_CHG**.
A stall can delay the strobe but cannot separate the debit from the edge:
either the gap is booked before the edge or the edge never happens.
**IL5 F4d** (out §9): check age h 0–20 ms, check-to-edge stall g_ce
0–60 ms, a second stall after the edge 0–60 ms, t_w 25/33/45 ms, T_CE 0 /
5 / 100 µs, resume valid or invalid or a warm reset, draw continuous or
none: **8713170 cases; the rev 7 rule under-books 219108 (e.g. h 0, g_ce
45 ms, reset: true draw 91 ms against 61 ms booked); rev 8 under-books 0**;
worst true draw 91 ms, 0 cases above the 233 ms family term. The DU6 terms
are unchanged, so the reserve margin stays **+89.1 mJ (11.4 %)**.

**FW-RADAR-DU1-PACE.** In DU1 the companion runs AWAKE frames only on an S31
FRAME_GO command (kept as a companion command; the rev 4 EN-HOLD set it
belonged to is withdrawn), which S31 issues ≥ 19 ms clear of its radio blocks, so radar sag
falls in the LEGAL-RF ledger.

**No-nuisance analysis (UX item 3; rev 5 change in bold).**

| Legal scenario | Why it does not starve-lock |
|---|---|
| MI buffered wake (healthy line) | not DU1: STARVE inactive; and BL_EN stays low until a valid VBR_OK = 1 (DU5) |
| Q-B4 charge cap, P-QB4 DU1–DU10 | the cap limits store charging, not V_BR draw; in DU1 CHG_INH holds the charger; outside DU1 STARVE is inactive |
| DU3 / DU9 legal radio and paced radar frames in DU1 | **LEGAL-RF ledger: no lock unless the legal pattern draws from the store for > 100 ms of charged spans in one session** (≈ 4–10 windows). If P-QB4 shows steady in-window draw, this becomes a nuisance lock: flag F-R5-3 (lead and UX) |
| DU8 shed and re-arm | DU8 ledger, its own per-shed budget (mixed spans included) |
| Warm resets | RST ledger: ≤ 2 per DU1 session without a lock |
| DU5 late-ready, DU7 | BL_EN low until a valid VBR_OK = 1: BL-OFF |
| First light (store at 0 V) | BL_EN low until VBR_OK; not DU1 |

**IL5 rev 6 model** (out §9): U131, the serialised polls (10 ms, every third
15 ms) and the ledgers, events in time order, clear completion 0.5 / 6 /
12 ms. Families: **F1** single pulses and trains (1 ms phase steps); **F2**
mixed SHED spans at **both** boundaries (draw from 1 / 5 / 14 / 26 ms before
the SHED rise through the shed and the recovery, ending 2 / 12 / 26 ms after
the SHED fall; asserts the per-shed ledger ≤ D_shed + 2 × 27 ms in every
case); **F3** recurring droops inside legal radio windows, run to the lock;
**F4** 1–3 warm resets per session, with and without a 40 ms draw before
each; **F4b** (reviewer probe) two no-draw resets, then a draw of 10 / 30 /
44.75 / 49 / 60 ms before the third. Each case is also checked against its
family's DU6 term (F1 78 ms; F3 178 ms; F4 and F4b 2 × 61 + 50 + 61 =
233 ms). Result: **6066 cases, 0 with ledgers < true draw at any snapshot,
0 with the true draw above the DU6 term**, max poll gap 15.0 ms. Locks by
family: F1 single pulses 0 of 270, trains 1080 of 1080 (the cap on
unexplained draw); F2 3 / 28 / 110 / 326 of 810 at 1 / 5 / 14 / 26 ms
pre-shed draw (draw outside the spans that SHED bounds is STARVE; worst
STARVE share 64 ms); F3 360 of 360 once LEGAL-RF is full; F4 one or two
resets 0 of 36, with a 40 ms pre-reset draw 18 of 36 and 36 of 36, three
resets 36 of 36 (RST ledger full); F4b 900 of 900 (the third reset's 61 ms
spills to STARVE; worst true draw 90 ms ≤ 233 ms). Every lock is
unexplained draw over the STARVE cap (F-R5-8); no legal no-nuisance case
locks, and IL5 (viii) stays a gate stop (UX #8 7685655547).

**Residuals (flags).** P_LED assumes the LED is the only V_BR load in DU1; a
V_BR-side load fault could draw up to the TPS61021A switch limit (3 A typ
[verify max, SLVSDM0]), outside the O2 fault set and pre-existing (F-R4-2).
F-R4-1 (uncounted in-window draw) is closed by the capped RF ledger.

#### 2.6.5 Cold power-up (UX item 2)

A cold power-up is the POR reset reason (V_SYS below the supervisor). After
the mains goes off, AC_FAIL is detected in ≤ 63 ms, the last gasp (steps 1–4)
runs ≤ 4.2 s on the hold-up cell, and step 5 releases RUN_HOLD so V_SYS
collapses. **An off time ≥ 4.3 s guarantees a cold start** with live firmware;
with hung firmware, WDO (1.84 s) + boot + the last gasp gives ≈ 6.5 s [E]. The
retry_limit repair says **"turn the power off for at least 10 s"**. A shorter
interruption that the hold-up rides through is not a power-up and does not
clear retry_limit.

### 2.7 Status bytes 2 and 3 (third SN74HC165, U123, at the far end of the chain; byte 3 rev 8)

| Bit | Signal | Valid |
|---|---|---|
| 0 | OC_OK | 1 = branch permitted |
| 1 | BL_PERMIT | node level |
| 2 | TRIP | comparator, raw |
| 3 | UI_ALLOW (read-back of the U127 output) | |
| 4 | **VBR_LOW_SEEN** (U131 Q) | 1 = store drew since the last STARVE_CLR̅ |
| 5 | **TRIP_SEEN** (U135 Q, rev 7) | 1 = the comparator fired since the last TRIP_SEEN_CLR̅ (ARMING entry) |
| 6 | 1 (V_SYS) | reference |
| 7 | 0 (GND) | reference |

- U123 is the last stage: its QH feeds the existing chain's SER input end, so
  byte 2 is shifted out **after** the existing 16 bits and **no existing bit
  position moves**. Rev 7: U123 SER is tied to GND. **Rev 8: U123 SER =
  U136 Q (SUPPLY_SEEN)**, and the poll clocks **+8 SCLK** for a **byte 3**
  that shifts in from SER: all eight bits equal SUPPLY_SEEN (a level held
  for the whole shift). Byte 3 must read **0x00 or 0xFF**; a mixed byte
  (SUPPLY_SEEN changed mid-shift, or a chain fault) **invalidates the
  poll**, and the next poll reads it again.

| Byte 3 | Meaning |
|---|---|
| 0x00 | SUPPLY_SEEN = 0: no SUP_OK or RUN_ON_AC low since the last P3 pulse (and SUP_AC_OK is high, since U136 cannot clear while PRE̅ is low) |
| 0xFF | SUPPLY_SEEN = 1: a supply or AC loss occurred since the last P3 pulse, or is in progress |
| other | invalid poll |
- Timing: +8 SCLK on SPI3 (shared with the ADC; clock per the existing HAL
  setting [verify]). SN74HC165 f_max is 5 MHz at V_CC 2 V and higher at 3.3 V
  (TI SCLS116H §6), so the existing clock is within limits. At 1 MHz the
  extra byte costs 8 µs per 10 ms poll.
- The poll period (10 ms), the poll watchdog (15 ms) and the validity rules
  are unchanged. A byte 2 with bit 6 ≠ 1 or bit 7 ≠ 0 invalidates the whole
  poll (stuck chain).

### 2.8 Front-end, latch and lock fault states

| Fault | Fail state | Detection |
|---|---|---|
| U118 stuck high, U119 stuck high, Rb open, C96 open | trips at once: branch off, fail-dark | byte 2 TRIP = 1 at rest; FW-UI-LOCK (c) or STUCK_OFF |
| U118 stuck low, Rt open, C96 short | no trip: back to the pre-O2 state (latent; second fault) | P-OC1 at manufacture |
| U120 stuck high, C_T open | fast retry (T_off ≈ 0, re-enable at the next poll): the T_off = 0 variant, ≤ 4.992 VA | P-OC4 |
| U125 NOR stuck low (D = 0; rev 6) | clears at every poll edge with PRE̅ high: T_off = 0 retry at the poll period (the T_off = 0 variant) | P-OC4; P-OC8 |
| U125 NOR stuck high (D = 1; rev 6) | OFF set at the first poll after any clear: fail-dark | byte 2 OC_OK = 0 with TRIP = 0 → STUCK_OFF |
| U133 stuck high or low / CLK open (rev 6) | no clock: the latch never clears: fail-dark (never a fresh enable) | byte 2 OC_OK = 0 with TRIP = 0 → STUCK_OFF |
| GPIO43 edge during ROM/bootloader (rev 6 dependency; STAT_LD on GPIO43 from rev 7) | U124 clocked and U132 retriggered with UI_ALLOW and PANEL_RST retained: with CLR_ARM also retained 1 (ARMING) a fresh enable before the app is possible (IL9 D1) | P-OC8 / IL9 stop; ROM-quiet [verify] |
| U134A stuck high (SUP_AC_OK = 1; rev 7) | no preset on AC loss: back to the rev 6 behaviour (U121 still removes the branch while RUN_ON_AC is low; the return re-enables without T_off). Latent; second fault for VA (each return is a normal enable) | P-OC8 (AC blip with the branch clear, OC_OK must read 0 after the return) |
| U134A stuck low (rev 7) | FORCE stuck: fail-dark | byte 2 OC_OK = 0, TRIP = 0 → SUPPLY_WAIT → STUCK_OFF after 10 |
| U134B stuck high / CLR_ARM stuck 1 (rev 7) | the clear is armed outside ARMING: the rev 6 behaviour (hardware retries in a READY hang, ≤ 5) | P-OC8; each enable is ledgered (FW-POLL-LEDGER), so DU6 is unchanged (§3.6) |
| U134B stuck low / CLR_ARM stuck 0 (rev 7) | the latch never clears: fail-dark | ARMING timeout → STUCK_OFF |
| U135 TRIP_SEEN stuck 0 (rev 7) | a real trip reads as a supply preset: SUPPLY_WAIT, uncounted; each auto-ARMING still needs a full T_off and the armed clear; > 10 in 10 min → STUCK_OFF | P-OC8 (TRIP_SEEN must read 1 after an injected trip) |
| U135 TRIP_SEEN stuck 1 (rev 7) | every OC_OK drop is counted: an AC blip can reach retry_limit (fail-dark, conservative) | P-OC8 (TRIP_SEEN = 0 after the clear) |
| Q97 short, U120 stuck low, U125 stuck high | stays off: fail-dark | byte 2 OC_OK = 0 with TRIP = 0; STUCK_OFF |
| Q97 open, U129 stuck low | T_off starts from the residual: covered by the T_off = 0 variant | P-OC4 |
| U129 stuck high | C_T held: stays off, fail-dark | STUCK_OFF |
| U124 Q stuck 1 / OC_OK stuck 0 | fail-dark | byte 2 |
| U124 OC_OK stuck 1 | U121 still sees PRE̅: the branch is off while TRIP or FORCE is high, then on at once (T_off = 0 retry) | byte 2 OC_OK = 1 with TRIP = 1; P-OC8 |
| U128 stuck high (PRE̅ = 1) | no set and no PRE̅ gating: pre-O2 (latent; second fault) | P-OC8 |
| U128 stuck low (PRE̅ = 0) | fail-dark | byte 2 OC_OK = 0 |
| U126 stuck high (FORCE) | fail-dark | byte 2 UI_ALLOW = 1 with OC_OK = 0 |
| U126 stuck low | lock, SUP_OK, PANEL_RST_out and POLL_ALLOW forcing lost; trip still works | P-OC8; IL7; IL9 |
| U132 Q stuck high (rev 5) | POLL_ALLOW stuck 1: the reset/hang force falls back to PANEL_RST_out (4.7 k; latent, second fault for a no-WDO reset) | P-OC8 (stop polls, POLL_ALLOW must fall ≤ 45 ms); IL9 |
| U132 Q stuck low (rev 5) | forced: fail-dark | byte 2 OC_OK = 0 with TRIP = 0 → STUCK_OFF |
| U132 t_w short (C98 open, short or low, R_ext drift; rev 5) | POLL_ALLOW drops between polls: nuisance force → poll-gap drops land in STUCK_OFF (fail-dark, not counted) | P-OC8 t_w measurement (25–45 ms) |
| U132 t_w long (rev 5) | the reset/hang force is later than 48 ms (bounded by C98 + R_ext tolerance) | P-OC8 t_w measurement |
| U121 stuck high | U90 EN on regardless: TPS2553 I_OS backstop only (the pre-O2 state; latent) | P-OC8 |
| R96 open | VBUCK loads lose supply: board reset (same class as a buck output-open fault [verify in the §17.2 list]) | — |
| R96 short | no sense: pre-O2 (latent) | P-OC1 |
| Q99 / pull-up faults | §2.5 | byte 2 |
| U127 stuck low | locked: fail-dark | byte 2 bit 3 |
| U127 stuck high | the confirmed write fails: PANEL_RST stays low, so FORCE holds the branch off (fail-dark, panel in reset) | byte 2 bit 3 mismatch; UI_LOCK_FAIL |
| PANEL_RST pull-down open | second path only since rev 5 (U132 carries the reset force); the bootloader hook drives it low; WDO still forces | IL9 |
| U131 stuck low (never sets) | STARVE count lost (latent) | IL5 injection |
| U131 stuck high | STARVE cap in ≤ 4 polls: fail-dark | byte 2 bit 4 |
| U136 SUPPLY_SEEN stuck 1 (rev 8) | every READY drop with TRIP_SEEN = 0 reads as witnessed: SUPPLY_WAIT never sees 0 → STUCK_OFF branch_not_ready after T_SW_MAX 5 s (fail-dark, uncounted) | byte 3 0xFF with MODE = 0 and SHED = 0 for 5 s; P-OC8 |
| U136 SUPPLY_SEEN stuck 0 (rev 8) | a supply preset reads as unwitnessed: STUCK_OFF branch_not_ready (fail-dark, uncounted; the user sees "not ready" for AC blips). Never an extra enable | P-OC8 (AC blip: byte 3 must read 0xFF) |
| U136 PRE̅ open or U123 SER open (rev 8) | floating SER: mixed byte 3 → invalid polls → poll watchdog / STUCK_OFF (fail-dark) | byte 3 validity; P-OC8 |

### 2.9 R96 placement and the downstream rail

R96 sits between the LMR38020 output node, where FB senses VBUCK (regulated
3.391–3.509 V), and every VBUCK load; it is outside the loop.
- Drop: ≤ **24.0 mV** at I_abs 1180 mA (rev 7 at P_ADD 10.2 mW; rev 6 23.9 mV at 1177 mA) (R96 +1.5 %), and 14.2 mV at the
  rail_e V_SYS-min case (0.698 A).
- V_SYS min 3.200 → **3.176 V** using I_abs: +26 mV to P8 3.15 V, and +39 mV
  to the supervisor max 3.137 V.
- The downstream VBUCK min of 3.367 V must be checked against each load's
  minimum input at apply [verify U90, U112, TPS61169].

## 3. Behaviour

### 3.1 No nuisance trip (out §4)

| Case | Filtered peak (τ min) | Margin to 562 mA |
|---|---|---|
| N1 B10: 10 ms 21 dBm burst / 200 ms, TX overshoot 3 ms | 463.4 mA | +21.3 % |
| N2 N1 + U90 enable inrush at I_OS max | 499.1 mA | +12.6 % |
| N3 N2 + radar step 88 mA unthrottled 19 ms at each block | **526.4 mA** | **+6.8 %** |
| N4/N5 DU3 patterns + radar 19 ms + inrush | 496.3 / 485.0 mA | +13.3 / +15.9 % |
| S1 sensitivity: N3 with every throttle settle 19 ms | 552.3 mA | +1.8 % |
| S2/S3 stress: radar at peak continuously (illegal overlap) | 519.0 / 525.2 mA | +8.3 / +7.0 % |

### 3.2 Closed-loop single-fault envelope from 1 s (out §5)

The model runs the filter at τ max 31.7 ms, the trip at its max 623 mA and the
release at its max 598 mA; the level-set latch with T_off min, a clear only
with TRIP low, branch off 3 ms after the set and on at once after the clear;
the radar island on through trips (U117 not credited). Coverage is 24 corners
(17.5–33 VAC, C ±20 %, R_S ±5 %) × 4 phases, 6528 runs, over near / slow
(1.002–1.2 × trip max) / hard (I_OS max) / pulsed / extremal fault shapes.

| Family / variant | Worst VA from 1 s |
|---|---|
| near (no trip, sustained) | 4.825 |
| slow (incl. T_off = 0 and late set) | 4.904 |
| hard (incl. T_off = 0) | 4.993 |
| pulsed | 4.736 |
| extremal (dark rest, I_OS max until the filter reaches the trip max, then held there; rest TX + radar), hold target 0.999 × trip max | **5.081** |
| extremal, hold target 0.998 / 0.995 × trip max | 5.077 / 5.064 |
| late set 10 ms at T_off min (the missed/late-edge model) | ≤ 4.904 |
| *double fault: late set 10 ms + T_off = 0 (not scored)* | *5.296* |

Rev 7 values (P_ADD 10.2 mW). All single-fault rows ≤ 5.1 VA. **Worst 5.081 VA
sampled; bound ≤ 5.09 VA, margin ≥ 10 mVA (F-R7-8).** Rev 6 gave 5.084 VA
(margin 16 mVA, F-R5-5) with a single hold target of 0.9999 × trip max. In
rev 7 that one target trips 5 times on the bang-bang step overshoot and reads
4.154 VA, which is a sampling artefact, not a lower load. Rev 7 therefore
sweeps the hold target (0.995 / 0.998 / 0.999 / 0.9999). The trend
5.064 → 5.077 → 5.081 is monotonic toward the threshold. The bound is the
rev 6 value 5.084 plus the P_ADD increase of 2.7 mW (≤ 4 mVA of line VA),
rounded up to 5.09 VA. P-OC5 carries the extremal shape.
Rev 4 reported the extremal family at 4.783 VA and the worst at 4.992 VA. That
extremal case tripped (it overshot the trip maximum), so it never held the
filtered current at the threshold. In rev 5 the case holds the total sensed
current exactly at the trip maximum, which is the largest sustained load that
never trips, with TX + radar rest. This is a model correction, not a design
change. It must be in P-OC5 (§5). The late-set variant keeps the branch on for
10 ms after the trip, which the level-set latch cannot do (there is no edge);
it is the reviewer's missed-edge case at a nonzero off-time. Combining it with
T_off = 0 needs two independent failures, so it is reported but not scored.
The sustained rework §4 G load (I_OS max held) is no longer reachable.

### 3.3 First second, live normal loads, IL3 and state D (out §6)

The fault is applied from the event: cold start and 0.3/0.5/1.0 s dropouts,
17.5–33 VAC, C +20 %, R_S −5 %, 8 phases, power-up force ignored
(conservative).
- Fault, first second: hard **16.67**, near 16.31, extremal 16.65 VA (all
  ≤ 17); from 1 s ≤ 4.412 VA.
- **Normal (live).** Rest 878 mW = REST_MAX 855 + radar AWAKE average 12.9 +
  plan parts 10.2 mW (rev 5 adds U132; rev 7 adds the CLR_ARM pull-down); new I_OS max inrush; cold and 0.3–5 s returns: first second
  **15.84 ≤ 16** VA, from 1 s **3.175 ≤ 3.25** VA.
- **IL3 (ordering error, single fault per Q-R18).** BL_EN raised with the
  radar in a forbidden state (island at peak 311 mW continuously, its AWAKE
  average replaced), no second fault: first second **16.01 ≤ 17** VA, from 1 s
  **3.669 ≤ 5.1** VA (rev 7 P_ADD 10.2 mW; rev 6 3.664).
- **Normal with the real AWAKE frame train (rev 4).** The same 288 runs ×
  frame phase ψ 0…0.9 s after the event, the island at its full peak 311 mW
  for T_FR 8.02 ms once a second on top of the rest (the AWAKE average not
  credited), the boot quiet not credited (power-up and AC-return enables are
  hardware, not S31-initiated): first second **15.91 ≤ 16** VA, from 1 s **3.203 ≤ 3.25** VA.
- **State D (rev 5, parts finding 1).** Base max(P_CAP, rest with continuous
  RX) = 1300 mW, 21 dBm burst 10 ms / 200 ms at offset δ 0 / 50 / 100 /
  150 ms, new inrush 1611 mW at the U90 enable (1.5 s), 24 corners × 4
  phases, from 1 s. The AWAKE frame is the real envelope: island at 311 mW for
  **T_FR 8.02 ms** at 1 Hz (the 12.9 mW average in the rest is not credited,
  and is not removed while EN is low). **FW-RADAR-EN-HOLD is withdrawn**: the
  reviewer showed it was tied to OC_OK, not to the U90 enable, and its no-ACK
  fallback was unbounded. Rev 5 bounds the frames from the wiring and two
  timing rules, with no hold and no ACK:
  - **Causality (hardware).** U117 CLR̅ = BRANCH_ON′, **the same net as U90
    EN** (§2.1). EN low clears U117 and the island is off ≤ 1 ms later
    (P-RAD4); it can only power up after an EN rise and a fresh RADAR_EN edge.
    No frame current exists between EN fall + 1 ms and the EN rise, and every
    companion POR follows an EN rise. S31 reaches EN only through SHED (the
    DU8 clear) and FORCE (the latch, EN low ≥ T_off min 0.447 s, stress).
  - **FW-RADAR-BOOT-QUIET (companion, new).** From its own POR the companion
    keeps A121 ENABLE low and starts no frame for **8000 LSI cycles** (250 ms
    nominal, **≥ 235.3 ms** at LSI 34 kHz max [verify DS11453]), in Stop 2
    after a ≤ 5 ms run. No state crosses an EN low, so a stale or missed
    command cannot shorten it. The boot load (C_ISL 47 µF [E] to 1.8 V in
    1 ms, 0.30 mJ, plus 5 ms at 9.6 mA) is modelled.
  - **FW-DU8-GAP (S31, new).** The DU8 SHED clear pulse is issued ≥ **211 ms**
    after the first poll that read SHED = 1, so EN is low ≥ 208 ms before a
    DU8 re-enable. The pulse = max(qualification end, detection + 0.211 s);
    qualification ends ≥ detection + 0.100 s, so the pulse moves ≤ 111 ms
    inside the existing 150 ms window: clean recovery stays ≤ 373 ms and
    T_BL_MAX 800 ms is unchanged.
  - **Other enables.** Latch paths (trip, lock FORCE, PANEL_RST_out,
    POLL_ALLOW, boot, WDO) keep EN low ≥ 0.447 s; a force within 2 ms of a
    clear re-enables before any companion POR completes. RUN_ON_AC enables
    (power-up, AC return) are the "normal with the frame train" row above,
    which passes with no quiet credited. A U90 thermal restart happens only
    under a branch fault (single-fault limits). A companion ordering error (no
    quiet) is a single fault (Q-R18), bounded by IL3.

| Case (out §6) | Worst sliding 200 ms VA from 1 s | Worst corner | Result |
|---|---|---|---|
| No frames (Wi-Fi δ sweep) | **3.2337** | 33.0 VAC, C ×0.8, R_S ×0.95, phase 0, δ 100 ms | pass |
| AWAKE frames, causality + boot quiet + DU8 gap (all ψ, ψ2, δ), enable at AC phase 0 (rev 5) | 3.2395 | same, ψ 0.285 s, ψ2 0 | pass; superseded by the rev 6 sweep below |
| Frames at any time (no causality, no quiet; forbidden) | 3.2652 | same, ψ 0.4975 s | > 3.25: unreachable |
| Reviewer counterexample at legal positions (outside 1.293–1.735 s) | 3.2269 | phase 3, δ 0 | pass |
| Reviewer counterexample inside the zone | 3.2535 | phase 3, δ 0 | > 3.25: unreachable by causality / quiet |
| **Rev 6 enable-phase sweep** (e 0–8 ms, τ 0–198 ms, b 0–100 ms; stages A / B / C, ≥ 11662 runs, 24 corners at the 3 worst) | **3.24437** | 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95; e 5.25 ms, τ 197 ms, b 2 ms | pass |
| Reviewer's alignment (e 5 ms, τ 98 ms, b 1 ms) in this model | 3.23247 | same corner | pass (the reviewer reported 3.24398; both below the swept worst) |
| **Sampling bound** (swept worst + largest adjacent fine-grid change 1.74 mVA) | **3.2461** | — | **pass, margin 3.9 mVA** (thin, F-R6-1) |

The table above is rev 6 (P_ADD 7.5 mW), kept for the record. Rerun at the rev 7
P_ADD 10.2 mW, the same rows are: no frames 3.2340, causality + quiet 3.2399,
forbidden 3.2655, counterexample legal 3.2272 / in-zone 3.2538, reviewer's
alignment 3.23278, and the rev 6 sweep 3.24472 (bound 3.2465, margin 3.5 mVA).
The rev 7 rules below replace the rev 6 sweep.

**Rev 7 state D (parts #8 7688104373 finding 1; lead ruling S1).** The
reviewer bounded radar starts only up to 100 ms after the enable and showed
the rev 6 regression ran on a fixed 1.5 s origin. Rev 7 changes the model and
the rule:
- **FW-WIFI-TXCAP-WIN (S31).** Wi-Fi TX power is capped at **17 dBm**
  (burst 1.089 W against 1.369 W at 21 dBm) whenever the display branch is not
  READY. The cap is in effect **≥ 210 ms before any U90 enable**: the DU8
  clear is ≥ 211 ms after the first SHED = 1 poll, and latch paths and the AC
  return are ≥ T_off min 0.447 s after the force or trip. It stays in effect
  **until 1.1 s after the first READY poll**. A 21 dBm burst already in flight
  when the cap is set ends ≥ 200 ms before the enable. The cap is set by
  `esp_wifi_set_max_tx_power` and read back with
  `esp_wifi_get_max_tx_power` before the enable path proceeds; a failed
  read-back holds the enable (stays ARMING/SHED). Fallback if the bench shows
  the radio ignoring it: S2b from the margin note (#8 7687782643).
- **Time origin.** Each run now ends 1.2 s after the island power-up
  (T = max(2.6 s, t_en + b + 1.2 s)), so the scored window follows the enable
  and the power-up instead of a fixed 1.5 s.
- **Later starts.** The island power-up b after the enable is swept over 13
  values from 0 to **1.1 s** (rev 6: ≤ 100 ms).

| Case (out §6, state D rev 7) | Worst sliding 200 ms VA from 1 s | e / τ / b |
|---|---|---|
| Reviewer point (e 5 ms, τ 198 ms, b 1 ms), rev 6 rules, no cap | 3.24436 | 5 / 198 / 1 ms |
| Rev 6 worst point, no cap, b extended to 1.1 s | **3.24472** (same as b ≤ 100 ms) | 5.25 / 197 / 2 ms |
| Same point, rev 7 (TX cap) | 3.20893 | 5 / 198 / 1 ms |
| Rev 7 stage A worst (14807 runs: e 0.5 ms, τ 3 ms, 13 b) | 3.20919 | 1.0 / 195 / 2 ms |
| Rev 7 stage B/C worst (1872 fine-grid runs; 24 corners × 3 worst) | **3.21005** | 0.75 / 193.5 / 2 ms |
| Frame phase ψ 0–0.975 s × ψ2 at that point (280 runs) | 3.21005 | ψ 0.275 s, ψ2 0 |
| **Sampling bound** (worst + adjacent change 1.44 mVA) | **3.2115** | margin **38.5 mVA** (target ≥ 32: met) |

All at 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95, with P_ADD 10.2 mW (CLR_ARM
pull-down driven during ARMING, +2.66 mW over rev 6). Without the cap the
rev 6 rules give 3.24472 VA and b to 1.1 s adds nothing over b ≤ 100 ms,
so the TX cap is the lever. **RAD-VA6** logs the TX power with every RF
start and fails on any 21 dBm burst inside the cap window.

**Rev 8 state D: late radar starts (parts #8 7690896855 finding 1).** Rev 7
swept the island power-up only to b = 1.1 s, so a RADAR_EN rise after the
cap lifts (a late first frame, a retry, a companion recovery) was not
bounded. Rev 8 sweeps it and adds a rule:
- **FW-WIFI-TXCAP-WIN rev 8.** t_cv is the time the 17 dBm cap was set and
  read back (`esp_wifi_get_max_tx_power` ≤ 68 quarter-dBm); any Wi-Fi start,
  stop or mode change invalidates it. **Every U90 enable path needs now −
  t_cv ≥ 210 ms** (the DU8 clear = max(qualification end, detection +
  0.211 s, t_cv + 0.210 s), with the cap set at the first SHED = 1 poll, so
  the clean recovery stays ≤ 373 ms; ARMING writes UI_ALLOW/CLR_ARM only
  with t_cv valid, and the clear follows ≥ T_off min 0.462 s later). **RADAR_EN
  is raised only by the cap-window code path, with t_cv valid and ≥ 210 ms
  old**, and the cap is held until max(first READY poll, last RADAR_EN rise)
  + 1.1 s. A companion-only reset (NRST with the island powered) has no
  C_ISL inrush and is followed by the ≥ 235 ms boot quiet, so it is not a
  new start. A cap-verify failure takes the persistent (dark) path.
- **Sweep (out §6, state D rev 8).** Island power-up b = 1.0 / 1.09 / 1.10 /
  1.11 / 1.2 / 1.3 / 1.31 / 1.32 / 1.5 / 2.0 / 3.0 s after the enable (both
  sides of the cap release at 1.1 s and of the point where the two r8
  windows separate), e 0–8 ms, τ 0–198 ms, each run ending 1.6 s after the
  power-up; mode **r8** (the rule) and mode **lift** (rev 7 cap only, the
  rule broken). Stage A 6732, stage B 1209, stage C 72 and a frame-phase
  check of 280 runs.

| b band (island POR after the U90 enable) | r8 worst VA | lift (rule broken) worst VA |
|---|---|---|
| 1.00–1.10 s (inside the rev 7 cap) | 3.20774 | 3.20774 |
| 1.11 s (just after the cap lifts) | 3.20811 | 3.20811 |
| 1.20–1.30 s | 3.20757 | 3.20774 |
| 1.31–1.32 s (r8 windows just separate) | 3.20793 | 3.20813 |
| 1.5–3.0 s | 3.20774 | 3.20774 |
| **Stage B/C worst (r8)** | **3.20882** (e 0.625 ms, τ 143.5 ms, b 1.110 s; 33.0 VAC, 0.5 Ω, C ×0.8, R_S ×0.95) | — |
| Largest adjacent fine-grid change | 1.28 mVA | — |
| **Rev 8 bound = max(late-start bound, rev 7 bound 3.2115)** | **3.2115 VA, margin 38.5 mVA** | lift 3.20813 (+ 1.28 mVA = 3.2094) |

Late starts stay below the rev 7 bound **with or without the rule**: once
the U90 inrush has left the 200 ms window, an island power-up adds only the
C_ISL boot load (0.30 mJ in 1 ms) and the frames, and the TX cap around the
enable still bounds the enable window. So the state D bound stays
**3.2115 VA, margin 38.5 mVA** (target ≥ 32: met); the late-start rule is
defence in depth, not a margin term (F-R8-6). RAD-VA6 rev 8 raises RADAR_EN
at the cap release ± 10 ms and at 1.3 / 2.0 / 3.0 s, forces a
companion-only reset, and restarts Wi-Fi inside the window.

**Rev 6 enable-phase sweep (parts #8 7685933074 finding 1).** The rev 5 grid
fixed the U90 enable at 1.5 s (AC phase 0) and moved only the Wi-Fi bursts.
Rev 6 moves the enable to 1.5 s + e, with e across the rectified half-cycle
(0–8.0 ms; |v| repeats every 8.33 ms), the first 21 dBm burst at the enable +
τ (0–198 ms; bursts every 200 ms) and the island power-up at the enable + b
(0–100 ms; U117 needs a fresh RADAR_EN edge, so any b ≥ 0 is reachable). Stage
A (10251 runs) covers e in 0.5 ms, τ in 3 ms and 9 values of b at the rev 5
worst corner; stage B (1339 runs) is a fine grid (e 0.125 ms, τ 0.5 ms, b
0.25 ms) around the 4 worst; stage C runs all 24 corners at the 3 worst and a
fine grid at the worst corner if it moved. The bound adds the largest change
between adjacent fine-grid points to the worst sample.

  Model: EN falls at 1.292 s (the shortest legal gap, FW-DU8-GAP), pre-fall
  frames at ψ + k s are cut at 1.293 s, the boot load at 1.5 s, post-quiet
  frames at 1.7353 s + ψ2 + k s; ψ 0…0.975 s (25 ms, then 2.5 ms around the
  worst), ψ2 0…0.5 s; Wi-Fi bursts at any phase to the frames
  (FW-RADAR-WIFI-SEP not credited). A frame cannot share a 200 ms window with
  the inrush: before the enable the island has been off ≥ 207 ms, after it
  the quiet is ≥ 235 ms.
- **FW-RADAR-WIFI-SEP** (ruled, #8 7682873568) stays and is **not
  load-bearing** (ACKs, retries and beacons are not schedulable). A hardware
  PTA coexistence line is optional [verify the S31/C6 support] (F-R4-9).
- **RAD-VA6** (§5) scores the rule on the bench: last frame end, next frame
  start, every RF start, U90 EN and the terminal sliding VA.

### 3.4 R_S replica (out §7)

τ 10 s, 40 s runs, 17.5/24/33 VAC, C ±20 %, steady, cold and 0.3 s dropout:
pre-O2 sustained **0.977 W** (rev 7 P_ADD; rev 6 0.974); with O2, worst **0.474 W**, margin **+0.526 W**.

### 3.5 State G and the heating path through lock and unlock (out §8)

**Rev 7 monotonicity.** Adding RUN_ON_AC to FORCE and CLR_ARM to the clear
can only keep the branch off longer: FORCE is high in a superset of the rev 6
cases and the clear is possible in a subset. The display branch load is then
lower or equal at every instant, so every state G and heating row below is
unchanged or better, and no row is rerun for rev 7. SHED, HU5, HU13 and
Q_CELL are untouched (U134 and U135 feed only the OC latch and the status
byte).

Model (46 s runs: onset at 1.0 s, lock, 30 s hold-off, earliest unlock with an
immediate touch, trial, re-lock, + 10 s deadline):
- LL latch at the band ends 16.33 / 16.62 V; PRE̅ wins;
- DU8 re-arm with the worst delays, one retry, then the persistent path;
- **baseline realistic:** the same corner and AC phase with no fault, the
  branch conducting and the throttle filling it to the set point;
- **HU11** CHG_INH from the half-cycle valley (< 17.0 V for 1 s enters,
  > 17.4 V for 10 s exits); **Q_CELL closed** = SHED = 0 and CHG_INH released;
  **MODE** = V_bus < PF max 13.905 V (upper bound);
- **HU5 acquisition** = a 111 ms window with Q_CELL closed and MODE = 0
  (100 ms + poll + scan); **HU13** = an acquisition within 10 s of each origin
  (origins every 0.1 s, 1.0–36 s); **HU7** = a MODE episode starting with no
  acquisition since the previous one;
- FW-UI-LOCK (§2.6.2) including ARMING, T_ARM 1.35 s and the 12 ms write bound (the model output labels it "lock rev 3"; the rev 4/5 changes (T_ARM, the poll-gap rule, U132) do not change the G timeline, which has polls running and no reset).

A fault row is **worse** if it loses any origin its baseline keeps, adds an
HU7 event, has a longer MODE episode ≥ 1.0 s, a LOWPK run ≥ 3 and longer, or a
terminal peak newly below PFB 8.37 V.

| Firmware | Rows worse than baseline | Notes |
|---|---|---|
| today (no lock) | **8** of 64 | a display fault would stop heating (HU5 lost, HU13 opens the outputs) |
| FW-UI-LOCK (rev 5) | **0** of 64 | origins lost: P1 onset→lock 0; P2 locked 0; P3 unlock trial 0; P4 after re-lock 0. First lock ≤ 1.47 s after onset; earliest unlock ≥ 30.03 s after it; LOWPK run 0; terminal peak ≥ 15.89 V |

**Moot rows (flagged F-R3-4; OCP-G-MOOT: 2 rows, the same corner with and without
the lock).** At 17.5 VAC, C −20 %, F1 at bound, V_LL 16.33, I_OS max, 90° phase, the fault adds one MODE episode at onset (bus ≥ 12.15 V for
< 17 ms) before the LL shed lands, with or without the lock. That corner's
baseline has no HU5 window at any origin (CHG_INH), so HU13 opens the outputs
there in the baseline too; the HU7 term can bring that forward by ≤ 10 s. The
lock cannot change it because the LL shed, not the OC trip, ends the dip. It is
reported as moot, not scored worse, and flagged for the lead.

### 3.6 DU6 per-session store bound (out §9; rev 5, rev 6 and rev 7 parts findings 3 and 4; ruling D2)

**Rev 7: degraded-session ceiling 40 cd/m² (lead ruling D2, UX #8
7687821298).** In a **degraded session** (the display running on the store,
DU1) the backlight ceiling is **40 cd/m²**, and when the ALS reads dark the
lower of 40 and the night cap. The store load scales with LED current [E,
P-QB4]: P_LED 120.8 mW at 45 cd/m² → **107.4 mW** at 40. Every DU6 term
below is at 107.4 mW; the rev 6 values at 120.8 mW are in brackets. The
ledgers hold 6.423 s of LED-on store draw in total.

| Ceiling | P_LED | Total vs 0.779 J | Margin | % of reserve |
|---|---|---|---|---|
| 45 cd/m² (rev 6) | 120.8 mW | 0.7761 J | +2.9 mJ | 0.4 % |
| **40 cd/m² (rev 7)** | **107.4 mW** | **0.6899 J** | **+89.1 mJ** | **11.4 %** (target ≥ 10 %: met) |
| 40 cd/m², boost efficiency 2 % worse (sensitivity) | 109.6 mW | 0.7037 J | +75.3 mJ | 9.7 % (flag F-R7-3) |

**Bench limit (P-QB4, L_min row):** the measured store power at 40 cd/m²
must be ≤ **P_LED_MAX10 = 109.2 mW** (0.9 × 0.779 J / 6.423 s). Above it the
ceiling is lowered before apply; the reserve is not touched.

One budget per DU1 session. Every charged span goes to exactly one ledger
(§2.6.4), and the ledgers reset only at a new DU1 session.

| Interval | Store draw | Ledger and bound |
|---|---|---|
| Branch over-current until the trip (any trip time) | charged spans if V_BR sags | STARVE, ≤ the cap |
| Trip → branch off (≤ 3 ms) | the latch set drops BL_PERMIT (Q99) → BL_EN_out → CTRL and U94 EN low before U90 opens | gate order; any residue STARVE |
| Snapshot → clear gap | inside the charged span (rule 2); the clear is serialised, so no snapshot falls inside it | the span's ledger |
| SHED spans, including **mixed spans at both boundaries** (SHED 0 → 1 and 1 → 0 between snapshots; rev 6), with the 2 ms post-clear recovery inside the fall-side span | charged in full to the shed's DU8 ledger | per shed (0.816 + 2 × 0.027 s) × P_LED = **93.44 mJ** [105.12] |
| Pre-shed draw before the span that SHED bounds | not a shed | STARVE (IL5 F2 shows when it locks) |
| Scheduled DU3/DU9 blocks and paced frames + 20 ms, **including recurring in-window droops** | charged in full while the RF ledger ≤ 100 ms, then STARVE | LEGAL-RF ≤ 100 ms × P_LED = **10.74 mJ** [12.08] |
| Warm reset (any class), or a resumed task after a > 20 ms poll gap (rev 6) | the LED is off ≤ 46 ms after the last poll (U132); bit 4 at the first poll charges 61 ms | RST: 2 per session (**13.10 mJ** [14.74]), then STARVE (the spill is budgeted in the STARVE term). Rev 7: a strobe after a gap > 15 ms has the 61 ms committed **before** it renews the permit (FW-POLL-LEDGER rev 7; IL5 F4c 0 under-booked, worst true draw 91 ms). **Rev 8: the gap test and the RTC commit are made inside `poll_strobe()` at the edge itself (IL5 F4d: rev 7 rule under-books 219108 of 8713170, rev 8 0; worst true draw 91 ms ≤ 2 × 61 ms booked)** |
| BL_EN edges and re-enables (OC retries, unlock trials) | BL_EN low until READY + VBR_OK; residue in the charged spans | STARVE or BL-OFF |
| Re-enables per lock episode | ≤ 4 READY trips (RTC; then retry_limit until a cold power-up) | the count does not enter: each re-enable's draw is charged |
| Firmware hung | polls running: **≤ 1 enable in READY** (CLR_ARM = 0, rev 7), ≤ **5** enable opportunities inside ARMING before WDO, each ledgered by the poll task (FW-POLL-LEDGER: only the ledger task strobes STAT_LD); polls stopped: U132 forces ≤ 45 ms, LED off ≤ 61 ms after the last snapshot, **0 re-enables** (clocked clear) | the RST charge of 61 ms at the first poll after the hang (rev 6; replaces the rev 5 allowance 0.2223 J) |
| **STARVE term** | cap 50 ms + the largest single increment, a spilled reset charge 61 ms (rev 6; rev 5 used a 27 + 1 ms span, which a third reset exceeds) | 111 ms × P_LED 107.4 mW = **11.92 mJ** [13.41] |
| Radar re-edges | 0 J: the island is on VBUCK, not the store | power path |

**Reserve (rev 7, 40 cd/m²).** The DU6 allocation is 7 sheds at 93.44 mJ =
**0.6541 J**. Add STARVE 11.92, LEGAL-RF 10.74 (RF_CAP 100 ms kept) and RST
13.10 mJ for **0.6899 J of 0.779 J, margin +89.1 mJ (11.4 %)**. Rev 6 at
45 cd/m² was 0.7761 J, +2.9 mJ (0.4 %, F-R6-2, closed by D2). This is independent of the
trip deadline, the retry count and the episode pattern. IL5 (§2.6.4) checks
ledgers ≥ true draw at every snapshot and true draw ≤ the family's DU6 term.

**Why the hang allowance can go.** (a) **FW-POLL-LEDGER** (rev 8: only
`poll_strobe()` drives STAT_LD, and it commits any > 14.9 ms gap to RTC in
the same critical section before the edge): STAT_LD is strobed
only by the ledger task, after it has processed the previous snapshot (ledger
update, lock decision, BL_EN write); no ISR, timer or DMA drives it. While the
polls run, every span is ledgered. (b) If the polls stop, U132 forces the latch
≤ 45 ms after the last poll and the LED is off ≤ 61 ms after the last snapshot.
(c) The **clocked clear** (U133) clears only at a poll edge, so a stopped-poll
hang gets no re-enable. The hang ends in a WDO reset or a resumed task after a
gap > 20 ms; either charges T_RST_CHG 61 ms at the first poll (RST, or STARVE
once 2 are used).

Rev 6 reserve options at 45 cd/m² (kept for the record; the rev 7 reset-cap variant at 40 cd/m² would give +92.7 mJ and is not taken):

| Reserve option | DU8 allocation | STARVE | Total | Margin vs 0.779 J |
|---|---|---|---|---|
| **Rev 6 (chosen): reset spill budgeted in STARVE, no reset cap** | 0.7359 J | 111 ms | 0.7761 J | **+2.9 mJ** |
| Rev 6 + a per-session reset cap (lock after the 2nd abnormal warm reset; user-facing) | 0.7359 J | 78 ms | 0.7721 J | +6.9 mJ |
| Rev 5 hang allowance kept, no cap | 0.7479 J | 111 ms | 0.7882 J | −9.2 mJ |
| Rev 5 hang allowance kept, reset cap | 0.7479 J | 78 ms | 0.7842 J | −5.2 mJ |

**Cap or budget (lead question): budget.** The margin stays positive without a
cap, and a cap would change user-facing behaviour (a display lock after the
2nd abnormal warm reset in a session), which needs UX. A cap alone cannot close
the reserve while the hang allowance stays; the hang credit does. The cap stays
the fallback if the bench erodes the margin (F-R6-2).

### 3.7 Off-time origins, power-up, brownout and the residual charge (out §3)

- **Trip origin (retry spacing).** While the branch runs, Q97 holds C_T at
  ≈ 0 V, so every trip starts a full T_off: enable-to-enable spacing under a
  fault ≥ 4.7 ms + **0.462 s** (stress 0.85 ms + 0.447 s = **0.4480 s**; rev 7 at P_ADD 10.2 mW). All
  retry budgets use this origin: the §3.2 retry cases, and the hang count of
  **5 enable opportunities** in WDO max 1.84 s (1 initial + floor(1.84 /
  0.4480) = 4 retries; rev 4 said 4 by using the nominal spacing, parts finding
  4). With the polls running each of these enables is ledgered (FW-POLL-LEDGER),
  so the count does not enter DU6; with the polls stopped the clocked clear
  allows **0** re-enables (rev 6; rev 5 said ≤ 1).
- **Force-release origin (not a retry spacing).** A force that starts δ after
  a clear finds C_T near V_IT+ (≤ 0.510 V) and discharges it only for its own
  width t_p; after the release the latch is set and the branch comes back
  T_off(v) later. It only removes an enable the clear had already granted.

| δ after the clear | Force width t_p | C_T left | Branch back after the release |
|---|---|---|---|
| 0 ms | 0.01 ms | 490.0 mV | 0.000 s |
| 0 ms | 0.10 ms | 341.9 mV | 0.147 s |
| 0 ms | 0.19 ms | 238.5 mV | **0.246 s** (the reviewer's case) |
| 0 ms | 0.50 ms | 69.0 mV | 0.401 s |
| 0 ms | 1.00 ms | 9.3 mV | 0.454 s |
| 0 ms | 2.06 ms | 0.1 mV | 0.462 s |
| 5 / 50 ms | 0.10 ms | 0.0 mV | 0.462 s |

Rev 6: these are T_UP times. With the clocked clear the branch returns at the
first STAT_LD falling edge after T_UP (≤ 15 ms later), and never without a
poll.

- **Short dips and the ARMING release (rev 8, IL9 A2).** A SUP_AC_OK dip
  shorter than the 2.06 ms discharge leaves C_T partly charged, so T_UP can
  follow the *return* by as little as 4.4 ms. The time from the **ARMING
  release** (the UI_ALLOW/CLR_ARM write, i.e. the start of the charge) to
  T_UP is never shorter than the uninterrupted charge: **≥ 462.4 ms** over
  all 837 cases (dip width 1 µs–200 ms, at every point of the charge). Every
  clear also needs CLR_ARM = 1, PRE̅ high and a STAT_LD edge, and a witnessed
  dip sets SUPPLY_SEEN, which sends ARMING to SUPPLY_WAIT (§2.6.2). In READY,
  SUPPLY_WAIT, LOCKED and STUCK_OFF C_T is held at 0 V (OC_OK or FORCE), so
  no residual exists there.
- **Supply return (rev 7).** RUN_ON_AC is now a FORCE input, so an AC
  interruption is a force like any other: the latch is held set and C_T at
  0 V for the whole interruption, and the return starts a full T_off
  (0.462–1.199 s) before the next armed poll can clear. The branch comes back
  only through SUPPLY_WAIT → ARMING (IL9 A1: earliest re-enable ≥ T_off min
  after the return). Rev 8: SUPPLY_WAIT leaves only on SUPPLY_SEEN = 0 read
  after a fresh P3 pulse, and ARMING is written only with the TX cap
  verified.
- **Firmware forces are ≥ 5 ms** (a lock lasts ≥ the 30 s hold-off; PANEL_RST
  pulses are ≥ 5 ms by rule; every reset or hang forces through U132 POLL_ALLOW
  ≥ T_PW min 25 ms and holds it through boot),
  so each gives a full T_off ≥ 0.462 s. A sub-2 ms SUP_OK glitch is a hardware
  event covered by the T_off = 0 variant (§3.2).
- **Longest healthy off time** from any release: T_off max **1.199 s** (C_T
  from 0 V at V_SYS min 3.176 V). T_ARM ≥ T_off max + U90 t_on + 5 polls + poll watchdog + one poll for POLL_ALLOW + one poll to the clocked clear = **1.297 s**, so **T_ARM 1.35 s** (§2.6.2; margin 53 ms, F-R6-4 closed by ruling A1).
- **Power-up and brownout.** SUP_OK, U132 POLL_ALLOW (C_ext discharged, CLR̅ =
  UI_ALLOW low), UI_ALLOW (4.7 k) and PANEL_RST (4.7 k) are all low from POR
  until the confirmed write and the first poll with UI_ALLOW = 1, so FORCE holds through the
  whole S31 boot and the first T_off starts from ≤ 1 mV. A residual (Q97 open,
  a short SUP_OK pulse) is bounded below by T_off = 0, which §3.2 covers.

## 4. Pins, parts, stock and cost

**Pins:** no new S31 pin. One companion FT open-drain pin (BL_PERMIT). Four
PCA9536 outputs (UI_ALLOW, STARVE_CLR̅, **CLR_ARM** and **TRIP_SEEN_CLR̅**,
rev 7). Status on the existing 165 chain (+1 byte; bit 5 TRIP_SEEN from
rev 7; **+1 status byte 3 from U123 SER = U136 SUPPLY_SEEN, rev 8**, +8 SCLK,
no new part beyond U136). U132 (rev 5) and U133 (rev 6) load the STAT_LD line (two loads, not a
new pin). **Rev 7 swaps STAT_LD to GPIO43 and DCX to GPIO2** (lead ruling).

| Ref | Part | LCSC / stock (JLC 2026-12-13T20:41Z) | Price 10 / 100 | Alternate |
|---|---|---|---|---|
| R96 | Vishay WSLP1206R0200FEA | C441558 / 5517 | 0.3426 / 0.2686 | any 1206 20 mΩ 1 % ≤ 75 ppm/K [verify] |
| U118 | TI INA186A3IDCKR | C2058245 / **429 (thin)** | 0.62 / 0.55 | INA186A3IDDFR C2873306 (SOT-23-8 second footprint) |
| U119, U120 | TI TLV4041R5DBVR | C2873273 / 1860 | 1.33 / 1.04 | TLV3011AIDBVR C2870632 (second footprint, divider re-pick) [verify] |
| Q97, Q99 | onsemi BSS138 | C52895 | 0.071 / 0.059 | MDD BSS138 C427380 |
| C96 | GRM31C5C1H104JA01L | C97946 | 0.207 / 0.155 | — |
| C97 | CL21B106KOQNNNE | C95841 | 0.040 / 0.031 | — |
| R97, R98 | RT0603BRD07 715 k / 523 k 0.1 % | JLC | ~0.04 | — |
| U121 | SN74LVC1G11DBVR AND3 (+1, BOM line 30) | C22046 | — | — |
| U124, U131, **U135**, **U136** | SN74LVC1G74DCUR (+4, BOM line 28; U135 TRIP_SEEN rev 7: CLK = TRIP, D = V_SYS, CLR̅ = U127 P3; **U136 SUPPLY_SEEN rev 8: PRE̅ = SUP_AC_OK, D = CLK = GND, CLR̅ = U127 P3, Q → U123 SER**) | (line 28) [U136 stock: verify LCSC at apply] | — | 74LVC1G74DC (Nexperia, VSSOP-8) [verify pinout] |
| **U134** | **SN74LVC2G08DCUR** dual AND (rev 7: A = SUP_OK ∧ RUN_ON_AC → U126; B = T_UP ∧ CLR_ARM → U125) | [verify LCSC/stock; not checked this rev] | ~0.10 / 0.08 (est) | SN74LVC2G08DCTR (SM8, second footprint) [verify]; 74LVC2G08DC (Nexperia, VSSOP-8) [verify pinout] |
| U125 | **SN74LVC1G02DBVR NOR** (rev 6; rev 7: D = NOR(OC_OK, T_UPA)) | [verify LCSC] | ~0.06 (est) | 74LVC1G02GV |
| U133 | **SN74LVC1G14DBVR** Schmitt inverter (rev 6: U124 CLK = ¬STAT_LD) | [verify LCSC/stock; not checked this rev] | ~0.06 / 0.05 (est) | 74LVC1G14GV (Nexperia, SOT-753) [verify]; SN74LVC1G04DBVR if the STAT_LD edge is clean [verify] |
| U126 | SN74LVC1G10DBVR NAND3 | [verify LCSC] | ~0.07 (est) | 74LVC1G10GV [verify] |
| U128 | SN74LVC1G02DBVR NOR | [verify LCSC] | ~0.06 (est) | 74LVC1G02GV |
| U129 | SN74LVC1G32DBVR OR (+1, BOM line 31b) | (line 31b) | — | 74LVC1G32GV |
| U130 | SN74LVC1G08DBVR AND (+1, BOM line 29) | C7666 | — | 74LVC1G08GV |
| U123 | SN74HC165PWR (+1, BOM line 33) | C43420 / **15 (thin)** | — | SN74LV165APWR C201716 / 6057 |
| U127 | TI PCA9536DGKR (I²C 0x41) | [verify LCSC/stock] | ~0.45 / 0.35 (est) | NXP PCA9536DP [verify] |
| U132 | **SN74LVC1G123DCUR** retriggerable monostable (rev 5 poll one-shot; TI SCES416) | [verify LCSC/stock] | ~0.15 / 0.10 (est) | SN74LVC1G123DCTR (SM8, second footprint) [verify]; 74LVC1G123DP (Nexperia, TSSOP-8) [verify pinout] |
| C98 | GRM31C5C1H104JA01L (U132 C_ext 100 nF C0G 5 %) | C97946 | 0.207 / 0.155 | — |
| MISC33 | **rev 7:** CLR_ARM 4.7 k pull-down (fail-safe: clear inhibited), TRIP_SEEN_CLR̅ 10 k pull-up, 2 × 100 nF (U134, U135); **rev 8: +1 × 100 nF (U136)** | basic | ~0.01 | — |
| MISC32 | R_T 453 k, R_D 10 Ω, 10 k + 47 k BL_PERMIT, 4.7 k UI_ALLOW pull-down (fail-safe locked), 10 k STARVE_CLR̅ pull-up, 100 k ENABLE pull-down, 100 k T_UP pull-up [if open-drain], **330 k 1 % U132 R_ext**, 10 × 100 nF; PANEL_RST pull-down 10 k → **4.7 k** (value change, lead ruling) | basic | ~0.09 | — |
| RILIM | 76.8 k → 64.9 k 1 % | value change | — | — |
| ~~D96~~ | ~~BAT54WS~~ removed (Q99 instead) | — | — | — |
| ~~Q98~~ | ~~BSS138~~ removed (level-set clear) | — | — | — |

Cost uses the frozen estimator bom_totals.py, variant e, against a baseline of
1048.47 / 617.00 / 400.24 / 301.74. The delta is **+62.69 / +31.34 / +12.60 / +6.95** per unit at qty 1 / 2 / 10 / 100 (rev 7 +61.80 /
+30.90 / +12.20 / +6.62; rev 6 +57.62 / +28.81 / +11.35 / +6.14; rev 7 added
U134 2G08, U135 1G74 and passives; **rev 8 adds U136 1G74 and a 100 nF**).
Unique extended parts go from 90 to 105, which dominates qty 1. U125, U132,
U133 and U134 prices are estimates until LCSC stock is checked at apply. All
remain well inside Stefan's ≤ $500 single-unit target.

## 5. Bench rows (to add to the bench delta at apply)

| Row | Setup | Pass | Stop |
|---|---|---|---|
| P-OC1 trip threshold | electronic load after R96, ramp 1 mA/s from 450 mA, 25 °C and chamber corners | trip 562–623 mA; release 540–598 mA | VBUCK < 3.30 V |
| P-OC2 trip time / latch | steps to 1.002 / 1.05 / 1.2 × trip max and I_OS max from the B10 rest | one set per step; Q set within the modelled time (+10 %); U121 output low while TRIP is high | no trip within 1 s at ≥ 1.05 × |
| P-OC3 no nuisance | N1–N5 legal cases and S1 (C96 −5 % part for τ min); 1000 cycles each, radar running, 21 dBm bursts | 0 trips | any trip |
| P-OC4 T_off, force, power-up, brownout, clocked clear | (i) trip from C_T at 0 V, measure T_UP and OC_OK from the set; (ii) force pulses on UI_ALLOW **at the clear** (δ 0: 0.1 / 1 / ≥ 2.1 ms) and **after it** (δ +5 / +50 ms, 0.1 ms), measure the branch-back time from the release; (iii) V_SYS ramp and SUP_OK pulses 0.1–5 ms; (iv) re-trip at I_abs (stress, trip-origin spacing); (v) Q97 open (fault); (vi) enable count: a hard fault with the S31 hung in a test build that keeps the 10 ms STAT_LD poll timer running (single fault, violates FW-POLL-LEDGER on purpose), WDI stopped, count U90 EN rising edges from the first enable to WDO, **once with the hang in READY (CLR_ARM = 0) and once inside ARMING (CLR_ARM = 1)** (rev 7); then the same hang with the polls stopped; (vii) **rev 6 clock check:** scope STAT_LD, U133 output and OC_OK on every clear in (i)–(iv) | (i) T_UP 0.462–1.199 s from the set; OC_OK rise at the first STAT_LD falling edge after T_UP (≤ 15 ms later); (ii) the out §3 force table ±10 % measured from the release (0.1 ms at the clear ≈ 0.147 s, ≥ 2.1 ms or δ ≥ 5 ms ≥ 0.447 s), + ≤ 15 ms to the next poll; (iii) OC_OK 0 through the S31 boot; (iv) enable-to-enable ≥ 0.447 s (stress); (v) the VA row is P-OC5 T_off = 0; (vi) **READY hang ≤ 1 enable** (no re-enable, rev 7 CLR_ARM), **ARMING hang ≤ 5 enables** before WDO with the timer running (1 initial + 4 retries), **0 re-enables** with the polls stopped (clocked clear); (vii) every OC_OK rise coincides (± 1 µs) with a STAT_LD falling edge | **scoped per subtest (rev 6, parts finding 4):** (i) T_UP < 0.462 s from a set with C_T at 0 V; (iv) enable-to-enable < 0.447 s; (ii) branch back earlier than the out §3 force-table value −10 % for that pulse (the force-release origin is not held to 0.447 s); (iii) OC_OK high during the S31 boot; (vi) any re-enable in the READY hang, > 5 enables in the ARMING hang, or any re-enable with the polls stopped; (vii) an OC_OK rise without a STAT_LD falling edge |
| P-OC5 single-fault VA (closed loop) | near (just under the trip max, 60 s), slow 1.002/1.02/1.2 ×, hard, pulsed 4.4 ms/20 ms, **extremal** (programmable load at I_OS max until the O2 filter node reaches the trip max, then servoed to hold it just below the trip; rev 5); T_off = 0 (U120 output forced high); radar running, Wi-Fi RX, 21 dBm bursts; 17.5–33 VAC | ≤ 5.1 VA sliding 200 ms from 1 s; ≤ 17 VA first second | > 5.6 VA |
| P-OC6 replica and heating path through unlock | 17.5 VAC through 4.0 Ω, C −20 % and +20 %; I_OS max and ½ I_OS max branch faults, DU8 re-arm running, lock on and off; run ≥ 46 s through the hold-off and one touch-started trial; **observe SHED, CHG_INH, Q_CELL gate, MODE, HU5 acquisitions, HU13 origin/deadline, PF_OK, PFB_OK, AC_OK, lock state** | replica ≤ 0.55 W; with the lock: an HU5 acquisition by origin + 10 s at every origin where the no-fault run has one, in all four phases; no extra HU7; AC_OK stays 1 | outputs open (HU13) in a corner where the baseline passes |
| P-OC7 U90 RILIM and D | I_OS at 64.9 k; state D from 1 s with the radar running, frames free-running with FW-RADAR-BOOT-QUIET and FW-DU8-GAP, TX on real traffic with FW-WIFI-TXCAP-WIN (rev 7) | I_OS 360–459 mA; D ≤ 3.25 VA | — |
| P-OC8 front end, latch and poll one-shot | inject each §2.8 fault (lifted pin / jumper), including U121/U125/U126/U128/U129/U130/U132/U133 stuck states (rev 6: U125 NOR and U133 rows) and **U134A/U134B, CLR_ARM and U135 TRIP_SEEN stuck states (rev 7)**; **AC blip (rev 7):** with the branch clear in READY, drop RUN_ON_AC for 1 / 20 / 200 ms and confirm OC_OK reads 0 after the return and TRIP_SEEN = 0; inject a trip and confirm TRIP_SEEN = 1; **U132 (rev 5):** with UI_ALLOW = 1 stop the polls and measure POLL_ALLOW t_w at 25 °C and the chamber corners; release UI_ALLOW between polls (no trigger) and during a STAT_LD low pulse; scope **GPIO43 (STAT_LD from rev 7) and GPIO23 (BL_EN)** from reset assertion through ROM and bootloader to the first app poll on every reset class; scope GPIO2 (DCX from rev 7) for information; **rev 8 (lead ruling #8 7690907755, mandatory and release-blocking):** pin-quiet qualification of GPIO43, GPIO23 **and U127 P2 (CLR_ARM)** from power-up (V_SYS ramp) and from reset assertion through ROM and the bootloader to the first app poll, on POR, BOD, WDO, `esp_restart`, panic, IWDT, TWDT, MWDT and RTC-WDT, ≥ 20 runs per class at 25 °C and the chamber corners; **U136 (rev 8):** SUPPLY_SEEN stuck 0 / stuck 1 / PRE̅ open; byte 3 0xFF after a 1 µs, 1 ms and 200 ms SUP_OK or RUN_ON_AC low, 0x00 after a P3 pulse with the supply up, and a P3 pulse while SUP_AC_OK is low leaves 0xFF | fail state and byte-2 detection as in §2.8; t_w 25–45 ms; no trigger on a release between polls; **no GPIO43 falling edge and no GPIO23 rising edge from reset assertion to the first app poll on any reset class** (IL9 D1/D2 depend on it); after an AC blip OC_OK = 0 until an armed poll ≥ T_off after the return; **no GPIO43 edge, no GPIO23 rising edge and no U127 P2 high from power-up or reset assertion to the first app poll, every run (rev 8)**; U136 fault states as §2.8 | branch on with TRIP or FORCE high; t_w > 45 ms; any GPIO43 falling or GPIO23 rising edge during ROM/bootloader; **any P2 high before the app write (rev 8); a failed pin-quiet run is release-blocking: the pin is moved or the circuit redesigned before freeze**; OC_OK = 1 after an AC return without an armed poll; byte 3 0x00 with SUP_AC_OK low |
| P-OC9 R96 drop | VBUCK at the R96 load side at 0.70 A and 1.18 A | drop ≤ 24 mV; V_SYS ≥ 3.176 V | V_SYS < 3.15 V |
| IL1 companion unpowered / in reset | RADAR_EN low; then NRST held low | BL_PERMIT ≥ 2.40 V; A121 ENABLE ≤ 0.1 V | A121 ENABLE high |
| IL2 companion ordering | enable sequence, scope BL_PERMIT and A121 ENABLE | BL_PERMIT low before ENABLE high; released only in LP | A121 on with permit 1 outside LP |
| IL3 S31 ordering error (forbidden radar state) | test build raises BL_EN with the radar island in a forbidden state (AWAKE unconfirmed, measuring continuously at peak), no second fault; panel, RGB and touch running | **≤ 17 VA first second and ≤ 5.1 VA sliding 200 ms from 1 s** (single fault, Q-R18); CTRL follows BL_PWM ∧ BL_EN_out | > 17.5 VA first second or > 5.6 VA |
| IL4 hung companion | debugger halt with the pin low; then with the pin released and the A121 active | low: panel dark, RADAR_EN low ≥ 10 ms restores the permit; released: S31 drops RADAR_EN (FW-RADAR-VA) before the panel rises | panel up with the A121 active and unconfirmed |
| IL5 store draw (STARVE ledgers, rev 7) and re-enable cap | one DU1 session per run, store coulomb count on the TPS61021A input, U131 Q and the firmware ledger log: (i) P-OC5 slow and hard shapes with BL_EN high; (ii) **phase sweep** (F1): V_BR droop pulses 0.2 / 1 / 5 ms and trains in 0.5 ms phase steps across the 165 snapshot and the STARVE_CLR̅ pulse; (iii) **mixed SHED spans** (F2): a droop starting 1–26 ms before a SHED rise and running through the shed and the 2 ms recovery to 2 / 12 / 26 ms after the SHED fall (both boundaries, rev 6); (iv) **recurring in-window droops** (F3): droops inside every scheduled DU3/DU9 block and paced frame, run until the RF ledger fills, plus a droop that outlasts the window; (v) **warm resets** (F4): 1, 2 and 3 abnormal resets in one session, with and without a 40 ms droop before each; **(F4b, rev 6)** two no-draw resets, then a 10 / 30 / 44.75 / 49 / 60 ms droop before the third; a resumed task after a > 20 ms poll gap; **(F4c, rev 7)** a test build stalls the ledger task 20–60 ms, strobes, then stalls 0–60 ms more before processing and ends in a resume or a warm reset, with a droop continuous, in stall 1 only, in stall 2 only or none: log the RTC pre-commit timestamp against the STAT_LD edge; **(F4d, rev 8)** the same build stalls between the gap check and the edge (0–60 ms) and after it (0–60 ms), ending in a resume or a warm reset: `poll_strobe()` logs the systimer read, the RTC commit and the edge time (T_CE) in RTC; (vi) 5 abnormal warm S31 resets under a branch fault; (vii) U131 stuck low injected; (viii) **no-nuisance**: P-QB4 DU1–DU10, DU3/DU9 radio and paced radar frames in DU1, DU5 late-ready, DU7, the MI buffered wake, first light | (i)–(v) the sum of the ledgers ≥ the true store draw at every snapshot; the log shows no snapshot inside a clear; F1 locks at ≤ 78 ms true draw; per-shed DU8 ledger ≤ D_shed + 2 × 27 ms; RF ledger ≤ 100 ms, then STARVE; the first 2 resets (or resumed-task gaps) charge RST 61 ms each, the third STARVE; the true draw ≤ the family DU6 term (F1 78 ms, F3 178 ms, F4 / F4b 233 ms); every strobe after a gap > 15 ms has its RTC pre-commit timestamped before the STAT_LD edge (F4c; worst true draw ≤ 91 ms model); **F4d: every edge after a > 14.9 ms gap has its debit committed in the same critical section, T_CE ≤ 100 µs, true draw ≤ booked debit (model: 0 under-booked of 8713170)**; session debit ≤ STARVE 11.92 + RF 10.74 + RST 13.10 mJ at 40 cd/m² (rev 7; rev 6 13.41 + 12.08 + 14.74 at 45); (vi) ≤ 4 counted enables, then LOCKED (retry_limit) until a cold power-up; RTC counter survives each reset; (vii) detected at P-OC8; (viii) **0 starve locks**, RF ledger < 100 ms at the end of each legal session | session debit > 35.8 mJ (11.92 + 10.74 + 13.10); a STAT_LD edge after a > 15 ms gap without a prior RTC pre-commit; **T_CE > 100 µs or any STAT_LD edge not issued by `poll_strobe()` (rev 8)**; a true draw above the family DU6 term; any starve lock in (viii) (a gate stop, UX #8 7685655547)
| IL6 permit defaults and levels | pull-up open; Q99 open and short; U127 stuck; power-up ramp; S31 reset | as the §2.5 truth table; byte-2 detection | BL_EN_out high with permit 0 |
| **IL7 I²C lock path** | (i) NACK injection on U127 (address jumper); (ii) SDA held low (bus stuck); (iii) U127 output forced against the register (stale read-back); (iv) a read-back from a poll that started before the ACK; measure from the deciding poll to UI_ALLOW, PANEL_RST and BL_EN | write effect ≤ 12 ms incl. recovery; on an unconfirmed write PANEL_RST and BL_EN low ≤ 1 poll (branch forced through PANEL_RST_out), UI_LOCK_FAIL raised, write retried each poll; (iv) not accepted as confirmation; ARMING timeouts land in STUCK_OFF and are not counted | BL_EN high or PANEL_RST released with an unconfirmed UI_ALLOW write; **rev 8: backlight up in READY before the CLR_ARM = 0 read-back (inject a NACK and a stuck-1 P2 at the READY write: fail dark, UI_LOCK_FAIL)** |
| IL8 LED shutoff path | BL_PWM high, BL_EN_out driven low by each source (BL_EN, WDO, Q99, companion pin); measure LED current and TPS61169 SW | LED current < 1 mA within 1 ms; SW stops ≤ 3 ms; no DC LED current with the boost off at V_BR max | LED current > 1 mA after 5 ms |
| IL9 reset classes and supply return (rev 5: scored from reset assertion; rev 6: reset-at-clear cases; rev 7: AC return) | with UI_ALLOW = 1 and SHED clear in READY, a branch fault present and absent; **and in ARMING (rev 6, reset-at-clear):** a test build stops and resets the S31 with the off timer at threshold, T_UP crossing at −5 / 0 / +5 / +20 / +40 ms from reset assertion (C_T pre-charged by a timed trip), PANEL_RST and UI_ALLOW retained high (no-WDO classes), pad released and retained; V_SYS POR, S31 BOD (supply dip), WDO (WDI stopped), `esp_restart`, panic, IWDT, TWDT, MWDT, RTC-WDT, and an S31 hang without a reset; each run twice, with the PANEL_RST pull-down fitted and **removed** (GPIO24 not credited); scope STAT_LD, POLL_ALLOW, PANEL_RST, FORCE, OC_OK, U90 EN, CTRL, LED current, U94 EN, RADAR_EN, U117 Q, **U133 output and T_UP** from **reset assertion** (the reset pin or the trigger event) to the first confirmed read-back; **rev 7 supply-return cases:** in READY (latch clear) drop RUN_ON_AC for 0.5 / 5 / 20 / 60 / 200 ms with and without a no-WDO reset inside the drop (families A, C), in ARMING with CLR_ARM retained 1 across a reset (B), and SUP_OK dips (A0); scope RUN_ON_AC, SUP_AC_OK, CLR_ARM and TRIP_SEEN too; **rev 8 short pulses (A2):** in ARMING, SUP_OK pulses of 1 µs, 10 µs, 0.1 ms, 1 ms and 2.1 ms at 0.1 / 0.3 / 0.45 s after the release write; scope C_T, T_UP, SUPPLY_SEEN | for every class: POLL_ALLOW low and FORCE high **≤ 45 ms** after reset assertion; LED current < 1 mA ≤ 46 ms; U90 EN low ≤ 48 ms; radar island off **≤ 49 ms** (EN + T_OFF_HW; rev 5 said 46); **no U90 EN rising edge and no U133 clock edge after reset assertion** until the app's first poll (rev 6, reset-at-clear cases included); none rise before the confirmed UI_ALLOW write and the PANEL_RST release; then a full T_off ≥ 0.447 s; **rev 7: no U90 EN rise after an AC return in READY** (only via SUPPLY_WAIT → ARMING, ≥ T_off after the return); counter per §2.6.2 (abnormal classes count, `esp_restart` not); HA receives the reset reason; **A2: T_UP ≥ 0.447 s after the release write for every pulse, no clear before the next STAT_LD edge with CLR_ARM = 1, SUPPLY_SEEN = 1 after every pulse** | any U90 EN rise after reset assertion before the confirmed write; any U90 EN rise at an AC return without an armed poll; any branch, LED or radar on later than 48 / 46 / 49 ms after reset assertion; **A2: T_UP < 0.447 s from the release write** |
| IL10 lock FSM, counter and ARMING (UX) | 5 OC trips within 10 min; 4 trips then 10 clean minutes; screen sleep between trips; STUCK_OFF twice in a row; touches during LOCKED, at the hold-off end and during ARMING; panel re-init (PANEL_RST pulse) in READY; **rev 7:** AC interruptions of 0.1 / 1 / 5 s in READY (SUPPLY_WAIT), 11 in 10 min, and an injected trip with TRIP_SEEN forced 0; **rev 8 (UX B1/B2, parts F4):** (a) an AC return (RUN_ON_AC low 1 s) and (b) a supervisor-only SUP_OK dip (MODE stays 0) tested separately; (c) a dip while the screen is asleep; (d) a dip that outlasts the session sleep timeout; (e) a dip while awake that returns before the timeout, with an edit in progress; (f) 10 witnessed dips in 10 min; (g) an unexplained drop (SUPPLY_SEEN forced 0, no P3 pulse); (h) a dip ending inside a P3 pulse; (i) SUPPLY_SEEN held 1 with MODE = 0 for 6 s; touches during SUPPLY_WAIT and auto-ARMING | counter per episode in RTC, READY trips only; 4 → retry_limit until a cold power-up (≥ 4.3 s off); reset after 10 min in READY; sleep does not reset it; first touch after the hold-off = ARMING only, further touches discarded, no restart; backlight at READY on a full Home frame ≤ T_ARM 1.35 s + one frame; `display_fault` causes and HA repairs per §2.6.2; **AC return: SUPPLY_WAIT, not counted, no cause, auto-ARMING, backlight ≤ T_ARM 1.35 s + one frame after the return; > 10 in 10 min → STUCK_OFF**; **rev 8:** (a) and (b) both enter SUPPLY_WAIT on byte 3 = 0xFF and leave only on 0x00 after a fresh P3; (c) and (d) the branch re-ARMs but the backlight stays dark, the next wake lands on Home; (e) the backlight returns at READY on the same screen with the edit kept; (f) STUCK_OFF cause low_line, "Screen was off · 24 V kept dropping out", 30 s hold-off + touch, not counted; (g) STUCK_OFF branch_not_ready; (h) SUPPLY_WAIT; (i) STUCK_OFF branch_not_ready after 5 s; touches discarded | backlight before READY; a timeout counted; a supply drop counted (TRIP_SEEN = 0); **rev 8: the backlight lit by an AC return alone ((c), (d)); branch_not_ready shown for (f); a touch acted on while dark** |
| RAD-VA6 state D with real frames and TX (rev 7; rev 8 late-start cases; release-blocking) | state D (P_CAP, continuous RX), Wi-Fi at max traffic (iperf), radar AWAKE free-running; branch enables from **every** path: unlock trial, DU8 re-arm (shortest qualification), boot, PANEL_RST release, OC retry, AC return, and a companion reset forced mid-frame; RF detector or near-field probe on the 2.4 GHz antenna, companion FRAME debug pad, A121 ENABLE, U90 EN pad, U117 Q; terminal V/I true-RMS sliding 200 ms; log per enable: **last frame end, U90 EN fall, U90 EN rise, next frame start, every RF start**; **(rev 7) directed worst alignment:** 33 VAC, C −20 % part, U90 enable timed from a zero-cross trigger 0.75 ms into the rectified half-cycle, a burst 193.5 ms after the enable (17 dBm under the cap) and the RADAR_EN edge 2 ms after it, then scanned ±0.5 ms (e, b) and ±3 ms (τ); the rev 6 point (5.25 / 197 / 2 ms) is kept as a second directed case; **(rev 7) TX cap:** log the S31 Wi-Fi TX power setting (`esp_wifi_get_max_tx_power`) and the RF detector amplitude with every RF start, from 300 ms before each enable to 1.2 s after the first READY poll; repeat the directed case with the island power-up delayed 0.1 / 0.5 / 1.1 s; **(rev 8) late radar starts:** a test hook raises RADAR_EN at the cap release − 10 ms, at the release, at + 10 ms and at 1.3 / 2.0 / 3.0 s after the enable, and forces a companion-only NRST reset at 1.5 s; also a Wi-Fi restart inside the window (t_cv invalidated); **(rev 6) paced DU1 ledger subtest:** a DU1 session with paced frames (FW-RADAR-DU1-PACE) and the DU3/DU9 radio blocks, logging U131, the RF and STARVE ledgers | every window ≤ 3.25 VA from 1 s; for every enable: last frame end ≤ EN fall + 1 ms (island off, U117 cleared); EN low ≥ 208 ms on DU8 re-arms (FW-DU8-GAP) and ≥ 0.447 s on latch paths; first frame ≥ 235 ms after the EN rise (FW-RADAR-BOOT-QUIET) and A121 ENABLE low until then; no frame between EN fall + 1 ms and EN rise; DU8 clean recovery ≤ 373 ms and T_BL_MAX 800 ms unchanged; the directed case ≤ 3.25 VA (rev 7 model 3.21005, bound 3.2115); **no RF burst above 17 dBm from 210 ms before any enable to 1.1 s after the first READY poll**; **rev 8: no RADAR_EN rise without a verified cap ≥ 210 ms old, and no burst above 17 dBm until 1.1 s after the last RADAR_EN rise (both sides of the release ± 10 ms); after a Wi-Fi restart RADAR_EN waits for a fresh t_cv**; paced DU1: RF ledger < 100 ms at the session end, no starve lock | > 3.35 VA; a 21 dBm burst inside the TX-cap window; **a RADAR_EN rise outside a verified cap window (rev 8)**; a frame start < 235 ms after an EN rise; EN low < 208 ms before a re-enable; paced DU1 RF ledger ≥ 100 ms or a starve lock

| **L-DEG degraded-session ceiling (rev 7, ruling D2; with P-QB4)** | DU1 session on the store at 17.5 VAC; backlight at the degraded ceiling, ALS bright and dark; measure store power on the TPS61021A input (coulomb count over ≥ 10 s) and the luminance | ceiling 40 cd/m² (ALS bright), min(40, night cap) (ALS dark); **store power ≤ P_LED_MAX10 109.2 mW** at 40 cd/m² | store power > 109.2 mW (lower the ceiling before apply; the reserve is not changed) |

P-CAP3-R is kept as written.

## 6. Apply touch list (after approval)

- **Contract:**
  - §11 radar/VA rows;
  - §12 BRANCH_ON′ (AND3 with PRE̅), BL_EN_out, TPS61169 CTRL = BL_PWM ∧ BL_EN_out, **FORCE = ¬(SUP_AC_OK ∧ PANEL_RST_out ∧ POLL_ALLOW)** (U126 inputs SUP_AC_OK = SUP_OK ∧ RUN_ON_AC from U134A (rev 7), PANEL_RST_out and U132 Q), U132 wiring (A̅ = STAT_LD GPIO43 (rev 7; was GPIO2), B = V_SYS, CLR̅ = UI_ALLOW, 330 k / 100 nF, t_w 25–45 ms), PANEL_RST pull-down 4.7 k, and the level-set preset with the **poll-clocked clear** (U124 CLK = U133 ¬STAT_LD, D = U125 NOR(OC_OK, T_UPA), T_UPA = T_UP ∧ CLR_ARM from U134B (rev 7), CLR̅ tied high);
  - §11a status byte 2 (bit 4 VBR_LOW_SEEN, **bit 5 TRIP_SEEN** (rev 7); far-end stage, existing bits unmoved);
  - DU6 (rev 7 at the degraded-session ceiling 40 cd/m², P_LED 107.4 mW: STARVE ≤ 11.92 (50 + 61 ms), LEGAL-RF ≤ 10.74 (RF_CAP 100 ms), RST ≤ 13.10 mJ per DU1 session; DU8 per shed 93.44 mJ incl. both mixed boundaries and the 2 ms recovery; allocation 0.6541 J; total 0.6899 J of 0.779 J, margin +89.1 mJ (11.4 %); bench limit P_LED_MAX10 109.2 mW; the hang allowance is replaced by the RST charge under FW-POLL-LEDGER, U132 and the clocked clear; no reset cap);
  - DU8: FW-UI-LOCK rev 7 (BOOT/LOCKED/ARMING/READY/STUCK_OFF/**SUPPLY_WAIT**, T_ARM 1.35 s, CLR_ARM written with UI_ALLOW at ARMING and cleared at READY/timeout, TRIP_SEEN classification, confirmed-write rule, PANEL_RST fallback, poll-gap rule), FW-UI-STARVE rev 6 with U131, the ledgers (both mixed SHED boundaries, the resumed-task RST charge) and the no-nuisance classes, FW-POLL-LEDGER, the rev 5 reset-class table (from reset assertion) and boot order, FW-DU8-GAP, and **the ARMING path, worded "≤ T_ARM + one frame" (ruling A1), as the labelled exception to the ≤ 300 ms dark-touch target**;
  - **rev 7 degraded session (ruling D2; UX #8 7687821298):** the backlight ceiling in a degraded session is 40 cd/m², and the lower of 40 and the night cap when the ALS reads dark; the contract and firmware use the term **"degraded session"**, never "hold-up", for this state;
  - **rev 7 AC return (F-R7-1, UX to confirm):** after an AC interruption ridden through by the hold-up, the backlight returns ≤ T_ARM + one frame after the AC return (SUPPLY_WAIT → ARMING, no touch, no message, not counted);
  - H-VA-FAULT closure criteria (P-OC/IL rows, RAD-VA6).
- **Contract DU8, firmware rulings Q-FW-61/62 (#5 7680535536):**
  - a watchdog-expiry dark is not a persistent shed;
  - one dark attempt, then the persistent path;
  - SHED = 1 read while dark does not start T_BL_MAX;
  - the poll watchdog is armed after any valid poll;
  - the backlight stays low before the first valid poll.
- **Contract DU8 / firmware, FW-UI-LOCK UX conditions (UX approval #8
  7681831744; ux-wake-buffer v1.4 §6.1, ux/g2a-wake @ 03f7f98):**
  1. touches while locked are discarded (no UI action) and do not extend the
     hold-off;
  2. after unlock, the lock cause message is shown once;
  3. HA gets display_state = locked and a display_fault sensor carrying the
     cause; presence is reported as unknown;
  4. HA raises a repair for an over-current lock (rule c) or any lock longer
     than 10 min;
  5. a power cycle gives one immediate trial; the hold-off is not kept across
     reboot;
  6. the hold-off resets to 30 s after 10 min unlocked.

  Lead rulings on the two conflicts (#8, 2026-12-13):
  - **Condition 5:** only a **cold power-up (POR)** gets the immediate trial;
    that starts a new DU1 session, so the DU6 per-session bound holds. A
    **warm S31 reset** gets no immediate trial; lock state, hold-off and
    counter are kept in **RTC memory** (cleared only by POR). Rev 4: abnormal
    warm resets count as a trip in the episode, `esp_restart` does not
    (F-R4-5).
  - **Condition 1 / unlock trigger:** a touch is the unlock trigger. Touches
    before the hold-off expires are discarded; the first touch after expiry
    starts the trial and causes no other action (matches UX's text).
- **Contract DU8 / firmware / HA, rev 3 UX review (#8 7682902984) and the
  counter ruling (#8 7682909049):**
  - counters per lock episode in RTC; READY trips only; reset after 10
    continuous minutes in READY; sleep does not reset; 4 → retry_limit until a
    cold power-up, immediate repair, heating unaffected;
  - one `display_fault` sensor, cause ∈ {low_line, display_overcurrent,
    branch_not_ready, starve, retry_limit}, mapped from UI_SHED_PERSIST,
    UI_OC_FAULT, UI_BR_NOT_READY and UI_BRANCH_FAULT; branch_not_ready repair
    on the 2nd STUCK_OFF in a row or > 10 min, then the (c) power-fault alert
    after a later successful trial; starve info "Screen was off · power supply
    was weak", ≥ 3 in 24 h → alert + repair; UI_LOCK_FAIL a separate
    diagnostic with the repair "have the thermostat checked" (ux-wake-buffer
    v1.5 §6.1.1 @ dc8a2ac);
  - ARMING touch rule (§2.6.2);
  - **rev 4 UX approval nits (#8 7684333837):** (1) a warm reset with an
    invalid RTC CRC goes to LOCKED and reports `display_fault` =
    `branch_not_ready`; (2) the last lock cause is kept in flash with the
    diagnostic counters, so the first successful trial after a `retry_limit`
    power cycle shows the power-fault alert once;
  - repair text (UX, 7684333837): "Thermostat screen is off until it is
    restarted. Turn the thermostat's power off for at least 10 s (breaker or
    transformer), or remove it from the wall plate for at least 10 s. Heating
    and cooling still work.";
  - cold power-up: "off for at least 10 s" (§2.6.5);
  - **ux-direction §4:** add the rows "Display locked: not ready"
    (branch_not_ready) and "Display locked: supply weak" (starve) — UX owns
    the text; electronics only lists them.
- **Firmware and contract DU8 (rev 8 additions):**
  - **FW-WIFI-TXCAP-WIN rev 8** (§3.3): t_cv = time the 17 dBm cap was set and read back (`esp_wifi_get_max_tx_power` ≤ 68); any Wi-Fi start, stop or mode change invalidates it; **every U90 enable path needs now − t_cv ≥ 210 ms** (DU8 clear = max(qualification end, detection + 0.211 s, t_cv + 0.210 s); ARMING writes UI_ALLOW/CLR_ARM only with t_cv valid, T_ARM from that write); **RADAR_EN is raised only by the cap-window code path with t_cv ≥ 210 ms old**; the cap is held until max(first READY poll, last RADAR_EN rise) + 1.1 s; a cap verify failure takes the persistent (dark) path;
  - **FW-POLL-LEDGER rev 8** (§2.6.4): `poll_strobe()` in IRAM, one critical section: systimer read; gap > 14.9 ms → RTC debit 61 ms (sequence + CRC + barrier); GPIO43 low ≥ 1 µs then high; store the edge time; the only code that touches GPIO43;
  - **CLR_ARM confirm** (§2.6.2): CLR_ARM = 0 written and read back 0 (input register, read after the ACK) before the backlight rises; unconfirmed → fail dark, UI_LOCK_FAIL;
  - **SUPPLY_SEEN / SUPPLY_WAIT rev 8** (§2.6.2, §2.7): read byte 3 (0x00 / 0xFF, else invalid poll); READY drop classification (witnessed → SUPPLY_WAIT; unwitnessed with a P3 overlap → SUPPLY_WAIT; else STUCK_OFF branch_not_ready); ARMING with SUPPLY_SEEN = 1 → SUPPLY_WAIT; exit on 0x00 read after a fresh P3 with MODE = 0 and SHED = 0; T_SW_MAX 5 s → STUCK_OFF branch_not_ready; SUP_OK low also presets LL_SHED (unchanged);
  - **STUCK_OFF cause (UX B1):** 10 SUPPLY_WAIT entries in 10 min → STUCK_OFF with cause **low_line** if any entry was witnessed ("Screen was off · 24 V kept dropping out", 30 s hold-off + touch, not counted), branch_not_ready only if none was;
  - **Supply return and the screen (UX B2):** record awake/t_sleep at SUPPLY_WAIT entry; always re-ARM; backlight at READY only if awake at entry and now < t_sleep (same screen, edits kept); otherwise dark, the session ends, the next wake goes to Home; an AC return alone never lights the screen;
  - **Contract DU8 (UX nit; ux-wake-buffer v1.9 §6.1.5 @ b62ba4e):** touches are ignored while dark (SUPPLY_WAIT and auto-ARMING); the screen returns on the same screen with edits kept if the session is live, otherwise on Home;
  - **Contract §11a:** status byte 3 = SUPPLY_SEEN (U123 SER), validity rule.
- **Firmware (rev 7 additions):**
  - **FW-WIFI-TXCAP-WIN** (S31, ruling S1, §3.3): Wi-Fi TX ≤ 17 dBm whenever the display branch is not READY, set ≥ 210 ms before any U90 enable path proceeds and held until 1.1 s after the first READY poll; confirmed with `esp_wifi_get_max_tx_power` before the enable path proceeds (a failed read-back holds the enable); RAD-VA6 logs it;
  - **FW-POLL-LEDGER rev 7** (§2.6.4): before any STAT_LD strobe that follows a gap > 15 ms, commit T_RST_CHG 61 ms to the RTC ledger (CRC), then strobe; refund only on a later valid bit 4 = 0;
  - **SUPPLY_WAIT and TRIP_SEEN** (§2.6.2): counted trip needs TRIP_SEEN = 1; TRIP_SEEN_CLR̅ pulsed at ARMING entry; OC_OK = 0 with TRIP_SEEN = 0 and no poll gap → SUPPLY_WAIT (uncounted, auto-ARMING when MODE = 0 and SUP_OK = 1, > 10 in 10 min → STUCK_OFF);
  - **CLR_ARM** (U127 P2): written 1 with UI_ALLOW at ARMING entry, 0 at READY and at the ARMING timeout; boot writes it 0 with UI_ALLOW = 0 before the first poll;
  - **Pin swap:** STAT_LD → GPIO43, DCX → GPIO2 (board HAL, contract §14.7 pin table);
  - **Q-FW-63** (#5 7687243212): S31 power-up to reset release ≤ **300 ms** worst case for the firmware hold-timer check (answered in the margin note #8 7687782643);
- **Firmware (new rules):**
  - ~~FW-RADAR-EN-HOLD~~ (rev 4) **withdrawn in rev 5**: not added anywhere.
  - **FW-RADAR-BOOT-QUIET** (companion, rev 5, §3.3): from its own POR the
    companion keeps A121 ENABLE low and starts no frame for 8000 LSI cycles
    (≥ 235 ms at LSI max), in Stop 2 after a ≤ 5 ms run; no state crosses an
    EN low. Companion firmware rule in cr3-radar.md.
  - **FW-DU8-GAP** (S31, rev 5, §3.3): the DU8 SHED clear pulse is issued at
    max(qualification end, first SHED = 1 poll + 211 ms), inside the existing
    150 ms pulse window; contract DU8 records it (recovery ≤ 373 ms, T_BL_MAX
    800 ms unchanged).
  - **U132 poll one-shot and the rev 5 boot order** (§2.6.3): UI_ALLOW = 0
    written before any 165 poll; first valid poll confirms; PANEL_RST
    released after; a poll-gap drop (previous valid poll ≥ 20 ms old) is not
    counted and goes to STUCK_OFF (§2.6.2).
  - **HA reset reason** at every boot; abnormal warm resets counted;
    deliberate restarts not issued in DU1.
  - **FW-UI-STARVE rev 5 ledgers** (§2.6.4): serialised snapshot/clear, DU8
    per-shed ledger, capped LEGAL-RF (100 ms) and RST (2 × 61 ms) ledgers,
    STARVE cap 50 ms, ledgers reset only at a new DU1 session.
  - **FW-POLL-LEDGER** (S31, rev 6, §2.6.4, §3.6): STAT_LD is pulsed only by
    the ledger task, after it has processed the previous snapshot (ledger
    update, lock decision, BL_EN write); no ISR, timer callback or DMA drives
    it. The strobe stays low ≥ 1 µs (**FW-POLL-STROBE**). A poll after a gap
    > T_GAP_CNT 20 ms without a reset is charged T_RST_CHG like a reset.
  - **FW-RADAR-WIFI-SEP** (ruled #8 7682873568): recorded as not load-bearing.
  - **FW-RADAR-DU1-PACE** (§2.6.4): DU1 frames only on S31 FRAME_GO, ≥ 19 ms
    clear of radio blocks.
  - Boot and reset rules (§2.6.3): bootloader hook, no GPIO43 edge before the
    app's first poll (rev 6: load-bearing for the clocked clear), UI_ALLOW = 0
    and PANEL_RST = 0 written before that poll, confirmed write
    before the PANEL_RST release, no gpio_hold, no deep sleep, no CPU-only
    resets, PANEL_RST pulses ≥ 5 ms.
- **Q-R16:**
  - F-R first (range floor 0.5 m);
  - F-C (dwell ≤ 0.30 s) only if the T1–T6 rerun with F-R still shows a rear
    wake.

  Record this in the contract §12a and parts hold registers and in the P-RAD2
  Path F text.
- **Parts:**
  - §14.2 gate list (**rev 8: U136 SN74LVC1G74DCUR SUPPLY_SEEN** (PRE̅ = SUP_AC_OK, D = CLK = GND, CLR̅ = U127 P3, Q → U123 SER, which was GND); **rev 7: U134 SN74LVC2G08DCUR** (A: SUP_AC_OK, B: T_UPA), **U135 SN74LVC1G74DCUR** TRIP_SEEN; U127 P2 CLR_ARM 4.7 k pull-down, P3 TRIP_SEEN_CLR̅ 10 k pull-up), U121 1G11, U124 and U131 1G74 (U124 rev 6: CLK = U133,
    D = U125, CLR̅ tied high), **U125 1G02 NOR** (rev 6, was 1G00), U126 1G10
    with inputs SUP_OK, PANEL_RST_out, POLL_ALLOW, U128 1G02, U129 1G32,
    U130 1G08, **U132 1G123 + C98** (rev 5), **U133 1G14** (rev 6); GPIO43
    STAT_LD gains the U132 A̅ and U133 loads;
    PANEL_RST_out gains the U126 load; the stale "BL_EN_out = BL_EN ∧ WDO ∧
    SHED̅" row at line 1898 → BL_PERMIT);
  - §14.7 I²C map (U127 0x41, address map per Q-R19; P0 UI_ALLOW, P1
    STARVE_CLR̅); U127 power-up default locked (4.7 k UI_ALLOW pull-down;
    ≈ 2.3 mW inside the 7.5 mW plan-parts allowance); GPIO24 PANEL_RST row
    notes the FORCE second-path role and the **4.7 k** pull-down (lead ruling;
    GPIO24 release at reset not credited);
  - §17.2 single-fault table (O2 column);
  - §17.8 truth table;
  - §18.11;
  - §31 cost.
- **BOM:**
  - quantities on lines 28, 29, 30 and 33;
  - RILIM value;
  - rows OC1–OC17 (OC9 U125 now 1G02, OC13 U132, OC14 C98, OC15 U133, **OC16 U134 2G08, OC17 rev 7 passives**; SN74LVC1G74 quantity **+4 incl. U135 and U136 (rev 8)**, +1 × 100 nF (rev 8); D96 and Q98 not added); PANEL_RST pull-down 4.7 k.
- **Bench delta v9.0:** rev 8 adds the P-OC8 release-blocking pin-quiet qualification (GPIO43, GPIO23, U127 P2) and the U136 rows, IL5 F4d, IL7 CLR_ARM confirm, IL9 A2, IL10 rev 8 cases (a)–(i) and RAD-VA6 late radar starts; P-OC1…9 (P-OC4 scoped stops, READY ≤ 1 / ARMING ≤ 5 enables and the clock check (vii); P-OC8 U132/U133/U134/U135, the AC blip and the GPIO43/GPIO23 ROM scopes), IL1…10 (IL5 rev 7 families incl. F4c, IL9 from reset assertion with the reset-at-clear and supply-return cases, IL10 SUPPLY_WAIT), RAD-VA6 rev 7 (TX-cap log, directed rev 7 and rev 6 alignments, paced DU1 ledger subtest, boot quiet, DU8 gap) and L-DEG (P_LED_MAX10).
- **cr3-radar.md:**
  - FW-RADAR-VA cites the interlock (no credit);
  - FW-RADAR-EN: fresh edge after OC_OK, not counted; U117 CLR̅ = BRANCH_ON′ (= the U90 EN net) recorded as the causality the state D bound relies on;
  - FW-RADAR-BOOT-QUIET and FW-RADAR-DU1-PACE in the companion rules (no EN-HOLD);
  - §1.3 spare GPIO stays 0 (consistent).
- **RAD-VA3:** already corrected in this commit (alignment).

## 7. Open items and flags

- **Q-R18 (lead): ruled** (#8 7681802664). An S31 ordering error is a single
  fault, judged against the single-fault limits. IL3 is scored that way with a
  forbidden radar state (§3.3).
- **Q-R19 (lead): ruled** (#8 7681802664). U127 PCA9536 accepted, subject to
  the address map (§2.6.1: no collision) and a fail-safe power-up default
  (§2.6.1: 4.7 k pull-down, locked until the first confirmed write; value
  checked against SCPS125H I_IL).
- **UX:** FW-UI-LOCK approved with 6 conditions (#8 7681831744); rev 4
  APPROVED (#8 7684333837) with two apply-time nits (§0.5, §6). Rev 5
  APPROVED (#8 7685655547), F-R5-2 included; IL5 (viii) stays a gate stop.
  Rev 6 changes no user-facing behaviour. Rev 7 changes one: **F-R7-1**
  below (AC return), for UX to confirm; the degraded-session ceiling and the
  "≤ T_ARM + one frame" wording are UX's own rulings (#8 7687821298).
- **UX (rev 8):** B1, B2 and the touch nit are adopted as UX wrote them
  (#8 7690354862; ux-wake-buffer v1.9 §6.1.5). F-R8-4 asks UX to confirm two
  derived details.
- **Flags (rev 8):**
  - **F-R8-1 (release-blocking, lead ruling #8 7690907755)** P-OC8 pin-quiet
    qualification of GPIO43 (STAT_LD), GPIO23 (BL_EN) and U127 P2 (CLR_ARM).
    Replaces F-R6-3 and F-R7-3. Not verifiable from the S31 TRM in hand; a
    bench result only.
  - **F-R8-2** U136 SN74LVC1G74DCUR is a fourth use of an existing BOM line;
    LCSC stock for the larger quantity is [verify] at apply; the Nexperia
    74LVC1G74DC alternate pinout is [verify].
  - **F-R8-3** `poll_strobe()` T_CE ≤ 100 µs is credited, ≤ 5 µs expected
    [verify, IL5 F4d]. The critical section must not include flash access
    (IRAM only) or a blocking I²C/SPI call.
  - **F-R8-4 (UX)** Two derived rules for UX to confirm: (a) T_SW_MAX 5 s
    (supply never seen back with MODE = 0 and SHED = 0 → STUCK_OFF
    branch_not_ready); (b) mixed 10-in-10 runs (some entries unwitnessed via
    the shared-P3 rule) report low_line.
  - **F-R8-5** Shared P3 (U135 and U136 cleared by one pulse): a dip ending
    inside a P3 pulse can be cleared unseen. The classification rule (an
    unexplained drop overlapping a P3 pulse goes to SUPPLY_WAIT) makes that
    case uncounted and recoverable; it can never produce an extra enable
    (the SUPPLY_WAIT exit still needs 0x00 after a fresh P3). A separate P3
    for U136 would need the last spare U127 pin (none left) [lead: accept].
  - **F-R8-6** State D margin still rests on FW-WIFI-TXCAP-WIN around the
    U90 enable (F-R7-5). The rev 8 late-start rule (RADAR_EN only inside a
    verified cap window) is **not** load-bearing: with it broken, late starts
    reach 3.20813 VA, below the rev 7 bound. RAD-VA6 rev 8 tests both sides of
    the release anyway.
- **Flags (rev 7):**
  - **F-R7-1 (UX)** After an AC interruption that the hold-up rides through,
    the supply-return preset trips the latch, so the backlight comes back
    through SUPPLY_WAIT → ARMING: dark for ≤ T_ARM 1.35 s + one frame after
    the AC return, with no touch, no message and no count (it was immediate
    in rev 6). More than 10 such returns in 10 min → STUCK_OFF
    (branch_not_ready). UX to confirm the wording and the 10-in-10-min limit.
  - **F-R7-2** U134 SN74LVC2G08DCUR and U135 SN74LVC1G74DCUR (second 1G74 role)
    LCSC stock and price not checked this rev [verify LCSC]; a
    footprint-compatible VSSOP-8 alternate for U134 is not yet named (Q-E4
    applies before apply).
  - **F-R7-3** The clocked clear and the BL_EN interlock rely on **GPIO43
    (STAT_LD) giving no falling edge and GPIO23 (BL_EN) no rising edge** from
    reset assertion to the first app poll on every reset class. The quiet
    behaviour of GPIO43 through ROM is not yet confirmed from the S31 TRM or
    a ROM log [verify]. F-R6-3 stays open as this item; P-OC8 makes either
    edge a stop. Rev 7 adds CLR_ARM as a second term: D needs CLR_ARM = 1,
    which POR holds at 0 (4.7 k pull-down) and READY/timeout write to 0, so a
    stray STAT_LD edge outside ARMING cannot clear the latch; in ARMING with
    CLR_ARM retained across a warm reset, U132 POLL_ALLOW still forces (IL9
    rev 7 A/B/C/A0 all 0).
  - **F-R7-4** DU6 margin **+89.1 mJ (11.4 %)** depends on the degraded-session
    ceiling (P_LED 107.4 mW at 40 cd/m²) and on TPS61021A efficiency: 2 %
    lower efficiency gives 9.7 %, below the 10 % target. L-DEG measures store
    power against P_LED_MAX10 109.2 mW before apply.
  - **F-R7-5** The state D margin (38.5 mVA) relies on FW-WIFI-TXCAP-WIN being
    obeyed by the Wi-Fi driver (set and read back with the ESP-IDF API). It is
    a firmware rule, not hardware; RAD-VA6 logs TX power and fails on a 21 dBm
    burst inside the window.
  - **F-R7-6** IL9 D2 (a GPIO23 BL_EN rising glitch during ROM) is unchanged:
    95 runs with the LED on ≤ 44.9 ms. It is counted in the DU6 RST
    ledger at the rev 7 P_LED.
  - **F-R7-7** U135 stuck-0 means a real trip is read as a supply event
    (SUPPLY_WAIT, uncounted). It is bounded by the 10-in-10-min limit, then
    STUCK_OFF; P-OC8 covers it. Stuck-1 counts every READY drop as a trip,
    which fails toward retry_limit (safe).
  - **F-R7-8** Worst single fault from 1 s: 5.081 VA sampled, bound **≤ 5.09 VA**
    (margin ≥ 10 mVA; rev 6 16 mVA). The bang-bang hold model is sensitive to
    its target, so rev 7 sweeps it (§3.2); P_ADD 10.2 mW costs ≤ 4 mVA. Still
    thin; P-OC5 carries the extremal shape.
  - **F-R6-1** superseded by the rev 7 state D (38.5 mVA); **F-R6-2** closed
    by ruling D2 (DU6 11.4 %); **F-R6-4** closed by ruling A1 (53 ms).
- **Flags (rev 6):**
  - **F-R6-1** State D sampling bound **3.2461 VA**, margin **3.9 mVA**
    (swept worst 3.24437 VA at e 5.25 ms, τ 197 ms, b 2 ms; 33.0 VAC, C ×0.8,
    R_S ×0.95). Supersedes the 10.5 mVA of F-R5-1. The reviewer's 3.24398 VA
    is below the swept worst; at the reviewer's stated alignment this model
    gives 3.23247 VA (difference not reconciled; the bound covers both).
    RAD-VA6's directed case is release-blocking. No design lever is applied
    in this plan.
  - **F-R6-2 (lead)** DU6 margin **+2.9 mJ** (0.4 %). Lead question "cap or
    budget": **budget** (no reset cap, no user-facing change). Fallback: a
    per-session reset cap (+6.9 mJ), which locks the display after the 2nd
    abnormal warm reset and needs UX.
  - **F-R6-3** The clocked clear relies on **no GPIO43 (STAT_LD) falling edge
    from reset assertion to the first app poll**, through ROM and the
    bootloader, for every reset class [verify the S31 ROM/IDF behaviour]. If
    one occurred, 22956 of 33810 IL9 runs would get a fresh enable. P-OC8
    makes it a stop. Fallback at Gate 2b: move STAT_LD to a pad documented
    quiet through ROM [verify].
  - **F-R6-4** (closed in rev 7 by lead ruling A1: T_ARM 1.35 s, margin 53 ms) T_ARM margin was **3 ms** (need 1.297 s against 1.30 s). If U132
    t_w or T_off characterisation moves, T_ARM must grow, which lengthens the
    worst ARMING dark time (UX-visible; would be flagged).
  - **F-R6-5** **FW-POLL-LEDGER is load-bearing** for DU6 (the hang credit).
    A timer-, ISR- or DMA-driven STAT_LD would break it; code review, the
    P-OC4 (vi) test build and the IL5 resumed-task case check it.
  - **F-R6-6** U133 SN74LVC1G14DBVR and U125 SN74LVC1G02DBVR stock and price
    not checked this rev [verify LCSC]; U132 still [verify].
  - **F-R6-7** Rev 5 IL9 wrote radar off ≤ 46 ms; the correct bound is
    **≤ 49 ms** (U90 EN ≤ 48 ms + T_OFF_HW 1 ms). Corrected in IL9 and §1.
- **Flags (rev 5):**
  - **F-R5-1** (superseded by F-R6-1) State D margin **10.5 mVA** (3.2395 VA; thin). It rests on the
    U117 CLR̅ = U90 EN causality, FW-RADAR-BOOT-QUIET and FW-DU8-GAP; RAD-VA6
    is release-blocking. Replaces F-R4-8.
  - **F-R5-2 (UX)** A READY OC_OK drop whose previous valid poll is ≥ 20 ms old
    (a poll gap, e.g. a stalled task) goes to STUCK_OFF (branch_not_ready) and
    is not counted toward retry_limit, because U132 may have forced it. The
    user sees "not ready" rather than an over-current lock for that case.
  - **F-R5-3 (lead + UX)** Legal RF store draw: the LEGAL-RF ledger is capped
    at 100 ms per session. If P-QB4 shows steady in-window store draw in DU1,
    the display starve-locks after ≈ 4–10 windows. This also means DU3/DU6
    have no term for legal radio draw today (pre-existing). Lead question:
    accept the cap, or budget legal radio draw in DU6?
  - **F-R5-4 (UX)** The STARVE ledgers reset only at a new DU1 session, never
    at a supply recovery, unlock or warm reset. A second starve lock in the
    same session stays locked until the screen sleeps.
  - **F-R5-5** Worst single fault from 1 s is **5.084 VA** (margin 16 mVA).
    The extremal case (I_OS max until the filter reaches the trip maximum,
    then held there with TX + radar rest) is the true worst non-tripping
    sustained load. Rev 4's 4.992 understated it because that case tripped.
    A model correction, not a design change. P-OC5 adds the extremal shape.
  - **F-R5-6** (superseded by F-R6-2) DU6 margin **+9.9 mJ** of 0.779 J (1.3 %) with the rev 5
    ledgers (rev 4 +53.1 mJ with fewer ledgers).
  - **F-R5-7** U132 is new: LCSC stock, price, K factor and t_w at R_ext
    330 k / 100 nF [verify SCES416]; GPIO43 behaviour during ROM and the
    bootloader (no edge before the first app poll) [verify, P-OC8]; LSI
    34 kHz max for the boot quiet [verify DS11453]; C_ISL 47 µF [E].
  - **F-R5-8** IL5 F2/F4: a pre-shed or pre-reset draw that spans more than
    one snapshot before the shed or reset is seen is charged to STARVE and can
    lock: F2 1 of 135 at 14 ms and 3 of 135 at 26 ms pre-shed draw, F4 18 of 36
    with one reset and 36 of 36 with two (out §9). That is the cap acting on unexplained
    draw; no legal scenario produces it (§2.6.4 no-nuisance table).
- **Flags for the lead (rev 4):**
  - ~~F-R4-1~~ closed in rev 5: in-window draw is charged to the capped
    LEGAL-RF ledger (see F-R5-3).
  - **F-R4-2** P_LED power basis: a V_BR-side load fault (outside the O2 fault
    set, pre-existing) could draw up to the TPS61021A switch limit (3 A typ
    [verify max, SLVSDM0]).
  - **F-R4-3** PANEL_RST coupling: a panel re-init forces the branch off, so
    the display goes through ARMING (≤ 1.35 s dark from rev 7).
  - **F-R4-4** PANEL_RST level: closed in rev 5. The lead ruled 4.7 k, and
    U132 makes the pull-down a second path (GPIO24 is not credited).
  - **F-R4-5** Warm-reset counting: abnormal warm resets count as a trip,
    `esp_restart` does not. This reconciles "a warm reset counts against the
    cap" with "only READY trips count"; lead to confirm.
  - **F-R4-6** low_line and starve locks do not increment the retry_limit
    counter; UX/lead to confirm.
  - **F-R4-7** RTC CRC invalid without a POR reason → LOCKED with counter = 3.
  - ~~F-R4-8~~ superseded by F-R5-1 (EN-HOLD withdrawn).
  - **F-R4-9** Optional hardware PTA coexistence [verify]; not required.
  - Hung-firmware cold-start time ≈ 6.5 s is an estimate [E]; the user text
    uses 10 s.
  - The rev 3 STARVE rule would have nuisance-locked in legal DU1 radio
    (disclosed in §2.6.4; fixed in rev 4).
- **Rev 3 flags:**
  - **F-R3-1** TPS61169 DC path: with the boost off, V_BR → L → D → LED
    string must not conduct; needs the backlight string's low-current V_F
    > 3.5 V [verify Newhaven]. IL8 tests it.
  - **F-R3-2** UX re-review of the HA causes: superseded by §2.6.2 (rev 4) and
    the UX re-review above.
  - **F-R3-3** State D radar-step sensitivity: **closed** by the U117
    causality, FW-RADAR-BOOT-QUIET and FW-DU8-GAP (§3.3; 3.2395 VA with real
    frames). EN-HOLD is withdrawn.
  - **F-R3-4** Moot G row: an onset MODE episode in a corner whose baseline
    already has no HU5 window (§3.5).
  - The E CTRL gap is closed by +1 gate (U130). The permit itself still uses 0
    new gates.
- **Gate 2b:** SUP_OK release delay; U90 t_on min; R96 downstream minimums;
  PCA9536 POR ramp (SCPS125H Fig. 10-1) against the 3.3 V rail; TLV4041R5
  output type (push-pull or open-drain → T_UP pull-up); SPI3 clock for the
  third 165; S31 GPIO reset scope and pad default pull (not credited; U132
  covers it); GPIO43 during ROM/bootloader (F-R6-3); U132 t_w; U133 input
  threshold and the STAT_LD edge quality.
- **[verify]:**
  - STM32 FT pin with V_DD = 0 (injection leakage) and V_OL;
  - BSS138 R_DS(on) at V_GS 3.2 V and its leakage [E];
  - LVC t_pd skew (≤ 5 ns) and I_I; HC165 I_I;
  - WSLP TCR;
  - TLV3011 alternate;
  - PCA9536, 1G02, 1G10, 1G14 and 1G123 LCSC stock; PCA9536 V_POR; 1G123 K factor;
  - R96 open in the §17.2 list;
  - IDF `esp_restart` reset scope on the S31;
  - A121 datasheet revision (docs cite "DS v1.8"; this plan read v1.1;
    reconcile).
- **Thin stock:** U118 (429) and U123 SN74HC165PWR (15); alternates in §4.
- **Thin margins:** state D 3.9 mVA (F-R6-1); single fault from 1 s 16 mVA
  (5.084 VA, F-R5-5); DU6 +2.9 mJ (F-R6-2); T_ARM 3 ms (F-R6-4); normal with frames 0.047 VA
  from 1 s; S1 sensitivity +1.8 %.
- **H-VA-FAULT stays open** until P-OC5, P-OC6, IL3, IL5, IL7, IL9 and RAD-VA6
  pass on the bench.
