# Power architecture: C-powered thermostat, solid-state outputs (v7.6)

**v7.6 (2026-12-10): delta #9 ruling, wording only** (issue #1 comments
7607833742 and 7607839279). **The HA last-gasp event is best effort.**
Guaranteed: outputs off (hardware, §4) and flash completion plus persist,
with ≥ 25 % of the starting usable energy left at the end of persist. The
one HA event attempt on an already-open session stays a **design target**:
it is still sized (+4.5 % at the worst corner), still gated by `V_MAX50` /
`V_STOP`, and never draws on the reserve, but nothing claims it. Radio
contiguous-burst timing against the 50 ms `V_MAX50` sample becomes a Gate 2
characterisation item (bench P8r). No circuit, threshold or formula changes;
`LG_GUARANTEED` keeps its name and definition and now means "persist
guaranteed; HA attempt admitted without E_adm".


**v7.5 (2026-12-10): delta review #8** (issue #1 comment 7607555659 and the
lead's routing comment after it). Items 1, 4 and 6. Minimal patch.

| Item | v7.5 change | Where |
|---|---|---|
| 1 Sampled peak vs pickup peak (accepted residual) | The v7.4 "0.15 V quadrature margin" is **withdrawn**: a valid burst schedule can miss the window edge. **Achieved bound:** an outside feed shifted **\|φ\| ≤ 70°** from v_RC that has picked up an E1–E3 input never reads `OFF` or `TS_SAFE` [calculated]. At 8 bursts per half-cycle this holds for every valid half-cycle; at faster burst rates a new coverage rule (`OFF_COVERAGE`) keeps it. **Residual (accepted):** a feed shifted more than 70° (a quadrature, capacitive feed) may actuate a supported input while reading `OFF`. Detecting outside feeds is best effort; T6 measures it. OPEN is never "verified off". | §5.7, §9.1 |
| 4 GAP through the boot proof | **The proof no longer clears GAP.** GAP is now also **set by WDO**, so every reset leaves the hardware Y hold set until firmware clears it after Y min-off. The proof's "no AC_FAIL" witness moves to a new latch **`ACF_SEEN`** (second half of a 74LVC2G74 with WDT_RST, byte 1 bit 1, cleared by the same `CLR_WDR` edge; no new pin). **One authoritative witness:** the values read before the flag write are the witness, the NVS write is the commit, and the post-write WDT_RST re-read is removed. **PRE/CLR order:** WDT_RST's CLR̄ comes from the V_SYS supervisor's delayed output (≥ 300 ms after V_SYS ≥ 3.10 V), which by construction releases after the TPS3430's WDO on any ramp. | §4, §5.6, FM29, §9.1 |
| 6 HA attempt vs TX burst (blocker) | **The stop now looks at the highest 10 ms mean in the last 50 ms**, so a TX burst cannot cut the attempt, and V_STOP adds a lookback drain term. The guaranteed HA attempt then completes at the worst corner with **+4.5 %** energy margin on 15 F, and the true reserve stays ≥ 25 %. `F_HOLDUP_DEGRADED` moves to C_est < 10.0 F. **No valid V0 history:** nothing is guaranteed; V0_hi = 2.55 V (the charger's maximum) and every step after flash completion runs by admission. `LG_GUARANTEED` now includes `RING_VALID`. The guarantee is the energy for **one attempt on the already-open HA session**, not delivery. **17.5 VAC** is the supply-operation guarantee; call availability follows firmware rules. The ACS-stuck backup bound is **2.603 s, ending at load de-energised**. | §3.2–§3.4, §4, §4.2, §9.1 |


**v7.4.1 (2026-12-10, firmware Q-W8):** can OPEN be treated as safe? Not as
`TS_SAFE`. An E1–E3 load **without** an outside feed never reads OPEN. One
**with** an outside partial feed can read OPEN while it is picked up. The
answer and a proposed split of the rule are in §9.1, "Q-W8".

**v7.4 (2026-12-10): delta review #7** (issue #1 comment 7607116191). This
round covers items 1, 4 (hardware side) and 6, with the lead's item 6 ruling.

| Item | v7.4 change | Where |
|---|---|---|
| 1 OFF is not a pickup-safe predicate (blocker) | **`OFF` now needs an absolute bound as well as the ratio:** the measured per-polarity peak \|v_T − v_C\| must be ≤ **V_OFF_MAX = 1.5 V**, as well as e_max ≤ 0.10. The absolute error bound is **δ ≤ 0.9 V** at 33 VAC. **The supported electronic-input envelope narrows to E1–E3**: ≤ 47 kΩ **and** pickup ≥ 3.6 V peak on either polarity. A picked-up envelope input is at ≥ 3.6 V, so it reads ≥ 2.7 V and can never be `OFF`. The margin is **1.2 V** for in-phase feeds and 0.15 V for a pure quadrature feed. **`TS_SAFE_x`** is the one pickup-safe predicate for opposing calls, closes and re-closes. Each polarity needs its own ≥ 5 of 6 valid half-cycles. Settling, headroom and bad-reference handling are bounded. E4 moves outside the envelope. | §2.3, §5.7, §9.1 |
| 4 Fresh WDO attribution | A WDO counts only if **WDT_RST was witnessed 0 after the flag was armed and 1 after the reset**. GAP must also have stayed clear (no AC_FAIL), and the flag is consumed once. The POR clear is the asynchronous CLR̄ pin; the firmware clear is a clocked CLR_WDR edge. Both are named, and only the clocked edge counts as a witnessed clear. **`F_WDT_LATCH` now refuses arming.** Early resets, power interruption and stale latches each have a defined outcome, and none counts as a pass. | §5.6, §6, §9.1 |
| 6 Last gasp and low line (blocker) | **Guarantee = flash completion + persist + one HA event attempt (≤ 0.8 s), with ≥ 25 % of the actual starting usable energy left.** It holds at the worst corner (cold, end of life, −10 % tolerance, 0.15 Ω ESR, the ready floor 2.27 V, every measurement error adverse) with **9.1 % energy margin on 15 F**. 15 F is kept. ntfy is best effort through an admission check; the 3.5 s figure is withdrawn. **One formula** is given, plus a worked example; V_STOP is computed from the **upper** bound of the starting OCV, sampled 50–60 ms before AC_FAIL. V_SUP accuracy tightens to ± 20 mV (0.1 % divider). Behaviour below ready, with no idle sample, and with flash in flight is defined. **Low line: thresholds move, the guarantee stays at ≥ 17.5 VAC.** LOWPK goes to 16.0 VAC ± 3 % and PF to 13.5 V ± 3 %, so neither can trip at 17.5 VAC. Margins: 1.0 VAC on LOWPK and 1.1 V on PF at the full-airtime, 50 Hz, R_S + 5 Ω corner. The 470 µF fallback is withdrawn: it would break the one-return VA limit. | §2.2, §3.2–§3.4, §4, §4.2, §9.1 |

**v7.3.1 (2026-12-10, lead):**
1. `F_RC_SWAPPED` is renamed **`F_UNEXPECTED_LIVE`** (E10 kind
   `unexpected_live`) everywhere. Several live terminals at the probe do not
   prove an R/C reversal.
2. **Q-W5:** what the pre-close probe reads with a single-FET load-side short
   (§9.1 pre-close probe, "Q-W5"; pointer in FM1h).

**v7.3 (2026-12-10): delta review #6** (issue #1 comment 7606441004). This
round covers items 1, 3, 4, 5 and 6. Item 2 (the master admission table and
R/C inference) belongs to control-spec; the hardware facts it needs are in
§2.3, §5.7 and §9.1. Item 8 belongs to control and UX.

| Item | v7.3 change | Where |
|---|---|---|
| 1 Sense reference (blocker) | The POL channel is replaced by **TS_R and TS_C**. The R and C terminals are sampled through the same divider strings as the outputs, in one ≤ 80 µs burst with each terminal. e is now ratiometric to contemporaneous R and C readings, so it no longer depends on where the bridge holds logic ground. A diode-clamp argument bounds ADC headroom at every instant, charging or not. Also new: burst validity rules, an error bound (± 0.04) and **one deadline per protective path** (A ≤ 0.22 s; A′ ≤ 0.27 s with onset in blanking; B ≤ 2.3 s for ambiguous or invalid evidence), plus `F_SENSE_REF`. | §5.7, §6, §9.1 |
| 3 Restart | The Y min-off origin is **AC return** (AC_FAIL falling edge). Low-line and threshold-edge notch coverage is added, and each site needs acceptance of its Y equipment's notch or restart behaviour. | §4.1, §4.4 |
| 4 Watchdog and cut-off | **MCU-only resets at any kick phase:** firmware never kicks before the boot ARM proof completes, so every kicking session starts from a WDO or POR edge. The proof now shows a real CLR_WDR clear edge, reads the POR latch state on a cold boot, and does not need any terminal to be dead. The SET pins are hard-strapped. The **normal cut-off (≤ 1.63 s)** is stated separately from the **ACS-stuck backup bound (≤ 2.6 s)**. For that single fault, the primary path is a firmware cross-check on TS_R/TS_C (≈ 1.2 s). | §4, §4.2, §5.6 |
| 5 Exposure | A probe and miswire exposure table that includes Q_M Coss and a shorted probe resistor. **E5 (1 MΩ) is outside the compatibility envelope.** Fixture changes are in bench v8.3. | §2.3 |
| 6 Power and hold-up (blocker) | A **permanent 8.2 Ω series resistor** (Q_byp removed) and **C_bulk 330 µF**. VA now comes from a circuit model across the corners, budgeted at **full Wi-Fi airtime**: ≤ 4.26 VA, with no pacing or PF estimate relied on. True window RMS and AC-return windows are stated. Hold-up adds the persist step, defines the reserve as 25 % of the starting energy, budgets full-airtime ride-through, bounds the last-gasp TX and adds a measured V_SUP stop. **15 F recommended**: 12 F gives ≈ 1.4 s at the worst corner. | §2, §3 |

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
bench test named beside it (bench-plan v8.4).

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
| Hardware charge inhibit, charge governor, 4.04 VA | **Not needed.** ≤ 4.26 VA at the worst corner with full Wi-Fi airtime (§2.2, v7.3) |
| 18 F hold-up cell | **15 F** recommended in v7.3 (12 F in v7.1–v7.2) (§3) |
| C_bulk 680 µF, main buck plus BUCK_C | C_bulk 330 µF behind a permanent 8.2 Ω series resistor, one buck (§2, v7.3) |
| M8 overcurrent comparator | Fuse F1 coordinated with MOSFET SOA at Gate 2 (§2.3) |
| Kept | C-only input stage, ACS (DEAD/LOWPK), PF, hold timer, V_SYS supervisor, TPS3430 watchdog contract, TPS61094 hold-up, M18 cell OV, §3.6 restart, transformer-headroom rule, S3 + QSPI baseline, isolated debug, v2 adapter provisions |

Review #4 findings F1–F5 and F9–F11 are superseded by the rescope. F7 and F8
carry over. The next review is a full Gate 1 review.

## 1. Verdict

**Feasible.** A C-powered thermostat with three solid-state outputs, a
required solid-state master switch, a hardware W1/Y1 lockout, a hardware
watchdog, an AC-loss cut-off and two-polarity terminal sense fits the budget:

- **≤ 4.26 VA** at the worst corner: 30 VAC, η 0.80, hold-up charging and
  **Wi-Fi TX at 100 % airtime** (802.11b, 21 dBm). That figure comes from a
  circuit model of the input stage with a permanent 8.2 Ω series resistor.
  - Nominal: ≈ 2.0 VA in a call with the screen on, and 2.35 VA while
    charging.
  - Limits: ≤ 4.5 VA RMS over 10 s and ≤ 6.7 VA peaks.
  - Nothing relies on airtime pacing, a governor or a PF estimate. The margin
    holds down to η ≈ 0.75.
  - A 10 s window that contains an AC return reaches ≤ 4.63 VA. Requirements
    wording for that is proposed in §9.1.

  [calculated; model; **provisional until P1**]
- The call state does not change the input power, because no coil is fed from
  the thermostat. No governor, inhibit or kick arbiter is needed.
- Outputs are default-off on power-up and on any logic, watchdog or supply
  failure. The driver is unpowered and its active clamp holds the gate low.
- Freeze protection is the firmware frost floor plus an external mechanical
  low-limit, which works with the thermostat dead or removed.

Residual risks are listed in §6. The largest is that a shorted W1 or Y1 switch,
including a **single shorted FET** (half-wave), runs its equipment until
terminal sense detects it and the master opens:

- ≤ 0.22 s to Rh_sw dead when the evidence is clear (path A);
- ≤ 0.27 s if the fault starts inside a command's blanking (path A′);
- ≤ 2.3 s when the evidence is ambiguous or the reference is invalid
  (path B, §5.7).

The pre-close probe also stops a known short being re-energised at boot.

## 2. Input stage and budget

### 2.1 Block

```
R ─┬─ PTC1 ─┬─ TVS_in (R–C, ≥ 45 V stand-off) ─ C                       (supply path only)
   │        └─ R_S 8.2 Ω ─ BRIDGE ─ C_bulk 330 µF ≥ 63 V ─ BUCK (≥ 60 V in, 3.50 V, ≥ 1.0 A) ─ TPS61094 ─ V_SYS
   │                        │                                                          └─ Q_CELL ─ C_HU 15 F
   │                        └─ PF: V_bus < 15 V
   ├─ F1 2.5 A T ─ R_f ─┬─ Q_M (master) ─ Rh_sw ─┬─ Q_W ─ W1                (load path only)
   │                    └─ R_probe 9.4 MΩ ───────┤ ├─ Q_Y ─ Y1
   │                                             │ └─ Q_G ─ G
   └─ TS string (TS_R, taken at the R terminal)
C ── bridge, TVS_in, R_pd returns; TS string (TS_C)
R, C ── own diode pair ── ACS: DEAD ∨ LOWPK = AC_FAIL;  V_AC → ADC
W1, Y1, G, Rh_sw ── R_pd 4.7 MΩ to the C terminal
R, C, W1, Y1, G, Rh_sw ── TS string ≥ 20 MΩ → 1 MΩ tap to V_OFS (0.30 V) → buffer → ADC (§5.7)
V_SYS ── V_DRV load switch (EN = ARM, quick output discharge) ── VDDP of all four TPSI3050s
```

- **F1/PTC1 fixed (v7.2, review item 5).** R splits at the terminal. **F1
  protects only the load path** (Q_M and the outputs). **PTC1 protects only
  the supply** (bridge, bulk). Neither carries the other's current.
- **C direct only.** No stealing and no adapter. The ACS and PF detectors stay
  as in v6.1 (§4).
- **Logic ground (v7.3, review item 1)** is the bridge negative, N. **The
  bridge diodes clamp it**; nothing has to hold it there:
  - the lower diodes give N ≤ min(v_R, v_C) + V_f;
  - the upper diodes give N ≥ max(v_R, v_C) − V_f − V_bus.

  Every terminal driven from R or C (through a load, a switch, R_pd or
  R_probe) lies between v_R and v_C. So relative to N it lies in
  **[−V_f, V_bus + V_f]** at every instant, whether or not the bridge is
  charging C_bulk [calculated]. Exactly where N sits inside that range no
  longer matters: v7.3 measures R and C in the same burst as each terminal
  (§5.7). An outside source on another transformer can exceed the range; the
  ADC clamps it and the burst is rejected (§5.7).
- **USB and debug** only through an isolator while 24 VAC is connected
  (unchanged).
- **Series resistor R_S (v7.3; replaces R_inrush 15 Ω ∥ Q_byp):** 8.2 Ω
  ± 5 %, ≥ 2 W continuous, ≥ 0.5 J single pulse, wirewound or MELF
  [candidate class; Gate 2 part]. It is permanent.
  - **Why:** it lengthens the bridge conduction angle. That raises the PF from
    ≈ 0.45 (stiff source, capacitor input) to ≥ 0.56 at every corner. VA is
    then bounded by the circuit model, not by a PF guess (§2.2).
  - **Inrush:** ≤ 42.4 V / 8.3 Ω ≈ **5.1 A peak** at 30 VAC at the worst
    phase. The energy per power-up or AC return is ½ × 396 µF × 42.4² ≈
    **0.36 J** [calculated].
  - **Dissipation:** ≤ 0.45 W at the worst corner and ≈ 0.15 W nominal
    [calculated]. R_S sits away from the temperature sensor; TH2 includes it.
  - **Repeated returns** (the P6 pattern, about 16 per 10 s) add ≈ 0.6 W on
    average while that fault lasts, which the ≥ 2 W rating covers.
  - **Q_byp and its RC are removed.** That is fewer parts and no bypass
    state.
- **C_bulk 330 µF ± 20 % ≥ 63 V (v7.3; was 220 µF).** With R_S in circuit, it
  keeps V_bus above the PF threshold at low line (§2.2). The PF corners are in
  §4.2.

### 2.2 Worst-case budget (every overlapping state)

**Rail loads (V_SYS, 3.3 V):**

| Item | Current | Power | Tag |
|---|---|---|---|
| ESP32-S3 Wi-Fi RX, continuous | 91 mA | 0.300 W | [datasheet: S1 Table 5-7] |
| CPU active plus PSRAM | 60 mA | 0.198 W | [estimate] |
| Panel and backlight, full brightness | 100 mA | 0.330 W | [estimate; panel not chosen] |
| Sensors, touch, ADC (≈ 8 kS/s burst scan, §5.7), watchdog, comparators, TS buffers, V_OFS | 10 mA | 0.033 W | [estimate] |
| TPSI3050 × 4, three-wire mode. S16 gives IVDDP 3.1 mA **typical only** (no maximum) at 3.3 V with R_PXFR 7.32 kΩ. **Budgeted at 2 × typical = 6.2 mA each**, EN high or low; B1 measures it. | 24.8 mA | 0.082 W | [datasheet: S16 typ; × 2 design limit] |
| Lockout and ARM logic, V_DRV switch | 3 mA | 0.010 W | [estimate] |
| **Steady rail, not charging** | **289 mA** | **0.954 W** | [calculated] |
| Hold-up charging, 50 mA + 20 % into ≈ 2.5 V, rail side | — | +0.170 W | [datasheet: S23 ICHG; calculated] |
| **Wi-Fi TX at 100 % airtime**, 802.11b 1 Mbps at 21 dBm (the highest S1 TX row), replacing RX | +249 mA | **+0.822 W** | [datasheet: S1 Table 5-7] |
| (Defence in depth only) TX with the stack caps of §9.1: 802.11g 54 Mbps at 19 dBm row | +203 mA | +0.660 W | [datasheet: S1 Table 5-7] |

**Method (v7.3, review item 6).** VA comes from a time-domain model of the
input stage, not from rail watts divided by an assumed PF:

- sinusoidal source at 17.5–30 VAC, 50 and 60 Hz;
- source resistance 0.5 Ω at the VA corner, or R_S + 5 Ω (PTC1, wiring,
  transformer) at the low-line corner;
- bridge diodes 0.8 V; R_S 8.2 Ω ± 5 %; C_bulk 330 µF ± 20 %;
- a constant-power load of P_rail / η, with η = 0.80 (buck and TPS61094 in
  series, worst case) and 0.85 nominal;
- VA = V_rms × I_rms over whole cycles.

[calculated: Python model in the task record. Transformer leakage inductance
is ignored; it would only raise the PF. Provisional until P1.]

**No airtime pacing is relied on.**

- The worst rail state is TX at 100 % airtime at the highest S1 row, plus
  hold-up charging. Retries, management frames and reassociation cannot
  exceed 100 % airtime, so they are inside this bound.
- In the model, VA rises monotonically with rail power. So for any mix of
  states within a window, the **true sliding RMS** is √(Σ f_i × VA_i²)
  ≤ max VA_i. The full-airtime row bounds every 10 s window that contains no
  AC return. This replaces the v7.2 average-watts method that the review
  showed could understate a TX/RX mix (4.60 vs 4.44 VA) [calculated].
- The TX admission rule (≤ 50 % airtime per 10 s) is **removed**. The stack
  caps in §9.1 stay as defence in depth only.

| State (all overlaps) | Rail | Nominal (24 VAC, 60 Hz, η 0.85) | Worst corner (any of 24/30 VAC, 50/60 Hz, C ± 20 %, η 0.80, 0.5 Ω source) | V_bus min at 17.5 VAC (R_S + 5 Ω source, C −20 %) | Tag |
|---|---|---|---|---|---|
| Idle, screen dark, Wi-Fi associated (light sleep) | ≈ 0.25 W | ≈ 0.6 VA | — | — | [estimate] |
| Any call, full backlight, RX continuous | 0.954 W | 2.04 VA (PF 0.61) | 2.29 VA | 18.7 V | [calculated] |
| The same while charging (≤ 20.3 min after power-up or an outage) | 1.124 W | 2.35 VA | 2.64 VA | 18.1 V | [calculated] |
| The same, TX 30 % airtime (P1(b): OTA, reconnect storm) | 1.371 W | 2.81 VA | 3.13 VA | 17.2 V | [calculated] |
| **Charging + TX 100 % airtime, 11b 21 dBm (the bound)** | 1.946 W | 3.85 VA (PF 0.69) | **4.26 VA** (PF ≥ 0.63) | **15.0 V** | [calculated] |
| **Peak, sliding 200 ms** | the same state | — | **4.26 VA** (constant at worst; no separate burst mechanism) | — | [calculated] |
| **10 s window containing one AC return** (bulk charging from empty + the bound) | — | 4.27 VA at 24 VAC | **4.63 VA** at 30 VAC | — | [calculated; see below] |
| Repeated returns (supply fault: 0.3 s gaps every 0.6 s, the P6 pattern) | — | 4.83 VA | 7.1 VA | — | [calculated; see below] |

- **η sensitivity:** the bound is 4.26 VA at η 0.80, 4.51 VA at η 0.75 and
  4.79 VA at η 0.70 [calculated]. P1 measures η. If η < 0.77, escalate to
  the lead; the remedy is R_S 10 Ω with C_bulk 470 µF (Gate 2).
- **Low-line corner (v7.4, review item 6).** The guarantee stays at
  **≥ 17.5 VAC**; the thresholds move so it can be met. At 17.5 VAC, with
  R_S + 5 Ω outside source resistance, C −20 %, charging and full 11b
  airtime, V_bus min is **15.0 V at 50 Hz** (15.3 V at 60 Hz) [calculated].
  - **PF moves to 13.5 V ± 3 %** (13.10–13.91 V): **1.1 V margin**.
  - **LOWPK moves to 16.0 VAC ± 3 %** (15.52–16.48 VAC): **1.0 VAC margin**
    to 17.5 VAC (§4).
  - DEAD is unchanged: its natural window at 17.5 VAC is 1.4 ms, well under
    the 2.7 ms timer minimum.
  - **P1(g) gates on this:** no AC_FAIL, LOWPK or PF event, and
    V_bus ≥ 14.4 V (PF max + 0.5 V).
  - **The C_bulk 470 µF fallback is withdrawn.** It would add ≈ 0.14 VA to a
    return window, giving 4.77 VA against the 4.7 VA one-return limit.
    The threshold change needs no extra parts.
- **AC-return windows (review item 6, "repeated inrush").** Each return
  recharges C_bulk from the buck's UVLO through R_S. That adds ∫i² dt ≈
  0.36 J / 8.3 Ω ≈ 0.044 A²s per event [calculated], all counted in the
  sliding 10 s RMS.
  - **One return:** ≤ 4.63 VA at 30 VAC (C_bulk 330 µF; v7.4 withdraws the
    470 µF option for this reason). That is 0.13 VA over the 4.5 VA
    limit, and only if full airtime coincides with charging for the whole
    window. With the stack TX cap it is 4.34 VA. Holding off charging for
    10 s would also bring it under 4.5 VA, but the TPS61094 cannot stop
    charging without disconnecting the cell (S23 Table 7-4), which would
    lose ride-through. So that option is rejected.
  - **Repeated returns** come only from an intermittent supply. That is a
    fault, and HOLD_TRIP ends the calls in it. Over 10 s the transformer's
    copper sees ≤ 7.1 VA-equivalent RMS from one thermostat. The real power
    stays below 2.5 W, because the source delivers nothing during the gaps.
  - **Proposed requirement** (§9.1, lead's decision): ≤ 4.5 VA in windows
    with no AC return; ≤ 4.7 VA in a window with one return; repeated returns
    (supply fault) recorded, not limited.
- **Power-up:** the inrush of ≤ 5.1 A peak lasts ≈ 15 ms. It is excluded from
  the 200 ms peak limit and counted in the 10 s RMS (unchanged rule).
- **Load-path losses are not in this budget.** The switch on-resistance sits
  in the R → load → C path: ≤ 0.27 W in cool + fan (§5.2), and ≤ 0.25 V drop
  at 1 A on the equipment side. It counts toward transformer headroom, not
  toward the 4.5 VA.
- **Main buck ≥ 1.0 A at 3.50 V.** That covers the 0.59 A V_SYS peak plus
  the 300 mA TPS61094 soft-start [calculated].
- **Not needed:** a governor, a charge inhibit, a kick arbiter or a TX
  admission rule.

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
| **R/C swapped** | The bridge accepts either polarity. With Q_M closed, Rh_sw is the equipment's C, so no call can energise a load. Every loaded terminal is fed from the equipment's R through R_pd (4.7 MΩ). | Before Q_M first closes, every loaded terminal reads **FULL** with no request → `F_UNEXPECTED_LIVE` (§5.7). On a W1-only install this is indistinguishable from a calling low-limit (§9.1, v7.2.1). Q_M is not closed. | No call works. Exposure as in the table below: ≤ 6.4 µA per terminal; an E5-class (1 MΩ) input sees ≈ 5 V. The installer message must not tell anyone to swap wires blindly (§9.1). |
| **Call wire on the C terminal** (e.g. W1 on C) | The thermostat's own supply current (≤ 225 mA, limited by PTC1 trip) flows through that equipment input. **It may energise the equipment from power-up**, and no sense can prevent that initial energisation. | V_AC low or abnormal (the load is in series) → `F_SUPPLY_LOW`; the thermostat may not boot at all | Prevented only by the installation procedure (meter check of C). Requirements must state this. |
| **W1/Y1 swapped** | Heat calls cool, and the reverse | commissioning response check (C-tests) | commissioning only |

**Probe, sense and miswire exposure (v7.3, review item 5).** This is the
current into one equipment input, and the voltage across a high-impedance
input, at 30 VAC and 60 Hz [calculated from the tagged capacitances;
**provisional until N2 and T5 with fitted parts**; temperature raises IDSS
and Coss]:

| State | Paths into the terminal | Current | Voltage on E4 (220 kΩ) / E5 (1 MΩ), peak | Class |
|---|---|---|---|---|
| **Normal, Q_M closed, output off** | Q_x Coss + TVS ≈ 350 pF, IDSS, TS string (§5.3); R_probe is shorted by Q_M | **≤ 6.5 µA** | ≈ 1.2 V / **≈ 4.6 V** | normal operation |
| Normal, Q_M open (probe, discrimination), outputs healthy | Q_M Coss in series with Q_x Coss, R_probe in series with Q_x off | < 1 µA | < 0.3 V / < 1.4 V | normal operation |
| **Q_M open with an output switch shorted** (fault, probe) | R_probe 3.2 µA + Q_M Coss (≈ 1 nF at low V_DS [estimate]) 11.3 µA + TVS 1.1 + TS 1.5 | ≈ 17 µA | ≈ 3.4 V / ≈ 8.5 V | single fault |
| The same, one of the two R_probe resistors shorted | + 3.2 µA | ≤ 20 µA | ≈ 3.8 V / ≈ 9 V | double fault |
| **R/C swapped**, Q_M never closed | R_pd 4.7 MΩ from the equipment's R | ≤ 6.4 µA | ≈ 1.4 V / ≈ 5 V | bounded miswire |

- **Voltage at a high-impedance input** is the source-impedance divider. In
  normal idle the source is ≈ 7.6 MΩ (350 pF at 60 Hz) in parallel with
  R_pd's pull-down. 30 VAC × 0.825 MΩ / 7.6 MΩ ≈ 3.3 V rms ≈ 4.6 V peak on
  E5, against its 3.6 V detector threshold.
- **Compatibility envelope (v7.4, review items 1 and 5).** A supported
  equipment input meets **both** of these:
  - **≤ 47 kΩ** (E1–E3);
  - **pickup ≥ 3.6 V peak** on either polarity, from the OEM data or a
    measurement. Impedance alone does not establish compatibility.

  Inside the envelope:
  - no pickup in any normal state (idle ≤ 0.3 V on 47 kΩ at 6.5 µA);
  - a picked-up input can never read `OFF` (§5.7, V_OFF_MAX).

  **E4 (220 kΩ) and E5 (1 MΩ) are outside the envelope.**
  - E4 is close to V_OFF_MAX at normal idle (≈ 1.2 V + δ). It can read
    AMBIGUOUS, which is fail-off but a nuisance.
  - E4 is marginal with a shorted output and Q_M open (≈ 3.4 V).
  - E5 may register at idle.

  Either needs an installer bleed, for example 10 kΩ, 1 W, R_x–C at the
  equipment, which brings it inside the envelope. Requirements must state
  this (§9.1). Gate 2 may restore E4 if the fitted design meets both
  criteria (T1, T5).
- N1, T5(b), T6(c) and C2 gate on **E1–E3**. E4 and E5 are recorded only.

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
             │      SUP ── Q_CELL ── C_HU 15 F (one 2.7 V EDLC, v7.3)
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

### 3.2 Energy calculation (v7.6)

**What is guaranteed (lead ruling on delta #9, v7.6).**

- **Guaranteed** at the worst corner (cell ready, not degraded,
  `RING_VALID`):
  1. outputs off (hardware, §4; independent of the cell);
  2. ride-through;
  3. flash completion;
  4. persist (state, fault and cause).

  At the end of persist, ≥ 25 % of the **actual starting usable energy** is
  left.
- **Best effort, design target:** **one Home Assistant event attempt of up
  to T_HA = 0.8 s on the already-open HA WebSocket session.** It is sized
  below and normally fits, but it is not guaranteed and no pass criterion
  depends on it. It is gated by the `V_MAX50` / `V_STOP` stop, so it never
  draws on the reserve. Delivery, and whether the session is open at all,
  depend on the network and HA. HA also detects the loss by its own
  availability timeout.
- **Best effort:** ntfy, only when the admission check below allows it.
- **Withdrawn:** the v7.3 "t_pub ≥ 3.5 s" figure and the t_pub formula.
- **Reserve definition (one, used everywhere):** usable energy is
  ½ C (V² − V_MIN²) with V_MIN = 1.75 V OCV. The reserve is 25 % of that
  at the starting OCV V0.

E_rail is energy on V_SYS. E_cell = E_rail / 0.85 (η_boost [estimate]).

| Phase | Load (rail) | Time | E_rail | Tag |
|---|---|---|---|---|
| Ride-through, everything running: panel full, drivers at 2 × typ, **TX 100 % airtime** | 0.954 + 0.822 = 1.776 W | 1.2 s (T_C_LOST 1.0 s + all-off 0.1 s + 0.1 s) | **2.131 J** | [calculated] |
| Flash completion: outputs, drivers and backlight off; finish any in-flight write or erase | 0.542 W + TX 100 % 0.822 W | 0.6 s | 0.818 J | [calculated; 0.6 s design limit, firmware] |
| **Persist** (new): write the state record and the fault/NVS commit | 1.364 W | 0.3 s | 0.409 J | [calculated; 0.3 s design limit, firmware] |
| **HA event attempt (best effort, design target):** base (RX, CPU, logic, panel idle, backlight off) for T_HA 0.8 s + 0.2 s margin, plus ≤ 0.15 s of TX airtime (≤ 0.5 kB on the warm WebSocket, 8 attempts at 1 Mbps ≈ 0.03 s, plus ACKs and management) | 0.542 W; TX +0.822 W | 1.0 s | **0.665 J** (0.542 + 0.123) | [calculated + estimate; the V_STOP stop backs it] |
| ntfy POST (best effort, admitted only) | 0.542 W; TX +0.822 W | ≤ 2.5 s, ≤ 0.25 s airtime | 1.56 J | [estimate] |

TX during flash and persist is counted at 100 % even though firmware has
stopped its network tasks by then. That covers frames queued in the stack.

**Worst corner (cell side) [calculated].**

- **C_w = 0.5985 × C_nom**: 0.90 (tolerance) × 0.70 (end of life) × 0.95
  (0 °C) [datasheet: S15; estimate for 0 °C]. For 15 F that is 8.98 F.
- **Starting OCV floor V0 = 2.27 V.** "Ready" stays true until V_SUP reads
  < 2.30 V. With ± 20 mV of reading error (§3.4) and 7.5 mV of charging
  I × ESR, that gives 2.30 − 0.020 − 0.0075 = 2.2725 V. This one floor
  replaces both the v7.3 2.265 V "test floor" and the 2.34 V "at ready"
  figure.
- **ESR** 0.15 Ω (end of life × 2, cold × 1.5); publish current ≈ 0.33 A,
  so the loaded reading sits ≤ 0.05 V under OCV.
- **Guaranteed energy, rail side:** 2.131 (ride) + 0.818 (flash) + 0.409
  (persist) + 0.665 (HA) = **4.023 J**. At η_boost 0.85 that is **4.733 J**
  from the cell.

**Stop threshold, from the upper bound of the starting OCV.**

- V_REQ is the true OCV at which exactly 25 % of the starting usable energy
  remains:

  ```
  V_REQ(V0) = √(V_MIN² + 0.25 × (V0² − V_MIN²))
  ```

  C cancels, so the estimate error in C does not enter the reserve.
- **V0_meas** is the V_SUP reading (10 ms mean) taken 50–60 ms before the
  AC_FAIL edge, from a 100 ms ring buffer. Before the loss the cell is
  charging or floating from V_SYS, never discharging, so the reading is
  ≥ OCV − 0.020 [assumption on TPS61094 behaviour; B-test]. It is ≤ OCV +
  0.020 + 0.0075 (error plus charging I × ESR). That sample is fresh, so
  charging between sample and loss is negligible (≤ 0.3 mV).
- Firmware uses **V0_hi = V0_meas + 0.020**, so V_REQ(V0_hi) ≥ V_REQ(true V0).
- **Starting-OCV guards (v7.5).** Between the sample and the real start of
  discharge the cell can only gain charge: ≤ 82 ms (60 ms sample age plus
  ≤ 22 ms AC_FAIL detection) at ≤ 65 mA [assumption: ICHG 50 mA + 30 %]
  into ≥ 5.3 F, ≤ 1 mV. So **V0_hi = V0_meas + 0.021** (0.020 reading error
  + 0.001 charging). Any discharge before the AC_FAIL edge only lowers the
  true start, which is conservative.
- **Stop rule (v7.5, review #8 item 6).** Every 10 ms, firmware takes the
  **highest of the last five 10 ms means of V_SUP (the last 50 ms)**. It
  releases RUN_HOLD when that maximum is below

  ```
  V_STOP = V_REQ(V0_hi) + 0.020 + ΔV_lb,     ΔV_lb = 0.15 / (C_low × 1.75)   [V]
  ```

  - 0.020 V is the reading error.
  - ΔV_lb covers the OCV the cell can lose after the sample that set the
    maximum: ≤ 60 ms of lookback plus ≤ 30 ms of averaging and shutdown
    latency, at ≤ 1.60 W from the cell (full TX), is ≤ 0.144 J, taken as
    0.15 J at V ≥ 1.75 V. At the guaranteed corner (C_low ≥ 8.2 F) ΔV_lb
    ≤ 10.5 mV.
- **Why a maximum.** A 10 ms mean taken during a TX burst sits up to
  ≈ 0.85 A × 0.15 Ω ≈ 0.13 V below OCV; a mean without TX sits ≈ 0.05 V
  below. The maximum over 50 ms therefore ignores bursts, as long as one
  10 ms mean in every 50 ms has ≤ 10 % TX airtime; a quiet gap of ≥ 20 ms
  in every 50 ms guarantees that at any alignment. The HA attempt's
  ≤ 0.15 s of airtime is spread over ≤ 1.0 s in frames of ≤ 5.5 ms (the
  802.11 maximum PPDU time), so that holds [estimate; P8(d′) tests the
  adverse packing, 30 ms TX / 20 ms quiet at the end of the attempt]. If
  the radio transmits continuously for 50 ms (the full-airtime case, P8(e)),
  the stop may end the attempt early. The reserve is still kept; the log
  records it.
- **Why the reserve holds:** a loaded reading is never above OCV. When the
  stop fires, the previous check (10 ms earlier) still had a mean
  ≥ V_STOP within the 60 ms before it. So the OCV then was
  ≥ V_STOP − 0.020, and it has since fallen by ≤ ΔV_lb. True OCV at release
  ≥ V_REQ(V0_hi) ≥ V_REQ(true V0). **The true reserve is ≥ 25 % with every
  error adverse** [calculated].

**Sizing (15 F, worst corner; v7.5 figures, v7.6 labels) [calculated].**

- **Guaranteed part (persist).** Ride-through, flash and persist need
  3.358 J rail, 3.951 J cell. No stop applies inside them, so the reserve
  needs the energy from the 2.2725 V floor down to V_REQ(2.2725) = 1.894 V:
  ½ × 8.98 × (2.2725² − 1.894²) = **7.08 J available, margin +79 %**. The
  persist guarantee needs C_w ≥ 5.0 F cold.
- **Design target (HA attempt), below.** The rest of this proof sizes the
  HA attempt on top of persist. It is kept so the attempt normally fits; it
  is not a guarantee.

- **Earliest possible stop.** The maximum mean is at least the best TX-light
  mean: OCV − 0.049 V (0.32 A base current × 0.15 Ω) − 0.008 V (≤ 10 %
  airtime × the 0.52 A TX increment × 0.15 Ω) − 0.020 V (reading error). So
  the stop can fire at a true OCV as high as **V_STOP + 0.077 V**.
- V0_meas can read 27.5 mV high, so V0_hi = 2.2725 + 0.0275 + 0.021 =
  2.321 V. Then V_REQ = 1.909 V, ΔV_lb = 0.010 V, **V_STOP = 1.939 V**, and
  the earliest stop is at an OCV of **2.016 V**.
- Energy from 2.2725 V down to 2.016 V at 8.98 F: **4.95 J** available,
  against **4.733 J** needed. **Margin +4.5 %** (v7.4: +9.1 %, which assumed
  the average publish current).
- Worked sequence (true OCV): 2.2725 → ride-through 2.146 → flash 2.096 →
  persist 2.070 → HA attempt **2.027 V**, which is above the earliest stop
  (2.016 V). **Design target (v7.6, not a guarantee): the HA attempt
  completes even with a full-TX burst at its end:** the instantaneous terminal voltage then is ≈ 2.027 − 0.127 − 0.020
  = 1.88 V, but that mean is ignored by the maximum rule. The true reserve
  after the attempt is 50 % (≥ 25 %).
- **C needed for the HA design target:** C_w ≥ 4.733 J / (½ × (2.2725² −
  2.016²)) = **8.6 F cold**, or 9.0 F at room temperature.
- **12 F would meet the persist guarantee but not the HA target** (C_w
  7.18 F, −16 %). **15 F is kept** (no scope change).
- **Gate 2 characterisation (P8r):** the "earliest stop" figure assumes one
  TX-light 10 ms mean in every 50 ms. Real contiguous airtime from the
  ESP32-S3 stack on the HA attempt is measured there.

| Cell (S15) | Size | C_w | Persist (guaranteed) / HA attempt (target) at the worst corner | ntfy at the worst corner | Typical (new cell, 20 °C, 2.5 V) |
|---|---|---|---|---|---|
| 12 F SCCS30B126SRB (v7.1) | Ø10 × 30 mm | 7.18 F | persist yes / HA **no** (−16 %) | no | yes |
| **15 F SCCT30B156SRB (kept)** | **Ø12.5 × 30 mm** | **8.98 F** | **persist yes (+79 %) / HA fits (+4.5 %)** | no (≈ 0.7 s left, not admitted) | **yes**: ≈ 10 J spare after HA |

**Firmware rule (v7.5, unchanged in v7.6; the doc and firmware use exactly this):**

```
Inputs
  V_SUP      10 ms means, one every 10 ms, kept in a 100 ms ring
  RING_VALID the ring holds ≥ 6 consecutive valid means covering 0–60 ms before the AC_FAIL edge
             (false within ≈ 70 ms of ADC start after boot, or on an ADC fault)
  V0_meas    the mean taken 50–60 ms before the AC_FAIL edge (only if RING_VALID)
  V0_hi      = V0_meas + 0.021                if RING_VALID
             = 2.55                            otherwise (charger maximum: VCHG 2.5 V + 2 % [assumption, S23])
  C_low      = C_est / 1.1, × 0.95 if CELL_NTC < 5 °C
Thresholds
  V_REQ    = √(1.75² + 0.25 × (V0_hi² − 1.75²))
  V_STOP   = V_REQ + 0.020 + 0.15 / (C_low × 1.75)
  V_MAX50  = the highest of the last five 10 ms means (50 ms)
  E_adm(V) = 0.85 × 0.5 × C_low × ((V − 0.020)² − (V_STOP + 0.077)²)     rail J; V = V_MAX50
LG_GUARANTEED = ready ∧ ¬F_HOLDUP_DEGRADED ∧ RING_VALID     (persist guaranteed; HA attempt admitted without E_adm, best effort)
Sequence (outputs are already off by hardware, §4)
  1 flash completion       always; runs to the end of the in-flight write or erase (≤ 0.6 s)
  2 persist (≤ 0.3 s)      if LG_GUARANTEED, or E_adm ≥ 0.41 J
  3 HA attempt (≤ 0.8 s)   if the HA session is open and (LG_GUARANTEED, or E_adm ≥ 0.67 J); best effort
  4 ntfy (≤ 2.5 s)         only if E_adm ≥ 1.56 J (never guaranteed)
  5 release RUN_HOLD
Stop  during 3 and 4: release RUN_HOLD at once when V_MAX50 < V_STOP.
      It is not applied inside steps 1–2 (a flash operation is never cut); they are bounded and budgeted.
```

- **Below ready, or with `F_HOLDUP_DEGRADED`:** step 1 always runs, because
  an in-flight flash operation is never abandoned; it can then eat into the
  reserve. Steps 2–4 run only if admitted. Nothing is guaranteed, and the
  log records it.
- **No valid V0 history (v7.5).** A reading taken after the loss is not an
  upper bound on the starting OCV, so it is not used. Without `RING_VALID`
  firmware assumes the cell was at the charger's maximum, **V0_hi = 2.55 V**
  (V_REQ 1.981 V, V_STOP ≈ 2.011 V at C_low 8.2 F). That keeps ≥ 25 % of any
  real starting energy. **Persist is not guaranteed:** persist, the HA
  attempt and ntfy run only if admitted, and the log records `RING_VALID = 0`. The
  typical case is a loss within ≈ 70 ms of boot, which follows a power
  interruption, so persist is usually still admitted from a charged cell.
- **Admission uses C_low**, which already includes the ± 10 % C_est error.
  Only best-effort steps depend on it. The persist guarantee depends on the
  sizing and on `F_HOLDUP_DEGRADED` (below), not on C_est arithmetic.
- **Lit "power lost" frame (UX option):** +0.066 W during steps 1–4. That
  costs 0.15 J at the cell. The persist guarantee is unaffected; the HA
  design-target margin falls to **+1.3 %**, so the lead may prefer to keep
  the backlight off.

**Peak check (15 F):**

- **Ride-through + full TX:** 1.776 / 0.85 = 2.09 W from the cell.
  - ESR: ≤ 0.15 Ω budgeted (end of life × 2, cold × 1.5, on the S15 10 ms
    figure; confirm the 15 F row at Gate 2).
  - I_SUP ≈ 1.0 A gives a terminal voltage of 1.95 V at the start. After
    1.2 s from the ready floor, OCV is √(2.2725² − 2 × 2.507 / 8.98) =
    **2.15 V** [calculated].
- **Flash or persist with full TX at the 1.75 V floor:** 1.60 W, about
  1.0 A, terminal ≥ 1.45 V. That is inside the TPS61094 input range and the
  1.7 A valley limit [datasheet: S23]. Passes [calculated].

**Charge time (15 F).**

- The slowest corner is 19.5 F at 40 mA: **20.3 min** to 2.5 V, or
  ≤ 19.4 min to the 2.39 V ready threshold [calculated: 1.3 × 15 × V /
  0.040]. M17's 30 min limit is kept.
- **`F_HOLDUP_DEGRADED` when C_est < 10.0 F (v7.5; was 9.5 F).** The HA
  design target needs 9.0 F at room temperature (8.6 F cold); the persist
  guarantee alone needs ≈ 5.3 F. The threshold is kept at 10.0 F (v7.6, no
  scope change). C_est / 1.1
  ≥ 9.05 F gives C_est ≥ 9.96 F. C_est is measured at room temperature during the M17
  charge. A cell at the datasheet end-of-life point (true 9.45 F at room
  temperature) reads 8.5–10.4 F, so it may flag at end of life. That is the
  honest boundary: past it, the HA target is no longer sized, and the
  sequence falls back to admission [calculated].
- **Calls never wait for "ready".**

### 3.3 Last-gasp budget for UX and firmware

- **Guaranteed (15 F, ready, not degraded, `RING_VALID`; v7.6):**
  1. outputs off (hardware, independent of the cell);
  2. ride-through;
  3. flash completion;
  4. persist.

  ≥ 25 % of the starting energy stays in reserve at the end of persist.
- **Best effort (v7.6):** **one HA event attempt** of up to 0.8 s on the
  **already-open** WebSocket session. It is sized to fit and gated by
  `V_MAX50` / `V_STOP`, so it never uses the reserve, but it is an attempt
  only. Delivery, and whether the session is open, depend on the network
  and HA. HA's own availability timeout reports the loss anyway.
- **Best effort:** one ntfy HTTPS POST, only if admitted (§3.2). It is
  typically admitted with a healthy cell, and **not** at the worst corner.
  No retries.
- **Withdrawn:** "≥ 3.5 s at the worst corner".
- **The reserve is held by the measured stop** (§3.2), not by trusting
  airtime.
- **Separate from the cut-off.** The ≤ 2.0 s AC-loss cut-off (§4) does not use
  the cell. An empty or failed cell means V_SYS falls, the supervisor clears
  ARM and the outputs open. A full cell can never extend a call past
  HOLD_TRIP.
- **Keep the connections warm.** A cold TLS handshake to ntfy will not fit
  the admission at most corners [estimate].
- **Backlight off** during the last gasp. The "power lost" frame at ≤ 20 % is
  a UX option and stays inside the guarantee (§3.2).
- **No backlight cap anywhere else.** Full brightness fits in every call
  state (§2.2). The ride-through budget includes a full panel for 1.2 s.

### 3.4 Ready threshold and measurement (replaces v6.1 §3.7)

- **ADC (v7.4):** the external SPI ADC (§9) reads V_SUP through a **0.1 %
  divider**, ± 15 mV after calibration, plus ≤ 3 mV of divider error, so
  **± 20 mV total** [estimate; B-test calibrates it]. The 1 % divider is
  replaced, because its ± 24 mV made the reserve proof fail (§3.2).
- **Ready = V_SUP measured ≥ 2.39 V; not ready < 2.30 V** (unchanged).
  - While charging, the reading includes I × ESR: 50 mA × 0.15 Ω = 7.5 mV.
  - **One floor (v7.4):** while `ready` is true, true OCV ≥ 2.30 − 0.020 −
    0.0075 = **2.2725 V**. §3.2 and P8 use this figure, and no other.
- **Firmware's estimate error (v7.4):** V_SUP ± 20 mV and C_est ± 10 %.
  Every V_SUP term in §3.2 carries its own bound. C_est enters only through
  admission and `F_HOLDUP_DEGRADED`.
- **Other thresholds** (unchanged from v6.1 §3.7):
  - `ac = low` below 18.7 VAC measured, released above 19.2 VAC;
  - AC_FAIL cross-check bands 19.0 / 15.0 VAC;
  - PF cross-check 19.0 / 13.0 V (v7.4, for PF 13.5 V ± 3 %);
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
| **LOWPK** | no half-cycle peak > **16.0 VAC** (rms-equivalent) ± 3 % (15.52–16.48) for > 12.5 ms ± 10 % (v7.4; was 17.0) | [design limit] |
| **PF** | V_bus < **13.5 V** ± 3 % (13.10–13.91 V), own divider (v7.4; was 15 V). Backs up a stuck ACS. | [design limit] |
| **AC_FAIL** | DEAD ∨ LOWPK ∨ PF. Readable status, plus an IRQ to the MCU. | [design limit] |
| **GAP** | latch, set by AC_FAIL, **set at power-on, and set by WDO = 0 (v7.5)**. Cleared by a CLR_GAP rising edge only while AC_FAIL = 0 and WDO = 1. **Blocks EN_Y** (the request path, not a shorted Q_Y). Every reset path either runs a WDO (§5.6) or is a POR, so GAP is 1 after every reset until firmware clears it after Y min-off. | [design limit] |
| **HOLD_TRIP** | RC integrator charged while AC_FAIL = 1 and discharged slowly otherwise, so repeated dips accumulate. Trips at **1.30–1.60 s** of AC_FAIL → **clears ARM** (§5.6). Independent of the MCU. | [design limit] |
| **T_C_LOST** (firmware) | AC_FAIL for 1.0 s → ordered all-off ≤ 0.1 s → flash completion and last gasp (§3.3) | [design limit] |

**Behaviour on a loss:**

1. **Y at once.** EN_Y = … ∧ ¬AC_FAIL ∧ ¬GAP.
   - Q_Y's gate starts falling ≤ 3 µs after EN_Y [datasheet: S16 tHL_VDRV];
     the switch is off ≤ 10 µs [estimate] and the inductive current decays
     through the TVS in ≤ 3 ms [estimate].
   - GAP holds Y off until firmware has served compressor min-off from the
     event and cleared GAP. The boot ARM proof never clears GAP (v7.5).
2. **W1 and G ride through** short gaps. Their switches stay on while V_SYS is
   held by the cell. A real loss ends them at T_C_LOST (firmware) or at
   HOLD_TRIP (hardware).
3. **Normal cut-off (the ≤ 2.0 s requirement)**, C-only loss with R live and
   the MCU hung: LOWPK ≤ 13.75 ms + 8.3 ms (the last good peak) + HOLD_TRIP
   ≤ 1.60 s + EN off ≤ 10 µs + decay ≤ 3 ms ≈ **1.63 s ≤ 2.0 s**
   [calculated]. Hardware alone; the ACS working.
3a. **ACS stuck "present" (FM15), stated separately (v7.3, review item 4):**
   - **Primary, firmware:** the TS_R/TS_C half-cycle peak (§5.7) is a second
     measurement of |v_RC| on separate divider strings. Firmware treats
     **no valid half-cycle peak ≥ 16 VAC (rms-equivalent) for 0.1 s** as a
     loss, starts T_C_LOST and raises `F_AC_SENSE`. All-off ≤ 0.1 + 1.0 +
     0.1 ≈ **1.2 s** [design limit].
   - **Hardware backup bound:** PF crosses after ≤ 1.0 s (§4.2), then
     HOLD_TRIP ≤ 1.60 s, EN off ≤ 10 µs and inductive decay ≤ 3 ms, giving
     **≤ 2.603 s from the loss to load de-energised** (load current zero at
     the terminal), not to latch-off [calculated; v7.5]. ARM latches off at
     ≤ 2.600 s. That applies only if firmware also fails, which is a second
     fault.
   - Moving HOLD_TRIP to 1.05–1.30 s would give ≤ 2.3 s. Even that misses
     2.0 s and adds nuisance-trip exposure, so it is **not** recommended. The
     backup bound is stated as a backup, not as the requirement.
4. **Brown-out is a separate path.** V_SYS < 3.10 V (cell exhausted, or a
   logic-rail fault) → the supervisor clears ARM. Source-loss timing (ACS/PF
   → HOLD_TRIP) and brown-out timing are separate circuits and separate status
   bits (HOLD_TRIP; SUP_OK via ARM refusal). They do share the ARM latch and
   its two cut paths (§5.6).

### 4.1 Notches the ACS misses (review items 3, v7.2 and v7.3)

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
  - **v7.3:** it also runs at the low end, 17.5 and 18 VAC, where the coil
    holds with least margin. It runs at the LOWPK threshold edge (15.5, 16.0
    and 16.5 VAC in v7.4, where a notch can coincide with a LOWPK decision). Notch
    starts are placed at the 6.4 V crossing phases, where DEAD's timer starts
    latest. If any release occurs, the sweep is repeated at the 2.2 ms
    fallback.
- **Site acceptance (v7.3) [design limit].** A fixture result does not show
  how the installed contactor or board behaves. Before Y is enabled at a
  site, one of these must be on record:
  - the measured notch behaviour of that site's Y equipment (Gate 6, FX-CM
    on the real contactor, with a qualified person);
  - documented OEM restart protection (anti-short-cycle or a minimum-off
    delay in the condenser or the furnace board).

  An unanswered site question is **not** confirmation. Without either, Y
  stays disabled at that site.
- **Fallback, if P3b fails:** T_DEAD = **2.2 ms ± 10 %** (1.98–2.42 ms). That
  is still above the ≈ 1.58 ms natural window at 15.5 VAC (the v7.4 LOWPK
  minimum), so the margin against false trips at the low-line corner is
  ≈ 0.4 ms [calculated]. The largest
  missed notch becomes 2.42 ms.
- **Context:** a supply notch reaches the compressor contactor directly
  anyway, through the transformer, whatever the thermostat does. The thermostat
  only has to avoid turning a dropout into an immediate re-pick, and GAP does
  that whenever AC_FAIL fires.

### 4.2 PF and LOWPK corners (review item 4)

**PF crossing time** after the input stops (t = ½ C (V0² − V_PF²) / P_in),
for 330 µF behind R_S and V_PF 13.10–13.91 V (v7.4) [calculated]:

| Corner | C_bulk | V0 | P_in | t to PF |
|---|---|---|---|---|
| Fastest | 264 µF (−20 %) | 18.1 V (17.5 VAC, charging, §2.2) | 1.4 W | **≈ 15 ms** |
| Cool call, screen dark | 330 µF | 41.5 V (30 VAC) | 0.74 W | 0.33 s |
| Slowest | 396 µF (+20 %) | 41.5 V | 0.31 W (idle with a call, screen dark) | **≈ 1.0 s** (0.99 s at 13.10 V) |

- PF is only the backup for a stuck ACS (FM15). There, the firmware
  TS_R/TS_C check acts first (§4, 3a). PF alone delays the Y drop by
  ≤ 1.0 s.
- **Low-line check (v7.4):** §2.2 gives V_bus min ≥ 15.0 V at 17.5 VAC at the
  full-airtime corner. That is 1.1 V above the new PF maximum (13.91 V), so
  PF cannot trip at the guaranteed input.

**LOWPK corners (v7.4):**

- The threshold is **15.52–16.48 VAC** rms-equivalent. At the guaranteed
  **≥ 17.5 VAC** LOWPK cannot trip (1.0 VAC margin). Below 16.48 VAC it may
  treat the supply as lost, which is fail-off.
- **Requirement (unchanged):** guaranteed operation ≥ 17.5 VAC. The text
  becomes "16.5–17.5 VAC: operation not guaranteed; below 16.5 VAC may be
  treated as a loss" (§9.1).
- **What "operation" means (v7.5).** 17.5 VAC is the **supply-operation**
  guarantee: the logic, radio and panel run, and there is no false AC_FAIL,
  LOWPK or PF. **Call availability is a firmware rule on top of it:**
  firmware refuses new calls below 18.7 VAC measured (`ac = low`) and
  re-allows them above 19.2 VAC. Between 17.5 and 19.2 VAC the thermostat is
  powered and reporting, but new heat or cool calls may be held.
- **Why the guarantee did not move:** 17.5 VAC is the long-standing
  requirement and the bench test point. Moving two thresholds costs nothing.
- **Effect on brown-outs:** a sag between 16.5 and 17.5 VAC is no longer an
  AC_FAIL. It is still far above typical contactor dropout [assumption:
  ≈ 50–60 % of rated coil voltage, about 12–14 VAC], and firmware's
  `ac = low` warning at 18.7 VAC still reports it.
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
  GAP, which it does only after min-off has elapsed from **AC return** (the
  AC_FAIL falling edge, v7.3).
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
| Y min-off origin after a supply event (v7.3) | **AC return**: the AC_FAIL **falling** edge (IRQ on both edges). It is the later of the two edges, so it covers a contactor that dropped at any point in the gap. With repeated dips, the origin is the last return. After any MCU reset with no surviving timestamp: **boot time**, which is later still. |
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
  line on W1/Y1, whether both FETs or one FET (half-wave), is ended within the
  §5.7 path deadline: ≤ 0.22 s (A), ≤ 0.27 s (A′) or ≤ 2.3 s (B). A short present at boot is found by the pre-close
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
| **MCU-only resets (v7.4)**: panic, software restart, ESP32-S3 internal watchdogs, brown-out inside the chip, or a synthetic `esp_restart()` (W10). The **planned release-OTA reboot** is not one of these: it ends in the proof's intentional WDO. | TPS3430 §7.4.1 treats the first falling edge after enable differently from later windowed edges. An MCU-only reset does not restart the TPS3430 window: its phase is wherever the last kick left it. **Rule: firmware never kicks until the boot ARM proof (below) has completed.** So an **unplanned WDO** fires ≤ tWDU(max) = 1.84 s after the last pre-reset kick, at whatever phase the reset happened [datasheet: S19 §7.3.3.2, §7.4.1]. **Episodes:** (i) the unplanned WDO arrives before step 2 writes the flag: the next boot sees WDT_RST = 1 and no flag, witnesses the clear (step 1) and runs the proof, so there are **two WDOs: one unplanned, one intentional**; (ii) it arrives after the flag: that WDO is fresh (the latch was witnessed 0 in step 2) and counts as the intentional one. Each episode has **exactly one intentional WDO and at most one unplanned WDO**. |
| **SET pins** | SET0 and SET1 are **hard-strapped to V_SYS**, with no GPIO. SET0 = 1, SET1 = 0 would disable the watchdog [datasheet: S19 Table 7-1], so no firmware path may reach those pins. RB4 checks the netlist. |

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

**Boot ARM proof (v7.5, non-actuating; fresh WDO only).** It proves that a
**fresh** WDO drives ARM high → low and V_DRV off. Nothing is energised. A
WDO counts only if the latch was **witnessed 0 before the flag was
committed** and reads 1 afterwards. A stale latch can never count. **GAP is
never cleared by the proof (v7.5)**: it stays 1 from the reset (or POR)
through the proof and until firmware clears it after Y min-off, so the
hardware Y hold is never removed early. The "no AC_FAIL during the proof"
witness is **`ACF_SEEN`** (below).

0. **Entry and cold-boot check.**
   - If a proof flag is present in NVS, go to step 4.
   - **Cold boot** (reset reason power-on and WDT_RST = 0): ARM must read 0
     and GAP 1 (their POR states, §3.5). Otherwise `F_ARM_STUCK` (ARM) or
     `F_AC_SENSE` (GAP), and refuse to arm.
1. **Witness the latch clear.**
   - If WDT_RST = 1 (a watchdog reset that was not a proof, or a stale
     latch), log it as a watchdog reset, give CLR_WDR one clock edge and read
     again.
   - **Increment `PROOF_ATTEMPTS` in NVS first** (v7.5), so an attempt is
     reserved before anything can reset.
   - The CLR_WDR edge also clears `ACF_SEEN`. With AC_FAIL = 0, read
     **WDT_RST = 0 and ACF_SEEN = 0**.
   - **WDT_RST must read 0.** Otherwise `F_WDT_LATCH`: **refuse to arm** (v7.4;
     was alarm only), because no later proof could be fresh.
   - ACF_SEEN = 1 with AC_FAIL = 0 after the edge: `F_WDT_LATCH` (the dual
     latch is suspect); refuse to arm. ACF_SEEN = 1 with AC_FAIL = 1: wait
     for AC and retry (not counted as a fault).
   - **GAP is left as it is (1).**
2. **Arm with every REQ low** (Q_M open, so no output can close).
   - Pulse ARM_SET and read **ARM = 1 and V_DRV_PG = 1**.
   - **Commit:** write the flag to NVS,
     `{proof_seq, WDT_RST=0, ACF_SEEN=0, ARM=1, V_DRV_PG=1}`. The values in
     the flag are the step 1–2 reads; they are the **one authoritative
     witness**. The NVS write is atomic, so the flag is either present or
     absent. There is no read after the write (v7.5; the v7.4 re-read is
     removed).
   - The commit must complete ≤ 1.20 s after reset release, inside tWDU min
     (1.36 s). If it cannot, do not write the flag; let the WDO happen; the
     next boot finds no flag (below).
3. **Withhold kicks.** WDO fires ≤ tWDU max (1.84 s) and resets the MCU.
4. **After the reset: consume the flag first** (erase it before anything
   else), then evaluate:
   - **Pass** only if all of these hold:
     - WDT_RST = 1, ARM = 0 and V_DRV_PG = 0;
     - **ACF_SEEN = 0**, so no AC_FAIL occurred between the witness and now,
       and ARM cannot have been cleared by HOLD_TRIP (it needs AC_FAIL);
     - supervisor OK and HOLD_TRIP = 0;
     - GAP = 1 (the proof WDO set it; GAP = 0 here means the WDO → GAP path
       failed: `F_WDT_SELFTEST`).
   - **WDT_RST = 0 with the flag present** means the proof was interrupted:
     an MCU-only reset or a power interruption (POR clears the latch through
     CLR̄) before the WDO. **Not a pass and not a fault.** Restart from
     step 0, at most **3 attempts per power-up** (count in NVS, cleared on
     pass), then `F_WDT_SELFTEST`.
   - **ACF_SEEN = 1** means an AC_FAIL during the proof. Not a pass; retry
     as above.
   - **Both sides of the commit (v7.5):** a WDO before the flag is
     committed leaves no flag. The next boot sees WDT_RST = 1 with no flag,
     logs it, and starts a new attempt (counted). A WDO during or after the
     commit leaves the flag, and the witness in it was read before the WDO,
     so it is a fresh WDO and evaluates as above.
   - Otherwise: `F_WDT_SELFTEST` (WDT_RST stayed 0 across repeated attempts,
     so no WDO) or `F_ARM_STUCK` (WDT_RST = 1 and ARM = 1); refuse to arm.
5. **Clear and re-witness.** Give CLR_WDR one clock edge and read
   **WDT_RST = 0**. This is a witnessed 1 → 0 clear. If it still reads 1:
   `F_WDT_LATCH`, **refuse to arm**. Then start kicking (first kick per the
   table above) and arm normally.

- **Why stale or wrong evidence cannot pass:**
  - The latch was witnessed 0 after the flag was armed (steps 1–2), and only
    WDO sets it. So a 1 at step 4 means a WDO happened after that point.
  - Both the flag and the NVS attempt counter are consumed once.
  - A POR during the proof clears WDT_RST and ARM and sets GAP, so it reads
    as interrupted, never as a pass. A V_SYS brown-out below 3.10 V does the
    same: the supervisor drives WDT_RST's CLR̄ (below).
  - **Residual (two coincident faults):** a V_SYS supervisor dip that does
    not reset the MCU, during the ≤ 2 s proof, together with a broken WDO → ARM
    clear path. V_DRV_PG = 0 is a corroborating read. Not covered further.
- **First-service measurement.** W9 times from the WDO rising edge (MCU
  release) to the first WDI falling edge: 1200–1300 ms.
- **Pass criteria are internal only.** They are ARM, V_DRV_PG, WDT_RST,
  ACF_SEEN, GAP, the flag, the supervisor and HOLD_TRIP. **No terminal has to be dead.** Q_M is
  open throughout, so a terminal powered from outside (for example a calling
  low-limit on W1) neither affects nor blocks the proof. The pre-close probe
  that follows classifies it (§5.7).
- The ARM and V_DRV discharge is attributed by the status bits, not inferred
  from terminals. B5 and W5 measure it on the bench.
- The reset reason is logged. It is a pass criterion only in step 0, to
  select the cold-boot check.

**Watchdog-reset latch WDT_RST (HD-3, v7.1).** It tells firmware, and HA after
the fact, that the last reset came from the hardware watchdog.

- **Part:** a second 74LVC1G74-class flip-flop [candidate], powered from
  V_SYS, so it survives the MCU reset.
- **Set:** asynchronously by WDO = 0 (preset, dominant while WDO is low).
- **Clear:** a rising edge on **CLR_WDR** clocks in D = 0. The pin has a 10 kΩ
  pull-down.
- **Two clear paths (v7.4, named separately):** the **POR clear** is the
  asynchronous CLR̄ pin. The **firmware clear** is one rising edge on CLR_WDR
  at the clock pin, with D = 0. Only the clocked edge counts as a witnessed
  clear (§5.6 step 5). A cold boot's 0 comes from the POR clear and proves
  nothing about CLR_WDR.
- **Power-on order, PRE vs CLR̄ (v7.5, review #8 item 4).** SN74LVC1G74
  Table 8-1 gives no defined state while PRE̅ and CLR̄ are both low, and an
  undefined one if they release together. So the order is made structural,
  not an RC race against a nominal tRST:
  - **CLR̄ = the V_SYS supervisor's output** (3.10 V ± 1.5 %), with its
    release delay set to **≥ 300 ms min** (capacitor-set delay, TPS3890-class
    [candidate]). The same delayed output gates ARM; a 300 ms ARM hold-off at
    power-up costs nothing.
  - **PRE̅ = WDO.** The TPS3430 releases WDO tRST ≤ 230 ms after its own VDD
    is valid (≤ 1.7 V class [datasheet: S19, confirm at Gate 2]).
  - On any monotonic V_SYS ramp, V_SYS passes the TPS3430's VDD minimum
    before 3.10 V, so WDO releases ≤ 230 ms after an earlier instant than
    the supervisor's ≥ 300 ms delay starts. **Guard band ≥ 70 ms plus the
    ramp time from ≈ 1.7 V to 3.10 V** [calculated]. CLR̄ always releases
    last, so **a cold start reads 0**. No real WDO can occur before CLR̄
    releases: tWDU min is 1360 ms after WDO release.
  - **Non-monotonic ramp or brown-out:** any dip below 3.10 V re-asserts
    CLR̄ for ≥ 300 ms, which again outlasts a tRST restarted by the same dip.
    The latch then reads 0. A brown-out is logged as a POR, which is
    conservative for the proof (interrupted, never a pass).
  - W8(a) and W8(f) confirm the order on the bench, including a slow ramp.
- **Why a latch at all:** the ESP32-S3 reports a CHIP_PU reset as a power-on
  reset [estimate; Gate 2 confirms], so the reset reason alone cannot tell a
  watchdog reset from a cold start.- **Read:** bit 0 of the second cascaded 74HC165.
- **No safety role.** WDT_RST feeds nothing in the lockout or ARM logic.
- **Package (v7.5):** WDT_RST and ACF_SEEN share one **74LVC2G74** [candidate].

**AC-fail witness ACF_SEEN (v7.5).** The boot ARM proof's evidence that no
AC_FAIL occurred, which GAP gave in v7.4.

- **Set:** asynchronously by AC_FAIL = 1 (PRE̅ = the active-low AC_FAIL
  line), held while AC_FAIL lasts.
- **Clear:** the same CLR_WDR rising edge as WDT_RST (D = 0). The clocked
  clear has no effect while AC_FAIL holds PRE̅ low. CLR̄ is tied high; there
  is no POR clear, because firmware always clears and witnesses it before
  use.
- **Read:** bit 1 of the second 74HC165. No new MCU pin.
- **No safety role.** It feeds nothing in ARM, the lockout or GAP.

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

**Circuit (v7.3, review item 1):**

- **R_pd = 4.7 MΩ** from each terminal (and Rh_sw) to the C terminal
  (unchanged).
- **R_probe = 9.4 MΩ** (two 4.7 MΩ in series, for creepage and single-fault
  tolerance) from the R side of Q_M (after F1) to Rh_sw (v7.2). With Q_M
  closed it is shorted out. With Q_M open it holds Rh_sw in the PROBE band
  (below). Exposure: §2.3.
- **Six identical sense strings**, on **R (TS_R), C (TS_C)**, W1, Y1, G and
  Rh_sw. Each is ≥ 20 MΩ (± 0.5 %, a series chain for creepage) to a
  1.00 MΩ ± 0.1 % tap. **The tap returns to V_OFS = 0.30 V**, a buffered
  reference shared by all six, not to logic ground. Each tap has a **100 pF
  ± 2 % C0G** capacitor (τ ≈ 0.1 ms, matched across the six, so the
  inter-channel skew is ≤ 2 µs), clamps to the rails and a rail-to-rail CMOS
  buffer (≤ 1 nA bias, linear 0.05–3.25 V on 3.3 V [candidate]). The
  buffers have ≥ 0.2 V headroom over the 0.25–2.57 V tap span.
- **ADC reference:** VREF 3.0 V (external or the ADC's own, ± 0.5 %).
- **POL is removed.** Polarity comes from sign(v_R − v_C).
- **V_AC** (the ACS divider) stays, as an independent cross-check.

**Headroom at every instant [calculated].** By the §2.1 clamp, every terminal
is in [−V_f, V_bus + V_f] relative to logic ground. That is [−1.0, 43.4] V at
30 VAC, and 47.6 V at 33 VAC (+10 %). With a ratio of 1/21.0 and the
0.30 V offset, the taps span **0.25–2.37 V** (2.57 V at 33 VAC) inside the
3.0 V reference. This holds whether or not the bridge is conducting, because
it rests on diode clamps and not on bleed currents. A source outside the
range (another transformer) clips; the burst is discarded.

**Burst sampling.** Each burst converts **C, R, W1, Y1, G, Rh_sw, R, C** in
≤ 80 µs (ADC ≥ 100 kS/s in the burst). There are ≥ 8 bursts per half-cycle:
≥ 960 bursts/s at 60 Hz, ≈ 7.7 kS/s on average. Firmware interpolates R and
C linearly to each terminal's sample instant.

```
e = (v_T − v_C) / (v_R − v_C)        (all three from the same burst; VREF, V_OFS and ground cancel)
```

So e = 1 at R and 0 at C, on **both** half-cycles, with no V_f term and no
assumption about where logic ground sits.

**Burst validity.** Any failure discards the burst:

| Check | Rule | Catches |
|---|---|---|
| Ground step | \|R2 − R1\| and \|C2 − C1\| ≤ the sine slope over the burst + 1 % FS | logic ground snapping when the bridge starts or stops conducting mid-burst |
| Clipping | no channel within 1 % of either rail | outside sources beyond the clamp range; a buffer stuck at a rail |
| Window | \|v_R − v_C\| ≥ **70 %** of that half-cycle's peak, and ≥ 8 V | low-slope, low-signal regions near zero crossings |

**Half-cycle and reference validity:**

- **Settling (v7.4).** The ADC samples each buffered tap; buffer settling
  is < 1 µs, well inside the ≥ 10 µs slot per channel. Matched tap RCs
  delay every channel by the same ≈ 0.1 ms, which cancels in e. The
  mismatch (≤ 2 µs) is in the error bound.
- A half-cycle counts only with **≥ 4 valid bursts**.
- **Reference check:** the half-cycle peak of |v_R − v_C| must match V_AC
  (the ACS divider) within ± 10 %. If not, for 3 consecutive half-cycles,
  raise **`F_SENSE_REF`**. Every terminal is then AMBIGUOUS until it clears.
- **Window validity (v7.4, per polarity):** a 6-cycle window needs **≥ 5 of
  its 6 positive and ≥ 5 of its 6 negative half-cycles valid**. Otherwise
  every terminal is AMBIGUOUS for that window. A one-sided fault, such as a
  half-wave feed that disturbs only one polarity, therefore cannot be
  outvoted by the other polarity.
- **Bad evidence vs bad reference.** A reference shift that stays in range
  (V_OFS or VREF moving together on every channel) cancels in e and may
  legitimately give valid evidence. A shift that does not cancel (one string
  open, one buffer off) breaks the step, clip or V_AC checks: those bursts
  or half-cycles are discarded, and `F_SENSE_REF` is raised only when the
  V_AC check fails for 3 half-cycles. **The requirement is that bad evidence
  is rejected, not that every shift raises a fault** (T6(b)).

**Absolute error bound (v7.4, review #7 item 1)** on the per-polarity peak of
\|v_T − v_C\| in volts, at 33 VAC, terminal and C up to 47.6 V from logic
ground [calculated]:

| Source | δ |
|---|---|
| String-ratio mismatch, T and C strings (± 0.6 % each, on ≤ 47.6 V common mode) | ± 0.57 V |
| R/C interpolation residual plus tap-RC skew (≤ 2 µs × 17.6 V/ms) | ± 0.04 V |
| Buffer offsets (± 1 mV × 21, two channels) and ADC INL (± 2 LSB × 21, two channels) | ± 0.11 V |
| Volts scale: VREF ± 0.5 %, and the reference check's ± 10 % tolerance on a 1.5 V threshold | ± 0.15 V |
| **Total δ (linear sum)** | **± 0.87 V → 0.9 V** |

**Ratio error bound** (e, at the 70 % window; unchanged) [calculated]:

| Source | At e = 1 | At e = 0 |
|---|---|---|
| String-ratio mismatch between channels (± 0.6 % each) | ± 0.012 | ± 0.018 (v_C up to 1.5 × \|v_RC\| from ground) |
| R/C interpolation residual (20 µs skew × 12.8 V/ms slope, after interpolation) | ± 0.005 | ± 0.005 |
| Buffer offsets (± 1 mV × 21) and ADC INL (± 2 LSB, 12 bit) | ± 0.007 | ± 0.007 |
| **Total** | **± 0.03** | **± 0.04** |

- **Load corner (v7.4):** E3 (47 kΩ) on an idle terminal is at ≤ 0.31 V
  (6.5 µA). It reads ≤ 1.2 V, under V_OFF_MAX 1.5 V: `OFF`. E4 at idle is at
  ≈ 1.2–1.4 V and can read up to 2.3 V. That gives AMBIGUOUS, which is
  fail-off but a nuisance, and is why E4 is outside the envelope (§2.3).
- **POWERED** (e_min ≥ 0.80) carries 0.16 of margin for the 0.25 V switch
  drop and the error.
- The bound is **provisional until T1/T6** with the fitted parts.

**Observation classes (per terminal, per polarity, per valid half-cycle):**

| Class | Condition | Meaning |
|---|---|---|
| **POWERED** | e_min ≥ 0.80 | terminal at R on that polarity |
| **CONFIRMED_OFF** | e_max ≤ 0.10 **and** measured peak \|v_T − v_C\| ≤ **V_OFF_MAX = 1.5 V** on that half-cycle (v7.4) | terminal held at C by a load within the envelope (coil, valve, electronic input ≤ 47 kΩ) |
| **OPEN** | 0.15 ≤ e_max ≤ 0.70 and e_min ≥ 0.05 | open terminal, capacitively coupled through the off switch against R_pd. **Provisional band**: Gate 2 sets it from fitted capacitances; bench T1 measures it. |
| **AMBIGUOUS** | anything else, or the half-cycle is invalid | never counts as off or open |
| (no evidence) | AC_FAIL, V_AC < 16 VAC, `F_SENSE_REF`, or the 3 cycles after a command on that terminal (**T_BLANK**) | `NO_AC` / blank |

**Terminal states** over **6 consecutive cycles** (12 half-cycles; 100 ms at
60 Hz, 120 ms at 50 Hz):

| State | Rule |
|---|---|
| **FULL** | POWERED on both polarities |
| **HALF_POS / HALF_NEG** | POWERED on one polarity only, in every valid cycle of the window. This is a **single-FET short** signature, or an outside half-wave source. It is treated as powered. |
| **OFF** | CONFIRMED_OFF on both polarities, in a valid window |
| **OPEN** | OPEN on both polarities, in a valid window |
| **AMBIGUOUS** | anything else, including an invalid window or `F_SENSE_REF`. It keeps **no** prior state. |

**Pickup-safe predicate `TS_SAFE_x` (v7.4, review #7 item 1).**

- **Definition.** `TS_SAFE_x` is true only if the terminal's state is
  **`OFF`** from a valid window: every valid half-cycle on each polarity is
  CONFIRMED_OFF, with ≥ 5 of 6 valid half-cycles per polarity. **`OPEN`
  counts only on a terminal configured as not wired.** On a wired terminal,
  OPEN is a wiring fault, never safe.
- **Where it is used.** It is the **only** predicate for:
  - authorising an opposing call (W1 needs `TS_SAFE_Y1`; Y1 needs
    `TS_SAFE_W1`);
  - authorising a close after the pre-close probe (every wired loaded
    terminal);
  - any re-close.
- **What is pickup-safe, and what is not (v7.5, review #8 item 1).** Any
  input inside the envelope that has picked up has ≥ 3.6 V peak on some
  polarity. `OFF` needs every reading ≤ 1.5 V, with up to 0.9 V of error.
  So it is safe whenever some valid burst sees ≥ (1.5 + 0.9) / 3.6 = 0.667
  of the feed's peak, i.e. lies within **48.2°** of that peak.
  - **Achieved phase bound [calculated]:** with the window at 44.4°–135.6°
    of each half-cycle and the coverage below, the outermost valid bursts
    are within 24° of the window edges. A feed whose peak is shifted
    **\|φ\| ≤ 70°** from v_RC (69.8° computed) is therefore never read
    `OFF` or `TS_SAFE` while it has picked up an E1–E3 input. In-phase
    feeds (resistive, or through a load) have margin 1.2 V, as in v7.4.
  - **Coverage rule `OFF_COVERAGE` (v7.5).** A half-cycle can count as
    CONFIRMED_OFF only if its valid bursts include one ≤ 24° after the
    window start, one ≤ 24° before the window end, and no gap > 46° between
    consecutive valid bursts. At exactly 8 bursts per half-cycle (22.5°
    spacing), every valid half-cycle meets it, with any one burst
    discarded. At faster burst rates, ≥ 4 valid bursts could cluster at one
    end, and the rule keeps the 70° bound. A half-cycle that fails it is not
    invalid; it simply cannot support OFF.
  - **Accepted residual (lead ruling, review #8).** A feed shifted
    **> 70°** can actuate a supported input while reading `OFF`. The
    reviewer's example is a 3.6 V pure quadrature feed sampled at 56.25°,
    78.75°, 101.25° and 123.75°: it reads ≈ 2.0 V at best, ≈ 1.1 V with
    adverse error, so `OFF`. A capacitive feed into a resistive E3 input is
    close to quadrature (≈ 85° at pickup) and needs ≈ 5 nF of coupling at
    30 VAC, tens of metres of parallel cable [estimate]. **Detecting outside
    feeds is best effort.** The guarantee that stays is that the thermostat
    never energises an opposing call through its own switches (hardware
    lockout plus Q_M). T6(c1) measures the real bound.
  - The v7.4 "0.15 V quadrature margin" and "3.4 nF" figures are withdrawn:
    they assumed a burst at the window edge.
  - The review #7 counterexample, 470 kΩ into E3 at 30 VAC, is in phase and
    ≈ 3.8 V. It reads ≥ 2.9 V: **AMBIGUOUS**, not `OFF` [calculated].
  - **OPEN is never "verified off".** Where firmware authorises on
    `TS_SAFE_x ∨ open_ok_x` (the Q-W8 ruling), the OPEN branch is an
    accepted single-channel residual with `F_OPEN_x`, not a voltage-off
    claim.
- **Non-actuating feeds may legitimately be `OFF`.** The same 470 kΩ into a
  coil is millivolts. T6 tests actuating and non-actuating injections
  separately.
- **Provisional until T1/T6** with fitted parts. If T1 shows idle E1–E3 above
  1.2 V, Gate 2 tightens string matching to ± 0.1 % rather than raising
  V_OFF_MAX.

**Evidence rule (v7.3).** **AMBIGUOUS, an invalid window, NO_AC and
`F_SENSE_REF` never satisfy OFF, verified-off, PROBE-pass or any re-close
condition.** Only a valid window does. On an unrequested W1 or Y1, AMBIGUOUS
for **T_AMB = 2.0 s** (outside AC_FAIL) is treated as powered:
`F_SENSE_AMBIG_x`, and the master opens. On G it is an alarm only.

**Deadlines, one per protective path (v7.3, review item 1).** Each is
measured from **physical onset** (terminal voltage at FX-RC) to **Rh_sw
dead** (Q_M off, load current decayed). Load release adds ≤ 0.1 s
[assumption; measured in S3].

| Path | When | Onset → first valid evidence | Window + classify | Q_M off + decay | **Rh_sw dead** 60 Hz / 50 Hz | Load released |
|---|---|---|---|---|---|---|
| **A** | FULL/HALF, onset outside T_BLANK | ≤ 1 cycle (16.7 / 20 ms) | 100 + 100 ms / 120 + 100 ms | ≤ 3 ms | **≤ 0.22 / 0.25 s** | ≤ 0.32 / 0.35 s |
| **A′** | onset inside T_BLANK (≤ 3 cycles after a command on that terminal) | + T_BLANK 50 / 60 ms | as A | as A | **≤ 0.27 / 0.31 s** | ≤ 0.37 / 0.41 s |
| **B** | the waveform classifies AMBIGUOUS: partial or high-impedance feed, invalid windows, `F_SENSE_REF` | as A′ | first AMBIGUOUS window, then T_AMB 2.0 s | as A | **≤ 2.3 s** | ≤ 2.4 s |

- **Requirement wording (§9.1):** ≤ 1.0 s for path A and A′ (load
  released), and ≤ 2.5 s for path B.
- **Option for the lead and firmware:** T_AMB = 0.6 s brings path B to
  ≤ 0.9 s to Rh_sw dead and ≤ 1.0 s to load release, so a single ≤ 1.0 s
  figure would cover every path. The cost is nuisance master-opens from noise
  bursts, which T6(d) would quantify. The default stays 2.0 s.
- **Bench pass:** from FX-RC onset to FX-CM release, **≤ 0.6 s** for paths A
  and A′ (the 0.37/0.41 s prediction plus margin) and **≤ 2.5 s** for path B
  (T6, F1, F1h).
- The discrimination re-read (below) only **classifies** the fault after
  Q_M is already open. It adds nothing to the exposure.
- **Residual:** an outside feed at high impedance can sit below the OFF band
  and still register on a sensitive electronic input (E5-class). The
  thermostat cannot stop a feed it does not supply, and never infers
  "outside power absent" from sense alone.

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

- **What the probe exposes (v7.3, corrected).** The v7.2 figure counted only
  R_probe. With a shorted output, Q_M's own Coss also feeds the load: ≈ 17 µA
  (≤ 20 µA with a shorted probe resistor). No contactor picks up at that
  level, but E4 is marginal and E5 may register (§2.3). T5 measures it.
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
path deadlines from physical onset to Rh_sw dead: **A ≤ 0.22 s, A′ ≤ 0.27 s,
B ≤ 2.3 s**. "Hardware" means no firmware is involved. Faults latch in NVS until
installer ACK unless noted. The firmware actions are named in §9.1.

| # | Fault | Effect | Detection | Action | Residual |
|---|---|---|---|---|---|
| FM1 | **Q_W shorted, both FETs** (or EN_W / driver stuck on) | W1 energised without request | TS_W1 FULL, REQ_W1 = 0; discrimination: falls with Q_M open. At boot: pre-close probe (Rh_sw pulled to C). | `F_STUCK_ON_W1`; **Q_M latched open**; all outputs off; alert | heat runs until load release: ≤ 0.32 s on path A, ≤ 0.37 s on A′ and ≤ 2.4 s on B (§5.7); **if Y was on, W1 + Y1 overlap has the same bound**; then no HVAC until repaired; the low-limit covers frost (§7) |
| FM1h | **One FET of Q_W, Q_Y or Q_M shorted** (the other blocks) | **half-wave** on that terminal (R-positive or C-positive halves, by which FET). Assumed able to actuate the load. | TS_x **HALF_POS / HALF_NEG** (both polarities are sampled, §5.7); same budget as FM1. For Q_M: TS_RHSW HALF with Q_M open (pre-close probe, daily test). At the probe, an output single-FET short reads CONFIRMED_OFF (or AMBIGUOUS with E4) on one polarity: no close (§9.1 Q-W5). | as FM1 / FM2 for W1/Y1 (`F_STUCK_ON_x`, class HALF); FM4 for Q_M | as FM1. This was undetectable in v7.1 for one of the two FETs. |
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
| FM15 | ACS stuck "AC present" | DEAD/LOWPK miss a loss | **firmware:** no valid TS_R/TS_C peak ≥ 16 VAC for 0.1 s (§4, 3a); hardware backup: PF (≈ 15 ms–1.0 s, §4.2) | `F_AC_SENSE`; T_C_LOST → all-off ≈ 1.2 s | with firmware also failed (a second fault), PF + HOLD_TRIP ≤ 2.6 s |
| FM16 | ACS or PF stuck "fail" | Y blocked; HOLD_TRIP clears ARM | AC_FAIL with V_AC normal | `F_AC_SENSE`; no calls | fail-off |
| FM17 | Hold timer open (never trips) | hardware cut-off lost | **not detected in service** (bench P4) | firmware T_C_LOST still ends calls at 1.1 s | with a hung MCU during a C loss, WDO still clears ARM ≤ 1.84 s + 230 ms, unless the hang keeps kicking (double fault) |
| FM18 | Hold timer shorted (trips at once) | ARM lost on every dip | ARM lost with a short AC_FAIL | `F_HOLD_TIMER` | fail-off |
| FM19 | **TVS shorted** across Q_x | as a shorted switch | as FM1 | open Q_M | as FM1 |
| FM20 | TVS open | turn-off spike may avalanche the FET | not in service | — | FET may fail short → FM1/FM1h |
| FM21 | TS sense stuck high / low / buffer failed | false stuck-on, or masks faults | A stuck-high buffer reads e = 1 on one polarity and 0 on the other: a **HALF that persists with Q_M open and Rh_sw in the PROBE band**, which no real FET short can produce. A stuck-low buffer reads OFF while requested → FM10 class. | `F_SENSE_HW`; open Q_M if it is W1/Y1 | detection of FM1–3 lost for that terminal (latent until the next request) |
| FM22 | Open load / wire | idle: OPEN band; during a call: none | idle check (§5.7 capability table); commissioning | `F_OPEN_x` | open wire during a call undetected; a far-end open on a long cable may be undetected |
| FM23 | **Low-limit closes R–W** while cooling | W1 externally on + Y1 | TS_W1 FULL, stays with Q_M open, Rh_sw in PROBE band | `LOW_LIMIT_CALLING`; Y dropped within the §5.7 path deadline | overlap ≤ 0.37 s (A/A′), ≤ 2.4 s (B) (only below ≈ 4 °C at the equipment, where cooling is implausible) |
| FM24 | Supercap failed or empty | no ride-through or last gasp | C_est, M17 charge time | `F_HOLDUP_DEGRADED`; calls unaffected | dips reset the MCU (fail-off, re-sequence) |
| FM25 | Cell overvoltage | — | hardware 2.65 V comparator | Q_CELL latched open (M18) | none |
| FM26 | **R and C swapped** (bounded miswire) | no call can energise a load | pre-close probe: every loaded terminal FULL with no request before Q_M has closed | `F_UNEXPECTED_LIVE`; Q_M not closed; installer message | E5-class (≥ 1 MΩ) input sees ≈ 5 V via R_pd |
| FM27 | Shorted load / wire with an output on | transformer short current | F1 / furnace fuse | — | FET survives only within SOA (Gate 2, §2.3) |
| FM28 | **Y1 (or G) powered from outside** (miswire, foreign source) | equipment on that terminal runs; the thermostat cannot stop it | TS_x FULL, stays with Q_M open, Rh_sw in PROBE band | `F_EXT_ENERGISED_x`; **Q_M re-closed** (v7.1); for Y1, **firmware blocks W1 while TS_Y1 is FULL** | Y1 runs until the wiring is fixed. The W1 block is firmware only, so an overlap would need a second fault. |
| FM29 | WDT_RST or ACF_SEEN latch stuck or misread | reset cause misreported; a stale 1 could fake a proof; a stuck-0 ACF_SEEN hides an AC_FAIL during the proof | boot ARM proof steps 1, 2 and 5 (witnessed 0 before the commit, witnessed 1 → 0 after); ACF_SEEN stuck 1 at step 1 | `F_WDT_LATCH`; **refuse to arm** (v7.4) | ACF_SEEN stuck 0 together with a HOLD_TRIP clear of ARM and a broken WDO → ARM path during one proof (three coincident faults): not covered |
| FM30 | **Call wire on C** (bounded miswire) | the thermostat's supply current flows through that equipment input; it **may energise it from power-up** | V_AC low / abnormal → `F_SUPPLY_LOW`; the device may not boot | installer message | **not prevented by the thermostat**; the installation procedure (meter check of C) prevents it |
| FM31 | R_probe open | pre-close probe reads Rh_sw at C, which looks like a hidden short | probe | `F_STUCK_ON_UNKNOWN`; Q_M not closed | fail-off; the installer replaces the unit |
| FM32 | R_probe shorted | as Q_M shorted | as FM4 | `F_MASTER_SHORT` | as FM4 |
| FM33 | Persistent AMBIGUOUS on an unrequested W1/Y1 (noise, partial feed) | unknown | T_AMB 2.0 s of AMBIGUOUS outside AC_FAIL | `F_SENSE_AMBIG_x`: treat as powered (master opens, discrimination) | path B: ≤ 2.3 s to Rh_sw dead |
| FM34 | **Sense reference invalid** (TS_R or TS_C string open, V_OFS lost, a buffer stuck, VREF drift) | e unusable on every terminal | reference check fails (\|v_RC\| peak vs V_AC beyond ± 10 % for 3 half-cycles) or windows invalid | `F_SENSE_REF`; every terminal AMBIGUOUS → path B on any unrequested W1/Y1 (master opens); no close or re-close until valid | fail-off after ≤ 2.3 s; heat and cool are unavailable until repaired |

**Summary.** The single faults that leave equipment on beyond firmware
detection are:

- FM4 (latent until the next probe or daily test);
- FM17 (needs a second failure);
- by the v7.1 rulings, FM3 (the fan only) and FM28 (outside power the
  thermostat cannot switch);
- FM30, which the installation procedure must prevent.

**The largest single-fault W1 + Y1 overlap** is ≤ 0.32 s to load release on
path A, ≤ 0.37 s on A′ (FM1, FM1h, FM2, FM23), and ≤ 2.4 s on path B (FM33,
FM34). Requirements Safety text is in §9.1.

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
| CLR_WDR (10 kΩ pull-down; clears WDT_RST and, v7.5, ACF_SEEN) | 1 |
| CHG_INH, BL_PWM (pull-down), PANEL_RST (pull-down), TOUCH_RST | 4 |
| AC_FAIL IRQ | 1 |
| Reset/recovery button (non-strapping; no path to the drive logic) | 1 |
| SPI (SCK, MOSI, MISO) + ADC_CS + STAT_LD (two cascaded 74HC165s: byte 0 ARM, AC_FAIL, GAP, HOLD_TRIP, PF, LOCKOUT_BOTH, CELL_OV, V_DRV_PG; byte 1 bit 0 WDT_RST, bit 1 ACF_SEEN (v7.5), bits 2–7 spare) | 5 |
| I²C + touch INT | 3 |
| QSPI panel (CS, SCK, D0–D3) | 6 |
| **Total** | **29** (unchanged; TS_R/TS_C are ADC channels) |

- **Fit:** 29 of 29 free pins with an octal-PSRAM module (no spare), or 29 of
  34 with a quad-PSRAM module [datasheet: S1 §2.3]. **Recommendation:** a
  quad-PSRAM module.
- **External ADC (v7.3): ≥ 12 channels, 16 preferred**, 12 bit, SPI, with a
  sequencer and **≥ 100 kS/s inside a burst**.
  - Uses: V_AC, V_bus, V_SUP, cell NTC, **TS_R, TS_C**, TS_W1, TS_Y1, TS_G
    and TS_RHSW (10), plus 2 spares for v2 (§8).
  - The burst is 8 conversions in ≤ 80 µs, ≥ 960 bursts/s, ≈ 7.7 kS/s
    average [design limit].
  - A 12–16-channel SAR ADC with an auto-sequence mode fits [candidate class;
    Gate 2 picks the part]. The burst runs from a timer with DMA; the CPU
    only classifies.
  - **V_OFS (0.30 V)** comes from a buffered divider of VREF.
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
    `LOCKOUT_BOTH`, `CELL_OV`, `V_DRV_PG`. Byte 1 bit 0: `WDT_RST`;
    **bit 1: `ACF_SEEN` (v7.5)**.
  - ADC: `V_AC`, `V_BUS`, `V_SUP`, `CELL_NTC`, **`TS_R`, `TS_C` (v7.3; `POL`
    removed)**, `TS_W1`, `TS_Y1`, `TS_G`, `TS_RHSW`.
- **Terminal sense (v7.3; replaces the v7.2 POL/V_f formula):**
  - **Bursts:** C, R, W1, Y1, G, RHSW, R, C in ≤ 80 µs; ≥ 8 bursts per
    half-cycle. Interpolate R and C to each terminal's sample time.
  - **e = (v_T − v_C) / (v_R − v_C)** on both polarities; polarity =
    sign(v_R − v_C).
  - **Burst valid** only if:
    - \|R2 − R1\| and \|C2 − C1\| are ≤ slope + 1 % FS;
    - no channel is within 1 % of a rail;
    - \|v_RC\| ≥ 70 % of the half-cycle peak and ≥ 8 V.
  - **Half-cycle valid** with ≥ 4 valid bursts. **Window valid** with ≥ 5 of
    6 valid half-cycles **on each polarity** (v7.4).
  - **`F_SENSE_REF`:** the half-cycle peak of \|v_RC\| differs from V_AC by
    more than ± 10 % for 3 half-cycles. Every terminal is then AMBIGUOUS.
  - Per-polarity classes:
    - `POWERED`: e_min ≥ 0.80.
    - `CONFIRMED_OFF`: e_max ≤ 0.10 **and** the per-half-cycle peak
      \|v_T − v_C\| ≤ **`V_OFF_MAX` = 1.5 V** (v7.4) **and
      `OFF_COVERAGE`** (v7.5: a valid burst ≤ 24° after the window start and
      ≤ 24° before its end, no gap > 46° between valid bursts). Volts =
      e × \|v_R − v_C\| from the same burst.
    - `OPEN`: 0.15 ≤ e_max ≤ 0.70 and e_min ≥ 0.05 (provisional).
    - Otherwise `AMBIGUOUS`.

    Error bounds: ± 0.04 in e and δ ± 0.9 V absolute [calculated].
  - **`TS_SAFE_x` (v7.4):** state `OFF` from a valid window, or `OPEN` on a
    terminal configured as not wired. It is the only voltage-off predicate.
    Where the Q-W8 ruling allows `TS_SAFE_x ∨ open_ok_x`, OPEN is an accepted
    residual, never "verified off".
  - **Phase bound (v7.5):** `TS_SAFE_x` excludes a picked-up E1–E3 input fed
    from outside with \|φ\| ≤ 70°. Beyond 70° it may not (accepted residual;
    outside-feed detection is best effort).
  - Terminal state `TS_STATE_x` over **6 cycles**: `FULL`, `HALF_POS`,
    `HALF_NEG`, `OFF`, `OPEN`, `AMBIGUOUS` and `NO_AC` (AC_FAIL,
    V_AC < 16 VAC, or within **T_BLANK = 3 cycles** of a command on that
    terminal).
  - **AMBIGUOUS, an invalid window, NO_AC and F_SENSE_REF never satisfy OFF,
    verified-off, PROBE-pass or re-close.**
  - HALF counts as powered for every stuck-on rule.
  - AMBIGUOUS for **T_AMB = 2.0 s** on an unrequested W1/Y1 →
    `F_SENSE_AMBIG_x`, handled as powered.
  - **Deadlines, onset → REQ_M low (Rh_sw dead):** path A ≤ 0.22 s (60 Hz) /
    0.25 s (50 Hz); A′ (onset in T_BLANK) ≤ 0.27 / 0.31 s; B (AMBIGUOUS or
    F_SENSE_REF) ≤ 2.3 s. Classify every ≤ 100 ms.
  - **AC loss from sense (FM15 cross-check):** no valid half-cycle with a
    \|v_RC\| peak ≥ 16 VAC rms-equivalent for 0.1 s → treat as AC_FAIL for
    T_C_LOST and raise `F_AC_SENSE` if the hardware AC_FAIL disagrees.
- **Pre-close probe (new):** before **every** REQ_M rising edge (boot, re-arm
  after HOLD_TRIP, re-close after a discrimination), read ≥ 6 cycles with Q_M
  open and every REQ low:
  - TS_RHSW in the `PROBE` band (e ≈ 0.2–0.6 on both polarities,
    provisional), and every terminal OFF or OPEN → close.
  - TS_RHSW CONFIRMED_OFF on either polarity → `F_STUCK_ON_UNKNOWN`; do not
    close. Hardware cannot say which output is shorted.
  - TS_RHSW POWERED or HALF → `F_MASTER_SHORT`.
  - Every loaded terminal FULL before Q_M has ever closed this boot →
    `F_UNEXPECTED_LIVE`; do not close.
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
      1. **Two or more loaded terminals FULL ⇒ not a low-limit alone.** A
         low-limit wired R–W feeds only W1. With Y1 or G also FULL, the cause
         is an R/C reversal **or** another outside feed; the probe cannot say
         which (v7.3.1 lead ruling). Firmware raises `F_UNEXPECTED_LIVE`.
         [calculated]
      2. **W1 later reads OFF, with no rewiring, ⇒ it was outside power.**
         With R and C swapped, W1's load ties it permanently to the "R"
         label, so it can never read OFF. A low-limit opens once the space
         warms. Firmware may then clear `F_UNEXPECTED_LIVE`, reclassify the event
         as `LOW_LIMIT_CALLING` and close Q_M after a normal pre-close probe.
         [calculated; the rule needs firmware ownership]
    - **Default:** keep `F_UNEXPECTED_LIVE` for a single FULL W1 with nothing
      else loaded, and do not close Q_M. This is harmless in both cases:
      - if it is a swap, no call could work anyway;
      - if it is a low-limit, the furnace is already being called by it.
      The only cost is a wrong installer message until rule 2 resolves it.
      UX words it as E10 `unexpected_live` (below); no swap is asserted.
  - **v7.3.1, Q-W5 (single-FET load-side short at the probe).** One FET of
    Q_W, Q_Y or Q_G is shorted; the other is off. Q_M is open. [estimate:
    from R_probe 9.4 MΩ, R_pd 4.7 MΩ, Q_M Coss ≈ 1 nF (Xc ≈ 2.7 MΩ at
    60 Hz), off-FET Coss ≈ 250–500 pF, body diode V_f ≈ 0.3–0.5 V at
    ≈ 10–20 µA; T5 measures it]
    - **Conducting polarity** (the half in which the intact FET's body diode
      is forward-biased from Rh_sw toward the terminal; which half depends on
      which FET is shorted). Rh_sw is clamped to the terminal through the
      diode, and the terminal is held near C by its load.
      - Coil or valve load (tens of ohms): v ≈ V_f, e ≈ 0.01–0.02 →
        **CONFIRMED_OFF**.
      - Electronic input E1–E3 (≤ 47 kΩ): ≈ 17 µA × 47 kΩ + V_f ≈ 1.2 V
        peak, e ≤ 0.04. That reads up to 2.1 V, so it is **CONFIRMED_OFF or
        AMBIGUOUS** (v7.4 V_OFF_MAX). Either way it is not PROBE.
      - E4 (220 kΩ): ≈ 4.1 V peak, e ≈ 0.12 → **AMBIGUOUS** (between
        0.10 and 0.15).
    - **Blocking polarity.** The diode is reversed; Rh_sw is held only by
      R_probe, Coss_M, R_pd and the off FET's Coss, as in a healthy probe.
      The clamp on the other half shifts the node's mean (τ ≈ 3.1 MΩ ×
      ≈ 1.3 nF ≈ 4 ms, about half a half-cycle), so e ≈ 0.4–0.8: **PROBE, or
      above it (AMBIGUOUS/POWERED-low)**. Not CONFIRMED_OFF.
    - **The faulted terminal itself** reads ≈ C on both halves → `OFF` (or
      AMBIGUOUS with an E4 load). The probe does not name the channel; find
      it by elimination (§9.1).
    - **Result:** TS_RHSW is never in PROBE on both polarities. With a coil
      or E1–E3 load, the table row "CONFIRMED_OFF on one polarity" applies:
      `F_STUCK_ON_UNKNOWN`, Q_M not closed. With an E4 load it is
      AMBIGUOUS on one polarity, which matches no "safe" row. **Firmware's
      default stands either way: Q_M closes only on PROBE on both
      polarities; anything else stays open.**
    - **Limit (unchanged):** with no load on that terminal (OPEN), there is
      no clamp current path, so the probe reads PROBE. That is harmless
      (no load) and shows as HALF once Q_M closes (FM1h).
  - **v7.4.1, Q-W8 (is OPEN safe on a wired output?).** [estimate: Q_x Coss +
    TVS ≈ 350 pF (Xc ≈ 7.6 MΩ at 60 Hz, 9.1 MΩ at 50 Hz); R_pd 4.7 MΩ in
    parallel with the TS string, ≈ 3.8 MΩ; idle bound ≤ 6.5 µA at 30 VAC
    (§2.3); error ± 0.04 in e (§5.7). T1 and T6(c) measure all of it.]
    - **The OPEN band** is 0.15 ≤ e_max ≤ 0.70 and e_min ≥ 0.05. A true open
      wire reads e ≈ 0.45 at 60 Hz and ≈ 0.39 at 50 Hz: about 11 V peak at
      17.5 VAC [estimate].
    - **1. E1–E3 with no outside feed never read OPEN.** The load holds the
      terminal at C. At idle the worst case is 6.5 µA × 47 kΩ = 0.31 V on
      42 V, so e ≤ 0.01, or ≤ 0.05 with error. That is a **margin of ≥ 0.10 in
      e to the 0.15 edge**: ≥ 2.5 V at 17.5 VAC, ≥ 4.2 V at 30 VAC. It is the
      same with Q_M open. A shorted own switch reads FULL or HALF, never
      OPEN.
    - **But a picked-up E1–E3 can read OPEN.** Pickup on a supported input
      needs an **outside feed**, because the thermostat's own idle paths give
      ≤ 0.31 V. A resistive feed R_f from R into an E3 load gives
      e = 47 kΩ / (47 kΩ + R_f):
      - **R_f ≈ 20–270 kΩ puts e in the OPEN band**, at 3.7–17 V peak at
        17.5 VAC, which is **above the 3.6 V pickup**;
      - the same applies to E1 and E2 with proportionally lower R_f;
      - a coil needs a near-hard feed (R_f ≲ 6 × Z_coil, about 150 Ω) for
        e ≥ 0.15. At the top of the band (e up to 0.70) a contactor can stay
        held in, and may pick up [assumption: typical pickup ≤ 85 %,
        dropout ≈ 50–60 % of rated].

      Such a feed is itself a fault or miswire: damaged or wet cable,
      another controller sharing the wire, or a partial path from R. It is
      not a supported installation.
    - **2. So OPEN does not mean "no supported load"**, and it cannot join
      `TS_SAFE_x` without letting that case through. **Proposed split** for
      firmware and the lead:
      - **(a) Master close:** OPEN on a wired output **may be accepted**, with
        `F_OPEN_x` (alarm). Closing Q_M adds no energy to a healthy off
        output, and an outside feed is present whether or not Q_M closes. A
        shorted output switch is still caught by the TS_RHSW probe before the
        close (§5.7). After the close it shows as FULL or HALF on that
        terminal (FM1, FM1h), which is not OPEN.
      - **(b) Opposing-call authorisation** (W1 needing Y1 safe, or Y1
        needing W1 safe): keep `TS_SAFE_x`. OPEN is not enough, because an
        outside-fed, picked-up opposing input is exactly the overlap case.
        If the lead accepts the residual for availability, OPEN may
        authorise the opposing call with `F_OPEN_x` raised. **Residual:** an
        outside partial feed of ≈ 20–270 kΩ into a supported electronic input
        on the opposing terminal, which is a fault plus a miswire, would not
        be seen as a call. That is the lead's decision. I recommend (a) and
        keeping (b) strict. A heat call is then blocked only by an open *Y1*
        wire, which is a real wiring fault the installer must fix.
      - **Possible Gate 2 discriminator (not relied on):** an open wire's
        reading is capacitively coupled from Rh_sw, so it leads v_RC by about
        60°. A resistive outside feed into a resistive input is in phase.
        The burst samples could separate them; T6(c) would have to prove it.
    - **3. E4 and E5 (outside the envelope, bleed required):**
      - **E4 (220 kΩ), no feed:** e ≈ 0.03 (≈ 1.2–1.4 V peak at 30 VAC),
        or ≤ 0.07 with error. It reads OFF or AMBIGUOUS, **never OPEN**, and
        it is not picked up.
      - **E5 (1 MΩ), no feed:** e ≈ 0.11 at 60 Hz and ≈ 0.09 at 50 Hz,
        ≈ 4.6 V peak at 30 VAC. With error it can read **OPEN or AMBIGUOUS
        while picked up** (above 3.6 V). **That is accepted only because E5
        is outside the envelope and must have the installer bleed**, which
        brings it inside (10 kΩ → E1 class).
      - With an outside feed, both behave like E3 above, with a wider R_f
        range.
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
    discrimination test; the daily test; `F_UNEXPECTED_LIVE`,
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
  1000 ms (950–1300 ms).
  - **Never kick before the boot ARM proof completes**, after any reset,
    including panic, software, OTA and internal-WDT resets (v7.3).
  - **Boot ARM proof per §5.6 (v7.4, fresh WDO only):**
    - **step 0:** if the flag is present, go to step 4. On a cold boot
      (reset reason power-on and WDT_RST = 0), ARM must read 0 and GAP 1.
    - **step 1 (v7.5):** increment `PROOF_ATTEMPTS` in NVS; clock CLR_WDR
      once (clears WDT_RST and ACF_SEEN); with AC_FAIL = 0 read WDT_RST = 0
      and ACF_SEEN = 0, else `F_WDT_LATCH` and **refuse to arm**.
      **Do not touch GAP.**
    - **step 2:** with every REQ low, ARM_SET; read ARM = 1 and
      V_DRV_PG = 1; **commit** the flag `{proof_seq, WDT_RST=0, ACF_SEEN=0,
      ARM=1, V_DRV_PG=1}` ≤ 1.20 s after reset release. These reads are the
      one authoritative witness; there is no read after the write.
    - **step 3:** withhold kicks.
    - **step 4:** erase the flag first. Pass = WDT_RST = 1 ∧ ARM = 0 ∧
      V_DRV_PG = 0 ∧ ACF_SEEN = 0 ∧ GAP = 1 ∧ supervisor OK ∧
      HOLD_TRIP = 0.
      - WDT_RST = 0 or ACF_SEEN = 1: interrupted, retry from step 0.
      - WDT_RST = 1 with no flag: a WDO before the commit; logged, new
        attempt.
      - GAP = 0: `F_WDT_SELFTEST` (WDO → GAP path).
      - Allow ≤ 3 attempts per power-up, counted in NVS as
        `PROOF_ATTEMPTS`; then `F_WDT_SELFTEST`.
      - WDT_RST = 1 with ARM = 1: `F_ARM_STUCK`.
    - **step 5:** clock CLR_WDR; WDT_RST must read 0, else `F_WDT_LATCH`
      and refuse to arm.
    - Count WDOs as **intentional** (the proof's) or **unplanned**
      (anything else). Log `WDO_UNPLANNED` with the reset reason.
  - **No terminal criterion:** an outside-powered terminal does not block the
    proof.
  - **GAP after any reset (v7.5):** hardware sets GAP on POR, AC_FAIL and
    WDO. Firmware clears it (`CLR_GAP`) only after Y min-off from the boot
    or AC-return origin, never in the proof. A Y request during or after the
    proof is held off by ARM = 0, then by GAP = 1, until admission.
- **Power (v7.3):**
  - **No TX airtime admission rule.** The VA budget assumes 100 % airtime.
  - **Stack caps, defence in depth only:**
    - `esp_wifi_set_max_tx_power(76)` (19 dBm);
    - 802.11b rates disabled with `esp_wifi_config_11b_rate(WIFI_IF_STA, true)`,
      where the AP allows it.

    P1(f) records their effect. No limit depends on them.
  - **Last gasp per §3.2 (v7.5 rule, v7.6 wording; the code block there is normative). Guaranteed: persist with ≥ 25 % reserve. The HA attempt is best effort.**
    - `RING_VALID`: ≥ 6 consecutive valid 10 ms means covering 0–60 ms
      before the AC_FAIL edge.
    - `V0_hi` = V0_meas + **0.021** if `RING_VALID`, else **2.55 V**.
      `V_REQ` = √(1.75² + 0.25 (V0_hi² − 1.75²)).
    - **`V_STOP` = V_REQ + 0.020 + 0.15 / (C_low × 1.75)**.
    - **`V_MAX50`** = the highest of the last five 10 ms means. The stop and
      E_adm use `V_MAX50`, not the latest mean.
    - `C_low` = C_est / 1.1 (× 0.95 if CELL_NTC < 5 °C);
      `E_adm(V)` = 0.85 × ½ × C_low × ((V − 0.020)² − (V_STOP + 0.077)²).
    - **`LG_GUARANTEED` = ready ∧ ¬`F_HOLDUP_DEGRADED` ∧ `RING_VALID`** (persist guaranteed; the HA attempt admitted without E_adm, best effort; v7.6).
    - Sequence: flash completion (always, ≤ 0.6 s), then persist (≤ 0.3 s;
      guaranteed, or E_adm ≥ 0.41 J), then the HA attempt (≤ 0.8 s; only on
      an already-open session; best effort; if `LG_GUARANTEED` or
      E_adm ≥ 0.67 J), then ntfy
      (E_adm ≥ 1.56 J only), then release RUN_HOLD.
    - The stop (`V_MAX50` < `V_STOP`) applies during the HA attempt and
      ntfy; never inside a flash operation.
    - Log `LG_STOP_EARLY` if the stop ends the HA attempt (expected only
      with continuous TX).
    - Backlight off.
    - `t_pub` is removed.
  - `F_HOLDUP_DEGRADED` below C_est **10.0 F** (v7.5; was 9.5 F).
  - **AC thresholds (v7.4):** LOWPK 16.0 VAC ± 3 %, PF 13.5 V ± 3 %. The PF
    cross-check band becomes 19.0 / 13.0 V. The `ac = low` warning (18.7 /
    19.2 VAC) is unchanged.
  - **Y min-off origin = AC return** (the AC_FAIL falling edge; §4.4). After an
    MCU reset with no surviving timestamp, boot time.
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
  - M17 30 min.
- **Fault names:**
  - **New in v7.3:** `F_SENSE_REF` (FM34).
  - **New in v7.2:** `F_HALF_OUTPUT_W1/Y1/G`, `F_STUCK_ON_UNKNOWN`,
    `F_UNEXPECTED_LIVE`, `F_BACKFEED`, `F_SENSE_AMBIG_W1/Y1/G`, `F_SUPPLY_LOW`.
  - `F_STUCK_ON_x` gains a class attribute (`FULL`, `HALF_POS`, `HALF_NEG`).
  - **Kept:** `F_STUCK_ON_W1/Y1/G`, `F_NO_OUTPUT_x`, `F_OPEN_x`,
    `F_MASTER_SHORT`, `F_MASTER_OPEN`, `F_EXT_ENERGISED_Y1/G`,
    `LOW_LIMIT_CALLING`, `F_LOCKOUT_BOTH`, `F_WDT_SELFTEST`, `F_ARM_STUCK`,
    `F_AC_SENSE`, `F_HOLD_TIMER`, `F_SENSE_HW`, `F_G_UNREQUESTED`,
    `F_WDT_LATCH`, `F_HOLDUP_DEGRADED`, `F_HOLDUP_CHARGE`, `F_CELL_OV`,
    `F_CELL_HOT`.
  - The fault table maps to FM1–FM34.

**UX (`ux-direction.md`):**

- **Last gasp (v7.6):** guaranteed: outputs off and the state persisted
  (when the cell is ready, not degraded and the V_SUP history is valid).
  **The HA "power lost" event is one best-effort attempt** on the
  already-open session. UI and HA text may say it was attempted, never
  that it was delivered or guaranteed.
- **E10 `unexpected_live`:** never instruct a blind swap. Use the message
  below, and tell the installer to check with a meter before changing
  anything.
- **`F_SENSE_REF`:** "Wiring sense fault. Heating and cooling are off.
  Service needed." Terminal states show **unknown**.
- **No backlight cap.**
- **New messages:**
  - `F_UNEXPECTED_LIVE`: "Unexpected voltage on wires at start-up, check
    wiring." (Nothing runs until it clears.)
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
  - "Supply: guaranteed operation ≥ 17.5 VAC, with no AC_FAIL, LOWPK or PF
    event. Below 16.5 VAC the supply may be treated as lost (fail-off)."
    (v7.4: the thresholds moved, not the guarantee.)
  - "Input ≤ 4.5 VA RMS over any sliding 10 s window that contains no AC
    return, and ≤ 6.7 VA over a sliding 200 ms window. A 10 s window
    containing one AC return (power-up or the end of an interruption) ≤ 4.7
    VA. Repeated interruptions are a supply fault: recorded, not limited. The
    inrush (≤ 200 ms per event) is excepted from the 200 ms limit. Budgeted at
    100 % Wi-Fi TX airtime: ≤ 4.26 VA predicted. Provisional until P1,
    including η."
  - "Last gasp (v7.6, as adopted on docs/gate1 f35fba9): on loss of 24 VAC,
    with the hold-up cell ready and not degraded, the thermostat completes
    any flash write and persists its state, with ≥ 25 % of the starting
    usable hold-up energy left. One Home Assistant event attempt on the
    already-open session and ntfy are best effort and never use the
    reserve. All of it is independent of the output cut-off."
- **Safety:**
  - "A shorted output switch, including a single shorted MOSFET (half-wave),
    is detected by two-polarity terminal sense, and the master opens (W1/Y1;
    a stuck G is alarm only). The load is released ≤ 1.0 s from onset when
    the sense evidence is clear, and ≤ 2.5 s when it is ambiguous or the
    sense reference is invalid. The worst single-fault W1 + Y1 overlap has
    the same bounds. A shorted switch found at the pre-close probe is never
    energised."
  - "Equipment-input compatibility (v7.4): an electronic equipment input is
    supported if it is ≤ 47 kΩ **and** its pickup is ≥ 3.6 V peak on either
    polarity. Such an input sees no pickup in normal operation, and if it
    has picked up, the thermostat never reports it as off. Higher-impedance
    inputs need an installer bleed resistor at the equipment."
  - **Add (v7.5):** "Outside feeds on W1, Y1 or G are detected on a best-effort
    basis. A feed shifted more than about 70° from R (for example through
    cable capacitance) may actuate a supported input while the thermostat
    reads the terminal as off. The thermostat never energises an opposing
    call through its own switches."
  - **Replace the supply line (v7.5):** "Supply operation is guaranteed
    ≥ 17.5 VAC (no false power-loss detection). New heat or cool calls are
    available ≥ 19.2 VAC and may be held below 18.7 VAC."
  - "Y is enabled at a site only with recorded notch behaviour of its Y
    equipment, or documented OEM restart protection."
  - "AC-loss cut-off ≤ 2.0 s (hardware). If the AC detector is stuck,
    firmware cuts off at ≈ 1.2 s; the hardware backup bound is ≤ 2.61 s
    (2.603 s, loss to load de-energised)."
  - "R/C reversal is detected before any output is energised. A call wire
    landed on C may energise that equipment from power-up; installation
    procedure prevents it."
  - Keep the hardware lockout, watchdog and 8 µA no-call limit (now with
    R_probe, ≤ 6.5 µA predicted, provisional until N2).
  - Last gasp: see Functional 7 (v7.4). The reserve is 25 % of the starting
    usable hold-up energy. **v7.6 wording:** the HA event is "one
    best-effort attempt on an already-open session"; only persist and the
    reserve are guaranteed.

- **Idle-open capability (item 8):** replace the old Y-open exclusion with:
  "W1, Y1 and G: an open wire at or near the thermostat is detected at idle
  (best effort; a far-end open on a long cable may not be). An open wire
  during a call is not detected by hardware."

## 10. Open items

- **Gate 2 (v7.6):** P8r, contiguous radio-burst timing on the HA attempt vs the 50 ms `V_MAX50` sample.
- **Lead decisions (v7.5):**
  - accept the 70° phase bound and its residual (§5.7);
  - GAP set by WDO and the `ACF_SEEN` latch (one 74LVC2G74);
  - `F_HOLDUP_DEGRADED` at 10.0 F; the lit "power lost" frame now leaves only
    +1.3 % margin;
  - WDT_RST CLR̄ from a delayed V_SYS supervisor (TPS3890-class, ≥ 300 ms).
- **Lead decisions (v7.4):**
  - the envelope narrowed to E1–E3 (≤ 47 kΩ, pickup ≥ 3.6 V), with E4
    needing a bleed unless Gate 2 restores it;
  - LOWPK 16.0 VAC and PF 13.5 V, keeping the ≥ 17.5 VAC guarantee;
  - `F_WDT_LATCH` refusing arming;
  - `F_HOLDUP_DEGRADED` at 9.5 F (it may flag near end of life);
  - the V_SUP divider at 0.1 %.
- **Lead decisions (v7.3, ruled):**
  - **15 F** (recommended) or 12 F (HA only at the worst corner);
  - R_S 8.2 Ω permanent, C_bulk 330 µF, and Q_byp removed;
  - the AC-return window wording (≤ 4.7 VA for one return; repeated returns
    recorded);
  - T_AMB 2.0 s (path B ≤ 2.5 s) or 0.6 s (every path ≤ 1.0 s);
  - the ACS-stuck backup bound ≤ 2.6 s, with the firmware cross-check at
    ≈ 1.2 s as the single-fault path;
  - the E5 compatibility limit (≤ 220 kΩ, or an installer bleed; superseded in v7.4 by ≤ 47 kΩ and pickup ≥ 3.6 V);
  - per-site Y acceptance (measured notch behaviour or OEM restart
    protection).
- **Decided in v7.2 and kept:** R_probe and the pre-close probe; ≥ 17.5 VAC
  guaranteed operation; T_DEAD 3.0 ms unless P3b fails (fallback 2.2 ms).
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
  - ≥ 12-channel ADC with ≥ 100 kS/s bursts; VREF, V_OFS and the TS
    buffers; string ratio matching ± 0.6 %; the PROBE and OPEN bands from
    fitted capacitances;
  - R_S part (≥ 2 W, ≥ 0.5 J pulse); buck; C_bulk 330 µF; F1 2.5 A T
    derating;
  - Q_M Coss at low V_DS (the E4 margin with a shorted output, §2.3);
  - the 15 F ESR row in S15;
  - TS string matching: ± 0.6 % (δ 0.9 V) or ± 0.1 % (δ ≈ 0.25 V, which
    would allow E4 back into the envelope);
  - the V_SUP 0.1 % divider and the ADC calibration;
  - the T_HA 0.8 s and 0.15 s airtime allowances (B4).
- **Assumptions to measure:** contactor release ≥ 10 ms (S3, P3b); half-wave
  actuation (F1h records whether FX-C1–C3 and FX-E pick up); η and the
  input-stage model (P1); the sense error bound (T1, T6); last-gasp airtime
  (B4, P8).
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
