# Power, harvesting and output-switching study (v3)

Status: **Gate 1 rework round 2 by hw-electronics, for delta review.** Analysis
only. No CAD, no hardware, no measurements. Task record:
<https://github.com/sslivins/thermostat/issues/1>. Base: `docs/gate1` at
`fb15673`. Answers delta review
[7595342773](https://github.com/sslivins/thermostat/issues/1#issuecomment-7595342773)
under the lead's ruling
[7595359999](https://github.com/sslivins/thermostat/issues/1#issuecomment-7595359999).
The bench plan is [bench-plan.md](bench-plan.md).

**The baseline is bench-only.** Nothing here authorises connecting anything to
the Mercer Island furnace, the Sun Peaks zone controller, or any energised
equipment.

**What changed in v3 (lead ruling):**

- **Active Y1 chopping is omitted** from the first bench design (rev A). No
  parts are populated and there is no firmware path. It is kept only as deferred
  task DF-1 (§4.1).
- **The rev A logic rail comes from isolated DC injection.** The harvest and
  C-mode front ends are measured subcircuits. Rev A makes no claim that the board
  starts itself when unpowered. Cold start is deferred to a later revision
  (DF-2, §7.6).
- **One fault matrix** (§8.5) replaces the v2 fault table and read-back rules.
  Firmware aligns control-spec §5 to it.
- **One power-state and admission table** (§7.4) covers calls, bursts, OTA,
  commissioning, protective stop and C loss.

Every number is tagged:

- **[datasheet]**: from a cited primary source, under the conditions stated
  there.
- **[calculated]**: derived here from tagged inputs. The formula or inputs are
  shown.
- **[estimate]**: engineering judgement with no source. It must be replaced by a
  measurement.
- **[assumption]**: an unconfirmed fact about Stefan's equipment.
- **[design limit]**: a value this design chooses and must meet. It is a
  requirement, not a fact.

Calculations are not measurements. Nothing here shows the design is safe for
any equipment. Endurance and energy figures are **estimates for sizing**. They
are not acceptance limits (review finding 3).

## 0. Response to review findings

Delta review 7595342773. "Rev A" is the first bench prototype.

| # | Finding | Status | What changed |
|---|---|---|---|
| 11 | Chop limiter does not enforce the spec | **Fixed by removal (lead ruling)** | Chopping is omitted from rev A: no parts, no firmware path, no budget credit. Bench tests A1–A6 and T-F10 are removed from the plan. §4.1 keeps DF-1 as a future task with the reviewer's requirements: a non-extendable interruption bound (not a retriggerable one-shot), a rate limit enforced independently of the comparator and MCU, duty that counts actual terminal interruption plus reclose, a defined fault cutoff, and clamp energy based on the qualified fixture's measured envelope. |
| 12 | Master trip and proof test disagree | **Fixed (contract); bench proof pending** | One fault matrix (§8.5) giving, per trip: source, observable signal and threshold, deadline, latch, re-arm authority, proof test and the response to absent or ambiguous feedback. New hardware mechanisms: (a) the master closes only while some channel is enabled, so a single shorted channel switch cannot sustain an uncommanded call; (b) a **pre-close test** with the master open (§8.4) detects a shorted master or channel switch *before* any call, with no current above the no-call limit; (c) a hardware **mismatch trip** while the master is closed; (d) a redundant interlock in a separate logic package; (e) a bus overcurrent trip; (f) detector self-test. Normal operation has **zero overlap**. One single-fault case, a short that starts mid-call, has a **bounded overlap of ≤ 25 ms, once, then latched** (§8.6). No credit is taken for a fuse clearing a stuck call into a normal load. An absent or unconfigured G is excluded by a present mask and never reads as a short. |
| 13 | Power path, startup and reserve inconsistent | **Fixed for rev A; self-start deferred** | Rev A: the logic rail comes from isolated DC (FX-DC). The power-path subcircuit (front ends, store, regulator) drives a programmable load, and firmware reads the store voltage to exercise admission (§7.5). Rev A makes no self-start claim; DF-2 lists what a dark-start design must define. The master drive is now budgeted: Y1 + G + master on TPSI3050 is **33.2 mW** rail (the lead's 32.9 mW plus 0.25 mW for the 1 s control tick). Endurance is recomputed in §4.2. Bands and parasitics are in §7.3. The single power-state and admission table (§7.4) covers empty store, C commissioning, protective stop, C loss, hysteresis, call/burst/OTA admission and the OTA decision. There is no autonomous cooling recharge cycling. |
| 16 | Fixture and safety evidence | **Fixed (plan); bench pending** | FX-E is referenced to the explicit source common **SRC-COM** (bench §3.3). The no-call limit falls from 15 µA to **8 µA rms**, to be consistent with E4 / 3.6 V at ≤ 50 % (§2.5). It has a whole-path leakage allocation. The read-back and R–C senses rise to ≥ 10 MΩ. Instrument uncertainty must be ≤ ±0.8 µA via a shunt method with a reference check; the current probe is used only at ≥ 10 mA. The sustained fault-current limit is **I_SUS = 1.0 A rms** at the bench source, with path ratings ≥ 1.5 A. The first-power limiter (120 Ω) bounds a short to 0.25 A and 7.5 W. The 0.5 A harness fuses are removed. The 10 A surge qualification moves to a separately reviewed fixture. Tests separate DUT-preventable faults, externally asserted conditions and installer-detectable miswires (bench §7). C2/C3 are marked **planned, not demonstrated** (§9.4). |
| 2 | Active Y1 and fallback (rest) | **Fixed** | Chopping is deferred (11). The cooling fallback runs on the store under the §7.4 admission rules, with no harvest credit. T_max and the retained features remain Stefan's decision. They are not a Gate 2 prerequisite while no-C use is on hold. |
| 3 | Store (rest) | **Fixed** | Master drive budgeted, wakes reconciled with the 1 s control loop and TPS3430 window (§5.2). Rail vs store energy and the band assigned to each load are in §7.3. Endurance figures are estimates only. The 50 F candidate is kept. No lithium. |
| 4 | Interlock and diagnostics (rest) | **Fixed (contract)** | Fault matrix §8.5. The proof test of the master is the pre-close signature with the master commanded open, not the voltage across channels. Fault tests are aligned to it (bench §7). |
| 5 | C-wire (rest) | **Fixed (contract)** | Rev A has no unpowered start. C loss is now one state, **store-only**, with the same admission rules as steal mode. The steal path stays physically disabled by the exclusive link, so there is no steal fallback. A miswire with a falsely attested link can still make a call. Gate 6 must keep qualified verification before enable (§9). |
| 10 | Gate criteria and bench (rest) | **Fixed (plan)** | Fixture and measurement contradictions corrected (16). Fault-test pass criteria now equal the §8.5 deadlines. Operator and exact instruments remain TBD until authorisation. |
| 1, 8 | Closed / power part of 8 | **No change needed**; 8 refreshed | §5 numbers are refreshed for the 1 s loop, the master drive and the BLE call-time reads. Scheduler and HA timing belong to firmware (F15). |

Declined: none. Every site fact stays open (§12).

## 1. Summary and verdict

| Profile | Verdict |
|---|---|
| **Sun Peaks, C-wire mode** (demand signal, Rh/C/W1/Y1) | **Feasible with constraints.** Nothing is harvested. Before the C budget is adopted we need the installer-verified common, the transformer VA and the zone-controller input data (§9). |
| **Mercer Island, no C** (direct equipment, Rh/W1/Y1/G) | **Not yet shown feasible.** Requires (a) MI Y1 to be a coil load whose idle harvest passes bench H1–H3, and (b) Stefan to accept a maximum continuous cooling-call duration the store can carry (§4.2). Active Y1 harvest is no longer a path to (b) in the first design (DF-1). With TPSI3050 drives, cooling from a full store lasts about **1.25 h control-only** (§4.2). A practical no-C cooling design therefore also needs the low-power gate drive (DF-3) or a §4.3 scope option. |
| **Rev A bench prototype** | **Feasible as a bench design** once this contract and the bench plan pass delta review. The logic is DC-injected, the front ends are measured subcircuits, there is no chopping and no self-start. Rev A proves the switch block, the fault matrix, the no-call limit, the front-end delivered power and the store bands. It does not prove no-C operation. |

One board design carries both profiles. Features that are not qualified are
locked out in hardware, not only disabled in firmware.

## 2. Interface contract per profile

### 2.1 Load classes

| Class | Meaning | Harvest allowed | Chopping allowed |
|---|---|---|---|
| **C (coil)** | A 24 VAC relay or contactor coil driven directly by the call wire, with nothing electronic in between | idle only, after bench qualification of a representative coil (bench H1–H3) **and** qualified site signoff | **none** (DF-1 deferred) |
| **E (electronic input)** | Opto, resistor or MCU-sampled input on a furnace board, zone controller, ECM or other controller | **never** | never |
| **U (unknown)** | Not yet classified | treated as E | never |

Every terminal starts as U. Classification is an installer or commissioning
record with evidence: a label photo, the board model and its documentation, or
a measurement. The thermostat never infers it.

### 2.2 Bounded bench substitutes

These represent each class on the bench. They bound the qualification; they do
not prove that Stefan's equipment behaves the same way.

| ID | Substitute | Why | Known data |
|---|---|---|---|
| FX-C1 | Schneider Electric (Square D) **8910DPA32V14** definite-purpose contactor, 2-pole, 30 A, 24 VAC 50/60 Hz coil [datasheet: S13 listing] | typical condenser contactor | Coil VA, pickup and dropout **not published in an accessible source**. Measured on the bench. |
| FX-C2 | Omron **G7L-2A-TUB AC24** power relay | mid-size coil, lowest published must-release (15 %) | 71 mA rated, must operate ≤ 75 %, must release ≥ 15 %, at 23 °C [datasheet: S10] |
| FX-C3 | Omron **G2R-1A AC24** relay | small, high-impedance coil, like a fan/blower relay | 37.5 mA at 60 Hz, ≈ 0.9 VA, must operate ≤ 80 %, must release ≥ 30 %, at 23 °C [datasheet: S14] |
| FX-E1…E4 | Electronic-input simulator, bench §3.3. A series resistance **2.2 kΩ / 10 kΩ / 47 kΩ / 220 kΩ** connected **from the call wire to SRC-COM** (the bench transformer's common secondary lead, the electrical equivalent of a furnace board's C). Detector across the resistor at **3.6 / 7.2 / 12 V rms-equivalent**. Optional 1 µF parallel filter. Fast detector for any excursion above threshold lasting ≥ 10 µs. | bounds opto/resistive inputs from about 11 mA down to about 16 µA pickup (E4 at 3.6 V) | [design limit]. Real boards may be more sensitive than E4. Such a board is outside the qualified envelope and needs its own measurement. |

Datasheet coil figures apply at 23 °C, sinusoidal excitation and the stated
armature state. They do **not** cover non-sinusoidal steal current, hot coils,
or other coils. Every coil limit used for qualification is measured on the
bench.

### 2.3 Profile contracts

| Field | Mercer Island: direct equipment | Sun Peaks: demand signal |
|---|---|---|
| Terminals | Rh, W1, Y1, G; no C [requirements] | Rh, C, W1, Y1; no G [requirements] |
| Transformer | one transformer assumed because there is one R wire [assumption]; VA unknown | VA unknown. Whether R and C come from the same transformer is **unknown** and must be installer-verified (§9). |
| Voltage / frequency | 24 VAC nominal; qualification envelope **20–30 VAC rms, 60 Hz** [design limit; actual unknown] | same |
| Common | none at the thermostat. Harvest current returns through a load. | C terminal, used only after verification (§9) |
| W1 | furnace-board input, class **U → treat as E** [assumption] | zone-controller heat-demand input, class **U → E** |
| Y1 | contactor coil directly **or** a furnace-board pass-through/electronic input: **unknown** [assumption]; class U until classified | zone-controller cool-demand input, class **U → E** |
| G | furnace-board fan input, class **U → E**; furnace board owns blower timing | **absent**: excluded by the present mask (§8.2); fan UI hidden |
| O/B, reversing valve | no O/B wire. The outdoor unit's own default must give cooling on Y alone, as it does today with the Nest [clue, not verified]. No O/B output in v1. | n/a: zone controller and ECO-0600 own the plant [requirements] |
| Compressor protection | thermostat min-off/min-run (firmware); outdoor-unit protection unknown | none at the thermostat; zone/plant controllers arbitrate [requirements] |
| Switching / inrush limits | Measured on the bench. Coil inrush is a few × sealed VA [estimate]. Switch ratings in §8.7. | input current unknown; same switch limits apply until data arrives |
| Harvest | **locked** until Y1 is classified C and passes the bench; then idle Y1 only | **locked permanently** (C mode) |
| Unsupported wiring (locked out) | two transformers (Rc separate from Rh), heat-pump heating, O/B, multi-stage, anything not in this table | anything other than R + C + demand inputs |

Unsupported wiring is refused at commissioning (settings) **and** cannot be
selected in hardware. There is one R feed and no second-transformer mode.

### 2.4 Nest evidence: what it is and isn't

The existing Nest works on these wires without clicking. That suggests some
path on this furnace tolerates a steal current, but we don't know which path or
what current. Its Technical-info power readings (requested from Stefan) are
**clues for planning bench corners, not thresholds**. Nest patents
([S7](#sources)–[S9](#sources)) describe Nest's implementation (8–16 mA idle,
8–10 V bridge, 10–100 µs gaps, about 90/180 mW). They are precedent, not limits.

### 2.5 No-call limit and leakage allocation (corrects v2)

v2 set the limit at 15 µA rms. On FX-E4 (220 kΩ) that produces 3.3 V
[calculated], which is above 50 % of the 3.6 V threshold. The bench criterion is
"induced input voltage ≤ 50 % of the lowest threshold", so on E4 the current must
be ≤ 1.8 V ÷ 220 kΩ = 8.2 µA [calculated].

**No-call limit: ≤ 8 µA rms** total thermostat-induced current into any
terminal that is not calling. It applies at 30 VAC, 60 Hz and 40 °C board
ambient, through every path at once [design limit]. The only exception is
qualified class-C harvest.

| Path into a non-calling terminal | Allocation | How it is met |
|---|---|---|
| Read-back sense strings (channel sense, plus master sense in series when the master is open) | ≤ 3.0 µA | ≥ 10 MΩ total per sense: 30 V ÷ 10 MΩ = 3.0 µA [calculated] |
| Off channel switch (back-to-back MOSFET pair): I_DSS plus C_oss at 60 Hz | ≤ 1.0 µA | Gate 2 part choice. C_oss in series ≤ 50 pF gives 0.57 µA at 30 V [calculated]. I_DSS taken at hot. |
| TVS across the switch: I_R plus junction capacitance | ≤ 2.0 µA | Effective C ≤ 150 pF gives 1.70 µA [calculated]. A 300 pF TVS would use 3.4 µA, so TVS choice is constrained. |
| Locked harvester / C-path off element and R–C sense | ≤ 1.0 µA | R–C sense ≥ 30 MΩ (relevant when a call wire is miswired onto C) |
| Margin | 1.0 µA | |
| **Total** | **≤ 8.0 µA** | bench N2 measures the total. Allocations are budgets, not measurements. |

## 3. Idle harvesting (a call is off, current through its load)

### 3.1 What may be harvested

- **Nothing in the baseline.** The idle-harvest input sits behind a normally-open
  hardware enable. A populated link is needed before it can run. A site board
  fits the link only after Gate 6 signoff.
- **Rev A:** the harvest front end is a measured subcircuit on its own terminal
  pair **HX**. The bench harness wires HX from Rh (upstream of the master) to a
  coil fixture. Its output feeds the power-path subcircuit (§7.5), not the logic
  rail.
- When enabled: **Y1 only, class C only**, never W1/G, never during a Y1 call.
- The hardware limits the steal current, independent of firmware. The limits are
  set by a resistor, not code: **I_rms ≤ 5 mA and I_peak ≤ 8 mA** [design limit,
  provisional until bench H1].
- A harvest overcurrent comparator (> 10 mA peak) opens the harvest enable and
  latches it off. This does not trip calls.

### 3.2 Apparent vs delivered power

The reference harvester is: bridge → linear constant-current limit →
intermediate bus V_b → buck → store. The buck has η = 0.85 [estimate] and is
LM5165-class with 10.5 µA I_Q [datasheet: S21]. V_R is 21.6 V rms (24 V − 10 %)
[assumption]. Current flows only while |v| > V_b + 1.4 V.

| V_b | I_rms in coil | Apparent | Line power into harvester | Delivered to store | Crest factor | Dissipated in limiter |
|---|---|---|---|---|---|---|
| 8 V | 5 mA | 108 mVA | 103 mW | **30 mW** | 1.12 | ≈ 67 mW |
| 12 V | 5 mA | 108 mVA | 104 mW | **43 mW** | 1.19 | ≈ 53 mW |
| 18 V | 5 mA | 108 mVA | 100 mW | **57 mW** | 1.33 | ≈ 33 mW |
| 12 V | 2 mA | 43 mVA | 42 mW | **17 mW** | 1.19 | ≈ 21 mW |
| 12 V | 10 mA | 216 mVA | 207 mW | **86 mW** | 1.19 | ≈ 106 mW |

[calculated: numerical integration over a half-cycle; conduction fraction 0.56–0.80]

The useful fraction (delivered ÷ apparent) is only 0.28–0.53. The rest is heat
inside the enclosure near the temperature sensor.

**Hypotheses, not budget values:**

- **H-I1:** ≥ 30 mW delivered to the store at I_rms ≤ 5 mA through a class-C coil
  at 20 VAC.
- **H-I2:** that current meets the coil criteria in bench §6.1 at all corners.

**Credit rule:** credited idle harvest = 0.8 × the minimum measured delivered
power across bench corners, and only for the classified load [design limit].

### 3.3 Coil behaviour that must be measured

| Effect | Why datasheet ratios don't settle it | Criterion (bench §6.1) |
|---|---|---|
| False pickup from released state | an open-armature AC coil has lower impedance; non-sinusoidal current is not covered | zero pickups at max steal + 10 %, 30 VAC, cold and hot coil |
| Hold-in after release | must-release is given at 23 °C. Indicative steal-current equivalents: G7L ≈ 10.6 mA, G2R ≈ 11.2 mA [calculated, linear impedance, **not warranted**] | steal-induced coil voltage ≤ 50 % of measured must-release (hot, 30 VAC); release ≤ baseline + 20 ms |
| Chatter / hum | partial flux at low line | no contact-monitor bounce events in 1 h at 20 VAC; acoustic ≤ baseline + 3 dB |
| False Y during heat | Y1 idle steal continues while W1 is on | same no-pickup criterion with a W1 call into a second coil |
| Transition | steal current applied just after a call ends | steal inhibited ≥ 2 s after Y1 opens, ramped over ≥ 1 s [design limit] |

## 4. Cooling without harvest; deferred items

### 4.1 DF-1: active Y1 chopping (deferred, not in rev A)

Rev A populates no chopping parts and has no firmware path for it. No budget
credit. It returns only as its own task, with its own review. That task must
meet at least these requirements, taken from delta review finding 11:

1. **A non-extendable interruption bound.** Each interruption ends within
   t_gap,max no matter what the trigger does. A **retriggerable** monostable
   such as the SN74LVC1G123 is not acceptable: TI rates it retriggerable, up to
   100 % duty [datasheet: S18].
2. **A rate limit enforced independently of the comparator and the MCU.** At
   most one interruption per half-cycle, set by a mechanism that a stuck
   comparator or a stuck GPIO cannot defeat, for example a zero-cross-gated
   counter.
3. **Duty counts the real terminal interruption.** That is from the gate-off
   start to the measured reclose at the terminal, including turn-off and reclose
   time. It does not count the nominal gap.
4. **A defined fault cutoff.** Missing bridge rise, a stuck gap, or over-rate
   latches chopping off through a path that does not depend on the chopping
   logic.
5. **Clamp energy from the bounded fixture envelope.** Use the qualified
   fixture's measured peak coil current and the TVS clamp voltage at that
   current, not an assumed 6 VA coil.
6. Class gating (never on E/U), transition inhibits and bench criteria are
   re-derived in that task.

### 4.2 Cooling with no harvest credited (owner policy)

During an MI cooling call, Y1, G and the master are on. There is no idle path
(W1 is class E, locked), so the store carries the whole call. Calls are admitted
by the §7.4 rules. The owner policy parameters are unchanged: T_max, retained
features, minimum starting energy, and a visible stop and recovery. They are
recorded in control-spec.

Ride-through from a full store, no harvest. Calls may use the burst band down to 3.10 V, which is 159.2 − 6.9 = **152.3 J** rail energy (§7.3, §7.4). These are
estimates for sizing, not acceptance limits [calculated: §5 loads; store
leakage at datasheet maximum, 0.58 mW rail-referred]:

| Features kept during the call | Rail load, TPSI3050 drives (rev A) | **Hours, 50 F** | Rail load, custom drive (DF-3, unproven) | Hours, 50 F |
|---|---|---|---|---|
| F0: control only (local sensor, outputs, watchdog, 1 s tick, Y1 + G + **master** drives) | **33.2 mW** | **1.25 h** | 4.05 mW | 9.1 h |
| F1: F0 + BLE timed windows, worst case (4 sensors, 4 s each per 10 min) | 41.4 mW | 1.01 h | 12.3 mW | 3.30 h |
| F2: F1 + Wi-Fi associated + HA traffic, worst case | 55.2 mW | 0.76 h | 26.1 mW | 1.59 h |

The lead's 32.9 mW is 2.3 mW base + 3 × 10.2 mW. The extra 0.25 mW here is the
1 s control tick (§5.2). For a 25 F stack, halve the hours.

**Consequence:** with TPSI3050 drives, no-C cooling lasts about an hour from a
full store. That is the rev A drive (the bench runs on DC injection, so it
doesn't matter there). A no-C product needs DF-3 to pass, or a §4.3 option.

**DF-3, low-power isolated gate drive (deferred).** This is a custom or
alternative drive needing ≤ 0.5 mW per on channel [estimate]. It must have the
same fail-off properties: secondary pull-down with no primary power, and
turn-off ≤ 5 µs. Its own task and bench test.

Recharge of a 50 F burst band at 24 mW credited idle harvest, net of the
2.55 mW base load and leakage, takes about **2.75 h** [calculated], and only if
H-I1 passes. Cooling is never stopped and restarted as a way to recharge
(§7.4).

### 4.3 If the policy is not acceptable: scope options for the lead

If Stefan needs long continuous cooling with full features at MI, no-C
operation does not meet the requirement. Options, none adopted here:

1. Add a C conductor: a spare conductor in the cable, a new cable, or an
   add-a-wire accessory. MI then uses C mode.
2. A separate plug-in 24 VAC transformer used as C, giving an isolated supply at
   the thermostat.
3. A LiFePO4 store (§7.7), with its own safety review.
4. Accept F0/F1 for long calls (Wi-Fi off during cooling) with a documented
   T_max, once DF-3 passes.

## 5. Load budget

### 5.1 Peak and droop

| Item | Value | Tag |
|---|---|---|
| Wi-Fi TX peak (802.11b, 21 dBm) | 340 mA → 1.12 W at 3.3 V | [datasheet: S1 Table 5-7] |
| Panel + backlight during wake | 60 mA | [estimate] |
| Other rail loads at peak | 10 mA | [estimate] |
| **Rail peak** | **410 mA, 1.35 W** | [calculated] |
| Store current at 3.0 V stack (η 0.85) | 0.53 A | [calculated] |
| ESR droop, 50 F 2s2p at end of life (36 mΩ) | 19 mV | [calculated; ESR from S15] |
| Regulator capability needed | ≥ 600 mA at V_in = 3.0 V (≥ 1.5 × peak) | [design limit] |

The TPS63900 is rated "> 400 mA for V_I ≥ 2.0 V, V_O = 3.3 V" [datasheet: S17].
One device is **not enough**. Gate 2 uses two in parallel (the datasheet allows
this) or another part. In rev A this regulator sits in the power-path subcircuit
and drives FX-LOAD (§7.5). The logic rail comes from FX-DC.

### 5.2 Component figures (3.3 V rail)

| Item | Rail figure | Tag |
|---|---|---|
| ESP32-S3 light sleep 240 µA + octal PSRAM 140 µA | 1.25 mW | [datasheet: S1 Table 5-10] |
| **Control tick every 1 s** (control-spec §1: complete loop, read-back latches read and cleared, watchdog kick): 3 ms at 25 mA | **0.25 mW** | [estimate] |
| Sensor read and control evaluation every 10 s: 20 ms at 25 mA | 0.17 mW | [estimate] |
| TPS3430 window watchdog, I_DD max 19 µA | 0.06 mW | [datasheet: S19] |
| Supervisors, interlock logic, ARM latch, read-back comparators and latches | 0.03 mW | [estimate] |
| T/RH, proximity/ALS, touch controller asleep | 0.30 mW | [estimate] |
| Panel controller asleep (backlight off) | 0.20 mW | [estimate] |
| Harvester control (steal mode only) | 0.30 mW | [estimate] |
| **Base, control-only, no outputs on** | **2.55 mW** | [calculated] |
| **TPSI3050 per powered driver**, three-wire mode, lowest power-transfer setting: 3.1 mA at 3.3 V | **10.2 mW** | [datasheet: S16] |
| Custom low-power isolated drive per on channel (DF-3) | ≤ 0.5 mW | [estimate; unproven] |
| Wi-Fi associated, auto light sleep, DTIM3, increment above chip sleep, shielded box | 3.6 mW | [datasheet: S2; calculated] |
| The same on a real home network | ×2 nominal / ×3 worst → 7.2 / 10.8 mW | [estimate] |
| HA protocol traffic (keep-alive, state publish ~1/min, TCP) | 1 nominal / 3 worst mW | [estimate] |
| BLE timed windows, 4 sensors per 10 min: 2 s each (nominal) / 4 s each with Wi-Fi coexistence (worst) | 4.1 / 8.2 mW | [calculated: 93 mA [datasheet: S1 Table 5-8]] |

**Driver power gating.** In three-wire mode the TPSI3050 keeps transferring
power while VDDP is supplied, even with EN low: the datasheet specifies VDDM
sourcing an auxiliary current at EN = 0 V [datasheet: S16, VDDM_IAUX]. An
always-powered driver therefore costs 10.2 mW continuously. The budget assumes
each driver's VDDP is switched on only while its channel is **requested**, with
the master powered whenever any channel is requested. **EN still provides the
fast off.** Removing VDDP is not a turn-off mechanism, because the datasheet's
VDDP-loss turn-off is timeout-based. In rev A, the drivers may stay powered, since
energy comes from FX-DC.

**Watchdog and wakes reconciled.** The TPS3430 is set with CWD open and
SET0 = SET1 = 1: t_WDL 680–920 ms, t_WDU 1360–1840 ms [datasheet: S19
Table 8-3]. The 1 s control tick kicks once per loop, so the kick interval must
stay within 920–1360 ms (1.0 s ± 80 ms jitter allowed). Only the 1 s tick
services the watchdog. The 10 s row is the heavier sensor/control work inside
some ticks. SET0/SET1 are strapped in hardware, never driven by a GPIO, because
SET0 = 1, SET1 = 0 disables the watchdog [datasheet: S19 Table 8-3].

### 5.3 Energy per action (for firmware's scheduler envelope)

| Action | Energy (rail) | Tag |
|---|---|---|
| BLE window set, 4 sensors, nominal (2 s each) | 2.46 J | [calculated: 93 mA × 3.3 V × 8 s] |
| BLE window set, 4 sensors, worst (4 s each) | 4.91 J | [calculated] |
| BLE window sets every 2 min during a call (control-spec proposal) | **20.5 / 40.9 mW** average | [calculated]. In steal mode this alone exceeds the F0 drive budget; the admission rule (§7.4) must count it. |
| BLE reacquisition (70 s continuous scan) | 21.5 J; 1/h = 6.0 mW, 1/2 h = 3.0 mW | [calculated] |
| Screen wake, 30 s at 0.5 W / GLANCE 8 s at 0.3 W (UX §3.4) | 15 J / 2.4 J | [estimate] |
| Minimal frame (Critical tier), 3 s at 0.3 W | ≈ 1 J | [estimate] |
| Wi-Fi reconnect attempt (scan + associate + DHCP) | 0.83 J | [estimate] |
| OTA worst case: 2 MB at 150 mA for 120 s, plus reboot, re-associate and one rollback reboot | ≈ 62 J | [estimate → calculated] |

Firmware owns the scheduler and timing envelope (F15). This table gives only
the energy figures that envelope must sum to.

### 5.4 Per-state averages (steal mode)

| State / scenario | Rail avg | Store-side avg (η 0.8 + 0.72 mW leakage) | Tag |
|---|---|---|---|
| Control only, no output | 2.55 mW | 3.9 mW | [calculated] |
| Heat call (W1 + master, TPSI3050), control only | 23.0 mW | 29.5 mW | [calculated] |
| Cooling call (Y1 + G + master, TPSI3050), control only | 33.2 mW | 42.3 mW | [calculated] |
| Idle day, nominal: Wi-Fi ×2, HA 1, BLE 4.1, reacq 1 per 10 h, 10 wakes | 17.2 mW | 22.2 mW | [calculated] |
| Idle day, worst: Wi-Fi ×3, HA 3, BLE 8.2, reacq 1 per 2 h, 10 wakes | 29.3 mW | 37.3 mW | [calculated] |
| Heavy day, worst: idle worst + 6 h of heat (TPSI3050) + 60 wakes | 43.1 mW | **54.6 mW** | [calculated] |
| Heavy day, worst, custom drive (DF-3) | 38.2 mW | 48.5 mW | [calculated] |
| AP loss, backoff capped at 5 min, BLE worst | 13.5 mW | 17.6 mW | [calculated] |
| AP loss, uncapped 10 s retry | 85 mW | 107 mW | **not allowed** |

A worst-case heavy day needs more than the idle-harvest hypothesis (30 mW). The
power manager therefore sets features from the **measured** harvest and the
store state (§7.4), not from this table.

### 5.5 Dev-kit overhead (bench only, kept separate)

Dev kits add an LDO, a power LED and a USB-UART bridge (a few mA [estimate]).
Bench current figures are taken at the module supply pin, with kit overhead
removed or metered separately. Kit totals are never used as board figures.

### 5.6 C-wire mode

- Input limited to **≤ 100 mA rms, ≤ 2.4 VA apparent per thermostat**
  [design limit]. At PF ≈ 0.55 for a capacitor-input rectifier [estimate] and
  η 0.8, that is **≈ 1.0 W delivered** [calculated].
- That covers an always-on screen (0.5 W), continuous BLE (0.31 W), Wi-Fi DTIM1
  and four powered TPSI3050 drives (41 mW). TX peaks come from the store.
- Before this is adopted we need the transformer VA, the waveform and the **total
  load across all zone thermostats on a shared transformer** (e.g. 6 × 2.4 VA =
  14.4 VA [calculated]) (§9.5).

## 6. BLE reception (energy only)

| Option | Average added (4 sensors) | Status |
|---|---|---|
| A. ESP32-S3 continuous 60 s / 10 min | 30.7 mW [calculated] | C mode only, or acquisition |
| **B. ESP32-S3 phase-tracked windows** | 4.1–8.2 mW [calculated, §5.2] | **Recommended.** Hit rate under Wi-Fi coexistence is unmeasured (bench B3). |
| C. ESP32-H2 coprocessor | 1.3–8.2 mW [calculated; S4] | footprint deferred until there is a measured need |
| D. HA relay with local fallback | ≈ 0 while HA is up [estimate] | cross-check only, not on the control path |

Freshness, reacquisition caps, call-time read rates and fallback belong to
firmware (control-spec, F15). Their energy is in §5.3. In steal mode they are
admitted against the store by §7.4.

## 7. Energy store

### 7.1 Round-1 errors (acknowledged)

10 F from 5.0 to 2.5 V is 93.75 J nominal. With the 0.7 × 0.8 factors it is
52.5 J, which is ≈ 7.3 h at 2 mW, not 8 h. 80 % of 52.5 J is 42 J, below the
45 J claimed for OTA + screen. The round-1 store is withdrawn.

### 7.2 Named cells and worst-case factors

| Parameter | 2s **SCCV40B506SRB** (25 F) | 2s2p **SCCV40B506SRB** (50 F) | 2s **SCCV60B107SRB** (50 F) | Tag |
|---|---|---|---|---|
| Cell | 50 F, 2.7 V, Ø18 × 40 mm | same ×4 | 100 F, 2.7 V, Ø18 × 60 mm | [datasheet: S15] |
| Tolerance | +30 / −10 % | | | [datasheet: S15] |
| End of life (1000 h at 65 °C, rated V) | C ≥ 70 %, ESR ≤ 200 % | | | [datasheet: S15] |
| Cold-temperature capacitance factor | 0.9 | | | [estimate] |
| Worst-case capacitance | 0.567 × C_nom | 28.4 F | 28.4 F | [calculated] |
| ESR DC 10 ms, per cell max | 18 mΩ | 18 mΩ | 14 mΩ | [datasheet: S15] |
| DCL max at 72 h, per cell | 75 µA | 150 µA per string | 260 µA | [datasheet: S15] |
| Leakage power at 4.8 V | 0.36 mW | **0.72 mW** | 1.25 mW | [calculated] |
| Operating V per cell | ≤ 2.4 V (stack 4.8 V), derated from 2.7 V | | | [design limit] |
| Balancing | ALD810025 SAB MOSFET per cell: about 1 µA at 2.5 V, about 0.1 µA at 2.4 V | | | [datasheet: S20] |
| Hard per-cell OVP | shunt clamp per cell rated for the full charge current; trips at 2.6 V/cell and latches the charger off | | | [design limit] |

**Recommendation: 50 F class** (2s2p SCCV40B506SRB unless mechanical fit favours
2s SCCV60B107SRB). hw-mechanical must confirm the space. Availability is
**unverified**.

### 7.3 Bands, rail vs store energy, and which loads use each band

**Rail energy** is E_rail = η × ½ C_wc (V_a² − V_b²), with η = 0.80 [estimate]
and C_wc = 28.35 F. **Store energy** is E_rail ÷ η. Leakage, balancing and
charger/regulator I_Q are drawn from the store directly. They are counted as
0.72 mW store-side, or 0.58 mW rail-equivalent [datasheet max leakage;
others [estimate], measured in bench E2].

| Band | Stack voltage | Rail energy (50 F) | Store energy | Carries |
|---|---|---|---|---|
| Burst band | 4.8 → 3.0 V | **159.2 J** | 199.0 J | admitted calls, screen, Wi-Fi/HA, BLE, OTA |
| of which, minimal-frame reserve | 3.10 → 3.0 V | 6.9 J | 8.6 J | only Critical-tier minimal frames (≈ 1 J each, UX §3.4) |
| Control reserve (protected) | 3.0 → 2.4 V | **36.7 J** (≈ 3.3 h at 2.55 mW + leakage) | 45.9 J | control loop, watchdog, read-back, persisted state. **No calls, no screen, no radio.** |
| Shutdown margin | 2.4 → 2.1 V | 15.3 J | 19.1 J | save state, sleep |
| Hardware trip | < 2.0 V | | | STORE_UVLO clears ARM (§8.5 M3), above the TPS63900 UVLO of 1.73–1.77 V [datasheet: S17] |

The voltage thresholds use worst-case C. With fresh cells (C up to 1.76× C_wc)
the same voltages hold more energy, so the bands stay conservative.

### 7.4 Power states and admission (single table)

V_s is the stack voltage. Each state is entered when V_s **falls below** its
threshold and left upward when V_s **rises above** the threshold + 0.10 V
[design limit]. "Admit" means a new start is allowed. Running activities
continue until the state's stop rule applies. C-mode rows apply while C power is
present.

| State | V_s band (falling entry / rising exit) | Running calls | New call admitted if | Bursts (screen, BLE acq., reconnect) | OTA download / restart | Exit upward |
|---|---|---|---|---|---|---|
| **EMPTY** | < 2.0 V (hardware STORE_UVLO) | forced off by hardware (ARM cleared) | never | none | no / no | Self-powered revs: ≥ 3.3 V, hardware restart detector (DF-2). Rev A: firmware sees ≥ 3.3 V. |
| **SHUTDOWN** | 2.0–2.4 V | already off | never | none | no / no | ≥ 2.5 V → FLOOR |
| **FLOOR** (control reserve) | 2.4–3.0 V | already stopped | never | none (optional LED blink) | no / no | ≥ 3.10 V → CRITICAL |
| **CRITICAL** | 3.0–3.10 V | **protective stop at entry**: all EN low, master open, `F_ENERGY_STOP`; ARM stays set. This protects the minimal-frame reserve. | never | minimal frame only, from its own 6.9 J reserve | no / no | ≥ 3.20 V → REDUCED |
| **REDUCED** | 3.10–4.15 V | continue | rule A | rule B | no / no | ≥ 4.25 V → NORMAL |
| **NORMAL** | ≥ 4.15 V | continue | rule A | rule B | **only with no call or demand active (frost included)** and E_avail ≥ 1.5 × E_OTA,measured (≈ 93 J at the 62 J estimate, i.e. V_s ≈ 4.15 V) | — |
| **C-COMMISSION** | link fitted + settings agree + R–C voltage present | n/a | when V_s ≥ 3.0 V (control reserve full) | rule B until V_s ≥ 3.0 V, then free | no / no | V_s ≥ 3.0 V → C-NORMAL |
| **C-NORMAL** | C present, V_s ≥ 3.0 V | continue | no energy limit (store buffers TX peaks only) | free | download any time; restart only with no call or demand active | C lost → STORE-ONLY |
| **STORE-ONLY** (C lost) | C mode, R–C voltage absent for ≥ 2 s | continue under steal-mode rules with **zero harvest** (the steal path is physically disabled by the C link) | rule A | rule B | no / no | C restored with link and settings agreeing → C-NORMAL. `F_C_LOST` persisted. |
| **PROTECTIVE STOP** (firmware, any mode) | energy stop, `F_G_OPEN`, policy limits | all EN low, master open | per the stop's own rule | per state | per state | per control-spec |
| **TRIP** (hardware, any mode) | any §8.5 hardware trip | ARM cleared: master and all EN low | never until re-arm | per state | no / no | re-arm per §8.5 |

**Rule A, call admission** (steal mode and STORE-ONLY, with no harvest credit;
always the case for cooling):

E_avail(V_s) ≥ (P_call + P_features) × T_commit + E_frame + Σ E_bursts,admitted

- E_avail is the rail energy above 3.0 V (§7.3).
- P_call is the drive plus base (§5.4).
- P_features covers the features the owner policy keeps during the call, including
  call-time BLE reads (§5.3).
- T_commit = max(minimum run, owner T_max) for cooling, and the minimum run for
  heat and frost calls.

Credited idle harvest (once qualified) reduces P by the credit, only for calls
during which that harvest actually runs. A Y1 cooling call has no idle harvest.

Worked thresholds at the TPSI3050 F0 load [calculated]:

| T_commit | V_adm |
|---|---|
| 15 min | 3.43 V |
| 30 min | 3.80 V |
| 1 h | 4.45 V |

At F1 for 30 min, V_adm is 3.97 V.

**Rule B, bursts:** E_avail ≥ 1.5 × E_x,measured + E_commit,running.
E_commit,running is the energy still committed to the running call. Bursts are
mutually exclusive: no OTA during a screen wake or BLE acquisition.

**OTA (one decision, all modes).**

- Steal mode and STORE-ONLY: both download and restart happen only in NORMAL,
  with no call or demand active (frost included), and under the joule rule above.
- A call or demand that starts during a download **pauses** the download. It
  resumes later and is never forced through.
- C-NORMAL: download at any time; restart only with no call or demand active.
- The UX figure "store ≥ 80 %" and control-spec's "download may proceed during a
  call" are replaced by this rule (§11, changes needed).

**No autonomous recharge cycling.** Firmware never ends a call in order to
recharge and then restarts it. A call ends only when it is satisfied, reaches
T_max, or enters CRITICAL, which is a visible protective stop. After that, the call
restarts only through rule A and the min-off timers. More than 2 energy stops in
24 h latches the fault (control-spec §5.4).

**Frost.** Frost heat calls have priority over bursts, but they still need
rule A. In CRITICAL and FLOOR, frost cannot run. That is the store's physical limit, and the
UI must show it.

### 7.5 Rev A power architecture (bench only)

| Domain | Source in rev A | Purpose |
|---|---|---|
| **Logic rail** (ESP32-S3, watchdog, enable chain, read-back logic, gate-driver primaries, display) | **FX-DC**, an isolated bench supply (≥ 1.5 kV isolation, current-limited) | everything that controls outputs runs whatever the store does |
| **Power-path subcircuit (PPS)**: HX harvest front end **or** C front end (exclusive link), charger, store, per-cell OVP, balancing, regulator(s), STORE_UVLO comparator | HX or C from the bench 24 VAC; or **FX-DC2**, an isolated current-limited charge source for energy tests | measured subcircuit. The regulator output drives **FX-LOAD**, a programmable electronic load following the measured rail profiles. It is **not connected** to the logic rail in rev A. |
| Store monitor | divider on V_s into a logic ADC; STORE_UVLO into the trip chain | firmware runs the §7.4 state machine on the real V_s; M3 is exercised |

The reference node between the PPS, the AC-side senses and the logic return is a
**Gate 2 decision**. It is either bonded to the board-side Rh node or isolated
sense comparators are used. Bench §3.4 keeps the DUT DC return as the only scope
reference either way.

### 7.6 DF-2: cold start and self-power (deferred, later revision)

Rev A makes **no** claim that the board starts itself from an empty store in
either mode. A later revision must specify, per mode, a dark-start path that
works with no firmware and no stored settings. It must:

- name the hardware element that enables charging from an empty store in C mode
  (e.g. the C link alone enabling a current-limited C-path charger) and in steal
  mode (the harvest link plus the hardware current limit);
- say how the MCU reaches V_s ≥ 3.3 V (boot buffer or power path), what has the
  authority to enable it, and why that cannot assert a call;
- give a measured cold-start time against a requirement;
- show how the restart detector interacts with the boot buffer.

Fill time at 30 mW for 50 F to 3.3 V is about 2.5 h [calculated]. In C mode at
0.5 W it is about 9 min [calculated].

### 7.7 Inrush and short protection (store side)

- The charger input current is limited in both modes: steal to the §3.1 limit,
  C mode to ≤ 100 mA rms. An empty 50 F stack never acts as an unlimited load.
- A fuse or PTC sits in series with the stack, sized for the 0.53 A peak plus
  margin. Converter output short protection is per the TPS63900 [datasheet: S17].

### 7.8 Lithium option (for the lead, not adopted)

A LiFePO4 cell (for example a 14500-size cell, about 600 mAh at 3.2 V ≈ 6.9 kJ
[calculated; no cell selected]) would carry about 77 h at 25 mW. Its safety
scope must be set by the lead with a competent reviewer:

- an IEC 62133-2 / UL 1642 certified cell;
- a protection IC plus temperature-qualified charging (no charge below about
  0 °C [estimate of typical limits]);
- wall-cavity thermal analysis and fault venting;
- transport and end of life;
- Sun Peaks cold exposure.

Supercapacitors remain the baseline.

## 8. Output switching, interlock, watchdog and diagnostics

### 8.1 Switch block (rev A)

```
Rh ─ F1 ─ R_bus(shunt) ─┬─[ MASTER M ]─┬─ Rh_sw ─┬─[ S_W1 ]─ W1
                        │   TVS_M      │         ├─[ S_Y1 ]─ Y1
                        │   MS sense   │         └─[ S_G  ]─ G
                        │              │           each: TVS_x, CS_x sense
                        └─ HX (rev A harvest front end, upstream of M; own enable)
```

- Each switch is a pair of back-to-back N-MOSFETs (common source) driven by a
  **TPSI3050** (three-wire mode, 3 kV basic isolation, 10 V gate, EN→gate off
  2.4–3 µs [datasheet: S16]), with an **active secondary pull-down** that holds
  the gate off with no primary power. There is a bidirectional TVS **across
  each switch**, the master included.
- **The master conducts only while at least one channel is enabled:**
  EN_M = ARM ∧ PERMIT ∧ (EN_W1 ∨ EN_Y1 ∨ EN_G). With nothing commanded, the master
  is open. A single shorted channel switch, shorted channel TVS or stuck channel
  drive therefore **cannot sustain an uncommanded call**.
- Triacs, latching relays and photoMOS remain rejected. Photovoltaic drive
  (VOM1271) is rejected on power.

### 8.2 Enable chain (hardware)

```
EN_W1 = ARM ∧ PRESENT_W1 ∧ REQ_W1 ∧ ¬REQ_Y1 ∧ DEADTIME_OK(Y1)
EN_Y1 = ARM ∧ PRESENT_Y1 ∧ REQ_Y1 ∧ ¬REQ_W1 ∧ DEADTIME_OK(W1)
EN_G  = ARM ∧ PRESENT_G  ∧ REQ_G
EN_M  = ARM ∧ PERMIT ∧ (EN_W1 ∨ EN_Y1 ∨ EN_G) ∧ ¬TEST
ARM:      set only by a two-pin sequence after self-test; cleared by any TRIP (§8.5).
PRESENT:  per-channel mask register, writable only while ARM is clear; read back every tick.
DEADTIME_OK(x): EN_x low continuously for ≥ t_bbm = 50 ms (RC timer) [design limit].
PERMIT:   latched true by a passing pre-close test (§8.4), cleared when EN_M falls.
TEST:     self-test mode; blocks the master so the enable chain can be exercised with no call.
```

- **Break-before-make.** The dead-time timer starts when EN falls. t_bbm = 50 ms
  is ≥ 10 000 × the ≤ 5 µs turn-off and spans ≥ 3 half-cycles.
- **Absent channels.** A channel with PRESENT = 0 cannot be enabled, and its
  sense is ignored by the trips. An absent or unconfigured G therefore never looks
  like a short. Voltage seen on an absent channel raises a commissioning fault
  (unexpected voltage) and blocks ARM.
- REQ, ARM, WDI and TEST use GPIOs that are **not** in the ESP32-S3 power-up
  glitch list (GPIO1–14, 17 [datasheet: S1 Table 2-2]) and are not strapping
  pins, with pull-downs. ARM needs a sequence, so a single glitch cannot set it.

### 8.3 Watchdog

- **TPS3430**, CWD open, SET0 = SET1 = 1 strapped: lower boundary 680–920 ms,
  upper 1360–1840 ms [datasheet: S19 Table 8-3]. WDO clears ARM (M1).
- WDI is a **plain GPIO toggled only by the 1 s control task**, after a complete
  loop as defined in control-spec §1. LEDC, RMT, MCPWM and the GPIO matrix never
  route to WDI, ARM, REQ or TEST. This is enforced by a build-time check (bench
  W2). The window rejects any periodic signal outside 920–1360 ms. A peripheral
  that happens to fall inside the window is a residual risk covered by the
  build-time check.
- In light sleep, REQ levels are held (GPIO hold). The timer wakes the MCU each
  tick. A missed wake leads to WDO and outputs off.

### 8.4 Read-back and the pre-close test

**Senses.**

- **MS** across the master, and **CS_x** across each channel switch. Each is a
  ≥ 10 MΩ string (§2.5) into a pair of comparators, one per polarity, with
  threshold V_th ≈ 15 % of the 20 VAC minimum peak [design limit].
- Each comparator output feeds a **"seen" detector**. SEEN_x+ / SEEN_x− are true if
  an excursion of that polarity occurred within the last **t_seen = 20 ms**
  (1.2 cycles at 60 Hz) [design limit].
- Each sense has a **self-test clamp** that forces its comparator input to zero.
  SEEN must fall within t_seen. This detects a detector stuck high.

**Pre-close test (PCT).** The master is open and all channels are off. The PCT
runs before **every** master close and at boot, and takes ≤ 40 ms. It needs no
current above the no-call limit, because only the sense strings conduct.

With the master open, Rh_sw sits at a divider point between MS and the CS
strings of the present channels, whose loads return to the transformer.

| PCT signature (both polarities unless stated) | Meaning | PERMIT | Response |
|---|---|---|---|
| MS seen, **every** present CS seen | healthy; AC present; master open; channel switches open; loads connected | **granted** | master may close for the requested channel |
| MS seen, a present CS **not** seen, or seen in one polarity only | that channel's switch or TVS shorted (full or half-wave), **or** its load or wire is open; the two cannot be distinguished | denied | latched channel fault `F_STUCK_ON_x` (conservative); no call on any channel until resolved (§8.5 M5) |
| MS **not** seen, present CS seen | master shorted (Rh_sw = Rh) | denied | latched `F_MASTER_SHORT`; ARM refused |
| nothing seen | no AC at the thermostat, or every load open | denied | **not a fault.** State "waiting for 24 VAC"; retry every tick. In C mode, R–C seen with nothing else seen → all loads open → fault. |
| self-test clamp does not clear SEEN | detector stuck high | denied | latched `F_READBACK_HW`; ARM refused |

**Call state, electrically** (firmware maps this to the shared state map, F14):

| Commanded | Sense on that channel (master closed) | AC reference | State |
|---|---|---|---|
| on | not seen | yes: another present, **off** channel shows SEEN, or R–C sense in C mode | **confirmed on** (the switch conducts; the load's response is not known) |
| on | not seen | no | **unknown**. Only possible if every present channel is on, which the W1/Y1 interlock prevents whenever both are present. |
| on | seen (either polarity) after blanking | — | **not conducting** → M7 trip |
| off | seen (both polarities) | — | **confirmed off** |
| off, master closed | not seen, or one polarity | — | **uncommanded conduction** → M6 trip |
| off, master open | per PCT | — | per PCT |

Read-back proves only the thermostat's switch state. It cannot see load current
or whether the equipment runs.

### 8.5 Fault matrix (single source; control-spec §5 aligns to it)

TRIP = hardware clears ARM, which drives EN_M and every EN_x low. Each trip
source also sets a bit in a hardware fault register that firmware reads and
persists.

Re-arm authority:

- **AUTO:** firmware, after the condition clears and a PCT passes.
- **ACK:** the user or installer acknowledges, on the device or through an HA
  button the installer enabled, and a PCT passes.
- **INSTALLER:** service-menu action only.

Every re-arm applies the boot min-off timers.

| ID | Fault / trigger | Trip source | Observable and threshold | Deadline (fault → master and channels off) | Latch | Re-arm | Proof test (bench) | Absent or ambiguous feedback |
|---|---|---|---|---|---|---|---|---|
| **M1** | MCU hang, wrong task feeding, PWM on WDI | HW: TPS3430 WDO | no valid WDI edge inside 920–1360 ms | ≤ 1.84 s after the last valid kick, + ≤ 10 µs to gates off [datasheet: S19; design limit] | ARM cleared, held after WDO releases | AUTO after reboot and self-test; counts toward `F_REBOOT_LOOP` | W1, W2; boot self-test misses one kick and checks that ARM clears (W5) | WDO state unreadable → ARM refused |
| **M2** | Logic-rail brown-out / POR | HW: rail supervisor | V_3V3 < V_th(supervisor) | ≤ 50 µs [design limit] | ARM powers up cleared | AUTO (boot) | W3 | — |
| **M3** | Store empty (steal / store-only) | HW: STORE_UVLO comparator | V_s < 2.0 V | ≤ 50 µs | ARM cleared | AUTO at V_s ≥ 3.3 V and §7.4 | E7, T-F11 | store monitor reads implausibly → treat as EMPTY |
| **M4** | Primary interlock logic fails (W1 and Y1 enables both high) | HW: redundant AND in a **separate package** on the driver EN inputs | EN_W1 ∧ EN_Y1 for > 1 µs | ≤ 20 µs from both EN high to gates off [design limit]; bench shows 0 simultaneous conduction | ARM cleared; `F_INTERLOCK` → safe mode | INSTALLER | T-F3 | — |
| **M5** | Shorted channel switch / TVS / stuck channel drive, or open load, **before** a call | HW: PCT gates PERMIT | PCT signatures (§8.4) | master never closes: **zero call, zero overlap** | channel fault latched (firmware); PERMIT denied | ACK + PCT pass; a 2nd in 24 h → INSTALLER | T-F4a, T-F5a, T-F7a, T-F8 | open load and short are indistinguishable → treat as short |
| **M5b** | Shorted master, master TVS or master drive stuck | HW: PCT | MS not seen while CS seen | master already conducting, but no channel is enabled → no call | `F_MASTER_SHORT` latched, ARM refused | INSTALLER | T-F6 | — |
| **M6** | Uncommanded conduction **during** another call (a channel shorts mid-call) | HW: mismatch detector | master closed > 25 ms, EN_x low, PRESENT_x, and SEEN_x+ ∧ SEEN_x− not both true | ≤ t_seen + 1 ms + gate off ≈ **≤ 25 ms** [design limit] | TRIP | firmware classifies by PCT once the master is open: short signature → `F_STUCK_ON_x`, ACK (2nd in 24 h INSTALLER); healthy → `F_AC_INTERRUPT`, AUTO ≤ 3 per 24 h, then ACK; nothing seen → wait for AC | T-F5b, T-F7b | AC loss mid-call looks the same at first; the post-trip PCT resolves it |
| **M7** | Commanded channel not conducting (open drive, open FET, half-wave) | HW: mismatch detector | master closed > 25 ms, EN_x high, and SEEN_x+ ∨ SEEN_x− | ≤ 25 ms | TRIP; `F_NO_RESPONSE_x` latched | ACK | T-F12 | stuck-high detector also lands here: the self-test clamp distinguishes it (`F_READBACK_HW`) |
| **M8** | Overcurrent: short at a terminal, C wire on a call terminal, transformer fault | HW: bus shunt comparator | \|I_bus\| > 5 A peak [design limit; above the ≤ 3.5 A peak inrush allowance] | ≤ 10 µs | TRIP | INSTALLER | T-F9 (test-current injection into the comparator, not a real short) | — |
| **M9** | Switch-block overtemperature | HW: NTC comparator | > 100 °C [design limit] | ≤ 1 s | TRIP | ACK below 70 °C | TH1 (threshold injection) | NTC open reads hot → trip (fail-safe) |
| **M10** | Dead-time timer shorted or too short | FW self-test in TEST mode (master blocked) | time from EN_W1 fall to EN_Y1 rise < 45 ms | detected at boot and daily; no call is made during the test | ARM refused | INSTALLER | T-F4b | — |
| **M11** | Watchdog IC stuck "OK" | FW boot self-test | deliberately late kick does not produce WDO | at boot | ARM refused | INSTALLER | T-F2 | — |
| **M12** | PRESENT register differs from the installer configuration | FW every tick | readback ≠ config | ≤ 1 s | safe mode | INSTALLER | T-F13c | — |
| **M13** | Harvest overcurrent / harvest enable shorted | HW: harvest comparator | > 10 mA peak | ≤ 1 ms, harvest only; calls not tripped | harvest locked off | INSTALLER | H-F1 | — |
| **M14** | TVS open | none in service | — | — (latent) | — | — | T-F10 (TVS removed: overshoot ≤ 0.8 × V_DS or stop) | Residual. The MOSFET avalanche rating is the second line. |

**No fuse credit.** No row relies on F1 clearing. A shorted TVS into a normal coil
is M5/M6, not a fuse event. F1 protects wiring against M8-class currents only.

### 8.6 Overlap: normal vs single fault (reconciles v2)

v2 allowed "≤ 1 half-cycle" of overlap in T-F3. That was inconsistent with its own
full-cycle diagnosis. The bounds are now:

| Case | W1+Y1 overlap at the terminals | Basis |
|---|---|---|
| Normal operation, any command sequence | **0** | hardware mutual exclusion + t_bbm ≥ 50 ms ≫ turn-off ≤ 5 µs |
| Single fault present before the call (shorted W1 or Y1 switch, TVS or drive) | **0** | M5: the master never closes |
| Primary interlock logic fails | **0 conduction expected**; gates both high for ≤ 20 µs | M4 |
| Single fault that starts **during** a call | **≤ 25 ms, once**, then latched | M6 |
| Two independent faults (e.g. shorted master + shorted channel, or shorted channel + detector stuck high) | not bounded | outside the single-fault contract; the boot/PCT self-tests reduce latency |

`requirements.md` should state the single-fault allowance (≤ 25 ms, once,
latched) explicitly (§11).

### 8.7 Ratings to verify

- **Voltage:** MOSFET V_DS ≥ 100 V. TVS stand-off ≥ 45 V (above the 42 V peak at
  30 VAC + 10 %). Worst clamp voltage at the measured peak current is
  ≤ 0.8 × V_DS.
- **Leakage:** TVS and MOSFET choices must fit the §2.5 allocation.
- **SOA:** turn-off of coil inrush current (≤ 3.5 A peak allowance, to be
  measured on FX-C1) into the TVS, within the MOSFET SOA and avalanche rating.
- **Surge:** ≥ 10 A for one cycle is a **datasheet/SOA verification** at Gate 2.
  A surge test needs a separately reviewed fixture and is not in rev A bench work.
- **Fuse coordination:** F1 pre-arcing I²t ≥ 2 × the measured FX-C1 inrush I²t,
  and below the MOSFET I²t at the prospective fault current (unknown; 40 VA
  class ≈ 5–10 A [estimate]). F1 protects wiring. No containment relies on it.

## 9. C-wire mode

### 9.1 Prerequisites (installer-verified, not sensed)

1. The installer verifies at the equipment that the wire on C is the common of
   the **same transformer** as R.
2. The installer fits the **C-mode link**. It closes the C-path enable and opens
   the steal-path enable in one changeover.
3. The installer confirms "C wire verified" in settings. Settings and link must
   agree.

The UI shows **"C wire: installer-verified"**, never "C detected". A miswire
with a falsely attested link can still make a call. **Gate 6 must keep a
qualified verification before C mode is first enabled on site.**

### 9.2 Corroborative sensing only

- The R–C voltage is sensed through ≥ 30 MΩ (≤ 1 µA at 30 V) [design limit,
  §2.5].
- No active probing, no stepped load, no automatic boost. Voltage presence only
  flags inconsistencies and provides the AC reference (§8.4).

### 9.3 Path isolation

- Each source path has its own series default-off element. The link makes them
  hardware-exclusive. Without power, both are off apart from the sense.
- Debug supplies and USB connect only through isolation (bench §3.4).
- The C-path current is limited to ≤ 100 mA rms by hardware.

### 9.4 Behaviour table

| Situation | Behaviour |
|---|---|
| Link fitted, settings agree, R–C voltage present | C-COMMISSION → C-NORMAL (§7.4) |
| Link fitted, no R–C voltage at boot | "C wire verified but no power": STORE-ONLY rules; no stealing |
| No link, voltage seen on C | "Voltage on C terminal (C not configured)": not used |
| Link and settings disagree | ARM refused; commissioning fault |
| C lost during operation | **STORE-ONLY** (§7.4): running calls continue under rule A with zero harvest, protective stop at CRITICAL, `F_C_LOST` persisted, HA reporting while the state allows. No steal fallback: the link disables the steal path. |
| C restored | C-NORMAL only if link and settings still agree |
| R–C short | C-path PTC; fault |
| Miswire: call wire on C, link fitted (wrong attestation) | **Residual risk.** The C path draws up to 100 mA through that load and may assert a call. Bench C3 is **planned, not demonstrated**: it will document the effect on fixtures. |
| Miswire: call wire on C, no link | Only the ≤ 1 µA R–C sense flows, within the no-call limit. Bench C2 is **planned, not demonstrated**. |

### 9.5 Before adopting the C budget

Transformer VA and waveform at Sun Peaks; thermostats per transformer;
zone-controller input current; per-cell charge limit at the 100 mA input;
enclosure heating at 1 W delivered.

## 10. Risks (summary)

| Risk | Section |
|---|---|
| False call on an electronic input (leakage, senses) | §2.5, §8.4; bench §6.2 |
| Contactor fails to release / hold-in | §3.3; bench §6.1 |
| W1/Y1 overlap | §8.2, §8.6; bench §6.3, §7 |
| Shorted switch, TVS or drive | §8.5; bench §7 |
| Store exhaustion during cooling | §4.2, §7.4; bench §6.5 |
| C-mode miswire call | §9.4; bench §6.7 |
| Self-heating near the sensor | §3.2, §5.6; bench §6.8 |
| Double faults outside the single-fault contract | §8.6 |
| Patent exposure (Nest power-stealing patents) | personal one-off build; IP review if distributed (not legal advice) |

## 11. Constraints for the architecture (v3) and changes other documents need

Constraints (replace the v2 list):

1. Harvest is locked by default in hardware. W1/G are never harvested. Y1 idle
   harvest only on a class-C load after bench qualification and site signoff.
   Credit = 0.8 × the worst measured delivered power.
2. Steal current is limited by hardware: I_rms ≤ 5 mA, I_pk ≤ 8 mA
   (provisional); transition inhibits; a harvest overcurrent latch.
3. **No active chopping in the first design** (DF-1 deferred).
4. Cooling without harvest follows the owner policy and §7.4 rule A. No silent
   or autonomous recharge cycling.
5. Store: 50 F class supercap stack, ≤ 2.4 V/cell, per-cell OVP, SAB balancing.
   Bands per §7.3. No lithium unless the lead opens §7.8.
6. Regulator ≥ 600 mA at 3.0 V input.
7. Switching: back-to-back MOSFETs with TPSI3050 drive (rev A) and active
   secondary pull-down. A TVS across every switch. A **master that conducts only
   while a channel is enabled**. F1 protects wiring; no containment relies on it.
8. Hardware enable chain: ARM, PRESENT mask, PERMIT from the pre-close test,
   mutual exclusion, t_bbm ≥ 50 ms, TEST mode, a redundant interlock in a separate
   package, window watchdog (TPS3430, 920–1360 ms kicks) fed only by the 1 s
   task, glitch-safe pins.
9. Read-back: polarity-resolved, ≥ 10 MΩ, SEEN window 20 ms, self-test clamp,
   hardware mismatch trips. Call states are confirmed on / unknown / confirmed
   off / uncommanded per §8.4.
10. **No-call limit ≤ 8 µA rms** per §2.5 (was 15 µA).
11. C mode: installer verification + link + settings. Voltage is corroborative
    only (≥ 30 MΩ sense). C loss → STORE-ONLY. No steal fallback.
12. Power states and admission per §7.4, including the single OTA rule.
13. BLE: ESP32-S3 phase-tracked windows; call-time reads are admitted against
    the store.
14. The low-power gate drive (DF-3) is a prerequisite for a no-C product, not for
    rev A.
15. Debug isolation: USB/debug only through an isolator when 24 VAC is
    connected.
16. Thermal: limiter and C-mode losses are budgeted against the sensor (bench
    §6.8).
17. **Rev A:** logic from FX-DC, front ends as measured subcircuits, no
    self-start claim (DF-2).

Changes other documents need (not edited here; lead and firmware own them):

| Document | Change |
|---|---|
| `architecture.md` Power | Item 2: chopping omitted (DF-1). Item 3: cooling endurance with TPSI3050 ≈ 1.25 h (F0), custom drive DF-3. Item 4: "cold-start power path" → DF-2, rev A DC injection. Item 6: "OTA only with store ≥ 80 %" → §7.4 OTA rule. |
| `architecture.md` Switching | "Mismatch opens the master and latches the channel" → §8.5 matrix; master conducts only while a channel is enabled; PCT; no-call limit 8 µA; senses ≥ 10 MΩ. |
| `requirements.md` | Add the single-fault overlap allowance (≤ 25 ms, once, latched) and the 8 µA no-call limit. |
| `control-spec.md` §5.2 | `F_STUCK_ON`: hardware trips (M5/M6), master open; "cannot stop it" no longer applies to a single fault. `F_NO_RESPONSE`: hardware trip M7, latched, ACK; not "keep commanding". `F_READBACK_INCONCLUSIVE` → the "unknown" state of §8.4. Add `F_MASTER_SHORT`, `F_AC_INTERRUPT`, `F_READBACK_HW`, `F_C_LOST`. Re-arm authority per §8.5. |
| `control-spec.md` §5.4, §5.6 | Energy tiers and thresholds per §7.4. OTA download not during a call in steal mode / STORE-ONLY. C loss → STORE-ONLY (not "a power loss"). |
| `control-spec.md` §1, §6 | 1 s tick is the only watchdog feeder (window 920–1360 ms). 2-min BLE reads during a call cost 20–41 mW and need rule A. |
| `ux-direction.md` §3.4, §3.6 | Tier thresholds per §7.4. OTA download rule replaces "store ≥ 80 %". C-loss text: no steal fallback; "running on reserve power" = STORE-ONLY. "Calling" = confirmed on per §8.4, with an "unknown" presentation. |

## 12. Unresolved electrical assumptions and owner decisions

Site facts (Stefan has been asked; none can be closed by analysis):

- MI: Y1 destination; furnace board model and W1/G/Y input type; contactor VA;
  transformer VA; single transformer; Nest model and Technical-info readings
  (clues only); outdoor unit's reversing-valve default.
- Sun Peaks: zone-controller model and input ratings; same-transformer common;
  transformer VA; thermostats per transformer.
- Both: actual R voltage range and frequency.

Owner and lead decisions:

- T_max and the feature row for cooling without harvest (§4.2), or a §4.3 scope
  option.
- Whether a present channel with an open load should block all calls (the
  conservative M5 default) or be removable by the installer.
- Bench operator (Stefan or a person he names); Gate 5 approval for an
  identified revision.

Gate 2 design decisions recorded here: the reference node between the PPS, the
senses and logic (§7.5); exact sense thresholds; the TVS and MOSFET parts within
§2.5 and §8.7.

Unverified: Schneider 8910DPA32V14 coil data; availability of SCC cells,
TPS63900, TPSI3050, TPS3430 and ALD810025.

## Sources

All accessed 2026-12-10.

| ID | Source | Used for |
|---|---|---|
| S1 | Espressif, *ESP32-S3 Series Datasheet* v2.2, Tables 2-2, 5-7, 5-8, 5-10. <https://documentation.espressif.com/esp32-s3_datasheet_en.pdf> | TX 340 mA, BLE RX 93 mA, light sleep 240 µA, PSRAM 140 µA, power-up glitches |
| S2 | Espressif, ESP-IDF v6.1.1 *Low Power Mode in Wi-Fi Scenarios* (ESP32-S3). <https://docs.espressif.com/projects/esp-idf/en/stable/esp32s3/api-guides/low-power-mode/low-power-mode-wifi.html> | DTIM averages |
| S3 | Espressif, *ESP32-C6 Series Datasheet* v1.6. <https://documentation.espressif.com/esp32-c6_datasheet_en.pdf> | BLE RX 71 mA |
| S4 | Espressif, *ESP32-H2 Series Datasheet* v1.3. <https://documentation.espressif.com/esp32-h2_datasheet_en.pdf> | BLE RX 24 mA |
| S5 | Shelly, *BLU H&T* BLE API. <https://shelly-api-docs.shelly.cloud/docs-ble/Devices/BLU/ht> | nominal 1-min adverts |
| S6 | Shelly KB, *Shelly BLU H&T*. <https://kb.shelly.cloud/knowledge-base/shelly-blu-h-t> | model facts |
| S7 | US 8,511,577 B2 (Nest Labs). <https://patents.google.com/patent/US8511577B2/en> | precedent: idle current, gap lengths |
| S8 | US 8,788,103 B2 (Nest Labs). <https://patents.google.com/patent/US8788103B2/en> | precedent |
| S9 | US 9,026,232 B2 (Nest Labs). <https://patents.google.com/patent/US9026232B2/en> | precedent: 100–200 mW typical steal limit |
| S10 | Omron, *G7L* datasheet, Cat. No. J055-E1-15. <https://omronfs.omron.com/en_US/ecb/products/pdf/en-g7l.pdf> | 24 VAC coil 71 mA, ≤ 75 % / ≥ 15 % |
| S11 | Vishay, *VOM1271* Rev. 1.9. <https://www.vishay.com/docs/83469/vom1271.pdf> | photovoltaic driver (rejected) |
| S12 | Shelly, *BLU common features*. <https://shelly-api-docs.shelly.cloud/docs-ble/common> | 6 h info packet |
| S13 | Schneider Electric product page *8910DPA32V14*. <https://www.se.com/us/en/product/8910DPA32V14/> | MPN, 2-pole 30 A, 24 VAC coil (no coil VA) |
| S14 | Omron, *G2R* datasheet, Cat. No. K013-E1-20. <https://omronfs.omron.com/en_US/ecb/products/pdf/en-g2r.pdf> | 24 VAC 37.5 mA, ≤ 80 % / ≥ 30 % |
| S15 | KYOCERA AVX, *SCC Series* TDS-SC-0001 Rev 11. <http://datasheets.kyocera-avx.com/AVX-SCC.pdf> | cell C, tolerance, ESR, DCL, life |
| S16 | TI, *TPSI3050* SLVSGO9C (Aug 2023), §6 Electrical Characteristics (I_VDDP 3.1 mA at EN = 3.3 V; VDDM_IAUX with EN = 0 V), function table. <https://www.ti.com/lit/ds/symlink/tpsi3050.pdf> | drive power, power transfer continues with EN low, EN→gate off 2.4–3 µs |
| S17 | TI, *TPS63900* SLVSET3D (Oct 2020). <https://www.ti.com/lit/ds/symlink/tps63900.pdf> | > 400 mA at V_I ≥ 2.0 V, UVLO, stackable |
| S18 | TI, *SN74LVC1G123* SCES586E (Mar 2024). <https://www.ti.com/lit/ds/symlink/sn74lvc1g123.pdf> | retriggerable monostable (why it was rejected for DF-1) |
| S19 | TI, *TPS3430* SBVS366A (Oct 2021), Table 8-3 Factory-Programmed Watchdog Timing. <https://www.ti.com/lit/ds/symlink/tps3430.pdf> | window 680–920 / 1360–1840 ms; SET0 = 1, SET1 = 0 disables; I_DD |
| S20 | Advanced Linear Devices, *ALD8100xx/ALD9100xx SAB MOSFET family* v2.2. <https://www.aldinc.com/pdf/ALD8100xxFamily.pdf> | ALD810025 balancing |
| S21 | TI, *LM5165* SNVSA47D (Dec 2022). <https://www.ti.com/lit/ds/symlink/lm5165.pdf> | harvester buck candidate, 10.5 µA I_Q |

Not reachable by automated fetch on 2026-12-10: Schneider 8910DP coil data,
Eaton C25, Resideo R8222, Nordic nRF52840 PS.
