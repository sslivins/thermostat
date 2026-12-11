# Power architecture: C-powered thermostat, solid-state outputs (v7.1)

**v7.1 (lead rulings, 2026-12-10):**

- FM3, G stuck on: alarm only; the master stays closed (§6).
- Y1 powered from outside: the master re-closes after the discrimination
  check, and firmware blocks W1 while TS_Y1 is live (§5.7, FM28).
- HD-3: a readable watchdog-reset latch, WDT_RST (§5.6).
- 12 F confirmed (§3.2).

Status: **Gate 1, v7: a rewrite, not a patch.** It follows the rescope ruling
(issue #1 comment 7604882437), the lead's v7 brief, and two later rulings: the
R-feed master switch is **required**, and asserting both W1 and Y1 holds
**both** off. It also covers the UX v10 additions: the watchdog resets the MCU
(§5.6), the terminal sense is on the terminal side and referenced to C (§5.7),
and the last-gasp budget (§3.3). v6.1 is at `2f52a28` and is kept as history
only (§0).

**Tags.**

- [datasheet: Sx] is a primary manufacturer document (see Sources).
- [calculated] is arithmetic from tagged inputs.
- [estimate] is engineering judgement.
- [assumption] is unconfirmed.
- [design limit] is a requirement this document sets.
- [candidate] is a part that has not been reviewed against its datasheet.

Nothing here has been measured. Every number marked provisional waits for the
bench test named beside it (bench-plan v8).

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
| Hardware charge inhibit, charge governor, 4.04 VA | **Not needed.** Predicted ≤ 2.43 VA steady and ≤ 4.26 VA worst case (§2.2) |
| 18 F hold-up cell | **12 F** (§3) |
| C_bulk 680 µF, main buck plus BUCK_C | C_bulk 220 µF, one buck (§2) |
| M8 overcurrent comparator | Fuse F1 coordinated with MOSFET SOA at Gate 2 (§2.3) |
| Kept | C-only input stage, ACS (DEAD/LOWPK), PF, hold timer, V_SYS supervisor, TPS3430 watchdog contract, TPS61094 hold-up, M18 cell OV, §3.6 restart, transformer-headroom rule, S3 + QSPI baseline, isolated debug, v2 adapter provisions |

Review #4 findings F1–F5 and F9–F11 are superseded by the rescope. F7 and F8
carry over. The next review is a full Gate 1 review.

## 1. Verdict

**Feasible.** A C-powered thermostat with three solid-state outputs, a
required solid-state master switch, a hardware W1/Y1 lockout, a hardware
watchdog, an AC-loss cut-off and per-terminal sense fits the budget easily:

- **≈ 2.06 VA** with everything running, **2.43 VA** while the hold-up
  charges, and **4.26 VA** worst case with Wi-Fi transmitting continuously
  for a whole 10 s window. The limits are ≤ 4.5 VA RMS over 10 s and
  ≤ 6.7 VA peaks. [calculated; PF estimate; **provisional until P1**]
- The call state no longer changes the input power, because no coil is fed
  from the thermostat. So no governor, inhibit or kick arbiter is needed.
- Outputs are default-off on power-up and on any logic, watchdog or supply
  failure: the driver is unpowered and its active clamp holds the gate low.
- Freeze protection is the firmware frost floor plus an external mechanical
  low-limit that works with the thermostat dead or removed.

Residual risks are listed in §6. The largest: a shorted W1 or Y1 switch runs
its equipment until firmware detects it (≈ 1 s) and opens the master.

## 2. Input stage and budget

### 2.1 Block

```
R ──PTC1──┬────────────────────────────────── F1 ─ Q_M (master) ─ Rh_sw ─┬─ Q_W ─ W1
          │                                                              ├─ Q_Y ─ Y1
          ├─ TVS_in (R–C, ≥ 45 V stand-off)                              └─ Q_G ─ G
          └─ R_inrush 15 Ω ∥ Q_byp ─ BRIDGE ─ C_bulk 220 µF ≥ 63 V ─ BUCK (≥ 60 V in, 3.50 V, ≥ 1.0 A) ─ TPS61094 ─ V_SYS
C ─────────────────────────────┘          │                                                        └─ Q_CELL ─ C_HU 12 F
                                          └─ PF: V_bus < 15 V
R, C ── own diode pair ── ACS: DEAD ∨ LOWPK = AC_FAIL; POL (R > C) for the terminal sense
W1, Y1, G, Rh_sw ── R_pd 4.7 MΩ to the C terminal; TS string ≥ 20 MΩ to logic ground, polarity-gated (§5.7)
V_SYS ── V_DRV load switch (EN = ARM) ── VDDP of all four TPSI3050s
```

- **C direct only.** No stealing and no adapter. The two ACS and PF detectors
  stay as in v6.1 (§4).
- **Logic ground** is the bridge negative. It sits a diode drop from R or C on
  alternate half-cycles, so it is neither. This is why the terminal sense is
  polarity-gated (§5.7). A half-wave supply with logic ground at C was
  considered and rejected: its lower power factor would push the worst case
  above 4.5 VA [estimate].
- **USB and debug** only through an isolator while 24 VAC is connected
  (unchanged).
- **Inrush:**
  - R_inrush is 15 Ω, giving ≤ 2.9 A peak at 30 VAC [calculated].
  - It absorbs ½ C V² = ½ × 264 µF (+20 %) × 42.4² ≈ **0.24 J** per power-up
    [calculated], so it is pulse-rated for ≥ 0.3 J and ≥ 2 W.
  - Q_byp bypasses it once V_bus has been > 20 V for ≥ 100 ms. The delay comes
    from an RC on V_bus, not from the MCU.
  - A bypass that fails open costs efficiency only.
- **C_bulk 220 µF ± 20 % ≥ 63 V.** No coil peaks need it any more:
  - ripple at 2.2 W and 25 V is ≈ 1.7 V p-p [calculated];
  - V_bus decays from 34 V to the 15 V PF threshold in ≈ 55 ms at 2.2 W
    [calculated: ½ × 264 µF × (34² − 15²) / 2.2 W].

### 2.2 Worst-case budget (every overlapping state)

**Rail loads (V_SYS, 3.3 V):**

| Item | Current | Power | Tag |
|---|---|---|---|
| ESP32-S3 Wi-Fi RX, continuous | 91 mA | 0.300 W | [datasheet: S1 Table 5-7] |
| CPU active plus PSRAM | 60 mA | 0.198 W | [estimate] |
| Panel and backlight, full brightness | 100 mA | 0.330 W | [estimate; panel not chosen] |
| Sensors, touch, ADC, watchdog, comparators | 10 mA | 0.033 W | [estimate] |
| TPSI3050 × 4, three-wire mode. VDDP 3.1 mA typ each at 3.3 V with R_PXFR 7.32 kΩ; taken as 4.0 mA each. Drawn whether EN is high or low. | 16 mA | 0.053 W | [datasheet: S16 IVDDP; +30 % estimate; EN-low draw an assumption] |
| Lockout and ARM logic, peak detectors, V_DRV switch | 3 mA | 0.010 W | [estimate] |
| **Steady rail, not charging** | **280 mA** | **0.924 W** | [calculated] |
| Hold-up charging, 50 mA + 20 % into ≈ 2.5 V, rail side | — | +0.170 W | [datasheet: S23 ICHG; calculated] |
| Wi-Fi TX burst, 802.11b at 21 dBm, replacing RX | +249 mA | +0.822 W | [datasheet: S1 Table 5-7] |

**Conversion:** 1 W on the rail = **2.225 VA** at the input. This uses buck
η 0.85, a 4 % bridge loss and PF 0.55 for a capacitor-input bridge
[calculated; η and PF estimates, as v6.1].

| State (all overlaps) | Rail | Input | vs limit | Tag |
|---|---|---|---|---|
| Idle, screen dark, Wi-Fi associated (light sleep) | ≈ 0.25 W | ≈ 0.6 VA | — | [estimate] |
| Any call state (heat, cool, fan, combinations), full backlight, RX continuous, not charging | 0.924 W | **2.06 VA**, 103 mA at 20 VAC | 4.5 VA | [calculated] |
| The same while charging (≤ 16.3 min after power-up or an outage) | 1.094 W | **2.43 VA** | 4.5 VA | [calculated] |
| The same with TX at 30 % duty (P1(b) case: OTA, reconnect storm) | 1.341 W | **2.98 VA** | 4.5 VA | [calculated; duty estimate] |
| **Worst bound:** charging + TX for the whole 10 s window | 1.916 W | **4.26 VA**, 213 mA at 20 VAC | 4.5 VA (5 %); 225 mA | [calculated] |
| Peak ≤ 200 ms | no larger transient than the row above (no coils, no kicks) | **4.26 VA** | 6.7 VA | [calculated] |
| Power-up, ≤ 100 ms: C_bulk inrush through R_inrush (2.9 A peak), then TPS61094 soft-start at 300 mA | — | outside the window; one event per power-up | P2 records it | [datasheet: S23 I_SS] |

- **Load-path losses are not on this budget.** The switch on-resistance sits in
  the R → load → C path: ≤ 0.27 W in cool + fan (§5.2). That is a ≤ 0.25 V
  drop at 1 A, on the equipment side. It is counted in transformer headroom,
  not in the 4.5 VA.
- **Main buck ≥ 1.0 A at 3.50 V.** This covers the V_SYS peak of
  1.916 W / 3.3 V = 0.58 A plus the 300 mA TPS61094 soft-start [calculated].
- **No governor, no charge inhibit, no kick arbiter.** The worst bound
  assumes continuous TX for 10 s, which no real duty cycle reaches. The 5 %
  margin left in that bound rests on the PF estimate, so the number is
  provisional until P1.

### 2.3 Protection and transformer headroom

| Element | Requirement | Purpose |
|---|---|---|
| PTC1, power path only | hold ≥ 0.35 A at 40 °C, trip ≤ 0.9 A, ≥ 60 V | supply-path faults |
| **F1**, R feed to Q_M | time-lag; ≥ 1.5 A continuous plus the contactor inrush measured in S2; I²t coordinated with the **MOSFET SOA** at the site transformer's prospective current (Gate 2) [design limit] | wiring short with a switch on. The furnace's own 24 V fuse (typically 3–5 A [assumption]) is upstream. |
| TVS_in, R–C | bidirectional, ≥ 45 V stand-off (42.4 V peak at 30 VAC) | transformer transients |
| Bridge, bulk, buck | ≥ 60 V | margin over the clamp |
| Reverse R/C | the bridge accepts either. With R and C swapped, Rh_sw is fed from C and no call can energise a load. Commissioning sees no terminal respond (C5). | miswire |

**Short-circuit SOA (Gate 2).** A W1–C wiring short with Q_W on puts the
transformer's short-circuit current through Q_M and Q_W until a fuse clears.
At 10–20 A [assumption: 40 VA class transformer] the FETs are fully on, so
the stress is I²R: about 24 W per CSD19538Q3A at 20 A for the fuse's clearing
time [calculated at 59 mΩ].

- The rated pulse current is 37 A for ≤ 100 µs [datasheet: S24].
- Gate 2 checks the SOA curve against F1's clearing time.
- If it fails, there are two fallbacks:
  - use the CSD19537Q3 for the outputs as well (lower R, higher Coss; §5.3); or
  - add a secondary-side overcurrent cut-off on Q_M, powered from the
    TPSI3050's auxiliary supply [datasheet: S16, 50 mW aux].

**Transformer headroom (unchanged rule).** Worst existing load plus every
thermostat on that transformer must be ≤ 0.8 × nameplate VA [design limit].

- Use **4.5 VA per thermostat** (≈ 2.4 VA predicted typical) plus ≈ 0.3 VA of
  load-path loss.
- Sun Peaks: 5 units add ≤ 22.5 VA at the limit, about 12 VA predicted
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
- **EN = VIN_OK ∨ RUN_HOLD** and the restart table are kept from v6.1 §3.6
  (bench P10).
- **Not lithium.** One EDLC cell needs no balancing and adds no
  charging-safety scope.

### 3.2 Energy calculation

E_rail is energy on V_SYS. E_cell = E_rail / 0.85 (η_boost [estimate]).

| Phase | Load | Time | E_rail | E_cell | Tag |
|---|---|---|---|---|---|
| Ride-through, everything running (panel full, RX, drivers) | 0.924 W | 1.2 s (T_C_LOST 1.0 s + all-off 0.1 s + 0.1 s) | 1.109 J | 1.305 J | [calculated] |
| Last gasp: outputs off, drivers off, persist ≤ 0.3 s, publish ≤ 5.0 s, 0.2 s margin; **backlight off** | 0.70 W (RX/CPU/logic 0.53 W; TX at 20 % duty 0.16 W; 0.01 W misc) | 5.5 s | 3.850 J | 4.529 J | [calculated; TX duty estimate] |
| **Need** | | | 4.959 J | **5.834 J** | [calculated] |
| **Design target, × 1.25** | | | | **7.29 J** | [design limit] |

**Usable energy:**

- The window runs from the "ready" floor (true ≥ 2.265 V, v6.1 §3.7) down to
  a 1.75 V OCV floor.
- Worst-case capacitance is C × 0.90 (tolerance) × 0.70 (end of life) × 0.95
  (0 °C) = **0.5985 C** [datasheet: S15; estimate for 0 °C].
- E = 0.5985 C × (2.265² − 1.75²) / 2 = **0.6188 J per F** [calculated].

| Cell (S15) | Size | Usable, worst case | vs need 5.83 J | vs target 7.29 J |
|---|---|---|---|---|
| 10 F SCCS30B106SRB | Ø10 × 30 mm | 6.19 J | × 1.06 | **fails** |
| **12 F SCCS30B126SRB (chosen)** | **Ø10 × 30 mm** | **7.43 J** | **× 1.27** | **× 1.02, passes** |
| 15 F SCCT30B156SRB | Ø12.5 × 30 mm | 9.28 J | × 1.59 | × 1.27 |

**Chosen: 12 F, in the same can as 10 F (lead ruling, v7.1).**

- 10 F covers the need only with a 6 % margin at end of life and 0 °C.
  Shortening the publish window to 4 s does not fix that: it still fails the
  target (6.26 J needed vs 6.19 J).
- 10 F would have cost margin, not safety: an empty cell loses only the last
  gasp, never the safe state.
- **Decided: 12 F** (lead, v7.1).

**Peak check:**

- **Ride-through + TX:** (0.924 + 0.822) / 0.85 = 2.05 W from the cell.
  - ESR: 12 F is ≤ 50 mΩ at 10 ms [datasheet: S15, column order as read from
    the text extraction; confirm at Gate 2]. Allowing × 2 for end of life and
    × 1.5 for cold gives 0.15 Ω.
  - At I_SUP ≤ 1.4 A the cell needs an OCV ≥ 1.47 + 0.21 = **1.68 V**.
  - After 1.2 s of ride-through the cell is still at
    √(2.265² − 2 × 1.305 / 7.18) = **2.18 V** [calculated].
- **Shutdown + TX** at the 1.75 V floor: 1.59 W, terminal 1.51 V, 1.05 A.
  Passes [calculated].

**Charge time (12 F).**

- The slowest corner is 15.6 F at 40 mA: **16.3 min** to 2.5 V
  [calculated: 1.3 × 12 × 2.5 / 0.040].
- M17's 30 min charge limit is kept: no false alarm, no churn.
- **C_est threshold** for `F_HOLDUP_DEGRADED`: **7.0 F**.
  - 7.0 F still covers the need × 1.18 at 0 °C.
  - A cell at the datasheet end-of-life point reads 12 × 0.9 × 0.7 = 7.56 F,
    so it raises no false alarm [calculated].
- **Calls never wait for "ready."**

### 3.3 Last-gasp budget for UX and firmware

- **What it funds:** one shutdown, **≤ 5.0 s of radio time** after the outputs
  are off and state is persisted:
  - one Home Assistant event on the existing WebSocket connection, first;
  - then one ntfy HTTPS POST;
  - no retries. Delivery is best effort.
- **Keep the connections warm.** A cold TLS handshake to ntfy may not fit in
  5 s [estimate]. Firmware should keep both connections open, or accept
  "HA only".
- **Backlight off** during the last gasp (budgeted as off).
- **Option for UX:** a "power lost" frame at ≤ 20 % backlight costs
  +0.43 J (cell side) and drops the 12 F margin from × 1.27 to × 1.19 over
  the need (below the × 1.25 target). A lit frame at the full target margin
  needs 15 F. **Lead/UX decision**; the default is backlight off.
- **No backlight cap anywhere else.** With no coils, full brightness fits in
  every call state (§2.2). The v5.x governor caps are gone. The ride-through
  budget already includes a full panel for 1.2 s, so no dimming at AC_FAIL is
  needed either.

## 4. AC loss, AC_OK and return

**Requirement (kept):** all load terminals de-energised **≤ 2.0 s** after
24 VAC is lost at the thermostat input. Y goes off at once.

| Signal | Definition | Tag |
|---|---|---|
| **DEAD** | \|v_RC\| < 6.4 V ± 5 % for > 3.0 ms ± 10 %, retriggerable (as v6.1) | [design limit] |
| **LOWPK** | no half-cycle peak > 17.0 VAC ± 3 % for > 12.5 ms ± 10 % (as v6.1) | [design limit] |
| **PF** | V_bus < 15 V ± 3 %, own divider. It catches a stuck ACS: C_bulk falls to 15 V in ≈ 55 ms. | [design limit] |
| **AC_FAIL** | DEAD ∨ LOWPK ∨ PF. Readable status, plus an IRQ to the MCU. | [design limit] |
| **GAP** | latch, set by AC_FAIL, **set at power-on**. Cleared by a CLR_GAP rising edge only while AC_FAIL = 0. **Blocks EN_Y.** | [design limit] |
| **HOLD_TRIP** | RC integrator charged while AC_FAIL = 1 and discharged slowly otherwise, so repeated dips accumulate. Trips at **1.30–1.60 s** of AC_FAIL → **clears ARM** (§5.6). Independent of the MCU. | [design limit] |
| **T_C_LOST** (firmware) | AC_FAIL for 1.0 s → ordered all-off ≤ 0.1 s → last gasp (§3.3) | [design limit] |

**Behaviour on a loss:**

1. **Y at once.** EN_Y = … ∧ ¬AC_FAIL ∧ ¬GAP. Q_Y opens ≤ 10 µs after
   AC_FAIL [datasheet: S16 tHL_VDRV 3 µs max, plus gate turn-off]. The
   inductive current then decays through the TVS in ≤ 3 ms [estimate]. GAP
   holds Y off until firmware has served compressor min-off from the event and
   cleared GAP. A dip that drops the contactor can therefore never re-pick it
   immediately.
2. **W1 and G ride through** short gaps. Their switches stay on while V_SYS
   is on the cell. A real loss ends them at T_C_LOST (firmware) or at
   HOLD_TRIP (hardware).
3. **Worst-case chain** for a C-only loss with R live and the MCU hung:
   13.75 ms (LOWPK) + 1.60 s (HOLD_TRIP) + 10 µs (switch) + 3 ms (current
   decay) ≈ **1.62 s ≤ 2.0 s** [calculated].
   - Removing V_DRV (ARM = 0) is a second cut inside the same chain: the
     drivers switch off ≤ 100 µs after losing VDDP [datasheet: S16
     tHL_VDRV_PD].
   - If R is lost, the loads lose power directly.
4. **Brown-out is a separate path.** V_SYS < 3.10 V (the cell exhausted, or a
   logic-rail fault) → the supervisor clears ARM. Source-loss timing (ACS/PF
   → HOLD_TRIP) and brown-out timing are separate circuits and separate
   status bits.

**On AC return:**

- **Before HOLD_TRIP:** W1/G are still on. Y stays off until firmware clears
  GAP, which it does only after min-off has elapsed from the AC_FAIL event.
- **After HOLD_TRIP (ARM = 0):** firmware re-arms only after AC_FAIL has been
  clear for ≥ 1 s and V_AC ≥ 19.2 VAC.
  - Q_M closes first, then W1/G per the current demand, then Y after
    min-off.
  - Requests are re-evaluated from scratch; nothing is resumed from before
    the loss.
- **After a reboot:** POR gives ARM = 0 and GAP = 1, so the same sequence runs
  and every min-off timer starts at boot.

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
  - Losing VDDP turns the output off within 100 µs.
- −40 to 125 °C, SOIC-8.
- **Higher-rated alternatives are not needed.** The TPSI3052 has a 15 V gate,
  and 24 VAC class-2 circuits do not need reinforced isolation.

### 5.2 Switch definition (Q_M, Q_W, Q_Y, Q_G)

| Item | Q_W, Q_Y, Q_G | Q_M (master, carries the sum) | Tag |
|---|---|---|---|
| MOSFETs | 2 × **CSD19538Q3A**, 100 V, 49/59 mΩ at 10 V, Coss 69/90 pF at 50 V, IDSS ≤ 1 µA, SON 3.3 × 3.3 | 2 × **CSD19537Q3**, 100 V, 12.1/14.5 mΩ, Coss 251/326 pF | [datasheet: S24, S25] |
| Driver | TPSI3050, three-wire, R_PXFR 7.32 kΩ, C_DIV ≈ 20 × gate capacitance (Gate 2) | same | [datasheet: S16] |
| Gate pull-down | 100 kΩ gate–source on each pair | same | [design limit] |
| Load | 24 VAC (16.5–30 VAC), up to **1.0 A rms** continuous, inrush up to 4 A rms for ≤ 100 ms | up to 2.0 A rms (Y + G, or W + G) | [design limit; inrush assumption] |
| On-resistance, pair, hot | ≤ 0.15 Ω [estimate: 2 × 59 mΩ × 1.25] | ≤ 0.036 Ω | [calculated] |
| Dissipation at full load | ≤ 0.15 W at 1 A (+4 °C per FET at R_θJA 55 °C/W [datasheet]); inrush 4 A for 100 ms = 0.24 J | ≤ 0.15 W at 2 A | [calculated] |
| Clamp | bidirectional TVS **across the switch**, stand-off ≥ 45 V, clamp at load current ≤ 80 V (< 100 V BV_DSS), capacitance ≤ 100 pF effective; **SMAJ48CA class** | **SMBJ48CA class** (higher energy) | [candidate; datasheet not reviewed; Gate 2] |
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
  line on W1/Y1, is ended ≤ 1 s after detection (§6). A shorted Q_G could be
  bounded the same way, but by the v7.1 ruling it is alarm only: the fan keeps
  running so heat and cool stay available (FM3).
- **What it does not bound.** A shorted Q_M is caught by the daily test, not
  ended. Q_M plus an output both shorted is a double fault (§6).

**Heat at the sensor.** The worst call (cool + fan at 1 A + 0.5 A) dissipates
≈ 0.27 W in the switches [calculated]. The drivers add 0.05 W continuously.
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

| Event | Action | Time to switch off | Tag |
|---|---|---|---|
| REQ_x falls | EN_x falls | ≤ 10 µs, then load-current decay ≤ 3 ms | [datasheet: S16; estimate] |
| ARM clears (WDO, supervisor, HOLD_TRIP) | every EN falls **and** V_DRV turns off | ≤ 10 µs (EN); ≤ 100 µs (VDDP loss) | [datasheet: S16] |
| AC_FAIL | EN_Y falls | ≤ 10 µs | [calculated] |
| Power-up | ARM = 0, V_DRV off, VDRV clamped low | outputs never energise | [datasheet: S16 keep-off] |
| REQ_x rises (ARM = 1) | EN_x rises | ≤ 10 µs on | [datasheet: S16] |

### 5.6 Watchdog and ARM

- **Watchdog: TPS3430.** The contract is unchanged from v6.1 [datasheet:
  S19]:
  - CWD open, SET0 = SET1 = 1. Window tWDL 680–920 ms, tWDU 1360–1840 ms.
  - A falling WDI edge is the kick: a 10–100 µs pulse every 1000 ms, never
    < 950 ms apart and never > 1300 ms.
  - The source is the control task's GPIO write only.
- **WDO resets the MCU** (open-drain to CHIP_PU) **and clears ARM** (UX v10
  choice: reset, not backlight blanking alone). Blanking follows from the
  reset in hardware:
  - **BL_PWM** has a pull-down at the backlight driver: dark while the MCU is
    in reset and until firmware drives it.
  - **PANEL_RST** has a pull-down: the panel is held in reset, so its frame
    memory cannot show a stale screen.
  - After boot, firmware enables the backlight only once it has drawn a frame
    from current state. A hung MCU therefore cannot leave "Calling for heat"
    on the panel.
  - The hardware watchdog sees only the control task. A hung UI task with a
    healthy control task is firmware's to catch (ESP-IDF task watchdog), and
    it should reset the MCU the same way.
- **ARM latch** (74LVC1G74 class [candidate]), POR = 0:
  - **Set** by an ARM_SET rising edge, only while WDO = 1, the V_SYS
    supervisor is OK, HOLD_TRIP = 0 and AC_FAIL = 0.
  - **Cleared**, dominant, by WDO = 0, supervisor low, or HOLD_TRIP.
  - A latch rather than a gate: a hung MCU that keeps tripping the watchdog
    cannot flicker the outputs on between WDO pulses.
- **V_DRV:** a load switch from V_SYS with EN = ARM, feeding every TPSI3050
  VDDP. This gives a second, independent cut: ARM = 0 removes the drivers'
  power as well as their EN. V_DRV_PG is a status bit.
- **Boot self-test (kept from v6.1 W5):**
  - firmware sets a retained flag and withholds kicks;
  - WDO must reset the MCU within tWDU;
  - on reboot, reset reason plus flag = pass; otherwise `F_WDT_SELFTEST`;
  - ARM is refused until the test passes.
- **Watchdog-reset latch WDT_RST (HD-3, v7.1).** It tells firmware, and HA
  after the fact, that the last reset came from the hardware watchdog.
  - **Part:** a second 74LVC1G74-class flip-flop [candidate], powered from
    V_SYS, so it survives the MCU reset (V_SYS stays up through a WDO reset).
  - **Set:** asynchronously by WDO = 0 (preset, dominant while WDO is low).
  - **Clear:** a rising edge on a new GPIO **CLR_WDR** clocks in D = 0. The
    pin has a 10 kΩ pull-down, so a floating pin cannot clear it.
  - **Power-on:** an RC on the flip-flop's CLR input resets it at POR, so a
    cold start reads 0. If WDO asserts during the TPS3430 start-up, a cold
    start would read 1. Gate 2 confirms the TPS3430 start-up WDO state
    [datasheet check: S19]; firmware also cross-checks the ESP32 reset
    reason.
  - **Read:** bit 0 of a second 74HC165 cascaded on the same STAT_LD/SPI
    (its QH into the first one's SER). No extra read pin.
  - **Firmware:** read the status at boot, record the cause, then pulse
    CLR_WDR. The boot self-test sets it on purpose: firmware clears it after
    the test passes.
  - **No safety role.** WDT_RST feeds nothing in the lockout or ARM logic.
    CLR_WDR has no path to ARM, the REQ inputs or the drivers. A stuck
    latch only misreports the reset cause.

### 5.7 Terminal sense (TS_W1, TS_Y1, TS_G, TS_RHSW)

**Placement (UX v10 requirement).** Each sense attaches **on the terminal
side**: at W1, Y1 and G after their switch, plus Rh_sw after Q_M. So it reads
the terminals with Q_M open, and firmware can tell outside power from a
stuck switch.

- **R_pd = 4.7 MΩ from each terminal (and Rh_sw) to the C terminal.**
  - It defines the idle level of an open terminal and diverts leakage away
    from the load.
  - 0.2 mW when energised [calculated].
- **TS string ≥ 20 MΩ** to a peak detector referred to logic ground,
  **polarity-gated**:
  - a small switch clamps the tap while POL = 0 (R below C);
  - so the peak is taken only on the half-cycle in which logic ground sits
    at C − V_f;
  - the reading is V(terminal) − V(C) within ≈ 0.7 V (≈ 2 % of the peak).
  - The decay time constant is ≈ 50 ms.
- **Read** by the external SPI ADC at ≥ 10 Hz. Firmware uses the ratio
  r = TS_x / V_RC peak (the same method on ACS), so the transformer voltage
  cancels.

**Classification** (firmware, at about 1 s: ≥ 5 consecutive samples; ≥ 300 ms
settle after any command). Thresholds are [design limit]; Gate 2 sets the
open-terminal band from the fitted capacitances, and bench T1 confirms them.

| r | Q_M closed, Q_x off | Q_x on | Q_M open |
|---|---|---|---|
| **< 10 %** | loaded idle terminal (coil, valve, electronic input ≤ 220 kΩ) | **switch failed open / driver dead** → `F_NO_OUTPUT_x` | normal |
| **20–75 %** | **open terminal** (no wire, or wire open): capacitive pull-up through the off switch against R_pd. Expected for G at Sun Peaks. → `F_OPEN_x` if the terminal is configured | — | — |
| **> 85 %** | energised without request → **discrimination test** (below) | normal | **outside power** on that terminal |

- **The idle open-terminal check needs Rh_sw live (Q_M closed).** That is the
  normal state.
- **An open wire during a call is not detectable by voltage** (no current
  sense). It is left to commissioning and the firmware no-response check.

**Discrimination test.** Firmware runs it when TS_x > 85 % with REQ_x = 0:

1. Drop the opposing call first:
   - x = W1: drop REQ_Y1;
   - x = Y1: drop REQ_W1 (v7.1 ruling: W1 is blocked while TS_Y1 is live);
   - x = G: **defer the test to a moment with no W1/Y1 call** (FM3 is alarm
     only, so there is no reason to interrupt a heat or cool call). The alarm
     is raised at once as `F_G_UNREQUESTED`, refined to the class below when
     the test runs.
2. Open the master (REQ_M = 0) and wait 300 ms.
3. Re-read TS_x:
   - **still > 85 %:** the terminal is powered from outside. **Re-close Q_M
     in every case** (v7.1).
     - For W1: `LOW_LIMIT_CALLING` (expected when the mechanical low-limit
       closes, §7). Hold Y off while it lasts, alert.
     - For Y1: `F_EXT_ENERGISED_Y1` (a miswire or a foreign source). Alert
       the installer. **Firmware blocks W1 while TS_Y1 > 85 %** (and for 300 ms
       after it falls), so heat and the outside Y1 never overlap through this
       thermostat. G stays available.
     - For G: `F_EXT_ENERGISED_G`. Alert only; heat and cool stay available.
   - **now ≤ 85 %** (normally < 10 %; 20–75 % if that terminal is also
     unloaded): our switch path is on.
     - W1 or Y1: `F_STUCK_ON_x`. Q_M stays latched open and the installer is
       alerted.
     - G: `F_STUCK_ON_G`. **Alarm only: re-close Q_M** (v7.1). The fan runs
       until repaired; heat and cool stay available.

**Master checks:**

- **`F_MASTER_OPEN`:** TS_RHSW < 10 % with EN_M = 1.
- **Daily test, at a no-call moment:** REQ_M = 0 for 1 s. TS_RHSW must fall
  below 75 %; an open Rh_sw floats capacitively at roughly 30–60 %
  [estimate]. Otherwise `F_MASTER_SHORT`.

**Wiring check (commissioning):** each configured terminal must read loaded
(< 10 %) at idle, and each unconfigured one open (20–75 %).

- Example: a G wire landed at Sun Peaks, where the fan is configured absent,
  is flagged.

## 6. Failure-mode table

Single faults. "Detected" is firmware at ≤ 1 s unless marked hardware. Faults
latch until installer ACK unless noted.

| # | Fault | Effect | Detection | Action | Residual |
|---|---|---|---|---|---|
| FM1 | **Q_W shorted** (or EN_W / driver stuck on) | W1 energised without request | TS_W1 > 85 %, REQ_W1 = 0; discrimination: drops with Q_M open | `F_STUCK_ON_W1`; **Q_M latched open**; all outputs off; alert | heat runs ≤ ≈ 1 s plus the remainder of a call; **if Y was on, W1 + Y1 overlap ≤ ≈ 1 s**; then no HVAC until repaired; the low-limit covers frost (§7) |
| FM2 | **Q_Y shorted** | Y1 energised | as FM1 | `F_STUCK_ON_Y1`; Q_M open | as FM1; compressor min-off broken once; the condenser's own anti-short-cycle remains |
| FM3 | **Q_G shorted** | fan runs | TS_G > 85 %, REQ_G = 0; discrimination deferred to a no-call moment | `F_STUCK_ON_G`; **alarm only, Q_M stays closed** (v7.1 ruling) | fan runs continuously until repaired; heat and cool unaffected |
| FM4 | **Q_M shorted** | master cannot open | daily test, TS_RHSW > 75 % with REQ_M = 0 | `F_MASTER_SHORT`; outputs still work; alert | latent until the daily test; then a second fault (FM1–3) is unbounded |
| FM5 | MCU pin REQ_x **stuck high** | that output on without request | TS_x without REQ_x | open Q_M (as FM1) | as FM1 |
| FM6 | REQ_W1 and REQ_Y1 **pins shorted together** | inputs always equal | hardware: both off; LOCKOUT_BOTH when driven | `F_LOCKOUT_BOTH`; heat and cool unavailable | none (fail-off) |
| FM7 | **Both drives asserted** (firmware bug, single gate fault) | — | hardware: **both held off**; LOCKOUT_BOTH | `F_LOCKOUT_BOTH` | none |
| FM8 | REQ_x pin **floating** (MCU reset, open trace) | — | pull-down → 0 | output off | none |
| FM9 | Lockout gate output stuck high (e.g. EN_Y) | as a shorted switch | as FM1 | open Q_M | as FM1 |
| FM10 | **Q_x open** / driver dead / VDDP lost | call has no effect | TS_x < 10 % with EN_x (V_DRV_PG for VDDP) | `F_NO_OUTPUT_x`; alert | loss of that function; frost: low-limit |
| FM11 | **MCU hang** | requests frozen | hardware: TPS3430 → WDO | MCU reset, ARM cleared, all off; backlight dark until redraw | none |
| FM12 | Watchdog failed (no WDO) | hang not caught | boot self-test | `F_WDT_SELFTEST`; ARM refused | latent between boots |
| FM13 | ARM latch stuck set | WDO cannot cut | boot: firmware triggers WDO, ARM must read 0 | refuse operation | latent between boots |
| FM14 | V_SYS brown-out | logic unreliable | hardware supervisor | ARM cleared, all off | none |
| FM15 | ACS stuck "AC present" | DEAD/LOWPK miss a loss | PF catches it (≈ 55 ms); firmware cross-check V_AC vs AC_FAIL | `F_AC_SENSE` | Y drop delayed ≤ 55 ms |
| FM16 | ACS or PF stuck "fail" | Y blocked; HOLD_TRIP clears ARM | AC_FAIL with V_AC normal | `F_AC_SENSE`; no calls | fail-off |
| FM17 | Hold timer open (never trips) | hardware cut-off lost | **not detected in service** (bench P4) | firmware T_C_LOST still ends calls at 1.1 s | with a hung MCU during a C loss: calls run until the cell empties (double fault) |
| FM18 | Hold timer shorted (trips at once) | ARM lost on every dip | ARM lost with short AC_FAIL | `F_HOLD_TIMER` | fail-off |
| FM19 | **TVS shorted** across Q_x | as a shorted switch | as FM1 (discrimination finds Q_x path) | open Q_M | as FM1 |
| FM20 | TVS open | turn-off spike may avalanche the FET | not in service | — | FET may fail short → FM1 |
| FM21 | TS sense stuck high / low | false stuck-on / masks faults | TS inconsistent with the discrimination test, or TS_x high with Q_M open while TS_RHSW low | `F_SENSE_HW`; open Q_M if in doubt | detection of FM1–3 lost for that terminal (latent) |
| FM22 | Open load / wire | idle: r 20–75 %; during a call: none | idle check; commissioning | `F_OPEN_x` | open wire during a call undetected |
| FM23 | **Low-limit closes R–W** while cooling | W1 externally on + Y1 | TS_W1 > 85 %, stays with Q_M open | `LOW_LIMIT_CALLING`; Y dropped ≤ 1 s | overlap ≤ ≈ 1 s (only below ≈ 4 °C at the equipment, where cooling is implausible) |
| FM24 | Supercap failed or empty | no ride-through or last gasp | C_est, M17 charge time | `F_HOLDUP_DEGRADED`; calls unaffected | dips reset the MCU (fail-off, re-sequence) |
| FM25 | Cell overvoltage | — | hardware 2.65 V comparator | Q_CELL latched open (M18) | none |
| FM26 | R and C swapped | no call can energise | commissioning (no response) | installer message | none |
| FM27 | Shorted load / wire with a switch on | transformer short current | F1 / furnace fuse | — | FET survives only within SOA (Gate 2, §2.3) |
| FM28 | **Y1 (or G) powered from outside** (miswire, foreign source) | equipment on that terminal runs; the thermostat cannot stop it | TS_x > 85 %, stays with Q_M open | `F_EXT_ENERGISED_x`; **Q_M re-closed** (v7.1); for Y1, **firmware blocks W1 while TS_Y1 is live** | Y1 runs until the wiring is fixed. The W1 block is firmware only (the hardware lockout sees requests, not terminals), so overlap would need a second fault. W1 + Y1 overlap from the thermostat ≤ ≈ 1 s (detection) |
| FM29 | WDT_RST latch stuck or misread | reset cause misreported | cross-check with the ESP32 reset reason | log `F_WDT_LATCH` | none (no safety role) |

The only single faults that leave equipment on beyond firmware detection are
FM4 (latent until the next fault), FM17 (needs a second failure), and, by
the v7.1 rulings, FM3 (the fan only) and FM28 (outside power the thermostat
cannot switch). **The largest single-fault W1 + Y1 overlap is ≈ 1 s** (FM1,
FM23), detected by firmware. Requirements Safety text proposed in §9.1.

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
- The thermostat sees TS_W1 > 85 % that persists with Q_M open, and reports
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
| **Total** | **29** |

- **Fit:** 29 of 29 free pins with an octal-PSRAM module (no spare), or 29 of
  34 with a quad-PSRAM module [datasheet: S1 §2.3].
- **Recommendation:** a quad-PSRAM module. The panel holds the frame, so 2 MB
  quad PSRAM is enough [estimate].
- **External ADC:** ≥ 10 channels. Uses: V_AC, V_bus, V_SUP, cell NTC, TS_W1,
  TS_Y1, TS_G, TS_RHSW, plus 2 spares for v2.
- **ESP32-P4 + C6** remains the alternative (lead ruling).

**Heat at the sensor [estimate]:**

- **Baseline:** ≈ 0.5–1.0 W, plus 0.05 W of drivers continuously.
- **Backlight:** 0.02–0.33 W.
- **Switches:** ≤ 0.27 W during cool + fan, and ≤ 0.17 W during heat + fan.
- That is less than a third of v6.1's 0.94 W of coil heat.
- Compensation is still keyed on call state and brightness. TH2 and TH3
  measure it.

## 9.1 Changes other documents need (not edited here)

**Firmware (`control-spec.md`), exact names:**

- **Outputs (GPIO):** `WDI`, `ARM_SET`, `REQ_M`, `REQ_W1`, `REQ_Y1`, `REQ_G`,
  `CLR_GAP`, `RUN_HOLD`, `CLR_WDR` (v7.1), `CHG_INH`, `BL_PWM`, `PANEL_RST`,
  `TOUCH_RST`.
- **Inputs:**
  - `AC_FAIL` (IRQ and status).
  - Status byte: `ARM`, `AC_FAIL`, `GAP`, `HOLD_TRIP`, `PF`, `LOCKOUT_BOTH`,
    `CELL_OV`, `V_DRV_PG`; second byte bit 0 `WDT_RST` (v7.1).
  - ADC: `V_AC`, `V_BUS`, `V_SUP`, `CELL_NTC`, `TS_W1`, `TS_Y1`, `TS_G`,
    `TS_RHSW`.
- **Rules:**
  - `REQ_M` is held on whenever armed. Drop it only:
    - for FM1/2/5/9/19 on W1 or Y1 (latched);
    - for the discrimination test (300 ms), then re-close for outside power
      and for `F_STUCK_ON_G`;
    - for the daily master test (1 s, no call).
    - FM3 (G stuck on) is alarm only (v7.1).
  - While `TS_Y1` > 85 % without `REQ_Y1` (`F_EXT_ENERGISED_Y1`), block
    `REQ_W1`, and keep it blocked for 300 ms after TS_Y1 falls (v7.1).
  - Run the G discrimination test only when no W1/Y1 call is active;
    meanwhile raise `F_G_UNREQUESTED`.
  - `WDT_RST`: read it at boot, record the reset cause (publish to HA), then
    pulse `CLR_WDR`. Clear it after the boot self-test too.
  - Never assert `REQ_W1` and `REQ_Y1` together.
  - Clear `GAP` only after compressor min-off has elapsed from the AC_FAIL
    event. GAP is set at boot.
  - Re-arm after `HOLD_TRIP` only with AC clear ≥ 1 s and V_AC ≥ 19.2 VAC.
    Order: Q_M, then W1/G, then Y after min-off.
  - T_C_LOST is 1.0 s.
  - The TS classification and discrimination test are as §5.7: ≥ 5 samples,
    300 ms settle, bands < 10 / 20–75 / > 85 %.
  - Enable the backlight only after drawing a frame from current state.
  - Run a task watchdog on the UI task that resets the MCU.
  - The WDT boot self-test as v6.1. Watchdog kick contract unchanged.
  - The last gasp is HA event first, then ntfy, within 5.0 s, backlight off,
    with warm connections.
  - M17 charge limit 30 min; `C_est` threshold **7.0 F**.
- **Fault names:**
  - `F_STUCK_ON_W1`, `F_STUCK_ON_Y1`, `F_STUCK_ON_G`;
  - `F_NO_OUTPUT_W1`, `F_NO_OUTPUT_Y1`, `F_NO_OUTPUT_G`;
  - `F_OPEN_W1`, `F_OPEN_Y1`, `F_OPEN_G`;
  - `F_MASTER_SHORT`, `F_MASTER_OPEN`;
  - `F_EXT_ENERGISED_Y1`, `F_EXT_ENERGISED_G`;
  - `LOW_LIMIT_CALLING` (status/alert, not a fault);
  - `F_LOCKOUT_BOTH`, `F_WDT_SELFTEST`, `F_ARM_STUCK`, `F_AC_SENSE`,
    `F_HOLD_TIMER`, `F_SENSE_HW`, `F_G_UNREQUESTED`, `F_WDT_LATCH`;
  - `F_HOLDUP_DEGRADED`, `F_HOLDUP_CHARGE`, `F_CELL_OV`, `F_CELL_HOT`.
  - The fault table maps to FM1–FM29.
- **Remove:**
  - K_M/K_C/K_G/K_S, every kick and V_KS item, KICK_BUSY/KICK_WAIT;
  - CR_EN, RAIL_OK, RAIL_DROP, RH_DEAD, HC_DEAD, TRANSFER_PENDING;
  - the addressed clears 1–15, TRIP_PFHOLD and CLR_PFH;
  - the whole backstop: BS_*, BACKSTOP_CALL, BACKSTOP_TRIPPED, NTC1/NTC2,
    INJ_ON, PCT_VALID and the dynamic PCT;
  - TS_HI_x, WELD_DET, MASTER_DET, CHG_INH_HW, the governor, per-relay
    counters;
  - M1–M22, the §5.11 bounds, and the G-drop-on-transfer rule.

**UX (`ux-direction.md`):**

- Full brightness is allowed in every call state; there is no backlight cap.
- The last gasp is backlight off by default. A "power lost" frame at
  ≤ 20 % is a UX option (§3.3).
- After a watchdog reset the screen is dark until the boot redraw.
- New messages:
  - `LOW_LIMIT_CALLING` ("Furnace low-limit is heating; cooling held off");
  - `F_STUCK_ON_W1`/`F_STUCK_ON_Y1` ("Output stuck on; all equipment switched
    off");
  - `F_STUCK_ON_G` ("Fan output stuck on; heating and cooling still work";
    alarm only, v7.1);
  - `F_EXT_ENERGISED_Y1` ("Cooling is powered from outside the thermostat;
    heating blocked while it is on");
  - a watchdog-reset notice from `WDT_RST` (HA history; HD-3);
  - `F_OPEN_x` ("W1/Y1/G not connected").
- An unconfigured G reads "open" and is not an error.
- Remove all backstop, relay-click and fan-blip messages.

**Requirements (lead), proposed text:**

- **Functional 7:**
  - "Loss of 24 VAC: Y off at once; all load terminals de-energised
    ≤ 2.0 s after loss at the input (hardware); W1/G ride through gaps up to
    T_C_LOST on the hold-up."
  - "Input ≤ 4.5 VA RMS over 10 s, peaks ≤ 6.7 VA for ≤ 200 ms (predicted
    2.06 VA steady, 4.26 VA worst bound; provisional until P1)."
  - Remove the governor and the relay-coil wording. Supercap 12 F (ruled).
- **Functional 10:** "Solid-state outputs: back-to-back MOSFETs with an
  isolated driver per output, plus a solid-state R-feed master switch. No
  relays." Remove the relay life text.
- **Safety:**
  - "W1/Y1 lockout in hardware logic (both requested → both off) plus a
    firmware interlock."
  - "A shorted output switch is detected by terminal sense within ≈ 1 s, and
    the master opens (W1/Y1; a stuck G is alarm only); worst single-fault
    W1 + Y1 overlap ≈ 1 s."
  - "A terminal powered from outside the thermostat is alarmed. While Y1 is
    powered from outside, the thermostat does not call W1."
  - "Watchdog resets the MCU and de-energises all outputs."
  - Keep the 8 µA no-call limit. Remove the §5.11 timing bounds.
- **Freeze resilience:** "Firmware frost floor (admin) plus an external
  mechanical low-limit wired R–W at the equipment, fitted and tested at each
  site before the install hold is lifted." Remove the electronic backstop.
- **Install hold:** add "low-limit fitted and tested" and "low-limit on the
  same R".

## 10. Open items

- **Ruled in v7.1:**
  - 12 F;
  - FM3 is alarm only;
  - outside power on Y1 re-closes the master;
  - the WDT_RST latch is added.
- **Open (UX):** the "power lost" frame (§3.3).
- **Gate 2:** the TPS3430 WDO state during start-up (decides what WDT_RST
  reads at a cold start).
- **Gate 2:**
  - MOSFET SOA vs F1 at the prospective transformer current (§2.3);
  - TVS part, capacitance and pulse derating;
  - TPSI3050 C_DIV, R_PXFR and the EN-low VDDP current;
  - lockout logic, ARM latch and WDT_RST latch parts;
  - V_DRV switch;
  - TS clamp switch and peak detector, and the open-terminal band from the
    fitted capacitances;
  - ≥ 10-channel ADC;
  - buck part; C_bulk; F1.
- **Low-limit:** candidate survey with datasheets (§7). Site location and
  wiring are Gate 6.
- **Site facts:**
  - transformer VA (Sun Peaks, 5 units);
  - same-transformer C at MI;
  - the zone-controller input type at Sun Peaks (FX-E envelope).
- **Unverified:**
  - availability of every part (TPSI3050, CSD19538Q3A, CSD19537Q3, TPS61094,
    SCCS30B126SRB, TPS3430);
  - SMAJ/SMBJ48CA data;
  - the S15 ESR column assignment;
  - PF 0.55 and η 0.85 (P1).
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
