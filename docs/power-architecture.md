# Power architecture: C-powered thermostat, relay outputs and frost backstop (v5.2)

Status: **Gate 1, v5.2, for delta review.**
v4.1 added the supercap hold-up (§3). v4.2 and v4.3 answered control-spec R1–R11
and Gate 1 delta review #2 (F17–F23). **v5 applies Stefan's scope decisions
of 2026-12-10** (requirements.md at docs/gate1 `7d15069`, Functional 7, 9 and
10 and "Freeze resilience"):

1. **The furnace adapter moves to v2.** v1 is **C direct only**. The adapter
   design (FB1, the Y/G encoding, M19/M20, A75 and the adapter tests) is
   removed. §7 keeps the lessons and the interface constraints v1 must not
   preclude. The v1 G output is direct only.
2. **Relays replace the MOSFET/TPSI3050 switches** (§5). The interlock, the
   watchdog/ARM chain, the master, the read-back, the no-call limit, the timing
   table, the hold-up and the 2.0 s chain are re-derived for relays. Several
   v4 mechanisms are no longer needed (§5.10).
3. **New: an independent hardware frost backstop** (§6). It has its own NTCs
   and comparators and calls W1 with the MCU dead, hung or in reset.

**v5.1 folds in the lead's rulings on v5** (requirements.md at docs/gate1
`a2ecadd`; issue #1):

- **Input:** ≤ 4.5 VA worst case, plus a firmware charge governor for about
  3.5 VA in normal use (§2.2).
- **Relay life:** target 1,000,000 operations; minimum, backed by a published
  curve, 300,000 at 1 A inductive; a Gate 2 enquiry to Finder and Omron for
  24 VAC data; firmware counts operations per relay (§5.1).
- **K_S is force-guided.** Chosen: **Finder 50.14.9.012.4220** (2 NO + 2 NC,
  EN 61810-3 type A, 12 V coil). It needs its own 12 V kick / 6.6 V hold
  supply, V_KS (§5.1, §5.3, §5.4).
- **18 F hold-up cell** (SCCT30B186SRB); M17/A23 limit 30 min (§3).
- The backstop is disabled only by the BS_DISABLE installer jumper (§6.4).
- MCU baseline: ESP32-S3 + QSPI panel with frame memory; P4 + C6 is the
  alternative (§8.2).
- The Sun Peaks transformer VA is on Stefan's site-check list (§2.3).

**v5.2 folds in the lead's rulings on v5.1** (issue #1, 2026-12-10) and three
later asks:

- **Option A accepted** (Finder 50.14 type A + V_KS). No change.
- **Hardware charge inhibit is baseline** (§2.2.1): the hold-up stops charging
  in hardware while cool + fan is held with the backlight above 40 %. **Worst
  case 4.04 VA** with no reliance on firmware. It acts on the charge path
  only, so it cannot block a call or the backstop. The hold-up still reaches
  "ready" ≤ 23.3 min in the worst governed duty cycle (§3.3).
- **Q-F8:** backstop **on below 3.0 °C, off above 5.0 °C (± 0.7 K), confirm
  < 7.0 °C**; the 30 °C cut-out is unchanged (§6.2).
- **HD-17:** a new strobe **CLR_PFH** releases only TRIP_PFHOLD (the
  post-brown-out backstop hold), leaving the installer-level latches set (§6.8).
- **HD-16:** firmware reads both backstop NTC nodes through 10 MΩ-isolated
  followers on the external ADC, ± 0.25 K chain accuracy (§6.7).
- v5.1 open items 1, 2, 5, 6 and 7 move to the Gate 2 list (§10).

Headline results:

- **Relay life:** the **300,000-operation minimum at 1 A inductive is met by a
  published curve** (Finder 40 AC15, at 230 VAC: ≈ 7 × 10⁵ at 1 A read from
  the graph). The **1,000,000 target is supported by inference, not
  demonstrated**: no surveyed datasheet states life at 24 VAC (§5.1).
- **Input: 4.04 VA worst case** with the baseline hardware charge inhibit
  (cool + fan, full backlight, Wi-Fi RX), against the 4.5 VA limit: **10 %
  margin** [calculated; PF estimate]. Without the inhibit it would be 4.42 VA.
  Governed: **3.49 VA** with the cell ready; ≤ 3.87 VA during the ≤ 24 min
  recharge after a power-up (§2.2).
- The **W1 + Y1 overlap is 0 for any single fault, a contact weld included**:
  W1 and Y1 are fed by separate force-guided contacts (one NC, one NO) of the
  same EN 61810-3 type A relay (§5.3).
- **≤ 1.624 s** from loss of 24 VAC to de-energised terminals; Y in
  ≤ 23.9 ms (§3.5). Unchanged in v5.1.
- Frost backstop: on **below 3.0 °C**, off **above 5.0 °C**, each **± 0.7 K**
  worst case at the sensor (± 0.34 K RSS), plus a room-to-sensor offset to be
  measured (§6.2, Q-F8).

Author: hw-electronics. This is analysis only. **It authorises no physical
work**: no purchase, no fabrication, no energising, no connection to equipment.
Task record: <https://github.com/sslivins/thermostat/issues/1>.
Companion files: [bench-plan.md](bench-plan.md) (cited as "bench §x") and
[requirements.md](requirements.md).

Every number carries a tag:

- **[datasheet]**: taken from a cited primary source.
- **[calculated]**: derived here; the inputs are stated.
- **[estimate]**: an engineering estimate, to be replaced by a measurement.
- **[assumption]**: a site or usage fact that is not confirmed.
- **[design limit]**: a requirement chosen here, open to review.

No number in this file is a measurement.

## 0. History: what this file replaced

| Date (2026-12-10, Pacific) | Decision | What it removed | Kept in history at |
|---|---|---|---|
| 10:13 | Power stealing out of scope (requirements Functional 7: stealing is unreliable on modern electronic furnace boards, and the design is open source for many houses) | idle/active harvest, chop limiter, harvest store, store admission, cooling-call limits, harvest cold start | `docs/power-stealing-study.md` v3, commit `c1e67c4` |
| 10:22 | Small supercap hold-up (Q-C1) | — (added §3) | — |
| later (v5) | Adapter moves to v2; v1 is C direct only | adapter board, FB1, Y/G encoding, M19, M20, A75, MODE link | power-architecture v4.3 on docs/gate1 (`7d15069`) |
| later (v5) | Relays replace MOSFET/TPSI3050 switches (Functional 10: quality and long life; the click is acceptable) | TPSI3050 drives, back-to-back MOSFETs, split Y drive, package-2 arbiter, polarity-resolved read-back, M9 overtemperature, TRIP_TEST/CLR_TEST | same |
| later (v5) | Independent frost backstop (Freeze resilience) | — (added §6) | — |
| later (v5.1) | Lead rulings on v5 (requirements `a2ecadd`): 4.5 VA + governor; relay-life minimum; force-guided K_S; 18 F; BS_DISABLE only; S3 + QSPI baseline | the G2RL K_S (not force-guided); the 15 F cell; "proposed" wording on 4.5 VA | power-architecture v5 on docs/gate1 (`a2ecadd`) |
| later (v5.2) | Lead rulings on v5.1: option A; hardware charge inhibit baseline; Q-F8 backstop 3.0/5.0 °C; HD-16, HD-17 | the "any coil → charge inhibit" fallback and the governor's "CHG_INH while any coil is held" (both could hold the cell below ready for a whole long call); thresholds 4.0/6.0/8.0 °C | power-architecture v5.1 on docs/gate1 (`e693615`) |

## 1. Verdict

| Item | Verdict |
|---|---|
| **v1: C direct** (Sun Peaks: Rh, C, W1, Y1, no G; any house with a spare conductor) | **Feasible with constraints.** Needed before an install: an installer-verified C from the same transformer as R; the transformer VA; the headroom check (§2.3) with the **new 4.5 VA per thermostat**; and the total load where several thermostats share a transformer (Sun Peaks has 5 zones). |
| **Mercer Island** (R, W, Y, G, no C) | **Not supported by v1** unless a spare conductor exists in the run. It waits for the v2 adapter (§7). |
| **Relay outputs** | **Feasible.** Every load path has two contacts in series; a force-guided K_S selects W1 or Y1. **The 300,000 minimum is met by a published curve; the 1,000,000 target is supported by inference, not demonstrated** (§5.1). Gate 2 asks Finder and Omron for 24 VAC data. |
| **Input budget** | **Meets 4.5 VA** with 10 % margin: **4.04 VA worst case** with the baseline hardware charge inhibit (PF estimate; bench P1 decides). Governed 3.49 VA, cell ready (§2.2). |
| **Hold-up** | **Feasible**: the 18 F cell gives 11.1 J from the ready floor against an 8.51 J design requirement (× 1.31) (§3.2), coil holds included. |
| **Frost backstop** | **Feasible as a hardware block** (§6). Its accuracy in room air depends on the sensor placement and self-heating, to be measured on the bench (TH3). |
| **Rev A bench prototype** | **Feasible as a bench design**, powered from the bench 24 VAC through R–C (bench-plan v6.1). |

## 2. C-powered input stage

### 2.1 Block

```
R ──PTC1──┬──────────────────────── (to the relay block, via F1 and the bus shunt; §5.2)
          │
          ├─ TVS_in (R–C) ─┐
          └─ R_inrush ∥ Q_byp ─ BRIDGE ─ C_bulk 220 µF ─ BUCK (≥ 60 V in, 3.50 V, ≥ 1.5 A) ─ TPS61094 ─ V_SYS
C ────────────────────────┘        │                                                        └─ hold-up cell, 18 F (§3)
                                   ├─ PF comparator: V_bus < 15 V → COOL_FEED off + Y_PF (backup; firmware shutdown reason)
                                   └─ R–C sense (≥ 30 MΩ) → AC reference, C-present
R, C ── own diode pair ── ACS sense (§3.5) ─ DEAD (|v| < 6.4 V for > 3.3 ms) ∨ LOWPK (no peak > 17 VAC for > 13.75 ms)
                                            = AC_FAIL → COOL_FEED off + GAP latch + IRQ + no new closes; hold timer → ARM clear 1.30–1.60 s (M3)
V_SYS ── V_COIL boost (5.0 V, ≥ 300 mA; enabled by the V_SYS supervisor, not a GPIO) ── coil kick (§5.4)
Q_ARM ── V_KS boost (12.0 V kick / 6.6 V hold, K_S coil only; enabled by the K_S drive; OVP ≤ 14.4 V) (§5.4)
```

- **One supply path, plus a small hold-up.** No harvester, no adapter mode, no
  MODE link. The hold-up (§3) rides through dips and funds an orderly
  shutdown. It can never hold a normal call beyond 1.60 s after AC_FAIL
  (§3.5), and the frost backstop is gated by the same hold timer.
- **Logic ground** is the bridge negative. It sits a diode drop from R or C on
  alternate half-cycles, so it is neither R nor C.
- **Isolation of the switched outputs.** The switched terminals are isolated
  from the logic by the relays' coil-to-contact insulation (5–6 kV impulse
  class, §5.1 table), and on K_S also by the contact-to-contact insulation
  between the 24 VAC contacts and the coil-feed contacts (basic, 2500 VAC
  dielectric [datasheet: S36]). No coil drive is referenced to a switched terminal. The
  only DC paths from the switched terminals to the logic are the ≥ 10 MΩ
  read-back strings, inside the no-call allocation (§5.7).
- **USB and debug** connect only through an isolator while 24 VAC is connected.
  Furnace transformers often have C bonded to chassis or earth [assumption].
  A non-isolated laptop on the logic ground could then short a bridge diode
  through earth.
- **Inrush resistor bypass (new in v5).** The input current is about twice the
  v4 figure, so a plain 15 Ω resistor would dissipate 0.65 W at 208 mA rms
  [calculated]. R_inrush (15 Ω) limits the C_bulk charge at power-up (2.9 A
  peak at 30 VAC [calculated]) and is then bypassed by Q_byp once V_bus has been
  above 20 V for ≥ 100 ms. The bypass is timed by an RC from V_bus, not by the
  MCU. A bypass that fails open leaves the resistor in circuit, so R_inrush is
  rated ≥ 2 W [design limit]: a failed bypass costs efficiency, not safety.

### 2.2 Worst-case budget (v5.1: force-guided K_S)

**Coil hold power at V_SYS** = 3.42 V (bypass, §3.1), coil resistance at
−10 % tolerance [datasheet tolerance class; calculated]. K_S is held from its
own V_KS rail at 6.6 V (§5.4); its figure is the V_SYS-side power:

| Relay (role) | Part (§5.1) | Coil | Hold power at 3.42 V |
|---|---|---|---|
| K_M (master) | Omron G5Q-1A4 DC5 | 125 Ω, 200 mW rated [datasheet: S30] | 104 mW |
| K_C (call contact, heat and cool) | Finder 40.31, 5 V sensitive coil | 0.5 W rated → 50 Ω [datasheet: S35; R calculated] | 260 mW |
| K_G (fan) | Finder 40.31, 5 V sensitive coil | 50 Ω | 260 mW |
| K_S (heat/cool steering, force-guided 2 NO + 2 NC) | Finder 50.14.9.012.4220 | 180 Ω, 0.8 W rated at 12 V [datasheet: S36]; held at **6.6 V** from V_KS (§5.4) | 269 mW in the coil; **316 mW from V_SYS** (V_KS boost η 0.85 [estimate]) |

| Coil state | Relays held | Coil power |
|---|---|---|
| idle | none | 0 |
| heat | K_M, K_C | 364 mW |
| heat + fan | K_M, K_C, K_G | 624 mW |
| cool | K_M, K_C, K_S | 680 mW |
| **cool + fan (worst)** | K_M, K_C, K_S, K_G | **940 mW** (v5: 832 mW) |
| fan only | K_M, K_G | 364 mW |
| frost backstop | K_M, K_C | 364 mW |

| Item | Continuous worst | Peak | Tag |
|---|---|---|---|
| ESP32-S3 Wi-Fi RX, HT40 | 91 mA | — | [datasheet: S1 Table 5-7] |
| Wi-Fi TX, 802.11b at 21 dBm, replacing RX during bursts | — | 340 mA | [datasheet: S1 Table 5-7] |
| CPU active plus PSRAM | 60 mA | — | [estimate] |
| Panel and backlight, full brightness | 100 mA | — | [estimate; panel not chosen] |
| Sensors, touch, logic, watchdog, comparators, backstop | 10 mA | — | [estimate] |
| **Non-coil subtotal** | **261 mA = 0.861 W** | 1.68 W with TX | [calculated] |
| Coil hold, cool + fan | 0.940 W | — | [calculated, above] |
| Coil-drive logic, kick timers, V_COIL and V_KS boost quiescent | 0.015 W | — | [estimate] |
| Coil kicks (§5.4), all four overlapping (K_M and K_S at t0; K_C and K_G from t0 + t_bbm, while the first two are still kicking): K_M 0.222 W + K_C 0.556 W + K_G 0.556 W at 5.0 V via V_COIL (η 0.85) = 1.569 W; K_S 0.889 W at 12.0 V via V_KS (η 0.85) = 1.046 W | — | **2.615 W** for ≤ 99 ms | [calculated] |
| **Rail total** | **1.816 W** | **4.31 W** for ≤ 99 ms (non-coil + TX + four kicks): **1.30 A** at V_SYS ≥ 3.31 V | [calculated] |
| Hold-up charge, only while charging (≤ 24.4 min after power-up, 18 F) | 0.17 W at +20 % I_CHG, rail side → **0.20 W** at the buck input | — | [calculated] |
| Buck DC input (η 0.85) | 2.137 W; **2.337 W while charging** | 5.07 W for ≤ 99 ms | [calculated; η estimate] |
| **AC input**, PF 0.55 (capacitor-input bridge), + 4 % bridge loss (Q_byp closed) | **4.04 VA** not charging; **4.42 VA while charging**: 221 mA rms at 20 VAC, 147 mA at 30 VAC | — | [calculated; PF estimate] |

**v5 peak corrected.** v5 counted two kicks (3.30 W). The sequencer allows
four to overlap (above), so the v5 peak was understated even with the G2RL.
The buck requirement rises from 1.2 A to **1.5 A**.

**Limits (lead ruling on v5, requirements Functional 7 at `a2ecadd`):**
**≤ 4.5 VA worst case and ≤ 225 mA rms** at 20–30 VAC, and **about 3.5 VA in
normal use** through a firmware charge governor.

Conversion used below: **1 W on the rail = 2.225 VA at the input** (buck η
0.85, bridge + 4 %, PF 0.55) [calculated from the table above]. Charging adds
0.170 W on the rail at +20 % I_CHG (0.378 VA).

| Variant (v5.2) | Worst case | vs limit | Tag |
|---|---|---|---|
| **Set B, ungoverned, hardware charge inhibit (baseline, §2.2.1)** | **4.04 VA**, 202 mA at 20 VAC (cool + fan, full backlight, not charging). Highest charging state: cool, full backlight, 3.84 VA; cool + fan at the 45 % inhibit corner, 4.01 VA | 4.5 VA: **10 % margin**; 225 mA: 10 % | [calculated] |
| Set B, ungoverned, inhibit failed open (single fault) | 4.42 VA (the v5.1 figure) | still ≤ 4.5 VA (1.8 %) | [calculated] |
| **Set B + v5.2 governor** (firmware, backlight only: ≤ 50 % while ≥ 2 coils are held, ≤ 25 % while all four are held) | **3.49 VA** with the cell ready (charger terminated); **≤ 3.87 VA** in cool + fan while the cell recharges (≤ 24.4 min after a power-up or an outage); cool 3.47 VA and heat + fan 3.35 VA while charging | ≈ 3.5 VA in normal use | [calculated] |
| Set A (G5Q for K_C and K_G), ungoverned | 3.72 VA | — | [calculated] |

- **The v5.1 governor's "CHG_INH while any coil is held" is dropped.** A long
  call (a heat-wave cooling run, a winter heating run at Sun Peaks) could last
  far longer than 30 min, so that rule could hold the cell below "ready" for
  the whole call. The hardware inhibit (§2.2.1) is narrower: it acts only in
  the one state where charging would push the input past 4.04 VA.
- **The governor is a firmware rule for transformer headroom; it is not a
  safety function.** A failed governor costs VA margin (back to the 4.04 VA
  worst case), never a call or the safe state. Firmware keeps CHG_INH for the
  hot cell only (§3.4).

