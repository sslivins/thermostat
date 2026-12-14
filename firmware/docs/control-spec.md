# Firmware control spec: obligations from interface contract v0.8m-r3

Status: **draft for review** (issue #5). Authority: `docs/interface-contract.md` **v0.8m-r3**
at `hw/g2a-parts` @ `a171309` (frozen, #3 7665892296 / 7665907415): v0.8m @ `7602bb0` (ruling #3
Q-CR1: CR-1 and CR-2 against frozen v0.8l @ `f62f5a9`, #3 7659333219; wording and firmware constants
only, no electrical change) plus r1 @ `a51c386`, the DU8 retry limit (#3 7665751699 / 7665789115),
r2 @ `791a50a`, the DU8 T_BL_MAX deadline (#3 7665836564), and r3, the DU8 fail-dark poll watchdog
and the "never clear without a valid fresh read-back" rule (#3 7665892296; lead brief #5
7676841724). `docs/parts-selection.md` at the same commit for the rules the contract cites.
Behaviour of record for the controller itself stays
`docs/control-spec.md` v13.8.1 (repo root); this file restates only what the contract adds or
changes for firmware. Where this file and the contract differ, the contract wins and the
difference is a bug here.

Every obligation below has one of three statuses, traced in `firmware/TRACEABILITY.md`
(sections "Control-spec v0.8l" and "Contract v0.8m"):

- **implemented + host-tested**: pure logic in `components/control_core`, with host tests and
  reverting mutants. Host tests run against a model; they say nothing about a board.
- **board port**: needs a pin, a peripheral or an IDF API. Stated here as an obligation on the
  board port (`main/`, not yet written beyond the stub). Not testable on the host.
- **Gate 2b / bench**: needs a measurement. Named by the contract's hold or bench ID.

Section references (§) are contract v0.8m sections unless marked otherwise (v0.8m keeps the
v0.8l section numbering).

## 1. Line and bus thresholds

| # | Obligation | Contract | Firmware | Status |
|---|---|---|---|---|
| 1.1 | Line frequency: 60 Hz only; 50 Hz unsupported | §11 "Line frequency" | **A 50 Hz setting is rejected** (lead ruling, #5 7665626318). `cc_core_set_cfg` refuses any `mains_hz` other than `CC_MAINS_HZ` (60), keeps the configuration in force and logs CONFIG_REJECTED 128; `cc_core_init` forces 60 and logs the same rejection. The 50 Hz arithmetic left inside `cc_sense`, `cc_pfb` and `cc_t_*` is unreachable through the configuration (a low-level render test still sweeps it) | implemented + host-tested (`test_r9_50hz_rejected`, `test_r2_f10_staged_hz_exact_step`) |
| 1.2 | LOWPK retuned to **14.5 VAC rms-eq ± 3 %**; no PF, LOWPK or AC_FAIL at steady 17.5 VAC | §11 Low line; parts-selection L177 | `CC_V_AC_NO_AC` 14.5 V (was 16.0), also the §2.4 cross-check peak; `CC_V_AC_SENSE_LO` 13.5 V (LOWPK min 14.06 − E_VAC 0.53, rounded down). A steady 14.6 V or 15.79 V with AC_FAIL clear raises no fault and no loss | implemented + host-tested |
| 1.3 | V_LL **16.5 V, band 16.33–16.62 V**; reset default = shed | §11 Low line (operative, L4) | Hardware. Firmware never assumes "not shed" at boot (HU1, DU8) | hardware; bench P1 |
| 1.4 | "Above V_LL" = V_bus > **CC_V_BUS_ABOVE_LL = 16.62 + 0.23 = 16.85 V** (CH1 error E_VBUS 0.23 V) | §11a CH1 | `CC_V_BUS_ABOVE_LL` 16.85 V, used by the Q-FW-48 retry. **Not** the DU8 re-arm threshold: v0.8m CR-1 found 16.85 V does not imply LL_OK (−10.9 mV against the U78 rising max); DU8 uses `CC_V_BUS_REARM` **16.90 V** (+38.9 mV, §11a) | implemented + host-tested (Q-FW-50; `test_du8_threshold_strict`) |
| 1.5 | **FW-VBUS-BURST** (§11a CH1): "in each 100 ms valley window, CH1 is read as a same-channel burst (ADS7953 manual mode, first 2 frames discarded, so no kick-back from another channel) at ≤ 20 µs spacing for ≥ 20 ms. A longer spacing dt adds 1.14 V/ms × dt to E_VBUS." The valley is the minimum of the burst. A sag shorter than the 80 ms between bursts can be missed; the hardware SHED covers it | §11a CH1; §11 Low-line charge inhibit | `cc_ll_step` (HU11) and `cc_rearm_step` (DU8) each take one valley per 100 ms with a validity flag. Board-port obligations: manual mode on CH1 only for the burst; discard the first two frames; ≤ 20 µs between conversions for ≥ 20 ms; report the minimum; mark the valley invalid if the burst was short, the spacing exceeded 20 µs or any frame failed (an invalid valley ends both HU11 runs and the DU8 run). The ≤ 0.23 V E_VBUS behind 16.85 V holds only with this acquisition | core: host-tested; acquisition: board port; bench P-CHGINH (c) |

## 2. AC-loss sensing: PFB_OK and HU12

| # | Obligation | Contract | Firmware | Status |
|---|---|---|---|---|
| 2.1 | PFB_OK is a second loss source beside the AC cross-check; PFB_OK = 0 confirms a loss | §11c HU12 | `cc_status_t.pfb_ok`; `ac_loss` in `cc_core.c` (Q-FW-49) | implemented + host-tested |
| 2.2 | HU12 comparison: dead band 7.84–10.31 V pk on CH0 (V_AC_pk = 22 × V_CH0 + 1.475 V); windows 55/63 ms; suspended from AC return until AC_OK re-qualifies or 1666 ms; dwell > 100 ms; 10 ms poll; a gap > 15 ms is a missed poll; deadlines 1841 / t_q + 175 / t_ref + 183 ms; off-grid resume ≤ 1786 ms | §11c HU12; §11a CH0 | `cc_pfb.c` (rounds 5–8, approved) | implemented + host-tested; H-FW-HU12T bench |
| 2.3 | **The boot watchdog proof also treats PFB_OK = 0 as a loss.** Step 1 defers (no ARM_SET on the hold-up); the 10 s F_AC_SENSE bound runs on PFB_OK = 0 as it does on AC_FAIL; a deferral carried across a WDO resumes on it; PFB_OK = 0 at step 4 is an interruption (not a pass, not a fault) | §11 PF backup ("RUN_ON_AC = AC_OK ∧ PF_OK ∧ PFB_OK"); §11c HU12 | `cc_wdproof.c` `st_loss()`; step 4 `!st.pfb_ok`. There is no latched PFB witness (ACF_SEEN covers AC_FAIL only), so a PFB-only loss that ended before the step-4 read is not seen there; the core's HU12 path still sees it at run time | implemented + host-tested (this round) |
| 2.4 | **Board-port timing contract (H-FW-HU12T):** (1) every CH0 conversion carries its own `t_ch0_us` on the control clock, never earlier than the real conversion; an unstamped sample is never a return time; (2) each half-cycle reaches `cc_core_half` before the first 10 ms poll at or after its end; (3) `cc_core_tick10` runs every 10 ms with a fresh AC_FAIL/PFB_OK read at every poll, no caching or batching | §11c HU12; TRACEABILITY Q-FW-55 | Obligation on the S3/S31 ADC sampler and the 10 ms task. The host sweep resolves the resume fault at CH0 + 1785.964 ms against 1786 ms (36 µs margin) | board port; **H-FW-HU12T bench release blocker** |
| 2.5 | The sampler keeps emitting time-sliced half-cycles with `vac_ok` while AC is absent; otherwise BELOW is never formed and a PFB_OK stuck high is not caught (TRACEABILITY, Q-FW-47..49 disclosure 6 (a)) | §11c HU12 ("qualification runs continuously on CH0") | `cc_pfb` forms no expectation without halves (`test_r6_single_observation_then_dropout`: "the sampler stops: the expectation lapses") | board port |
| 2.6 | The ABOVE/BELOW runs (55/63 ms, `CC_PFB_ABOVE_RUN_MS` / `CC_PFB_BELOW_RUN_MS`) are HU12 values; they replace the round-5 30 ms / 63 ms windows (disclosure 6 (b), superseded). The CH0 band 7.84–10.31 V pk and the channel error are electronics' published values (disclosure 6 (d)). Disclosure 6 (c) (sim not end to end) is superseded: since round 6 the sim synthesises CH0 bursts through the real classifier | §11c HU12; §11a | `cc_pfb.h` | implemented + host-tested; bench P-PFB |
| 2.7 | PFB_OK input pin | §12a H-PFBIO | The HAL bit exists (`cc_status_t.pfb_ok`, read fresh at every 10 ms poll). HU12 puts PFB_OK on a GPIO through U101 (SN74LVC1G17, §11a); the pin is the H-PFBIO hold. **hw-firmware confirms the HAL bit** for H-PFBIO | board port; Gate 2b H-PFBIO |

## 3. Hold-up cell: HU1–HU14

Module `cc_holdup.{h,c}`, one `cc_hu_step` per 10 ms poll. The core takes two levels from it:
`cell_admit` (a new call may start) and `cell_keep` (existing outputs may stay). The core
enforces them (`cc_core.c`):
- `!cell_admit`: a new call is WAITING `R_NOT_READY`, and a heat_on_master start is blocked.
- `!cell_keep`: a protective stop of Y1, W1 and G. Not while `LOST` or `SHUTDOWN`: the AC-loss
  sequence owns the outputs there, and the open is taken at the return. The installer master
  outside heat_on_master is not a call output and is not opened by it.

| ID | Obligation (contract wording, shortened) | Implementation | Status |
|---|---|---|---|
| HU1 | Boot: NOT_READY; CHG_INH inhibited until firmware; no output before READY and ARM | `cc_hu_init`: NOT_READY, CHG_INH set, cause RESET | host-tested |
| HU2 | CH10 valid only after MODE = 0 for ≥ 100 ms | `mode0_since`; a failed status read restarts the settle | host-tested |
| HU3 | CHG_INH ≥ 400 ms, then 3 samples ≥ 2.420 V plus a valid HU5 → READY; an open cell reads ≤ 1.04 V → NOT_READY | admission phase; a lower sample ends the attempt, the next starts `CC_HU_RETRY_MS` later. Round 9 #3: READY, `keep` and the HU14 fault clear need a **current** HU5 check at the promotion itself, and the three samples must be consecutive valid polls: a failed status read, a scan error or a MODE-invalid poll between them restarts the count | host-tested (`test_r9_3_*`) |
| HU4 | Running sample < 2.338 V → NOT_READY, existing outputs open | `CC_HU_RUN_FLOOR_V`; cause `CC_HU_OPEN_FLOOR` | host-tested |
| HU5 | Cross-check: Q_CELL closed, MODE = 0 ≥ 100 ms, CH10 and CH2 ≤ 1 ms apart, \|Δ\| ≤ 60 mV, one retry within ≤ 1 s; expiry (a) MODE = 1, (b) 600 s, (c) failed refresh, (d) reset | Firmware choices: Q_CELL closed and LL_SHED clear for 100 ms before a pair (`CC_HU_XC_SETTLE_MS`); the retry ≥ 100 ms after the failed attempt. Validity read as "until MODE = 1 or 600 s" (**Q-FW-57**) | host-tested |
| HU6 | Range-INVALID (outside 0–2.63 V), or no valid sample for > 10 s with MODE = 0 → NOT_READY, outputs open; MODE-invalid keeps state; **existing calls are re-decided at the first valid sample, ≤ 0.3 s after MODE returns to 0** | A failed status read counts as "not MODE = 1" for staleness (fail-safe). The first valid sample is the first poll ≥ 100 ms (HU2) after the first read of MODE = 0, so the re-decision lands ≤ 110 ms after that read in the core. The 0.3 s budget for the rest (the 165 read latency, the CH10 conversion, the event step of §3.1) is the board port's: it must scan CH10 at every 10 ms poll while MODE = 0 | core: host-tested (`test_hu2_mode_invalid_100ms`); 0.3 s end to end: board port, bench |
| HU7 | A second MODE = 1 episode before a valid sample opens outputs **at its start**. HOLD_TRIP is charged by MODE (AC_FAIL, PF-only or PFB loss alike), accumulates across episodes and clears ARM at 1.30–1.60 s | `episode_seen` / `valid_since_ep`; the open is dispatched at the poll that sees the episode (§3.1). The F_HOLD_TIMER plausibility check (`hold_timer_poll`) charges the same MODE clock; see §3.2 | host-tested; trip time: bench (hold timer 1.30–1.60 s) |
| HU8 | Refresh within 10 s after MODE returns to 0; failures handled by HU13 | the HU13 deadline | host-tested |
| HU9 | Degraded-awake: CHG_INH held, no new call admitted | `degraded` input → `admit` false | host-tested |
| HU10 | HU3 availability sample every ≤ 10 s while READY | The dwell starts 9.0 s after the previous sample (lands ≤ 9.4 s). Read as one availability sample per period; a MODE episode or a refresh can push one sample past 10 s (disclosed) | host-tested |
| HU11 | Low-line CHG_INH: enter < 17.0 V valley for 1 s, exit > 17.4 V for 10 s; released while NOT_READY except degraded-awake | `cc_ll_step` (100 ms valleys; an invalid valley ends both runs) | host-tested |
| HU12 | see §2 | `cc_pfb` | host-tested; bench |
| HU13 | Deadline origin = the first HU5 expiry since the last valid cross-check; no valid check by origin + 10 s → outputs open, NOT_READY; cases (a)–(f); (d) a failed refresh opens outputs at once (XC_FAIL) | Case (e) also covers LL_SHED holding Q_CELL open (**Q-FW-59**, ruled). The deadline and XC_FAIL opens are dispatched at the poll (§3.1) | host-tested |
| HU14 | Causes XC_EXPIRED / XC_FAIL / XC_BLOCKED_INH / RESET to HA, installer-visible; automatic recovery; cleared on READY | `cc_hu_out_t.cause`; RESET is reported at every boot until READY. HA publishing is the board port's | core: host-tested; HA: board port |
| — | Cell ready / NOT_READY thresholds 2.420 / 2.338 V | `CC_HU_READY_V`, `CC_HU_RUN_FLOOR_V` | host-tested; bench P-VCELL1/2, P-CHGINH |

The brief's "HU8: outputs open if the cell cross-check doesn't refresh within 10 s; reported to
HA; auto-recovery" is HU8, HU13 and HU14 together.

### 3.1 Event dispatch: which opens cannot wait for the 100 ms step

`cc_hu_step` runs at every 10 ms poll; `cc_core_step` runs every 100 ms. An output open that
the contract times from an event must not wait up to 100 ms for the periodic step. **Board-port
obligation:** at the poll where `cc_hu_out_t.keep` or `.admit` falls (or `cc_rsst_ok` falls),
run one extra `cc_core_step` at once with the current inputs and no new sense frame (an *event
step*). The periodic grid continues unchanged. Events that need it:

| Event | Contract | Effect |
|---|---|---|
| Second MODE = 1 episode before a valid sample | HU7 "at its start" | outputs open |
| HU13 deadline (origin + 10 s) | HU13 | outputs open, NOT_READY |
| Failed refresh (two attempts) | HU13 (d) "at once" | outputs open, XC_FAIL |
| Running sample below 2.338 V; range-INVALID; stale > 10 s | HU4, HU6 | outputs open |
| Re-decision at the first valid sample after MODE | HU6 (≤ 0.3 s) | outputs open if the sample fails |
| Degraded-awake starts; HU5 expiry with no admission | HU9, DU2 | no new call (admit) |
| R_S self-test FAIL | H-RS-ST | outputs open **in every power state** (round 11 #2, §6) |

Not dispatched: in `lost` and `shutdown` the AC-loss sequence owns the outputs (the accepted
LOST deferral, §3 above): the open is taken at the return. **Exception (round 11 #2):** a
confirmed R_S FAIL is not a cell rule and is not deferred. It reaches the core on its own input
`cc_in_t.rs_fail` (= `cc_rsst_fault`), which opens W1, Y1, G and the G overrun
(`drop_all_calls`, reason FAULT) and the heat_on_master close (`hom_unsafe_veto`) in `lost`,
`shutdown` and the Q-FW-45 hold as well as in `ok`, in the step after the FAIL is delivered and
before any flash write; it also blocks every new call (`prereq`). Host evidence: an event step 30 ms
into a cycle opens Y1 and G, and a heat_on_master close, in that step; the periodic step
afterwards keeps them open (`test_r9_6_event_step_opens_mid_cycle`, `test_r9_6_event_step_opens_hom`).
The skeleton `main.c` shows the pattern (`control_step`). Whether the board port meets the
contract latency end to end is bench evidence.

### 3.2 F_HOLD_TIMER plausibility (round 9 #4, round 10 #4; round 11: not asserted, Q-FW-63)

The hardware HOLD_TRIP integrator is charged by MODE = 1, whatever the cause (§11, HU7), and
bleeds with MODE = 0. Round 10 #4 (#5 review of cbbdf7a): MODE read at 10 ms polls cannot bound
the charge, because a MODE pulse shorter than a poll interval (sampled 0 at both ends) is
invisible and can repeat in every interval. So the core no longer infers the charge from
observed MODE. The **defensible upper bound** (`hold_timer_poll`, `mode_ub_ms`) is **all elapsed
time since the integrator was last at zero**, which the firmware can only bound as: time since
the cold reset (`now − rst_ms`) + the board's bound on the time from power-up to the reset
release (`hold_pre_ms`). A trip (HOLD_TRIP = 1) seen while that bound is below
`CC_HOLD_TIMER_MIN_MS` = 1000 ms ("well under 1.30 s", Q-FW-10) is called early (F_HOLD_TIMER);
otherwise it is **suppressed**. With the bound ≥ 1000 ms the diagnostic can no longer accuse for the rest of the session (the bound
only grows).

- Armed only in a **cold session** with a known pre-reset bound:
  `cc_core_set_hold_diag(c, cold_reset, pre_reset_ms)`; armed = `cold_reset ∧ pre_reset_ms ≥ 0`.
  Cold = ESP power-on and WDT_RST = 0. An unknown pre-reset bound (`pre_reset_ms` < 0) suppresses
  the diagnostic (`test_r10_4_unknown_pre_reset_suppressed`). The skeleton `main.c` passes
  (false, `CC_HOLD_PRE_RESET_MS`): it cannot tell a cold reset.
- Regressions: a trip after hidden MODE charge (sub-poll pulses, every read 0) is not accused
  (`test_r10_4_hidden_charge_trip_no_latch`); pre-reset time counts in the bound
  (`test_r10_4_pre_reset_time_charged`); a trip while the full elapsed time is still under
  1000 ms was accused in round 10 and is not since round 11 (`test_r9_4_premature_trip_latches`,
  see below); PF-only and mixed trips are legitimate
  (`test_r9_4_pf_only_trip_no_latch`, `test_r9_4_mixed_episodes_trip_no_latch`); a warm session
  never accuses (`test_r9_4_warm_session_never_accuses`); every interval is charged whatever
  MODE reads (`test_r9_4_poll_level_charge`, `test_r9_4_unread_mode_time_charged`,
  `test_r9_4_boot_to_first_poll_charged`).
- Consequence (disclosed): the diagnostic only covers a trip in the first 1000 ms of a cold
  session minus the pre-reset bound, so it catches a grossly short timer at power-up and
  nothing later. The boot proof's WDO makes most sessions warm, so in practice it is mostly
  disarmed. The trip time itself is a bench item (hold timer 1.30–1.60 s).
- **Board obligation (§10.1 Q-FW-63, answered by electronics #8 7687782643):** the pre-reset
  bound is `CC_HOLD_PRE_RESET_MS` = **300 ms** (calculated ≤ ~261 ms) until bench W8(f) measures
  it; the board port passes it with the cold flag.
- **Round 11, Q-FW-63 boot grace — F_HOLD_TIMER no longer asserted.** Electronics: residual
  integrator charge from a previous session is possible (the integrator is not known empty at a
  cold power-up), and **a hold trip in the first 1.3 s after boot must never be treated as a
  fault** (`CC_HOLD_BOOT_GRACE_MS` = 1300, measured from the HAL reset time). Every trip the
  round 10 rule could accuse has `mode_ub_ms` < 1000 ms, so `now − rst_ms` < 1000 ms, which lies
  inside that grace. No trip is therefore defensibly early, and `hold_timer_poll` no longer sets
  `f_hold_timer` or logs FAULT 60. A trip read in the grace window [reset, reset + 1.3 s) is
  recorded **once per session** as INFO 121 (b = `mode_ub_ms`) for bench diagnosis, not as a
  fault; `mode_ub_ms` and the arming are kept for it. The trip's own effects (HU7/HU13 in
  `cc_holdup`) are unchanged. Regressions: `test_r9_4_premature_trip_latches` (the round 10
  premature trip now gives no F_HOLD_TIMER and no FAULT 60, only INFO 121),
  `test_r11_q63_grace_boundary` (a trip at reset + 1299 ms is recorded; one first read at
  exactly + 1300 ms is not). **Q-FW-66 ruled (a) by the lead (#5 7699527374):** F_HOLD_TIMER (E6,
  Q-FW-10) has no reachable trigger and is retired; the trip time (hold timer 1.30–1.60 s) stays a
  bench item. Firmware asserts no F_HOLD_TIMER.

## 4. Degraded UI: DU1–DU10, FW-L5-RADIO, FW-TX1

Module `cc_dui.{h,c}`.

| ID | Obligation | Implementation | Status |
|---|---|---|---|
| DU1 | Session: screen awake and CH13 V_STORE ≤ V_RES **1.06 V** (measured); one level per session; ends when the screen sleeps; backlight fixed at **45 cd/m² (11.8 mA, BL_DEG_MA)**; no blanking on urgent TX; alerts and HA reports never deferred | `cc_dsess_step`; `CC_V_RES`, `CC_BL_DEG_MA`. An invalid CH13 reading does not start a session. The backlight drive, no-blanking and "never deferred" are the board port's | core: host-tested; drive: board port; bench P-QB4 |
| DU2 | CHG_INH and **UI_CHG_INH** held for the session; no new call admitted; existing calls follow HU4–HU8; **"Q-W8 extends by the awake time"** | `cc_hu_in_t.degraded` → no admission. UI_CHG_INH is a pin (U100 into BQ25173 /CE, pulled up = inhibited at reset); the board port asserts it for the whole session. Q-W8 (0 V cell to READY ≤ 30 min, ≈ 20.3 min at 17.5 VAC per parts-selection) is a recovery-time budget: any time spent in a degraded session (no cell charge) is added to it, so a recovery test must subtract the awake time before comparing with 30 min. Firmware has no Q-W8 timer; HU13 and HU14 run unchanged during the session | core: host-tested; pin: board port, H-L5b; Q-W8 time: bench |
| DU3 | **FW-L5-RADIO**: in every sliding 200 ms window ≤ 10 ms radio-active, ≤ 2 blocks, starts ≥ 50 ms apart, each ≤ 5 ms except one single PPDU ≤ 6 ms (interim, H-L5c); TX, RX, scan and beacon listen all count; no BLE/802.15.4 RX or scan overlapping urgent TX | `cc_rw_check` / `cc_rw_commit`: an admission check before each block against the committed history | core: host-tested; enforcement in the radio stack: board port, H-L5a/H-L5c |
| DU3 / P-QB4 | **Legal versus stress cases.** The legal set the firmware may produce is 1 × 5, 2 × 5, 1 × 6, 6 + 4 and 4 + 6 ms at 50 or 95 ms spacing. **2 × 6 ms is a stress case only, never a legal P-QB4 case**: the bench may inject it to measure margin, but `cc_rw_check` refuses the second 6 ms block and a firmware build that can emit it fails | `test_dui` (the legal set admitted; 2 × 6 refused) | core: host-tested; bench P-QB4 (legal set as acceptance, stress as margin only) |
| DU3 | "No continuous RX: Wi-Fi in modem-sleep power save (never PS_NONE); no BLE or 802.15.4 scan or RX outside a block" (parts-selection, FW-L5-RADIO; degraded session) | Obligation: in a degraded session Wi-Fi runs in modem sleep (`WIFI_PS_MIN_MODEM` or `WIFI_PS_MAX_MODEM`, never `WIFI_PS_NONE`) with a listen interval / DTIM that fits DU3; BLE and 802.15.4 scan/RX only inside admitted blocks | board port; H-L5a |
| DU4 | Urgent-TX caps: **Wi-Fi 17 dBm, HT20 only, 802.11b off; 802.15.4 17 dBm; BLE 16 dBm**; 16 dBm on all radios if an IDF API is missing | Obligation: `esp_wifi_set_max_tx_power`, `esp_wifi_config_11b_rate`, `esp_wifi_set_bandwidth` (HT20), and the BLE and 802.15.4 TX-power setters; fallback 16 dBm everywhere | board port; H-L5a; bench P-QB4 |
| DU5 | Wake (FW-L5-WAKE): VBR_OK valid only from a completed 10 ms 165 poll ≤ 20 ms old with no read error since the branch enable. Store < BUF_LOW 1.10 V: (1) BL_EN and radio at the first poll at or after 100 ms reading VBR_OK = 1 (service 100–110 ms); (2) **radio-release timer 110 ms, cap 150 ms**; **BL_EN only on a fresh (≤ 20 ms) valid VBR_OK = 1**; (3) at 150 ms UI_BR_NOT_READY to HA, self-clearing. Store ≥ BUF_LOW: the 100 ms quiet window alone | `cc_wake_begin` / `_poll` / `_eval`. An invalid CH13 reading counts as below BUF_LOW. The board port arms a timer 110 ms after the branch enable (the radio release does not wait for a poll) | core: host-tested; timer and pins: board port; H-L5b |
| DU6/DU7 | Reserve 0.779 J above 1.02 V, held back only after a DU1 crossing: **"17 clean-recovery sheds at the 373 ms CR-1 re-arm bound, 7 worst-case sheds at the DU8 T_BL_MAX deadline (≤ 816 ms, 0.0986 J; one MCU hang at 0.2223 J plus 5 sheds)"** (v0.8m-r3; 22 at the replaced 293 ms); zero store, no shed | hardware sizing. Firmware's DU8 timing must stay inside 373 ms (clean) per shed, and the backlight load inside 816 ms in the worst case ("detection or dark ≤ 15 ms poll-watchdog bound + 800 + BL_EN-low action ≤ 1 ms [E]") for these figures to hold; `CC_REARM_N_R` = 1, `CC_T_BL_MAX_MS` = 800, `CC_POLL_WD_MS` = 15 (§4 DU8). **A missed poll blanks the backlight:** the poll watchdog drives BL_EN low on one missed, invalid or stale status poll and BL_EN returns only after a fresh qualification (≥ 100 ms of CH1 samples above 16.90 V), a pulse and a valid read-back, so every missed poll blanks the screen for **at least 100 ms**. The DU1 "no blank" pass therefore assumes **zero missed polls** in the session; with 10 ms polls one invalid 165 read is enough | bench P-QB4 (10 forced sheds; the missed-poll cases); board port: 10 ms polls, never more than 15 ms apart (Q-FW-54) |
| DU8 | Re-arm (FW-L5-REARM), **contract v0.8m CR-1**: "SHED cleared by a BL_EN low pulse ≤ 20 µs once the CH1 V_bus reading (every FW-VBUS-BURST sample) has stayed above **CC_V_BUS_REARM = 16.90 V** continuously for 100 ms (any sample at or below restarts the 100 ms), within 150 ms; LL_SHED (74HC165 byte 1 bit 3) is read at the next poll and, if still 1 …, the 100 ms qualification restarts (a **retry** …) … **Clean recovery** …: ≤ 373 ms per shed (LL_OK low ≤ 43 ms [E] + first CH1 burst ≤ 80 ms + 100 + 150 …). **v0.8m-r1 Retries:** … **N_R = 1** retry with the backlight on … If the read-back after the retry still shows SHED = 1 (persistent shed): BL_EN low (boost off, no store load), UI_SHED_PERSIST to HA, the screen sleeps (session ends); attempts continue at most once per 1 s as a ≤ 20 µs BL_EN high pulse plus read-back, and BL_EN is raised only after a read-back of SHED = 0. The read-back is never skipped" … **v0.8m-r2 (as frozen in r3):** "Backlight-on deadline (v0.8m-r2): T_BL_MAX = 800 ms from shed detection (the first valid fresh poll reading LL_SHED = 1), not extended by qualification restarts … or by the retry; at the deadline BL_EN goes low (persistent path) unless the latest read-back is valid, fresh (≤ 15 ms old, after the last pulse) and shows SHED = 0; a pending, missing or stale read-back counts as SHED = 1. SHED is never declared clear without a valid fresh read-back. Whichever comes first ends the backlight-on shed: the failed retry, a missed poll or the deadline. Worst store load per shed ≤ 816 ms (detection or dark ≤ 15 ms poll-watchdog bound + 800 + BL_EN-low action ≤ 1 ms [E]), 0.0986 J" | `cc_rearm_step(now, v_new, v_valid, v_min, st_ok, shed)` at every 10 ms poll; `v_new` marks a CH1 valley (FW-VBUS-BURST, §1.5) that arrived since the previous poll; `st_ok` = a valid 165 read at this poll. **Qualification:** a run of valid samples strictly above 16.90 V; an invalid sample or one at or below 16.90 V restarts it. The 100 ms is **bracketed by samples** (a sample at least 100 ms after the run's first one), so polls with no new sample never complete it. Samples more than **`CC_REARM_SAMPLE_GAP_MS` = 115 ms** apart (one 100 ms burst window + the Q-FW-54 15 ms allowance; firmware's choice, the contract does not bound it) break continuity, checked at every poll. **SHED state (`shed_active`, r3):** set at detection (the first valid poll reading LL_SHED = 1) or by a poll-watchdog expiry (DU8-WD below); cleared **only** by the read-back poll after a pulse when it is valid and reads SHED = 0. That poll is at most 15 ms after the pulse poll: otherwise the watchdog has already expired and dropped the pending read-back (SHED = 1), so every clear is "valid, fresh, after the last pulse". A valid SHED = 0 at any other poll changes nothing; the attempts continue while `shed_active`, whatever the polls read. **Pulse:** with `shed_active`, a valid read at this poll and the run qualified, one pulse **request** (round 11 #3: the board admits and executes it, and only `cc_rearm_pulse_done` makes the next poll a read-back; DU8-WD (3a)) (a BL_EN low pulse when `bl_en`, a BL_EN **high** pulse ≤ 20 µs when BL_EN is held low); **read-back** at the next poll: valid SHED = 0 clears; SHED = 1 **or a failed 165 read** restarts the 100 ms qualification from that poll (`retries`). **150 ms:** measured from the end of the 100 ms qualification, as the 373 ms sum adds 100 + 150 in sequence; a pulse with the backlight on later than run start + 250 ms is still issued, since SHED otherwise stays set, and counted in `late` for the HA log; exactly 250 ms is in window. **Retry limit (r1):** `CC_REARM_N_R` = 1 per shed. A read-back still 1 (or unread) after the first pulse is the retry; after the retry it enters the **persistent shed**: `bl_en` = false (BL_EN held low), `persist` set and `persist_events`++ (one UI_SHED_PERSIST report per persistent shed; the board sends it to HA and ends the session, so the screen sleeps). In it, each attempt still needs the 100 ms qualification above 16.90 V (§10.1, Q-FW-60 ruled) and comes at most once per **`CC_REARM_PERSIST_MS` = 1000 ms** after the previous pulse, and is never counted late. Only the read-back clear raises `bl_en`. The clear resets the retry budget. **T_BL_MAX (r2):** `shed_since` = the detection poll, kept only while the backlight is on in the shed (a watchdog expiry or the persistent path ends it); qualification restarts and the retry do not touch it. At `now - shed_since` ≥ `CC_T_BL_MAX_MS` = 800 no pulse is issued, BL_EN goes low and the persistent path is entered (one UI_SHED_PERSIST, `deadlines`++). At a poll the read-back is taken first, so a read-back of SHED = 0 at the deadline poll (0 ms old, after the last pulse) ends the shed instead; the **deadline timer** hook `cc_rearm_deadline_tick(now)` (due `cc_rearm_deadline_due`) counts a still-pending read-back as SHED = 1 (`retries`++, r3: "a pending, missing or stale read-back counts as SHED = 1"). BL_EN is therefore low at detection + 800 ms whether or not a poll falls there. After a deadline entry the first persistent attempt is ≥ 1 s after the entry (`att_ref`; firmware's choice, the contract gives only "at most once per 1 s"). **Round 10 (#5 review of cbbdf7a):** (#1) every failed read-back — SHED = 1, invalid, or lost to the watchdog ISR, the step backstop or the deadline — goes through one routine (`rb_fail`): a dark attempt (`rb_dark`: BL_EN was low at the pulse) or the used-up retry enters the persistent path; entering it is idempotent (one UI_SHED_PERSIST per persistent shed, `persist_events`), and a failed persistent attempt keeps `att_ref` = that pulse, so attempts stay ≥ 1 s apart; (#2) every elapsed event is applied in **due-time order** (`catch_up`): at a poll the elapsed watchdog/deadline is applied **before** the poll's read-back, except that a read-back at exactly the deadline (0 ms old) or a valid poll at exactly watchdog due is on time; a read-back later than detection + 800 ms cannot rescue the shed even if the deadline timer was late; on a tie (deadline due = watchdog due) the deadline is applied first; the same order applies in either timer hook. If a timer and a poll race at the same instant, whichever takes the lock first decides; both orders end dark or end on a valid on-time read-back. CC_V_BUS_ABOVE_LL (16.85 V) is not used here | core: host-tested (`test_du8_*` incl. `test_du8_r1_*`, `test_du8_r2_*`, `test_du8_r3_*`, `test_r10_1_unread_dark_attempt_persists_once`, `test_r10_2_deadline_order`; `M_du8_*`, `M_r10_1_*`, `M_r10_2_*` mutants, §TRACEABILITY); 16.90 V ⇒ LL_OK: contract (cr1.py); acquisition and pulse: board port, H-L5b; 373 / 816 ms, 17 / 7 sheds: bench P-QB4; BL_EN high pulse and HA report: board port |
| DU8-WD | **v0.8m-r3 fail-dark:** "every valid 165 status poll re-arms a poll watchdog (hardware timer, IRAM ISR) for 15 ms (Q-FW-54); a missed, invalid or stale status read (no valid poll for > 15 ms) drives BL_EN low from the ISR with no pulse, SHED is treated as possibly set, and BL_EN rises again only through this re-arm path (CH1 qualification, pulse, valid fresh read-back of SHED = 0)" | Core: `cc_rearm_wd_isr(now)` is the ISR's pure-logic hook: armed by each valid poll (`last_ok`, due `cc_rearm_wd_due` = last valid poll + **`CC_POLL_WD_MS` = 15**); at expiry `bl_en` = false, `shed_active` set, a pending read-back is dropped and counted as SHED = 1 (`retries`), the backlight-on shed (T_BL_MAX) ends, the 100 ms qualification restarts, `wd_events`++, and the watchdog disarms until the next valid poll; no pulse is issued and `persist` is not changed (a dark expiry is not UI_SHED_PERSIST). `cc_rearm_step` applies the same expiry first when called more than 15 ms after the last valid poll (backstop for a late timer; a poll at exactly +15 ms is still valid). BL_EN then rises only via qualification, a BL_EN high pulse and a valid fresh read-back of SHED = 0. **Firmware's choices (Q-FW-61, Q-FW-62, §10):** a dark attempt whose read-back is still 1 (or unread) enters the persistent path; the watchdog is armed whenever a valid poll has been seen (in and out of a DU1 session), and before the first valid poll after reset BL_EN is held low by DU5 (BL_EN only on a fresh valid poll, which arms it). **Board-port obligations (round 10 #3):** (1) a hardware timer (`gptimer`, alarm at `cc_rearm_wd_due`, ISR in IRAM, `ESP_INTR_FLAG_IRAM`) re-armed at every valid 165 poll; its ISR calls `cc_rearm_wd_isr` under the same spinlock as `cc_rearm_step` and, **only when it returns true** (a confirmed expiry), writes the BL_EN GPIO = `cc_du_bl_en()` directly in the ISR (no task hop, no pulse); a false return (stale alarm: a valid poll re-armed it) leaves the GPIO untouched; (2) a one-shot timer at `cc_rearm_deadline_due` calling `cc_rearm_deadline_tick`, re-armed after every step, with the same write-on-true rule; (3) **steady writes** (round 11 #3 separates them from the pulse): every steady (level) write of the BL_EN GPIO uses the public gated value `cc_du_bl_en(w, a)` = DU5 `bl_en` ∧ `cc_rearm_bl_en(a)`, never the raw `cc_rearm.bl_en` field; `cc_rearm_bl_en` is false before the first valid poll, so the steady level is never high before the first valid read (`test_r10_3_gated_bl_en`); (3a) **the re-arm pulse is the only exception** and is a separate, authorised action. `cc_rearm_step` returning true is only a **request** (`pulse_req`): it sets no read-back. Under the same lock as the step, the port then: (i) asks `cc_du_pulse_admit(w, a)`: true only with a request pending and **not while a DU5 wake withholds BL_EN** (`w.active` ∧ ¬`w.bl_en`, store not yet confirmed: no pulse, lead ruling Q-FW-65 (a)); outside a wake (`w.active` false: screen asleep, the persistent shed) it is admitted; (ii) if admitted, drives one pulse ≤ 20 µs of polarity `cc_du_pulse_high(w, a)` = the inverse of the steady level (high pulse when the steady level is low — a dark or persistent attempt; low pulse when it is high), and returns the pin to the steady level `cc_du_bl_en(w, a)`; (iii) calls `cc_rearm_pulse_done(a, high)`. **Only that call** sets the pending read-back (`rb_pending`), `rb_dark` (= the pulse was high), `pulses`, `last_pulse` and `late`; so only an executed pulse can be followed by a qualifying read-back. A request not executed by the next poll, a watchdog expiry or the deadline is dropped (`pulse_cancel`, counted in `unexec`): that poll is not a read-back, no retry is used, and the persistent 1 s spacing still counts from the request. A late `pulse_done` after a drop returns false and changes nothing (`test_r11_3_unexecuted_pulse_no_readback`, `test_r11_3_pulse_admit_polarity`; mutants `M_r11_3_*`). The port must clear `w.active` when the wake/session ends (Q-FW-65). GPIO polarity, pulse width, timing and the reserve stay H-L5b / P-QB4 bench items; (4) the existing interrupt watchdog and the TPS3430 WDI kick stay as they are — the kick is not moved into this ISR and the poll watchdog does not kick WDI. **MCU hang backstop (contract):** "the TPS3430 WDO (≤ 1.84 s after the last kick) forces BL_EN_out low in hardware, ≤ 0.2223 J once per session" | core: host-tested (`test_du8_r3_*`, incl. the LCG property test; `test_r10_1_*`, `test_r10_2_*`, `test_r10_3_gated_bl_en`; `M_r10_3_*`); timer, ISR, GPIO and lock: board port; P-QB4 missed-poll cases (detection, deadline, read-back: BL_EN low ≤ 16 ms after the last valid poll) and MCU halt (WDO ≤ 1.84 s): bench |
| DU9 | FW-L5-REP: after a shed, one 5 ms block per 400 ms for the rest of the session, logged | `cc_rw_check(after_shed)`; the log is the board port's | host-tested |
| DU10 | Set point 1.30 W, contingency 1.232 W | hardware (TPS2553 RILIM) | bench |
| FW-TX1 | TX airtime ≤ 5 % in every 200 ms window, in every mode | `cc_rw_check` `CC_RW_TX_DUTY` (also outside a session) | host-tested; #6-1 |
| FW-TX1 | **U90 enable not within ±5 ms of TX** | `cc_rw_u90_check` (may U90 be enabled now) and `cc_rw_u90_commit`; `cc_rw_check` refuses TX within 5 ms of the recorded enable (`CC_RW_U90`). A gap of exactly 5 ms is allowed | host-tested (this round); the board port calls it |

## 5. Line cap

| # | Obligation | Contract | Firmware | Status |
|---|---|---|---|---|
| 5.1 | True RMS VA at R/C, **over a sliding 200 ms window, at 17.5–33 VAC, 60 Hz**. Normal: from 1 s after power-up or AC return ≤ **3.25 VA**; in the first second ≤ **16 VA**, once per power-up or return event. **In-scope single fault (UI cap or branch)**: ≤ **5.1 VA** in every sliding 200 ms window from 1 s, ≤ **17 VA** in the first second. Outside 17.5–33 VAC the cap is not specified (below 17.5 VAC the low-line rules apply) | §11 Line cap (L1–L3) | Not a firmware control loop. The cap is met by the hardware throttle (VBUCK, TPS2553) together with FW-TX1, DU3 and DU5. Firmware adds no load outside the model: the backlight and the radio follow §4 | hardware; bench P-CAP3/P-CAP4 |
| 5.2 | Self-heating budget (S31 RGB stream ≈ 0.08 W) | §11 | Q-S31-3 (RGB scan-out stop at AC_FAIL) remains a board-port item | board port |

## 6. R_S protection self-test (H-RS-ST)

Ruled (Q-FW-58, #5 7665626318): a failure latches **persistently** until an installer clear
plus a fresh pass; an overdue test (no pass for 24 h, no failure) raises a FAULT to HA, retries
hourly, and opens the outputs only at 72 h.

Contract §12a H-RS-ST: "power-on and periodic (period ≤ 24 h) test of the replica detector and
the crowbar gate path up to the gate drive, **without firing into the line**; on failure the
outputs stay open, the unit faults and HA is told (RS_SELFTEST_FAIL)".

- **Core (`cc_rsst.{h,c}`, host-tested).**
  - Due at power-on, then 23 h after the last pass (1 h of margin inside the ≤ 24 h period).
    A run that could not complete (ABORTED) is retried after 60 s, or after 1 h once overdue.
  - `cc_rsst_ok` = no latched failure ∧ a pass this boot ∧ the last pass ≤ 72 h old.
  - `cc_rsst_overdue`: no failure and no pass for > 24 h (since the last pass, or since boot
    before the first). FAULT 80 to HA with the reason; outputs stay allowed until 72 h.
  - **Durable failure latch.** A FAIL sets the RAM latch and, **in the same call that confirms
    the FAIL** (`cc_rsst_result(s, hal, now, FAIL)`, round 10 #5), writes the RTC word `rtc_rs` =
    `RSF1` synchronously, so a warm reset at any later instant boots latched. `cc_rsst_ok` is
    false from that call on, so outputs are inhibited at the next core step without waiting for flash (board
    port: deliver the result before the control step; `main.c` `control_step` shows the order
    `cc_rsst_ok` → core step → `cc_rsst_persist`). The flash record
    (`CC_KEY_RSST`, both copies, schema 1) is written afterwards by `cc_rsst_persist`; the RTC
    word is set back to `RSF0` only after an independent read-back confirms the flash
    record. At boot the latch is set when: the record says failed; the record is unreadable,
    torn (one copy bad), of an unknown schema or holds an invalid value; or the RTC word is
    retained and not `RSF0`. Only both copies cleanly ABSENT with no RTC pending reads as "never
    failed" (a new board; the power-on test still gates outputs).
  - **Installer clear** only authorises a retest (RAM only; a reset before the pass needs a new
    clear). A PASS after the clear writes the cleared record; the latch drops only once that
    record is confirmed by read-back. A FAIL after the clear re-latches.
  - Three consecutive unconfirmed writes raise the storage fault (FAULT 81) to HA; the RAM
    latch stays set whatever the storage does.
  - Regressions (round 10 #5): `test_r10_5_fail_warm_reset_before_persist` (warm reset between
    the FAIL and the first write boots latched), `test_r10_5_torn_or_failed_write_then_warm_reset`
    (failed and torn writes, then warm resets: latched each time, RTC SET re-asserted after a boot
    from a torn record), `test_r10_5_cold_interruption_needs_fresh_pass` (cold loss before the
    record: no output before a fresh power-on PASS).
  - **Round 11 #1 — a FAIL never trusts cached flash state.** Every confirmed FAIL, whatever
    stale clear, retest or cached-record state exists, (a) writes the RTC word `RSF1` and sets
    `rtc_pending` synchronously, (b) sets the cached record to unknown (`rec` = −1) so
    `cc_rsst_persist` always writes and confirms the failed record, and (c) drops any installer
    authorisation, pending clear, pass and retry. The cached `rec` is only a hint for skipping
    redundant writes, never for skipping a FAIL. Also, any unconfirmed write (write or read-back
    error) sets `rec` = −1, because the record may have landed with only the read-back failing.
    The review's sequence — a clear committed with a read-back error, a second authorisation, a
    FAIL, a warm reset — boots latched with no automatic retest; only a new installer
    authorisation plus a fresh PASS ends it (`test_r11_1_stale_clear_fail_warm_reset`,
    `test_r11_1_reauth_after_unconfirmed_clear_rewrites`, `test_rsst_clear_then_fail_again`).
  - **RTC hooks mandatory (round 11 #1).** `rtc_rs_read`/`rtc_rs_write` are mandatory for an
    output-capable port. Without them `cc_rsst_boot` sets `no_rtc`, logs FAULT 82, and
    `cc_rsst_ok` is false for the whole session, even after a PASS: fail closed
    (`test_r11_1_no_rtc_fail_closed`).
  - **Preconditions and FAIL precedence (round 11 #2).**
    - A new run may start only when `cc_rsst_due(s, now)` ∧ `cc_core_rsst_may_start(c)`, that is
      power `ok` and not in the Q-FW-45 hold (never in `low`, `lost` or `shutdown`). A run that
      has already started when AC is lost may still deliver its result.
    - A confirmed FAIL takes precedence over every deferral. It reaches the core as
      `cc_in_t.rs_fail` and opens W1, Y1, G (with the overrun) and a heat_on_master close at the
      next step **in every power state, including the `lost` ride-through** (§3.1). It does not
      wait for flash. The cell gates (`cell_keep`, deferred in `lost`) are not used for it.
    - Ordinary ride-through is unchanged: a run that ABORTs during the loss leaves W1 and G
      riding through. Integrated regressions (sim, the main.c wiring):
      `test_r11_2_rs_fail_in_lost_opens_outputs` (heat with the fan on, a periodic run started
      with AC present, AC lost while it runs; its FAIL opens W1, Y1 and G in the `lost` step,
      with flash failing and no write before the open; nothing is re-admitted at the AC return),
      `test_r11_2_ride_through_unchanged`, `test_r11_2_hom_rs_fail_in_lost`,
      `test_r11_2_rs_fail_in_q45_hold_opens_outputs` (Y1 and G riding the Q-FW-45 hold open in the
      next step; the hold itself unchanged), `test_r11_2_core_refuses_calls_on_rs_fail`. In
      `shutdown` every REQ is already driven low each step. Mutants `M_r11_2_*` (8), including
      `M_r11_2_drop_not_in_lost` and `M_r11_2_drop_not_in_hold`.
  - **Residual window, Q-FW-64 ruled (A) (#5 7687250838), a conditional Gate 2b disposition
    (review #5 7687999012). It is not evidence that the window is bounded.**
    - The window: a **cold** power loss (RTC not retained) after a confirmed FAIL and before the
      first confirmed flash record. Its length is the rest of that control step (≤ 100 ms) plus
      one NVS write and independent read-back; neither is measured yet on the S3/S31.
    - **If writes keep failing**, the window lasts as long as they fail: a write is retried every
      step, F_STORAGE (FAULT 81) goes to HA after 3 failures, and outputs stay inhibited by the
      RAM latch and the RTC word throughout.
    - **Escape (recorded for the H-RS-ST hazard entry):** after such a loss, neither flash nor
      the RTC holds the failure. Outputs still need a **fresh power-on PASS** after any cold
      interruption (`test_r10_5_cold_interruption_needs_fresh_pass`), so the only escape is an
      intermittent R_S fault that fails once and then passes at the next power-on. That is the
      same exposure as a fault the power-on test never catches; the unit then runs on the 23 h
      retest schedule.
    - **Escalation:** if a successful NVS write plus read-back takes **more than 50 ms** on the
      bench, option (C) (a hardware non-volatile latch or a hold-up for the RTC domain) comes back
      into scope. The 50 ms check on a successful write does not bound the whole window: the
      retry and erase cases, and FAIL-to-confirmation, are measured separately (§11 bench rows).
    - **No write in `lost` (round 11b #2, lead ruling on the round 11 return #5 7699646845).** A
      FAIL confirmed in `lost`, in `shutdown` or in the Q-FW-45 hold (the hold: lead ruling,
      confirmed after round 11b) inhibits the outputs in
      that step and SETs the retained RTC word at once, but starts **no ordinary NVS write**
      there (§3.3: no new flash operation in `lost`). `cc_rsst_persist(.., flash_ok)` with
      `flash_ok = cc_core_flash_ok(core)` (false in `lost`, `shutdown` and the hold) defers the
      record (`deferred`) to the next flash window: the AC return (`ok`, hold ended), or, after a
      warm reset, the first window of the next boot, which boots latched from the RTC word. The
      pre-erased shutdown record does not carry this latch.
    - **Exposure added by the deferral (recorded for H-RS-ST under Q-FW-64(A)):** a **cold** power
      loss during `lost` before the AC returns (the ordinary end of a ride-through that does not
      recover) loses the FAIL record: the RTC word is not retained and nothing was written. The
      outputs were already open from the FAIL step, and with no RTC retention the next boot starts
      unauthorised (no pass) and needs a **fresh power-on PASS** before any output
      (`test_r11b_2_deferred_cold_loss_needs_fresh_pass`). The escape is the same as above: an
      intermittent R_S fault that fails once and passes at the next power-on. The 50 ms escalation
      to option (C) stands unchanged. Tests: `test_r11b_2_*` in `test_rsst` (deferral, warm reset,
      cold loss, RTC SET for a boot-rebuilt latch, deferred clear) and `test_review3` (no NVS write
      in `lost` and written on the AC return; none through `shutdown`; warm reset in `lost` keeps
      the latch; none in the Q-FW-45 hold). Mutants `M_r11b_2_*` (7).
- **Board port.** Runs the injection and the gate-drive read-back (the test hardware is still
  the H-RS-ST hold) and never fires into the line. Reports PASS, FAIL or ABORTED. ANDs
  `cc_rsst_ok` into both `cell_admit` and `cell_keep`, **and** passes `cc_in_t.rs_fail` =
  `cc_rsst_fault` (round 11 #2). Starts a run only when `cc_rsst_due` ∧
  `cc_core_rsst_may_start`. Provides the retained RTC hooks (mandatory). Publishes RS_SELFTEST_FAIL, the overdue FAULT, the storage fault and FAULT 82 to HA. Runs an event step (§3.1) when
  `cc_rsst_ok` falls. The
  skeleton `main.c` never runs the test, so it never allows an output.
- **Gate 2b.** H-RS-ST (coverage, failure modes of the test-block element, exposure).

## 7. Occupancy (PIR)

Panasonic **EKMB1207112**: digital output, 2 µA, always on, room occupancy (parts-selection
L344). Obligation: the board port reads the PIR output as a digital input (debounced in the
board port) and publishes occupancy to HA. Occupancy is advisory: it never admits, holds or
stops a call and is not a control-core input. Pin order and assignment are electronics' (not
verified in v0.8l). Status: board port.

## 8. Persistence: RTC latch-pending word

Q-FW-53 (TRACEABILITY "Round 8"): `CC_RTC_LATCH_SET` is written to RTC memory before the flash
write of an installer-only latch and cleared only after a separate read-back confirms it. A set
or corrupt word at boot means installer-only. Three consecutive latch-write failures raise
the storage fault (FAULT 64, `cc_core_latch_storage_fault()`) to HA. The disclosed window (the flash write fails, then power is lost before a retry)
is unchanged.

Obligation on the board port: `rtc_word_read` returns "not retained" on power-on, brownout and
unknown resets. The stub does this with `RTC_NOINIT_ATTR` and compiles for both esp32s3 and
esp32s31. Retention across WDT, panic and software resets on S31 silicon is a bench item.
Status: implemented + host-tested; S31 RTC retention: bench.

## 9. Targets and toolchain

CI builds the skeleton for **esp32s3** and **esp32s31** in `espressif/idf:v6.1.1`, pinned by
digest. v6.1.1 is the first release where esp32s31 is a supported target, not a preview. Host
tests stay on the v6.1 image. Both binaries are the stub image: no board port, no outputs.
Which IDF version the S31 board port pins (v6.1.x or v6.2) is a Gate 2b decision.

## 10. Questions raised by this document (all ruled, #5 7665626318)

| # | Quote (contract v0.8l) | Problem | Ruling and firmware |
|---|---|---|---|
| Q-FW-56 | (DU8, LL_OK not readable) | | **Ruled:** restate on CH1. **Superseded by contract v0.8m CR-1:** every FW-VBUS-BURST sample > 16.90 V for 100 ms, LL_SHED read-back restarts. Implemented (§4 DU8) |
| Q-FW-57 | (HU5 "while Q_CELL stays open") | | **Ruled:** firmware behaviour accepted; contract v0.8m CR-2 now states it (HU5 Validity). No code change |
| Q-FW-58 | (H-RS-ST recovery, overdue) | | **Ruled:** persistent latch until installer clear + fresh pass; overdue = FAULT + hourly retry, outputs open at 72 h; 23 h schedule accepted. Implemented (§6) |
| Q-FW-59 | (HU13 (e) LL_SHED) | | **Ruled:** XC_BLOCKED_INH; contract v0.8m CR-2 now names hardware LL_SHED in HU13 (e) and HU14. No code change |
| 50 Hz | §11 "Line frequency" | | **Ruled:** a 50 Hz setting is rejected. Implemented (§1.1) |

The original questions, as raised:

| # | Quote (contract v0.8l) | Problem | Firmware's choice when raised |
|---|---|---|---|
| Q-FW-56 | DU8: "SHED cleared by a BL_EN low pulse ≤ 20 µs after LL_OK has been high 100 ms, within 150 ms". §12: "Status bits (165 byte 1): bit 0 WDT_RST, bit 1 ACF_SEEN, bit 2 BODY_OK, bit 3 LL_SHED, bit 4 MODE, bit 5 RECOVERY_BTN (only when H-PFBIO closes; spare until then), bit 6 VBR_OK (v0.9c, DU5), bit 7 spare". LL_OK appears only at test point FX-LL | Firmware cannot observe LL_OK, so it cannot time the pulse from it | `cc_rearm_step` takes an `ll_ok` level; not wired. Options: electronics routes LL_OK to 165 bit 7 (spare), or the rule is restated on CH1 (V_bus > `CC_V_BUS_ABOVE_LL` 16.85 V for 100 ms as the LL_OK proxy) |
| Q-FW-57 | HU5: "Acquisition: Q_CELL closed (CHG_INH released) …" and "Valid while Q_CELL stays open with no MODE = 1" | Read literally, a cross-check stops being valid when Q_CELL closes again (for example when HU11 releases CHG_INH). The 600 s age expiry would then be unreachable in normal charging | Valid until MODE = 1, 600 s, a failed refresh or a reset (expiry cases (a)–(d)); Q_CELL closing does not expire it |
| Q-FW-58 | H-RS-ST: "on failure the outputs stay open, the unit faults and HA is told (RS_SELFTEST_FAIL)" | No recovery rule (latched or retest), and no rule for an overdue test | Latched, installer clear only; overdue (no pass for 24 h) opens outputs until a pass |
| Q-FW-59 | HU13 (e): "CHG_INH held (degraded-awake or HU11 low-line) blocks the refresh → outputs open at origin + 10 s, XC_BLOCKED_INH" | A hardware SHED (LL_SHED) also holds Q_CELL open and blocks the refresh, but is not named | Treated as case (e), cause XC_BLOCKED_INH |

### 10.1 Contract revisions after the brief

The briefs name v0.8m @ `7602bb0`, v0.8m-r1 @ `a51c386`, v0.8m-r2 @ `791a50a` and v0.8m-r3 @
`a171309` (`origin/hw/g2a-parts`, frozen). All four are implemented (§4 DU6/DU7, DU8, DU8-WD); this
document traces to r3.

| Commit | Change (contract wording, abridged) | Firmware |
|---|---|---|
| `a51c386` v0.8m-r1 | N_R = 1 retry with the backlight on; persistent shed: BL_EN low, UI_SHED_PERSIST, 1 s high-pulse attempts plus read-back | `CC_REARM_N_R`, `persist`, `CC_REARM_PERSIST_MS` (§4 DU8) |
| `791a50a` v0.8m-r2 | T_BL_MAX = 800 ms from detection, not extended; at the deadline BL_EN low unless a valid fresh read-back shows SHED = 0 | `shed_since`, `CC_T_BL_MAX_MS`, deadline hook (§4 DU8) |
| `a171309` v0.8m-r3 | fail-dark 15 ms poll watchdog (IRAM ISR); "SHED is never declared clear without a valid fresh read-back"; ≤ 816 ms / 0.0986 J per shed; DU6 17 × 373 ms + 7 worst-case | `CC_POLL_WD_MS`, `cc_rearm_wd_isr`, `shed_active` (§4 DU8-WD); DU6 figures (§4 DU6/DU7) |

**Q-FW-60 (ruled, #5 7676841724).** Quote (r1 DU8): "attempts continue at most once per 1 s as a
≤ 20 µs BL_EN high pulse plus read-back, and BL_EN is raised only after a read-back of SHED = 0".
**Ruling:** keep the 100 ms CH1 qualification above CC_V_BUS_REARM 16.90 V before each persistent-shed
pulse. Implemented (unchanged since r1; mutant `M_du8_r1_unqualified`). **Disclosed fail-dark
band:** while CH1 never reads above 16.90 V, no persistent attempt is made and the screen stays dark,
even if LL_OK is in fact high, i.e. for a true V_bus between the U78 LL_OK rising threshold and
≈ 16.67 V (16.90 V minus E_VBUS). The store is not loaded in that band (BL_EN low); recovery comes when
V_bus rises above 16.90 V as read, or at the next session.

**Q-FW-61 (open, r3 DU8 fail-dark).** Quote: "a missed, invalid or stale status read (no valid poll
for > 15 ms) drives BL_EN low from the ISR with no pulse, SHED is treated as possibly set, and BL_EN
rises again only through this re-arm path (CH1 qualification, pulse, valid fresh read-back of
SHED = 0)". And: "If the read-back after the retry still shows SHED = 1 (persistent shed): BL_EN low …,
UI_SHED_PERSIST to HA, the screen sleeps (session ends); attempts continue at most once per 1 s". The
contract does not say (a) whether a watchdog dark is itself a persistent shed (UI_SHED_PERSIST, 1 s
rate), (b) how many dark attempts are allowed and at what rate, or (c) whether a valid LL_SHED = 1 read
during a dark starts a T_BL_MAX deadline. Firmware's choice: (a) no: a dark is not reported and the
first dark attempt needs only qualification; (b) one dark attempt (the BL_EN high pulse at the first
qualified valid poll); a read-back of 1 or unread enters the persistent path (UI_SHED_PERSIST, 1 s
attempts); (c) no: T_BL_MAX bounds a backlight-on shed, and the store is not loaded while dark. A
dark attempt that reads SHED = 0 raises BL_EN with the retry budget reset. Lead or electronics to
confirm.

**Q-FW-62 (open, r3 DU8 fail-dark).** Quote: "every valid 165 status poll re-arms a poll watchdog
(hardware timer, IRAM ISR) for 15 ms (Q-FW-54)". The contract does not say whether the watchdog runs
outside a DU1 degraded session, or what holds BL_EN before the first valid poll after reset.
Firmware's choice: armed whenever a valid poll has been seen, in and out of a session (a missed poll
with full line power darkens the screen until the re-arm path completes, about 100–130 ms); before
the first valid poll after reset `cc_rearm_bl_en` is false (BL_EN low), as DU5 already requires a
fresh valid poll for BL_EN. Lead or electronics to confirm.

**Q-FW-63 (answered, electronics #8 7687782643; applied round 11).** The F_HOLD_TIMER bound needed
the time from power-up to the ESP reset release. Answer: use 300 ms (calculated ≤ ~261 ms) until bench
W8(f) measures it; residual integrator charge from a previous session is possible; never treat a
hold trip in the first 1.3 s after boot as a fault. Implemented as `CC_HOLD_PRE_RESET_MS` and
`CC_HOLD_BOOT_GRACE_MS` (§3.2). Consequence: see Q-FW-66.

**Q-FW-64 (ruled (A), #5 7687250838; review 7687999012: a conditional Gate 2b disposition).** Recorded
in §6 (exposure, the intermittent-fault escape, the case where writes keep failing, the fresh
power-on PASS after a cold interruption, and the 50 ms escalation to option (C)). The bench rows are in §11.
Round 11b (lead rulings, #5 7699646845; the Q-FW-45 hold confirmed by the lead after the round 11b
implementation): no ordinary NVS write while `lost`, `shutdown` or the Q-FW-45 hold; the record waits for the AC return or the next boot from the RTC word, and the cold
loss in `lost` before the AC return is recorded in §6 as part of the (A) exposure.

**Q-FW-65 (ruled (a) by the lead, #5 7699527374: no pulse while DU5 withholds; as implemented).** Quote (r1 DU8): "attempts continue at
most once per 1 s as a ≤ 20 µs BL_EN high pulse plus read-back"; DU5: "**BL_EN only on a fresh
(≤ 20 ms) valid VBR_OK = 1**". The contract does not say whether a re-arm pulse may be issued while a
DU5 wake is still withholding BL_EN (store not confirmed). Firmware's choice: no. `cc_du_pulse_admit`
refuses while `w.active` ∧ ¬`w.bl_en`; the request is dropped at the next poll (no read-back, no retry
used) and is made again once DU5 allows or the wake ends. Outside a wake (screen asleep, the
persistent attempts) a high pulse is admitted. The board port must clear `w.active` when the
wake/session ends, or persistent attempts would be refused for as long as DU5 withholds. Options:
(a) no pulse while DU5 withholds (implemented); (b) admit the pulse anyway (a high pulse from the
withheld low level, the pin back low after it), so SHED can clear before the store is confirmed;
(c) defer every pulse until the wake ends. Firmware recommends (a): DU5's "BL_EN only on a fresh
valid VBR_OK = 1" is not weakened, and the request is renewed every poll, so recovery waits at
most until DU5 allows or the wake ends.

**Q-FW-66 (ruled (a) by the lead, #5 7699527374: F_HOLD_TIMER retired; the trip time stays a bench item).** Quote (Q-FW-10 / E6): F_HOLD_TIMER
"well under 1.30 s"; electronics (#8 7687782643): "never treat a hold trip in the first 1.3 s after
boot as a fault". Under the round 10 rule a trip is accusable only while the bound (time since
power-up) is under 1.0 s, which is always inside the 1.3 s grace, so F_HOLD_TIMER has no reachable
trigger and firmware no longer asserts it (§3.2). Options: (a) retire F_HOLD_TIMER from the contract;
the trip time stays a bench item (hold timer 1.30–1.60 s); (b) electronics provides a means to know
the integrator is empty (for example a defined discharge at power-up, or the integrator state on a
165 bit), and the rule is restated against it. Firmware recommends (a).

**Q-FW-67 (ruled (b) by the lead, round 11 return #5 7699646845; implemented round 11b, corrected round 11c after RETURN #5 7712820296).** The Q-FW-63 note
("a trip within the first 1.3 s of boot is not a fault"; residual integrator charge possible) now
also covers the watchdog proof's post-WDO boot read (`cc_wdproof.c`, flag-found path, step 4).
Implemented (`cc_wdproof.h` `CC_WD_LATE_PENDING`, `CC_WD_LATE_QUALIFIED`):
- HOLD_TRIP is classified by the **acquisition time of its sample**: the clock is taken immediately
  before the boot status read, and that time (not the time the decision is reached after the flag
  read, erase and record reads) is compared with `CC_HOLD_BOOT_GRACE_MS` (1.3 s after reset
  release). Flash latency cannot age an in-grace sample into a terminal one; a read that may
  straddle the boundary counts as in-grace, so a fresh read decides (round 11c #1).
- HOLD_TRIP = 1 sampled before 1.3 s is an **inconclusive** witness. The proof stays fail-closed
  (ARM never set, no pass on that boot). The attempt stays counted and is marked
  `late = CC_WD_LATE_PENDING` (2) in PROOF_ATTEMPTS at boot. State `CC_WDP_WAIT_GRACE` (log
  `CC_LOG_WD_GRACE` a = 0). The other step 4 checks (witness, V_DRV_PG, SUP_OK, ARM, GAP) still fail
  at once. A sample taken at or after 1.3 s with HOLD_TRIP = 1 fails at once (F_WDT_SELFTEST).
- **PENDING never authorizes a re-arm** (round 11c #2). `cc_wdp_poll` takes a **fresh** status read
  once the grace has ended. Unreadable, or HOLD_TRIP still 1: F_WDT_SELFTEST on that boot (a = 2),
  marker kept PENDING. HOLD_TRIP 0: the marker is rewritten `CC_WD_LATE_QUALIFIED` (3) and only then
  is the retry allowed (a = 1); a failed write is F_WDT_SELFTEST (NVS), a write torn by the WDO
  leaves the older PENDING copy (dual-copy record). The read is never reused for a pass.
- Next boot (no flag): **QUALIFIED** after a WDO is the retry (a = 3, not an unplanned WDO): a new
  counted attempt with fresh evidence (CLR_WDR, ARM_SET, flag, WDO); the boot after it evaluates
  it. **PENDING** at any boot (the poll skipped by a reset, the read unreadable or asserted, the
  QUALIFIED write failed or torn; also a stray flag or a planned proof request while PENDING)
  starts no attempt: no CLR_WDR, no ARM_SET; one more attempt is counted, PENDING is kept (read
  back) and the boot waits in `CC_WDP_WAIT_GRACE` for a fresh post-grace read (a = 4). A cold
  power-on restarts the count at 0 (as at any cold boot) but keeps PENDING.
- The retry always runs **across a WDO**: the first kick window (1.20–1.30 s) ends with the grace,
  kicks are withheld, and the WDO follows (tWDU ≥ 1.36 s). `CC_WD_MAX_ATTEMPTS` (3) bounds the
  whole sequence (counted attempts, re-qualifications and retries): a trip that never clears, a
  read that never succeeds, or an in-grace trip on every attempt ends in F_WDT_SELFTEST at boot,
  with no ARM_SET after the original attempt.
- Tests `test_r11b_1_*` and `test_r11c_*` (`test_wdproof`): the reviewer's repros (asserted at
  100 ms, cleared at 1300 ms, retry passes; sampled at 1295 ms and processed at ≥ 1315 ms,
  inconclusive; a fresh asserted sample at 1300 ms terminal), and across the following reset:
  skipped poll, asserted, unreadable, failed and torn QUALIFIED write, cold power-on, stray flag,
  planned request, the successful retry, and the bound. Mutants `M_r11b_1_*` (13),
  `M_r11c_*` (14). Bench row in §11.
*Q-FW-67 as raised (round 11), kept for the record:* the post-WDO read failed the proof as
`CC_WDF_SELFTEST` when HOLD_TRIP = 1 inside the grace. Options were (a) keep it and add a bench
row; (b) treat it as an inconclusive witness and retry within `CC_WD_MAX_ATTEMPTS`; (c) delay the
read until 1.3 s.

*Q-FW-64 as raised (round 10 #5), kept for the record:* Quote (contract §12a H-RS-ST): "on
failure the outputs stay open, the unit faults and HA is told (RS_SELFTEST_FAIL)"; Q-FW-58 ruling: "a
failure latches **persistently** until an installer clear plus a fresh pass". Q-FW-58 does not cover
a cold power loss between the FAIL and the first confirmed flash record (§6 residual window). Exposure:
the window is the rest of one control step plus one NVS write and read-back per attempt (the write
time is unmeasured; guess, unverified: milliseconds for a page write, tens to hundreds of ms when a
sector erase is needed), extended for as long as writes fail. Outputs are inhibited throughout, and after
the loss a fresh power-on PASS is still required before any output, so the only escape is an
intermittent R_S fault that fails once and then passes at the next power-on; the unit then runs
with the 23 h retest schedule. Options: (A) accept the bounded residual and record it in the H-RS-ST
hazard entry; (B) write the flash record synchronously inside the FAIL path before returning (shrinks
the window to the NVS write itself, adds flash latency to the control step); (C) a hardware
non-volatile latch or hold-up for the RTC domain (electronics). Firmware recommends (A) plus the
bench measurement of the NVS write time, with (C) only if the hazard review needs it.

## 11. Acceptance split: host checks versus board and bench

| Obligation | Host check (this repo, CI + mutation) | Board-port acceptance | Bench / Gate 2b |
|---|---|---|---|
| HU1–HU14 cell logic | `test_holdup`, `test_review3` cell tests | 10 ms poll; CH10/CH2 pair ≤ 1 ms; event step (§3.1) | P-VCELL1/2, P-CHGINH |
| HU6 0.3 s, HU7 "at its start", HU13 deadline/XC_FAIL | event step opens in that step (`test_r9_6_*`) | event step at the poll; CH10 scan every poll | latency measured end to end |
| HOLD_TRIP 1.30–1.60 s | bound tests (`test_r9_4_*`, `test_r10_4_*`); Q-FW-63 grace: no fault in the first 1.3 s (`test_r11_q63_grace_boundary`) | cold-session flag from reset reason + WDT_RST; pre-reset bound `CC_HOLD_PRE_RESET_MS` 300 ms | hold timer 1.30–1.60 s; W8(f) power-up → reset release (replaces the 300 ms); F_HOLD_TIMER retired (Q-FW-66 (a)) |
| HU12 / PFB_OK | `test_pfb`, `test_review*` HU12 sweeps | §2.4 timing contract | **H-FW-HU12T** (release blocker), P-PFB, H-PFBIO |
| FW-VBUS-BURST, CHG_INH, DU8 | `cc_ll_step`, `test_du8_*` (incl. `test_du8_r3_*`); pulse request / admission / polarity / execution (`test_r11_3_*`) | burst acquisition (§1.5); valley per sample with `v_new`; steady BL_EN = `cc_du_bl_en`; pulse only after `cc_du_pulse_admit`, polarity `cc_du_pulse_high`, then `cc_rearm_pulse_done`, all under the step lock; deadline one-shot timer | P-CHGINH (c); H-L5b; P-QB4 (373 ms, 17 sheds; 816 ms / 0.0986 J, 7 worst-case sheds; stalled qualification: CH1 dips every 60 ms for 3 s, BL_EN low ≤ 816 ms) |
| DU8-WD poll watchdog, MCU hang | `test_du8_r3_*` (ISR hook, missed poll at detection / deadline / read-back, property test), `test_r10_1_*`, `test_r10_2_*`, `test_r10_3_gated_bl_en` | gptimer 15 ms IRAM ISR calls `cc_rearm_wd_isr` under the step lock and writes BL_EN = `cc_du_bl_en()` only when it returns true; interrupt watchdog and TPS3430 WDI kick unchanged | P-QB4 missed-poll cases (BL_EN low ≤ 16 ms after the last valid poll); MCU halt: WDO ≤ 1.84 s, ≤ 0.2223 J |
| DU3 / FW-TX1 / DU4 | `test_du3_*`, `test_fw_tx1*` | radio stack enforcement; TX power APIs; modem sleep | H-L5a/c; P-QB4 legal set (2 × 6 ms stress only) |
| DU5 wake | `test_du5_*` | 110 ms timer; BL_EN on a fresh VBR_OK | H-L5b |
| Line cap | none (no firmware loop) | no load outside §4 | P-CAP3/P-CAP4 (17.5–33 VAC; 3.25/16 VA; 5.1/17 VA single fault) |
| H-RS-ST | `test_rsst` (latch, storage, overdue, 72 h; `test_r10_5_*` warm reset, torn/failed write, cold interruption; `test_r11_1_*` stale clear → FAIL → warm reset, no-RTC fail closed; `test_r11b_2_*` deferral); `test_r11_2_*` FAIL in `lost` (integrated); `test_r11b_2_*` no NVS write in `lost` / `shutdown` / the hold, written on the AC return, warm reset in `lost` (integrated) | injection, gate read-back, never fire; RTC word retention (mandatory hooks); result before the core step; `rs_fail` input; start only when `cc_core_rsst_may_start`; `cc_rsst_persist` after the core step with `cc_core_flash_ok` | H-RS-ST; **FAIL-to-confirmation time** (FAIL confirmed → RTC `RSF1` written → flash record confirmed by read-back → RTC `RSF0`), including the retry path (writes failing, then succeeding) and a write that needs a sector erase; **NVS write + read-back time** (successful write, retries, erase): over 50 ms on a successful write escalates to option (C) (Q-FW-64); outputs measured open in `lost` after an injected FAIL; **FAIL in `lost`**: no flash activity until the AC returns (flash bus or current probe), then AC-return-to-`RSF0` time; warm reset in `lost` boots latched |
| WD proof post-WDO HOLD_TRIP (Q-FW-67(b)) | `test_r11b_1_*`, `test_r11c_*` (in-grace trip inconclusive by sample time, retry passes; still set or unreadable after the grace terminal and never re-arms across the reset; PENDING/QUALIFIED marker; exhaustion; marker bound) | take the clock immediately before the boot status read; poll `cc_wdp_poll` every 10 ms in `CC_WDP_WAIT_GRACE` with kicks withheld | W8: HOLD_TRIP at the post-WDO read (time after reset release), across short power cycles and repeated WDOs; how long residual charge keeps it set (must clear by 1.3 s, else F_WDT_SELFTEST); the QUALIFIED write (started at ≥ 1.30 s) completing before the WDO (tWDU ≥ 1.36 s), with the time measured; boot-time status-read and flash latency; the retry WDO and the next attempt's pass on a healthy board |
| RTC latch words | `test_review*` Q-FW-53, `test_rsst` | `RTC_NOINIT` retention per reset reason | S31 RTC retention |
| 60 Hz only | `test_r9_50hz_rejected` | config UI offers 60 Hz only | none |

A host test runs against the simulator; it proves the control logic only. It is never evidence
for a pin, a timing on silicon, a relay or the wiring.
