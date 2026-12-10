# Power, harvesting and output-switching study (v2)

Status: **Gate 1 rework by hw-electronics, for delta review.** Analysis only. No
CAD, no hardware, no measurements. Task record:
<https://github.com/sslivins/thermostat/issues/1>. Base: `origin/docs/gate1` at
`bdda4d4`. Answers review
[7593972072](https://github.com/sslivins/thermostat/issues/1#issuecomment-7593972072)
findings 1–5, the power part of 8, and 10 (the bench plan is in
[bench-plan.md](bench-plan.md)).

**The baseline is bench-only.** Nothing here authorises connecting anything to
the Mercer Island furnace, the Sun Peaks zone controller, or any energised
equipment.

Every number is tagged:

- **[datasheet]**: from a cited primary source (datasheet, vendor document,
  patent text), under the conditions stated there.
- **[calculated]**: derived here from tagged inputs. The formula or inputs are
  shown.
- **[estimate]**: engineering judgement with no source. It must be replaced by a
  measurement.
- **[assumption]**: an unconfirmed fact about Stefan's equipment.
- **[design limit]**: a value this design chooses and must meet. It is a
  requirement, not a fact.

Calculations are not measurements. Nothing here shows the design is safe for
any equipment.

## 0. Response to review findings

| # | Finding | Status | What changed / why |
|---|---|---|---|
| 1 | Interface and harvest authority | **Fixed (analysis); site facts still open** | Interface contract per profile, with load classes and named, bounded bench substitutes (§2). All harvest paths are **locked out by default in hardware**. W1/G are never harvest sources. Y1 can be harvested only on a load classified as a coil that has passed the bench, and on site only after qualified signoff. The 50 mW and 5–10 mA figures are now hypotheses. VA is separated from delivered watts (108 mVA → about 43 mW at the store, §3.2). G7L numbers are indicative only. Nest figures are precedent only. Pickup/release/chatter/hold-in/false-Y criteria are defined in bench-plan §6. |
| 2 | Active Y1 and cooling fallback | **Fixed (bounds and policy); experimental status kept** | Hardware-bounded gap (one-shot ≤ 100 µs), active gate pull-down independent of the pump clock, minimum on-time, rate cap, transition inhibits, TVS/clamp energy bounds and fail behaviour (§4.1–4.3). Active harvest gets **no budget credit**. The cooling fallback is an explicit owner-approved policy: maximum call duration, retained features, minimum starting energy, a visible stop and recovery (§4.4). Cooling is never cycled silently. If Stefan's required cooling duration cannot be met, the no-C scope must change (§4.5). |
| 3 | Store overstated | **Fixed** | Round-1 arithmetic acknowledged (§7.1). New rail-referred worst-case model with named cells (KYOCERA AVX SCC series), tolerance, aging, ESR, leakage, balancing, per-cell OVP, regulator UVLO, droop, cold start and restart hysteresis (§7). Store re-sized to a **50 F class** stack. Energy bands with a protected control reserve, joule admission and mutually exclusive bursts. OTA reboot/rollback test added. LiFePO4 is presented as a **lead decision** with its safety scope, not adopted (§7.6). |
| 4 | Interlock, watchdog, diagnostics | **Fixed (design contract); bench proof pending** | Replaces "one steered clock". Adds hardware break-before-make with a dead-time timer, a series master cut-off, a window watchdog fed only by a software-toggled GPIO, an ARM latch cleared by watchdog/UVLO/reset, polarity-resolved read-back with stated limits, defined responses to mismatches, a fault table with tests, and a rating-verification list (§8). |
| 5 | C-wire detection | **Fixed** | Stepped-load probe removed. C mode needs an installer-set hardware link plus an attestation in settings. Voltage sensing is corroborative only, ≤ 15 µA. No automatic boost and no automatic fallback to stealing. Source paths are default-off and mutually exclusive. Debug supplies must be isolated. C-loss, replug, ambiguous, short and open behaviour defined. C budget expressed as apparent VA with headroom checks (§9). |
| 8 | Load budget (power part) | **Fixed (estimates); measurements pending** | Peak droop (1.35 W rail peak, §5.1). Per-state average budget including drive, watchdog, panel wake, BLE acquisition/miss storms under Wi-Fi, AP loss and HA traffic. Associated light sleep vs radio-off shedding. Dev-kit overhead separate (§5). The ESP32-H2 footprint is deferred until there is a measured need. BLE reacquisition caps and HA expiry are firmware's (control-spec.md); this study supplies only their energy cost. |
| 10 | Gate criteria and bench | **Fixed** | New [bench-plan.md](bench-plan.md): bench-only scope, operator Stefan or a person he names (TBD), isolation, named fixtures and instruments, corner/fault matrix, pre-power inspection, stop conditions, numeric pass/fail, required logs and waveforms, revision matching, and separation of Gates 2/5/6. |

Declined: none. Partly open: every site fact (§12). They cannot be closed by
analysis.

## 1. Summary and verdict

| Profile | Verdict |
|---|---|
| **Sun Peaks, C-wire mode** (demand signal, Rh/C/W1/Y1) | **Feasible with constraints.** Nothing is harvested. Before the C budget is adopted we need the installer-verified common, the transformer VA and the zone-controller input data (§9). |
| **Mercer Island, no C** (direct equipment, Rh/W1/Y1/G) | **Not yet shown feasible.** Feasibility depends on bench results and site facts not yet available. Two conditions are required: (a) MI Y1 must turn out to be a coil load (not furnace electronics) whose idle harvest passes the bench criteria (bench-plan H1–H3); and (b) Stefan must accept a maximum continuous cooling-call duration that the store can carry (§4.4), *or* active Y1 harvest must pass the bench and later be signed off on site. If (a) fails, or (b) is unacceptable and active harvest fails, the no-C scope must change (§4.5). |

The design keeps both profiles on one board. Unqualified features are locked
out in hardware, not just disabled in firmware.

## 2. Interface contract per profile

### 2.1 Load classes

| Class | Meaning | Harvest allowed | Chopping allowed |
|---|---|---|---|
| **C (coil)** | A 24 VAC relay or contactor coil driven directly by the call wire, with nothing electronic in between | idle only, after bench qualification of a representative coil (bench-plan H1–H3) **and** qualified site signoff | experimental, bench only, no credit |
| **E (electronic input)** | Opto/resistor/MCU-sampled input on a furnace board, zone controller, ECM or other controller | **never** | **never** |
| **U (unknown)** | Not yet classified | treated as E | never |

Every terminal starts as U. Classification is an installer/commissioning record
with evidence (a label photo, the board model and its documentation, or a
measurement). It is not inferred by the thermostat.

### 2.2 Bounded bench substitutes

These represent each class on the bench. They bound the qualification; they do
not prove that Stefan's equipment behaves the same way.

| ID | Substitute | Why | Known data |
|---|---|---|---|
| FX-C1 | Schneider Electric (Square D) **8910DPA32V14** definite-purpose contactor, 2-pole, 30 A, 24 VAC 50/60 Hz coil [datasheet: S13 listing] | typical condenser contactor | Coil VA, pickup and dropout **not published in an accessible source**. Measure on the bench. |
| FX-C2 | Omron **G7L-2A-TUB AC24** power relay | mid-size coil, lowest published must-release (15 %) | 71 mA rated, must operate ≤ 75 %, must release ≥ 15 %, at 23 °C [datasheet: S10] |
| FX-C3 | Omron **G2R-1A AC24** relay | small, high-impedance coil, like a fan/blower relay | 37.5 mA at 60 Hz, ≈ 0.9 VA, must operate ≤ 80 %, must release ≥ 30 %, at 23 °C [datasheet: S14] |
| FX-E1…E4 | Electronic-input simulator (rev-controlled, bench-plan §3.3): bridge + series resistance **2.2 kΩ / 10 kΩ / 47 kΩ / 220 kΩ**, threshold detector at **3.6 / 7.2 / 12 V rms-equivalent**, with optional 1 µF parallel filter, and a fast detector that flags any excursion above threshold lasting ≥ 10 µs | bounds opto/resistive inputs from about 11 mA down to about 0.1 mA at 24 V | [design limit]. Real boards may be more sensitive than E4. Such a board is outside the qualified envelope and needs its own measurement. |

Datasheet coil figures apply at 23 °C, sinusoidal excitation and the stated
armature state. They do **not** cover non-sinusoidal (chopped or rectified)
steal current, hot coils, or other coils. All coil limits used for
qualification are measured on the bench (bench-plan §6).

### 2.3 Profile contracts

| Field | Mercer Island: direct equipment | Sun Peaks: demand signal |
|---|---|---|
| Terminals | Rh, W1, Y1, G; no C [requirements] | Rh, C, W1, Y1; no G [requirements] |
| Transformer | one transformer assumed because there is one R wire [assumption]; VA unknown | VA unknown; whether R and C come from the same transformer is **unknown** and must be installer-verified (§9) |
| Voltage / frequency | 24 VAC nominal; qualification envelope **20–30 VAC rms, 60 Hz** [design limit; actual unknown] | same |
| Common | none at the thermostat. Harvest current returns through a load. | C terminal, used only after verification (§9) |
| W1 | furnace-board input, class **U → treat as E** [assumption] | zone-controller heat-demand input, class **U → E** |
| Y1 | contactor coil directly **or** a furnace-board pass-through/electronic input: **unknown** [assumption]; class U until classified | zone-controller cool-demand input, class **U → E** |
| G | furnace-board fan input, class **U → E**; furnace board owns blower timing | absent; fan UI hidden |
| O/B, reversing valve | no O/B wire. The outdoor unit's own default must give cooling on Y alone, as it does today with the Nest [clue, not verified]. The thermostat has no O/B output in v1. | n/a: zone controller and ECO-0600 own the plant [requirements] |
| Compressor protection | thermostat min-off/min-run (firmware); outdoor-unit protection unknown | none at the thermostat; zone/plant controllers arbitrate [requirements] |
| Arbitration | single zone; furnace board arbitrates the blower | the zone controller decides the pump; ECO-0600 stages heat pumps/boiler. Permitted heat↔cool reversals are a firmware/lead item (control-spec). |
| Switching / inrush limits | to be measured. Coil inrush is a few × sealed VA [estimate]. Switch qualified to ≥ 2 A rms continuous and ≥ 10 A for 1 cycle [design limit, §8.6]. | input current unknown; same switch limits apply until data arrives |
| Harvest | **locked** until Y1 is classified C and passes the bench; then idle-Y1 only | **locked permanently** (C mode) |
| Unsupported wiring (locked out) | two transformers (Rc separate from Rh), heat-pump heating, O/B, multi-stage, any wiring not in this table | anything other than R+C+demand inputs |

Unsupported wiring is refused at commissioning (settings) **and** cannot be
selected by hardware. There is one R feed and one Rc-to-Rh link position, with
no second-transformer mode.

### 2.4 Nest evidence: what it is and isn't

The existing Nest works on these wires without clicking. That suggests some
path on this furnace tolerates a steal current, but we don't know which path or
what current. Its Technical-info power readings (requested from Stefan) are
**clues for planning bench corners, not thresholds**. Nest patents
([S7](#sources)–[S9](#sources)) describe Nest's implementation (8–16 mA idle,
8–10 V bridge, 10–100 µs gaps, about 90/180 mW). They are precedent, not limits
for any piece of equipment.

## 3. Idle harvesting (a call is off, current through its load)

### 3.1 What may be harvested

- **Nothing in the baseline.** The idle-harvest input stage sits behind a
  normally-open hardware enable. A populated link (or DNP resistor) on the
  board is needed before it can run. Bench boards fit the link. A site board
  fits it only after Gate 6 signoff.
- When enabled: **Y1 only, class C only**, never W1/G, never during a Y1 call
  (that would be active harvest, §4).
- The hardware limits the steal current, independent of firmware. Limits are
  set by a resistor, not code: **I_rms ≤ 5 mA and I_peak ≤ 8 mA** [design limit,
  provisional until bench H1].

### 3.2 Apparent vs delivered power (corrects round 1)

Round 1 multiplied V_rms × I_rms and called it power. That product is
**apparent power (VA)**. What can be credited is the DC power delivered into the
store.

Reference harvester for the calculation: bridge → linear constant-current
limit → intermediate bus V_b → buck (η = 0.85 [estimate]; LM5165-class,
10.5 µA I_Q [datasheet: S21]) → store. With
V_R = 21.6 V rms (24 V − 10 %) [assumption], conduction happens only while
|v| > V_b + 1.4 V.

| V_b | I_rms in coil | Apparent | Line power into harvester | Delivered to store | Crest factor | Dissipated in limiter |
|---|---|---|---|---|---|---|
| 8 V | 5 mA | 108 mVA | 103 mW | **30 mW** | 1.12 | ≈ 67 mW |
| 12 V | 5 mA | 108 mVA | 104 mW | **43 mW** | 1.19 | ≈ 53 mW |
| 18 V | 5 mA | 108 mVA | 100 mW | **57 mW** | 1.33 | ≈ 33 mW |
| 12 V | 2 mA | 43 mVA | 42 mW | **17 mW** | 1.19 | ≈ 21 mW |
| 12 V | 10 mA | 216 mVA | 207 mW | **86 mW** | 1.19 | ≈ 106 mW |

[calculated: numerical integration over a half-cycle; conduction fraction 0.56–0.80]

The current is roughly square, so the harvester's own power factor is high
(≈ 0.93–0.96) [calculated]. The useful fraction, delivered ÷ apparent, is only
0.28–0.53. The rest is heat inside the enclosure near the temperature sensor.
A switching front end would waste less but changes the current waveform. Either
way the waveform has to be qualified against the coil.

**Hypotheses, not budget values:**

- **H-I1:** ≥ 30 mW delivered to the store at I_rms ≤ 5 mA through a class-C
  coil at 20 VAC.
- **H-I2:** that current meets the coil criteria in bench-plan §6.1 at all
  corners.

**Credit rule:** credited idle harvest = 0.8 × the minimum measured delivered
power across bench corners, and only for the classified load [design limit].

### 3.3 Coil behaviour that must be measured

| Effect | Why datasheet ratios don't settle it | Criterion (bench-plan §6.1) |
|---|---|---|
| False pickup from released state | an open-armature AC coil has lower impedance and different flux; square or rectified current is not covered | zero pickups at max steal + 10 %, 30 VAC, cold and hot coil |
| Hold-in after release | must-release is given at 23 °C as a percent of rated voltage. Indicative steal-current equivalents: G7L ≈ 10.6 mA, G2R ≈ 11.2 mA [calculated, linear impedance, **not warranted**]. | steal-induced coil voltage ≤ 50 % of the measured must-release voltage (hot coil, 30 VAC); release time ≤ baseline + 20 ms |
| Chatter / hum | partial flux at low line | no contact-monitor bounce events in 1 h at 20 VAC; acoustic ≤ baseline + 3 dB |
| False Y during heat | Y1 idle steal continues while W1 is on (furnace running) | same no-pickup criterion with W1 closed on the bench |
| Transition | a steal current applied just after a call ends | steal inhibited for ≥ 2 s after Y1 opens and ramped up over ≥ 1 s [design limit]; verified on the bench |

Indicative figures are only for choosing bench corners.

## 4. Active Y1 harvesting (chopping) and the cooling fallback

**Status: experimental. No budget credit.** It is allowed only on a class-C
bench fixture. It is never allowed on class E or U.

### 4.1 Bounded mechanism

While the Y1 call is on, the Y1 switch is briefly opened. The coil current is
diverted into the harvester bridge capacitor, then the switch recloses.

| Bound | Value | Enforced by |
|---|---|---|
| Maximum gap | **≤ 100 µs** [design limit; Nest's 10–100 µs is precedent [datasheet: S7], not a limit] | hardware one-shot (SN74LVC1G123-class monostable [datasheet: S18], RC-set), independent of MCU and comparator. Gap ends at whichever comes first: bridge reaches V_hi, or the one-shot expires. |
| Minimum on-time between gaps | ≥ 2 ms [design limit] | second hardware timer; at most one gap per half-cycle at 60 Hz |
| Maximum gap duty | ≤ 1.2 % (100 µs × 120 s⁻¹) [calculated] | follows from the two timers |
| Gate turn-off after a gap starts | ≤ 5 µs [design limit] | **active gate pull-down** on the switch secondary, a dedicated discharge path that does not depend on the pump clock stopping. TPSI3050 shows 2.4–3 µs EN-to-gate off [datasheet: S16]; a custom drive must show the same on the bench. |
| Reclose after gap | ≤ 20 µs [design limit] | drive design; measured |
| Bridge-capacitor rise per gap | ΔV ≈ i·t/C ≈ 3.5 V at 0.354 A peak, 100 µs, 10 µF [calculated; 0.354 A = 6 VA coil [assumption]] | C_bridge sized so V_hi + ΔV < TVS stand-off |
| TVS energy if the bridge path is open (fault) | ≈ 1.6 mJ per gap, ≈ 0.19 W at 120 gaps/s [calculated: 45 V × 0.354 A × 100 µs] | TVS rated for that repetitive dissipation. Bridge-voltage watchdog: if the bridge does not rise within one gap, chopping is disabled and latched off. |
| Current gate | chop only when \|i_coil\| > I_min (shunt-sensed) [design limit] | hardware comparator; no gaps near current zero, where they deliver nothing |

### 4.2 Transition inhibits

- No chopping for ≥ 5 s after the Y1 call starts (the contactor must seal; inrush must decay) [design limit].
- Chopping stops ≥ 50 ms before a commanded release.
- No chopping while any other channel is changing state, during break-before-make dead time, or within 30 s of reset/boot [design limit].
- Chopping is disabled in C mode and on any channel not classified C.

### 4.3 Fail behaviour

| Fault | Bounded outcome | Detection and response |
|---|---|---|
| Comparator stuck "harvest" | gaps limited to ≤ 100 µs and ≤ 120/s by the hardware timers | harvest-rate monitor; chopping latched off and fault logged |
| Gap drive stuck on (switch held open) | the Y1 call drops (fails safe toward no call) | read-back shows Y1 voltage while commanded on → chopping off; Y1 marked faulted and the "Cooling stopped: output fault" state shown |
| One-shot fails long | the min-on timer cannot end it; the master cut-off and fault response apply (§8) | read-back plus bridge voltage |
| No recharge (light load, current near zero) | harvest ≈ 0 | delivered-power monitor < threshold for 60 s → chopping disabled for that call; store policy (§4.4) applies |
| Clamp/TVS overheating | bounded by the duty cap | thermistor near the clamp (bench); chopping off above the limit |
| Electronic input on Y1 | must never be chopped | class gating in hardware (link) and firmware; bench test confirms E-fixtures see no gaps |

### 4.4 Cooling fallback with no harvest credited (owner policy)

During an MI cooling call, Y1 and G are closed and W1 is class E (locked). **No
harvest is credited**, so the store carries the whole call. The fallback is
acceptable only if Stefan approves these four parameters. Firmware implements
them; they are recorded in control-spec.

1. **Maximum continuous cooling-call duration T_max**, within the table below.
2. **Features kept during the call** (one row of the table).
3. **Minimum starting energy:** a call starts only if the store holds
   E(T_max, features) + the control reserve. Otherwise the UI shows **"Cooling
   waiting · charging"**, logged and reported to HA.
4. **Exhaustion and recovery:** at the end of the burst band, firmware ends the
   call explicitly and shows **"Cooling stopped · power"** (logged, HA). The
   compressor min-off then applies. Recharge uses qualified idle Y1 harvest.
   Cooling never restarts silently. The UI says why it is waiting.

Ride-through from a full burst band, no harvest [calculated from §5 and §7
figures; leakage at datasheet maximum]:

| Features kept during the call | Rail load | 25 F stack | **50 F stack (2s2p)** |
|---|---|---|---|
| F0: control only (local sensor, outputs, watchdog, custom low-power drive on Y1+G) | 3.3 mW | 6.1 h | **11.4 h** |
| F1: F0 + BLE timed windows (4 sensors) | 7.4 mW | 2.9 h | **5.5 h** |
| F2: F1 + Wi-Fi associated + HA traffic (worst-case real network) | 25.3 mW | 1.0 h | **2.0 h** |
| F0 with TPSI3050 drivers instead of a custom drive | 22.7 mW | 1.0 h | **1.9 h** |

Recharge of a 50 F burst band at 30 mW credited idle harvest takes ≈ 1.8 h
[calculated], and only if H-I1 passes.

### 4.5 If the policy is not acceptable: scope options for the lead

If Stefan needs unlimited continuous cooling with full features at MI and active
harvest does not qualify, no-C operation does not meet the requirement. Options,
none adopted here:

1. Add a C conductor: a spare conductor in the existing cable, a new cable, or an
   add-a-wire accessory. Then MI uses C mode.
2. A separate plug-in 24 VAC transformer used as C (an isolated supply at the
   thermostat location).
3. A LiFePO4 store (§7.6), with its safety review.
4. Accept F0/F1 for long calls (Wi-Fi off during cooling) with a documented
   T_max.

## 5. Load budget

### 5.1 Peak and droop

| Item | Value | Tag |
|---|---|---|
| Wi-Fi TX peak (802.11b, 21 dBm) | 340 mA → 1.12 W at 3.3 V | [datasheet: S1 Table 5-7] |
| Panel + backlight during wake | 60 mA | [estimate] |
| Other rail loads at peak | 10 mA | [estimate] |
| **Rail peak** | **410 mA, 1.35 W** | [calculated] |
| Store current at 3.0 V stack (η 0.85) | 0.53 A | [calculated] |
| ESR droop, 50 F 2s2p at end of life (2 × 18 mΩ × 200 % ÷ 2 parallel = 36 mΩ) | 19 mV | [calculated; ESR from S15] |
| Regulator capability needed | ≥ 600 mA at V_in = 3.0 V (≥ 1.5 × peak) | [design limit] |

The TPS63900 gives "> 400 mA for V_I ≥ 2.0 V, V_O = 3.3 V" [datasheet: S17]. One
device is **not enough** for 410 mA with margin. Use two stacked (the datasheet
allows parallel devices), or choose another part at Gate 2. Alternatively, make
Wi-Fi TX and backlight mutually exclusive in time. Firmware can't guarantee
that, so the hardware rating governs.

### 5.2 Component figures (3.3 V rail)

| Item | Rail figure | Tag |
|---|---|---|
| ESP32-S3 light sleep 240 µA + octal PSRAM 140 µA | 1.25 mW | [datasheet: S1 Table 5-10] |
| Control wake every 10 s, 20 ms at 25 mA (sensor read, control, watchdog kick) | 0.17 mW | [estimate] |
| TPS3430 window watchdog, I_DD max 19 µA | 0.06 mW | [datasheet: S19] |
| Supervisors, interlock logic, ARM latch | 0.03 mW | [estimate] |
| T/RH, proximity/ALS, touch controller asleep | 0.30 mW | [estimate] |
| Panel controller asleep (backlight off) | 0.20 mW | [estimate] |
| Harvester control (steal mode only) | 0.30 mW | [estimate] |
| **Base, control-only, no outputs on** | **2.3 mW** | [calculated] |
| Gate drive per **on** channel: custom low-power isolated drive | ≤ 0.5 mW | [estimate; unproven, bench item] |
| Gate drive per on channel: TI TPSI3050 at lowest power-transfer setting (3.1 mA at 3.3 V) | 10.2 mW | [datasheet: S16] |
| Wi-Fi associated, auto light sleep, DTIM3, increment above chip sleep, shielded box | 3.6 mW ((1.33 − 0.24) mA × 3.3 V) | [datasheet: S2; calculated] |
| The same on a real home network (broadcast/multicast, beacon misses) | ×2 nominal / ×3 worst → 7.2 / 10.8 mW | [estimate] |
| HA protocol traffic (keep-alive, state publish ~1/min, TCP) | 1 nominal / 3 worst mW | [estimate] |
| BLE timed windows, 4 sensors: 2 s each per 10 min (nominal), 4 s each with Wi-Fi coexistence (worst) | 4.1 / 8.2 mW | [calculated: 93 mA [datasheet: S1 Table 5-8]] |
| BLE reacquisition: 70 s continuous scan | 21.5 J each | [calculated] |
| Screen wake: 30 s at 0.5 W | 15 J each | [estimate] |
| Wi-Fi reconnect attempt (scan + associate + DHCP) | 0.83 J | [estimate] |
| OTA worst case: 2 MB at 150 mA for 120 s, plus reboot, re-associate and one rollback reboot | ≈ 62 J | [estimate → calculated] |

Two Wi-Fi states are distinguished:

- **Associated light sleep:** the radio wakes on DTIM; HA is reachable with
  latency.
- **Radio-off shedding:** Wi-Fi stopped by the power manager; HA shows the
  device unavailable; rejoining costs ≈ 0.83 J + resync.

HA expiry and resync rules belong to firmware (control-spec).

### 5.3 Per-state averages (steal mode, custom drive)

| State / scenario | Rail avg | Store-side avg (η 0.8 + 50 F leakage 0.72 mW) | Notes |
|---|---|---|---|
| Control only, no output | 2.3 mW | 3.6 mW | floor |
| Control only, cooling (Y1+G on) | 3.3 mW | 4.9 mW | F0 |
| Idle day, nominal: Wi-Fi ×2, HA 1, BLE 4.1, reacq 1 per 10 h, 10 wakes | 16.8 mW | 21.8 mW | [calculated] |
| Idle day, worst: Wi-Fi ×3, HA 3, BLE 8.2, reacq 1 per 2 h, 10 wakes | 29.0 mW | 37.0 mW | [calculated] |
| Heavy day, worst: as above + 1 channel + 60 wakes | 38.2 mW | **48.5 mW** | [calculated] |
| Heavy day, worst, TPSI3050 drive | 47.9 mW | 60.6 mW | [calculated] |
| AP loss, backoff capped at 5 min (radio off between tries) | 10.9 mW | 14.4 mW | [calculated] |
| AP loss, uncapped 10 s retry | 85 mW | 107 mW | **not allowed** |
| BLE misses, reacquire every 10 min (uncapped) | +35.8 mW | — | **not allowed**; cap ≤ 1 per 2 h in steal mode [design limit] |

Result: a worst-case heavy day needs about **48 mW** at the store. That is at the
top of the idle-harvest hypothesis (§3.2). The power manager must therefore set
features from the **measured** harvest and the store band (§7.4), not from this
table. Steal mode cannot assume full features.

### 5.4 Dev-kit overhead (bench only, kept separate)

Dev kits add an LDO, power LED and USB-UART bridge (a few mA [estimate]). Bench
current figures must be taken at the module supply pin with the kit overhead
removed or metered separately (bench-plan §5). Kit totals are never used as
board figures.

### 5.5 C-wire mode

- Input limited to **≤ 100 mA rms, ≤ 2.4 VA apparent per thermostat**
  [design limit]. At PF ≈ 0.55 for a capacitor-input rectifier [estimate] and
  η 0.8, that is **≈ 1.0 W delivered** [calculated]. Round 1's "2 W ≈ 85 mA"
  is withdrawn.
- It covers an always-on screen (0.5 W), continuous BLE (0.31 W), Wi-Fi DTIM1
  and TPSI3050 drives. TX peaks come from the store.
- Before this is adopted: transformer VA, waveform and **total load across all
  zone thermostats on a shared transformer** (e.g. 6 × 2.4 VA = 14.4 VA
  [calculated]) must be confirmed (§9.4).

## 6. BLE reception (energy only)

| Option | Average added (4 sensors) | Status |
|---|---|---|
| A. ESP32-S3 continuous 60 s / 10 min | 30.7 mW [calculated] | C mode only, or acquisition |
| **B. ESP32-S3 phase-tracked windows** | 4.1–8.2 mW [calculated, §5.2] | **Recommended.** Hit rate under Wi-Fi coexistence is unmeasured (bench-plan B-tests). |
| C. ESP32-H2 coprocessor | 1.3–8.2 mW [calculated; S4] | **Footprint deferred** until a measured need and a GPIO/RF budget exist (review 8) |
| D. HA relay with local fallback | ≈ 0 while HA is up [estimate] | cross-check only, not on the control path |

Freshness targets, reacquisition caps and fallback to the local sensor belong to
firmware (control-spec). This study supplies only the energy per action (§5.2).

## 7. Energy store

### 7.1 Round-1 errors (acknowledged)

10 F from 5.0 to 2.5 V is 93.75 J nominal. With the 0.7 × 0.8 factors it is
52.5 J, which is ≈ 7.3 h at 2 mW, not 8 h. 80 % of 52.5 J is 42 J, below the
45 J claimed for OTA + screen. The 432 J case needs ≈ 82 F with those factors.
The round-1 store is withdrawn.

### 7.2 Named cells and worst-case factors

| Parameter | 2s **SCCV40B506SRB** (25 F) | 2s2p **SCCV40B506SRB** (50 F) | 2s **SCCV60B107SRB** (50 F) | Tag |
|---|---|---|---|---|
| Cell | 50 F, 2.7 V, Ø18 × 40 mm | same ×4 | 100 F, 2.7 V, Ø18 × 60 mm | [datasheet: S15] |
| Tolerance | +30 / −10 % | | | [datasheet: S15] |
| End of life (1000 h at 65 °C, rated V) | C ≥ 70 %, ESR ≤ 200 % | | | [datasheet: S15] |
| Cold-temperature capacitance factor | 0.9 | | | [estimate] |
| Worst-case capacitance | 0.9 × 0.7 × 0.9 × C_nom = **0.567 × C_nom** | 28.4 F | 28.4 F | [calculated] |
| ESR DC 10 ms, per cell max | 18 mΩ | 18 mΩ | 14 mΩ | [datasheet: S15] |
| DCL max at 72 h, per cell | 75 µA | 150 µA per string | 260 µA | [datasheet: S15] |
| Leakage power at 4.8 V | 0.36 mW | **0.72 mW** | 1.25 mW | [calculated] |
| Operating V per cell | ≤ 2.4 V (stack 4.8 V), derated from 2.7 V for life and wall heat | | | [design limit] |
| Balancing | ALD810025 SAB MOSFET per cell: about 1 µA at 2.5 V, about one decade per 100 mV, so about 0.1 µA at 2.4 V | | | [datasheet: S20] |
| Hard per-cell OVP | shunt clamp per cell rated for the full charge current, trips at 2.6 V/cell and latches the charger off | | | [design limit] |

**Recommendation: 50 F class.** Use 2s2p SCCV40B506SRB (lower leakage) unless
mechanical fit favours 2s SCCV60B107SRB. Either way, hw-mechanical must
confirm the space for four Ø18 × 40 mm or two Ø18 × 60 mm cans. Availability
of these parts is **unverified**.

### 7.3 Voltage bands and energy (rail-referred, worst case)

E = η × ½ C_wc (V_a² − V_b²), η = 0.80 [estimate, buck-boost at low V_in].

| Band | Stack voltage | Use | 25 F stack | **50 F stack** |
|---|---|---|---|---|
| Burst band | 4.8 → 3.0 V | screen, Wi-Fi, BLE acquisition, OTA, cooling ride-through | 79.6 J | **159.2 J** |
| Control reserve (protected) | 3.0 → 2.4 V | control only: ≈ 2.6 h at 3.3 mW rail + leakage (50 F) [calculated: 36.7 J ÷ 3.9 mW] | 18.4 J | **36.7 J** |
| Shutdown margin | 2.4 → 2.1 V | save state, outputs off, sleep | 7.7 J | 15.3 J |
| Hardware UVLO | ≤ 2.0 V: the supervisor clears ARM (outputs off), before the TPS63900 UVLO at 1.73–1.77 V rising, 100 mV hysteresis [datasheet: S17] | | | |

Nominal 50 F 4.8 → 2.4 V would be 432 J. Worst-case derating leaves 196 J
(159 + 37). [calculated]

### 7.4 Admission and burst rules

- Every burst type has a bench-measured energy E_x (screen wake, reacquisition,
  reconnect, OTA). It is admitted only if the burst band holds
  ≥ 1.5 × E_x + the energy committed to an active call (§4.4) [design limit].
- Bursts are **mutually exclusive**: no OTA during screen wake or BLE
  acquisition. A screen wake during OTA shows a static "Updating" frame.
- The control reserve is never spent on bursts. Below 3.0 V only control runs.
  Below 2.4 V outputs go off in order. Below 2.0 V the hardware forces them off.
- **OTA** (steal mode): admitted only when idle (no call), with the burst band
  ≥ 1.5 × E_OTA,measured. The 50 F band (159 J) covers the 62 J estimate
  × 1.5 = 93 J. The 25 F band (79.6 J) does not [calculated]. **Bench test:**
  start OTA at the minimum admitted energy, force a reboot and a rollback, and
  confirm the store stays above 3.0 V (bench-plan §6.7).
- Wi-Fi reconnect backoff ≥ 5 min in steal mode; BLE reacquisition ≤ 1 per 2 h
  (energy caps; firmware owns the policy).

### 7.5 Cold start, restart hysteresis, inrush, short

- **Cold start (steal):** filling 50 F to 3.3 V takes 272 J ≈ 2.5 h at 30 mW
  [calculated]. That is too long. Gate 2 must provide a power path: a small
  boot buffer charged first, so control (outputs off, "charging" shown) starts
  in minutes, with the bulk store charging afterwards. Cold-start time is a
  bench measurement.
- **Restart hysteresis:** after a UVLO shutdown the MCU is re-enabled only at
  stack ≥ 3.3 V (hardware detector), so a boot cannot drop straight back into
  UVLO.
- **Inrush:** the charger input current is limited in both modes (steal ≤ the
  §3.1 limit; C mode ≤ 100 mA rms). An empty 50 F stack must never act as an
  unlimited load.
- **Short protection:** a fuse/PTC in series with the stack, sized for the
  0.53 A peak plus margin. Each converter has output short protection
  (TPS63900 [datasheet: S17]).
- **C mode:** 50 F to 3.3 V at 0.5 W takes ≈ 9 min [calculated].

### 7.6 Lithium option (for the lead, not adopted)

A LiFePO4 cell (for example a 14500-size cell of about 600 mAh at 3.2 V ≈ 6.9 kJ
[calculated; no cell selected, no datasheet cited]) would carry about 77 h at
25 mW. That covers full-feature cooling for any realistic call. Its safety
scope, which the hardware-design rules require to be set by the lead with a
competent reviewer:

- a cell certified to IEC 62133-2 / UL 1642;
- a protection IC (OV/UV/OC/short) plus a charger with temperature-qualified
  charging (no charge below about 0 °C, NTC on the cell [estimate of typical
  limits]);
- wall-cavity thermal analysis; venting and enclosure behaviour in a fault;
- transport/shipping, end of life and replacement;
- Sun Peaks cold exposure if the house is unheated.

Supercapacitors remain the baseline.

## 8. Output switching, interlock, watchdog and diagnostics

### 8.1 Switch block

- Per channel: back-to-back N-MOSFETs (common source), isolated gate drive with
  **active gate pull-down on the secondary**, and a per-channel bidirectional
  TVS.
- Drive options:
  - **custom low-power drive** (required for steal-mode budgets, unproven);
  - **TPSI3050** (3 kV basic isolation, 10 V gate, 1.5/3 A source/sink, EN→gate
    off 2.4–3 µs, 3.1 mA at 3.3 V lowest power setting [datasheet: S16]).
    TPSI3050 is acceptable in C mode and on the bench, but too costly for
    steal-mode cooling (§4.4).
- **Master cut-off:** a second back-to-back MOSFET pair in series with Rh to all
  call switches (not the harvester), with its own drive enabled only by the ARM
  latch. It removes call power if a channel switch shorts.
- Triacs, latching relays and photoMOS are still rejected for the reasons in
  round 1. Photovoltaic drive (VOM1271) is rejected for steal mode on power.

### 8.2 Enable chain (hardware, not firmware)

```
EN_master = ARM
EN_W1 = ARM ∧ REQ_W1 ∧ ¬REQ_Y1 ∧ DEADTIME_OK(Y1)
EN_Y1 = ARM ∧ REQ_Y1 ∧ ¬REQ_W1 ∧ DEADTIME_OK(W1)
EN_G  = ARM ∧ REQ_G
ARM: set only by an explicit two-pin sequence after self-test;
     cleared by POR, supervisor UVLO (2.0 V), watchdog WDO, or firmware.
DEADTIME_OK(x): true only when EN_x has been low continuously for
                ≥ t_bbm = 50 ms (RC timer) [design limit].
```

- **Break-before-make:** the dead-time timer starts when EN falls, not when the
  request falls. It is ≥ 1000 × the worst-case gate turn-off (≤ 5 µs incl.
  tolerance) and spans ≥ 3 AC half-cycles. Bench: 1000 transitions per corner,
  zero overlap (bench-plan §6.4).
- **Gate discharge:** the secondary pull-down works without primary power (fails
  off). Measure gate voltage vs time after EN falls with the primary
  unpowered.
- REQ/ARM/WDI use GPIOs **not** in the ESP32-S3 power-up glitch list (GPIO1–14,
  17 [datasheet: S1 Table 2-2]) and not strapping pins, with pull-downs. ARM
  needs a sequence, so a single glitch can't set it. Bench: 100 power cycles
  with every EN and gate captured.

### 8.3 Watchdog

- **TPS3430 window watchdog** [datasheet: S19]. Pulses that are too early or too
  late fault. WDO clears ARM. ARM stays cleared after WDO releases until
  firmware re-arms by sequence after a full self-test.
- WDI is a **plain GPIO toggled only by the control task** after its health
  checks (sensor read, store voltage, read-back consistent). LEDC, RMT, MCPWM
  and the GPIO matrix must never route a peripheral to WDI or ARM. This is
  enforced by a firmware build-time check and a bench test: halt the CPU with
  LEDC running → outputs off within t_WDU,max + 5 µs. A periodic peripheral
  signal outside the window is rejected by the window logic. A peripheral that
  happens to fall inside the window is a residual risk, covered by the
  build-time check.
- **Sleep:** REQ levels are held with GPIO hold in light sleep. The MCU wakes on
  a timer to kick within the window (≤ 2 s upper bound [design limit]; cost
  ≈ 10 µW [estimate]). A failed wake leads to a watchdog fault and outputs off.

### 8.4 Read-back: what it can and cannot tell

Per channel, a ≥ 2 MΩ differential sense across the switch (≤ 15 µA at 30 V,
§2.2 E4 criterion) and a comparator that captures **each half-cycle polarity**
separately.

| Observation (commanded state) | Possible causes | Response |
|---|---|---|
| Off: both polarities show line voltage | switch off, load connected, AC present | normal |
| Off: neither polarity shows voltage | switch shorted **or** load open/unconnected **or** no AC | if AC is confirmed elsewhere (harvester or another channel), treat as a possible short: open the master, latch the channel off, show "Output fault" |
| Off: one polarity only | one FET shorted (half-wave conduction) | open the master, latch off, fault |
| On: ≈ 0 V | normal, or AC absent | can't confirm the load is drawing current. Read-back is **not equipment telemetry** (UX: "call active") |
| On: line voltage | switch not conducting (drive fault, chop stuck) | channel off, fault |
| Any, near a zero crossing | indeterminate | decide only on full-cycle (≥ 2 half-cycles) evidence |

Limits: read-back cannot see an open load while on, cannot measure load current,
and cannot tell no-AC from shorted when no other AC reference exists.

### 8.5 Fault table

| # | Fault | Effect if not contained | Containment | Test (bench-plan §7) |
|---|---|---|---|---|
| F1 | CPU hang, LEDC running | outputs held | watchdog → ARM cleared → all EN low, master open | T-F1 |
| F2 | Watchdog IC stuck "OK" | loss of F1 coverage | power-on self-test: firmware deliberately misses a kick at boot and checks that ARM clears; boot refuses ARM on failure | T-F2 |
| F3 | Interlock gate output stuck high (W1) | possible W1+Y1 overlap | master + read-back: Y1 request with W1 read-back "on" → master open | T-F3 |
| F4 | Dead-time timer short | overlap during changeover | bench measurement of t_bbm per corner; read-back confirms the previous channel off before REQ of the next (firmware layer) | T-F4 |
| F5 | Channel MOSFET short (one or both) | uncommanded or half-wave call | polarity read-back → master open, latch | T-F5 |
| F6 | Master MOSFET short | loses the second barrier | channel switches still control; self-test toggles the master with channels off and checks read-back | T-F6 |
| F7 | Gate drive secondary stuck on | channel stuck on | master open on read-back mismatch | T-F7 |
| F8 | TVS short | permanent call on that channel | Rh PTC/fuse; read-back shows "off" without voltage → fault | T-F8 |
| F9 | TVS open | overvoltage on the switch at turn-off | bench check of clamp energy margin; MOSFET avalanche rating as second line | T-F9 |
| F10 | Chop one-shot/comparator stuck | §4.3 | §4.3 | T-F10 |
| F11 | Store UVLO during a call | uncontrolled off | supervisor clears ARM at 2.0 V; persisted "power" fault; min-off assumed | T-F11 |
| F12 | Boot glitch | brief call | ARM sequence + pin choice | T-F12 |
| F13 | Miswire: R on a call terminal, call wire on C, Y1/W1 swapped | wrong call or backfeed | C path default-off (§9), read-back sanity at commissioning, installer checklist | T-F13 |
| F14 | Backfeed from equipment (voltage on an off channel's load side from another source) | false read-back | read-back flags "unexpected voltage pattern"; commissioning blocks | T-F14 |
| F15 | Debug USB connected to a live board | ground loop through the bridge | isolated USB required (bench-plan §3.4) | procedure |

### 8.6 Ratings to verify (not just 100 V / 2 A)

- **Voltage:** MOSFET V_DS ≥ 100 V. TVS stand-off ≥ 45 V (above the 42 V peak at
  30 VAC + 10 %) [design limit]. Worst clamp voltage at peak current is below
  0.8 × V_DS.
- **Repetitive TVS energy:** ≥ 2 × the §4.1 fault case (0.19 W average) at
  the max enclosure temperature.
- **SOA:** turn-off of the inrush current into the clamp (coil inrush up to
  ≈ 2.5 A for 1–3 cycles [estimate]) within the MOSFET's SOA and avalanche
  rating.
- **Inrush:** ≥ 10 A for one cycle without the fuse/PTC tripping [design limit,
  to be checked against the measured FX-C1 inrush].
- **Fuse/thermal coordination:** fuse I²t below the MOSFET I²t at the
  transformer's prospective fault current (unknown; 40 VA class transformer
  short-circuit current ≈ 5–10 A [estimate]). PTC hold current above the
  maximum call current.

## 9. C-wire mode

### 9.1 Prerequisites (installer-verified, not sensed)

1. The installer verifies at the equipment that the wire on C is the common of
   the **same transformer** as R (zone-controller terminal documentation or a
   measurement by a qualified person).
2. The installer fits the **C-mode link** on the wall plate/board (hardware).
   The link closes the C-path enable and opens the steal-path enable (one
   changeover, so both paths can't be enabled).
3. The installer confirms "C wire verified" in settings. Settings and link must
   agree.

The UI shows **"C wire: installer-verified"**. It never shows "C detected".

### 9.2 Corroborative sensing only

- R–C voltage is sensed through ≥ 2 MΩ (≤ 15 µA at 30 V) [design limit]. This
  stays below the E4 no-call criterion. It is the **qualified no-call limit**
  for any current the thermostat draws through an un-attested terminal.
- **No active probing, no stepped load, no automatic boost.** Voltage presence
  only flags inconsistencies. It cannot tell C from a call wire landed on C.

### 9.3 Path isolation

- Each source path (R–C bridge, R–Y1 harvester) has its own series default-off
  element on the AC side. They are hardware-exclusive (link, §9.1). Without
  power, both are off except the ≤ 15 µA sense.
- Bridges sharing a DC return create terminal-to-terminal paths through the DC
  bus. The default-off elements and the exclusive link break those paths during
  boot, faults and debug.
- Debug/bench DC supplies and USB connect only through isolation
  (bench-plan §3.4).
- The C-path start-up current is limited to ≤ 100 mA rms by hardware.

### 9.4 Behaviour table

| Situation | Behaviour |
|---|---|
| Link fitted, settings agree, R–C voltage present | C mode |
| Link fitted, no R–C voltage | "C wire verified but no power": stay on store, control-only, outputs off at the reserve floor; no fallback to stealing |
| No link, voltage seen on C | "Voltage on C terminal (C not configured)": not used; steal rules apply |
| Link and settings disagree | outputs off; commissioning fault |
| C lost during operation | store carries control (control reserve); persisted fault; HA reports while energy allows; no automatic switch to stealing |
| C restored | resume C mode only if link and settings still agree; no probing |
| R–C short | C-path PTC/fuse; fault |
| Miswire: call wire on C, link fitted (wrong attestation) | **Residual risk.** The C path draws up to 100 mA through that load and may assert a call. Mitigated only by installer verification and a commissioning step in which the installer watches the equipment while C mode first enables. Demonstrated on the bench (bench-plan C3). |
| Miswire: call wire on C, no link | call-free: only the ≤ 15 µA sense. Demonstrated on the bench (bench-plan C2). |

**Before adopting the C budget:** transformer VA and waveform at Sun Peaks; the
number of thermostats per transformer (multi-zone headroom); zone-controller
input current; per-cell charge limit at the 100 mA input; enclosure heating at
1 W delivered.

## 10. Risks (summary)

Mitigations are in the referenced sections. The tests are in
[bench-plan.md](bench-plan.md).

| Risk | Section |
|---|---|
| False call on an electronic input (idle leakage, read-back sense, chop gaps) | §2, §3.1, §4, §8.4; bench §6.1–6.2 |
| Contactor fails to release / hold-in | §3.3; bench §6.1 |
| Chatter/hum | §3.3, §4; bench §6.1, §6.3 |
| Overlap of W1/Y1 | §8.2; bench §6.4 |
| Shorted switch | §8.1, §8.5; bench §7 |
| Store exhaustion during cooling | §4.4, §7; bench §6.6 |
| C-mode miswire call | §9; bench §6.8 |
| Self-heating near the sensor (limiter loss 33–106 mW, C mode ≈ 1 W) | §3.2, §5.5; bench §6.9 |
| Patent exposure (Nest power-stealing patents) | personal one-off build; IP review if distributed (not legal advice) |

## 11. Constraints for the architecture (replaces round-1 list)

1. **Harvest locked by default in hardware.** W1/G are never harvested. Y1 idle
   harvest only on a class-C load after bench qualification and site signoff.
   No credit until measured; credit = 0.8 × the worst measured delivered power.
2. **Steal current limited by hardware:** I_rms ≤ 5 mA, I_pk ≤ 8 mA
   (provisional), with transition inhibits.
3. **Active Y1 harvest is experimental, bench-only, with no credit.** Hardware
   one-shot ≤ 100 µs gap, ≥ 2 ms min-on, active gate pull-down ≤ 5 µs, current
   gate, never on class E/U.
4. **Cooling fallback by explicit owner policy** (T_max, features, starting
   energy, visible stop/recovery). No silent cycling. If unacceptable, the lead
   chooses a scope option (§4.5).
5. **Store:** 50 F class supercap stack (named cells, §7.2), ≤ 2.4 V/cell,
   per-cell hard OVP, SAB balancing. Banded energy with a protected control
   reserve. Joule admission. Mutually exclusive bursts. Restart hysteresis.
   Power path for cold start. No lithium unless the lead opens the §7.6 scope.
6. **Regulator** rated ≥ 600 mA at 3.0 V input (e.g. two TPS63900 stacked or an
   alternative).
7. **Switching:** back-to-back MOSFETs with active secondary pull-down, a master
   series cut-off, TVS, and an Rh PTC/fuse coordinated per §8.6.
8. **Hardware enable chain:** ARM latch, mutual exclusion, dead-time
   break-before-make ≥ 50 ms, window watchdog fed only by a software-toggled
   GPIO, UVLO clearing ARM, glitch-safe pins.
9. **Read-back:** polarity-resolved, ≥ 2 MΩ, decisions on full-cycle evidence.
   Mismatch opens the master and latches the channel. UI says "call active", not
   "running".
10. **No-call limit:** any thermostat-induced current into a non-calling
    terminal is ≤ 15 µA rms, except qualified class-C harvest [design limit, to
    be confirmed on FX-E4].
11. **C mode:** installer verification + hardware link + settings. Voltage is
    corroborative only. No probing, boost or automatic fallback. Exclusive
    default-off source paths. ≤ 100 mA rms / 2.4 VA input. Adopted only after
    the §9.4 checks.
12. **Power manager** sets features from measured harvest and store band. Wi-Fi
    reconnect backoff ≥ 5 min; BLE reacquisition ≤ 1 per 2 h in steal mode.
    "Associated" and "radio-off" are distinct states.
13. **BLE:** ESP32-S3 phase-tracked windows. The H2 footprint is deferred.
14. **Low-power isolated gate drive** is a required bench item for steal mode.
    TPSI3050 is acceptable for C mode and the bench.
15. **Debug isolation:** USB/debug only through an isolator when 24 VAC is
    connected.
16. **Thermal:** harvester limiter and C-mode losses are budgeted against the
    sensor tab (bench-plan §6.9).

## 12. Unresolved electrical assumptions and owner decisions

Site facts (Stefan has been asked; none can be closed by analysis):

- MI: Y1 destination (contactor coil directly or furnace electronics); furnace
  board model and W1/G/Y input type; contactor label VA; transformer VA; single
  transformer; Nest model and Technical-info power readings (clues only).
- MI: outdoor unit reversing-valve default (cools on Y alone today: clue).
- Sun Peaks: zone-controller model and input ratings; whether R and C come from
  the same transformer; transformer VA; number of thermostats per transformer.
- Both: actual R voltage range and frequency (qualification envelope
  20–30 VAC, 60 Hz).

Owner decisions:

- T_max and the feature row for cooling without harvest (§4.4).
- If (§4.5) applies: the scope option (add C, plug-in transformer, LiFePO4, or
  reduced features).
- Bench operator (Stefan or a person he names), and Gate 5 approval for an
  identified revision.

Unverified sources: Schneider 8910DPA32V14 coil data; part availability for
SCC cells, TPS63900, TPSI3050, TPS3430 and ALD810025; Nordic nRF52 currents.

## Sources

All accessed 2026-12-10.

| ID | Source | Used for |
|---|---|---|
| S1 | Espressif, *ESP32-S3 Series Datasheet* v2.2, Tables 2-2, 5-7, 5-8, 5-9, 5-10. <https://documentation.espressif.com/esp32-s3_datasheet_en.pdf> | TX 340 mA, BLE RX 93 mA, light sleep 240 µA, PSRAM 140 µA, power-up glitches |
| S2 | Espressif, ESP-IDF v6.1.1 *Low Power Mode in Wi-Fi Scenarios* (ESP32-S3). <https://docs.espressif.com/projects/esp-idf/en/stable/esp32s3/api-guides/low-power-mode/low-power-mode-wifi.html> | DTIM1/3/10 shielded-box averages |
| S3 | Espressif, *ESP32-C6 Series Datasheet* v1.6. <https://documentation.espressif.com/esp32-c6_datasheet_en.pdf> | BLE RX 71 mA |
| S4 | Espressif, *ESP32-H2 Series Datasheet* v1.3. <https://documentation.espressif.com/esp32-h2_datasheet_en.pdf> | BLE RX 24 mA |
| S5 | Shelly, *BLU H&T* BLE API. <https://shelly-api-docs.shelly.cloud/docs-ble/Devices/BLU/ht> | nominal 1-min adverts |
| S6 | Shelly KB, *Shelly BLU H&T*. <https://kb.shelly.cloud/knowledge-base/shelly-blu-h-t> | model facts |
| S7 | US 8,511,577 B2 (Nest Labs). <https://patents.google.com/patent/US8511577B2/en> | precedent: 8–16 mA idle, 8–10 V bridge, 10–100 µs / 1–10 ms, ≈ 90/180 mW |
| S8 | US 8,788,103 B2 (Nest Labs). <https://patents.google.com/patent/US8788103B2/en> | precedent: harvested charge current |
| S9 | US 9,026,232 B2 (Nest Labs). <https://patents.google.com/patent/US9026232B2/en> | precedent: 100–200 mW typical steal limit |
| S10 | Omron, *G7L* datasheet, Cat. No. J055-E1-15. <https://omronfs.omron.com/en_US/ecb/products/pdf/en-g7l.pdf> | 24 VAC coil 71 mA, ≤ 75 % / ≥ 15 % at 23 °C |
| S11 | Vishay, *VOM1271* Rev. 1.9. <https://www.vishay.com/docs/83469/vom1271.pdf> | photovoltaic driver (rejected for steal mode) |
| S12 | Shelly, *BLU common features*. <https://shelly-api-docs.shelly.cloud/docs-ble/common> | 6 h info packet |
| S13 | Schneider Electric product page *8910DPA32V14*. <https://www.se.com/us/en/product/8910DPA32V14/> | MPN, 2-pole 30 A, 24 VAC 50/60 Hz coil (no coil VA) |
| S14 | Omron, *G2R* datasheet, Cat. No. K013-E1-20, Coil ratings. <https://omronfs.omron.com/en_US/ecb/products/pdf/en-g2r.pdf> | 24 VAC 37.5 mA @ 60 Hz, ≤ 80 % / ≥ 30 %, ≈ 0.9 VA at 23 °C |
| S15 | KYOCERA AVX, *SCC Series* datasheet TDS-SC-0001 Rev 11. <http://datasheets.kyocera-avx.com/AVX-SCC.pdf> | SCCV40B506SRB / SCCV60B107SRB C, tolerance, ESR, DCL, life criteria |
| S16 | TI, *TPSI3050* SLVSGO9C (Aug 2023). <https://www.ti.com/lit/ds/symlink/tpsi3050.pdf> | 3.1 mA at 3.3 V, EN→gate off 2.4–3 µs, 1.5/3 A |
| S17 | TI, *TPS63900* SLVSET3D (Oct 2020). <https://www.ti.com/lit/ds/symlink/tps63900.pdf> | 1.8–5.5 V in, > 400 mA at V_I ≥ 2.0 V, UVLO 1.73–1.77 V, 100 mV hysteresis, stackable |
| S18 | TI, *SN74LVC1G123* SCES586E (Mar 2024). <https://www.ti.com/lit/ds/symlink/sn74lvc1g123.pdf> | monostable with clear, glitch-free power-up |
| S19 | TI, *TPS3430* SBVS366A (Oct 2021). <https://www.ti.com/lit/ds/symlink/tps3430.pdf> | window watchdog, early/late faults, I_DD 10/19 µA, reset delay |
| S20 | Advanced Linear Devices, *ALD8100xx/ALD9100xx SAB MOSFET family* v2.2. <https://www.aldinc.com/pdf/ALD8100xxFamily.pdf> | ALD810025 V_t 2.5 V at 1 µA, about a decade per 100 mV |
| S21 | TI, *LM5165* SNVSA47D (Dec 2022). <https://www.ti.com/lit/ds/symlink/lm5165.pdf> | candidate harvester buck: 3–65 V in, 10.5 µA I_Q, programmable current limit |

Not reachable by automated fetch on 2026-12-10: Schneider 8910DP coil data,
Eaton C25, Resideo R8222, Nordic nRF52840 PS. Figures depending on them remain
[assumption] or are deferred to the bench.