#### 2.2.1 Hardware charge inhibit (baseline, lead ruling on v5.1)

```
CHG_INH_HW = DRV_KS ∧ DRV_KG ∧ BL_HI            (cool + fan with a bright backlight)
BL_HI      = backlight LED current, RC-averaged (τ ≈ 100 ms), > 40 % ± 5 % of full scale
Q_CELL open (charging stops) = LATCH_M18 ∨ ((CHG_INH ∨ CHG_INH_HW) ∧ ¬AC_FAIL ∧ VIN_OK)
```

**Why this condition.** The non-coil load (Wi-Fi RX, CPU, panel, logic) is
the same in every coil state; only the coils and the backlight vary.
Charging (+0.170 W rail) fits under the 4.04 VA worst case (1.816 W rail)
in every coil state at full backlight except cool + fan [calculated]:

| State, full backlight | Rail without charge | + charge | Input VA | Charging allowed? |
|---|---|---|---|---|
| idle | 0.876 W | 1.046 W | 2.33 | yes |
| heat, fan only, **backstop** | 1.240 W | 1.410 W | 3.14 | yes |
| heat + fan | 1.500 W | 1.670 W | 3.72 | yes |
| cool | 1.556 W | 1.726 W | 3.84 | yes |
| cool + fan, backlight ≤ 45 % | ≤ 1.635 W | ≤ 1.805 W | ≤ 4.01 | yes |
| **cool + fan, backlight > 45 %** | ≤ 1.816 W | — | **≤ 4.04** | **no (inhibited)** |

The 40 % ± 5 % threshold [design limit] is set so the upper corner (45 %)
still fits; the full-scale reference is the design's 100 mA backlight
[estimate; panel not chosen], re-scaled at Gate 2 for the chosen panel.

**It can never block a call or the backstop** [design claim; bench P1(c),
P13]:

1. **Its only output is the Q_CELL gate.** It has no connection to ARM, WDO,
   Q_ARM, REQ_x, the feeds, the drives, BS_EN, the sequencer or any latch;
   the status register reads it (bit CHG_INH_HW, §5.8), read-only.
2. **Its inputs are taps.** DRV_KS and DRV_KG reach its CMOS gate through
   100 kΩ each, so a shorted gate input draws ≤ 35 µA from a push-pull drive
   line and cannot change its level. BL_HI comes from the backlight driver's
   own sense resistor through an RC.
3. **Its supply** is V_SYS through 100 Ω with local decoupling, so a shorted
   package draws ≤ 34 mA and cannot pull V_SYS to the 3.10 V supervisor
   threshold [calculated].
4. **No call path depends on charge state.** No term of ARM, PCT_VALID,
   NEWCLOSE_OK, COOL_FEED, HEAT_FEED or BS_EN uses "ready" or V_SUP;
   control-spec §2.4 states calls are not delayed by `charging`.
5. **The backstop never asserts it.** The backstop never drives K_S, so
   DRV_KS = 0 while it calls; heat + fan with the backstop also charges.
6. **It stops charging, never discharging.** AC_FAIL or a VIN_OK loss closes
   Q_CELL (unless M18 is latched), so a ride-through during an inhibited call
   gets the cell's full energy, not a body-diode-degraded share.

**Single faults:**

| Fault | Effect | Seen by |
|---|---|---|
| Stuck "inhibit" | no charging in any state; cell never ready; ride-through and the shutdown publish lost; calls and backstop unaffected; safe state unaffected (it needs no stored energy) | firmware cross-check (CHG_INH_HW = 1 with DRV_KS ∧ DRV_KG false) ≥ 2 s → `F_CHG_INH_HW` (warning); M17 after 30 min of expected-allowed charging |
| Stuck "allow" | worst case returns to 4.42 VA (≤ 4.5 VA); the governor still caps the backlight | firmware cross-check (cool + fan, backlight > 45 %, bit 0) ≥ 2 s → `F_CHG_INH_HW` |
| BL_HI sense open | reads dark → stuck "allow" | as above |
| AC_FAIL override failed (inhibit never lifted on loss) | ride-through during cool + fan through the Q_CELL body diode only | bench P1(d); latent in service |

- The v5.1 governor's 25 % cap during cool + fan is a visible change: UX to
  confirm (§9.1).
- The buck must deliver **≥ 1.5 A at 3.50 V** from V_bus ≥ 8 V [design limit]
  (v5: 1.2 A). The 99 ms four-kick peak is 4.31 W ≈ 1.30 A. Candidate: a 60 V-input
  synchronous buck, 1.5 A class (for example the TI LMR36015 family)
  [candidate; **datasheet not reviewed in this round**]. The LM5165 (150 mA) is
  not suitable [datasheet: S21]. Gate 2 also confirms that the TPS61094 bypass
  path carries 1.3 A (150 mΩ → 0.195 V drop, V_SYS ≥ 3.31 V [calculated]).
- PTC1 hold current rises with the input current (§2.4).

The kick and the TX peaks are carried by C_bulk and the buck. They do
not appear in the AC rms figure.

### 2.3 Transformer headroom (to be checked per site)

| Added load | Worst case | Tag |
|---|---|---|
| Thermostat (v5.2, relays) | **4.5 VA** limit; **4.04 VA** predicted worst case with the hardware charge inhibit; ≈ 3.5 VA governed | [design limit, lead ruling; calculated] |

**Pass rule:** worst existing load + all thermostats on that transformer
≤ **0.8 × the transformer's nameplate VA** [design limit]. "Worst existing
load" is the larger of the heating state and the cooling state, for example
board + gas valve + inducer relay, or board + contactor coil + blower relay.

- Typical residential furnace transformers are rated 40 VA [assumption; **read
  the nameplate**].
- Existing loads are unknown (requirements Open). They come from nameplates or
  a Gate 6 measurement, not from this file.
- **Sun Peaks:** if all 5 zone thermostats share one transformer, they add
  5 × 4.5 = **22.5 VA** (governed: 5 × 3.49 = 17.5 VA) [calculated]. On a
  40 VA transformer that leaves ≤ 9.5 VA for the zone valves or controller
  under the 0.8 rule [calculated]. **That is likely to fail** if the zone
  valves are on the same transformer [assumption]. **The Sun Peaks transformer
  VA (nameplate, and which zones and valves share it) is on Stefan's
  site-check list** (lead ruling); the question stays open until then. Options if it fails: the
  governor; a dedicated thermostat transformer (C and R from the same
  transformer still required); or one transformer per zone group.

### 2.4 Protection

| Element | Requirement | Purpose |
|---|---|---|
| **PTC1**, in the R feed to the power path only | hold ≥ **0.35 A** at 40 °C, trip ≤ 0.9 A, V_max ≥ 60 V [design limit] (v4: 0.2 A) | limits supply-path faults (bridge or C_bulk short) without affecting the relay path |
| **F1**, relay path (§5.2) | rated for the 5 A M8 threshold plus contactor inrush; its value is a Gate 2 choice. Relay contacts are not damaged by a ms-scale fault the way MOSFETs are, so the v4 MOSFET I²t coordination is no longer needed. | protects wiring only. No containment relies on it. |
| **TVS_in**, R–C | bidirectional, stand-off **≥ 45 V** (above the 42.4 V peak of the 30 VAC envelope [calculated]), clamp ≤ the bridge and buck ratings [design limit] | transformer switching transients |
| **R_inrush** 15 Ω ≥ 2 W, with bypass Q_byp | ≤ 2.9 A peak into an empty C_bulk at 30 VAC [calculated] | stops the C_bulk charge from tripping the furnace fuse or the M8 sense |
| **Reverse R/C at the thermostat** | the bridge accepts either polarity. The relay path is then fed from the "C" side, so a call returns C to the load and **no call can assert**. The PCT sees "nothing seen" and refuses ARM (bench C5). | miswire tolerance |
| **Bridge, bulk and buck voltage ratings** | ≥ 60 V | 42.4 V peak at 30 VAC, plus TVS clamp margin |
| **C_bulk ripple current** | ≥ 0.4 A rms at 120 Hz [estimate; Gate 2 from the buck input current] | the input current roughly doubled in v5 |

## 3. Hold-up store (Stefan's decision Q-C1, 2026-12-10 10:22 Pacific)

A **small supercapacitor hold-up** is included. It is not a power source. It
has two jobs only:

1. **Ride-through.** Brief 24 VAC sags or dropouts (contactor inrush,
   brown-outs, a utility blip) must not reset the thermostat.
2. **Clean shutdown on real C loss.** Once the loss outlasts the ride-through
   window: all calls off in order, persist state, one Wi-Fi alert publish, then
   shut down.

**It must never keep a call on beyond the ride-through window.** §3.5 shows how
the hardware guarantees that without firmware.

The safe state is still all-off, and it still needs no stored energy. **The
relays are monostable:** a relay whose coil is unpowered is open (K_S rests on
its W1 side, with K_C open in series). A failed, empty or missing cell
therefore costs only the ride-through and the alert. It never costs the safe
state (M17). Latching relays are rejected for that reason (§5.1).

### 3.1 Topology

Unchanged from v4.3 except that the TPSI3050 VDDP load is gone and the coil
holds and the V_COIL and V_KS boosts are added on V_SYS. **v5.1: 18 F cell.**

```
BUCK (V_bus → 3.50 V, ≥ 1.5 A) ─ V_IN35 ─┬─ VIN ┐
                                          │      TPS61094 ── VOUT = V_SYS (3.3–3.45 V) ─ ESP32-S3, panel, logic, coil holds, V_COIL boost
                                          │      │  EN ◄── VIN_OK ∨ RUN_HOLD          (§3.6, R1)
                                          │      │  MODE ◄── 100 kΩ pull-up to V_SYS
                                          │      │  SUP
                                          │      └─ Q_CELL (series switch; body diode cell → SUP) ─ C_HU (one 2.7 V EDLC cell, 18 F)
                                          │            ▲ open = M18 ∨ ((CHG_INH (firmware: hot) ∨ CHG_INH_HW (§2.2.1)) ∧ ¬AC_FAIL ∧ VIN_OK)
                                          └─ VIN_OK supervisor (powered from V_IN35, push-pull, 3.0 V) ─┘
V_SUP ─ ADC (firmware: charge state, capacitance estimate)
NTC at C_HU (high side of its divider) ─ ADC (firmware: cell temperature)
```

- **EN = VIN_OK ∨ RUN_HOLD** in hardware: the input always restarts the
  device (§3.6).
- **MODE is tied high** through 100 kΩ to V_SYS [datasheet: S23 §7.3.3]; true
  shutdown needs EN < 0.2 V **and** MODE > 0.58 V while VOUT > 1.8 V
  [datasheet: S23 §7.3.2].
- **Charging stops** on overtemperature (firmware CHG_INH), on OV (M18) or
  under the hardware charge inhibit (CHG_INH_HW, §2.2.1) by opening
  **Q_CELL**. **v5.2: AC_FAIL or a VIN_OK loss closes Q_CELL again** (except
  after M18), so an inhibit never costs ride-through energy. The body diode
  remains a backup discharge path (no energy credit taken for it). Q_CELL
  carries ≤ 1.4 A [design limit].

The **TPS61094** (TI, SLVSFH6C) is a buck/boost converter with supercap
management and a VIN→VOUT bypass switch [datasheet: S23 §7.1]:

- **Auto mode (EN = 1, MODE = 1):** bypass while VIN is above the boost target
  by 50–150 mV; buck-mode constant-current charging to a set termination
  voltage; boost from the cell when VIN falls [datasheet: S23 §7.1].
- **Settings** (one resistor each, latched at start-up) [datasheet: S23
  Tables 7-1 to 7-3]: OSEL 4.75 kΩ → 3.3 V; VCHG 6.65 kΩ → 2.5 V; ICHG
  13.0 kΩ → 50 mA.
- **No back-feed into V_bus** [datasheet: S23 §7.3.1].
- **Current limit:** boost valley 1.7 / 2.0 / 2.6 A min / typ / max
  [datasheet: S23 §6.5].
- **Bypass resistance:** 150 mΩ at 3.6 V [datasheet: S23 §6.5]. At the 965 mA
  kick peak it drops 0.145 V, so V_SYS ≥ 3.35 V in bypass [calculated], inside
  the ESP32-S3 3.0–3.6 V range [datasheet: S1].
- **Why one 2.7 V cell; why not lithium:** unchanged from v4.3 (no balancing;
  a Li-ion or LiFePO4 cell would bring a charging-safety scope the hold-up does
  not justify).

Gate 2 candidates: TPS61094 (**availability unverified**); KYOCERA AVX
**SCCT30B186SRB**, **18 F** (lead ruling), 2.7 V, +30 %/−10 %, Ø12.5 × 30 mm
(the same can as the 15 F SCCT30B156SRB) [datasheet: S15]
(**availability unverified**). The ESR and DCL used below are the series
figures quoted for the 15 F part in v5 (≤ 35 mΩ, ≤ 50 µA); **Gate 2 confirms
the 18 F row of S15**.

### 3.2 Sizing from the load budget (v5.1: 18 F, force-guided K_S)

**Two energy figures, never mixed.** **E_rail** is energy delivered on V_SYS
(bench B4 measures it). **E_cell** = E_rail / η_boost, with η_boost = 0.85
[estimate; bench P8]. The sizing compares cell-side need with cell-side
availability.

**Coil state during a C loss.** AC_FAIL drops COOL_FEED at once (§3.5), so a
cooling call releases K_C immediately. **v5.1: GAP also clears the K_S select
(SEL_d, §5.3), so K_S is released t_bbm (≤ 69 ms) after K_C's drive drops.**
Without that, cool + fan after AC_FAIL would hold K_M + K_S + K_G = 680 mW,
above heat + fan. With it, cool + fan holds 680 mW for ≤ 70 ms and then
364 mW (0.459 J over 1.2 s, against 0.749 J for heat + fan). The worst coil
load during the ride-through therefore stays **heat + fan, 624 mW**
[calculated, §2.2], and the v5 energy figures below are unchanged. No relay may be kicked while AC_FAIL is asserted (§5.4), so
no kick energy is drawn from the cell.

| Phase | Load on V_SYS | Duration | E_rail | E_cell (÷ 0.85) | Tag |
|---|---|---|---|---|---|
| Ride-through, everything running (Wi-Fi RX, CPU, panel full, sensors, coils heat + fan, coil logic) | 0.861 + 0.624 + 0.010 = **1.495 W** | **1.2 s**: firmware T_C_LOST 1.0 s, ordered all-off ≤ 0.1 s, 0.1 s margin | 1.794 J | **2.111 J** | [calculated] |
| **Backstop still calling after the ordered all-off** (worst case: the backstop is not ARM-gated; it ends at TRIP_PFHOLD, ≤ 1.60 s after AC_FAIL) | K_M + K_C held, 0.364 W | 0.4 s (1.2 → 1.6 s) | 0.146 J | **0.171 J** | [calculated] |
| Shutdown: calls off, persist state (≤ 0.3 s), one Wi-Fi publish (≤ 5.0 s), margin 0.2 s. Backlight off. | 0.70 W: 161 mA RX/CPU/logic = 0.53 W; TX bursts at 20 % duty add 0.16 W; coil logic 0.01 W | 5.5 s | 3.850 J | **4.529 J** | [calculated; TX duty estimate] |
| **Need** | | | **5.79 J** | **6.81 J** | [calculated] |
| **Design requirement, × 1.25, at the lowest "ready" voltage, end of life, 0 °C** | | | | **≥ 8.51 J** | [design limit] |

**The publish is best effort.** The budget funds one attempt; it does not
guarantee delivery. A failed or late publish never extends a call: the
hardware fail-off (§3.5) runs on its own timer. Publishing never relaxes a
hardware fail-off.

**Usable window of the cell** (unchanged from v4.3):

- **Top:** VCHG 2.5 V ± 2 % [datasheet: S23 §6.5], so a full cell is ≥ 2.45 V.
- **Ready floor (sizing point):** firmware holds "ready" until V_SUP measures
  below 2.30 V; with the ±35 mV uncalibrated tolerance the true voltage while
  "ready" is **≥ 2.265 V** (§3.7).
- **Bottom:** cell open-circuit voltage **1.75 V** [design limit]. At the
  shutdown-phase peak (0.53 W + TX 0.82 W = 1.35 W), I_SUP ≤ 1.4 A needs a
  terminal voltage ≥ 1.13 V; with the worst-case ESR 0.105 Ω [datasheet: S15
  35 mΩ, ×2 end of life; ×1.5 cold estimate] the OCV must be ≥ 1.28 V. 1.75 V
  is kept.

| Cell | Effective C, worst case (−10 % × 0.70 EOL × 0.95 at 0 °C) | Usable from the ready floor, 2.265 → 1.75 V | vs ≥ 8.51 J |
|---|---|---|---|
| 12 F (SCCS30B126SRB) | 7.18 F | 7.42 J | **fails** |
| 15 F (SCCT30B156SRB, Ø12.5 × 30) | 8.98 F | 9.28 J | passes, × 1.09 (v5 choice) |
| **18 F (SCCT30B186SRB, Ø12.5 × 30), adopted** | **10.77 F** | **11.1 J** | **passes: × 1.31 over the design target, × 1.64 over the need** |

[calculated: E = C_eff × (V1² − V2²) / 2.]

**Ride-through peak check (new in v5).** The ride-through phase carries the
coil holds, so its peak is the highest load the cell sees: 1.495 W + TX
(249 mA extra × 3.3 V = 0.82 W) = **2.31 W** [calculated]. At I_SUP ≤ 1.4 A
that needs a terminal voltage ≥ 1.94 V, so an OCV ≥ 1.94 + 1.4 × 0.105 =
**2.09 V** [calculated]. At the end of the 1.2 s ride-through, starting from
the ready floor, the 18 F cell is at √(2.265² − 2 × 2.111 / 10.77) =
**2.177 V** [calculated]: **87 mV of margin** (15 F: 2.159 V, 69 mV). The
brief cool + fan tail (680 mW coils for ≤ 70 ms after AC_FAIL) peaks at
2.37 W, needing OCV ≥ 2.14 V; the cell is then still within 10 mV of the
ready floor (≥ 2.25 V) [calculated]. Mitigations:

