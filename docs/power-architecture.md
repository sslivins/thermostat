# Power architecture: C-powered thermostat, solid-state outputs (v7.2)

**v7.2 (2026-12-10): full Gate 1 review** (issue #1 comment 7605729958).
This round covers items 1, 3 (hardware part), 4, 5, 6 and the hardware parts
of item 8. Item 2 and the restart matrix (item 3) are in control-spec;
§9.1 gives firmware the hardware facts. Item 7 is a field hold.

| Item | v7.2 change | Where |
|---|---|---|
| 1 Single-FET short / half-wave | Terminal sense reads **both polarities**: synchronous ADC sampling replaces the polarity-gated peak detector. New FULL / HALF / OFF / OPEN / AMBIGUOUS states, a ≤ 1.0 s budget from physical onset, and a **pre-close probe** (new R_probe) that finds a shorted switch before Q_M ever closes | §5.7, §6 |
| 3 Notches | The largest notch the ACS misses is bounded at 3.3 ms, against an assumed ≥ 10 ms contactor dropout. Bench P3b checks it with load-contact monitoring; a fallback threshold is given. Restart facts for firmware | §4.1, §9.1 |
| 4 Cut paths | Both cut paths come **from one ARM latch** (not independent of ARM). Bounds for VDDP-loss turn-off and gate hold-off; WDI polarity, idle level and first kick; a non-actuating ARM high → low proof; P4 attributes the cut-off to HOLD_TRIP; ≤ 2.0 s scope; PF and LOWPK corners | §4, §5.5, §5.6 |
| 5 Ratings | F1/PTC1 topology fixed; F1 2.5 A T; SOA cases (worst phase, startup abort, Q_M opening at 2 A); leakage, TVS capacitance and clamp marked provisional; miswires bounded | §2.1, §2.3, §5.2 |
| 6 Power and hold-up | PF/η sensitivity; driver current at 2 × typical; a TX airtime admission limit; flash completion added; an **energy admission** limit on the last gasp keeps a 25 % reserve with 12 F; ready threshold reconciled | §2.2, §3.2–§3.4 |
| 8 Docs | §3.6 restart table published here; idle-open capability per terminal; AC_FAIL is never "confirmed off" | §3.6, §5.7, §9.1 |

**v7.1 (lead rulings, 2026-12-10):**

- FM3, G stuck on: alarm only; the master stays closed (§6).
- Y1 powered from outside: the master re-closes after the discrimination
  check, and firmware blocks W1 while TS_Y1 is live (§5.7, FM28).
- HD-3: a readable watchdog-reset latch, WDT_RST (§5.6).
- 12 F confirmed (§3.2).

Status: **Gate 1.** v7 was a rewrite that followed the rescope ruling (issue
#1 comment 7604882437). The R-feed master switch is **required**, and
asserting both W1 and Y1 holds **both** off. The UX v10 additions are kept:
the watchdog resets the MCU (§5.6), the terminal sense is on the terminal side
and referenced to C (§5.7), and the last-gasp budget is in §3.3. v6.1 is at
`2f52a28` and is history only (§0).

**Tags.**

- [datasheet: Sx] is a primary manufacturer document (see Sources).
- [calculated] is arithmetic from tagged inputs.
- [estimate] is engineering judgement.
- [assumption] is unconfirmed.
- [design limit] is a requirement this document sets.
- [candidate] is a part that has not been reviewed against its datasheet.

Nothing here has been measured. Every number marked provisional waits for the
bench test named beside it (bench-plan v8.2).

## 0. History: what v7 replaces

v7 drops the relay cascade and the electronic frost backstop. It goes back to
conventional thermostat practice, with solid-state switches instead of relays.

| v6.1 item (`2f52a28`) | v7 |
|---|---|
| Relay block K_M, K_C, K_G, K_S (force-guided), coil drive, kicks, KICK_BUSY/KICK_WAIT arbiter | **Four identical solid-state AC switches** (back-to-back MOSFETs + TPSI3050): Q_M (master), Q_W, Q_Y, Q_G (§5) |
| K_S steering contacts, V_KS boost, C_KS, transfer logic, RH_DEAD/HC_DEAD, TRANSFER_PENDING, §5.12 truth table | **Gone.** Hardware W1/Y1 lockout in logic (both requested → both off, §5.4) plus the firmware interlock |
| BUCK_C, V_CK/V_CH, CR_EN, RAIL_OK, RAIL_DROP | **Gone** (no coils) |
| Relay life, R13, the Finder/Omron enquiry | **Gone** (no wear parts in the call path) |
| Electronic frost backstop (§6: NTCs, comparators, Q_BS1/Q_BS2, BS_*, PCT, BACKSTOP_TRIPPED, BS_DISABLE) | **Gone.** Firmware frost floor plus an **external mechanical low-limit** wired R–W at the equipment (§7) |
| Addressed clears 1–15, decoder | **One** firmware-cleared latch (GAP, §4) and the ARM latch (§5.6) |
| TS_HI_x, F_EXT vs M16 disjointness, WELD_DET, MASTER_DET, PCT_VALID | Terminal sense TS_x on the terminal side, referenced to C, read by ADC; firmware classifies at about 1 s (§5.7) |
| §5.11 single-fault timing proofs (≤ 60/80 ms), M1–M22 fault matrix | **Short failure-mode table** (§6). Firmware detection at about 1 s. |
| Hardware charge inhibit, charge governor, 4.04 VA | **Not needed.** Predicted ≤ 2.50 VA steady and ≤ 3.42 VA worst admitted window (§2.2, v7.2) |
| 18 F hold-up cell | **12 F** (§3) |
| C_bulk 680 µF, main buck plus BUCK_C | C_bulk 220 µF, one buck (§2) |
| M8 overcurrent comparator | Fuse F1 coordinated with MOSFET SOA at Gate 2 (§2.3) |
| Kept | C-only input stage, ACS (DEAD/LOWPK), PF, hold timer, V_SYS supervisor, TPS3430 watchdog contract, TPS61094 hold-up, M18 cell OV, §3.6 restart, transformer-headroom rule, S3 + QSPI baseline, isolated debug, v2 adapter provisions |

Review #4 findings F1–F5 and F9–F11 are superseded by the rescope. F7 and F8
carry over. The next review is a full Gate 1 review.

## 1. Verdict

**Feasible.** A C-powered thermostat with three solid-state outputs, a
required solid-state master switch, a hardware W1/Y1 lockout, a hardware
watchdog, an AC-loss cut-off and two-polarity terminal sense fits the budget:

- **≈ 2.13 VA** with everything running, **2.50 VA** while the hold-up
  charges, and **3.42 VA** in the worst admitted 10 s window (charging, TX
  airtime held to ≤ 50 % by firmware). Driver current is taken at 2 × typical.
  Limits: ≤ 4.5 VA RMS over 10 s and ≤ 6.7 VA peaks. The margin holds down to
  PF 0.44 at η 0.80. Without the TX admission limit, continuous TX gives
  4.34 VA at PF 0.55, and the margin is lost below PF 0.53 (§2.2).
  [calculated; PF and η estimates; **provisional until P1**]
- The call state does not change the input power, because no coil is fed from
  the thermostat. No governor, inhibit or kick arbiter is needed.
- Outputs are default-off on power-up and on any logic, watchdog or supply
  failure. The driver is unpowered and its active clamp holds the gate low.
- Freeze protection is the firmware frost floor plus an external mechanical
  low-limit, which works with the thermostat dead or removed.

Residual risks are listed in §6. The largest is that a shorted W1 or Y1 switch,
including a **single shorted FET** (half-wave), runs its equipment until
terminal sense detects it and the master opens. That takes ≈ 0.25 s predicted
and ≤ 1.0 s by design. The pre-close probe also stops a known short being
re-energised at boot.

## 2. Input stage and budget

### 2.1 Block

```
R ─┬─ PTC1 ─┬─ TVS_in (R–C, ≥ 45 V stand-off) ─ C                       (supply path only)
   │        └─ R_inrush 15 Ω ∥ Q_byp ─ BRIDGE ─ C_bulk 220 µF ≥ 63 V ─ BUCK (≥ 60 V in, 3.50 V, ≥ 1.0 A) ─ TPS61094 ─ V_SYS
   │                                    │                                                         └─ Q_CELL ─ C_HU 12 F
   │                                    └─ PF: V_bus < 15 V
   └─ F1 2.5 A T ─ R_f ─┬─ Q_M (master) ─ Rh_sw ─┬─ Q_W ─ W1                (load path only)
                        └─ R_probe 9.4 MΩ ───────┤ ├─ Q_Y ─ Y1
                                                 │ └─ Q_G ─ G
C ── bridge, TVS_in, R_pd returns
R, C ── own diode pair ── ACS: DEAD ∨ LOWPK = AC_FAIL;  POL (R > C) → ADC channel
W1, Y1, G, Rh_sw ── R_pd 4.7 MΩ to the C terminal; TS string ≥ 20 MΩ to a 1 MΩ tap → buffer → ADC (both polarities, §5.7)
V_SYS ── V_DRV load switch (EN = ARM, quick output discharge) ── VDDP of all four TPSI3050s
```

- **F1/PTC1 fixed (review item 5).** R splits at the terminal. **F1 protects
  only the load path** (Q_M and the outputs). **PTC1 protects only the
  supply** (bridge, bulk). Neither carries the other's current. v7.1's
  diagram drew F1 after PTC1, which contradicted §2.3.
- **C direct only.** No stealing and no adapter. The ACS and PF detectors stay
  as in v6.1 (§4).
- **Logic ground** is the bridge negative. When R > C it sits ≈ V_f above C,
  and when C > R it sits ≈ V_f above R. Between bulk-charging pulses it is
  held there by the ACS divider and TS-string bleed returning through the
  lower bridge diode (V_f ≈ 0.3–0.5 V at µA [estimate]). The terminal sense
  uses that on both half-cycles (§5.7). A half-wave supply with logic ground
  at C was considered and rejected, because its lower power factor costs
  VA [estimate].
- **USB and debug** only through an isolator while 24 VAC is connected
  (unchanged).
- **Inrush:**
  - R_inrush is 15 Ω, giving ≤ 2.9 A peak at 30 VAC [calculated].
  - It absorbs ½ C V² = ½ × 264 µF (+20 %) × 42.4² ≈ **0.24 J** per power-up
    [calculated], so it is pulse-rated for ≥ 0.3 J and ≥ 2 W.
  - Q_byp bypasses it once V_bus has been > 20 V for ≥ 100 ms. The delay comes
    from an RC on V_bus, not from the MCU.
  - A bypass that fails open costs efficiency only.
- **C_bulk 220 µF ± 20 % ≥ 63 V.** No coil peaks need it any more.
  - Ripple at 2.2 W and 25 V is ≈ 1.7 V p-p [calculated].
  - The PF decay corners are in §4.2.

### 2.2 Worst-case budget (every overlapping state)

**Rail loads (V_SYS, 3.3 V):**

| Item | Current | Power | Tag |
|---|---|---|---|
| ESP32-S3 Wi-Fi RX, continuous | 91 mA | 0.300 W | [datasheet: S1 Table 5-7] |
| CPU active plus PSRAM | 60 mA | 0.198 W | [estimate] |
| Panel and backlight, full brightness | 100 mA | 0.330 W | [estimate; panel not chosen] |
| Sensors, touch, ADC (≈ 6 kS/s continuous scan), watchdog, comparators, TS buffers | 10 mA | 0.033 W | [estimate] |
| TPSI3050 × 4, three-wire mode. S16 gives IVDDP 3.1 mA **typical only** (no maximum) at 3.3 V with R_PXFR 7.32 kΩ. **Budgeted at 2 × typical = 6.2 mA each**, EN high or low; B1 measures it. | 24.8 mA | 0.082 W | [datasheet: S16 typ; × 2 design limit] |
| Lockout and ARM logic, V_DRV switch | 3 mA | 0.010 W | [estimate] |
| **Steady rail, not charging** | **289 mA** | **0.954 W** | [calculated] |
| Hold-up charging, 50 mA + 20 % into ≈ 2.5 V, rail side | — | +0.170 W | [datasheet: S23 ICHG; calculated] |
| Wi-Fi TX, 802.11b at 21 dBm, replacing RX, per 100 % airtime | +249 mA | +0.822 W | [datasheet: S1 Table 5-7] |

**Conversion:** VA = P_rail / (η × 0.96 × PF), where 0.96 is the bridge loss.
At the nominal η 0.85 and PF 0.55, 1 W on the rail = **2.228 VA** [calculated;
η and PF estimates].

**TX admission limit (new, firmware) [design limit].** Wi-Fi TX airtime is
≤ 50 % in any 10 s window. Firmware paces its own outbound bulk transfers
(log upload, OTA acknowledgements are small) and caps the transmit power at
the S1 row used here. No real duty cycle in the requirements comes near it;
the limit exists so the RMS bound does not rest on the PF estimate. P1(c)
measures the unlimited case anyway.

| State (all overlaps) | Rail | Input (η 0.85, PF 0.55) | vs limit | Tag |
|---|---|---|---|---|
| Idle, screen dark, Wi-Fi associated (light sleep) | ≈ 0.25 W | ≈ 0.6 VA | — | [estimate] |
| Any call state, full backlight, RX continuous, not charging | 0.954 W | **2.13 VA**, 106 mA at 20 VAC | 4.5 VA | [calculated] |
| The same while charging (≤ 16.3 min after power-up or an outage) | 1.124 W | **2.50 VA** | 4.5 VA | [calculated] |
| The same, TX at 30 % airtime (P1(b): OTA, reconnect storm) | 1.371 W | **3.05 VA** | 4.5 VA | [calculated; duty estimate] |
| **Worst admitted 10 s window:** charging + TX 50 % airtime | 1.535 W | **3.42 VA**, 171 mA at 20 VAC | 4.5 VA | [calculated] |
| Unadmitted bound: charging + TX 100 % for 10 s (P1(c) stress only) | 1.946 W | 4.34 VA | 4.5 VA (3 %) | [calculated] |
| **Peak, sliding 200 ms:** charging + TX 100 % (bursts are allowed) | 1.946 W | 4.34 VA; **5.63 VA** at η 0.80, PF 0.45 | 6.7 VA | [calculated] |
| Power-up / AC return, ≤ 200 ms: C_bulk inrush through R_inrush (2.9 A peak), then TPS61094 soft-start at 300 mA | — | **excluded from the 200 ms peak limit; included in the 10 s RMS** | P2 records it | [design limit; datasheet: S23 I_SS] |

**Sensitivity to PF and η (review item 6) [calculated]:**

| η | PF | VA per rail W | Admitted worst (1.535 W) | Unadmitted (1.946 W) |
|---|---|---|---|---|
| 0.85 | 0.55 | 2.228 | **3.42** | 4.34 |
| 0.85 | 0.50 | 2.451 | 3.76 | 4.77 ✗ |
| 0.85 | 0.45 | 2.723 | 4.18 | 5.30 ✗ |
| 0.80 | 0.55 | 2.367 | 3.63 | 4.61 ✗ |
| 0.80 | 0.50 | 2.604 | 4.00 | 5.07 ✗ |
| 0.80 | 0.45 | 2.894 | **4.44** | 5.63 ✗ |

- **Break-even PF for 4.5 VA:**
  - admitted: 0.42 at η 0.85, 0.44 at η 0.80;
  - unadmitted: 0.53 at η 0.85.
- A capacitor-input bridge at this load is typically PF 0.5–0.65 [estimate].
  P1 measures PF and η directly. If PF < 0.45, the input stage needs a series
  inductor or a valley-fill (Gate 2 fallback), or a lower TX cap.

**Measurement windows (for P1 and the requirement):**

- **RMS:** sliding 10 s.
- **Peak:** sliding 200 ms.
- **Exceptions:** the power-up and AC-return inrush (≤ 200 ms per event) is
  excluded from the peak limit but counted in the 10 s RMS.

**Other notes:**

- **Load-path losses are not on this budget.** The switch on-resistance sits
  in the R → load → C path: ≤ 0.27 W in cool + fan (§5.2), ≤ 0.25 V drop at
  1 A, on the equipment side. It counts toward transformer headroom, not
  toward the 4.5 VA.
- **Main buck ≥ 1.0 A at 3.50 V.** This covers the 0.59 A V_SYS peak plus the
  300 mA TPS61094 soft-start [calculated].
- **Not needed:** a governor, a charge inhibit or a kick arbiter.

### 2.3 Protection, ratings and miswires

| Element | Requirement | Purpose |
|---|---|---|
| PTC1, **supply path only** | hold ≥ 0.35 A at 40 °C, trip ≤ 0.9 A, ≥ 60 V | supply-path faults |
| **F1, load path only** (R → Q_M) | **2.5 A time-lag** (2.0 A master corner = 80 % of rating at 25 °C; Gate 2 checks the derating at 50 °C, and the next size is 3.15 A); I²t coordinated with the MOSFET SOA at the prospective current [design limit] | wiring short with an output on. The furnace's own 24 V fuse (3–5 A typical [assumption]) is upstream. Which of the two clears first does not matter for safety: both leave the load path open. |
| R_f (optional, Gate 2) | ≈ 0.1–0.2 Ω, ≥ 2 W pulse; DNP footprint | limits the prospective current into F1/FETs if the SOA check fails |
| TVS_in, R–C | bidirectional, ≥ 45 V stand-off (42.4 V peak at 30 VAC) | transformer transients |
| Bridge, bulk, buck | ≥ 60 V | margin over the clamp |

**SOA cases (Gate 2 checks against the S24/S25 SOA curves) [calculated;
assumptions marked]:**

| Case | Stress | Status |
|---|---|---|
| **Wiring short, switch on, worst phase** (short applied at the voltage peak) | FETs fully on. Prospective 10–20 A [assumption: 40 VA class transformer]. I²R ≈ 24 W per CSD19538Q3A at 20 A until F1 or the furnace fuse clears; a 2.5 A T fuse at 8× rating clears in tens of ms [estimate; F1 curve at Gate 2] | **open**: Gate 2. Fallbacks are R_f, CSD19537Q3 outputs (which break the leakage budget, §5.3), or a secondary-side overcurrent cut on Q_M from the TPSI3050 aux supply [datasheet: S16] |
| **Startup into a short / abort** (EN pulse ends mid-rise) | Gate rise ≤ 4.5 µs [datasheet: S16 tLH]. The push-pull 10 V drive and the ≥ 5 µs EN minimum mean no linear dwell beyond the edges. ≈ 20 A × 21 V × 5 µs ≈ 2 mJ per edge [calculated] | within the S24 10 µs pulse line [estimate]; Gate 2 confirms |
| **Q_M opens under combined loads** (2 A inductive: Y = 1 A at PF 0.4 + G = 1 A) | ½ L I²pk ≈ 2 × 57 mJ ≈ 0.115 J into the master TVS; ≈ 15 % of a 600 W-class (SMBJ) 10/1000 µs rating [estimate] | provisional; S4 measures it. A rare event (fault or ARM loss with two calls on) |
| **Q_x and Q_M open together** (ARM loss) | Both TVSs are in the current path; the energy splits, worst case 0.115 J in one | as above |

**Miswires (review item 5): bounded, not prevented:**

| Miswire | What happens | Detection | Bound |
|---|---|---|---|
| **R/C swapped** | The bridge accepts either polarity. With Q_M closed, Rh_sw is the equipment's C, so no call can energise a load. With Q_M open, R_pd and R_probe feed ≤ 6.4 µA into terminals. | Before Q_M first closes, every loaded terminal reads **FULL** with no request (it sits at the thermostat's "R" label) → `F_RC_SWAPPED` (§5.7). Q_M is not closed. | No call works. An E5-class (1 MΩ) input can see ≈ 5 V through R_pd: a bounded miswire, the same as v7.1. |
| **Call wire on the C terminal** (e.g. W1 on C) | The thermostat's own supply current (≤ 225 mA, limited by PTC1 trip) flows through that equipment input. **It may energise the equipment from power-up**, and no sense can prevent that initial energisation. | V_AC low or abnormal (the load is in series) → `F_SUPPLY_LOW`; the thermostat may not boot at all | Prevented only by the installation procedure (meter check of C). Requirements must state this. |
| **W1/Y1 swapped** | Heat calls cool, and the reverse | commissioning response check (C-tests) | commissioning only |

**Transformer headroom (unchanged rule).** The worst existing load plus every
thermostat on that transformer must be ≤ 0.8 × nameplate VA [design limit].

- Use **4.5 VA per thermostat** (≈ 2.5 VA predicted typical) plus ≈ 0.3 VA of
  load-path loss.
- Sun Peaks: 5 units add ≤ 22.5 VA at the limit, about 12.5 VA predicted
  [calculated].
- **The Sun Peaks transformer VA stays on Stefan's site-check list.**

## 3. Logic rail and supercap

### 3.1 Topology (as v6.1 §3.1, without the inhibit)

```
BUCK 3.50 V ─┬─ VIN  TPS61094 ── VOUT = V_SYS 3.3 V ── MCU, panel, logic, V_DRV (driver VDDP)
             │      EN ◄── VIN_OK ∨ RUN_HOLD   MODE ◄── 100 kΩ to V_SYS
             │      SUP ── Q_CELL ── C_HU 12 F (one 2.7 V EDLC)
             │               ▲ open = M18 (cell OV 2.65 V, latched) ∨ (CHG_INH (firmware: hot cell) ∧ ¬AC_FAIL ∧ VIN_OK)
             └─ VIN_OK supervisor (3.0 V)
V_SYS supervisor 3.10 V ± 1.5 % ── clears ARM (brown-out path, §5.6)
```

- **TPS61094 settings (unchanged):**
  - OSEL 3.3 V; VCHG 2.5 V; ICHG 50 mA;
  - bypass 150 mΩ; boost valley limit ≥ 1.7 A; no back-feed into VIN
    [datasheet: S23 §6.5, §7.3.1, Tables 7-1 to 7-3].
- **The cell feeds V_SYS only.** V_SYS powers the logic, the panel and the
  driver VDDP. It does **not** power any load: the loads are fed from R
  through the switches. So the hold-up can keep a call switched on only while
  R is present, and only until the AC-loss cut-off acts (§4).
- **EN = VIN_OK ∨ RUN_HOLD.** The restart table is §3.6 below (bench P10).
- **Not lithium.** One EDLC cell needs no balancing and adds no
  charging-safety scope.

### 3.2 Energy calculation

E_rail is energy on V_SYS. E_cell = E_rail / 0.85 (η_boost [estimate]).

| Phase | Load | Time | E_rail | E_cell | Tag |
|---|---|---|---|---|---|
| Ride-through, everything running (panel full, RX, drivers at 2 × typ) | 0.954 W | 1.2 s (T_C_LOST 1.0 s + all-off 0.1 s + 0.1 s) | 1.145 J | 1.347 J | [calculated] |
| **Flash completion** (new, review item 6): outputs off, drivers off, backlight off; finish any in-flight flash write or erase, then persist state | 0.70 W | 0.6 s | 0.420 J | 0.494 J | [calculated; 0.6 s design limit for the longest sector erase plus persist, firmware] |
| Last gasp: publish ≤ 5.0 s plus 0.2 s margin, backlight off | 0.70 W (RX/CPU/logic 0.53 W; TX at 20 % airtime 0.16 W; 0.01 W misc) | 5.2 s | 3.640 J | 4.282 J | [calculated; TX duty estimate] |
| **Need** | | | 5.205 J | **6.123 J** | [calculated] |
| **Design target, × 1.25** | | | | **7.65 J** | [design limit] |

- **Backlight-off saving.** The 0.70 W rows assume the backlight is off and
  the panel is idle. If UX wants a lit "power lost" frame (≤ 20 % backlight,
  ≈ +0.066 W rail), the flash and publish rows rise by 0.44 J on the cell side
  [calculated], and the admission rule below shortens the publish window to
  match.

**Usable energy:**

- The window runs from the "ready" floor (true OCV ≥ 2.265 V, §3.4) down to a
  1.75 V OCV floor.
- Worst-case capacitance is C × 0.90 (tolerance) × 0.70 (end of life) × 0.95
  (0 °C) = **0.5985 C** [datasheet: S15; estimate for 0 °C].
- E = 0.5985 C × (2.265² − 1.75²) / 2 = **0.6188 J per F** [calculated].

| Cell (S15) | Size | Usable, worst case | vs need 6.12 J | vs target 7.65 J |
|---|---|---|---|---|
| 10 F SCCS30B106SRB | Ø10 × 30 mm | 6.19 J | × 1.01 | fails |
| **12 F SCCS30B126SRB (ruled, v7.1)** | **Ø10 × 30 mm** | **7.43 J** | **× 1.21** | **fails by 0.22 J at the worst corner, so the admission limit applies** |
| 15 F SCCT30B156SRB | Ø12.5 × 30 mm | 9.28 J | × 1.52 | × 1.21, passes |

**Fix: an energy admission limit on the last gasp (recommended) [design
limit].** The cut-off never depends on the cell (§3.3), so only the publish
window needs bounding. Before publishing, firmware computes the energy it
still has and shortens the window so that 25 % of the starting usable energy
stays in reserve:

```
E_avail = 0.5 × C_est × (V_SUP_ocv² − 1.75²) × 0.85        (rail side; C_est from M17, cold-derated if CELL_NTC < 5 °C)
t_pub   = min(5.0 s, (E_avail / 1.25 − E_ride − E_flash) / 0.70 W − 0.2 s)
```

- **At the worst corner** (ready floor, 0 °C, end of life): t_pub = **4.78 s**
  [calculated].
- **Typical** (charged to 2.5 V; even with the worst-case C): 11.4 J cell
  usable, so t_pub = **5.0 s**.
- **If t_pub < 2.0 s**, publish the HA event only and skip ntfy.
- **Lead option:** 15 F (Ø12.5 × 30 mm) gives the full 5.0 s at every corner
  with a 25 % reserve and no admission rule. It needs a 2.5 mm larger can,
  which matters to mechanical.

**Peak check:**

- **Ride-through + TX:** (0.954 + 0.822) / 0.85 = 2.09 W from the cell.
  - ESR: 12 F is ≤ 50 mΩ at 10 ms [datasheet: S15, column order as read from
    the text extraction; confirm at Gate 2]. Allowing × 2 for end of life and
    × 1.5 for cold gives 0.15 Ω.
  - At I_SUP ≤ 1.4 A the cell needs an OCV ≥ 1.47 + 0.21 = **1.68 V**.
  - After 1.2 s of ride-through the cell is still at
    √(2.265² − 2 × 1.347 / 7.18) = **2.18 V** [calculated].
- **Shutdown + TX** at the 1.75 V floor: 1.59 W, terminal 1.51 V, 1.05 A.
  Passes [calculated].

**Charge time (12 F).**

- The slowest corner is 15.6 F at 40 mA: **16.3 min** to 2.5 V, or ≤ 15.5 min
  to the 2.39 V ready threshold [calculated: 1.3 × 12 × V / 0.040].
- M17's 30 min charge limit is kept: no false alarm and no churn.
- **C_est threshold** for `F_HOLDUP_DEGRADED`: **7.0 F**.
  - At 7.0 F (and 0 °C) the admission rule gives t_pub ≈ 4.2 s from the ready
    floor (6.88 J cell usable), so both messages still fit [calculated].
  - A cell at the datasheet end-of-life point reads 12 × 0.9 × 0.7 = 7.56 F,
    so it raises no false alarm [calculated].
- **Calls never wait for "ready."**

### 3.3 Last-gasp budget for UX and firmware

- **What it funds:** one shutdown, then **t_pub ≤ 5.0 s of radio time** (≥ 4.78 s
  at the worst corner, §3.2) after the outputs are off and flash writes are
  complete:
  - one Home Assistant event on the existing WebSocket connection, first;
  - then one ntfy HTTPS POST;
  - no retries. Delivery is best effort.
- **Separate from the cut-off.** The ≤ 2.0 s AC-loss cut-off (§4) does not use
  the cell. An empty or failed cell means V_SYS falls, the supervisor clears
  ARM and the outputs open. A full cell can never extend a call past
  HOLD_TRIP.
- **Keep the connections warm.** A cold TLS handshake to ntfy may not fit
  [estimate]. Firmware should keep both connections open, or accept "HA only".
- **Backlight off** during the last gasp (budgeted as off).
- **Option for UX:** a "power lost" frame at ≤ 20 % backlight costs +0.44 J
  (cell side). With 12 F, the admission rule then gives t_pub ≈ 4.3 s at the
  worst corner [calculated]. **Lead/UX decision**; the default is backlight
  off.
- **No backlight cap anywhere else.** Full brightness fits in every call state
  (§2.2). The ride-through budget already includes a full panel for 1.2 s.

### 3.4 Ready threshold and measurement (replaces v6.1 §3.7)

- **ADC:** external SPI ADC (§9), ± 15 mV per reading on V_SUP after
  calibration, plus a 1 % divider [estimate].
- **Ready = V_SUP measured ≥ 2.39 V; not ready < 2.30 V** (unchanged).
  - While charging, the reading includes I × ESR: 50 mA × 0.15 Ω = 7.5 mV.
  - So at "ready" the true OCV ≥ 2.39 − 0.015 − 0.024 − 0.0075 = **2.34 V**,
    above the 2.265 V floor used in §3.2 [calculated].
  - The 2.265 V energy floor therefore carries ≈ 0.08 V of slack. It is not
    raised, so the admission rule stays conservative.
- **Other thresholds** (unchanged from v6.1 §3.7):
  - `ac = low` below 18.7 VAC measured, released above 19.2 VAC;
  - AC_FAIL cross-check bands 19.0 / 15.0 VAC;
  - PF cross-check 21.0 / 14.0 V;
  - cell charging stops at 57 °C measured.

### 3.5 What the hardware does to Q_M at power-up (for control-spec)

| Moment | ARM | V_DRV | Q_M, Q_W, Q_Y, Q_G | GAP | Why |
|---|---|---|---|---|---|
| POR (V_SYS rising) | **0** (POR RC on the latch) | off | **open**, VDRV clamped low | 1 | latch POR; driver UVLO and active clamp [datasheet: S16] |
| MCU in reset (WDO low or CHIP_PU low) | cleared by WDO | off | open | unchanged | ARM clear is dominant |
| MCU running, before ARM_SET | 0 | off | open whatever REQ_x is | 1 | EN = REQ ∧ ARM |
| After ARM_SET (WDO = 1, supervisor OK, HOLD_TRIP = 0, AC_FAIL = 0) | 1 | on | Q_M closes **only when REQ_M = 1**; outputs per REQ and the lockout | 1 until CLR_GAP | — |
| MCU software reset or panic **without** WDO | **stays 1** | on | all open: the GPIOs return to input, and the 10 kΩ pull-downs make every REQ = 0 | unchanged | ARM is cleared only by WDO, the supervisor or HOLD_TRIP. **Firmware must read ARM at boot and treat ARM = 1 as "previous session armed".** |

- **The hardware never closes Q_M by itself.** It only opens it (ARM loss) or
  lets it follow REQ_M.
- **No hardware "persisted fault" gate.** A latch on V_SYS survives an MCU
  reset but not a full power loss (the cell drains, or the device is
  unplugged). Gating Q_M on a fault that must survive a power cycle needs
  non-volatile storage. That is firmware's NVS. Firmware owns the gate:
  - at boot, read the latched faults from NVS;
  - run the pre-close probe (§5.7);
  - only then assert REQ_M.

  A hardware latch would add parts and a clear path without covering the case
  that matters (power cycle).

### 3.6 Restart table (published here; replaces "kept from v6.1 §3.6")

**EN (TPS61094) = VIN_OK ∨ RUN_HOLD** [datasheet: S23 §7.3.2]:

| # | Case | EN | Result |
|---|---|---|---|
| 1 | Input present | VIN_OK = 1 | Converter enabled whatever firmware does. |
| 2 | Input lost; ride-through and shutdown | RUN_HOLD = 1 | Boost from the cell; §4 sequence, then flash completion and the last gasp (§3.3). |
| 3 | Last step, input still absent | RUN_HOLD released, MODE follows V_SYS | true shutdown |
| 4 | Input returns after the device went dark | VIN_OK = 1 | Soft start and a normal boot. POR state (§3.5); every min-off timer starts at boot; no firmware involvement. |
| 5 | Input returns during the shutdown sequence | VIN_OK holds EN | Firmware software-resets 1.0 s after the last step if V_SYS has not collapsed. ARM may still read 1 (§3.5); outputs are open via the REQ pull-downs. |
| 6 | MCU hangs with RUN_HOLD high, input absent | EN = 1 | Calls were already off (HOLD_TRIP clears ARM ≤ 1.60 s). The cell drains to its UVLO; harmless for an EDLC. |
| 7 | Input lost before RUN_HOLD is set | EN = 0 | Dark at once. Outputs were off (ARM not yet set). |

- VIN_OK is not a power-fail detector; AC_FAIL is.
- Gate 2 checks TPS61094 start-up with MODE following V_SYS, and the OR gate
  and supervisor parts.
- Bench P10 runs every row.

## 4. AC loss, AC_OK and return

**Requirement (kept, scope clarified):** every load terminal **fed by the
thermostat** is de-energised **≤ 2.0 s** after 24 VAC is lost at the thermostat
input **while R stays live** (a C-only loss). Y goes off at once.

- If R is lost, the loads lose their supply directly.
- **Out of scope for the 2.0 s figure:** the external low-limit's R–W branch at
  the equipment (§7). The thermostat neither feeds nor switches it, and it is
  meant to run with the thermostat dead.

| Signal | Definition | Tag |
|---|---|---|
| **DEAD** | \|v_RC\| < 6.4 V ± 5 % for > 3.0 ms ± 10 % (2.7–3.3 ms), retriggerable | [design limit] |
| **LOWPK** | no half-cycle peak > 17.0 VAC (rms-equivalent) ± 3 % for > 12.5 ms ± 10 % | [design limit] |
| **PF** | V_bus < 15 V ± 3 %, own divider. Backs up a stuck ACS. | [design limit] |
| **AC_FAIL** | DEAD ∨ LOWPK ∨ PF. Readable status, plus an IRQ to the MCU. | [design limit] |
| **GAP** | latch, set by AC_FAIL, **set at power-on**. Cleared by a CLR_GAP rising edge only while AC_FAIL = 0. **Blocks EN_Y** (the request path, not a shorted Q_Y). | [design limit] |
| **HOLD_TRIP** | RC integrator charged while AC_FAIL = 1 and discharged slowly otherwise, so repeated dips accumulate. Trips at **1.30–1.60 s** of AC_FAIL → **clears ARM** (§5.6). Independent of the MCU. | [design limit] |
| **T_C_LOST** (firmware) | AC_FAIL for 1.0 s → ordered all-off ≤ 0.1 s → flash completion and last gasp (§3.3) | [design limit] |

**Behaviour on a loss:**

1. **Y at once.** EN_Y = … ∧ ¬AC_FAIL ∧ ¬GAP.
   - Q_Y's gate starts falling ≤ 3 µs after EN_Y [datasheet: S16 tHL_VDRV];
     the switch is off ≤ 10 µs [estimate] and the inductive current decays
     through the TVS in ≤ 3 ms [estimate].
   - GAP holds Y off until firmware has served compressor min-off from the
     event and cleared GAP.
2. **W1 and G ride through** short gaps. Their switches stay on while V_SYS is
   held by the cell. A real loss ends them at T_C_LOST (firmware) or at
   HOLD_TRIP (hardware).
3. **Worst-case chain**, C-only loss with R live and the MCU hung:
   LOWPK ≤ 13.75 ms + 8.3 ms (the last good peak) + HOLD_TRIP ≤ 1.60 s + EN off
   ≤ 10 µs + decay ≤ 3 ms ≈ **1.63 s ≤ 2.0 s** [calculated].
4. **Brown-out is a separate path.** V_SYS < 3.10 V (cell exhausted, or a
   logic-rail fault) → the supervisor clears ARM. Source-loss timing (ACS/PF
   → HOLD_TRIP) and brown-out timing are separate circuits and separate status
   bits (HOLD_TRIP; SUP_OK via ARM refusal). They do share the ARM latch and
   its two cut paths (§5.6).

### 4.1 Notches the ACS misses (review item 3)

A notch shorter than DEAD's timer, or one whose sub-threshold window is too
short, raises no AC_FAIL. Y then stays on, and the contactor sees the notch.

- **Natural sub-threshold window at each zero crossing** (\|v\| < 6.4 V):
  1.0 ms at 24 VAC, 1.21 ms at 20 VAC and 1.48 ms at 16.5 VAC [calculated:
  2 asin(6.4 / V_pk) / ω]. That is well below the 2.7 ms minimum timer, so
  normal crossings never trip DEAD.
- **Largest missed notch:** a full dropout of up to **3.3 ms** (timer maximum).
  It is worst when it starts at a peak, because no low-peak half-cycle
  follows within LOWPK's 12.5 ms (the next peak is 8.3 ms away). Combined with
  the crossing, the coil sees ≤ 3.3 ms + 1.5 ms ≈ **4.8 ms** of near-zero
  voltage [calculated].
- **Assumption [assumption; not datasheet]:** an AC contactor or relay
  needs **≥ 10 ms** of coil de-energisation before its contacts open (typical
  AC-coil release times are 10–25 ms; the shading ring and the flux decay
  carry it through short gaps). A 4.8 ms notch therefore causes no dropout. FX-C1–C3
  release times are measured in S3 and P3b. **If any is ≤ 2 × 4.8 ms, the
  thresholds change** (below).
- **Bench P3b** sweeps 1–6 ms notches at every phase, with FX-CM on the load
  contacts. Pass: no load-contact release without AC_FAIL and GAP.
- **Fallback, if P3b fails:** T_DEAD = **2.2 ms ± 10 %** (1.98–2.42 ms). That
  is still above the 1.48 ms natural window at 16.5 VAC, so the margin against
  false trips at the low-line corner is ≈ 0.5 ms [calculated]. The largest
  missed notch becomes 2.42 ms.
- **Context:** a supply notch reaches the compressor contactor directly
  anyway, through the transformer, whatever the thermostat does. The thermostat
  only has to avoid turning a dropout into an immediate re-pick, and GAP does
  that whenever AC_FAIL fires.

### 4.2 PF and LOWPK corners (review item 4)

**PF crossing time** after the input stops (t = ½ C (V0² − 15²) / P_in)
[calculated]:

| Corner | C_bulk | V0 | P_in | t to PF |
|---|---|---|---|---|
| Fastest | 176 µF (−20 %) | 21.9 V (16.5 VAC) | 2.4 W (worst admitted + peak) | **9.3 ms** |
| Cool call, screen dark | 264 µF | 41 V (30 VAC) | 0.74 W | 0.26 s |
| Slowest | 264 µF (+20 %) | 41 V | 0.3 W (idle) | **0.64 s** |

- PF is only the back-up for a stuck ACS (FM15). The residual becomes "Y drop
  delayed ≤ 0.64 s", not the v7.1 ≈ 55 ms.
- **Low-line ripple check:** at 16.5 VAC, 176 µF and 2.4 W, the V_bus valley is
  ≈ 16.7 V, 1.7 V above PF [calculated]. That is not a false trip, and LOWPK
  covers this region anyway (below).

**LOWPK corners:**

- The threshold is 16.5–17.5 VAC rms-equivalent. A sustained supply at or
  below 17.5 VAC may therefore be **treated as a loss**: Y off, then HOLD_TRIP.
- So the guaranteed operating input is **≥ 17.5 VAC** (rms-equivalent peak).
  The 16.5–17.5 VAC band is "may be treated as lost", which is fail-off.
  §9.1 gives requirements text.
- **Detection:** ≤ 13.75 ms after the last peak above threshold, so
  ≤ 22 ms from the start of the sag [calculated].

### 4.3 P4: attributing the cut-off (review item 4)

The ≤ 2.0 s claim rests on HOLD_TRIP, not on firmware or the watchdog. The
bench must show that the **hardware** chain does it:

- **P4(b): MCU halted, watchdog fed externally.** FX-WDK drives WDI with a
  valid 1 Hz pulse train from the fixture, so WDO never fires. The waveform
  must show ARM falling at the HOLD_TRIP crossing with **WDO high**
  throughout.
- **P4(c): HOLD_TRIP disabled** (FX-SH) with the MCU halted and FX-WDK
  stopped. The cut-off then comes from WDO alone. This proves the second ARM
  source, not the requirement.
- **P4(d), active frost-style call:** a heat call standing and R live, as
  P4(b). The cut-off must not depend on firmware T_C_LOST.

### 4.4 On AC return and restart facts

- **Before HOLD_TRIP:** W1/G are still on. Y stays off until firmware clears
  GAP, which it does only after min-off has elapsed from the AC_FAIL event.
- **After HOLD_TRIP (ARM = 0):** firmware re-arms only after AC_FAIL has been
  clear for ≥ 1 s and V_AC ≥ 19.2 VAC. Then:
  - pre-close probe (§5.7);
  - Q_M;
  - W1/G per current demand;
  - Y after min-off.

  Requests are re-evaluated from scratch.
- **After a reboot:** POR state (§3.5). Every min-off timer starts at boot.

**Facts firmware needs for the restart matrix (item 3):**

| Fact | Value |
|---|---|
| Y min-off origin after a supply event | the **AC_FAIL IRQ timestamp** (the moment EN_Y fell in hardware). After any MCU reset with no surviving timestamp: **boot time** (conservative). |
| Y min-off origin after an external Y1 supply (`F_EXT_ENERGISED_Y1`) | the **last POWERED half-cycle** of TS_Y1 (8.3 ms resolution). If the trailing reads were AMBIGUOUS, the first OFF window. |
| "Verified off" for an output | the first 6-cycle window that reads **OFF on both polarities** after its EN fell (§5.7). During AC_FAIL the state is `NO_AC`, **never** OFF. |
| Latest plausible contactor dropout | ≤ 0.1 s after the coil voltage ends [assumption; measured in S3]. Firmware need not wait for it: min-off ≫ 0.1 s. |
| Dips that do not trip HOLD_TRIP | ARM, Q_M, W1 and G unchanged. EN_Y fell at AC_FAIL and GAP is set. |
| What GAP does not do | It does not stop a **shorted** Q_Y. That is terminal sense and the master (§5.7). |

## 5. Output switching

### 5.1 Choice of switch

| Option | Verdict |
|---|---|
| **Back-to-back N-MOSFETs + TPSI3050 isolated switch driver** | **Chosen.** See below. [datasheet: S16, S24] |
| Photovoltaic driver (VOM1271 class) + MOSFETs | Rejected. Turn-off takes ms; each driver needs ≈ 10 mA of LED current; no UVLO keep-off. |
| PhotoMOS SSR | Not chosen. At 1 A rms / 60 V, the on-resistance and output capacitance are higher than the MOSFET pair, which tightens the 8 µA budget. Not reviewed. |
| Triac | Rejected. Latching and holding current with inductive loads; a snubber would break the 8 µA limit; the gate drive is referred to a main terminal. |
| Relays | Ruled out by Stefan (wear). |

**Why the TPSI3050** [datasheet: S16]:

- Isolated switch driver with its own gate supply: no bootstrap and no
  floating supply to design. 3 kVrms basic isolation. Drives back-to-back
  MOSFETs in common source.
- Gate drive 1.5 A source / 3 A sink. VDDH 9.4–11 V, matching the 10 V
  R_DS(on) rating of the FETs.
- **Default-off:** UVLO on VDDP and VDDH forces VDRV low whatever EN does,
  and an active clamp holds VDRV < 2 V with no power.
- **Three-wire mode:** VDDP 3–5.5 V from V_DRV, and EN is a 3.3 V logic input
  (V_IH = 0.7 × VDDP).
  - tLH ≤ 4.5 µs, tHL ≤ 3 µs.
  - Losing VDDP turns the output off: 100 µs at the datasheet slew, ≤ 2.75 ms
    by the VDDH-UVLO bound (§5.5).
- −40 to 125 °C, SOIC-8.
- **Higher-rated alternatives are not needed.** The TPSI3052 has a 15 V gate,
  and 24 VAC class-2 circuits do not need reinforced isolation.

### 5.2 Switch definition (Q_M, Q_W, Q_Y, Q_G)

| Item | Q_W, Q_Y, Q_G | Q_M (master, carries the sum) | Tag |
|---|---|---|---|
| MOSFETs | 2 × **CSD19538Q3A**, 100 V, 49/59 mΩ at 10 V, Coss 69/90 pF at 50 V, IDSS ≤ 1 µA, SON 3.3 × 3.3 | 2 × **CSD19537Q3**, 100 V, 12.1/14.5 mΩ, Coss 251/326 pF | [datasheet: S24, S25] |
| Driver | TPSI3050, three-wire, R_PXFR 7.32 kΩ, C_DIV ≈ 20 × gate capacitance (Gate 2) | same | [datasheet: S16] |
| Gate network | 100 kΩ R_GS, 12 V bidirectional Zener G–S; C_GS 4.7 nF footprint (fit per B5) (§5.5) | same | [design limit] |
| Load | 24 VAC (16.5–30 VAC), up to **1.0 A rms** continuous, inrush up to 4 A rms for ≤ 100 ms | up to 2.0 A rms (Y + G, or W + G) | [design limit; inrush assumption] |
| On-resistance, pair, hot | ≤ 0.15 Ω [estimate: 2 × 59 mΩ × 1.25] | ≤ 0.036 Ω | [calculated] |
| Dissipation at full load | ≤ 0.15 W at 1 A (+4 °C per FET at R_θJA 55 °C/W [datasheet]); inrush 4 A for 100 ms = 0.24 J | ≤ 0.15 W at 2 A | [calculated] |
| Clamp | bidirectional TVS **across the switch**, stand-off ≥ 45 V, clamp at load current ≤ 80 V (< 100 V BV_DSS), capacitance ≤ 100 pF effective (**target; provisional** until read from the maker's curve at Gate 2 and N2 measures it); **SMAJ48CA class** | **SMBJ48CA class** (higher energy) | [candidate; datasheet not reviewed; Gate 2] |
| Snubber | **none** (8 µA limit) | none | [design limit] |

**Inductive turn-off.** The switch opens mid-cycle, so the load's current
continues into the TVS.

- **Energy.** The stored energy is ½ L I²pk:
  - ≈ 17 mJ for a 0.3 A contactor coil (L ≈ 0.19 H) [estimate];
  - ≈ 57 mJ for a 1 A load (L ≈ 0.057 H, 1.41 A peak) [estimate].
- **Clamp duration.** At a clamp 35 V above the source peak, the current
  decays in ≤ 2.3 ms. The TVS absorbs ≈ 0.11 J [calculated], inside a 400 W
  class part's single-pulse capability. Gate 2 checks the derating at 50 °C.
- **No avalanche credit.** The CSD19538Q3A's EAS is 8.1 mJ, so its avalanche
  rating is not relied on; the TVS clamps below BV_DSS.
- **These energies are estimates; the clamp voltage and TVS stress are
  provisional until S4 with the fitted TVS.**
- **Repetition** is a few per hour. Firmware min-on keeps turn-off out of the
  contactor inrush window.
- Bench S4 captures the clamp at FX-C1, FX-C2 and FX-C3.

**Master switch: required (lead ruling).**

- **Firmware command (REQ_M).** In normal operation REQ_M is held on while
  ARMed, whether or not a call is active. Firmware drops it on a stuck-on W1
  or Y1, briefly for the discrimination test, and for the daily master test
  (§5.7).
- **ARM loss** opens it in hardware: WDO, V_SYS supervisor or HOLD_TRIP.
- **What it bounds.** A single shorted Q_W or Q_Y, or a stuck driver or EN
  line on W1/Y1, whether both FETs or one FET (half-wave), is ended ≤ 1.0 s
  from onset (§5.7, §6). A short present at boot is found by the pre-close
  probe and never energised. A shorted Q_G could be
  bounded the same way, but by the v7.1 ruling it is alarm only: the fan keeps
  running so heat and cool stay available (FM3).
- **What it does not bound.** A shorted Q_M is caught by the pre-close probe
  and the daily test, not ended. Q_M plus an output both shorted is a double fault (§6).

**Heat at the sensor.** The worst call (cool + fan at 1 A + 0.5 A) dissipates
≈ 0.27 W in the switches [calculated]. The drivers add ≤ 0.08 W continuously (2 × typical).
The relays dissipated 0.94 W in v6.1.

### 5.3 No-call limit (≤ 8 µA, Safety)

Current into an idle terminal at 30 VAC, 60 Hz (11.3 µA per nF), with Q_M
closed and Q_x open [calculated unless tagged]:

| Path | Value | µA |
|---|---|---|
| Q_x off: one FET blocks per half-cycle (the other conducts through its body diode). Coss at 0–42 V is ≤ 250 pF. | 250 pF | 2.8 [estimate: above the 90 pF at 50 V figure, datasheet S24] |
| IDSS | ≤ 1 µA at 80 V | 1.0 [datasheet: S24] |
| TVS across Q_x | ≤ 100 pF | 1.1 [design limit] |
| TPSI3050 barrier capacitance | ≤ 5 pF | 0.1 [assumption] |
| TS string to logic ground (≥ 20 MΩ, conducts on the half-cycle where ground ≈ R) | — | 1.5 |
| R_probe 9.4 MΩ (v7.2) | shorted while Q_M is closed; in series with Q_x off while Q_M is open | 0 (Q_M closed); < 0.5 (Q_M open) [estimate] |
| R_pd 4.7 MΩ to C | parallel to the load; it **diverts** current from the load | 0 |
| **Total** | | **≤ 6.5 µA**, 19 % margin |

- This is **provisional until N2.**
- The CSD19537Q3 (Coss ≈ 3.6 × higher) is **not** used for outputs unless
  the SOA check forces it (§2.3), and then the budget fails. That is why the
  low-Coss part is chosen.
- With Q_M open, Q_M and Q_x are in series and the current is lower.

### 5.4 Hardware W1/Y1 lockout (lead ruling)

Logic between the MCU pins and the driver EN inputs, powered from V_SYS. It
uses single-gate 74LVC1G-class parts [candidate]. **10 kΩ pull-downs** sit on
REQ_M, REQ_W1, REQ_Y1, REQ_G, ARM_SET, CLR_GAP and WDI at the gate inputs.
The MCU pins are non-strapping GPIOs with no default pull-up.

```
EN_W = REQ_W1 ∧ ¬REQ_Y1 ∧ ARM
EN_Y = REQ_Y1 ∧ ¬REQ_W1 ∧ ARM ∧ ¬AC_FAIL ∧ ¬GAP
EN_G = REQ_G ∧ ARM
EN_M = REQ_M ∧ ARM
LOCKOUT_BOTH = REQ_W1 ∧ REQ_Y1   (status bit)
```

| REQ_W1 | REQ_Y1 | Cause | EN_W | EN_Y |
|---|---|---|---|---|
| 0 | 0 | idle; MCU in reset; both pins floating (pull-downs) | 0 | 0 |
| 1 | 0 | heat | 1 | 0 |
| 0 | 1 | cool | 0 | 1 (if no AC_FAIL/GAP) |
| 1 | 1 | firmware bug; **pins shorted together and driven high**; one pin stuck high while the other is requested | **0** | **0** |

- **Pins shorted together:** the two inputs are always equal, so the result
  is (0,0) or (1,1). Both are off.
- **A pin stuck high** with the other idle: that output is on without a
  request. Firmware sees TS_x with no request and opens the master (§6, FM5).
- **A floating pin** reads 0.
- **No first-come priority.** The logic is purely combinational.
- **Fan control (G) is independent of the lockout.** Fan-only stays
  available.

The **firmware interlock** is the second layer:

- it never requests both;
- it enforces min-off/min-on;
- it raises `F_LOCKOUT_BOTH` if LOCKOUT_BOTH is ever read as 1.

### 5.5 Gate drive path, default-off and timing

**Gate network per pair (v7.2):**

- R_GS 100 kΩ (kept).
- **12 V bidirectional Zener, gate–source** (new): clamps any transient on the
  gate below the FET's ± 20 V rating [datasheet: S24 abs max V_GS].
- **C_GS 4.7 nF footprint, fitted only if B5 shows a need** (new). With the
  driver unpowered, a fast drain step couples into the gate through Crss
  (≤ 16.4 pF [datasheet: S24]). With C_GS fitted, a 42 V step gives
  ΔV_GS ≈ 16.4 / 4700 × 42 ≈ 0.15 V, well below V_GS(th) min 2.8 V
  [calculated; datasheet: S24]. If fitted, C_DIV1 = C_DIV2 ≥ 220 nF (≈ 20 ×
  the total gate capacitance) and tLH grows; Gate 2 recomputes it
  [datasheet: S16 C_DIV rule].

| Event | Action | Time to switch off | Tag |
|---|---|---|---|
| REQ_x falls | EN_x falls | gate low ≤ 3 µs, then load-current decay ≤ 3 ms | [datasheet: S16 tHL_VDRV 2.5 typ / 3 µs max, VDDH steady] |
| ARM clears (WDO, supervisor, HOLD_TRIP) | **(a)** every EN falls; **(b)** V_DRV turns off | (a) ≤ 3 µs; (b) see below | [datasheet: S16] |
| AC_FAIL | EN_Y falls | ≤ 3 µs | [datasheet: S16] |
| Power-up | ARM = 0, V_DRV off, VDRV clamped low | outputs never energise | [datasheet: S16 keep-off] |
| REQ_x rises (ARM = 1) | EN_x rises | on ≤ 4.5 µs | [datasheet: S16 tLH] |

**Path (b), VDDP removed with EN still high (for example EN stuck):**

- The V_DRV load switch has quick output discharge [candidate], so VDDP
  falls fast. S16 gives tHL_VDRV_PD = 100 µs only at a −1 V/µs VDDP slew.
- **Pessimistic bound without relying on the slew:** once VDDP stops, the
  secondary stops being replenished. VDDH discharges from ≈ 10.1 V to its UVLO
  falling threshold (6.3–6.9 V; 7.2–7.8 V for the TPSI3050S) through
  IQ_VDDH 36 µA plus the R_GS load of 100 µA.
  - With C_DIV1 = C_DIV2 = 220 nF (110 nF in series): t ≈ 110 nF × 3.4 V /
    136 µA ≈ **2.75 ms** [calculated; datasheet: S16 UVLO, IQ].
  - At UVLO, VDRV is forced low while V_GS is still ≥ 6.3 V. That is above
    the 6 V R_DS(on) rating [datasheet: S24: 72 mΩ max at 6 V], so the FET
    never dwells in its linear region.
- **The two paths are not independent of ARM.** Both come from the same ARM
  latch output. A latch stuck at 1 defeats both, so the boot proof (§5.6) tests
  it. What they do cover independently is a stuck EN gate (path b) and a
  V_DRV switch stuck on (path a).

**Simultaneous edges.** When firmware changes from one output to another
(for example W1 off, Y1 on), the edges are separated by the firmware
dead time (control-spec). Hardware adds **no non-overlap delay**. A few µs of
driver skew between separate terminals has no effect on any load
[estimate]. Bench L5 measures it, and a hardware delay is added only if L5
shows that overlap matters.

### 5.6 Watchdog and ARM

**Watchdog: TPS3430** [datasheet: S19], CWD open, SET0 = SET1 = 1:

- Window tWDL 680–920 ms (closed) and tWDU 1360–1840 ms (open).
- **WDI is falling-edge triggered** and is ignored while WDO is low.
- During power-up and after each WDO, WDO stays low for tRST 170–230 ms
  (CRST open). WDI edges are ignored until then.

**Kick contract (v7.2: polarity, idle level and first service):**

| Item | Value |
|---|---|
| WDI idle level | **LOW**, 10 kΩ pull-down. A floating or reset MCU pin holds WDI low; no edges, so the watchdog expires. |
| Kick | a **10–100 µs high pulse**; the **falling** edge is the kick |
| Spacing | every 1000 ms; never < 950 ms and never > 1300 ms apart |
| Source | the control task's GPIO write only |
| **First kick after MCU reset release** | **1200–1300 ms** after the MCU leaves reset (CHIP_PU high). The window starts when WDO goes high, which is when the MCU is released (WDO drives CHIP_PU), or up to tRST = 230 ms later if WDI is still ignored after release. A first kick at 1200–1300 ms is 970–1300 ms after the window start in both cases, inside the 920–1360 ms open window [calculated; datasheet: S19]. |
| Boot time constraint | firmware must be able to kick by 1200 ms after reset release. W9 measures boot-to-first-kick. If that cannot be met (for example secure-boot verify of a large image), Gate 2 lengthens the window with C_WD [datasheet: S19 CWD] rather than kicking early from the bootloader. |

- **WDO resets the MCU** (open-drain to CHIP_PU) **and clears ARM** (UX v10:
  reset, not backlight blanking alone). Blanking follows from the reset in
  hardware:
  - **BL_PWM** has a pull-down at the backlight driver: dark while the MCU is
    in reset and until firmware drives it.
  - **PANEL_RST** has a pull-down: the panel is held in reset, so its frame
    memory cannot show a stale screen.
  - After boot, firmware enables the backlight only once it has drawn a frame
    from current state.
  - The hardware watchdog sees only the control task. A hung UI task with a
    healthy control task is firmware's to catch (ESP-IDF task watchdog), and it
    should reset the MCU the same way.
- **ARM latch** (74LVC1G74 class [candidate]), POR = 0:
  - **Set** by an ARM_SET rising edge, only while WDO = 1, the V_SYS
    supervisor is OK, HOLD_TRIP = 0 and AC_FAIL = 0.
  - **Cleared**, dominant, by WDO = 0, supervisor low or HOLD_TRIP.
  - It is a latch rather than a gate, so a hung MCU that keeps tripping the
    watchdog cannot flicker the outputs on between WDO pulses.
- **V_DRV:** a load switch from V_SYS with EN = ARM and quick output
  discharge, feeding every TPSI3050 VDDP. V_DRV_PG is a status bit. ARM = 0
  therefore removes the drivers' power as well as their EN. Both cuts come
  from one ARM (§5.5).

**Boot ARM proof (v7.2, non-actuating; replaces "reset reason plus flag").**
It proves that WDO really drives ARM high → low, without energising anything:

1. Pulse CLR_WDR and read **WDT_RST = 0** (a cold start may have set it).
   With every REQ low (Q_M open, no output can close), pulse ARM_SET. Read
   **ARM = 1 and V_DRV_PG = 1**.
2. Write a self-test flag to NVS (flash) and withhold kicks. RTC memory is
   not used: a CHIP_PU reset is a full chip reset [estimate; Gate 2 confirms
   from the ESP32-S3 TRM].
3. WDO fires within tWDU and resets the MCU.
4. After reboot, **pass** only if all of these hold:
   - flag present;
   - **WDT_RST = 1**;
   - **ARM = 0**;
   - V_DRV_PG = 0;
   - supervisor OK and HOLD_TRIP = 0 (so ARM was cleared by WDO, not by
     another source).
5. Clear WDT_RST (CLR_WDR) and the flag. Otherwise raise `F_WDT_SELFTEST`
   (no WDO) or `F_ARM_STUCK` (ARM still 1), and refuse to arm.

The reset reason is logged, but it is not a pass criterion.

**Watchdog-reset latch WDT_RST (HD-3, v7.1).** It tells firmware, and HA after
the fact, that the last reset came from the hardware watchdog.

- **Part:** a second 74LVC1G74-class flip-flop [candidate], powered from
  V_SYS, so it survives the MCU reset.
- **Set:** asynchronously by WDO = 0 (preset, dominant while WDO is low).
- **Clear:** a rising edge on **CLR_WDR** clocks in D = 0. The pin has a 10 kΩ
  pull-down.
- **Power-on:** an RC on CLR holds it low for **≥ 300 ms** after V_SYS is
  valid. That is longer than the TPS3430's power-up tRST (≤ 230 ms), during
  which WDO is low and presets the latch. CLR is released last, so **a cold
  start reads 0** [design limit; datasheet: S19 tRST]. No real WDO can occur
  in those 300 ms: the watchdog cannot expire before tWDU min, 1360 ms after
  release. W8(a)
  confirms it.
- **Why a latch at all:** the ESP32-S3 reports a CHIP_PU reset as a power-on
  reset [estimate; Gate 2 confirms], so the reset reason alone cannot tell a
  watchdog reset from a cold start.- **Read:** bit 0 of the second cascaded 74HC165.
- **No safety role.** WDT_RST feeds nothing in the lockout or ARM logic.

### 5.7 Terminal sense (TS_W1, TS_Y1, TS_G, TS_RHSW): both polarities (v7.2)

**Why v7.1 was not enough (review item 1).** A drain–source short in **one**
FET of a common-source pair leaves the other FET's body diode in series. The
terminal then gets a **half-wave**: R-positive half-cycles if the Rh_sw-side
FET shorts, C-positive half-cycles if the terminal-side FET shorts. Half-wave
24 VAC can pick up an AC contactor (its DC component flows through a low coil
resistance) and can register on an electronic input [assumption: treat every
half-wave load as actuating]. v7.1 sensed only the R-positive half-cycle, so
one of the two single-FET shorts was invisible. Jumpering a whole switch (F1)
cannot show this fault.

**Placement (unchanged, UX v10).** Each sense attaches **on the terminal
side**: at W1, Y1 and G after their switch, plus Rh_sw after Q_M. It reads the
terminals with Q_M open.

**Circuit:**

- **R_pd = 4.7 MΩ** from each terminal (and Rh_sw) to the C terminal
  (unchanged).
- **R_probe = 9.4 MΩ (two 4.7 MΩ in series, for creepage and single-fault
  tolerance) from the R side of Q_M (after F1) to Rh_sw. This is new.** With Q_M closed it is shorted out and
  changes nothing. With Q_M open it holds Rh_sw at roughly a third of the way to R
  (against R_pd and the switch capacitances), so the
  master-open state can be read without energising any load (pre-close probe,
  below). Through a shorted output switch into a load, its current is
  ≤ 30 V / 9.4 MΩ = 3.2 µA; with the TS string, ≤ 4.7 µA, inside the 8 µA
  no-call limit [calculated].
- **TS string ≥ 20 MΩ** from each terminal, to a 1.0 MΩ tap to logic ground (≤ 2.1 V at 30 VAC peak),
  with a ≤ 100 pF tap capacitor (τ ≈ 0.1 ms, 2° at 60 Hz), tap clamps to the rails, and a
  CMOS op-amp buffer (≤ 1 nA bias [candidate]) into the external ADC. **No
  polarity-gating switch.** The v7.1 clamp switch and peak detector are gone.
- **POL** (R > C, from the ACS diode pair) goes into an **ADC channel**, so
  each sample carries its polarity. No extra GPIO is needed.
- **V_AC** (the ACS divider, |v_RC| + V_f) is sampled in the same scan.

**Sampling (firmware, on the ADC stream):** ≥ 8 scans per half-cycle of {POL,
V_AC, TS_W1, TS_Y1, TS_G, TS_RHSW}, i.e. ≥ 1 kS/s per channel and ≈ 6 kS/s
aggregate [design limit]. Only samples with |v_RC| ≥ 50 % of that
half-cycle's peak are used, which is the middle two-thirds of each
half-cycle.

**Why both halves can be read against the bridge-negative ground.** Logic
ground sits ≈ V_f above C on R-positive half-cycles and ≈ V_f above R on
C-positive ones (§2.1). On each half, every terminal lies between R and C, so
every tap reads between ≈ −V_f and V_pk. The per-sample energisation e (1 = at R,
0 = at C) is:

```
R-positive half (POL = 1):  e = (v_T + V_f) / |v_RC|
C-positive half (POL = 0):  e = 1 − (v_T + V_f) / |v_RC|
```

(v_T is the tap reading scaled back to terminal volts and V_f the bridge drop;
a terminal at the lower supply reads ≈ −V_f, which the buffer floors at 0.)
So a terminal at C reads e ≈ 0 and a terminal at R reads e ≈ 1 on **both**
halves, within ≈ ± 0.05 (V_f spread and the ADC) [estimate]. For each half-cycle
firmware keeps e_max and e_min over its valid samples.

**Observation classes (per terminal, per polarity, per half-cycle):**

| Class | Condition | Meaning |
|---|---|---|
| **POWERED** | e_min ≥ 0.80 | terminal at R on that polarity |
| **CONFIRMED_OFF** | e_max ≤ 0.10 | terminal held at C by a load (coil, valve, electronic input ≤ 220 kΩ) |
| **OPEN** | 0.15 ≤ e_max ≤ 0.70 and e_min ≥ 0.05 | open terminal, capacitively coupled through the off switch against R_pd. **Provisional band**: Gate 2 sets it from fitted capacitances; bench T1 measures it. |
| **AMBIGUOUS** | anything else | never counts as off or open |
| (discarded) | any sample during AC_FAIL, V_AC < 16 VAC, or the 3 cycles after a command on that terminal | no evidence |

**Terminal states** (from **6 consecutive cycles**, i.e. 12 half-cycles,
100 ms at 60 Hz or 120 ms at 50 Hz):

| State | Rule |
|---|---|
| **FULL** | POWERED on both polarities |
| **HALF_POS / HALF_NEG** | POWERED on one polarity only, in every cycle of the window. This is a **single-FET short** signature, or an outside half-wave source. It is treated as powered. |
| **OFF** | CONFIRMED_OFF on both polarities |
| **OPEN** | OPEN on both polarities |
| **AMBIGUOUS** | anything else. It keeps **no** prior state. If it persists for **2 s** (outside AC_FAIL) on an unrequested W1 or Y1, it is treated as powered (`F_SENSE_AMBIG_x`, master opened). On G it is an alarm only. |

**Detection budget, physical onset → Q_M open (unrequested W1 or Y1 powered
on either polarity):**

| Step | 60 Hz | 50 Hz | Tag |
|---|---|---|---|
| Onset → first valid sample on the affected polarity | ≤ 16.7 ms | ≤ 20 ms | [calculated] |
| 6-cycle window | 100 ms | 120 ms | [design limit] |
| Classification task period plus latency | ≤ 100 ms | ≤ 100 ms | [design limit; firmware] |
| REQ_M low → Q_M off (EN path, §5.5) | ≤ 10 µs | ≤ 10 µs | [datasheet: S16] |
| Load current decay into the TVS | ≤ 3 ms | ≤ 3 ms | [estimate] |
| **Rh_sw dead, all thermostat-fed outputs off** | **≤ 0.22 s** | **≤ 0.25 s** | [calculated] |
| Equipment contact release after its coil current stops | + ≤ 0.1 s | + ≤ 0.1 s | [assumption; measured in F1h] |

- **Design claim:** ≤ 1.0 s from physical onset to load release.
- **Bench pass:** ≤ 1.5 s, measured from the terminal-voltage onset (FX-RC)
  to load-contact release (FX-CM). The claim covers settling, ADC, task delay
  and release, with ≈ 3× margin.
- The discrimination re-read (below) only **classifies** the fault after
  Q_M is already open. It does not add to the exposure.

**Pre-close probe (master open, nothing energised).** With Q_M open and every
EN low, R_probe, R_pd and the off-switch capacitances hold Rh_sw in a **PROBE
band** (e ≈ 0.2–0.6 on both polarities [estimate; Gate 2 sets it from the
fitted capacitances; bench T5 measures it]). The classes then read:

| TS_RHSW (Q_M open) | Terminals | Meaning |
|---|---|---|
| PROBE band on both polarities | all OFF or OPEN | no output switch shorted; Q_M open. Safe to close. |
| CONFIRMED_OFF on one or both polarities | — | **an output switch (or one FET) is shorted into a load**, pulling Rh_sw to C: `F_STUCK_ON_UNKNOWN`. Do not close Q_M. Find the terminal by elimination (§9.1). |
| POWERED on both polarities | the terminals do not explain it | **Q_M shorted**: `F_MASTER_SHORT` |
| POWERED | a terminal FULL | outside power **back-fed through a shorted output switch**, or a Q_M short: `F_BACKFEED`. Treat as stuck-on; do not attribute it to outside power. |

- **The probe energises nothing.** Load current through a shorted switch is
  ≤ 3.2 µA (≤ 4.7 µA with the TS string), below 8 µA and every FX-E1–E5
  pickup (E5: 30 V × 1 MΩ / 10.4 MΩ ≈ 2.9 V < 3.6 V) [calculated].
- **Limit:** a switch shorted into an **open** terminal (no load) leaves
  Rh_sw in the PROBE band. It is harmless, because there is no load, and it
  shows as FULL once Q_M closes.

**Discrimination test (in service).** Firmware runs it when an unrequested
terminal is FULL, HALF or AMBIGUOUS-for-2 s. Unchanged from v7.1 except where
marked:

1. Drop the opposing call: x = W1 → drop REQ_Y1; x = Y1 → drop REQ_W1. For
   x = G, defer to a no-call moment (FM3 is alarm only; `F_G_UNREQUESTED`
   meanwhile).
2. Open the master (REQ_M = 0) and read for **≥ 6 cycles after a 3-cycle
   blank** (≈ 150 ms; was 300 ms).
3. Decide:
   - **Outside power** needs **all** of: TS_x FULL (both polarities), TS_RHSW
     in the PROBE band (not POWERED, not CONFIRMED_OFF), and no other
     terminal FULL. Then `LOW_LIMIT_CALLING` (W1), `F_EXT_ENERGISED_Y1` or
     `F_EXT_ENERGISED_G`. Q_M re-closes (v7.1); W1 is blocked while TS_Y1 is
     FULL.
   - **Internal (stuck switch):** TS_x falls to OFF or OPEN. W1/Y1 →
     `F_STUCK_ON_x`, Q_M stays open. G → `F_STUCK_ON_G`, alarm only, Q_M
     re-closes.
   - **HALF that persists with Q_M open and TS_RHSW in the PROBE band** is
     neither: a real single-FET short cannot feed the terminal once Rh_sw is
     only probe-fed. It is `F_SENSE_HW` (a TS buffer stuck high reads exactly
     this way: e = 1 on one polarity and 0 on the other).
   - **Anything else** (AMBIGUOUS, TS_RHSW POWERED, more than one terminal
     FULL) → `F_BACKFEED` / unresolved: treated as internal (master stays
     open for W1/Y1), alarm.
4. **A live terminal during diagnosis may still be outside the thermostat's
   control.** The thermostat can only stop what it feeds.

**Master checks:**

- **`F_MASTER_OPEN`:** TS_RHSW not FULL with EN_M = 1 (no AC_FAIL).
- **Pre-close probe:** before every Q_M closure (boot, re-arm, re-close after
  a discrimination), read ≥ 6 cycles with Q_M open. In v7.1 a short
  hidden at boot was only seen after Q_M had already energised the load.
- **Daily test** (no call): REQ_M = 0 for 1 s; TS_RHSW must enter the PROBE
  band. Otherwise `F_MASTER_SHORT`.

**Idle-open capability (review item 8), per terminal:**

| Terminal | Idle open detectable? | Condition |
|---|---|---|
| W1, Y1, G (identical circuits) | **Yes, provisionally**, as OPEN | Q_M closed, switch off. Detects a wire missing or open **at or near the thermostat**. A wire open far away on a long cable may couple enough capacitance to C (≈ 50 pF/m [assumption]) to read CONFIRMED_OFF or AMBIGUOUS: **not detected**. The band is not proven until T1 with the fitted switch/TVS capacitance and cable lengths of 0, 3 and 15 m. |
| Rh_sw | n/a (internal node) | — |
| C, R | no (the thermostat is unpowered) | — |
| Any terminal **during its own call** | **no** (no current sense) | commissioning response check only |

There is no Y-specific exclusion in the hardware. If T1 shows the band
unreliable for a terminal, requirements should state "idle open detection:
best effort".

**Wiring check (commissioning):** each configured terminal must read OFF at
idle, and each unconfigured one OPEN. A G wire landed at Sun Peaks, where the
fan is configured absent, is flagged.

## 6. Failure-mode table

Single faults. "Detected" means firmware via terminal sense, with the §5.7
budget: **≤ 1.0 s design, ≈ 0.25 s predicted**, from physical onset to Q_M
open. "Hardware" means no firmware is involved. Faults latch in NVS until
installer ACK unless noted. The firmware actions are named in §9.1.

| # | Fault | Effect | Detection | Action | Residual |
|---|---|---|---|---|---|
| FM1 | **Q_W shorted, both FETs** (or EN_W / driver stuck on) | W1 energised without request | TS_W1 FULL, REQ_W1 = 0; discrimination: falls with Q_M open. At boot: pre-close probe (Rh_sw pulled to C). | `F_STUCK_ON_W1`; **Q_M latched open**; all outputs off; alert | heat runs ≤ 1.0 s; **if Y was on, W1 + Y1 overlap ≤ 1.0 s**; then no HVAC until repaired; the low-limit covers frost (§7) |
| FM1h | **One FET of Q_W, Q_Y or Q_M shorted** (the other blocks) | **half-wave** on that terminal (R-positive or C-positive halves, by which FET). Assumed able to actuate the load. | TS_x **HALF_POS / HALF_NEG** (both polarities are sampled, §5.7); same budget as FM1. For Q_M: TS_RHSW HALF with Q_M open (pre-close probe, daily test). | as FM1 / FM2 for W1/Y1 (`F_STUCK_ON_x`, class HALF); FM4 for Q_M | as FM1. This was undetectable in v7.1 for one of the two FETs. |
| FM2 | **Q_Y shorted** (both or one FET) | Y1 energised (full or half-wave) | as FM1 / FM1h | `F_STUCK_ON_Y1`; Q_M open | as FM1. Compressor min-off is broken once; the condenser's own anti-short-cycle remains. |
| FM3 | **Q_G shorted** (both or one FET) | fan runs (or hums on half-wave) | TS_G FULL/HALF, REQ_G = 0; discrimination deferred to a no-call moment | `F_STUCK_ON_G`; **alarm only, Q_M stays closed** (v7.1 ruling) | fan runs until repaired; heat and cool unaffected |
| FM4 | **Q_M shorted** (both or one FET) | master cannot open | **pre-close probe at every closure** and the daily test: TS_RHSW POWERED or HALF with REQ_M = 0 | `F_MASTER_SHORT`; outputs still work; alert | latent only between closures and daily tests. Then a second fault (FM1–3) is not bounded by the master. |
| FM5 | MCU pin REQ_x **stuck high** | that output on without request | TS_x without REQ_x | open Q_M (as FM1) | as FM1 |
| FM6 | REQ_W1 and REQ_Y1 **pins shorted together** | inputs always equal | hardware: both off; LOCKOUT_BOTH when driven | `F_LOCKOUT_BOTH`; heat and cool unavailable | none (fail-off) |
| FM7 | **Both drives asserted** (firmware bug, single gate fault) | — | hardware: **both held off**; LOCKOUT_BOTH | `F_LOCKOUT_BOTH` | none |
| FM8 | REQ_x pin **floating** (MCU reset, open trace) | — | pull-down → 0 | output off | none |
| FM9 | Lockout gate output stuck high (e.g. EN_Y) | as a shorted switch | as FM1 | open Q_M | as FM1 |
| FM10 | **Q_x open** (both FETs) / driver dead / VDDP lost | call has no effect | TS_x OFF with EN_x (V_DRV_PG for VDDP) | `F_NO_OUTPUT_x`; alert | loss of that function; frost: low-limit |
| FM10h | **One FET of Q_x open** | a call gives a half-wave (load may chatter or hum) | TS_x HALF while requested | `F_HALF_OUTPUT_x`: drop that call, alert | loss of that function |
| FM11 | **MCU hang** | requests frozen | hardware: TPS3430 → WDO | MCU reset, ARM cleared, all off; backlight dark until redraw | none |
| FM12 | Watchdog failed (no WDO) | hang not caught | boot ARM proof (§5.6) | `F_WDT_SELFTEST`; ARM refused | latent between boots |
| FM13 | ARM latch stuck set | WDO cannot cut either path | boot ARM proof: ARM must read 0 after WDO | `F_ARM_STUCK`; refuse operation | latent between boots |
| FM14 | V_SYS brown-out | logic unreliable | hardware supervisor | ARM cleared, all off | none |
| FM15 | ACS stuck "AC present" | DEAD/LOWPK miss a loss | PF catches it (9.3 ms–0.64 s, §4.2); firmware cross-checks V_AC against AC_FAIL | `F_AC_SENSE` | Y drop delayed ≤ 0.64 s |
| FM16 | ACS or PF stuck "fail" | Y blocked; HOLD_TRIP clears ARM | AC_FAIL with V_AC normal | `F_AC_SENSE`; no calls | fail-off |
| FM17 | Hold timer open (never trips) | hardware cut-off lost | **not detected in service** (bench P4) | firmware T_C_LOST still ends calls at 1.1 s | with a hung MCU during a C loss, WDO still clears ARM ≤ 1.84 s + 230 ms, unless the hang keeps kicking (double fault) |
| FM18 | Hold timer shorted (trips at once) | ARM lost on every dip | ARM lost with a short AC_FAIL | `F_HOLD_TIMER` | fail-off |
| FM19 | **TVS shorted** across Q_x | as a shorted switch | as FM1 | open Q_M | as FM1 |
| FM20 | TVS open | turn-off spike may avalanche the FET | not in service | — | FET may fail short → FM1/FM1h |
| FM21 | TS sense stuck high / low / buffer failed | false stuck-on, or masks faults | A stuck-high buffer reads e = 1 on one polarity and 0 on the other: a **HALF that persists with Q_M open and Rh_sw in the PROBE band**, which no real FET short can produce. A stuck-low buffer reads OFF while requested → FM10 class. | `F_SENSE_HW`; open Q_M if it is W1/Y1 | detection of FM1–3 lost for that terminal (latent until the next request) |
| FM22 | Open load / wire | idle: OPEN band; during a call: none | idle check (§5.7 capability table); commissioning | `F_OPEN_x` | open wire during a call undetected; a far-end open on a long cable may be undetected |
| FM23 | **Low-limit closes R–W** while cooling | W1 externally on + Y1 | TS_W1 FULL, stays with Q_M open, Rh_sw in PROBE band | `LOW_LIMIT_CALLING`; Y dropped ≤ 1.0 s | overlap ≤ 1.0 s (only below ≈ 4 °C at the equipment, where cooling is implausible) |
| FM24 | Supercap failed or empty | no ride-through or last gasp | C_est, M17 charge time | `F_HOLDUP_DEGRADED`; calls unaffected | dips reset the MCU (fail-off, re-sequence) |
| FM25 | Cell overvoltage | — | hardware 2.65 V comparator | Q_CELL latched open (M18) | none |
| FM26 | **R and C swapped** (bounded miswire) | no call can energise a load | pre-close probe: every loaded terminal FULL with no request before Q_M has closed | `F_RC_SWAPPED`; Q_M not closed; installer message | E5-class (≥ 1 MΩ) input sees ≈ 5 V via R_pd |
| FM27 | Shorted load / wire with an output on | transformer short current | F1 / furnace fuse | — | FET survives only within SOA (Gate 2, §2.3) |
| FM28 | **Y1 (or G) powered from outside** (miswire, foreign source) | equipment on that terminal runs; the thermostat cannot stop it | TS_x FULL, stays with Q_M open, Rh_sw in PROBE band | `F_EXT_ENERGISED_x`; **Q_M re-closed** (v7.1); for Y1, **firmware blocks W1 while TS_Y1 is FULL** | Y1 runs until the wiring is fixed. The W1 block is firmware only, so an overlap would need a second fault. |
| FM29 | WDT_RST latch stuck or misread | reset cause misreported | boot ARM proof step 1 (must read 0 after CLR_WDR) | log `F_WDT_LATCH` | none (no safety role) |
| FM30 | **Call wire on C** (bounded miswire) | the thermostat's supply current flows through that equipment input; it **may energise it from power-up** | V_AC low / abnormal → `F_SUPPLY_LOW`; the device may not boot | installer message | **not prevented by the thermostat**; the installation procedure (meter check of C) prevents it |
| FM31 | R_probe open | pre-close probe reads Rh_sw at C, which looks like a hidden short | probe | `F_STUCK_ON_UNKNOWN`; Q_M not closed | fail-off; the installer replaces the unit |
| FM32 | R_probe shorted | as Q_M shorted | as FM4 | `F_MASTER_SHORT` | as FM4 |
| FM33 | Persistent AMBIGUOUS on an unrequested W1/Y1 (noise, partial feed) | unknown | ≥ 2 s AMBIGUOUS outside AC_FAIL | `F_SENSE_AMBIG_x`: treat as powered (master opens, discrimination) | ≤ 2 s plus the FM1 budget of exposure if it really was powered |

**Summary.** The single faults that leave equipment on beyond firmware
detection are:

- FM4 (latent until the next probe or daily test);
- FM17 (needs a second failure);
- by the v7.1 rulings, FM3 (the fan only) and FM28 (outside power the
  thermostat cannot switch);
- FM30, which the installation procedure must prevent.

**The largest single-fault W1 + Y1 overlap is ≤ 1.0 s** (FM1, FM1h, FM2,
FM23), detected by firmware, ≈ 0.25 s predicted. FM33 can add up to 2 s
where the sense really is ambiguous. Requirements Safety text is in §9.1.

## 7. External mechanical low-limit (freeze protection)

**What.** A mechanical thermostat that **closes on temperature fall**, wired
**R–W at the equipment**:

- Mercer Island: across R and W at the furnace control board.
- Sun Peaks: across the zone controller's R and W inputs for that zone.

It needs no power and no firmware, and it works with the thermostat dead,
removed, unpowered or with a cut cable.

**Why at the equipment, not in the thermostat:**

- It survives every thermostat failure, including a destroyed board.
- It survives a cut thermostat cable and the loss of 24 VAC at the wall plate.
- It uses the same R as the equipment, so it cannot bridge two transformers.

**Requirements** [design limit; candidate parts unverified]:

| Item | Requirement |
|---|---|
| Action | SPST or SPDT, closes on fall |
| Setpoint | about 4–5 °C (≈ 40 °F), fixed or lockable; differential ≤ 3 K |
| Contact rating | ≥ 30 VAC, ≥ 1 A pilot duty at 24 VAC (the W load is a gas-valve or board input, typically < 1 A [assumption]). Contacts rated for line-voltage pilot duty are acceptable at 24 VAC if the maker states a low-voltage minimum load compatible with a board input. |
| Sensing | in the space or near the risk point (not in the furnace cabinet, which is warm while running) |
| Wiring | the **same R** as the thermostat. A low-limit fed from another transformer could put up to 85 V peak across Q_W and its TVS. |
| Candidates | low-voltage line/freeze thermostats from Honeywell, Johnson Controls (A19 family), White-Rodgers and similar [candidate; **datasheets not reviewed, availability unverified**]; a Gate 2 survey picks one. No purchase. |

**Thermostat interaction:**

- W1 is energised from outside, and the gas valve runs on the furnace's own
  safeties (high-limit, flame proving).
- The thermostat sees TS_W1 FULL, persisting with Q_M open and Rh_sw in the
  PROBE band (§5.7), and reports
  `LOW_LIMIT_CALLING`.
- Firmware holds Y off while it lasts.
- The low-limit is **not self-tested** (lead ruling). It is verified at
  installation (bench LL1/LL2 for the procedure; Gate 6 on site).

**Installing it at the furnace or zone controller is Gate 6** work with a
qualified person. The install hold now requires the low-limit to be fitted
and tested at each site.

## 8. v2: furnace adapter (deferred)

Unchanged lessons from v6.1 §7:

- Y-only must be unrepresentable; Y is fed through G at the adapter.
- The adapter needs its own W/Y interlock.
- Feedback needs per-cycle freshness.
- Venstar ACC0410 precedent [S22].
- Installing it is Gate 6.

v1 must not preclude it [design limit]:

- two spare terminal positions;
- DNP footprints to steer the Y1/G outputs onto one terminal;
- a MODE strap footprint;
- **≥ 2 spare channels on the external ADC.**

The solid-state switches can drive a polarity-encoded line through series
diodes, as the relays could.

## 9. MCU pins and heat

**Pin budget, ESP32-S3 with a QSPI 480 × 480 frame-memory panel:**

| Group | Pins |
|---|---|
| Safety outputs (direct, non-strapping, 10 kΩ pull-down): WDI, ARM_SET, REQ_M, REQ_W1, REQ_Y1, REQ_G, CLR_GAP, RUN_HOLD | 8 |
| CLR_WDR (10 kΩ pull-down; clears WDT_RST only, v7.1) | 1 |
| CHG_INH, BL_PWM (pull-down), PANEL_RST (pull-down), TOUCH_RST | 4 |
| AC_FAIL IRQ | 1 |
| Reset/recovery button (non-strapping; no path to the drive logic) | 1 |
| SPI (SCK, MOSI, MISO) + ADC_CS + STAT_LD (two cascaded 74HC165s: byte 0 ARM, AC_FAIL, GAP, HOLD_TRIP, PF, LOCKOUT_BOTH, CELL_OV, V_DRV_PG; byte 1 bit 0 WDT_RST, bits 1–7 spare) | 5 |
| I²C + touch INT | 3 |
| QSPI panel (CS, SCK, D0–D3) | 6 |
| **Total** | **29** (unchanged: POL goes to an ADC channel, not a GPIO) |

- **Fit:** 29 of 29 free pins with an octal-PSRAM module (no spare), or 29 of
  34 with a quad-PSRAM module [datasheet: S1 §2.3]. **Recommendation:** a
  quad-PSRAM module.
- **External ADC (v7.2): ≥ 12 channels**, ≥ 10 kS/s aggregate, SPI, with a
  sequencer. Uses: V_AC, V_bus, V_SUP, cell NTC, **POL**, TS_W1, TS_Y1, TS_G,
  TS_RHSW (9), plus 2 spares for v2 (§8) and 1 more spare. The terminal
  scan is 6 channels at ≥ 960 scans/s ≈ 5.8 kS/s [design limit]. A
  12–16-channel 12-bit SAR ADC with ≥ 100 kS/s and an auto-sequence mode
  fits [candidate class; Gate 2 picks the part]. The scan runs from a timer
  with DMA; the CPU only classifies.
- **ESP32-P4 + C6** remains the alternative (lead ruling).

**Heat at the sensor [estimate]:**

- **Baseline:** ≈ 0.5–1.0 W, plus 0.08 W of drivers continuously (at
  2 × typical).
- **Backlight:** 0.02–0.33 W.
- **Switches:** ≤ 0.27 W during cool + fan, and ≤ 0.17 W during heat + fan.
- Compensation stays keyed on call state and brightness. TH2 and TH3
  measure it.

## 9.1 Changes other documents need (not edited here)

**Firmware (`control-spec.md`), exact names:**

- **Outputs (GPIO), unchanged:** `WDI`, `ARM_SET`, `REQ_M`, `REQ_W1`,
  `REQ_Y1`, `REQ_G`, `CLR_GAP`, `RUN_HOLD`, `CLR_WDR`, `CHG_INH`, `BL_PWM`,
  `PANEL_RST`, `TOUCH_RST`.
- **Inputs:**
  - `AC_FAIL` (IRQ and status).
  - Status byte 0: `ARM`, `AC_FAIL`, `GAP`, `HOLD_TRIP`, `PF`,
    `LOCKOUT_BOTH`, `CELL_OV`, `V_DRV_PG`. Byte 1 bit 0: `WDT_RST`.
  - ADC: `V_AC`, `V_BUS`, `V_SUP`, `CELL_NTC`, **`POL` (new)**, `TS_W1`,
    `TS_Y1`, `TS_G`, `TS_RHSW`.
- **Terminal sense (v7.2, replaces the v7.1 ratio r, the 300 ms settle and the
  < 10 / 20–75 / > 85 % bands):**
  - Sample ≥ 8 scans per half-cycle. Use only samples with \|v_RC\| ≥ 50 % of
    that half-cycle's peak.
  - Per-sample energisation e: R-positive half (POL = 1): e = (v_T + V_f) /
    \|v_RC\|; C-positive half: e = 1 − (v_T + V_f) / \|v_RC\|.
  - Per-polarity classes: `POWERED` e_min ≥ 0.80; `CONFIRMED_OFF`
    e_max ≤ 0.10; `OPEN` 0.15 ≤ e_max ≤ 0.70 and e_min ≥ 0.05 (provisional);
    otherwise `AMBIGUOUS`.
  - Terminal state `TS_STATE_x` over **6 cycles**: `FULL`, `HALF_POS`,
    `HALF_NEG`, `OFF`, `OPEN`, `AMBIGUOUS`, and **`NO_AC`** (any sample in
    AC_FAIL, V_AC < 16 VAC, or within 3 cycles of a command on that terminal).
    `NO_AC` and `AMBIGUOUS` never count as off. During AC_FAIL a W/G/low-limit
    terminal is "not confirmed", never "confirmed off".
  - HALF counts as powered for every stuck-on rule.
  - AMBIGUOUS ≥ 2 s on an unrequested W1/Y1 → `F_SENSE_AMBIG_x`, handled as
    powered.
  - **Budget:** classify every ≤ 100 ms; onset → REQ_M low ≤ 0.22 s (60 Hz) /
    0.25 s (50 Hz); design claim ≤ 1.0 s to load release.
- **Pre-close probe (new):** before **every** REQ_M rising edge (boot, re-arm
  after HOLD_TRIP, re-close after a discrimination), read ≥ 6 cycles with Q_M
  open and every REQ low:
  - TS_RHSW in the `PROBE` band (e ≈ 0.2–0.6 on both polarities,
    provisional), and every terminal OFF or OPEN → close.
  - TS_RHSW CONFIRMED_OFF on either polarity → `F_STUCK_ON_UNKNOWN`; do not
    close. Hardware cannot say which output is shorted.
  - TS_RHSW POWERED or HALF → `F_MASTER_SHORT`.
  - Every loaded terminal FULL before Q_M has ever closed this boot →
    `F_RC_SWAPPED`; do not close.
  - A terminal FULL and TS_RHSW in PROBE → outside power (as discrimination).
  - **v7.2.1, Q-W2 (R/C swap vs a low-limit at first boot).**
    - **What TS_RHSW reads:** the PROBE band, the same as for outside
      power. e is referenced to the terminal labels, and with R and C
      swapped every node that Rh_sw couples to sits at the same labelled
      potential as in the outside-power case:
      - R_probe goes to the "R" label;
      - Q_M Coss goes to the "R" label;
      - the off Q_W capacitance goes to W1, which is at the "R" label either
        through its load or through the low-limit contact;
      - R_pd goes to "C".
      Estimate: e ≈ 0.55 in both cases, against ≈ 0.4 for a normal idle
      W1-only install. All three are in PROBE. [estimate, from 4.7/9.4 MΩ
      and ≈ 250–500 pF switch capacitance at 60 Hz; T5 measures it]
    - **Can firmware tell them apart with TS_RHSW alone? No, not at the
      probe.** On a W1-only install the swap and a calling low-limit
      present identical node voltages: W1 FULL, other terminals OPEN,
      TS_RHSW in PROBE. No static voltage reading separates them, and
      nothing in hardware measures source impedance or current.
    - **What does separate them:**
      1. **Two or more loaded terminals FULL ⇒ swap, reliably.** A low-limit
         wired R–W feeds only W1. So with Y1 or G wired and loaded, all of
         them FULL means `F_RC_SWAPPED`. [calculated]
      2. **W1 later reads OFF, with no rewiring, ⇒ it was outside power.**
         With R and C swapped, W1's load ties it permanently to the "R"
         label, so it can never read OFF. A low-limit opens once the space
         warms. Firmware may then clear `F_RC_SWAPPED`, reclassify the event
         as `LOW_LIMIT_CALLING` and close Q_M after a normal pre-close probe.
         [calculated; the rule needs firmware ownership]
    - **Default:** keep `F_RC_SWAPPED` for a single FULL W1 with nothing
      else loaded, and do not close Q_M. This is harmless in both cases:
      - if it is a swap, no call could work anyway;
      - if it is a low-limit, the furnace is already being called by it.
      The only cost is a wrong installer message until rule 2 resolves it.
      UX should word E10 `rc_swapped` on a W1-only install as "R and C may
      be swapped, or the heat wire is powered from outside".
- **Discrimination test:** blank 3 cycles, read 6 (≈ 150 ms; was 300 ms).
  - Outside power needs TS_x `FULL` **and** TS_RHSW in `PROBE` **and** no
    other terminal FULL.
  - HALF persisting with Q_M open and TS_RHSW in `PROBE` → `F_SENSE_HW`.
  - Anything else → `F_BACKFEED`, treated as internal: Q_M stays open for
    W1/Y1.
  - Never infer "outside power" from TS_x alone.
- **Master/priority table inputs (for item 2):**
  - Q_M is closed iff ARM = 1 ∧ REQ_M = 1. Hardware opens it on ARM loss;
    hardware never closes it.
  - POR state and the software-reset case: §3.5. After a software reset ARM
    may read 1 with every output open. Firmware must not treat that as a
    proven arm: run the boot ARM proof and the pre-close probe before REQ_M.
  - The **persisted-fault gate is firmware (NVS)**. A hardware gate is not
    cheap and would not survive a power cycle (§3.5).
  - The REQ_M drop reasons: FM1/1h/2/5/9/19/33 on W1/Y1 (latched); the
    discrimination test; the daily test; `F_RC_SWAPPED`,
    `F_STUCK_ON_UNKNOWN`, `F_MASTER_SHORT` at the probe (Q_M not closed).
    FM3 (G) is alarm only.
  - **Degraded heat by cycling the master** is **not** offered in hardware.
    If control-spec allows it with Q_W shorted, firmware must:
    - veto every Y request while Q_M is closed (the lockout sees requests, not
      terminals);
    - require TS_Y1 OFF on both polarities;
    - require no AMBIGUOUS and no protective stop.
- **Restart matrix inputs (item 3):** §4.4 table. Y min-off origin = the
  AC_FAIL IRQ timestamp, or boot time after any MCU reset; external-Y origin =
  the last POWERED half-cycle of TS_Y1. GAP blocks EN_Y, not a shorted Q_Y.
- **Watchdog:** WDI idle **low**; a kick is a 10–100 µs high pulse (falling
  edge counts); first kick **1200–1300 ms after reset release**, then every
  1000 ms (950–1300 ms). Boot ARM proof per §5.6: the pass needs flag (NVS)
  ∧ WDT_RST = 1 ∧ ARM = 0 ∧ V_DRV_PG = 0. The reset reason is not a pass
  criterion.
- **Power admission (new):**
  - Wi-Fi TX airtime ≤ 50 % in any 10 s window (pace outbound bulk
    transfers). TX power is capped at 21 dBm.
  - Last-gasp window `t_pub` per §3.2 from V_SUP and C_est: ≤ 5.0 s, and
    ≥ 4.78 s at the worst 12 F corner. HA event first, then ntfy if
    t_pub ≥ 2.0 s.
  - Flash completion ≤ 0.6 s before publishing. Backlight off.
- **Unchanged:**
  - `REQ_M` held on whenever armed;
  - the v7.1 Y1-external W1 block (now keyed on TS_Y1 `FULL` or `HALF`, and
    held for 3 cycles after OFF);
  - the G discrimination deferred to a no-call moment;
  - `WDT_RST` read/clear at boot;
  - GAP clearing after min-off;
  - re-arm after HOLD_TRIP with AC clear ≥ 1 s and V_AC ≥ 19.2 VAC;
  - T_C_LOST 1.0 s;
  - the task watchdog on the UI task;
  - M17 30 min; `C_est` threshold 7.0 F.
- **Fault names:**
  - **New:** `F_HALF_OUTPUT_W1/Y1/G`, `F_STUCK_ON_UNKNOWN`, `F_RC_SWAPPED`,
    `F_BACKFEED`, `F_SENSE_AMBIG_W1/Y1/G`, `F_SUPPLY_LOW`.
  - `F_STUCK_ON_x` gains a class attribute (`FULL`, `HALF_POS`, `HALF_NEG`).
  - **Kept:** `F_STUCK_ON_W1/Y1/G`, `F_NO_OUTPUT_x`, `F_OPEN_x`,
    `F_MASTER_SHORT`, `F_MASTER_OPEN`, `F_EXT_ENERGISED_Y1/G`,
    `LOW_LIMIT_CALLING`, `F_LOCKOUT_BOTH`, `F_WDT_SELFTEST`, `F_ARM_STUCK`,
    `F_AC_SENSE`, `F_HOLD_TIMER`, `F_SENSE_HW`, `F_G_UNREQUESTED`,
    `F_WDT_LATCH`, `F_HOLDUP_DEGRADED`, `F_HOLDUP_CHARGE`, `F_CELL_OV`,
    `F_CELL_HOT`.
  - The fault table maps to FM1–FM33.

**UX (`ux-direction.md`):**

- **Last gasp:** "up to 5 s, best effort" (≥ 4.78 s worst corner with 12 F).
  HA first, then ntfy. Backlight off by default. A lit "power lost" frame at
  ≤ 20 % is an option, giving ≈ 4.3 s worst corner.
- **No backlight cap.**
- **New messages:**
  - `F_RC_SWAPPED`: "R and C appear swapped. Nothing will run until the
    wiring is fixed."
  - `F_STUCK_ON_UNKNOWN`: "An output is stuck on. All equipment is switched
    off. Service needed."
  - `F_HALF_OUTPUT_x`: "W1/Y1/G output faulty."
  - `F_SUPPLY_LOW`: "24 V supply abnormal. Check the C wire."
  - The `F_STUCK_ON_x` text is unchanged (a half-wave is the same message).
- **Terminal states shown to the installer:** connected / not connected /
  powered / **unknown** (AMBIGUOUS or NO_AC). Never "off" while AC is failing.

**Requirements (lead), proposed text:**

- **Functional 7:**
  - "Loss of 24 VAC at the thermostat with R live: Y off at once; every
    load terminal fed by the thermostat de-energised ≤ 2.0 s (hardware).
    W1/G ride through gaps up to T_C_LOST. The external low-limit's R–W
    branch is outside this requirement."
  - "Supply: guaranteed operation ≥ 17.5 VAC; 16.5–17.5 VAC may be treated as
    a loss (fail-off)."
  - "Input ≤ 4.5 VA RMS over a sliding 10 s window and ≤ 6.7 VA over a
    sliding 200 ms window, power-up/AC-return inrush (≤ 200 ms per event)
    excepted from the 200 ms limit. Predicted 2.13 VA steady, 3.42 VA worst
    admitted window (TX airtime ≤ 50 % per 10 s). Provisional until P1,
    including PF and η."
  - "Last gasp: best effort, up to 5 s of radio time, independent of the
    output cut-off."
- **Safety:**
  - "A shorted output switch, including a single shorted MOSFET (half-wave),
    is detected by two-polarity terminal sense and the master opens ≤ 1.0 s
    from onset (W1/Y1; a stuck G is alarm only). Worst single-fault W1 + Y1
    overlap ≤ 1.0 s. A shorted switch found at the pre-close probe is never
    energised."
  - "R/C reversal is detected before any output is energised. A call wire
    landed on C may energise that equipment from power-up; installation
    procedure prevents it."
  - Keep the hardware lockout, watchdog and 8 µA no-call limit (now with
    R_probe, ≤ 6.5 µA predicted, provisional until N2).
- **Idle-open capability (item 8):** replace the old Y-open exclusion with:
  "W1, Y1 and G: an open wire at or near the thermostat is detected at idle
  (best effort; a far-end open on a long cable may not be). An open wire
  during a call is not detected by hardware."

## 10. Open items

- **Lead decisions (v7.2):**
  - 12 F with the energy admission rule (recommended), or 15 F (full 5.0 s at
    every corner; a 2.5 mm larger can);
  - accept the TX airtime admission limit (≤ 50 % per 10 s);
  - accept R_probe (9.4 MΩ) and the pre-close probe;
  - accept the ≥ 17.5 VAC guaranteed-operation wording;
  - T_DEAD stays 3.0 ms unless P3b fails (fallback 2.2 ms).
- **Ruled in v7.1:** 12 F; FM3 alarm only; outside power on Y1 re-closes the
  master; WDT_RST latch.
- **Open (UX):** the "power lost" frame (§3.3).
- **Gate 2:**
  - MOSFET SOA vs F1 at the prospective current, worst phase and startup
    abort (§2.3); R_f fit;
  - TVS part, capacitance (≤ 100 pF target from the maker's curve), clamp and
    pulse derating. **Leakage, TVS capacitance and clamp claims are
    provisional until N2/S4 with fitted parts.**
  - TPSI3050 C_DIV, R_PXFR and IVDDP (no datasheet maximum, so B1 measures it);
    C_GS fit (B5);
  - ESP32-S3 CHIP_PU reset behaviour (RTC retention, reset reason);
  - TPS3430 CWD if boot-to-first-kick > 1.2 s (W9);
  - V_DRV switch with quick output discharge;
  - ≥ 12-channel ADC; TS buffers; the PROBE and OPEN bands from fitted
    capacitances;
  - buck; C_bulk; F1 2.5 A T derating.
- **Assumptions to measure:** contactor release ≥ 10 ms (S3, P3b); half-wave
  actuation (F1h records whether FX-C1–C3 and FX-E pick up); PF and η (P1).
- **Low-limit:** candidate survey with datasheets (§7). Site location and
  wiring are Gate 6. Field qualification is a tracked hold (review item 7).
- **Site facts:** transformer VA (Sun Peaks, 5 units); same-transformer C at
  MI; the zone-controller input type at Sun Peaks (FX-E envelope).
- **Unverified:** availability of every part (TPSI3050, CSD19538Q3A,
  CSD19537Q3, TPS61094, SCCS30B126SRB, SCCT30B156SRB, TPS3430); SMAJ/SMBJ48CA
  data; the S15 ESR column assignment.
- **Escalation:** none. Low-voltage, bench only.

## Sources

All accessed 2026-12-10. IDs are kept from earlier versions where reused.

| ID | Source | Used for |
|---|---|---|
| S1 | Espressif, *ESP32-S3 Series Datasheet* v2.2, §2.3, Tables 2-8, 5-6, 5-7. <https://documentation.espressif.com/esp32-s3_datasheet_en.pdf> | RX 91 mA, TX 340 mA, GPIOs |
| S10 | Omron, *G7L*, J055-E1-15. <https://omronfs.omron.com/en_US/ecb/products/pdf/en-g7l.pdf> | bench load FX-C2 |
| S13 | Schneider Electric, *8910DPA32V14*. <https://www.se.com/us/en/product/8910DPA32V14/> | bench load FX-C1 |
| S14 | Omron, *G2R*, K013-E1-20. <https://omronfs.omron.com/en_US/ecb/products/pdf/en-g2r.pdf> | bench load FX-C3 |
| S15 | KYOCERA AVX, *SCC Series* TDS-SC-0001 Rev 11. <http://datasheets.kyocera-avx.com/AVX-SCC.pdf> | SCCS30B106/126SRB, SCCT30B156SRB: C, tolerance, size, ESR, end-of-life definition |
| S16 | TI, *TPSI3050* SLVSGO9C. <https://www.ti.com/lit/ds/symlink/tpsi3050.pdf> | switch driver: isolation, VDDH, IVDDP, timing, UVLO, active keep-off, three-wire mode |
| S19 | TI, *TPS3430* SBVS366A. <https://www.ti.com/lit/ds/symlink/tps3430.pdf> | watchdog |
| S22 | Venstar, *ACC0410* 88-618 Rev. 2. <https://files.venstar.com/accessories/ACC0410ManualRev2.pdf> | v2 precedent |
| S23 | TI, *TPS61094* SLVSFH6C. <https://www.ti.com/lit/ds/symlink/tps61094.pdf> | hold-up converter |
| S24 | TI, *CSD19538Q3A* SLPS583B. <https://www.ti.com/lit/ds/symlink/csd19538q3a.pdf> | output FETs: 100 V, R_DS(on), Coss, IDSS, IDM 37 A, EAS 8.1 mJ |
| S25 | TI, *CSD19537Q3* SLPS549B. <https://www.ti.com/lit/ds/symlink/csd19537q3.pdf> | master FETs: R_DS(on), Coss, IDM 219 A |

Not retrieved: TVS datasheets (SMAJ/SMBJ48CA); low-limit thermostat
datasheets. Relay sources S30–S36 and the backstop material are history in
`2f52a28`.
