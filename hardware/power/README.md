| `bt1_reset_recheck.py` | #9 round 8 (for the #8 owner) | Re-runs the `lowline_dyn.py` start-up at 17.5 VAC and the `rework.py` boot state E with BT1 charging from reset (CHG_INH now defaults to charge-allowed); imports both models unchanged and adds HOLDCHG (and a radar DARK sensitivity). Output `bt1_reset_recheck.out.md`. Run: `python bt1_reset_recheck.py`. |
# Power calculations (Gate 2a, option E)

These are calculations, not measurements. Nothing here has been built or
measured. Results are cited in `docs/parts-selection.md` §14 (review-1
fixes, v0.4). The v0.3 scripts are kept for the record and are
**superseded** as noted below.

Run on builder.mi with `python:3.12-slim` (Python 3.12.16, stdlib only),
from this directory:

    for s in envelope rail_e holdup_e2 pf_inrush lowline_dyn lowline_band body_decay lowpk_ptc; do
      docker run --rm -v $PWD:/w -w /w python:3.12-slim sh -c "python $s.py > $s.out.md"
    done

`lowline_dyn.py`, `lowline_band.py`, `pf_inrush.py` and `lowpk_ptc.py` import the bridge model from
`envelope.py`. `buffer.py` (issue #6) also imports it and takes the step count as an argument:

    docker run --rm -v $PWD:/w -w /w python:3.12-slim sh -c "python buffer.py 500 > buffer.out.md"
    docker run --rm -v $PWD:/w -w /w python:3.12-slim sh -c "python foldin.py > foldin.out.md"
    docker run --rm -v $PWD:/w -w /w python:3.12-slim sh -c "python rework.py > rework.out.md"
    docker run --rm -e FUSE=0.315 -v $PWD:/w -w /w python:3.12-slim sh -c "python rework.py > rework_f0315.out.md"
    docker run --rm -e PCAP=1.30 -v $PWD:/w -w /w python:3.12-slim sh -c "python rework.py > rework_p130.out.md"
    for s in firstsec round2 round3 round4; do docker run --rm -v $PWD:/w -w /w python:3.12-slim sh -c "python $s.py > $s.out.md"; done
    cd ../.. && docker run --rm -v $PWD:/w -w /w python:3.12-slim sh -c "python hardware/power/consistency.py > hardware/power/consistency.out.md"

## Current (v0.4)

| File | Finding | What it does |
|---|---|---|
| `envelope.py` | F7, F3 | One bridge model with every rail term tagged **B** (bounded by a datasheet maximum) or **E** (estimate). Envelope = all terms at max: LED 140 mA × Vf max 6.8 V / 0.85, TX 21 dBm 11b 377 mA + 10 %, charging at ICHG +20 %. Steady VA (24/30 VAC, 50/60 Hz by default; `freqs` argument added in v0.6, 60 Hz is the supported input, C ±20 %, R_S ±5 %, η 0.80), 200 ms and 10 s return windows from an empty bulk cap at 30 VAC, the 17.5 VAC low-line bus (5 Ω source), terminal peak, and the lowest supply for PF max / P1(g). Both cap fits. |
| `lowline_dyn.py` | F3 | Abrupt sag 24 → 17.5 VAC at 12 phases, with and without the hardware low-line shed (V_LL 16/17/18 V); steady state with the shed; start-up at 17.5 VAC with reset defaults; the supply at which the shed may act. |
| `lowline_band.py` | F3 | Abrupt sag with V_LL at the bottom of its tolerance band (18.0 V −5.8 % = 16.95 V; ±5.8 % is an allocated band, and the TLV7011 offset/hysteresis + divider + reference stack must be shown inside it at schematic); worst-case V_bus minimum and margin to PF max for both fits. Results: 330 µF 14.34 V (+0.43 V), 560 µF 15.51 V (+1.60 V). |
| `pf_inrush.py` | F4 | PF crossing time and the FM15 de-energised backup bound for both fits; minimum bus input power that keeps 2.603 s; inrush energy, I²t and peak; PTC hold requirement from the envelope input current; PTC coordination bound. |
| `rail_e.py` | F5 | V_SYS band against the buck set point in forced-buck mode; why TPS61094 auto mode cannot be used with AC present; buck current/thermal; L2 peak current. |
| `holdup_e2.py` | F6 | Hold-up with explicit stage loads, cell ESR + Q_CELL resistance and η 0.85 at the coincident current; Eq. 4 boost-input check; true reserve after persist; stop constants; ready floor; B4 limit. |
| `lowpk_ptc.py` | v0.5 ruling (Q-E23, G4) | Lowest terminal half-cycle peak at 17.5 VAC EMF / 5 Ω for every hardware-reachable state and the abrupt sag; candidate LOWPK thresholds with margin and DEAD window; option (b) supported minimum; AC-return clear time; max steady supply current (0.373 A) and downstream-short current vs PTC trip. Cited in parts-selection §15. |
| `body_decay.py` | F1 | Inductive load-current decay after the output FETs open (TVS clamp at VBR min). |
| `buffer.py` | #6 (line cap, UI buffer) | Allowed rail W per VA cap (3.0/2.5/2.0); throttle error budget and set point; TPS2553 backstop; REST loads; design points A/C/E and Q-W4; store trade (EDLC and lithium-class); recovery C and busy-hour B for S2/S4/S5; branch-node margins and dissipation; 17.5 VAC valley and the foldback proposal; return windows. v0.2: **60 Hz only**, 5 % TX reserve in the set point, RILIM 76.8 k, computed V_LL band, Q-B4 table (§9b) and CHG_INH thresholds (§9c). Imports `envelope.py`. Run `python buffer.py 500` (≈ 2 min). Cited in `docs/energy-buffer.md`. |
| `foldin.py` | #3/#6 fold-in rulings | §1 cap from 1 s after a cold start (Q-B2), 17.5–33 VAC, with single fault; §2 PTC1 candidates at 5 °C trip / 40 °C hold; §3 LOWPK at the capped rail (5.0 / 5.7 Ω); §4 lowline_band P1(g) recheck with the computed V_LL band. 60 Hz. Imports `envelope.py`. Cited in parts-selection §16. |
| `rework.py` | combined-review rework (v0.7) | 200 ms sliding-window true-RMS VA at the terminals for every state (A, B10, B1, BRX, D, E, E2, G) incl. AC-return dropouts; TX airtime limits; F1/R_S fault coordination (env `FUSE`, default 0.25 A; F-b 0.315); PFB backup detector divider, threshold, one-shot and bound; P1(g)/LOWPK at V_LL 16.5/18; Q-B4 fixed point (cd/m²); design point A at EOL; cell-ready noise budget. Env `PCAP` sets the throttle set point (default 1.232 W). Outputs `rework.out.md` (defaults), `rework_f0315.out.md`, `rework_p130.out.md`. Cited in parts-selection §17. |
| `firstsec.py` | delta round 2 (L3 option (a)) | First-second envelope: worst 200 ms terminal VA after cold start and after 300/500/1000 ms dropouts, 17.5–33 VAC, 8 phases, C ±20 %, R_S ±5 %, F1 0/typ/bound; normal (limit 16 VA, then 3.25 VA from 1 s) and in-scope UI fault (17 VA, then 5.1 VA). Output `firstsec.out.md` (sha256 ede85920…; script afac6c16…; rev 3: inrush I²t 0.0485 A²s, RC-step estimate; VA figures are sensitivities, 16.024 VA at 0.5 V/diode). |
| `round2.py` | delta round 2 Fix now + O18 | §1 hold-up thresholds on true OCV (ready 2.425 / off 2.335 V, BT1 ≥ 7.8 F); §2 PFB C-open residual by series-RC magnitude; §3 R_S thermal replica and TS820 crowbar into F1; §4 PFB polarity table; §5 L5 degraded UI under urgent TX; §6 L5 ruling (a)+(d): urgent-TX cap vs burst length from the S31 v0.6 TX table, UI-store reserve through shed and re-arm (stop rule triggered: BLE 16.9 dBm on the FW-TX1 10 ms basis); §6e the ruled option-1 caps (Wi-Fi 17, 802.15.4 17, BLE 16 dBm). Output `round2.out.md` (sha256 1deead03…; script ccedd868…). **§1, §3, §4 and §6 are superseded by `round3.py`.** |
| `round3.py` | delta round 3 (6 findings) | §1 L5 with UI_CHG_INH, FW-L5-RADIO block/phase sweep incl. RX and scan counterexamples, C_VBR, zero-store and refill; §2 O18 full partial-fault sweep (R_fault × line), thermal-dominance bound, crowbar ahead of R_S with R_CB, half-wave, failure table, return spacing; §3 hold-up true-OCV budget (2.420 / 2.338 V), open-cell detection while charging; §4 PFB unpowered defaults; §5 overlap and P-BUF1 to V_RES; §6 H-L5c interim one-PPDU ≤ 6 ms margin; §7 TCO1 passive thermal cutoff on R_S (Tf class vs coupling, temperature bound). Output `round3.out.md` (sha256 55ecce97…; script 7cbb4213…; rev 4 wording only). Cited in parts-selection §19; §1 L5 radio rules, §2 R_S residual and §3 dwell superseded by `round4.py`. |
| `round4.py` | delta round 4 (findings 1, 2, 3) | §1 O18 residual R_S feed while the crowbar clears F1, full R_fault × line sweep, fired / not fired, half- and full-wave; analytic I_F1 bands; §2 TCO1 safe operating window per path (V, I, I²t, T_S/T_core, Tf 98/110, k_T limit) incl. silently failed crowbar; §3 degraded UI from an empty store with FW-L5-WAKE, BLE 6+4 at 1.232 W, EN gap at min C; §4 open-cell τ and 400 ms dwell; §5 internal-cutoff (PF-only) outputs-off time with HOLD_TRIP = MODE. Output `round4.out.md` (sha256 3767e521…; script cce4382f…). Cited in parts-selection §20. |
| `round5.py` | delta round 5 (findings 1–5, Q-FW-50, Q-FW-52) | §1 O18 band bound checked by optimiser (Latin hypercube + vertex seeds + Nelder–Mead) and firing-threshold seeding (fired min 4.32 / 3.55 In, residual 49.5 J); §2/§2b/§2c thermal through TCO1 cutoff and afterheat incl. crowbar-fails and F1 thermal memory [E]; §3 VBR_OK wake and DU3 legal vs stress; §4 HU refresh/expiry/recovery; §5 PFB_OK leakage; §6 CH1 E_VBUS; §7 PFB band and V_AC dead band. `R5ONLY=<section>` runs one section. Output `round5.out.md` (§7 appended from an `R5ONLY=7` run). |
| `round6.py` | delta round 6 (finding 1; lead ruling Q-R6-1) | §1 closed-form adiabatic O18 bound (two-node R_S with the ambient path removed, ×1.25 energy) over pre-states 1.4 W / 2.37 W / TCO-capped and residual paths (fired, half-wave, crowbar-fails single band and transitions), reviewer 315.14 °C case and the AC05-CS 8.1 reference; §2 TCO-governed closed-form lag bound and the required τ_T per Tf/f; §3 operative in-scope envelope, domination of round5 outputs, prospective 31.0 A. `R6ONLY=<section>`. Output `round6.out.md`. |
| `round7.py` | delta round 7 (findings 1–4; lead Q-R7-1) | §1 joint prehistory × residual closed-form bound for every in-scope O18 path (one-fault scope; detector-governed, TCO-capped and commanded-not-fired prehistories × full-wave and half-wave residuals) against the FR-PC HDT ≥ 138 °C limit; supersedes the round6 §3 envelope and its scope text. §2 DU5 late-ready and HU12 deadline arithmetic (10 ms poll). Imports `round6.py`. Output `round7.out.md`. |
| `round8.py` | delta round 8 (findings 1–2; lead #3 7645182839) | §1 in-scope fired topology (main-bridge diode short, healthy crowbar), analytic per-band residual bound (87.0 J, band C) with a search check, joint PL1 table at shield ratios 0.446 / 0.379 (operative, fallback C) / 0.30, envelope and TCO1 T_m ≥ 210 °C. §2 HU12 off-grid resume alignment (≤ 1786 ms). Imports `round7.py`, `round6.py`, `round4.py`. Output `round8.out.md`. |
| `round9.py` | delta round 9 (finding 1, #3 7645381608) | §1 cumulative residual bound for one fired event through band changes: |i_RS| ≤ |i_F1|, floor 2.773 In, F1 clear-∫i² lemma (≤ (2.75 In)² × 10 s = 4.727 A²s, × 1.25) + arc = 64.8 J ≤ the carried 87.0 J; reviewer D → C history shown infeasible; joint rows at 0.379; two-pole fuse model check. Imports `round8.py`, `round7.py`, `round6.py`. Output `round9.out.md`. |
| `round10.py` | delta round 10 (blocker, #3 7645557900) | §1 per-cycle form of the round-9 bound: lemma on the per-cycle RMS history (floor 2.773 In per cycle), start/end partial cycles at the peak R_S current ×2 (6.3 J), arc: 71.2 J ≤ the carried 87.0 J; F1 element τ ≥ 0.43 s [E]; instantaneous-waveform check with zero crossings (sine-calibrated kernels); joint rows at 0.379. Imports `round9.py`, `round8.py`, `round7.py`, `round6.py`. Output `round10.out.md`. |
| `round11.py` | delta round 11 (blocker, #3 7645666647; lead #3 7656848271) | §1 direct phase-resolved bound on F1 clearing ∫i² over the admitted kernel class (first-order and two-body, τ ≥ 0.43 s, R_hot/R_cold ≤ 5.2, calibrated to the AC 2.75 In / 10 s point, FST/IEC gates): adjoint comparison bound (linear and log forms), grid + random + local search, 16 start phases; worst r ≤ 1.056 → E_RS ≤ 67.7 J, covered by the carried 87.0 J; joint rows at 0.379. Needs numpy (2.1.3). Imports `round9.py`, `round8.py`, `round7.py`, `round6.py`. Output `round11.out.md`. |
| `store_upsize.py` | #9 (store upsizing study, round 9) | Round 9: HSH1840 LIC at a 3.37 V float. Active-touch envelope with a 265 cd/m² store-power cap (`store_cap()`); Must at η 0.80 and 0.85 with the BT1 refill as a power trajectory (worst start) plus ramps; FET-on discharge path (Q_EN3). S-82A1ABT-I6T1U thresholds with tolerances; settled-full rule (STAT steady LOW, ≥ 60 s span, named readback sources, missed-sample reset); EOL runtime by room; B-E1 pin trace (floor η 0.80); life sensitivity. Charger TPS61023 (EN = VBR_OK) + BQ25173 (/CE 4.7 k to V_PRE, series Q_CE1/Q_CE2, interlock Q_IL1/Q_IL2). Recharge with BT1 first (19.87 min worst READY, 2.292 V floor), the rest protocol (observe + 210 ms re-grant), the FW-4 split and the 60 s cadence; Option B / no-charge floor. Signed charge bounds by state; ADC ranges, U_P VIN floor, PACK+ on ADS1115 (not credited); UVK transient floor; kill chain (§6c: series chain of OK-high comparators on two reservoirs, T1/T2 → Q_K1/Q_K2, supply loss trips, AUP1G74 + RC hold tw 2.20–10.09 s, chain 142 µs) with residuals; LOT (§6c-L: LPV821 + 2 × TLV7031, Q_BY bypass); retry stress; FMEA; conditional install-by (21 days stated, 22.5 calculated). Store permits (§6e: per-direction TPS3831G33 + PE2_X, TLV3011B pump comparator, C_s clear on reset, AUP1G74 arm, AUP1G11 grant, consumers pulled to OFF) with ≤ 469 ms consumer fail-off, BBM, P1–P15, stub B ports; part count 84 → 122 (+10 readback). Rev 10 inputs V1–V21; exact-MPN sourcing (§8) from `store_prices.json`. Offline, stdlib. `store_prices.py` (network, findchips + octopart) refreshes `store_prices.json` / `store_prices.out.md`. Both run on builder.mi (Docker python:3.12-slim). Cited in `docs/studies/store-upsize.md`. |
| `consistency.py` | delta rounds 4–11 (finding 6, finding 4) | Register copy byte-identical; DU1–DU10 / HU1–HU14 unique and identical in contract and parts; per-ID semantic number+unit checks between contract row, parts row and tagged bench clause; DU3 legal set equality; "2 × 6" marked stress; envelope and CH1/CH0 values across docs and the model output; withdrawn values; fallback (C) geometry and HU12 off-grid resume (round 8); round-9 cumulative bound keys; planted contradictions must fail. String/number matching, not an engineering review. Output `consistency.out.md`. |

## Superseded (v0.3; do not cite)

| File | Superseded by | Why |
|---|---|---|
| `va.py` | `envelope.py` | `va.py:21` low-line helper used a different source resistance; the calibrated bridge lives in `envelope.py`. |
| `va_mitigations.py` | `envelope.py` | LED capped at 70.6 mA (below the UX floor evidence), no 200 ms window, constant-state charging. |
| `va_lowline.py` | `envelope.py`, `lowline_dyn.py` | Settled state only; no abrupt sag, start-up or reset case. |
| `holdup_e.py` | `holdup_e2.py` | Energy integrated at rail/0.85 without ESR loss; shed panel logic without a hardware path; called energy headroom "reserve". |

## Rail terms (W)

| Term | W | Tag | Source |
|---|---|---|---|
| CPU | 0.198 | E | Gate 1 power-arch §2.2 |
| Sensors | 0.033 | E | Gate 1 |
| TPSI3050 ×2 | 0.082 | E | Gate 1 (typ) |
| Logic | 0.010 | E | Gate 1 |
| Panel VDD + CTP | 0.247 | B | Newhaven IDD 59 mA max × 3.3 V + CTP 0.052 W |
| RGB stream | 0.080 | E | estimate |
| Charging | 0.176 | B | TPS61094 ICHG 50 mA +20 % × 2.5 V / 0.85 (SLVSFH6C) |
| TX | 1.369 | E | ESP32-S31 v0.6 Table 5-5, 11b 21 dBm 377 mA typ (25 °C, 3.3 V) + 10 % |
| LED | 1.120 | B | 140 mA × Vf max 6.8 V (Newhaven rev "-") / 0.85 |

E terms are estimates: the S31 datasheet gives typical values at 25 °C
only. The envelope is therefore an envelope of the listed inputs, not a
bound on the silicon; the bench (P1/P3) closes it.