- firmware dims the backlight to ≤ 20 % at AC_FAIL (saves ≈ 0.26 W
  [estimate]); bench P8(d) measures the minimum V_SYS during a ride-through
  with TX bursts;
- if the margin is lost, the consequence is an M2 fail-off (V_SYS supervisor,
  all relays released), not a hazard. The publish is then lost and reported at
  the next boot (A21).

**v5.1:** with the 18 F cell the margin is × 1.31 over the design target,
better than v4.3's × 1.21.

### 3.3 Charge current and power-up inrush

- **Constant-current charge at 50 mA ± 20 %** [datasheet: S23 Table 7-3,
  §6.5 ICHG_ACY; at VIN 3.5 V an assumption checked by bench P8].
- **Start-up:** the TPS61094 pre-charges VOUT at 300 mA [datasheet: S23 §6.5,
  I_SS], inside the buck's 1.5 A. The AC inrush is set by R_inrush into
  C_bulk (2.9 A peak), not by the cell.
- **Time to charge (18 F):** worst case (23.4 F at 40 mA) **24.4 min** to
  2.5 V and **23.3 min** to the ready threshold [calculated:
  1.3 × 18 F × V / 40 mA]. Firmware's M17/A23 limit is **30 min** (lead
  ruling; v5: 25 min), so a healthy worst-case cell never raises it.
- **Effect on the VA budget:** + 0.20 W at the buck input at +20 % I_CHG
  (0.378 VA). The hardware inhibit (§2.2.1) keeps the total ≤ 4.04 VA.
- **Time to ready with the inhibit active, worst duty cycle** (lead ruling on
  v5.1) [calculated; bench P12]. Worst cell (23.4 F), worst I_CHG (40 mA), empty at
  power-up, **cool + fan held for the whole 30 min** (the only state the
  inhibit acts in), Wi-Fi RX continuous:
  - **Governed** (the baseline firmware: backlight ≤ 25 % with all four coils
    held, below the 35 % lower corner of BL_HI): the inhibit never asserts, so
    **ready ≤ 23.3 min**, 6.7 min inside the 30 min limit.
  - **Ungoverned** (governor absent or broken): charging pauses only while the
    backlight is above 40 % ± 5 %, i.e. in UX ACTIVE (60 s after the last
    touch). Ready ≤ 30 min holds if the backlight is bright for **≤ 6.7 min in
    total** in that 30 min (for example ≤ 6 separate touch sessions). A user
    who keeps the screen bright longer delays "ready"; control-spec counts
    only charge-allowed time towards M17, so no false A23 is raised, and the
    cost is hold-up energy only, never a call.
  - **Every other state**, including heat + fan and the backstop, charges
    without interruption: ready ≤ 23.3 min.
- **"Hold-up ready"**: ready at a measured V_SUP ≥ 2.39 V; not ready below
  2.30 V (§3.7). **Calls do not wait for "ready."**

### 3.4 Voltage and temperature derating

Unchanged from v4.3:

| Item | Rule | Tag |
|---|---|---|
| Cell voltage | 2.5 V = 93 % of 2.7 V. S15 rates 2.7 V to 65 °C, 2.3 V to 85 °C. | [datasheet: S15; design limit] |
| Cell temperature | ≤ **60 °C** true. Charging stops (CHG_INH) at a measured **57 °C**, resumes below 52 °C; open NTC reads hot; outside −20…+100 °C → NTC fault, treated as hot. | [design limit] |
| Placement | away from the relays, the buck, the room sensor and the backstop NTCs (§6.2). Bench TH2. | [design limit] |
| Low temperature | 0–40 °C room [assumption]; ESR × 1.5 at 0 °C is in the 1.75 V floor | [estimate] |
| Life | S15 qualification only (1000 h at 65 °C / 2.7 V; 500 000 cycles; ≥ 70 % C, ≤ 200 % ESR at end). **No service life in years is claimed.** The cell is a service item (M17). | [datasheet: S15] |
| Overvoltage | independent 2.65 V comparator opens Q_CELL, latched (M18) | [design limit] |
| Polarity | silkscreen and assembly drawing mark; incoming inspection | [design limit] |

**Health estimate (M17):** C_est = I_CHG_cal × Δt / ΔV from 0.9 V to 2.3 V on
calibrated units only. The 8.51 J target from the ready floor needs
C_eff ≥ 8.24 F at 0 °C, 8.67 F at room temperature, so with the ±6 % error
`F_HOLDUP_DEGRADED` is raised when **C_est < 9.2 F** [calculated]. **v5.1
(18 F adopted):** a cell at the datasheet end-of-life point
(18 F × 0.9 × 0.7 = 11.3 F) reads ≥ 10.6 F, so **no false alarm** over the
qualified life [calculated]. The v5 8.3 F threshold is retired.

### 3.5 Loss detection and the 2.0 s terminal deadline (F17, R11)

**Requirement:** **≤ 2.0 s from loss of 24 VAC at the thermostat input to
de-energised load terminals.** "De-energised" means the relay contact no longer
applies R to the terminal. v1 has no adapter, so there is no furnace-side term.

#### AC_FAIL detector (hardware; unchanged from v4.3)

A dedicated sense, **ACS**, takes R and C through its own diode pair, with a
100 kΩ load and a ≤ 20 µs RC filter, tapped at the input terminals before
R_inrush and the bridge [design limit; parts at Gate 2]. Two detectors, OR-ed:

| Detector | Condition | Threshold and tolerance | Why | Tag |
|---|---|---|---|---|
| **DEAD** (interruption) | \|v_RC\| below 6.4 V for > t_DEAD | 6.4 V ± 5 %; **t_DEAD = 3.0 ms ± 10 % (2.7–3.3 ms)**, retriggerable | a healthy sine is below 6.4 V around each zero crossing for 0.81 ms (30 VAC) to 1.48 ms (16.5 VAC) [calculated] | [design limit] |
| **LOWPK** (sag) | no half-cycle peak above V_LOW for > t_MP | **17.0 VAC ± 3 %**; **t_MP = 12.5 ms ± 10 % (11.25–13.75 ms)** | catches any single missing or low half-cycle | [design limit] |

**Dropout floor (R11).** Every interruption ≥ 3.3 ms sets AC_FAIL within
≤ 3.4 ms of its start; every sag below 16.5 VAC for ≥ 13.75 ms within
≤ 13.75 ms of the last good peak [calculated]. A notch < 2.7 ms is not
detected; bench P3 must show no FX coil dropout on such notches.

**AC_FAIL acts in hardware, independently of the MCU:**

1. **COOL_FEED off at once** and the **GAP** latch set. K_C releases
   ≤ 10 ms later (§5.5), so **Y is de-energised ≤ 10.1 ms after AC_FAIL**
   [design limit]. GAP tells firmware to restart compressor min-off from the
   event (R11, control-spec §2.4). **v5.1:** GAP also clears SEL_d, so K_S
   returns to the W1 side t_bbm after K_C's drive dropped (dry, §5.3).
2. **No new closes.** Every relay drive that is not already on is held off
   while AC_FAIL is asserted (§5.4). This includes the frost backstop. Relays
   already held stay held (W1 and G ride through); K_S is the one exception
   (item 1).
3. **IRQ** to the MCU.
4. Drives the **integrating hold timer**.

`Y_PF` (V_bus < 15 V) is kept as a second, independent COOL_FEED drop.

**Self-inflicted dip risk.** A contactor's inrush sags the transformer; if the
thermostat sees < 16.5 VAC for a full half-cycle, AC_FAIL drops the Y call
that caused it (fail-off; costs one min-off). Bench P3 measures it.

**Short interruptions that drop and re-pick a load (F17).** Any input gap
≥ 3.3 ms, or a sag ≥ 13.75 ms, sets GAP whether or not the load dropped. GAP is
the detection; firmware restarts min-off from it (§5.8 row 11). For a notch
< 2.7 ms, bench P3 must show that no FX coil drops out; if one does, the test
fails and the detector is redesigned.

#### Timers

| Symbol | Value | Enforced by | Tag |
|---|---|---|---|
| **AC_FAIL** | DEAD ∨ LOWPK | ACS comparators and two retriggerable timers | [design limit] |
| **GAP** latch | set by AC_FAIL; cleared only by CLR_YPF while AC_FAIL = 0 and PF = 0; blocks COOL_FEED while set | hardware latch | [design limit] |
| **T_C_LOST** (firmware) | AC_FAIL continuously **1.0 s** → ordered all-off (≤ 0.1 s); then PF asserted → shutdown, PF released → brown-out (stay up, calls refused until AC_FAIL clear ≥ 1 s and V_AC ≥ 19.2 VAC) | firmware | [design limit] |
| **T_HOLD_HW** | integrating hold timer, **1.30–1.60 s** from rest → `TRIP_PFHOLD` latch → **ARM cleared and the backstop blocked** (BS_EN term). Repeated dips accumulate. Independent of the MCU. | RC integrator + comparator | [design limit] |
| **V_SYS supervisor** | V_SYS < **3.10 V ± 1.5 %** → ARM cleared, every relay drive off, backstop off (M2) | supervisor | [design limit] |

#### Worst-case chain to the load terminals

Loss at t = 0, at the thermostat input. The worst case is a C-only loss (R still
live), because the loads stay powered through the contacts and only the
thermostat's timers end the call.

| Step | Y1 (cooling) | W1, G and the frost backstop | Source |
|---|---|---|---|
| Loss → AC_FAIL | ≤ 13.75 ms | ≤ 13.75 ms | [design limit] |
| AC_FAIL → drive off | ≤ 0.1 ms (COOL_FEED) | ≤ 1.60 s (T_HOLD_HW max) | [design limit] |
| Drive off → contact open (release with clamp, §5.5) | ≤ 10 ms | ≤ 10 ms | [design limit; datasheet release ≤ 3–5 ms, S30, S35] |
| **Total** | **≤ 23.9 ms** | **≤ 1.624 s** | [calculated] |
| Margin to 2.0 s | — | **≥ 376 ms (19 %)** | [calculated] |
| Same, with K_C or K_G welded (K_M opens at t_bbm after the drive drop, §5.4) | ≤ 13.75 + 0.1 + 69 + 10 = **≤ 93 ms** | 13.75 ms + 1.60 s + 69 ms + 10 ms = **≤ 1.693 s** | [calculated] |
| Normal path (firmware T_C_LOST + ordered off + release) | ≈ 24 ms | ≈ 1.12 s | [calculated] |
| Cell empty or missing | V_SYS collapses → supervisor ≤ 20 µs → release ≤ 10 ms | same | §5.4 |

**Single faults in the chain:**

- **Hold timer never trips** (open R): firmware ends calls at ≈ 1.12 s. Proof
  test at boot (P7). With a hung MCU too (a double fault), the normal calls end
  at M1 (≤ 1.85 s after the last kick), and **the frost backstop would not be
  ended by the hold timer**; it ends when V_SYS falls (M2) or when the room
  passes 5 °C. Stated, not claimed: a double fault.
- **ACS failed "AC present":** PF (V_bus < 15 V, 44–130 ms) is the backup
  start for firmware and drops COOL_FEED; the W1/G deadline then rests on
  firmware (≈ 1.13–1.23 s) and the rail supervisor. Found at boot by P7; the
  fast tick cross-checks AC_FAIL against V_AC (`F_PF_HW`).
- **ACS failed "AC absent":** Y never runs, ARM clears after 1.45 s, the
  backstop is blocked (TRIP_PFHOLD) → fail-off; firmware sees AC_FAIL with a
  healthy V_AC → `F_PF_HW`, raised as an alarm because the backstop is blocked.

**Why Y drops at once but W1 and G ride through:** unchanged from v4.3. A dip
that drops the contactor must restart compressor min-off (GAP); W1 and G ride
through up to T_C_LOST.

**Timer proof test P7 (boot, no call):** firmware forces AC_FAIL through TEST
and checks COOL_FEED low, GAP set, the IRQ, ARM low after **1.30–1.60 s**, and
BS_BLOCKED set while TRIP_PFHOLD is latched. Otherwise `F_PF_HW` (ARM
refused). The forced AC_FAIL is gated to ARM = 0 ∧ BACKSTOP_CALL = 0, so the
test never interrupts a backstop call.

### 3.6 Restart after a firmware shutdown (R1)

Unchanged from v4.3. **EN = VIN_OK ∨ RUN_HOLD**:

| Case | EN | Result |
|---|---|---|
| Input present | VIN_OK = 1 | Converter enabled whatever firmware does. |
| Input lost; ride-through and shutdown | RUN_HOLD = 1 | Boost from the cell; §4 sequence. |
| Last step, input still absent | RUN_HOLD released, MODE high | true shutdown [datasheet: S23 §7.3.2] |
| Input returns after the device went dark | VIN_OK = 1 | soft start, normal boot, all min-off timers; no firmware involvement |
| Input returns during the sequence | VIN_OK holds EN | firmware software-resets 1.0 s after the last step if V_SYS has not collapsed |
| MCU hangs with RUN_HOLD high, input absent | EN = 1 | calls already off (hold timer); the cell drains to its UVLO; harmless for an EDLC |
| Input lost before RUN_HOLD is set | EN = 0 | dark at once; outputs were off (ARM not yet set) |

VIN_OK is not a power-fail detector; AC_FAIL is. Gate 2 checks: TPS61094
start-up with MODE following V_SYS; the OR gate and supervisor parts; bench P10.

### 3.7 Measurement scaling and tolerance (R6)

Unchanged from v4.3 for V_bus, V_AC, ACS, V_SUP, the cell NTC and I_CHG
(ADC1 at ATTEN2, ±15 mV per reading [datasheet: S1 Table 5-6; estimate]).
Thresholds: `ac = low` below 18.7 VAC measured (released above 19.2 VAC);
AC_FAIL cross-check bands 19.0 / 15.0 VAC; PF cross-check 21.0 / 14.0 V;
V_SUP ready 2.39 V, not ready 2.30 V; cell charging stops at 57 °C measured.

**v5.2 (HD-16):** the baseline (S3 + QSPI panel, §8.2) uses an **external
8-channel SPI ADC**: V_bus, V_AC, V_SUP, cell NTC, V_REF, NTC1, NTC2 = 7, with
**1 spare** (reserved for v2, §7). The two backstop NTC nodes are read through
10 MΩ-isolated followers (§6.7), not the v5 4.7 MΩ + 100 nF path, whose
error from ADC input leakage was unbounded.

## 4. C loss and brown-out behaviour

| Situation | Electrical result | Thermostat behaviour |
|---|---|---|
| Notch < 2.7 ms | nothing detected | none; bench P3 shows no coil dropout |
| Gap ≥ 3.3 ms, or sag below 16.5 VAC for ≥ 13.75 ms, recovering in < 1.0 s | AC_FAIL: COOL_FEED off, GAP set, no new closes; C_bulk or the cell carries V_SYS; held relays stay held | **no reset**; W1, G and a backstop call continue. Y stops; firmware restarts Y min-off from the GAP time. **Expected operation, not a fault.** |
| AC_FAIL ≥ 1.0 s with **PF asserted** (C loss confirmed) | the cell carries V_SYS | **Shutdown:** (1) all calls off in order (Y, W1, G), firmware clears REQ and ARM (≤ 0.1 s); a backstop call continues until TRIP_PFHOLD (≤ 1.60 s after AC_FAIL); (2) persist state, `power_lost`, and BACKSTOP_TRIPPED if set (≤ 0.3 s); (3) backlight off; one best-effort publish, ≤ 5.0 s; (4) release RUN_HOLD → true shutdown. |
| AC_FAIL ≥ 1.0 s with **PF released** (brown-out) | the buck carries V_SYS | ordered all-off; device up; `ac = low`; calls refused until AC_FAIL clear ≥ 1 s and V_AC ≥ 19.2 VAC. **The backstop is blocked by TRIP_PFHOLD until firmware clears it** (CLR_BLK at re-arm); with the MCU hung it stays blocked → BS_BLOCKED visible (§6.4). |
| AC_FAIL ≥ 1.30–1.60 s with firmware hung | hold timer clears ARM and blocks the backstop | all outputs off ≤ 1.624 s from the loss (§3.5) |
| Power returns during the shutdown | VIN_OK holds the converter on | sequence completes; software reset; normal boot |
| Cell not "ready" | ride-through and publish not assured | all-off still assured in hardware; the alert is reported at the next boot (A21) |
| C present, R–C between 17 and 18.7 VAC | V_AC sense | warning; new normal calls refused below 18.7 VAC measured. The backstop is not gated by V_AC (only by AC_FAIL), so it may still call between 17 and 18.7 VAC. |
| R/C swapped at the thermostat | the bridge accepts it; PCT sees nothing | commissioning fault; ARM refused |

**TRIP_PFHOLD and the backstop after recovery.** TRIP_PFHOLD is a latch, so a
real C loss leaves the backstop blocked until firmware re-arms. That is
intended: after a supply failure the device must come up through its boot
tests (P7, PCT) before anything closes. **A power-up clears every latch** (POR),
so a full outage and return does not leave the backstop blocked; only a
brown-out with a hung MCU can, and it is then visible as BS_BLOCKED (HA alarm).

**Firmware power states:** powered, ride-through, brown-out, shutdown, dark
(unchanged). **OTA's only electrical rule:** the restart happens only in
control-spec §2.5's no-pending-demand idle state (every channel `NOT_CALLING`,
no pending demand including frost and fan overrun, no commissioning step or
daily self-test running, ARM settled) **and with BACKSTOP_CALL = 0**. Never in
ride-through, brown-out or shutdown.

**No RTC** (lead ruling). **Restart** after the device went dark is in
hardware (§3.6).

## 5. Output switching: relays, interlock, read-back and fault matrix

### 5.1 Relay survey and life verdict (Functional 10)

**Requirement** (requirements Functional 10 at `a2ecadd`, lead ruling on v5):
sealed PCB relays from a major manufacturer. Electrical life at the real
24 VAC inductive load (contactor coil, gas valve or fan relay coil: roughly
0.1–1.5 A with inrush), with contact protection: **target 1,000,000
operations; minimum, backed by a published curve, 300,000 operations at 1 A
inductive** (about 17 years at an average of 2 cycles per hour on the shared
call relay). No surveyed datasheet states life at 24 VAC, so **Gate 2 asks the
maker for 24 VAC inductive data** before the BOM is frozen. **The heat/cool
steering relay is force-guided.** Firmware counts operations per relay. Stuck
or welded contacts must be detected by read-back.

**What the load is** [assumption; site values unknown]: a 24 VAC coil or a
furnace-board input. Inrush is typically 2–4 × the sealed current for an
AC contactor coil, and a board input draws far less. Most thermostat loads are
≤ 0.5 A sealed [assumption]. The lead's 1.5 A is taken as the inrush ceiling.

**Survey** (all datasheets accessed 2026-12-10; Panasonic and TE datasheets
could not be retrieved by the automated fetch, so they are not assessed):

| Part | Seal | Contact | Coil (5 V) | Operate / release max | Published electrical life (the closest to our load) | Source |
|---|---|---|---|---|---|---|
| Omron **G5Q-1A4** | sealed (1a version) | SPST-NO | 40 mA, 125 Ω, 200 mW; must operate 75 %; holding ≥ 40 % of rated after ≥ 100 ms at rated | 10 / 5 ms | list only, no curve: 200 k at 3 A 125 VAC resistive. Mechanical 10 M. Minimum load 10 mA at 5 VDC (P level). | S30 |
| Omron **G5LE** | flux-tight / sealed options | SPDT / SPST | 400 mW | 10 / 5 ms | curve: ≈ 0.45 M at 1 A, 120 VAC **inductive** cosφ 0.4; ≈ 0.3 M at 2 A. 100 k minimum at rated. P level 100 mA. | S31 |
| Omron **G6B-1114P-US** | sealed | SPST-NO | 200 mW class | — | curve at 250 VAC **inductive**: ≈ 1 M at 0.3 A, 0.3 M at 1 A, 0.1 M at 2 A. 100 k minimum at rated; mechanical 50 M. | S32 |
| Omron **G2RL-24** (v5 K_S; **rejected in v5.1: not force-guided**) | flux-tight; sealed RT III ratings "contact Omron" (**unverified**) | **DPDT** | 62.5 Ω, 400 mW; must operate 70 %; **holding ≥ 55 % of rated** after ≥ 100 ms at rated | 15 / 5 ms | not needed (K_S switches no current, §5.3). Dielectric coil–contact 5 kV; **between contacts of different poles 2,500 VAC**. | S33 |
| Omron G5NB | flux-tight | SPST | — | — | resistive curve only (≈ 0.35 M at 1 A 125 VAC). Not selected. | S34 |
| **Finder 50.14** (force-guided, **EN 61810-3 type A**) | **RT III wash-tight** | **2 NO + 2 NC** (…4220) or 3 NO + 1 NC, 8 A AgSnO2; every contact force-guided | **DC 12/24/48/110 V only**; 12 V: 180 Ω, 66.6 mA, 0.8 W; operate 0.75–1.2 UN (9–14.4 V); **holding 0.4 UN**; drop-out 0.1 UN | 10 / 4 ms; bounce NO/NC 2/10 ms | AC15 curve: ≈ 1 × 10⁵ at 1 A (read from the graph [estimate]); AC1 rated-load 100 k; **mechanical 10 M**. Minimum load 50 mW (5 V / 10 mA). Coil–contact reinforced, 6 kV (8 mm); **between adjacent contacts basic, 2500 VAC**; open contacts 1500 VAC. −40…+70 °C. 40 × 13 × 16.5 mm. | S36 |
| **Finder 50.12** (force-guided, **EN 61810-3 type B**) | RT II flux-proof | 2 CO, 8 A; **only 1 NO + 1 NC (11-14 with 21-22, or 11-12 with 21-24) may be used as the force-guided pair** | **5 V available**: 35 Ω, 143 mA, 0.7 W; holding 0.4 UN | 10 / 4 ms | AC1 rated-load 100 k; mechanical 10 M; min load 500 mW (10 V / 10 mA) for AgNi | S36 |
| **Finder 40.31** (40.51 at 5 mm pitch) | RT II standard; **RT III wash-tight option** (ordering digit D = 1) | SPST-NO or SPDT, 10 A AgNi | **sensitive DC 0.5 W** (code 7); holding 0.4 UN, drop-out 0.1 UN | 10 / 3 ms (sensitive; table values) | **AC15 curve (230 VAC): ≈ 1 × 10⁶ at ≈ 0.8 A; ≈ 3 × 10⁵ at 2 A.** AC1 rated-load life 200 k. Mechanical 20 M (40.51) / 10 M (40.31). Minimum load 300 mW (5 V / 5 mA). Coil–contact 6 kV impulse. Ambient −40…+85 °C. | S35 |

**Why AC15 matters.** AC15 is the IEC 60947-5-1 utilisation category for
control of AC electromagnetic loads; its test makes **10 × Ie** and breaks
1 × Ie at a low power factor [standard; **IEC 60947-5-1 not retrieved**:
confirm with Finder]. A curve point of 1 × 10⁶ at Ie ≈ 0.8 A and 230 VAC
therefore covers making up to ≈ 8 A and breaking 0.8 A inductive at ten times
our voltage. A 24 VAC coil with ≤ 1.5 A inrush and ≤ 0.8 A sealed is a lighter
duty on every axis. Arc energy at break falls steeply with voltage, and below
the arc voltage of AgNi contacts (roughly 12 V [estimate]) much of the 24 VAC
half-cycle draws no arc at all.

**Verdict, honestly stated:**

1. **No surveyed datasheet states electrical life at 24 VAC.**
2. **Minimum (300,000 at 1 A inductive, published curve): met by K_C and K_G.**
   The Finder 40 AC15 curve gives ≈ 7 × 10⁵ at 1 A (read from the graph,
   between ≈ 1 × 10⁶ at 0.8 A and ≈ 3 × 10⁵ at 2 A) [datasheet curve: S35;
   reading an estimate], at 230 VAC. The Omron G6B curve gives 0.3 × 10⁶ at
   1 A, 250 VAC inductive [datasheet: S32], exactly at the minimum.
3. **Target (1,000,000): supported by inference, not demonstrated.** The only
   surveyed curve that reaches 1 × 10⁶ at an inductive current ≥ 0.8 A is
   Finder 40 AC15, at 230 VAC; by the argument above ≥ 1 × 10⁶ at our load is
   **likely [estimate]**.
4. What that means in service [calculated]: K_C carries every heat **and**
   every cool cycle. At a continuous 6 cycles per hour, 0.3 × 10⁶ lasts
   5.7 years and 1 × 10⁶ lasts 19 years; at an average of 2 cycles per hour,
   17 and 57 years.
5. **Gate 2 enquiry (lead ruling; before the BOM is frozen):** ask **Finder**
   (40.31 for K_C/K_G; 50.14 for K_S) and **Omron** (G5Q for K_M; G6B as the
   alternate) for electrical-life data at **24 VAC inductive, 0.1–1.5 A with
   2–4 × inrush, cosφ ≈ 0.4**, with the contact TVS fitted, and for the
   coil-resistance tolerance of the 40.31 sensitive and 50.14 12 V coils. A
   life test (1 × 10⁶ cycles at 6 s per cycle ≈ 70 days) stays **outside the
   bench plan**. **Relay life is cited, not bench-tested.**
6. **Operation counters:** firmware counts closes per relay (K_M, K_C, K_G,
   K_S) in NVS and reports them to HA, so service life is tracked against the
   cited figures (control-spec, §9.1).
7. **Availability is unverified for every part.**

**Chosen parts (Set B)** [design limit; Gate 2 confirms]:

| Role | Part | Why |
|---|---|---|
| **K_M** master (dry: never makes or breaks load current in normal operation, §5.4) | Omron **G5Q-1A4 DC5** | sealed, low coil power (104 mW held); only mechanical life matters (10 M) |
| **K_C** call contact (heat and cool) | **Finder 40.31 RT III, 5 V sensitive coil**, NO, AgNi (constructed order code 40.31.7.005.1321 — **confirm with Finder**) | the life evidence above |
| **K_G** fan | same as K_C | same |
| **K_S** steering (heat/cool), **force-guided** | **Finder 50.14.9.012.4220** (2 NO + 2 NC, EN 61810-3 type A, 12 V DC coil, AgSnO2, RT III) | the only surveyed force-guided relay with two NO and two NC contacts, all guided: NO1/NC1 steer the load, NO2/NC2 steer the K_C coil feed (§5.3). Switches no current (its AC15 life, ≈ 1 × 10⁵ at 1 A, is why it must stay dry; M4 enforces it). Needs the V_KS supply (§5.4). |

**Set A** (G5Q for K_C and K_G as well) saves 0.7 VA (§2.2) but has only a
resistive life list, so it does not meet the published-curve minimum and is
not recommended.

**Why the 50.14 and not the alternatives (force-guided K_S, lead ruling):**

| Option | Force-guided claim | Cost | Verdict |
|---|---|---|---|
| **A. Finder 50.14 2 NO + 2 NC, 12 V coil (chosen)** | **All four contacts guided** (type A): W1/Y1 load pair **and** HEAT_FEED/COOL_FEED coil-feed pair | a V_KS boost (12 V kick, 6.6 V hold) and C_KS; +0.11 W hold vs the G2RL; 40 × 13 × 16.5 mm | **chosen** |
| B. Finder 50.12 2 CO, 5 V coil | only **one** NO + NC pair may be claimed (type B). Wired as v5 (pole A = load CO, pole B = coil-feed CO), the claimable pair is **Y1 (11-14) with HEAT_FEED (21-22)**: a welded Y1 contact keeps HEAT_FEED open, so heat and the backstop can never feed K_C onto Y1. **W1 + Y1 overlap then still rests on the pole-A changeover geometry**, as in v5. | no new rail (5 V kick, 3.42 V hold = 0.68 UN, 371 mW); 29 × 12.4 × **25 mm tall** | fallback if mechanical cannot take the 50.14 length or the lead rejects V_KS |
| C. Two separate relays | not guided to each other | — | rejected: does not meet "force-guided" |
| D. Omron G7SA / Panasonic SF series | likely 2a2b with lower coil voltages | — | **datasheets not retrieved** (automated fetch blocked, 403); Gate 2 may revisit |

**Rejected:**

- **Latching relays:** the safe state would need stored energy to reach
  (a reset pulse); a monostable relay opens on any loss of drive.
- **RC snubbers across the contacts:** 0.1 µF at 30 VAC passes ≈ 1.1 mA, more
  than 100 × the no-call limit (§5.7).
- **24 V coils driven from V_bus:** no kick/hold economy (full rated power),
  the coils would drop on every dip that W1 and G should ride through, and
  V_bus reaches 41 V at 30 VAC, beyond a 24 V coil's 1.5 UN [calculated].

**Contact protection.** A low-capacitance bidirectional TVS across K_C, K_G and
K_M (stand-off ≥ 45 V, ≤ 150 pF, ≤ 1 µA DC leakage) [design limit; part at
Gate 2]. It clamps the coil's inductive kick at break, which limits the
voltage across the opening gap. At 24 VAC the current zero ends any arc within
8.3 ms. K_S has no TVS: it never switches current. **The protection that
matters most is the topology:** K_M is dry, K_S is dry, and K_C/K_G switch
only the load. K_S coil-feed contacts (NO2/NC2) carry the K_C coil current
(5 V kick, 3.42 V hold, ≤ 111 mA) but never switch it (Q_KC is off whenever
K_S moves); the 3.42 V hold is below the 50.14's 5 V minimum *switching*
voltage, which does not apply to a contact that only carries current. The
5 V kick wets the contact each close; bench R1 records its voltage drop.

### 5.2 Topology

```
R ─ F1 ─ R_bus(shunt) ─[ K_M (NO) ]─ Rh_sw ─┬─[ K_C (NO) ]─ HC ─┬─ K_S NC1 ─ W1
                         TVS_M, MS            │   TVS_C, CC        └─ K_S NO1 ─ Y1   (force-guided pair)
                                              └─[ K_G (NO) ]──────────────────────────── G
                                                  TVS_G, CG
Read-back: MS across K_M, CC across K_C, CG across K_G (≥ 10 MΩ strings);
           TS_W1, TS_Y1, TS_G from each terminal to C (≥ 10 MΩ strings).
```

- **Two contacts in series in every load path** (K_M plus K_C or K_G). A
  single weld therefore cannot hold a call: the other contact still opens.
- **K_S de-energised selects W1.** The frost backstop never energises K_S.
- **W1 and Y1 are fed by separate force-guided contacts** of K_S: NC1 to W1,
  NO1 to Y1, both commons on HC. By EN 61810-3, a welded NO keeps every NC
  open and a welded NC keeps every NO open, so W1 and Y1 are never both
  connected to HC, even with a weld (§5.3).
- **Master still needed?** Yes. With relays, the dominant failure is a weld.
  K_M is the second contact that contains it, and it gives the welded-contact
  read-back (§5.6) a reference. It costs 104 mW and one relay.

### 5.3 Hardware heat/cool interlock

**K_S is force-guided** (lead ruling; Finder 50.14.9.012.4220, EN 61810-3
type A, all four contacts guided [datasheet: S36]). "Pole A" and "pole B" in
earlier versions are now two **contact pairs**, each an NC and an NO with
their commons joined:

```
Load pair (24 VAC):   HC ─┬─ NC1 ─ W1           Coil-feed pair (logic):  K_C coil (+) ─┬─ NC2 ─ HEAT_FEED
                          └─ NO1 ─ Y1                                                └─ NO2 ─ COOL_FEED
K_C coil (−) → low-side driver Q_KC
```

**What force guidance adds** (EN 61810-3: if a make contact fails to open, no
break contact can close, and vice versa, with a contact gap ≥ 0.5 mm
[standard; **EN 61810-3 not retrieved**; Finder states compliance, S36]):

| Single fault | Guided consequence | Result | Seen by |
|---|---|---|---|
| NO1 (Y1) welded | NC1 (W1) and NC2 (HEAT_FEED) stay open | **heat and the backstop cannot feed K_C**; Y1 never energised by a heat request; cooling still possible | KS_POS "cool side" with K_S undriven → M7 scope: W1 blocked → BS_BLOCKED |
| NC1 (W1) welded | NO1 (Y1) and NO2 (COOL_FEED) stay open | no cooling; heat unaffected | M7 on a cool request → BLOCK_Y1 |
| NO2 (COOL_FEED) welded | NC1 and NC2 stay open | no heat, no backstop | KS_POS, M7 → W1 blocked |
| NC2 (HEAT_FEED) welded | NO1 and NO2 stay open | no cooling | KS_POS, M7 → BLOCK_Y1 |
| Contact deformed to bridge | **not possible as a single fault**: W1 and Y1 are on separate contacts, not on one blade | — | — |

**W1 + Y1 overlap at the terminals is 0 for any single fault, a weld
included** [design claim resting on the type A property, S36]. This replaces
v5's "keeps the form-C geometry" claim.

**Coil level (NO2/NC2).** The coil-feed pair steers the K_C coil feed:

- K_C can be energised only when **K_S is in the position that matches the
  active feed, and** Q_KC is on. Two independent elements are needed, so no
  single driver fault energises K_C.
- **A K_S stuck in the wrong position (welded, jammed or with an open coil)
  feeds K_C from the inactive feed, so K_C stays open: M7 (commanded, not
  energised), never a wrong call.** With force guidance, the load pair and the
  coil-feed pair cannot disagree through a weld. A broken guide (a mechanical
  failure outside the standard's single-fault model) is still caught by the
  terminal senses within ≤ 60 ms (M6, §5.9).
- The K_C coil current (≤ 111 mA) wets the coil-feed pair; the 50.14 minimum
  load is 50 mW (5 V / 10 mA) [datasheet: S36].
- **Position check at idle** (dynamic PCT, §5.6): with Q_KC off, enable one
  feed and a switched 330 Ω check load (≥ 10 mA wetting); the K_C coil (+)
  node shows which coil-feed contact is made (KS_POS bit).

**Feeds and drive logic** (hardware; REQ, ARM and WDI are glitch-free,
non-strapping GPIOs with pull-downs [datasheet: S1]):

```
Q_ARM      = high-side switch, on only while ARM = 1; feeds the K_S coil, the K_G coil and COOL_FEED
HEAT_FEED  = (ARM ∧ REQ_W1 ∧ ¬REQ_Y ∧ ¬BLOCK_W1) ∨ BS_EN                  (§6.4)
COOL_FEED  = Q_ARM ∧ REQ_Y ∧ ¬REQ_W1 ∧ ¬Y_PF ∧ ¬GAP ∧ ¬AC_FAIL ∧ ¬BLOCK_Y1 ∧ ¬BS_CALL ∧ V_KS_PG
SEL_d      = REQ_Y ∧ ¬REQ_W1 ∧ ¬BS_CALL ∧ ¬GAP                               (K_S wanted position; v5.1 adds ¬GAP)
SEL        = latch of SEL_d, transparent only while K_C has been undriven ≥ t_bbm
K_S drive  = SEL ∧ STRETCH(ARM, t_bbm)          (fed through Q_ARM)
Q_KC on    = (HEAT_FEED ∨ COOL_FEED) ∧ STABLE(K_S drive, t_bbm) ∧ K_M driven ≥ t_bbm ∧ NEWCLOSE_OK(KC)
K_G drive  = ARM ∧ REQ_G ∧ PRESENT_G ∧ ¬BLOCK_G ∧ K_M driven ≥ t_bbm ∧ NEWCLOSE_OK(KG)   (fed through Q_ARM)
K_M drive  = ((ARM ∧ any channel request) ∨ BS_EN), released t_bbm after the last channel drive drops;
             dropped at once by TRIP_M6 or TRIP_M8
NEWCLOSE_OK(x) = ¬AC_FAIL, or x is already driven (no new closes during AC_FAIL)
STRETCH(x, t) = x, or x was high within the last t;  STABLE(x, t) = x has not changed for t
t_bbm = 60 ms ± 15 % (51–69 ms): guaranteed ≥ 50 ms. The single sequencing/dead-time value.
```

- **REQ_W1 and REQ_Y both high → no call** (each term excludes the other).
- **K_S never switches current:** it may change only after K_C has been
  undriven ≥ t_bbm (≥ K_C release ≤ 10 ms + margin), and K_C may close only
  after the K_S drive has been stable ≥ t_bbm: ≥ 50.14 operate 10 ms + NO
  bounce 2 ms [datasheet: S36], or its diode-clamped release **≤ 35 ms**
  [design limit, bench R1] + NC bounce 10 ms [datasheet: S36] = **≤ 45 ms**,
  inside t_bbm min 51 ms (6 ms margin) [calculated].
- **V_KS_PG** (V_KS above 6.0 V, §5.4) gates COOL_FEED: a failing V_KS drops
  K_C before K_S can lose its hold (§5.4).
- **K_M stays dry:** it closes t_bbm before any channel and opens t_bbm after
  the last channel drive drops. It breaks current only on a trip (M6, M8) or
  a weld.
- **A hung MCU or WDO** clears ARM, which turns Q_ARM off. K_S, K_G and
  COOL_FEED lose their supply regardless of any driver state, and HEAT_FEED's
  ARM term drops. Only the backstop term (BS_EN) remains (§6).
- **M4 (redefined): a K_S drive change while K_C is driven or CC shows K_C
  closed** → TRIP_M4 (ARM cleared, backstop blocked, INSTALLER). It detects a
  sequencer fault that would make K_S switch under load.
- **Residual on V_SYS collapse (M2) during cooling.** All drives drop at once.
  K_C (fast clamp, ≤ 10 ms) opens; K_S is held by C_KS for ≥ 20 ms after its
  supply stops (§5.4), so K_S moves after K_C by design. **The W1 pulse is
  expected to be 0; bench R10 measures it.** The remaining exposure is a V_KS
  output **short** (C_KS discharged at once) during cooling: K_S releases at
  once, its coil-feed pair removes K_C's feed at the same moment, and W1 can
  see HC for at most K_C's release time (**≤ 10 ms**) [estimate]. No W1 + Y1
  overlap arises in either case (force-guided).

### 5.4 Coil drive, watchdog and ARM chain

- **V_COIL:** a 5.0 V boost from V_SYS, ≥ 300 mA, **enabled by the V_SYS
  supervisor (not a GPIO)**. It supplies the **kick**: each coil gets 5.0 V
  for **≥ 150 ms** from its own kick monostable when its drive turns on
  (individual timers, not a shared rail).
- **Hold:** after the kick, K_M, K_C and K_G are held from V_SYS through a
  low-drop path: ≥ 3.05 V at the supervisor threshold (§3.5), so **≥ 61 % of
  rated** [calculated]. That meets the G5Q (40 %) and Finder 40 (40 %)
  holding voltages [datasheet: S30, S35]. Both datasheets require the holding
  reduction only after ≥ 100 ms at rated voltage, which the 150 ms kick gives.
- **V_KS (new in v5.1, K_S only).** A small boost from **Q_ARM** (so a hung MCU
  or WDO removes it), enabled by the K_S drive:
  - **kick 12.0 V ± 3 %** for ≥ 150 ms from the K_S kick monostable
    (operate ≥ 9 V = 0.75 UN [datasheet: S36]; ≥ 11.6 V gives margin for a
    hot coil);
  - **hold 6.6 V ± 3 %** (0.55 UN; a switched feedback divider). The holding
    voltage is 0.4 UN = 4.8 V [datasheet: S36], so the hold survives a coil
    resistance rise of × 1.33 at the −3 % corner (≈ +85 K of copper rise)
    [calculated];
  - **OVP ≤ 14.4 V** (UMAX = 1.2 UN [datasheet: S36]) [design limit];
  - **C_KS ≥ 2.2 mF** at the output: if V_KS stops (supply removed, boost
    stopped), C_KS keeps the coil above the hot holding voltage (5.55 V at
    +40 K) for ≥ 20 ms from the PG threshold [calculated: 1.76 mF (−20 %) ×
    0.45 V / 37 mA];
  - **V_KS_PG** = V_KS > 6.0 V, gates COOL_FEED (§5.3), so K_C releases
    (≤ 10 ms) before K_S can drop;
  - the K_S coil has a diode-only clamp; release ≤ 35 ms [design limit, R1].
  - **Failure modes:** V_KS low or open → K_S cannot operate → cooling
    unavailable (M7, BLOCK_Y1), fail-off; V_KS high → OVP; V_KS shorted → see
    the M2 residual (§5.3). Coil power from V_SYS: 1.046 W kick, 0.316 W hold
    (η 0.85 [estimate]).
- **Release clamps:** K_C, K_G and K_M use diode + Zener (fast release; the
  release-time design limit is **t_rel ≤ 10 ms**, bench R1); K_S uses a diode
  only (≤ 35 ms; on a supply collapse C_KS also delays it, so it moves after
  K_C).
- **Watchdog: TPS3430**, unchanged contract (F18) [datasheet: S19]:
  CWD open, SET0 = SET1 = 1 strapped. Window lower boundary tWDL 680 / 800 /
  920 ms, upper tWDU 1360 / 1600 / 1840 ms (min / typ / max). **Only a falling
  WDI edge is a kick.** **WDO clears ARM and resets the MCU.**

| WDI item | Requirement | Margin |
|---|---|---|
| Idle level | low between kicks (pull-down; low during reset and boot) | — |
| Kick | one high pulse of **10–100 µs** per valid fast tick; exactly one falling edge per tick | ≥ 200 × the 50 ns minimum pulse |
| Edge spacing | target 1000 ms; never < **950 ms** | 30 ms after tWDL max |
| Late tick | if the next edge would fall > **1300 ms** after the previous one, emit none and let WDO fire | 60 ms before tWDU min |
| First kick | after tRST and the first complete fast tick | per S19 |
| Source | the control task's GPIO write only; no LEDC/RMT/MCPWM/GPIO-matrix route (build-time check) | — |

- **V_SYS supervisor (M2):** V_SYS < 3.10 V ± 1.5 % (3.05–3.15 V), push-pull,
  ≤ 20 µs → ARM cleared, every coil drive off (including the backstop's), and
  V_COIL disabled. **The relays then release within t_rel: ≤ 10.1 ms from the
  threshold to open contacts** [calculated]. The v4 TPSI3050 loss-of-supply
  question no longer exists: a relay with no coil current opens.
- **C_SYS ≥ 1000 µF** on V_SYS is kept, so the supervisor and the drive logic
  act while the logic rail is still valid.

### 5.5 Timing (relay operate/release replace switch timings)

| Quantity | Value | Basis |
|---|---|---|
| Operate, max | G5Q 10 ms; Finder 40 (sensitive) 10 ms; Finder 50.14 10 ms | [datasheet: S30, S35, S36] |
| Release, max (datasheet) | G5Q 5 ms; Finder 40 3 ms; Finder 50.14 4 ms | [datasheet] |
| Bounce, K_S | NO 2 ms, NC 10 ms | [datasheet: S36] |
| **t_rel**, release with our clamp (K_C, K_G, K_M) | **≤ 10 ms** | [design limit; bench R1] |
| K_S release, diode only | **≤ 35 ms** (+ 10 ms NC bounce = ≤ 45 ms < t_bbm min 51 ms) | [design limit; bench R1] |
| Kick | ≥ 150 ms at 5.0 V (K_S: 12.0 V) | [design limit] |
| **t_bbm** | **60 ms ± 15 % (51–69 ms)**; the single value for the K_M lead, the K_M lag, the K_S change and K_S settling | [design limit] |
| t_seen (sense persistence) | 18–22 ms | [design limit] |
| t_gate (mismatch detectors armed after K_M closes) | 22.5–27.5 ms | [design limit] |
| Release check window | t_rel + t_seen ≤ 32 ms, inside t_bbm min 51 ms | [calculated] |

### 5.6 Read-back, idle detectors and the pre-close test

**Senses** (each a ≥ 10 MΩ string into one comparator; "seen" = a voltage
peak above ≈ 15 % of the 20 VAC minimum peak within t_seen; polarity is no
longer resolved):

| Sense | Across | Idle, healthy (K_M open) | During a call (K_M closed) |
|---|---|---|---|
| MS | K_M | seen (≈ 2/3 of V_RC: MS string over CC ∥ CG to the loads) | not seen |
| CC | K_C | seen (≈ 1/3) | not seen if K_C is closed; seen if open |
| CG | K_G | seen (≈ 1/3) | not seen if K_G is closed; seen if open |
| TS_W1 / TS_Y1 / TS_G | terminal to C | not seen with a load (≤ 1 MΩ); **seen if the terminal is open** | seen if energised |

String ratios are chosen at Gate 2 so that an absent G terminal (Sun Peaks:
CG in series with TS_G) still reads CG "seen" [design limit; bench R5].

**Continuous hardware idle detectors** (new in v5). They run whenever K_M has
been undriven for ≥ t_bbm + t_rel + t_seen, with no MCU involvement:

| Detector | Condition | Sets | Meaning |
|---|---|---|---|
| **WELD_DET** | MS seen ∧ (¬CC ∨ ¬CG) | **LATCH_M5** | K_C or K_G closed while undriven: a weld, or a driver/feed fault. **K_C and K_G cannot be told apart at idle** (both share Rh_sw), so it blocks all channels, the backstop included. |
| **MASTER_DET** | ¬MS ∧ (CC ∨ CG) | **LATCH_M5b** | K_M closed while undriven |

- Both latches are set-dominant, powered from V_SYS, cleared only by CLR_BLK,
  and CLR_BLK works only while ARM = 0. A persistent fault sets them again
  within t_seen. BLK_TEST does not set them (they are proved by bench R5 and by
  the dynamic PCT).
- **PCT_VALID:** after power-up, nothing may close (backstop included) until
  the detectors have run ≥ 100 ms [design limit].
- **Release check** (every channel drive drop): CC/CG must reappear within
  t_rel + t_seen. If not → LATCH_M5; K_M opens anyway at t_bbm, so the terminal
  is de-energised **≤ 79 ms** after the drive drop [calculated: 69 + 10].
- **Firmware attribution aid** (diagnostic only): with LATCH_M5 set, firmware
  drops ARM; if the signature clears, the cause was on the Q_ARM side (a K_G
  driver), not a weld. The latch stays until CLR_BLK.
- **A K_G weld or driver short also blocks the backstop.** At Sun Peaks
  (no G) K_G is never driven.

**Pre-close test (PCT)** before every K_M close (normal path) and at boot: the
idle detector outputs plus TS_x.

| Signature | Meaning | Result |
|---|---|---|
| MS, CC, CG seen; TS of every present terminal not seen | healthy | PERMIT |
| LATCH_M5 | K_C/K_G closed | no close; `F_STUCK_ON` (M5) |
| LATCH_M5b | K_M closed | no close; `F_MASTER_SHORT` (M5b) |
| TS_x seen for a present terminal | open load or input > ≈ 1 MΩ | BLOCK_x (M16); others allowed |
| nothing seen, R–C present | every load open, or R/C swapped | commissioning fault |
| sense self-test clamp does not clear SEEN | detector stuck | `F_READBACK_HW` |

**Dynamic PCT** (boot and daily, idle, K_M open, BACKSTOP_CALL = 0): actuate
each relay in turn with K_M open and check the matching sense changes on
operate and returns on release (K_M: MS; K_C: CC; K_G: CG; K_S: KS_POS via
the NO2/NC2 coil-feed pair). This proves coil, driver, kick, operate and release for every relay.
No terminal is energised: with K_M open, only the ≥ 10 MΩ strings conduct.

**During a call:** the energised terminal must show TS seen, and the other
selected-by-K_S terminal must not. A wrong terminal (the K_S load and
coil-feed pairs disagree: a broken guide, outside the type A single-fault
model) → M6.

**Coil continuity (new, answers UX v7 (a)).** Each coil carries a ≤ 50 µA
bias at idle from V_SYS through a resistor, far below any must-operate
current; a comparator on the coil's low side gives **COIL_OK_x** (four bits,
live). An open coil is visible within ≤ 1 s instead of at the next dynamic
PCT [design limit]. The bias is on the coil side, insulated from the
contacts, so it adds nothing to the no-call budget (§5.7).

**Limits.** Read-back proves the thermostat's contact state only. It cannot
see load current or whether the equipment runs.

### 5.7 No-call limit (≤ 8 µA)

**≤ 8 µA rms into any non-calling terminal at 30 VAC and 40 °C, all paths at
once** [design limit; basis unchanged: FX-E4 220 kΩ, 1.8 V ÷ 220 kΩ].
**Snubbers across contacts count as leakage**, so RC snubbers are forbidden
(§5.1).

| Path | Allocation | Basis |
|---|---|---|
| Open relay contact (≥ 1000 MΩ insulation resistance) | ≤ 0.1 µA | [datasheet: S30 1000 MΩ; 30 V / 1000 MΩ = 0.03 µA. Finder 40/50 insulation resistance **not stated in the retrieved data**: assumed ≥ 1000 MΩ, Gate 2 enquiry; bench N2 measures the total] |
| Read-back strings, ≥ 10 MΩ | ≤ 3 µA | [calculated] |
| TVS across K_C (and K_M in series when K_M is open): ≤ 150 pF, ≤ 1 µA DC | ≤ 2 µA | 150 pF at 60 Hz = 17.7 MΩ → 1.7 µA at 30 VAC [calculated] |
| R–C sense (≥ 30 MΩ) | ≤ 1 µA | [calculated] |
| **Margin** | **≥ 1.9 µA** | [calculated] |

K_S has no TVS. The non-selected load terminal sees HC only through an open
K_S contact (NC1 or NO1). The coil-continuity bias (§5.6) is on the coil side, insulated from
the contacts (5–6 kV), and adds nothing.

**Residual miswire:** a call conductor landed on the C terminal draws the
supply current (~200 mA) through that load and can assert a call. Only
installer verification prevents it. Bench C2/C3 will document it
(**planned, not demonstrated**).

### 5.8 Status register and latch access (R4, R5)

Principles unchanged: reading is not a safety function; latches are hardware
and set-dominant; a chain of parallel-in shift registers (74HC165 class) is
read by SPI with two integrity bits (`F_READBACK_HW`).

**Strobes** (each gated in hardware):

| Strobe | Clears | Gate | If stuck high |
|---|---|---|---|
| **CLR_BLK** | BLOCK_W1/Y1/G, TRIP_M4, LATCH_M5, LATCH_M5b, TRIP_M6, TRIP_M8, TRIP_PFHOLD, attribution, LATCH_M18 | only while ARM = 0 | set-dominant latches still hold any present fault; found by the boot latch test |
| **CLR_YPF** | `Y_PF`, GAP | only while PF = 0 and AC_FAIL = 0 | GAP would clear on recovery; found at boot (P7) → `F_READBACK_HW` |
| **CLR_BS** (new) | BACKSTOP_TRIPPED; BS_FAULT (service menu only, firmware-enforced) | TRIPPED: only while BS_EN = 0. BS_FAULT: only while its cause is absent (§6.4) | TRIPPED would not latch; found by the boot test (BLK_TEST must set it and it must hold) → `F_READBACK_HW` |
| **CLR_PFH** (v5.2, HD-17) | **TRIP_PFHOLD only** | only while AC_FAIL = 0 ∧ PF = 0 (the hold timer's cause is absent). Not ARM-gated. | TRIP_PFHOLD would not hold once AC returns: the backstop could re-arm without the 1 s qualification; found by the boot test → `F_READBACK_HW` (§6.8) |

- **Boot latch test** (ARM = 0, BACKSTOP_CALL = 0): firmware **first reads and
  persists BACKSTOP_TRIPPED to NVS**, then pulses BLK_TEST, which sets every
  BLOCK, TRIP, attribution latch and BACKSTOP_TRIPPED. Firmware reads them all
  set, **pulses CLR_PFH and reads TRIP_PFHOLD clear with every other latch
  still set** (v5.2: proves CLR_PFH is selective), then clears with CLR_BLK
  and CLR_BS, and reads them all clear (bench I9).
  BLK_TEST is gated to ARM = 0 ∧ BACKSTOP_CALL = 0.
- **CLR_TEST and TRIP_TEST are removed** (they served FB1).

**Register map** (≈ 56 bits; seven 8-bit stages):

| Group | Bits |
|---|---|
| Live, power | PF, AC_FAIL, VIN_OK, V_COIL_OK, OV comparator, **CHG_INH_HW** (v5.2) |
| Live, control | ARM, WDO, TEST, PRESENT_W1/Y1/G, HEAT_FEED, COOL_FEED, DRV_KM, DRV_KC, DRV_KS, DRV_KG, KS_POS |
| Live, senses | MS, CC, CG, TS_W1, TS_Y1, TS_G, COIL_OK_KM/KC/KS/KG |
| Live, backstop (§6.4) | BACKSTOP_CALL, BS_REQ, BS_BLOCKED, HOT1, HOT2, NTC2_CONFIRM, OPEN1, OPEN2, BS_DISABLE, BS_TEST_ACTIVE |
| Latched | `Y_PF`, GAP, BLOCK_W1, BLOCK_Y1, BLOCK_G, TRIP_M4, LATCH_M5, LATCH_M5b, TRIP_M6, TRIP_M8, TRIP_PFHOLD, LATCH_M18, **BACKSTOP_TRIPPED**, **BS_FAULT** |
| Attribution | M6_W1, M6_Y1, M6_G, M7_W1, M7_Y1, M7_G (polarity no longer resolved: 6 bits, was 12) |
| Integrity | fixed 1, fixed 0 |

**Attribution.** M6_x: terminal x energised (TS seen) or its contact closed
(CC/CG not seen) while not commanded, once K_M has been closed > t_gate.
M7_x: commanded but not energised. "x" for K_C is the terminal K_S selects.
**No first-fault order is claimed.** Attribution never unblocks anything; the
post-trip dynamic PCT decides.

### 5.9 Fault matrix (single source; control-spec §5 aligns to it)

**TRIP** = hardware clears ARM. Re-arm classes: **AUTO** (firmware, after the
condition clears and a PCT passes), **ACK** (user or installer acknowledges, PCT
passes), **INSTALLER** (service menu). Every re-arm applies the min-off timers.
**Row IDs are kept**; retired rows stay listed. "BS" = the frost backstop.

| ID | Fault / trigger | Trip source | Observable and threshold | Deadline (fault → terminal de-energised) | Latch | Re-arm | Proof test | Absent or ambiguous feedback | Blocks BS? |
|---|---|---|---|---|---|---|---|---|---|
| **M1** | MCU hang, wrong task feeding, PWM or extra edges on WDI | HW: TPS3430 WDO | no falling WDI edge in 920–1360 ms, or an edge < 680 ms after the previous | ≤ 1.84 s after the last valid kick + 20 µs + t_rel 10 ms = **≤ 1.85 s** | ARM cleared | AUTO after reboot and self-test; `F_REBOOT_LOOP` rule | W1–W6 | WDO unreadable → ARM refused | **No** (intended: a hung MCU keeps the backstop) |
| **M2** | V_SYS brown-out / POR / empty cell | HW: supervisor | V_SYS < 3.10 V ± 1.5 % | ≤ 10.1 ms | ARM powers up cleared; latches POR-cleared | AUTO (boot) | W3, R10, P8(e) | — | yes (no power) |
| **M3** | Input power failing (gap, sag, C or R loss) | HW: AC_FAIL → COOL_FEED off, GAP, no new closes, IRQ; hold timer → ARM; FW T_C_LOST. Backup PF → `Y_PF` | AC_FAIL per §3.5 | Y ≤ 23.9 ms from the loss; W1/G/BS ≤ 1.624 s (≤ 1.693 s with a weld) | GAP, `Y_PF`, TRIP_PFHOLD | AUTO when AC_FAIL clear ≥ 1 s and V_AC ≥ 19.2 VAC; TRIP_PFHOLD by **CLR_PFH**, which leaves installer latches set (§6.8). `F_PF_HW`: ACK → INSTALLER after 3 in 7 days (R3) | P3, P4, P7, P11 | AC_FAIL vs V_AC, or PF vs V_bus, disagree ≥ 1 s → `F_PF_HW`, ARM refused | new closes during AC_FAIL; **yes after TRIP_PFHOLD** |
| **M4** | **(redefined)** Sequencer fault: K_S drive changes while K_C is driven or CC shows closed | HW: edge detector | K_S drive edge ∧ (DRV_KC ∨ ¬CC) | ≤ 20 µs → ARM clear; K_C release ≤ 10 ms. **W1+Y1 overlap 0** (force-guided NO1/NC1, any single fault); the hazard is K_S breaking load current (its AC15 life is ≈ 1 × 10⁵ at 1 A, S36). | TRIP_M4; `F_INTERLOCK` | INSTALLER | R11 | — | **yes** |
| **M5** | K_C or K_G closed while undriven (weld, driver or feed short), or release check failed | HW: WELD_DET / release check | §5.6 | idle: 0 (nothing closes). Release fail: ≤ 79 ms after the drive drop (K_M opens) | LATCH_M5; `F_STUCK_ON` | ACK + dynamic PCT pass; a 2nd in 24 h → INSTALLER | R5 | K_C and K_G not distinguishable → all blocked | **yes** |
| **M5b** | K_M closed while undriven | HW: MASTER_DET | ¬MS ∧ (CC ∨ CG) | 0 (channels still gate) | LATCH_M5b; `F_MASTER_SHORT` | INSTALLER | R5 | — | **yes** (lead ruling: no frost heat after M5b) |
| **M6** | Uncommanded or wrong terminal during a call: K_G closed while undriven; K_C closed while undriven during a G call; K_S load and coil-feed pairs disagree (broken guide) | HW: mismatch on CC/CG and TS_x, armed after t_gate | e.g. CG not seen with K_G undriven; TS_Y1 seen during heat | drive fault: ≤ t_seen 22 + t_rel 10 = **≤ 32 ms**. Weld: TRIP_M6 drops K_M at once → **≤ 32 ms**. Wrong terminal at call start: ≤ t_gate 27.5 + 22 + 10 = **≤ 60 ms** | TRIP_M6 (ARM cleared, K_M dropped, BS blocked) + attribution | post-trip dynamic PCT: persistent → M5 signature → all; healthy and G only → `F_STUCK_ON_G`, G-only scope (ACK; 2nd in 24 h → INSTALLER); healthy on W1 or Y1 → all blocked, ACK; ≥ 2 channels or GAP set → `F_AC_INTERRUPT` (AUTO ≤ 3/24 h) | R12 | AC loss mid-call resolved by GAP and the PCT | **yes** while TRIP_M6 is latched |
| **M7** | Commanded, not energised: coil open, contact open, K_S stuck or welded (K_C unfed, force-guided), V_COIL or V_KS failed (V_KS_PG low) | HW: mismatch → BLOCK | CC (or CG) still seen, or the target TS not seen, > t_gate after the drive | ≤ 32 ms (drive dropped) | BLOCK per scope; `F_NO_RESPONSE_x` | ACK + dynamic PCT | R6, R7 | dynamic PCT separates K_C (blocks W1 and Y1) from K_S (blocks the side it cannot reach); COIL_OK_x names an open coil | only if W1 is blocked |
| **M8** | Overcurrent: terminal short, call wire to C, transformer fault | HW: bus shunt comparator | \|I_bus\| > 5 A peak (≤ 3.5 A inrush allowance) | ≤ 10 µs + t_rel 10 ms (K_M dropped at once) | TRIP_M8 | INSTALLER | T-F9, T-F9R | relay contact rating vs prospective fault current: Gate 2 | **yes** |
| M9 | *(retired v5: no power semiconductors to overheat)* | — | — | — | — | — | — | — | — |
| **M10** | t_bbm timer short | FW self-test (TEST mode, no call) | measured < 50 ms | boot and daily | ARM refused | INSTALLER | I1, I4 | — | no (BS sequencing shares the timer; a short timer only costs K_M contact wear) |
| **M11** | Watchdog stuck "OK" | FW boot self-test | late kick gives no WDO | at boot | ARM refused | INSTALLER | W2 | — | no |
| **M12** | PRESENT readback ≠ installer configuration (MODE removed) | FW every tick | mismatch | ≤ 1 s | safe mode | INSTALLER | C6 | — | no |
| M13 | *(retired: harvest)* | — | — | — | — | — | — | — | — |
| **M14** | TVS open (latent: more contact wear); TVS short → looks like M5 | none / WELD_DET | — | latent / as M5 | — | — | N2 (leakage), R5 | — | as M5 |
| **M15** | Equipment plausibility (generic, firmware) | FW | room temperature moves the wrong way for ≥ 30 min under a call (control-spec owns thresholds) | — | warning | ACK | — | not electrical | no |
| **M16** | Open load: terminal unconnected, broken wire, input > ≈ 1 MΩ | HW: TS_x at idle | TS_x seen, K_M open | x never closes | BLOCK_x; `F_OPEN_x` | ACK + PCT | T-F16 | a high-impedance electronic input reads open | **if x = W1: yes**, and visible (§6.6) |
| **M17** | Hold-up not ready too long, hot or degraded (warning) | FW | charging > 30 min (18 F, lead ruling); cell ≥ 57 °C or NTC fault; C_est below threshold (§3.4) | — | warning; CHG_INH while hot | AUTO | P8, P11 | — | no |
| **M18** | Cell overvoltage | HW: OV comparator → Q_CELL | > 2.65 V | ≤ 1 ms | LATCH_M18 | INSTALLER | P9 | — | no |
| M19, M20 | *(retired v5: adapter FB1, moved to v2 §7)* | — | — | — | — | — | — | — | — |
| **M21** | **(new)** Backstop sensor fault: NTC open or shorted, or NTC1/NTC2 disagree beyond range | HW: OPEN1/2 comparators; HOT1/2 at room temperature (firmware cross-check) | open: reads < −30 °C; short: reads > 30 °C | — | BS_FAULT (open) / BS inhibited (hot) | INSTALLER (service) | BS4 | firmware flags HOTx while the main sensor reads < 25 °C | **yes**, visible |
| **M22** | **(new)** Backstop fail-on: a call request while either NTC reads > 30 °C | HW: HOT1 ∨ HOT2 | BS_REQ ∧ (HOT1 ∨ HOT2) | BS drive removed ≤ 1 ms + t_rel | BS_FAULT | INSTALLER (service) | BS8 | — | **yes** |

**No fuse credit.** No row relies on F1 or PTC1.

**Blocking scope (Q-M2, lead rulings kept: M5b all-block, M16 channel-only):**

| Rows | Blocks | Reason |
|---|---|---|
| M1, M2, M3 (latched), M10, M11, M12 | all normal channels (ARM refused) | shared hardware. **The backstop is not blocked by M1, M10, M11 or M12** (it needs neither the MCU nor the watchdog); M2 removes its power; M3 blocks it after TRIP_PFHOLD. |
| M4, M5, M5b, M6 (W1 or Y1), M8 | **all channels, backstop included** | a closed or uncontrolled contact in the shared path; the backstop must not close K_M onto it |
| M6 attributed to G, healthy post-trip PCT | **G only** | an uncommanded fan is benign; a persistent fault becomes M5 |
| M7 | the function that cannot be reached: K_C fault → W1 and Y1; K_S stuck at W1 side → Y1 only; K_S stuck at Y1 side → W1 only; K_G → G | an open path cannot energise anything; **an unrelated channel is never blocked** |
| M16 | that terminal only | lead ruling |
| M21, M22 | the backstop only | its own sensor or logic; normal heating unaffected |
| M15, M17, M18 | none | warnings |

### 5.10 Timing and permission table (was v4.3 §5.8; single table for firmware)

Times run from the fault to **de-energised load terminals**. v1 has no
furnace-side column. Every row has a bench test.

| # | Fault | Phase | Detection | Deadline | W1+Y1 overlap | Allowed after | Re-arm | Test |
|---|---|---|---|---|---|---|---|---|
| 1 | K_C or K_G closed (weld/driver) | idle | WELD_DET → LATCH_M5 | never energised (K_M stays open) | 0 | **nothing**, backstop included | ACK; 2nd in 24 h INSTALLER | R5 |
| 2 | K_M closed | idle | MASTER_DET → LATCH_M5b | n/a (channels still gate) | 0 | **nothing**, backstop included | INSTALLER | R5 |
| 3 | Open load / broken wire | idle | TS_x seen | x never closes | 0 | everything except x | ACK + PCT | T-F16 |
| 4 | K_C weld found at release | end of a call | release check | ≤ 79 ms after the drive drop (K_M) | 0 | **nothing** | ACK; 2nd → INSTALLER | R5 |
| 5 | K_G closes uncommanded | during heat or cool | M6 (CG) | ≤ 32 ms | 0 | G-only if the PCT is healthy; else nothing | ACK | R12 |
| 6 | K_C closes uncommanded | during a G call | M6 (CC, TS) | ≤ 32 ms | 0 | **nothing** | ACK | R12 |
| 7 | Wrong terminal (K_S pairs disagree: broken guide) | at a heat or cool start | M6 (TS) | ≤ 60 ms | **0** (force-guided) | **nothing** | ACK | R7, R12 |
| 8 | K_S moves with K_C driven | any | M4 | ≤ 10 ms (K_C) | 0 | **nothing** | INSTALLER | R11 |
| 9 | Commanded, not energised | at a close | M7 | ≤ 32 ms | 0 | everything not needing the failed part | ACK | R6, R7 |
| 10 | Overcurrent | any | M8 | ≤ 10 ms | 0 | **nothing** | INSTALLER | T-F9, T-F9R |
| 11 | Input gap ≥ 3.3 ms or sag, recovering | any | AC_FAIL → GAP | Y ≤ 10.1 ms after AC_FAIL; W1, G, BS continue | 0 | everything; Y after min-off from the GAP time | AUTO | P3 |
| 12 | Loss of 24 VAC | any | AC_FAIL, T_C_LOST, hold timer | Y ≤ 23.9 ms; W1, G, BS ≤ 1.624 s | 0 | after recovery: everything, all min-off | AUTO | P4, P7 |
| 13 | V_SYS collapse | any | M2 | ≤ 10.1 ms | 0 (C_KS holds K_S ≥ 20 ms: W1 pulse expected 0, R10) | after boot: everything | AUTO | R10, P8(e) |
| 14 | MCU hang / bad WDI | any | M1 | ≤ 1.85 s; **backstop continues** | 0 | after reboot | AUTO | W1–W6, BS5 |
| 15 | t_bbm short | boot / daily | M10 | not armed | 0 | backstop only | INSTALLER | I1, I4 |
| 16 | Backstop NTC open | any | M21 | BS never closes | 0 | everything except BS | INSTALLER | BS4 |
| 17 | Backstop fail-on | while BS calls | M22 | ≤ 11 ms after the hot threshold | 0 | everything except BS | INSTALLER | BS8 |
| 18 | V_KS low, open or shorted | a cool start or during cooling | V_KS_PG → COOL_FEED off; M7 if K_S cannot operate | K_C ≤ 10 ms after V_KS_PG falls; short: W1 may see HC ≤ 10 ms | 0 | everything except Y1 (BLOCK_Y1) | ACK + dynamic PCT | R14 |

## 6. Independent frost backstop (Freeze resilience)

### 6.1 Purpose and boundaries

A hardware circuit with its own sensors that **calls W1 when the sensor is
cold, with the MCU, firmware, display or Wi-Fi dead, hung or in reset.**

- It **never closes Y**: it never energises K_S, it forces COOL_FEED off
  (¬BS_CALL) and the K_S drive low (SEL_d), and it feeds K_C only through
  K_S's NC2 contact, and a welded or stuck Y1 contact (NO1) holds NC2 open by
  force guidance, so it starves (§5.3).
- It **goes through the hardware interlock** (both K_S contact pairs) and the same
  K_M + K_C series path as a normal heat call.
- **It is blocked by** a detected W1 short or weld (LATCH_M5, TRIP_M6), a
  master fault (LATCH_M5b), TRIP_M4, TRIP_M8, BLOCK_W1, TRIP_PFHOLD, its own
  faults (M21, M22) and the BS_DISABLE jumper. Every block is visible
  (BS_BLOCKED).
- **It is not gated by ARM, WDO or PRESENT.** A hung MCU drops normal calls
  (ARM cleared, Q_ARM off) but not the backstop.
- **It needs 24 VAC.** It is powered from V_SYS like everything else. In a
  brown-out, a shutdown or with no power it cannot heat (UX v7 U28 matches).

### 6.2 Sensors and thresholds

- **Two NTCs**, 10 kΩ ± 1 %, B = 3435 K ± 1 % [design limit; part at
  Gate 2], each in a divider with 22.0 kΩ 0.1 %, ratiometric to V_SYS (the
  comparator references come from a separate 0.1 % divider chain on the same
  rail, so V_SYS cancels).
- Computed NTC resistance [calculated: R = 10 kΩ × exp(B(1/T − 1/298.15 K))]:
  **3 °C 25.04 kΩ; 5 °C 22.90 kΩ; 7 °C 20.96 kΩ**; 10 °C 18.41 kΩ;
  23 °C 10.92 kΩ; 30 °C 8.27 kΩ; −30 °C 135.5 kΩ (v5.1: 4 °C 23.94, 6 °C
  21.91, 8 °C 20.07 kΩ).
- **NTC1 (main):** two comparators drive an SR latch: **set (BS_REQ) below
  3.0 °C, reset above 5.0 °C** (2 K hysteresis; Q-F8); a third comparator
  gives HOT1 (> 30 °C); a fourth gives OPEN1 (< −30 °C, i.e. an open NTC).
- **NTC2 (confirm):** NTC2_CONFIRM below **7.0 °C**; HOT2 (> 30 °C); OPEN2.
- **Two packages:** NTC1's comparators in one quad package, NTC2's in another,
  each with its own reference divider, so one failed package cannot both
  request and confirm.

**Tolerance at the sensor** (v5.2, recomputed at 3 °C and 5 °C; slope 37.0
and 36.6 mV/K at 3.3 V [calculated]):

| Contribution | at 3.0 °C (on) | at 5.0 °C (off) |
|---|---|---|
| R25 ± 1 % | ± 0.22 K | ± 0.23 K |
| B ± 1 % | ± 0.20 K | ± 0.19 K |
| Comparator offset ± 5 mV [estimate; part at Gate 2] | ± 0.14 K | ± 0.14 K |
| 0.1 % dividers | ± 0.04 K | ± 0.05 K |
| **Worst-case sum** | **± 0.61 K** | **± 0.60 K** |
| **RSS** | **± 0.34 K** | **± 0.33 K** |
| Self-heating (70 µA, 0.12 mW, ≈ 1.5 mW/K dissipation constant [estimate]) | + 0.08 K (reads warm) | + 0.08 K |

**Stated thresholds** [design limit; Q-F8]: **on below 3.0 °C ± 0.7 K, off
above 5.0 °C ± 0.7 K, at the NTC** (worst case including self-heating; ± 0.35 K
RSS). The **confirm threshold 7.0 °C ± 0.7 K** keeps ≥ 2.6 K above the
worst-case on threshold (3.7 °C vs 6.3 °C), so it never prevents a genuine
call [calculated]. UX's frost floor: `FROST_SP_MIN` = 3.0 + 0.7 + 1 = 4.7 °C,
so the 5 °C frost default stands (lead ruling Q-F8).

**At the NTC is not in the room.** The enclosure dissipates 1–3 W (§8.3), so
the NTC may read 1–3 K or more above room air [estimate]. Bench TH3 measures
the offset at each brightness level and coil state. The thresholds are then
trimmed by a resistor change per board revision so the **room-air** on
threshold is about **3 °C** (Q-F8). Until TH3, the room-air threshold is unknown and is
reported as such. UX's frost floor (`FROST_SP_MIN` = backstop on upper
tolerance + 1 °C) should use the room-air figure once measured.

### 6.3 Drive logic

```
BS_EN = BS_REQ ∧ NTC2_CONFIRM ∧ ¬HOT1 ∧ ¬HOT2 ∧ ¬OPEN1 ∧ ¬OPEN2 ∧ ¬BS_FAULT
      ∧ ¬LATCH_M5 ∧ ¬LATCH_M5b ∧ ¬TRIP_M4 ∧ ¬TRIP_M6 ∧ ¬TRIP_M8 ∧ ¬BLOCK_W1 ∧ ¬TRIP_PFHOLD
      ∧ V_SYS_OK ∧ PCT_VALID ∧ ¬BS_DISABLE ∧ ¬BS_TEST_INHIBIT
      ∧ STABLE(K_S drive = 0, t_bbm) ∧ NEWCLOSE_OK
BS_CALL = BS_REQ (used to force COOL_FEED off and SEL_d low before BS_EN)
```

- BS_EN drives K_M (through the normal sequencer: K_M first, K_C t_bbm
  later) and puts **HEAT_FEED** high and **Q_KC** on. K_C's coil is fed only
  through K_S NC2 (force-guided against NO1, the Y1 contact).
- **A single shorted backstop driver cannot make a call:** K_M, HEAT_FEED and
  Q_KC are separate elements, and the others remain under BS_EN or the normal
  logic.
- **Interaction with cooling:** if Y is running when BS_REQ sets, BS_CALL drops
  COOL_FEED at once; K_C releases; after t_bbm K_S releases; after another
  t_bbm the backstop closes K_C onto W1. No overlap, no K_S switching under load.
- **No max-on timer.** It was considered and not adopted: the hysteresis
  (2 K) sets the cycling, the 30 °C cut-out bounds a fail-on, and a timer would
  stop heat in a genuine long freeze.

### 6.4 Status, latch and visibility

| Bit | Type | Meaning |
|---|---|---|
| **BACKSTOP_CALL** | live | BS_EN asserted: the backstop is calling W1 |
| BS_REQ | live | NTC1 latch says cold (raw request) |
| **BS_BLOCKED** | live | any fault, latch or configuration term of BS_EN is active: every term except the sensor terms (BS_REQ, NTC2_CONFIRM) and the transient sequencing terms (STABLE, NEWCLOSE_OK, PCT_VALID). Valid whether or not the sensor is cold, so HA can show "backstop not armed" before it is needed |
| HOT1, HOT2, NTC2_CONFIRM, OPEN1, OPEN2, BS_DISABLE, BS_TEST_ACTIVE | live | diagnostics |
| **BACKSTOP_TRIPPED** | latch, set-dominant, on V_SYS | set by BS_EN; survives MCU reset or hang (not total power loss); cleared by CLR_BS only while BS_EN = 0. Firmware reads it and persists it to NVS before clearing, so HA can report a trip after the fact. |
| **BS_FAULT** | latch | set by OPEN1/OPEN2 and by M22; cleared by CLR_BS from the service menu only, while the cause is absent |

**HA states** (UX v7): armed, calling, blocked (with reason), unpowered,
faulted. "Unpowered" is inferred by HA from the device being offline; the
device cannot report it.

**Firmware cannot silently disable the backstop.** Every path that stops it
(BLOCK_W1, a latch set by BLK_TEST, BS_TEST, BS_DISABLE) is visible as
BS_BLOCKED or BS_TEST_ACTIVE. BLK_TEST and the forced-AC_FAIL test are gated
to BACKSTOP_CALL = 0. **Firmware alarms** if BS_BLOCKED persists outside a
test, and if the backstop calls while the main sensor reads > 8 °C (sensor
disagreement).

**Admin "frost disable" (requirements Functional 9) applies to firmware frost
only.** Disabling the backstop needs the **BS_DISABLE installer jumper**, which
is readable and raises a persistent HA warning. Lead question: accept this.

### 6.5 Proof tests

**Bench** (bench-plan §6.9): thresholds by decade box, MCU halted and in
reset, Y never closes, every block term, NTC open and short, the fail-on
cut-out, the TRIPPED latch, the self-test and a stuck BS_TEST, BS_DISABLE,
power-up and the room-air offset (TH3).

**In-service self-test** (firmware-initiated, hardware-timed):

- A rising edge on **BS_TEST** starts a hardware window of **200 ms**,
  followed by a hardware lockout of **≥ 10 s** during which a new edge is
  ignored. Edge-triggered, so a stuck-high line runs one test only; an
  oscillating line delays a call start by ≤ 200 ms per 10 s.
- The window **inhibits the output only if BACKSTOP_CALL was not already set**
  at the edge. If it was, the test is refused (BS_TEST_ACTIVE stays low), so a
  test never interrupts a real call.
- **Phase A (0–100 ms): cold injection.** A switch normally shorting a 22 kΩ
  resistor in series with each NTC opens. Any room 10–30 °C then reads
  between −7.2 and −1.1 °C (30.27–40.41 kΩ vs the 25.04 kΩ on threshold)
  [calculated]: **≥ 4.1 K below the nominal on threshold, ≥ 3.4 K below its
  −0.7 K corner**, and far below the 7.0 °C confirm. At a 35 °C room it reads
  −0.1 °C (2.4 K margin to the corner). Expect BS_REQ and NTC2_CONFIRM.
- **Phase B (100–200 ms): hot injection.** 4.7 kΩ is switched in parallel with
  each NTC. Any room 0–30 °C then reads 50.5–59.8 °C (3.00–4.04 kΩ vs 8.27 kΩ)
  [calculated]: **≥ 20 K above the 30 °C cut-out**, and above the 5.0 °C reset.
  Expect HOT1, HOT2, and the SR latch reset (this exercises the reset
  comparator). (Injection values unchanged from v5.1; only the margins move.)
- Firmware samples the status chain in each phase. A failure raises M21
  (`F_BACKSTOP_SELFTEST`, INSTALLER).
- **Single faults in the injection switches:** the series switch stuck open
  makes NTC1 read cold permanently, but NTC2_CONFIRM still requires NTC2 below
  7 °C, and the self-test sees BS_REQ outside the window → alarm. The parallel
  switch stuck closed makes the NTC read hot → inhibited and visible
  (BS_BLOCKED, HOTx at room temperature → M21).
- Schedule: daily at idle, when BACKSTOP_CALL = 0 (control-spec owns timing).

### 6.6 Single-fault behaviour (fail-on and fail-off)

| Fault | Result | Bound |
|---|---|---|
| NTC1 comparator or latch stuck "cold" | NTC2_CONFIRM still required; with NTC2 warm (> 7 °C) no call. If NTC2 is also cold (real cold), heat runs until **HOT1/HOT2 > 30 °C** → removed, BS_FAULT latched (M22). | room ≲ 30 °C + sensor offset |
| One package dead (outputs stuck) | the other package's HOT and CONFIRM terms bound it | as above |
| NTC open | OPEN → BS_FAULT, visible (M21) | no call |
| NTC short | reads hot → inhibited, visible | no call |
| BS driver shorted | other elements remain under BS_EN | no call |
| K_C coil open | backstop cannot heat; COIL_OK_KC visible within ≤ 1 s; dynamic PCT M7 | **defeats the backstop; detected** |
| **W1 wire open (furnace side)** | backstop closes into no load; no heat. At idle TS_W1 reads open → M16 → BLOCK_W1, `F_OPEN_W1`, BS_BLOCKED (HA: "frost backstop cannot heat: W1 open") | **defeats the backstop (nothing electrical can fix it); detected at idle, not during a call** |
| W1 input at the furnace > ≈ 1 MΩ (electronic) | reads open (M16 limit) | a false "open"; installer must check |
| BS_TEST stuck or oscillating | one test, or ≤ 200 ms delay per 10 s | visible |
| CLR_BS stuck | TRIPPED never latches; found at boot | `F_READBACK_HW` |
| Loss of V_SYS or 24 VAC | no power, no backstop | HA offline and cold alerts (requirements) |

**Answer to UX v7 (a):** an open W1 wire and an open K_C coil both defeat
the backstop. Both are detectable by firmware while it runs: the coil within
≤ 1 s (COIL_OK_KC), the wire at idle (TS_W1 open-load sense, M16). With the
MCU dead neither is reported, which is why HA's offline and cold alerts remain
the outer layer.

### 6.7 Firmware read of the backstop NTCs (HD-16)

**Path.** Each NTC divider node → **10 MΩ** → a CMOS follower (one dual
op-amp, ≤ 10 pA input bias, ≤ ± 1 mV offset [requirement; part at Gate 2]) →
an **external SPI ADC** channel (8 channels, 12-bit, referenced to V_SYS so
the reading is ratiometric like the comparators) [requirement; part at
Gate 2]. NTC1 and NTC2 use one channel each (§3.7).

**Why the isolation.** The comparators must not depend on the ADC. A
follower input failed to either rail injects ≤ 3.3 V / 10 MΩ = 0.33 µA into
the ≈ 11.7 kΩ node, a shift of ≤ 0.10 K at the threshold [calculated], inside
the ± 0.7 K statement. Bias error is ≤ 10 pA × 10 MΩ = 0.1 mV (0.003 K).

**Accuracy** [calculated from the requirements above; bench P11(e)]:

| Contribution | Effect at 3–23 °C |
|---|---|
| ADC ± 5 LSB total (0.8 mV/LSB) | ± 0.11 K |
| Follower offset ± 1 mV | ± 0.03 K |
| 0.1 % divider | ± 0.05 K |
| **Read chain, worst case** | **± 0.19 K** (stated ± 0.25 K) |
| NTC part (R25, B) | ± 0.42 K at 3 °C; ± 0.23 K at 23 °C |
| **Total vs the true NTC temperature** | **± 0.67 K at 3 °C; ± 0.48 K at 23 °C** |

**What firmware can do with it** (control-spec owns the rules):

- **M21 cross-check** against the main sensor (several K thresholds, so
  ± 0.5 K is ample) and NTC1 vs NTC2 (both in the same air: ≤ 1.5 K apart
  [estimate; bench TH3 sets the limit]).
- **In-service threshold check.** Logging the ADC reading at each BS_REQ set
  and reset edge gives each board's actual comparator thresholds to the read
  chain's ± 0.25 K (the shared NTC error cancels), so drift can be reported.
- **It cannot change the backstop.** The read path has no output into the
  comparators, the latch or BS_EN.

**Deferral:** the concept and limits are fixed here; the op-amp and ADC parts
are Gate 2 (open items, §10).

### 6.8 Releasing the post-brown-out backstop hold (HD-17)

**Yes, it can be done** with one strobe. **CLR_PFH** (§5.8) clears
**TRIP_PFHOLD only**:

- **Gate:** AC_FAIL = 0 ∧ PF = 0, in hardware. TRIP_PFHOLD is set-dominant, so
  a pulse during a continuing loss does nothing.
- **Not ARM-gated.** The point is to restore the backstop while normal calls
  stay blocked by an installer-level latch (LATCH_M5b, TRIP_M4, TRIP_M8 …).
  Those latches are cleared only by CLR_BLK, which keeps its ARM = 0 gate,
  and every one of them is still a term of BS_EN (§6.3), so CLR_PFH cannot
  re-enable the backstop past a real fault.
- **Firmware rule** (control-spec): pulse CLR_PFH once 24 VAC has been back
  ≥ 1 s at ≥ 19.2 VAC (the M3 AUTO rule), regardless of other latches.
- **Pin:** one more 74HC595 output (§8.2); no GPIO.
- **Proof:** the boot latch test (§5.8) checks that CLR_PFH clears
  TRIP_PFHOLD and nothing else; bench I9(e) and BS16.
- **Stuck high:** TRIP_PFHOLD would release as soon as AC_FAIL clears, so the
  backstop could re-arm without the 1 s qualification. The consequence is an
  early heat call on returned power, not a wrong call. Found by the boot test
  → `F_READBACK_HW`.

## 7. v2: furnace adapter (deferred)

v1 is C direct only. The adapter design in v4.3 (`7d15069`) is the starting
point for v2.

**Lessons kept:**

- **Scheme 1** (polarity half-wave on one conductor, active decoder, relay
  outputs at the furnace) was the preferred multiplex. **Y-only must be
  unrepresentable**, and the adapter's Y output must be **fed through its G
  contact**, so the compressor cannot run without the fan.
- The adapter needs **its own W/Y interlock** at the furnace, independent of
  the thermostat.
- **Feedback (FB1)** is needed to see the adapter's outputs; it needs per-cycle
  freshness (a counter), not a stretched level, and a comparator self-test.
  Without proven feedback, cooling is held (A75).
- The adapter draws ≈ 2.5 VA more from the furnace transformer.
- Commercial precedent and run limits: Venstar ACC0410 (S22: 100 ft at 18 AWG,
  36 ft at 22 AWG; do not connect to R or C).
- **Installing it is a Gate 6 action** with a qualified person (inside the
  furnace cabinet).
- **With relays,** the v2 thermostat-side encoding becomes simple: K_C's Y path
  drives the YG line through a diode D+, and K_G through D−. Y and G together
  give full wave; G alone gives the negative half; Y alone is impossible if Y
  is fed through K_G at the adapter.

**Interface constraints v1 must not preclude** [design limit]:

1. **Two spare terminal positions** on the terminal block (YG and a spare).
2. **DNP footprints** for D+ and D− and a YG jumper, so the Y1 and G paths can
   be steered onto one terminal.
3. A **MODE strap** footprint (DNP), read by a spare status-register bit.
4. One **spare ADC1 channel and one comparator** for an FB1-class sense
   (ADC use is 7 of 10, §3.7).
5. The status register has spare bits (§5.8, 56 of 56: add a stage in v2).
6. The VA budget: v2 adds the adapter at the furnace transformer, not at the
   thermostat input.

## 8. MCU pin budget, display and heat (UX v7, HD-15)

### 8.1 Display assumptions (UX v7, docs/gate1 `b1343ac`)

Square 3.5–4", 480 × 480, capacitive touch only. The leading candidate is an
ST7701S-class panel with an **RGB parallel** interface (16–18 data pins plus a
3-wire SPI for initialisation) and no frame memory, so the MCU streams every
frame from a PSRAM frame buffer (480 × 480 × 2 = 460.8 kB [calculated]).
Alternatives: SPI/QSPI panels with on-panel frame memory (availability at
this size **unverified**, per UX), or MIPI-DSI.

### 8.2 GPIO budget: ESP32-S3

**Available pins** [datasheet: S1 §2.3]: 45 GPIOs. With an octal-PSRAM
module (needed for an RGB frame buffer), GPIO26–32 (flash/PSRAM) and GPIO33–37
(octal data/DQS) are taken: **33 left**. Keeping USB (GPIO19/20) for flashing
and UART0 (GPIO43/44) for the recovery console leaves **29**, of which four
(GPIO0, 3, 45, 46) are strapping pins usable only with care. ADC1 is
GPIO1–10 only [datasheet: S1 Table 2-8].

**Needs:**

| Group | Pins | Must be a direct GPIO? |
|---|---|---|
| WDI, ARM re-arm, REQ_W1, REQ_Y, REQ_G, RUN_HOLD | 6 | **yes**: glitch-free, non-strapping, pull-down (safety chain) |
| IRQ (AC_FAIL / PF) | 1 | yes |
| **Reset/recovery button (HD-15)** | 1 | yes; **non-strapping** (not GPIO0, so holding it at reset cannot enter download mode); pull-up, RC debounce, ESD. **It connects only to the MCU pin: no path to the relay logic, the latches or the backstop** [design limit]. |
| Status chain SPI (SCK, MOSI, MISO) + 165 load + 595 latch | 5 | yes |
| Strobes and low-rate outputs via a 74HC595 output register (OE held off until firmware enables it): CLR_BLK, CLR_YPF, CLR_BS, **CLR_PFH** (v5.2), BS_TEST, TEST, BLK_TEST, CHG_INH, KS_CHECK, panel reset, touch reset, panel init SPI (bit-banged, 3) = 14 of 16 outputs (two stages) | 0 extra | no: every strobe is hardware-gated (§5.8), and a power-up glitch is covered because latches are POR-cleared and the 595 output enable is held off |
| ADC (V_bus, V_AC, V_SUP, cell NTC, V_REF, NTC1, NTC2) | 7 | yes (GPIO1–10), or 1 CS for an external SPI ADC |
| I²C (touch, room T/RH sensor, ambient light) + touch INT | 3 | yes |
| Backlight PWM | 1 | yes |
| **Subtotal, non-display** | **24** (or 18 with an external ADC) | |
| Display: **RGB565** (16 data + PCLK, HSYNC, VSYNC, DE) | 20 | yes |
| Display: **QSPI** (CS, SCK, D0–D3) | 6 | yes |

**Result** [calculated]:

| Combination | Pins needed | Available | Verdict |
|---|---|---|---|
| S3 + RGB565 panel, internal ADC | 44 | 29 | **fails by 15** |
| S3 + RGB565 panel, external ADC | 38 | 29 | **fails by 9** |
| S3 + QSPI panel, internal ADC | 30 | 29 | fails by 1 |
| **S3 + QSPI panel with frame memory, external SPI ADC** | **24** | 29 | **fits, 5 spare** |

**An RGB-parallel 480 × 480 panel does not fit on the ESP32-S3 alongside this
control I/O.** Moving the safety lines onto an expander is not acceptable
(they must stay glitch-free direct GPIOs) and would still not close the gap.
RGB streaming also keeps the PSRAM and LCD peripheral busy continuously, which
adds heat at the sensor (§8.3).

**Recommendation (for the lead; no decision taken here):**

1. **Preferred if a part exists: ESP32-S3 + a QSPI/SPI 480 × 480 panel with
   on-panel frame memory + an external SPI ADC.** One chip, render once and
   idle. Panel availability is unverified (UX).
2. **Otherwise: ESP32-P4 + ESP32-C6** (the radio as a co-processor). The P4 has
   MIPI-DSI and many more GPIOs, so an RGB or DSI 480 × 480 panel fits with
   room to spare; Stefan already runs this pairing on the M5Stack Tab5 in the
   Arctic controller. Costs: two chips and two firmware images, more heat at
   the sensor, and the C6 link to qualify. **P4/C6 GPIO counts and power were
   not verified against datasheets in this round.**
3. Not recommended: an S3 with an I/O expander for the safety lines.

### 8.3 Display and enclosure heat at the sensor (estimate for TH2/TH3)

Bench TH2 measures this; these are **[estimate]s** to size the problem, not
results.

| Source | Power |
|---|---|
| Backlight, **active** (100 %) | 0.33 W (100 mA at 3.3 V, §2.2) |
| Backlight, **dim glance** (≈ 20 %) | ≈ 0.07 W |
| Backlight, **night cap** (≈ 5 %) | ≈ 0.02 W |
| RGB streaming (MCU + PSRAM + LCD peripheral), whenever the panel is lit | ≈ 0.15–0.2 W; ≈ 0 with a frame-memory panel |
| Baseline: MCU, radio (modem sleep to continuous RX), buck and bridge losses | ≈ 0.5–1.0 W |
| **Relay coils during a call** (§2.2, v5.1) | 0.36 W (heat) to 0.94 W (cool + fan; the 50.14 K_S hold via V_KS is 0.32 W) |

Thermal model [estimate]: a ≈ 80 × 80 × 25 mm wall enclosure rejects heat at
roughly 6 K/W average internal rise; a sensor on a thermally separated,
vented tab low on the enclosure sees perhaps **0.6–2 K per watt** of internal
dissipation.

| Brightness | Added by the display (RGB panel) | Sensor offset from the display alone | Total with baseline, idle | Total during cool + fan |
|---|---|---|---|---|
| Night cap | ≈ 0.19 W | ≈ 0.1–0.4 K | ≈ 0.4–2.4 K | ≈ 1.0–4.2 K |
| Dim glance | ≈ 0.24 W | ≈ 0.15–0.5 K | ≈ 0.45–2.5 K | ≈ 1.0–4.4 K |
| Active | ≈ 0.50 W | ≈ 0.3–1.0 K | ≈ 0.6–3.0 K | ≈ 1.2–4.9 K |

**The relay coils are now the largest switchable heat source**: up to 0.94 W
for the length of a call, bigger than the backlight. Firmware compensation
must therefore be keyed on the coil state as well as the brightness. The
frost backstop NTCs see the same heat (§6.2), which is why TH3 is required
before its room-air threshold is stated.

## 9. Constraints for the architecture (replaces the v4.3 list)

1. Power only from 24 VAC R–C, **C direct**. No stealing, no adapter in v1.
   Safe state on power loss = all relays released, needing no stored energy.
   Hold-up serves only ride-through and shutdown. **≤ 2.0 s from loss of
   24 VAC to de-energised terminals** (worst case 1.624 s; 1.693 s with a
   weld).
2. Input stage per §2: PTC1 ≥ 0.35 A hold, TVS ≥ 45 V stand-off, 15 Ω
   inrush resistor with hardware-timed bypass, bridge, 220 µF ≥ 63 V, ≥ 60 V
   buck ≥ **1.5 A** at 3.50 V (four-kick peak 1.30 A). Hold-up TPS61094 +
   **18 F** (lead ruling). **Input ≤ 4.5 VA and ≤ 225 mA rms worst case**
   (requirements `a2ecadd`; **predicted 4.04 VA with the hardware charge
   inhibit**), plus the firmware governor (backlight only) at ≈ 3.5 VA
   (predicted 3.49 VA, cell ready). P1 tests ungoverned, governed and the
   inhibit.
3. Transformer headroom check per site with 4.5 VA per thermostat (§2.3).
4. AC_FAIL / GAP / hold timer / V_SYS supervisor as §3.5, now also gating the
   backstop (no new closes during AC_FAIL; blocked after TRIP_PFHOLD).
5. **Relay block per §5.2:** K_M (G5Q) + K_C, K_G (Finder 40.31 RT III
   sensitive) + **K_S force-guided Finder 50.14.9.012.4220** (2 NO + 2 NC,
   EN 61810-3 type A). Two contacts in series in every path; K_S
   de-energised = W1.
6. **Interlock per §5.3:** force-guided NO1/NC1 for the load (W1 + Y1
   overlap 0 for any single fault, weld included); NO2/NC2 steer the K_C coil
   feed; SEL_d includes ¬GAP; COOL_FEED requires V_KS_PG; Q_ARM feeds K_S, K_G and COOL_FEED; single t_bbm = 60 ms
   ± 15 % for every sequencing interval; K_S and K_M never switch current in
   normal operation.
7. **Coil drive per §5.4:** V_COIL 5 V boost enabled by the supervisor; ≥ 150 ms
   kick; hold from V_SYS (≥ 61 %); fast clamps on K_C/K_G/K_M, diode on K_S.
   **V_KS** boost from Q_ARM for K_S only: 12.0 V kick, 6.6 V hold, OVP
   ≤ 14.4 V, C_KS ≥ 2.2 mF, V_KS_PG at 6.0 V.
8. TPS3430 watchdog contract (§5.4); WDO clears ARM.
9. **Read-back per §5.6:** MS, CC, CG and TS_x strings; continuous hardware
   idle detectors (WELD_DET, MASTER_DET); release check; dynamic PCT boot and
   daily; coil-continuity bits.
10. No-call ≤ 8 µA; **no RC snubbers**; low-C TVS only (§5.7).
11. Status register per §5.8 (≈ 57 bits incl. CHG_INH_HW; strobes CLR_BLK,
    CLR_YPF, CLR_BS, **CLR_PFH**).
12. Fault matrix §5.9 and timing table §5.10 are the single source.
13. **Frost backstop per §6:** two NTCs in two comparator packages; **on
    below 3.0 °C, off above 5.0 °C (± 0.7 K), confirm < 7.0 °C** (Q-F8),
    cut-out > 30 °C; firmware reads both nodes via isolated followers (§6.7);
    CLR_PFH releases only the post-brown-out hold (§6.8); not ARM-gated; status bits,
    BACKSTOP_TRIPPED latch, in-service self-test; BS_DISABLE jumper.
14. Relay life (requirements `a2ecadd`): target 1 × 10⁶; **minimum 300,000
    at 1 A inductive from a published curve: met** by K_C/K_G (Finder 40
    AC15 ≈ 7 × 10⁵ [read from graph]); target supported by inference only.
    Gate 2 enquiry to Finder/Omron for 24 VAC data; per-relay operation
    counters. K_S and K_M stay dry.
15. v2 adapter provisions per §7 (spare terminals, DNP footprints, spare
    ADC/comparator).
16. **MCU/display (lead ruling):** baseline ESP32-S3 + a QSPI 480 × 480 panel
    with frame memory; ESP32-P4 + C6 is the alternative (§8.2). RGB-parallel
    does not fit the S3 pin budget.
17. Reset/recovery button on a dedicated non-strapping GPIO, no path to the
    relays or the backstop (§8.2).
18. Debug only through an isolator when 24 VAC is connected.
19. **Hardware charge inhibit per §2.2.1** (baseline): CHG_INH_HW = DRV_KS ∧
    DRV_KG ∧ backlight > 40 % ± 5 %; acts on Q_CELL only; AC_FAIL or VIN_OK
    loss closes Q_CELL; read-only status bit. Never a term of any call or
    backstop path.

### 9.1 Changes other documents need (not edited here)

| Document | Change |
|---|---|
| `control-spec.md` | **v5.2:** governor is **backlight only** (drop "CHG_INH while any coil is held"; firmware CHG_INH = hot cell only); read **CHG_INH_HW** and raise `F_CHG_INH_HW` (warning, ACK) on a ≥ 2 s mismatch with DRV_KS ∧ DRV_KG ∧ backlight (> 45 % must be 1, < 35 % must be 0); count M17 time only while the inhibit is not expected (as today: charge-allowed time). **CLR_PFH** (HD-17): pulse when AC has been back ≥ 1 s at ≥ 19.2 VAC, independent of other latches; boot latch test adds the CLR_PFH step (§5.8). Backstop thresholds 3.0/5.0 °C, confirm 7.0 °C. NTC ADC read (HD-16, §6.7): ± 0.25 K chain, ± 0.7 K absolute at 3 °C; log the reading at each BS_REQ edge. **v5.1:** M17/A23 charge limit **30 min**; C_est threshold **9.2 F** (8.3 F retired); governor adds backlight ≤ 25 % while all four coils are held (and keeps CHG_INH while any coil is held); K_S released t_bbm after K_C at GAP (SEL_d ∧ ¬GAP: no firmware action, but don't fight it); COOL_FEED needs V_KS_PG (a V_KS fault reads as M7 → BLOCK_Y1; new timing row 18); per-relay operation counters (K_M, K_C, K_G, K_S) in NVS, reported to HA; M4 overlap claim now rests on force guidance. **From v5:** Relay timings (§5.5): t_bbm 60 ms ± 15 % for every sequencing interval; operate/release limits; no new closes during AC_FAIL. Fault rows per §5.9: **M9, M13, M19, M20 retired; M4 redefined (K_S under load); M5 = weld/idle detector; M6 deadlines ≤ 32 / ≤ 60 ms; M12 PRESENT only; new M21, M22.** Remove FB1, A75, `F_ADAPTER_*`, CLR_TEST, TRIP_TEST, MODE. Backstop: read BACKSTOP_CALL, BS_REQ, BS_BLOCKED, BS_FAULT; persist BACKSTOP_TRIPPED to NVS before clearing it with CLR_BS; alarm on BS_BLOCKED outside a test and on backstop-calling with the main sensor > 8 °C; daily BS_TEST self-test; BLK_TEST and the P7 forced AC_FAIL only with BACKSTOP_CALL = 0. Dynamic PCT boot and daily. Backlight ≤ 20 % at AC_FAIL. Firmware charge governor (§2.2; adopted). OTA restart also requires BACKSTOP_CALL = 0. Room-temperature compensation keyed on coil state as well as brightness (§8.3). |
| `architecture.md` | **v5.2:** hardware charge inhibit baseline, 4.04 VA worst case (10 % margin), governor backlight-only; backstop 3.0/5.0 °C, confirm 7.0 °C; CLR_PFH; NTC read path. **v5.1:** K_S = Finder 50.14.9.012.4220 force-guided (2 NO + 2 NC) with a V_KS boost (12 V kick / 6.6 V hold); buck ≥ 1.5 A; 18 F cell; 4.5 VA worst case (4.42 VA predicted) + governor ≈ 3.5 VA (3.49 VA predicted); W1 + Y1 overlap 0 for any single fault incl. a weld. From v5: relays replace MOSFETs; backstop block (§6); worst case 1.624 s; adapter to v2; S3 + QSPI baseline. |
| `ux-direction.md` | **v5.2:** backstop "on below 3 °C, off above 5 °C, ± 0.7 K at the sensor; room-air value after TH3"; `FROST_SP_MIN` 4.7 °C (Q-F8, already ruled). **v5.1:** backlight capped at 25 % while cool + fan with K_M and K_S held (governor on; ≈ the dim-glance level), so "active" brightness is not available during that state. **From v5:** Backstop thresholds "4 °C on, 6 °C off, ± 0.7 K at the sensor; room-air value after bench TH3"; `FROST_SP_MIN` from the room-air figure; BS_DISABLE warning; "frost backstop cannot heat: W1 open" and "backstop sensor fault" messages. |
| hw-mechanical | **v5.1:** K_S is a **Finder 50.14** (40 × 13 × 16.5 mm + 3.3 mm pins; replaces the G2RL); add the V_KS boost (SOT-23-class IC + ≈ 4 × 4 mm inductor) and **C_KS ≥ 2.2 mF 16 V** (≈ Ø10 × 13 mm electrolytic [estimate]); the 18 F cell is the same Ø12.5 × 30 mm can. Relay footprints: Finder 40.31 (×2), G5Q, Finder 50.14; **two backstop NTCs** on a thermally separated vented tab, away from the relays, buck, backlight and cell; cell Ø12.5 × 30 mm; BS_DISABLE jumper access; recessed reset button. |
| `requirements.md` | v5.2: none (Q-F8 already at 9781131). v5.1: none (a2ecadd already holds 4.5 VA + governor, the 300k/1M life wording and BS_DISABLE). Optionally record "K_S force-guided, EN 61810-3 type A" under Functional 10. |

## 10. Open items

- **v5 lead decisions: all ruled** (requirements `a2ecadd`): 4.5 VA + governor
  ≈ 3.5 VA; life target 1M / minimum 300k at 1 A from a published curve;
  force-guided K_S; 18 F; BS_DISABLE jumper only; S3 + QSPI baseline.
- **v5.1 rulings (v5.2):** option A accepted; the hardware charge inhibit is
  baseline (§2.2.1; resolves the 1.8 % margin); Q-F8 thresholds.
- **Gate 2 open items (lead ruling 3 on v5.1):**
  1. **Availability unverified for every part**, including Finder
     50.14.9.012.4220 and the SCCT30B186SRB 18 F cell (with its ESR and
     leakage row of S15).
  2. **24 VAC inductive life data**: enquiry to Finder and Omron (§5.1 item 5)
     for 40.31, 50.14, G5Q and G6B (0.1–1.5 A, 2–4 × inrush, cosφ ≈ 0.4) and
     coil-resistance tolerance. Owner: lead (or Stefan); before the BOM
     freeze.
  3. **EN 61810-3 text and the Omron G7SA / Panasonic SF datasheets** were not
     retrieved; the type A claim is Finder's. A second K_S source needs them.
  4. **TPS61094 bypass at 1.3 A** (four-kick peak): ≈ 0.195 V drop, V_SYS
     ≥ 3.31 V.
  5. **Finder 50 insulation resistance** (assumed ≥ 1000 MΩ in §5.7; bench N2
     measures the total).
  6. **v5.2 parts:** the charge-inhibit gate and BL_HI comparator; the NTC
     follower op-amp (≤ 10 pA, ≤ 1 mV) and the 8-channel ratiometric SPI ADC
     (± 5 LSB); BL_HI full scale for the chosen panel.
- **Site facts:** Sun Peaks transformer VA and how many of the 5 zone
  thermostats and valves share it (§2.3: 22.5 VA added at the limit, 20.2 VA
  at the 4.04 VA prediction, is likely to fail a 40 VA unit); zone-controller inputs; same-transformer C. Mercer Island
  waits for v2.
- **Gate 2:** buck part; PTC1, F1, TVS (≤ 150 pF, ≤ 1 µA); Q_byp timing; relay
  order codes (Finder 40.31 RT III sensitive 5 V; Finder 50.14.9.012.4220);
  V_COIL and V_KS boosts and C_KS;
  kick monostables and clamps; comparator parts and offsets for the backstop;
  NTC part (B 3435 ± 1 %); string ratios with an absent G terminal; status
  chain; relay contact rating vs prospective fault current; external ADC part.
- **Unverified:** availability of every part (incl. Finder 50.14.9.012.4220
  and the 18 F cell); EN 61810-3 text (not retrieved; Finder's type A claim
  relied on); Panasonic and TE relay data (not
  retrieved); IEC 60947-5-1 AC15 test conditions (not retrieved); ESP32-P4 and
  C6 datasheet facts; QSPI 480 × 480 panel availability.
- **Escalation:** none new. Scope stays low-voltage, bench only.

## Sources

All accessed 2026-12-10. IDs are kept from earlier versions where reused.

| ID | Source | Used for |
|---|---|---|
| S1 | Espressif, *ESP32-S3 Series Datasheet* v2.2, §2.3, Tables 2-2, 2-8, 5-6, 5-7. <https://documentation.espressif.com/esp32-s3_datasheet_en.pdf> | RX 91 mA, TX 340 mA; ADC; 45 GPIOs, octal-PSRAM pins 33–37, flash/PSRAM pins 26–32, strapping pins 0/3/45/46; LCD interface 8–16-bit RGB |
| S10 | Omron, *G7L*, J055-E1-15. <https://omronfs.omron.com/en_US/ecb/products/pdf/en-g7l.pdf> | bench coil FX-C2 |
| S13 | Schneider Electric, *8910DPA32V14*. <https://www.se.com/us/en/product/8910DPA32V14/> | bench contactor FX-C1 |
| S14 | Omron, *G2R*, K013-E1-20. <https://omronfs.omron.com/en_US/ecb/products/pdf/en-g2r.pdf> | bench coil FX-C3 |
| S15 | KYOCERA AVX, *SCC Series* TDS-SC-0001 Rev 11. <http://datasheets.kyocera-avx.com/AVX-SCC.pdf> | hold-up cell ratings |
| S16 | TI, *TPSI3050* SLVSGO9C. <https://www.ti.com/lit/ds/symlink/tpsi3050.pdf> | **history only** (v4 switch drive) |
| S19 | TI, *TPS3430* SBVS366A, Table 8-3. <https://www.ti.com/lit/ds/symlink/tps3430.pdf> | watchdog window, falling-edge WDI |
| S21 | TI, *LM5165* SNVSA47D. <https://www.ti.com/lit/ds/symlink/lm5165.pdf> | too small for this rail |
| S22 | Venstar, *ACC0410 Add-A-Wire* P/N 88-618 Rev. 2. <https://files.venstar.com/accessories/ACC0410ManualRev2.pdf> | v2 adapter precedent and run limits (§7) |
| S23 | TI, *TPS61094* SLVSFH6C. <https://www.ti.com/lit/ds/symlink/tps61094.pdf> | hold-up converter |
| S30 | Omron, *G5Q*, J155-E1-16. <https://omronfs.omron.com/en_US/ecb/products/pdf/en-g5q.pdf> | K_M: coil, holding ≥ 40 %, timings, life list, 1000 MΩ |
| S31 | Omron, *G5LE*. <https://omronfs.omron.com/en_US/ecb/products/pdf/en-g5le.pdf> | inductive life curve (120 VAC) |
| S32 | Omron, *G6B*, K021-E1-16. <https://omronfs.omron.com/en_US/ecb/products/pdf/en-g6b.pdf> | inductive life curve (250 VAC) |
| S33 | Omron, *G2RL*. <https://omronfs.omron.com/en_US/ecb/products/pdf/en-g2rl.pdf> | **history**: v5 K_S (not force-guided; replaced in v5.1) |
| S34 | Omron, *G5NB*. <https://omronfs.omron.com/en_US/ecb/products/pdf/en-g5nb.pdf> | resistive-only curve; not selected |
| S35 | Finder, *40 Series* (S40EN). <https://cdn.findernet.com/app/uploads/S40EN.pdf> | K_C/K_G: AC15 life curve, sensitive coil, holding 0.4 UN, RT III option, 7/3 and 10/3 ms, 6 kV, −40…+85 °C |
| S36 | Finder, *50 Series — relays with forcibly guided contacts*, edition I-2026 (S50EN). <https://cdn.findernet.com/app/uploads/S50EN.pdf> | K_S: 50.14 2 NO + 2 NC EN 61810-3 type A; 50.12 type B pair rule; 12 V coil 180 Ω / 0.8 W, operate 0.75–1.2 UN, holding 0.4 UN, drop-out 0.1 UN; 10/4 ms; bounce 2/10 ms; AC15 curve; 50 mW min load; insulation 6 kV / 2500 VAC / 1500 VAC; RT III; outline 40 × 13 × 16.5 mm |

Not retrieved: Panasonic (incl. SF force-guided) and TE relay datasheets; Omron G7SA; EN 61810-3; IEC 60947-5-1; ecobee PEK
and Nest Power Connector guides (v2). Withdrawn sources S2–S9, S11, S12, S17,
S18, S20 remain in commit `c1e67c4`.
